"""Release 4 (the lead's R4-1 to R4-6, on the owner's D477-D479): billing - one flat price a document, paid from a prepaid
balance that may go below zero down to the practice's credit limit, or on a monthly bill, with every payment recorded
by an operator (no payment company: D478).

THIS MODULE IS LANE BC's. Lane S0 wrote it first, as the frozen contract the other lanes build against
(/home/claude/cpt-r4-20261130/s0/CONTRACT.md, section P): the one reader of the billing settings, the money terms as
dates, the refusal every caller answers, and the hooks the shared files call. Each hook below is a stub that reads
nothing and writes nothing, so release 3's behaviour holds byte for byte while billing is off - and, until lane BC
lands, while it is on. Lane BC replaces the hooks' bodies; their names, their signatures, what they answer while
billing is off (nothing read, nothing written, nothing refused) and the refusal's shape do not change.

The settings (cptstudio/settings.py's release 4 block), read here and nowhere else (tests/test_r4_scaffold.py reads the
source of studio/ and cptstudio/ to hold it): BILLING (off, record or enforce), DOCUMENT_PRICE_CENTS,
LOW_BALANCE_DOCUMENTS, BILLING_CREDIT_TIERS, BILL_DUE_DAYS, BILL_PAUSE_DAYS, FUNDS_REQUEST_MIN_CENTS and
FUNDS_REQUEST_MAX_CENTS. A value cptstudio/settings.py never gives - only an override in a test could - is refused
here with ImproperlyConfigured, as studio.features refuses its own.

The hooks, each named with its caller (lane S0 made every call; no other lane edits those lines):

    settle_soon(encounter_id)                studio.state.refresh, by transaction.on_commit after the refresh's
                                             outermost commit - outside the encounter's lock - and only while billing
                                             is on (the hook registers nothing while it is off): settles the document's
                                             charge, or its not-charged row, from its rounds' state, number and
                                             finished_at. Never raises into its caller.
    check_upload(membership)                 studio.intake._create, inside the upload's transaction, after the closed
                                             practice's check and before the encounter is made: None while billing is
                                             off (nothing read); else an Admission, under the practice's billing
                                             account's row lock (the account is locked first, the encounter after) -
                                             and under enforce Refused when uploads are paused.
    record_billable(encounter, admission)    studio.intake._create, in the same transaction, before the first round is
                                             queued: the document's billable row (nothing for admission None).
    restart_guard(encounter)                 every path that starts a document's next round, around its jobs or
                                             decisions call - studio.api.answers (an answers send, a change, a date
                                             correction), studio.api.resume, studio.api.retry (Review again included)
                                             and studio.operator.retry; tests/test_r4_scaffold.py holds that no other
                                             call starts a round: a context manager - contextlib.nullcontext() while
                                             billing is off (no transaction, nothing read); else the account's lock
                                             held across the restart's commit, and under enforce Refused for a
                                             billable document not yet charged while uploads are paused (PLAN R4-14).
    sweep(now=None)                          studio.maintenance.billing_sweep, every tick of the worker (60 s): the
                                             safety net of settle_soon, and the monthly bills that closed. None while
                                             billing is off (the caller asks enabled() first).
    worker_start()                           studio/management/commands/run_worker.py, once as the worker starts:
                                             the startup sweep (what a switch-back window or a stopped worker left).
                                             None while billing is off. Never raises.

D358 and D461: nothing here reads a note's meaning or changes a code a coding review returned. Billing reads three
fields of a round - state, number and finished_at - and nothing else of it, and it never writes a round. It reads no
code, diagnosis, question, quote, document, answer or result, and nothing from studio.fable (lane BC's AST test holds
it). Money is integer cents in US dollars; no float, and no AI cost (spend.py's Decimal) enters a billing figure.

Imports: this module may import studio.models, studio.audit and studio.security_events at its top, and studio.jobs or
studio.state only inside a function (studio.state calls this module); never studio.api, studio.customer,
studio.intake, studio.operator, studio.console, studio.views, studio.maintenance, studio.billing_api,
studio.billing_console or anything under studio.fable - each of those imports this module.
"""
from __future__ import annotations

import calendar
import contextlib
from datetime import date, datetime, time as dt_time, timedelta, timezone as dt_timezone
from typing import Any, NamedTuple, Optional

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

# The three modes (settings.BILLING): off - release 3's behaviour, every hook inert; record - every row written,
# nothing refused; enforce - the refusals too
OFF, RECORD, ENFORCE = 'off', 'record', 'enforce'
# How a practice pays (BillingAccount.method; the session block's 'method'): before, from a prepaid balance that may
# use its credit; or after, on a monthly bill
PREPAID, MONTHLY = 'prepaid', 'monthly'
# The account's state as the session block and the console read it (the server's alone: no page computes it)
OK, LOW, PAUSED = 'ok', 'low', 'paused'
# Why uploads are paused (Refused.code; the session block's 'paused'): what is available cannot pay for one more
# document (R4-3), or a monthly bill is BILL_PAUSE_DAYS past its due date and unpaid (R4-4)
NO_FUNDS, BILL_OVERDUE = 'funds', 'bill_overdue'
PAUSE_REASONS = (NO_FUNDS, BILL_OVERDUE)

# The refusals' sentences, as a member and an operator read them (fixed words: the page shows the server's sentence as
# served and its figures from the session block, never a sentence of its own). Lane BC may reword a sentence before the
# join; a code never changes.
UPLOAD_PAUSED_FUNDS_OWNER = ('Uploads are paused: what is available is below the price of one document. Add funds '
                             'first.')
UPLOAD_PAUSED_FUNDS_MEMBER = ("Uploads are paused: what is available is below the price of one document. Ask one of "
                              "your practice's owners to add funds.")
UPLOAD_PAUSED_BILL = ('Uploads are paused: a monthly bill is unpaid past its due date. They start again once CPT Studio '
                      'records its payment.')
RESTART_PAUSED = 'Uploads, and retries of documents not yet charged, are paused.'  # PLAN R4-14's own sentence
# The operator's retry of such a document (studio.operator.ERRORS['billing'])
OPERATOR_RESTART_REFUSED = ("Not retried: this practice's uploads, and retries of documents not yet charged, are paused "
                            "until a payment is recorded or its credit limit is raised.")


class Refused(Exception):
    """A billing refusal: ``message``, the sentence the member (or the operator) reads, and ``code``, why - one of
    PAUSE_REASONS. studio.api.api_view answers it 409 {"error": message, "details": {"billing": code}}; studio.operator's
    retry answers it by its refusal code 'billing'. Raised only under enforce."""

    def __init__(self, message: str, *, code: str):
        if code not in PAUSE_REASONS:
            raise ValueError(f'A billing refusal is one of {PAUSE_REASONS}.')
        super().__init__(message)
        self.message, self.code = message, code


class Admission(NamedTuple):
    """What check_upload answers while billing is on, and record_billable writes on the document's billable row: the
    practice's billing account (its primary key, lane BC's model), the price in force at upload (R4-2: the price
    charged), the method the document is paid by (BL S1: the method at upload decides) and the mode it was admitted
    under (record or enforce)."""
    account_id: Any
    price_cents: int
    method: str
    mode: str


# --- the one reader of the settings ---------------------------------------------------------------------------------

def _whole(value, *, least=0) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= least


def mode() -> str:
    """settings.BILLING: off, record or enforce (ImproperlyConfigured for anything else, which settings.py never
    gives)."""
    value = settings.BILLING
    if value not in settings.BILLING_MODES:
        raise ImproperlyConfigured('settings.BILLING must be off, record or enforce.')
    return value


def enabled() -> bool:
    """Whether billing is on (record or enforce): every hook's own first question, so that nothing is read while it is
    off."""
    return mode() != OFF


def enforced() -> bool:
    """Whether billing refuses (enforce)."""
    return mode() == ENFORCE


def price_cents() -> int:
    """The price of one document in US cents (settings.DOCUMENT_PRICE_CENTS, at least 1)."""
    value = settings.DOCUMENT_PRICE_CENTS
    if not _whole(value, least=1):
        raise ImproperlyConfigured('settings.DOCUMENT_PRICE_CENTS must be a whole number of cents, at least 1.')
    return value


def low_balance_documents() -> int:
    """How many documents' price the balance reads low below (settings.LOW_BALANCE_DOCUMENTS, at least 1)."""
    value = settings.LOW_BALANCE_DOCUMENTS
    if not _whole(value, least=1):
        raise ImproperlyConfigured('settings.LOW_BALANCE_DOCUMENTS must be a whole number, at least 1.')
    return value


def credit_tiers() -> tuple:
    """settings.BILLING_CREDIT_TIERS (R4-3): ((paid in total at least, credit limit), ...) in cents - a non-empty tuple
    of pairs of whole numbers, the first paid at 0, the paid amounts rising strictly and the limits never falling."""
    tiers = settings.BILLING_CREDIT_TIERS
    pairs = isinstance(tiers, tuple) and bool(tiers) and all(
        isinstance(pair, tuple) and len(pair) == 2 and _whole(pair[0]) and _whole(pair[1]) for pair in tiers)
    if not (pairs and tiers[0][0] == 0 and all(a[0] < b[0] and a[1] <= b[1] for a, b in zip(tiers, tiers[1:]))):
        raise ImproperlyConfigured('settings.BILLING_CREDIT_TIERS must be ((0, limit), (paid, limit), ...) in whole '
                                   'cents, paid rising from 0 and limits never falling.')
    return tiers


def credit_limit_for(paid_cents: int) -> int:
    """The credit limit a practice's tier gives (R4-3), by what it has paid in total in recorded payments (bonuses and
    refunds never count; lane BC sums them): the limit of the last tier whose paid amount it reached. An operator's own
    limit for the practice, when one is set, replaces it (lane BC's account field)."""
    if not _whole(paid_cents):
        raise ValueError('paid_cents is a whole number of cents, at least 0.')
    limit = 0
    for at_least, tier_limit in credit_tiers():
        if paid_cents >= at_least:
            limit = tier_limit
    return limit


def bill_due_days() -> int:
    value = settings.BILL_DUE_DAYS
    if not _whole(value, least=1):
        raise ImproperlyConfigured('settings.BILL_DUE_DAYS must be a whole number of days, at least 1.')
    return value


def bill_pause_days() -> int:
    value = settings.BILL_PAUSE_DAYS
    if not _whole(value, least=1):
        raise ImproperlyConfigured('settings.BILL_PAUSE_DAYS must be a whole number of days, at least 1.')
    return value


def funds_request_bounds() -> tuple:
    """(least, most) an owner's request to add funds may name, in cents (R4-5, BL S2): a multiple of the price between
    the two, both themselves multiples of it."""
    least, most, price = settings.FUNDS_REQUEST_MIN_CENTS, settings.FUNDS_REQUEST_MAX_CENTS, price_cents()
    if not (_whole(least, least=1) and _whole(most, least=1) and least <= most and least % price == 0
            and most % price == 0):
        raise ImproperlyConfigured('settings.FUNDS_REQUEST_MIN_CENTS and FUNDS_REQUEST_MAX_CENTS must be multiples of '
                                   'the price, the least first.')
    return least, most


# --- the money terms as dates (R4-4): every moment is UTC ------------------------------------------------------------

def bill_period(moment: datetime) -> date:
    """The monthly bill a charge made at ``moment`` (an aware datetime) goes on: the first day of its UTC month."""
    if not isinstance(moment, datetime) or moment.tzinfo is None:
        raise ValueError('moment is an aware datetime.')
    utc = moment.astimezone(dt_timezone.utc)
    return date(utc.year, utc.month, 1)


def _first_of_month(period) -> date:
    if not isinstance(period, date) or isinstance(period, datetime) or period.day != 1:
        raise ValueError('A bill period is the first day of a month (a date).')
    return period


def bill_closes_at(period: date) -> datetime:
    """The moment the bill of ``period`` closes: the first moment (00:00 UTC) of the next month."""
    period = _first_of_month(period)
    days = calendar.monthrange(period.year, period.month)[1]
    return datetime.combine(period + timedelta(days=days), dt_time(0), tzinfo=dt_timezone.utc)


def bill_due_on(period: date) -> date:
    """The day the bill of ``period`` is due (R4-4): BILL_DUE_DAYS after its month's last day (for November 2026, 15
    December 2026). A payment recorded on that day or before it is on time."""
    return (bill_closes_at(period) - timedelta(days=1)).date() + timedelta(days=bill_due_days())


def bill_pauses_on(period: date) -> date:
    """The day an unpaid bill of ``period`` pauses the practice's uploads (R4-4): BILL_PAUSE_DAYS after its due day (for
    November 2026, 30 December 2026). From its first moment (00:00 UTC) until the payment is recorded."""
    return bill_due_on(period) + timedelta(days=bill_pause_days())


# --- lane BC's figures and writers, which lane BS calls (CONTRACT section P2): stubs until lane BC lands ---------------
# Each stub raises NotImplementedError, so nothing built on it passes by accident. Every writer runs in its own
# transaction, takes the practice's account lock first, is idempotent through its row's unique key (a nonce, a client
# key or the document), writes its audit event (CONTRACT section A) and answers the row it wrote - or the row an
# earlier call with the same key wrote. A rule's refusal is ActRefused with one of ACT_REFUSALS.

LEDGER_PAGE = 50  # ledger rows a page: GET /api/billing and the console's account page
# LedgerEntry.kind, and CONTRACT J2's ledger_row.kind. "Every act is audited and listed in the ledger" (R4-5): a
# request to add funds and a credit limit change are each a row too, of amount 0 (CONTRACT S0-8)
DOCUMENT_CHARGE, NOT_CHARGED, PAYMENT, BONUS, REFUND, METHOD_CHANGED = (
    'document_charge', 'not_charged', 'payment', 'bonus', 'refund', 'method_changed')
FUNDS_REQUESTED, CREDIT_LIMIT_CHANGED = 'funds_requested', 'credit_limit_changed'
LEDGER_KINDS = (DOCUMENT_CHARGE, NOT_CHARGED, PAYMENT, BONUS, REFUND, METHOD_CHANGED, FUNDS_REQUESTED,
                CREDIT_LIMIT_CHANGED)
# How a recorded payment was received (R4-5): no card, no payment company
BANK_TRANSFER, CHECK = 'bank_transfer', 'check'
PAID_BY = {BANK_TRANSFER: 'Bank transfer', CHECK: 'Check'}
# An operator's acts: the amounts a bonus may be, and each act's reasons - a fixed key, and the sentence the practice
# reads with it (the plan's R4-7 wording: never "credit" in a sentence a practice reads)
BONUS_AMOUNTS = (800, 1600, 4000, 8000)
BONUS_REASONS = {'review_failed': 'A coding review failed or was wrong', 'service_down': 'The service was down or slow',
                 'welcome': 'A welcome bonus for a new practice', 'goodwill': 'A goodwill bonus'}
REFUND_REASONS = {'review_failed': 'A coding review failed or was wrong', 'service_down': 'The service was down or slow',
                  'uploaded_by_mistake': 'The practice uploaded it by mistake'}
CREDIT_LIMIT_REASONS = {'practice_asked': 'The practice asked for it', 'payment_history': 'Its payment history',
                        'late_payments': 'Its payments were late', 'closing': 'The practice is closing'}
# Why an act's rule refused it (ActRefused.code); lane BS answers each with its own sentence
ACT_REFUSALS = ('closed', 'amount', 'reason', 'same_method', 'not_charged', 'refunded', 'bill_paid', 'not_prepaid')


class ActRefused(Exception):
    """A billing act its rule refuses (the practice is closed, an amount or reason outside its list, the method it
    already has, a refund of a document never charged or already refunded, ...): ``code``, one of ACT_REFUSALS."""

    def __init__(self, code: str):
        if code not in ACT_REFUSALS:
            raise ValueError(f'An act is refused for one of {ACT_REFUSALS}.')
        super().__init__(code)
        self.code = code


class Bill(NamedTuple):
    """One monthly bill as both pages read it (CONTRACT J2's bill): its period (the month's first day), the documents
    and amount on it, what was paid against it, its state (open while its month runs; due once closed and unpaid; overdue
    from its pause day; paid once what was paid covers it), its due day and its pause day."""
    period: date
    documents: int
    amount_cents: int
    paid_cents: int
    state: str
    due_on: date
    pauses_on: date


BILL_STATES = ('open', 'due', 'overdue', 'paid')


class Figures(NamedTuple):
    """A practice's billing as lane BC computes it, which the session block, the billing page and the console read -
    never computed again by a page (CONTRACT J1 gives each field's meaning)."""
    method: str
    price_cents: int
    balance_cents: int
    held_cents: int
    credit_limit_cents: int
    credit_used_cents: int
    available_cents: Optional[int]
    documents_left: Optional[int]
    state: str
    paused: Optional[str]
    open_bill: Optional[Bill]
    unpaid_bill: Optional[Bill]
    paid_total_cents: int


def _lane_bc(name):
    raise NotImplementedError(f'studio.billing.{name} is lane BC\'s (CONTRACT section P2).')


def account_for(workspace, *, create: bool = False, lock: bool = False):
    """The practice's BillingAccount, or None when it has none; ``create`` makes it under its own lock (no data
    migration may), ``lock`` takes its row lock (inside a transaction: the lock every writer takes first)."""
    _lane_bc('account_for')


def figures(account, *, now: Optional[datetime] = None) -> Figures:
    """The account's Figures at ``now``, in at most two statements (the session block's budget)."""
    _lane_bc('figures')


def ledger_page(account, *, before: Optional[str] = None, limit: int = LEDGER_PAGE) -> tuple:
    """(one page of the account's ledger, newest first - LedgerEntry rows with the encounter loaded - and the cursor of
    the next page or None); ``before`` is a cursor this function gave (studio.paging's form)."""
    _lane_bc('ledger_page')


def bills(account, *, limit: int = 12) -> list:
    """The account's monthly bills, newest first, as Bill."""
    _lane_bc('bills')


def funds_requests(account, *, limit: int = 10) -> list:
    """The account's requests to add funds, newest first (FundsRequest rows)."""
    _lane_bc('funds_requests')


def request_funds(account, *, amount_cents: int, by, client_key) -> Any:
    """An owner's request to add funds (R4-5): a FundsRequest row and its funds_requested ledger row (amount 0),
    idempotent by (by, client_key); ActRefused('amount') outside funds_request_bounds or not a multiple of the price,
    ('not_prepaid') for a monthly account, ('closed')."""
    _lane_bc('request_funds')


def change_method(account, *, method: str, by, requested_by: str = '') -> Any:
    """How the practice pays from now on (an owner's act, or an operator's on an owner's request with ``requested_by``):
    its method_changed row; ActRefused('same_method'), ('closed')."""
    _lane_bc('change_method')


def record_payment(account, *, amount_cents: int, paid_by: str, reference: str, received_on: date, requested_by: str,
                   by, nonce, funds_request=None) -> Any:
    """An operator records a payment received (R4-5): its payment row - into the balance (repaying credit in use first),
    or against the oldest unpaid bill of a monthly account - idempotent by ``nonce``; it may name the funds request it
    answers. ActRefused('amount'), ('closed')."""
    _lane_bc('record_payment')


def give_bonus(account, *, amount_cents: int, reason: str, note: str, requested_by: str, by, nonce) -> Any:
    """An operator's bonus (one of BONUS_AMOUNTS, a BONUS_REASONS key, a note of at most 200 characters the practice
    reads): its bonus row, always into the balance; idempotent by ``nonce``. ActRefused('amount'), ('reason'),
    ('closed')."""
    _lane_bc('give_bonus')


def refund_document(account, *, entry, reason: str, requested_by: str, by, nonce) -> Any:
    """An operator's refund of one charged document (``entry``, its document_charge row): its refund row, the full
    stored price - into the balance, or off its bill while that bill is unpaid; once per charge. ActRefused
    ('not_charged'), ('refunded'), ('reason'), ('closed')."""
    _lane_bc('refund_document')


def set_credit_limit(account, *, limit_cents: Optional[int], reason: str, requested_by: str, by, nonce) -> Any:
    """An operator sets the practice's own credit limit (R4-3; 0 or more cents, or None for its tier's again), with a
    CREDIT_LIMIT_REASONS key: its credit_limit_changed ledger row (amount 0), audited as billing.credit_limit_changed;
    idempotent by ``nonce``. ActRefused('amount'), ('reason'), ('closed')."""
    _lane_bc('set_credit_limit')


# --- the hooks (lane BC's bodies; lane S0's stubs) -------------------------------------------------------------------

def settle_soon(encounter_id) -> None:
    """studio.state.refresh's hook (transaction.on_commit, while billing is on): settle the document's charge or its
    not-charged row. Lane BC: locks the account first, then reads the encounter's billable row and its rounds' three
    fields; idempotent; never raises into its caller (it logs the error's class and leaves the work to the sweep)."""
    return None


def check_upload(membership) -> Optional[Admission]:
    """studio.intake._create's hook, inside the upload's transaction: None while billing is off, reading nothing. Lane
    BC: the practice's billing account, made under its own lock when it has none yet (a data migration is refused),
    then locked; under enforce Refused (UPLOAD_PAUSED_* by the member's role) when uploads are paused; else the
    Admission record_billable writes."""
    if not enabled():
        return None
    return None


def record_billable(encounter, admission: Optional[Admission]) -> None:
    """studio.intake._create's hook, in the same transaction, before the first round is queued: the document's billable
    row from ``admission`` (nothing for None: billing off, or a document never billable). Lane BC's body."""
    if admission is None:
        return None
    return None


def restart_guard(encounter):
    """The hook of every path that starts a document's next round, around its call into studio.jobs or
    studio.decisions - studio.api.answers (answers, a change, a date correction: decisions.record_answers and
    record_changes), studio.api.resume, studio.api.retry and studio.operator.retry: a context manager.
    contextlib.nullcontext() while billing is off - no transaction, nothing read. Lane BC: a transaction holding the
    practice's account lock across the restart's commit (the account first, then the encounter, which the restart
    locks inside it), and under enforce Refused (RESTART_PAUSED) for a billable document not yet charged - none of its
    rounds written done - while uploads are paused, so its restart is checked as its upload was; a document one of
    whose rounds was written done is charged (or its charge row is on its way), and its later rounds are never
    refused. Review again of an earlier review is never billable, so it is never refused. A refusal of the call's own
    (decisions.Refused, jobs.Refused) passes through the guard unchanged."""
    return contextlib.nullcontext()


def sweep(now: Optional[datetime] = None) -> Optional[dict]:
    """studio.maintenance.billing_sweep's call, every tick while billing is on: the safety net of settle_soon (every
    billable document whose round ended with no row yet), and each monthly bill whose month closed. Lane BC's body
    answers its counts (ids and counts only)."""
    return None


def worker_start() -> None:
    """run_worker's hook, once as the worker starts: None while billing is off, reading nothing. Lane BC: the startup
    sweep. Never raises."""
    if not enabled():
        return None
    return None
