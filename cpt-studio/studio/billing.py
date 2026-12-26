"""Release 4 (the lead's R4-1 to R4-6, on the owner's D477-D479): billing - one flat price a document, paid from a prepaid
balance that may go below zero down to the practice's credit limit, or on a monthly bill, with every payment recorded
by an operator (no payment company: D478).

THIS MODULE IS LANE BC's. Lane S0 wrote it first, as the frozen contract the other lanes build against
(/home/claude/cpt-r4-20261130/s0/CONTRACT.md, section P): the one reader of the billing settings, the money terms as
dates, the refusal every caller answers, and the hooks the shared files call. Lane BC wrote the bodies: the hooks, the
figures and the writers. Their names, their signatures, what they answer while billing is off (nothing read, nothing
written, nothing refused) and the refusal's shape are S0's and unchanged.

The settings (cptstudio/settings.py's release 4 block), read here and nowhere else (tests/test_r4_scaffold.py reads the
source of studio/ and cptstudio/ to hold it): BILLING (off, record or enforce), DOCUMENT_PRICE_CENTS,
LOW_BALANCE_DOCUMENTS, BILLING_CREDIT_TIERS, BILL_DUE_DAYS, BILL_PAUSE_DAYS, FUNDS_REQUEST_MIN_CENTS and
FUNDS_REQUEST_MAX_CENTS. A value cptstudio/settings.py never gives - only an override in a test could - is refused
here with ImproperlyConfigured, as studio.features refuses its own.

The hooks, each named with its caller (lane S0 made every call; no other lane edits those lines):

    settle_soon(encounter_id)                studio.state.refresh, by transaction.on_commit after the refresh's
                                             outermost commit - outside the encounter's lock - and only while billing
                                             is on (the hook registers nothing while it is off): settles the document's
                                             charge, or its not-charged rows, from its rounds' state, number and
                                             finished_at - a charged document's returns before any lock, having
                                             nothing more to write (refutation BC-r4-1-0). Never raises into its
                                             caller.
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
                                             billing is off (no transaction, nothing read); else a transaction holding
                                             the account's lock across the restart's commit for a billable document
                                             not yet charged (no other is refused or has its hold moved by a restart,
                                             so no other takes the lock: refutation BC-r4-1-0), and under enforce
                                             Refused for a billable document not yet charged by its own method's rule
                                             at its stored price (PLAN R4-14 as BC reads it, NEEDS 1.11, 2.5): a bill
                                             overdue, either method; a prepaid document's price not covered by what is
                                             available, its own hold aside - so a pay-as-you-go document, or a prepaid
                                             one its stored price still covers, is admitted though the practice's
                                             uploads are paused for funds (refutation BC-r4-2-1).
    sweep(now=None)                          studio.maintenance.billing_sweep, every tick of the worker (60 s): the
                                             safety net of settle_soon, the monthly bills whose month closed, and the
                                             bills that became overdue. None while billing is off (the caller asks
                                             enabled() first).
    worker_start()                           studio/management/commands/run_worker.py, once as the worker starts:
                                             the startup sweep (what a switch-back window or a stopped worker left).
                                             None while billing is off. Never raises.

The money rules (CONTRACT P2, the lead's R4-2 to R4-4, BL section 3.1 with S1-S11):

- **The charge.** A billable document is charged its stored price once, when the first of its rounds to be written done
  is written done, whatever its number or what it holds (codes, questions or none found). Every failed or cancelled
  round before that writes one not-charged row (amount 0: failed, stopped by a member, or interrupted) - a round
  cancelled and then resumed keeps its first run's end, from the code jobs made in its life, whenever its settle ran
  and whatever the round is now (refutation BC-r3-2-0). Later rounds are free and write nothing. A document with no
  BillableDocument is never charged. A document destroyed before its
  charge row was written is charged all the same, from the coding.round_done audit row its disposal kept
  (refutations BC-r2-0-0, BC-r2-1-0, BC-r2-3-2); a not-charged row it never got stays unwritten (its ending went
  with its rounds and jobs - amount 0, no money).
- **The hold** (a document uploaded under prepaid): its price while it is not charged and its latest round is queued or
  running, or one of its rounds is written done and waiting for its charge row, whatever a later round did (the charge
  is owed from that done write: refutation BC-r1-0-0), its rounds deleted by a destruction too (the kept audit row:
  BC-r2-3-2). available = balance - held + credit limit (prepaid); credit used = max(0, held - balance), never
  capped. A prepaid document's charge comes from the balance, which may go below zero.
- **Monthly** (a document uploaded under pay as you go): its charge comes from the balance when what the balance holds
  beyond the prepaid holds covers the price, else it goes on the bill of the UTC month its round finished in while that
  month runs - and once that month has ended (its bill closed by the clock, R4-4), or its bill's row is written, on the
  bill of the month the charge is written in, at the charge's own moment: a closed bill never grows.
- **Money moves only through the ledger.** balance = the amounts not on a bill; a bill = the amounts on it. A payment
  first repays the credit in use (a balance below zero, for either method: R4-3's "its next payment repays the credit
  first"), then goes against the account's bills still owed (the current month's included) in the order they pause
  uploads - the oldest first unless a reversal moved a pause day (round 1, INT-r1-1-2) - up to what each owes, and
  the rest into the balance; a refund of a charge on a bill comes off that bill up to what it still
  owes, and the rest into the balance. So no bill is ever paid beyond what it asked, no credit used is left unasked
  for once a later bill is due, and no cent is lost or made. A bonus (always into the balance: BL R12) and the part of
  a refund beyond its own bill never pay another bill still owed - a bill is paid only by payments recorded against
  it (CONTRACT P2) - so a practice may be paused bill_overdue while its balance holds what that bill owes, until the
  payment is recorded (R4-4); the balance then pays its next documents first (refutation BC-r5-1-1; NEEDS 2.9, the
  lead's to keep or change).
- **A reversal** (the lead's R4-19, with the owner's D509): an operator reverses one recorded payment (all its parts)
  or one bonus, in full, at most once, with a reason its kind allows - each part taken back whole from where its money
  now is, in one row or two naming the part (LedgerEntry.reverses: at most one row a part on its bill and one in the
  balance) - a part in the balance from the balance; a part on a bill first from the balance, up to the payment's money
  there (_moved: what refunds of that bill's charges written once the payment was recorded put there and the balance
  still holds - a document charged from it to pay as you go spends other money first and the payment's own last, and
  its refund gives back what it spent; the payment's money that no such document spent covers credit in use, which
  other money coming in repays first: round 2, INT-r2-0-0 and INT-r2-1-0; round 3, INT-r3-0-0 to INT-r3-2-0) and what
  the balance holds above zero once the act's own balance parts are taken, less the credit they repaid, which never sat
  above zero (_repaid, up to what refunds of its bills' charges put there since it; round 2, INT-r2-0-1 and INT-r2-1-1;
  round 3, INT-r3-1-2), with the payment's money that covers credit in use (taken back, that credit is in use again),
  then from the bill up to what it shows paid, any rest from the balance (_takes; round 1, INT-r1-0-0 and INT-r1-1-1: a
  refund that met the bill paid had put the payment's money in the balance, and the reversal made the bill owe it
  again beside it). So a bill it paid owes again, credit it repaid is in use again, a bonus is taken back even if
  spent, and a refund between them leaves the practice's money net as it would be without the payment - and, while
  the refund's money is still in the balance, the bill and the balance too (once a document charged from the balance
  spent that money, the debt goes back on the bill the payment paid, which need not be the bill the spending document
  would have gone on; and money another payment put where it was recorded stays there). What was paid in total (the
  credit tier) is the payment rows' sum, so
  a reversed payment counts nothing. A bill a reversal made owe again - after it was paid, or before its pause day (as
  an earlier reopening moved it) while it still owed (the row's reopens; round 1, INT-r1-1-3; round 2, INT-r2-2-1) -
  pauses uploads from the later of its own pause day
  and that reversal's date plus BILL_PAUSE_DAYS; its due day is unchanged, and a reversal on a bill on or past its
  pause day while it owed moves no pause day (a pause it reached stands). A reversal is never itself reversed (a mistaken one is corrected by recording the payment again), and a charge, a
  refund or any other row is never reversed. reversal() is the reverse form's preview of all of it.
- **A closed practice's money** (the lead's R4-20, amending CONTRACT P2's "changes by no act"): its payment is recorded
  up to what it still owes (its balance below zero and its bills still owed) and refused 'closed' beyond; a charge
  written after its close is refundable, any other refused 'closed'; its payments and bonuses are reversible; a bonus,
  a credit limit, a funds request and a method change stay refused 'closed', and the coding path starts nothing for it.
- **Paused**: a bill closed, unpaid, from its pause day (any method) - any such bill, since a reversal can move an
  older bill's day past a newer one's - or a prepaid account whose available is below the price. Under enforce an
  upload is refused while paused. A restart of a document not yet charged (none of its rounds written done) is
  judged by the rules of its own method at its stored price and without its own hold: refused while a
  bill is overdue (either method), and a prepaid document's while what is available, its own hold aside, is below its
  stored price - which may refuse it while uploads are open (a prepaid document after a switch to pay as you go, or a
  price change), with its own sentence, RESTART_PREPAID_SHORT, and code 'funds', and may admit it while uploads are
  paused for funds: a document uploaded under pay as you go (its method has no funds rule; its charge goes on its bill
  or comes from the balance), or a prepaid one stored below a since-raised price that what is available still covers
  (refutation BC-r4-2-1: PLAN R4-14's and CONTRACT P1's "refused while paused" read both directions; NEEDS 1.11, 2.5
  are the lead's). A closed practice's restart meets the coding path's own
  closed refusal first.
- **Lock order**: the account's row first, then the encounter's, and - at the commit - the practice's row (KEY SHARE:
  an audit row's workspace key is deferred); never inside the coding path (the charge runs after the round's commit).
  The practice's row stays last because decisions._locked takes the encounter, then the practice: a settle that took
  the practice before the encounter deadlocked every member's decision on the document it settled (refutation
  BC-r2-1-1). A whole-practice destruction (the practice, then its encounters) can still meet a settle of that
  practice in a deadlock; Postgres then rolls one of them back whole - the destruction (NotDestroyed: run it again)
  or the settle (logged; the sweep settles it, a destroyed document from its kept audit row). The six writers (an
  operator's or an owner's act) read a practice found open again under its row's lock, taken after the account's -
  FOR NO KEY UPDATE, a refund its charge's encounter first (_closed_now) - so an act and the practice's close are
  ordered (refutation BC-r3-1-0); a practice found closed by the plain read is closed for good (closed_at is set
  once), so an act R4-20 allows it takes no practice or encounter row lock, and a reversal reads no closed_at at all.
  The settle of a charged document, and the restart guard of a document charged or written done, take no lock
  at all (refutation BC-r4-1-0): only such a document has a report to make, whose row
  studio.exports.create holds across the render, and the account held while waiting on that row held every upload,
  restart, act and settle of the practice for the render (release 1's UP-4).

D358 and D461: nothing here reads a note's meaning or changes a code a coding review returned. Billing reads three
fields of a round - state, number and finished_at - and nothing else of it, and it never writes a round. It reads no
code, diagnosis, question, quote, answer or result, of a document's own row only its id, practice and tombstone - and,
for a ledger page, the title J2 shows (DOCUMENT_COLUMNS, PAGE_DOCUMENT_COLUMNS: refutation BC-r3-3-8) - and nothing
from studio.fable. tests/test_billing_core.SourceRuleTests holds the names its source uses - the eleven models it may
name, and no other model of studio however named (refutation BC-r4-3-0), and its one statement written by hand, the
key lock (BC-r4-1-1) - and RoundColumnsTests every table and column its statements compile, each table named (a round's,
a code job's, an audit row's and a document's columns held to their few; refutation BC-r4-3-0), and every table its own
code writes - its five and its audit rows, never a round (refutation BC-r4-3-1) - the settle's monthly charge and the
sweep's bills among what it drives (refutation BC-r4-3-2). To
tell a member's Stop from an interruption, and a resumed round's first end, it reads when the encounter's code jobs
were made and which carry a stop request (Job.created_at and stop_requested_at), which studio.jobs writes - no field of
a round: a round's Stop is a stop request on a code job made in its life, and a second code job made in its life is a
Resume's. For a
destroyed document, whose rounds and jobs its disposal deleted, it reads the event, encounter and time of the
coding.round_done audit rows the disposal kept - never their data (the round's counts) - an audit row, no field of a
round (RoundColumnsTests holds those columns too). Money is integer cents in US dollars; no float, and no AI cost
(spend.py's Decimal) enters a billing figure.

Imports: this module imports studio.models and studio.audit at its top, and studio.paging inside a function; never
studio.api, studio.customer, studio.intake, studio.operator, studio.console, studio.views, studio.maintenance,
studio.billing_api, studio.billing_console, studio.jobs, studio.state or anything under studio.fable - several of those
import this module.
"""
from __future__ import annotations

import calendar
import contextlib
import logging
import re
import uuid
from datetime import date, datetime, time as dt_time, timedelta, timezone as dt_timezone
from typing import Any, NamedTuple, Optional

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured, ValidationError
from django.db import connection, transaction
from django.db.models import Count, Exists, F, Max, OuterRef, Q, Subquery, Sum
from django.utils import timezone

from . import audit, models

log = logging.getLogger(__name__)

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
# A restart refused by the document's own rule while the practice's uploads are open (refutation BC-r1-2-0): a document
# uploaded on a prepaid balance is judged at its stored price by its prepaid rules, after a switch to pay as you go or
# a price change too - so the practice-wide "are paused" would be untrue beside its own figures
RESTART_PREPAID_SHORT = ('This document was uploaded on a prepaid balance, and what is available there is below the '
                         'price it was uploaded at. It can be retried once CPT Studio records a payment.')
# The operator's retry of such a document (studio.operator.ERRORS['billing']): true whichever rule refused it
OPERATOR_RESTART_REFUSED = ("Not retried: this practice's uploads are paused, or what its prepaid balance has "
                            "available is below the price this document was uploaded at, until a payment is recorded "
                            "or its credit limit is raised.")


class Refused(Exception):
    """A billing refusal: ``message``, the sentence the member (or the operator) reads, and ``code``, why - one of
    PAUSE_REASONS (the session block's 'paused' for an upload's refusal; a restart refused by its document's own rule
    while uploads are open carries 'funds' with RESTART_PREPAID_SHORT). studio.api.api_view answers it 409 {"error":
    message, "details": {"billing": code}}; studio.operator's retry answers it by its refusal code 'billing'. Raised
    only under enforce."""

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


# --- the figures' and the writers' fixed lists and shapes (CONTRACT section P2) -----------------------------------------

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
# An operator's reversal of one recorded payment or one bonus, in full (the lead's R4-19, with the owner's D509): its
# fixed reasons and their words, and the reasons each kind may be reversed for - a payment entered in error (a wrong
# amount, a repeat entry, the wrong practice) or returned unpaid (a bounced check, a returned transfer); a bonus entered
# in error only. One audit event an act, by the kind it reverses
ENTERED_IN_ERROR, RETURNED_UNPAID = 'entered_in_error', 'returned_unpaid'
REVERSAL_REASONS = {ENTERED_IN_ERROR: 'Entered in error',
                    RETURNED_UNPAID: 'Returned unpaid (the check or transfer did not clear)'}
REVERSIBLE = {PAYMENT: (ENTERED_IN_ERROR, RETURNED_UNPAID), BONUS: (ENTERED_IN_ERROR,)}
REVERSED_EVENTS = {PAYMENT: 'billing.payment_reversed', BONUS: 'billing.bonus_reversed'}
# Why an act's rule refused it (ActRefused.code); lane BS answers each with its own sentence. 'reversed': a payment or
# bonus reversed already; 'not_reversible': no recorded payment or bonus of the practice (a charge, a refund, any other
# row, a reversal itself, another practice's or none) - R4-19
ACT_REFUSALS = ('closed', 'amount', 'reason', 'same_method', 'not_charged', 'refunded', 'bill_paid', 'not_prepaid',
                'reversed', 'not_reversible')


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
    from its pause day; paid once what was paid covers it), its due day and its pause day - for a bill a reversal made
    owe again, the later of its own and the newest such reversal's date plus BILL_PAUSE_DAYS (R4-19, D509 9: no
    surprise pause; its due day is unchanged)."""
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


class Take(NamedTuple):
    """One row a reversal writes (R4-19; round 1 of the integration's refutation, INT-r1-0-0 and INT-r1-1-1): of one
    part of the reversed act (``part``, its row), the cents it takes back and from where - the part's own bill
    (``on_bill``, ``bill_period``) or the balance (on_bill False, no period). A part is taken back whole, in one row or
    two: one from its bill and one from the balance. ``pk`` and ``kind`` are the part's."""
    part: Any
    amount_cents: int
    on_bill: bool
    bill_period: Optional[date]

    @property
    def pk(self):
        return self.part.pk

    @property
    def kind(self):
        return self.part.kind


class Reversal(NamedTuple):
    """What reversing a recorded payment or a bonus would do (R4-19, D509 7: the reverse form shows it before the act):
    its kind, the act's first row, its whole amount, its takes (``parts``: each Take - the cents it takes back of a part
    and from where, its bill or the balance: _takes), the reasons its kind allows, the practice's Figures now and once
    it is reversed, and each bill it makes owe again as that bill will then read (owed again, its pause day moved to no
    sooner than the reversal's date plus the pause days)."""
    kind: str
    entry: Any
    amount_cents: int
    parts: list
    reasons: tuple
    before: Figures
    after: Figures
    bills: list

# --- lane BC's internals ---------------------------------------------------------------------------------------------

Round = models.CodingRound
# A prepaid document is held while it is not charged and its latest round is one of these - or while one of its rounds
# is written done and waiting for its charge row, whatever a later round did (_held_documents), which closes the race
# between the round's done write and the charge, and keeps the hold of a charge owed while it waits
HELD_STATES = (Round.QUEUED, Round.RUNNING)
ENDED_STATES = (Round.FAILED, Round.CANCELLED)
# How a not-charged row's round ended (its reason key; CONTRACT J2's three sentences)
FAILED_ENDING, STOPPED_ENDING, INTERRUPTED_ENDING = 'failed', 'stopped', 'interrupted'
NOT_CHARGED_ENDINGS = (FAILED_ENDING, STOPPED_ENDING, INTERRUPTED_ENDING)
SYSTEM = 'system'
CODE_JOB = 'code'  # studio.jobs.CODE, the coding stage's Job.kind (this module never imports studio.jobs)
# Backstops against a typed amount far beyond any real one (a slip of the keyboard): an operator's payment and an
# operator's own credit limit, in cents ($100,000). Not a rule of the owner's: an amount above it is refused 'amount'.
PAYMENT_MAX_CENTS = CREDIT_LIMIT_MAX_CENTS = 10_000_000
REQUESTED_BY_CHARS, NOTE_CHARS = 120, 200
# A payment's reference (CONTRACT M): at most 60 of letters, digits, spaces and . _ : / # -, with at least one digit
REFERENCE_RE = re.compile(r'[A-Za-z0-9 ._:/#-]{1,60}')
SWEEP_DOCUMENTS = 500  # billable documents the sweep settles a tick, oldest first; the next tick takes the rest
OVERDUE_LOOKBACK_DAYS = 31  # the sweep records a bill's overdue event within this many days of its pause day
# studio.jobs' audit event of a round written done (both of its done writes record it). A disposal deletes a destroyed
# document's rounds and jobs and keeps its audit rows (OWNER DECISION D25; disposal.KEPT_MODELS), so for a tombstone
# this row is its done round's only trace: a billable document destroyed after its first review finished and before
# its charge row was written - billing off, release 3 serving after a switch-back, its settle failing until the next
# sweep, or a settle waiting on the account's lock - stays held and is charged (refutations BC-r2-0-0, BC-r2-1-0,
# BC-r2-3-2). Of the row billing reads its event, its encounter and its time; never its data.
ROUND_DONE_EVENT = 'coding.round_done'
# studio.bulk's: a person left a bulk upload out before its round 1 - it is not coded unless a person brings it back,
# and its hold ends until then (_held_documents)
LEFT_OUT_EVENT = 'encounter.left_out'
# ... and brought it back (studio.bulk.bring_back, the lead's D820 Q2): it waits for its date again, held again - the
# latest of the two rows decides (_held_documents), by the order they were written in, never their stamps (the lead's
# D827 (C), R18-MONEY-2)
BROUGHT_BACK_EVENT = 'encounter.brought_back'


def _utc(moment: Optional[datetime]) -> datetime:
    moment = moment or timezone.now()
    if not isinstance(moment, datetime) or moment.tzinfo is None:
        raise ValueError('A moment is an aware datetime.')
    return moment.astimezone(dt_timezone.utc)


def _uuid(value) -> str:
    """A client key or a form nonce, as its canonical text (ValueError when it is not a UUID)."""
    if isinstance(value, uuid.UUID):
        return str(value)
    if not isinstance(value, str):
        raise ValueError('A key is a UUID.')
    return str(uuid.UUID(value))


def _requested_by(value, *, required=True) -> str:
    """Who at the practice asked (an operator's act): at most REQUESTED_BY_CHARS, no control character; ValueError when
    it is missing (and required) or malformed - the console asks for it before it calls."""
    text = value.strip() if isinstance(value, str) else ''
    if (required and not text) or len(text) > REQUESTED_BY_CHARS or any(ord(ch) < 32 or ord(ch) == 127 for ch in text):
        raise ValueError('Requested by is required, at most 120 characters.')
    return text


def _actor_kind(actor) -> str:
    if actor is None:
        return SYSTEM
    return getattr(actor, 'actor_kind', None) or SYSTEM


def _new(account) -> bool:
    """Whether ``account`` is no saved account: None, or an instance never written (a practice with no account yet)."""
    return account is None or account._state.adding


def _locked(account):
    """The account's row (``account`` or its id), locked (FOR UPDATE), with its practice as ``practice`` (its id and
    closed_at): every writer's first statements."""
    locked = models.BillingAccount.objects.select_for_update().get(pk=getattr(account, 'pk', account))
    locked.practice = models.Workspace.objects.only('id', 'closed_at').get(pk=locked.workspace_id)
    return locked


# The class of a writer's key lock (pg_advisory_xact_lock's first key; the second is the key's hashtext): two int4 keys,
# a space apart from the single bigint keys studio.jobs, studio.maintenance and studio.console lock
KEY_LOCK_CLASS = 0x424B
KEY_LOCK_SQL = 'SELECT pg_advisory_xact_lock(%s, hashtext(%s))'


def _key_locked(key: str) -> None:
    """Lock ``key`` - a writer's idem_key, or an owner's funds-request key - until the act's commit (refutation
    BC-r4-1-1). A key is unique across every practice, but its writer read it under its own account's lock only, so two
    acts on two practices with one key both read it free, and the second INSERT met the unique index: IntegrityError,
    never the ValueError a key of another act is answered with. Taken after the account's lock and before the key's
    read, it makes the read and the INSERT one decision: the second act waits for the first's commit and reads its
    row. Billing's only statement written by hand (SourceRuleTests holds it)."""
    with connection.cursor() as cursor:
        cursor.execute(KEY_LOCK_SQL, [KEY_LOCK_CLASS, key])


def _refresh_instance(account, locked) -> None:
    """Copy what a writer changed onto the caller's instance, so it reads the row as it now is."""
    for name in ('method', 'method_changed_at', 'credit_limit_cents', 'credit_limit_set_at', 'credit_limit_set_by_id'):
        setattr(account, name, getattr(locked, name))


def _write(account, *, kind: str, amount_cents: int, idem_key: str, actor=None, **fields):
    return models.LedgerEntry.objects.create(account=account, kind=kind, amount_cents=amount_cents, idem_key=idem_key,
                                             actor_id=getattr(actor, 'pk', None), actor_kind=_actor_kind(actor),
                                             **fields)


def _replayed(idem_key: str, account, kind: str, **act):
    """The row an earlier call with this key wrote (the same act posted twice), or None. A key that names another
    account's or another kind's row, or a row whose fields are not ``act``'s - the key reused for another act: another
    amount, way, reference, day, reason, note, limit, request, Requested by or operator (refutation BC-r1-0-5: it was
    answered as the earlier act, and the money of the second never entered the ledger) - is no replay: ValueError."""
    found = models.LedgerEntry.objects.filter(idem_key=idem_key).first()
    if found is not None and (found.account_id != account.pk or found.kind != kind
                              or any(getattr(found, name) != value for name, value in act.items())):
        raise ValueError('That key names another act.')
    if found is not None:
        found.replayed = True
    return found


def _ledger_groups(account_id, *, held: bool = False) -> list:
    """One statement: the account's ledger summed by (on a bill, the bill's month) - each group's total, its payments
    (a reversed payment's reversal rows among them, below zero: what was paid is net of reversals, R4-19), its charges'
    stored prices and the stored prices of the charges its refund rows refund, its charge and refund rows counted, and
    the time of its newest reversal row that made it owe again after it was paid, or before its pause day while it
    owed ('reopened': such a bill pauses no sooner than that day plus the pause days, D509 9); with ``held``, each group also carries the account's hold
    ('held'), read in this same
    statement - one snapshot, so a charge committed between two reads is never counted both held and charged, nor
    neither (refutation BC-r1-1-2)."""
    query = (models.LedgerEntry.objects.filter(account_id=account_id).order_by().values('on_bill', 'bill_period')
             .annotate(total=Sum('amount_cents'), paid=Sum('amount_cents', filter=Q(kind=PAYMENT)),
                       charged=Sum('amount_cents', filter=Q(kind=DOCUMENT_CHARGE)),
                       refunded=Sum('refund_of__amount_cents', filter=Q(kind=REFUND)),
                       charges=Count('id', filter=Q(kind=DOCUMENT_CHARGE)),
                       refunds=Count('id', filter=Q(kind=REFUND)),
                       reopened=Max('created_at', filter=Q(reopens=True))))
    if held:
        query = query.annotate(held=Subquery(_held_documents(account_id).order_by().values('account_id')
                                             .annotate(total=Sum('price_cents')).values('total')))
    return list(query)


def _destroyed_done(encounter_id=None):
    """A destroyed document's done rounds as the audit rows its disposal kept record them (ROUND_DONE_EVENT): of
    ``encounter_id``, else of the outer query's encounter; tombstones only - a live document's rounds are its own
    record. Reads an audit row's event, encounter and time, and its encounter's destroyed_at."""
    return models.AuditEvent.objects.filter(
        encounter_id=OuterRef('encounter_id') if encounter_id is None else encounter_id, event=ROUND_DONE_EVENT,
        encounter__destroyed_at__isnull=False)


def _held_documents(account_id):
    """The account's held documents (CONTRACT P2's hold): uploaded under prepaid, not charged, and either the latest
    round queued or running, or one of its rounds written done and waiting for its charge row - whatever a later round
    did, since the charge is owed from the first done write (refutation BC-r1-0-0: a document whose done round's charge
    row was not yet written lost its hold once a later round failed, admitting an upload past the credit limit) - its
    rounds deleted by a destruction too, through the done round's kept audit row (refutation BC-r2-3-2: the hold ended
    at the destruction, with no charge). Reads each round's state and number only.

    The bulk upload (studio.bulk): a document uploaded with no round - its date of service is read, or waits for a
    person, before its round 1 is made - is held from its upload, as a one-file upload is from the round its upload
    queues, so a batch's every upload is admitted against what the ones before it hold (R4-3): while it has no round,
    is not destroyed (a tombstone's rounds went with it: its done round's kept audit row holds it, above) and it is not
    left out now: no LEFT_OUT_EVENT audit row names it with no BROUGHT_BACK_EVENT row after it (a person left it out: it
    holds nothing - until a person brings it back, when it waits for its date again and is held again: the latest of the
    two rows decides, the lead's D820 Q2 (4); a row is immutable, so a bring-back cannot end the leave-out's) - "after" in
    the order the rows were written in, never by their stamps (the lead's D827 (C), R18-MONEY-2: a bring-back stamped
    before its leave-out by a host clock stepped back, or both stamped alike, held nothing; a leave-out stamped before
    the bring-back it follows held the file for good). A document's rows of the two alternate, its first a leave-out (a
    leave-out needs a waiting document and a bring-back a left-out one, each checked under the document's lock in the
    transaction that writes its row: studio.bulk), so its latest is a leave-out exactly when it has more leave-out rows
    than bring-back rows - counted, so its rows' event and encounter are all this reads of them. Today every other
    billable document has a round from its upload's own transaction, so the rule reaches no document of the one-file
    upload. Reads an audit row's event, encounter and time, and a document's tombstone, as above."""
    latest = (Round.objects.filter(encounter_id=OuterRef('encounter_id')).order_by('-number').values('state')[:1])
    done = Round.objects.filter(encounter_id=OuterRef('encounter_id'), state=Round.DONE)  # its charge is owed
    charged = models.LedgerEntry.objects.filter(kind=DOCUMENT_CHARGE, encounter_id=OuterRef('encounter_id'))
    any_round = Round.objects.filter(encounter_id=OuterRef('encounter_id'))
    left_out = (models.AuditEvent.objects.filter(encounter_id=OuterRef('encounter_id'),
                                                 event__in=(LEFT_OUT_EVENT, BROUGHT_BACK_EVENT))
                .order_by().values('encounter_id')
                .annotate(lefts=Count('event', filter=Q(event=LEFT_OUT_EVENT)), backs=Count('event', filter=Q(event=BROUGHT_BACK_EVENT)))
                .filter(lefts__gt=F('backs')))
    waiting = Q(encounter__destroyed_at__isnull=True) & ~Exists(any_round) & ~Exists(left_out)
    return (models.BillableDocument.objects.filter(account_id=account_id, method_at_upload=PREPAID)
            .annotate(latest_state=Subquery(latest))
            .filter(Q(latest_state__in=HELD_STATES) | Exists(done) | Exists(_destroyed_done()) | waiting)
            .filter(~Exists(charged)))


def _held_cents(account_id) -> int:
    return _held_documents(account_id).aggregate(total=Sum('price_cents'))['total'] or 0


def _held_with(groups, held_before: int) -> int:
    """The hold read in the ledger's own statement (_ledger_groups(held=True)); for a ledger with no row yet, the hold
    read in the statement before it - a ledger row is never updated or deleted, so a ledger empty at the second read
    was empty at the first: nothing was charged between the two."""
    return (groups[0]['held'] or 0) if groups else held_before


def _pauses_on(period: date, reopened: Optional[datetime] = None) -> date:
    """The day an unpaid bill of ``period`` pauses uploads: its own (bill_pauses_on), or - when a reversal made it owe
    again, the newest at ``reopened`` (_reopens: after it had been paid, or before its pause day while it owed) - the
    later of its own and that reversal's date (UTC) plus BILL_PAUSE_DAYS (the owner's D509, 9: a bill that owes again
    because of a reversal does not pause uploads sooner; its due day is unchanged). A reversal on a bill on or past its
    pause day while it still owed reopens nothing: a pause it had reached stands (a correction never lifts it)."""
    pauses = bill_pauses_on(period)
    if reopened is not None:
        pauses = max(pauses, _utc(reopened).date() + timedelta(days=bill_pause_days()))
    return pauses


def _bill(period: date, documents: int, amount: int, paid: int, now: datetime,
          reopened: Optional[datetime] = None) -> Bill:
    """A bill's state at ``now``: open while its month runs; then paid once what was paid covers it; else overdue from
    its pause day (_pauses_on: a reversal's ``reopened`` may move it later); else due."""
    due, pauses = bill_due_on(period), _pauses_on(period, reopened)
    if now < bill_closes_at(period):
        state = 'open'
    elif paid >= amount:
        state = 'paid'
    elif now.date() >= pauses:
        state = 'overdue'
    else:
        state = 'due'
    return Bill(period, max(documents, 0), amount, paid, state, due, pauses)


def _bills_of(groups, now) -> dict:
    """{period: Bill} of the on-bill groups: what a bill asks is the stored prices of its charges less the stored prices
    of the charges refunded on it, so its documents and its amount agree - a refund split off a part-paid bill included
    (refutation BC-r1-0-4: one $8 document read "billed $12.00"); what was paid against it is what it asks less what
    it still owes (the ledger's total), so the part of a payment a split refund moved into the balance is the
    balance's. A split refund's on-bill part is its first row, on its charge's own bill: one refunded charge each."""
    found = {}
    for group in groups:
        if group['on_bill']:
            asked = (group['refunded'] or 0) - (group['charged'] or 0)
            found[group['bill_period']] = _bill(group['bill_period'], group['charges'] - group['refunds'],
                                                asked, asked + (group['total'] or 0), now, group.get('reopened'))
    return found


def _figures(account, groups, held: int, now: datetime) -> Figures:
    price, method = price_cents(), PREPAID if account is None else account.method
    balance = sum(group['total'] or 0 for group in groups if not group['on_bill'])
    paid_total = sum(group['paid'] or 0 for group in groups)
    own_limit = None if account is None else account.credit_limit_cents
    limit = own_limit if own_limit is not None else credit_limit_for(paid_total)
    credit_used = max(0, held - balance)
    available = documents_left = None
    if method == PREPAID:
        available = balance - held + limit
        documents_left = max(available, 0) // price
    found = _bills_of(groups, now)
    current = bill_period(now)
    open_bill = found.get(current)
    if open_bill is None and method == MONTHLY:
        open_bill = _bill(current, 0, 0, 0, now)
    unpaid = sorted((bill for period, bill in found.items() if period < current and bill.paid_cents < bill.amount_cents),
                    key=lambda bill: (bill.pauses_on, bill.period))
    # any closed bill still owing past its pause day pauses uploads - with a reversal (R4-19, D509 9) an older bill can
    # pause later than a newer one, so the oldest unpaid bill no longer stands for them all. The bill named is the one
    # that pauses first (its pause day, then its month: round 1, INT-r1-1-2 - the oldest had been named, a reopened
    # bill pausing after a newer one, and a payment of what it named paid it while the newer one paused uploads): every
    # bill past its pause day comes before every other, so it is the first of those; the oldest whenever no reversal
    # moved a pause day (CONTRACT J1's)
    overdue = [bill for bill in unpaid if now.date() >= bill.pauses_on]
    unpaid_bill = overdue[0] if overdue else unpaid[0] if unpaid else None
    paused = None
    if overdue:
        paused = BILL_OVERDUE
    elif method == PREPAID and available < price:
        paused = NO_FUNDS
    if paused:
        state = PAUSED
    elif method == PREPAID and documents_left < low_balance_documents():
        state = LOW
    else:
        state = OK
    return Figures(method, price, balance, held, limit, credit_used, available, documents_left, state, paused,
                   open_bill, unpaid_bill, paid_total)


def _owed(groups) -> list:
    """[(period, what the bill still owes)] of the bills in ``groups`` (_ledger_groups) that owe anything, in the order
    they pause uploads - each one's pause day (a reversal's reopening may move it, D509 9), then its month: so a
    payment pays first the bill that pauses first (round 1, INT-r1-1-2), and the oldest first whenever no reversal moved
    a pause day (a bill's own pause day rises with its month)."""
    return [(period, owed) for _pauses, period, owed in sorted(
        (_pauses_on(group['bill_period'], group.get('reopened')), group['bill_period'], -(group['total'] or 0))
        for group in groups if group['on_bill'] and (group['total'] or 0) < 0)]


def _owes(groups) -> int:
    """What the practice still owes, from its ledger groups: its balance below zero (credit in use, either method) and
    every bill's amount still owed, the current month's included - the most a closed practice's payment may be (R4-20).
    A hold is not owed yet."""
    balance = sum(group['total'] or 0 for group in groups if not group['on_bill'])
    return max(0, -balance) + sum(owed for _period, owed in _owed(groups))


def _outstanding(account_id) -> list:
    """[(period, what the bill still owes)] of the account's bills that owe anything, in the order they pause
    (_owed)."""
    return _owed(_ledger_groups(account_id))


def _closed(locked) -> bool:
    return locked.practice.closed_at is not None


def _closed_now(locked, encounter_id=None) -> bool:
    """A writer's closed check (refutation BC-r3-1-0), after the plain one of _locked found the practice open: its
    closed_at read again under the practice's row lock, taken after the account's. disposal.close locks that row FOR
    UPDATE and never takes the account's lock, so a writer that read closed_at plainly before the close's commit wrote
    into the closed practice. FOR NO KEY UPDATE: a close begun first is waited for and its closed_at read here (READ
    COMMITTED re-reads the row it waited for), a close begun later waits for this act's commit, and a commit's KEY SHARE
    (a row written with a foreign key to the practice) is never blocked by it. A refund names its charge's encounter,
    locked first, as decisions._locked takes the two (the encounter, then the practice): its commit takes that
    encounter's KEY SHARE, so the practice locked first deadlocked a member's decision on the refunded document. The six
    writers only; the settle, the restart guard and the sweep keep the module's lock order (the practice's row last, at
    the commit). A practice closed earlier is refused by the plain check first, before any of these locks."""
    if encounter_id is not None:  # order_by(): the one row by its key, never Encounter's default order (created_at)
        list(models.Encounter.objects.select_for_update(no_key=True).filter(pk=encounter_id).order_by()
             .values_list('pk', flat=True))
    locked.practice = (models.Workspace.objects.select_for_update(no_key=True).only('id', 'closed_at')
                       .get(pk=locked.workspace_id))
    return _closed(locked)


# --- lane BC's figures and writers, which lane BS calls (CONTRACT section P2) ------------------------------------------
# Every writer runs in its own transaction, takes the practice's account lock first (and reads a practice found open
# again under the practice's row lock: _closed_now), is idempotent through its row's
# unique key (a nonce, a client key or the document) - a key unique across every practice, a nonce or an owner's client
# key, locked too after the account's, so that its read and its INSERT are one decision (_key_locked: refutation
# BC-r4-1-1) -, writes its audit event (CONTRACT section A) and answers the row it
# wrote - or the row an earlier call with the same key wrote, marked ``replayed`` True. A rule's refusal is ActRefused
# with one of ACT_REFUSALS; an input of the wrong shape (a key that is no UUID, a Requested by missing or too long, a
# note too long, an unknown method or way of payment, a reference outside its form, a day received in the future) is
# ValueError, which the caller's form check answers first. An amount that is not whole cents - a float, a Decimal or a
# boolean, whatever its value - is refused 'amount' beside those checks, before the transaction: so before a key's
# earlier act is read, and a key used before never answers it as that act (refutation BC-r5-0-2: 800.0 under a used
# nonce was the 800 bonus replayed); each writer's bounds are judged where they were, after its closed check.

def account_for(workspace, *, create: bool = False, lock: bool = False):
    """The practice's BillingAccount, or None when it has none; ``create`` makes it under its own lock (no data
    migration may), ``lock`` takes its row lock (inside a transaction: the lock every writer takes first).
    ``workspace`` is a Workspace or its id."""
    workspace_id = getattr(workspace, 'pk', workspace)
    query = models.BillingAccount.objects.select_for_update() if lock else models.BillingAccount.objects
    if create:
        # the one-to-one's unique index is the creation's lock: a second creator waits for the first's commit, is
        # refused, and reads (and locks) the first's row - inside a savepoint, so its transaction stays usable
        return query.get_or_create(workspace_id=workspace_id)[0]
    return query.filter(workspace_id=workspace_id).first()


def figures(account, *, now: Optional[datetime] = None) -> Figures:
    """The account's Figures at ``now``, in at most two statements (the session block's budget) - the hold, then the
    ledger with the hold again, so every figure is the ledger statement's one snapshot. ``account`` None, or never
    saved, is a practice with no account yet: a prepaid account with nothing on it, read in no statement."""
    now = _utc(now)
    if _new(account):
        return _figures(account, [], 0, now)
    held = _held_cents(account.pk)  # the hold first; the ledger's statement reads it again, in its own snapshot
    groups = _ledger_groups(account.pk, held=True)
    return _figures(account, groups, _held_with(groups, held), now)


def figures_for(workspace, *, now: Optional[datetime] = None) -> tuple:
    """(the practice's BillingAccount or None, its Figures) in at most two statements - the account with its hold, then
    its ledger with the hold again, so the money figures are the second statement's one snapshot - for a caller
    holding only the practice (the session block). Reads nothing more for no account."""
    now = _utc(now)
    held = (_held_documents(OuterRef('pk')).order_by().values('account_id').annotate(total=Sum('price_cents'))
            .values('total'))
    account = (models.BillingAccount.objects.filter(workspace_id=getattr(workspace, 'pk', workspace))
               .annotate(held_total=Subquery(held)).first())
    if account is None:
        return None, _figures(None, [], 0, now)
    groups = _ledger_groups(account.pk, held=True)  # the hold again, in the ledger's own snapshot
    return account, _figures(account, groups, _held_with(groups, account.held_total or 0), now)


# What billing loads of a ledger row's document (refutation BC-r3-3-8): its id, practice and tombstone - and on a page
# the title J2 shows, which lane BS reads there - never the rest of its row (the member's typed values, keys, people and
# pointers), which a whole-row load fetched with no name in this source for SourceRuleTests to see
DOCUMENT_COLUMNS = ('id', 'workspace', 'destroyed_at')
PAGE_DOCUMENT_COLUMNS = DOCUMENT_COLUMNS + ('title',)


def _with_document(query, keep=DOCUMENT_COLUMNS):
    """``query`` with each row's encounter loaded - of its columns only ``keep`` (defer, so the ledger row's own
    columns stay loaded: only() of the encounter would defer every column of the row it does not name)."""
    return query.select_related('encounter').defer(*(f'encounter__{field.name}' for field in
                                                     models.Encounter._meta.concrete_fields if field.name not in keep))


def ledger_page(account, *, before: Optional[str] = None, limit: int = LEDGER_PAGE, titles: bool = True) -> tuple:
    """(one page of the account's ledger, newest first - LedgerEntry rows with the funds request, the row a reversal
    reverses and the encounter loaded, of the encounter only PAGE_DOCUMENT_COLUMNS, each with ``balance_after_cents``:
    the balance once that row was written - and the cursor of the next page or None); ``before`` is a cursor this
    function gave (studio.paging's form): an unreadable one reads nothing. ``titles`` False: of the encounter only
    DOCUMENT_COLUMNS - the console's reading, which names a document by its reference only and reads no title (round 1
    of the integration's refutation, INT-r1-4-0; BC NEEDS 3.7)."""
    from . import paging  # here: the import list at the top is the contract's

    if not (_whole(limit, least=1) and limit <= 200):
        raise ValueError('A ledger page holds 1 to 200 rows.')
    if _new(account):
        return [], None
    query = _with_document(models.LedgerEntry.objects.filter(account_id=account.pk),
                           PAGE_DOCUMENT_COLUMNS if titles else DOCUMENT_COLUMNS).select_related('funds_request',
                                                                                               'reverses')
    query, _ = paging.older_than(query, before)
    if query is None:
        return [], None
    rows = list(query.order_by('-created_at', '-id')[:limit + 1])
    more, rows = len(rows) > limit, rows[:limit]
    if rows:
        top = rows[0]
        upto = (models.LedgerEntry.objects.filter(account_id=account.pk, on_bill=False)
                .filter(Q(created_at__lt=top.created_at) | Q(created_at=top.created_at, id__lte=top.id))
                .aggregate(total=Sum('amount_cents'))['total'] or 0)
        for row in rows:  # newest first: each row's balance after it, then the balance before it
            row.balance_after_cents = upto
            if not row.on_bill:
                upto -= row.amount_cents
    return rows, (paging.cursor_of(rows[-1].created_at, rows[-1].pk) if more else None)


def bills(account, *, limit: int = 12, now: Optional[datetime] = None) -> list:
    """The account's monthly bills, newest first, as Bill (from the ledger: a refund after a bill closed is on it)."""
    if _new(account):
        return []
    found = _bills_of(_ledger_groups(account.pk), _utc(now))
    return [found[period] for period in sorted(found, reverse=True)][:limit]


def _standing_payments():
    """The payment rows that stand: recorded payments (no reversal row) that no reversal reverses (R4-19)."""
    reversed_rows = models.LedgerEntry.objects.filter(reverses_id=OuterRef('pk'))
    return models.LedgerEntry.objects.filter(kind=PAYMENT, reverses__isnull=True).filter(~Exists(reversed_rows))


def owed_cents(account) -> int:
    """What the practice still owes: its balance below zero and every bill's amount still owed (the current month's
    included) - in one statement. The most a closed practice's payment may be (R4-20); 0 for a practice with no
    account."""
    if _new(account):
        return 0
    return _owes(_ledger_groups(account.pk))


def funds_requests(account, *, limit: int = 10) -> list:
    """The account's requests to add funds, newest first (FundsRequest rows; ``requested_by_id`` the member), each
    with ``answered``: whether a payment recorded naming it stands - one reversed answers it no more (R4-19: a bounced
    check, or a payment entered in error, paid nothing), so the request can be answered again."""
    if _new(account):
        return []
    answered = _standing_payments().filter(funds_request_id=OuterRef('pk'))
    return list(models.FundsRequest.objects.filter(account_id=account.pk)
                .annotate(answered=Exists(answered)).order_by('-created_at', '-id')[:limit])


def request_funds(account, *, amount_cents: int, by, client_key) -> Any:
    """An owner's request to add funds (R4-5): a FundsRequest row and its funds_requested ledger row (amount 0),
    idempotent by (by, client_key); ActRefused('amount') outside funds_request_bounds or not a multiple of the price,
    ('not_prepaid') for a monthly account, ('closed')."""
    key = _uuid(client_key)
    if not _whole(amount_cents):  # whole cents, a used key too (refutation BC-r5-0-2)
        raise ActRefused('amount')
    with transaction.atomic():
        locked = _locked(account)
        _key_locked(f'funds:{by.pk}:{key}')  # one owner's key on two practices at once (refutation BC-r4-1-1)
        earlier = models.FundsRequest.objects.filter(requested_by_id=by.pk, client_key=key).first()
        if earlier is not None:
            if earlier.account_id != locked.pk:
                raise ValueError('That key names another act.')
            earlier.replayed = True
            return earlier
        if _closed(locked) or _closed_now(locked):
            raise ActRefused('closed')
        if locked.method != PREPAID:
            raise ActRefused('not_prepaid')
        least, most = funds_request_bounds()
        if not (_whole(amount_cents) and least <= amount_cents <= most and amount_cents % price_cents() == 0):
            raise ActRefused('amount')
        request = models.FundsRequest.objects.create(account=locked, amount_cents=amount_cents, requested_by_id=by.pk,
                                                     client_key=key)
        _write(locked, kind=FUNDS_REQUESTED, amount_cents=0, funds_request=request, idem_key=f'request:{request.pk}',
               actor=by)
        audit.record(locked.practice, 'billing.funds_requested', actor=by, amount_cents=amount_cents,
                     request=str(request.pk))
    request.replayed = False
    return request


def change_method(account, *, method: str, by, requested_by: str = '') -> Any:
    """How the practice pays from now on (an owner's act, or an operator's on an owner's request with ``requested_by``):
    its method_changed row (amount 0; its reason the new method); ActRefused('same_method'), ('closed'). Documents
    already uploaded keep the method they were uploaded under (BL S1)."""
    if method not in (PREPAID, MONTHLY):
        raise ValueError('A method is prepaid or monthly.')
    requested_by = _requested_by(requested_by, required=False)
    with transaction.atomic():
        locked = _locked(account)
        if _closed(locked) or _closed_now(locked):
            raise ActRefused('closed')
        if locked.method == method:
            raise ActRefused('same_method')
        before, now = locked.method, timezone.now()
        models.BillingAccount.objects.filter(pk=locked.pk).update(method=method, method_changed_at=now)
        locked.method, locked.method_changed_at = method, now
        entry = _write(locked, kind=METHOD_CHANGED, amount_cents=0, reason=method, requested_by=requested_by,
                       idem_key=f'nonce:{uuid.uuid4()}', actor=by)
        audit.record(locked.practice, 'billing.method_changed', actor=by,
                     **{'from': before, 'to': method, **({'requested_by': requested_by} if requested_by else {})})
    _refresh_instance(account, locked)
    entry.replayed = False
    return entry


def record_payment(account, *, amount_cents: int, paid_by: str, reference: str, received_on: date, requested_by: str,
                   by, nonce, funds_request=None) -> Any:
    """An operator records a payment received (R4-5), idempotent by ``nonce``: first into the balance up to the credit
    in use (a balance below zero, for either method - R4-3: the next payment repays the credit first), then against the
    account's bills still owed, in the order they pause (_owed: the oldest first unless a reversal moved a pause day;
    round 1, INT-r1-1-2) (the current month's included), up to what each owes, and the rest into
    the balance - one payment row a part (the balance's parts as one row, after the bills'), the first keyed by the
    nonce. It may name the funds request it answers. Answers the first row (``parts``: every row it wrote).
    ActRefused('amount'); ('closed') for a closed practice's payment beyond what it still owes - its balance below zero
    and its bills still owed (R4-20: a closed practice's payment of what it owes is recorded; its positive balance stays
    BL O8's open question, so no payment adds to it)."""
    key = f'nonce:{_uuid(nonce)}'
    if paid_by not in PAID_BY:
        raise ValueError('A payment is received by bank transfer or check.')
    text = reference.strip() if isinstance(reference, str) else ''
    if not (REFERENCE_RE.fullmatch(text) and re.search(r'[0-9]', text)):
        raise ValueError('A reference is at most 60 letters, digits, spaces and . _ : / # -, with a digit.')
    if not isinstance(received_on, date) or isinstance(received_on, datetime) or received_on > _utc(None).date():
        raise ValueError('The day received is a date, today or before.')
    requested_by = _requested_by(requested_by)
    if not _whole(amount_cents):  # whole cents, a used key too (refutation BC-r5-0-2)
        raise ActRefused('amount')
    with transaction.atomic():
        locked = _locked(account)
        _key_locked(key)  # one nonce on two practices at once (refutation BC-r4-1-1)
        earlier = _replayed(key, locked, PAYMENT, paid_by=paid_by, reference=text, received_on=received_on,
                            requested_by=requested_by, funds_request_id=getattr(funds_request, 'pk', None),
                            actor_id=getattr(by, 'pk', None))
        if earlier is not None:  # the same payment posted again: its rows, as the first call wrote them
            earlier.parts = sorted(models.LedgerEntry.objects.filter(Q(idem_key=key) | Q(idem_key__startswith=f'{key}:')),
                                   key=lambda row: 1 if row.idem_key == key else int(row.idem_key.rsplit(':', 1)[1]))
            if sum(part.amount_cents for part in earlier.parts) != amount_cents:  # its first row is one part only
                raise ValueError('That key names another act.')
            return earlier
        # a practice found closed by the plain read is closed for good (closed_at is set once): no row lock is taken
        # for it; one found open is read again under its row's lock (refutation BC-r3-1-0)
        closed = _closed(locked) or _closed_now(locked)
        if not (_whole(amount_cents, least=1) and amount_cents <= PAYMENT_MAX_CENTS):
            raise ActRefused('amount')
        if funds_request is not None and funds_request.account_id != locked.pk:
            raise ValueError('The funds request is another practice\'s.')
        groups = _ledger_groups(locked.pk)
        if closed and amount_cents > _owes(groups):  # R4-20: what a closed practice owes, and no more
            raise ActRefused('closed')
        balance = sum(group['total'] or 0 for group in groups if not group['on_bill'])
        # R4-3: the next payment repays the credit in use first - the balance below zero, for either method (a hold is
        # not owed yet); then the bills still owed, in the order they pause (_owed); the rest into the balance
        # (refutation BC-r1-0-1: a bill paid before the credit left credit used before a switch to pay as you go never
        # asked for again)
        repay = min(amount_cents, max(0, -balance))
        parts, left = [], amount_cents - repay
        for period, owed in _owed(groups):
            if not left:
                break
            take = min(left, owed)
            parts.append((take, period))
            left -= take
        if repay + left:
            parts.append((repay + left, None))
        rows = []
        for index, (cents, period) in enumerate(parts):
            row = _write(locked, kind=PAYMENT, amount_cents=cents, on_bill=period is not None, bill_period=period,
                         paid_by=paid_by, reference=text, received_on=received_on, requested_by=requested_by,
                         funds_request=funds_request, idem_key=key if not index else f'{key}:{index + 1}', actor=by)
            audit.record(locked.practice, 'billing.payment_recorded', actor=by, amount_cents=cents, paid_by=paid_by,
                         received_on=received_on.isoformat(), on_bill=period is not None,
                         bill_period=period.isoformat() if period else None,
                         request=str(funds_request.pk) if funds_request is not None else None,
                         requested_by=requested_by)
            rows.append(row)
    rows[0].replayed, rows[0].parts = False, rows
    return rows[0]


def give_bonus(account, *, amount_cents: int, reason: str, note: str, requested_by: str, by, nonce) -> Any:
    """An operator's bonus (one of BONUS_AMOUNTS, a BONUS_REASONS key, a note of at most 200 characters the practice
    reads): its bonus row, always into the balance; idempotent by ``nonce``. ActRefused('amount'), ('reason'),
    ('closed')."""
    key = f'nonce:{_uuid(nonce)}'
    note = note.strip() if isinstance(note, str) else ''
    if len(note) > NOTE_CHARS or any(ord(ch) < 32 or ord(ch) == 127 for ch in note):
        raise ValueError('A note is at most 200 characters.')
    requested_by = _requested_by(requested_by)
    if not _whole(amount_cents):  # whole cents, a used key too (refutation BC-r5-0-2)
        raise ActRefused('amount')
    with transaction.atomic():
        locked = _locked(account)
        _key_locked(key)  # one nonce on two practices at once (refutation BC-r4-1-1)
        earlier = _replayed(key, locked, BONUS, amount_cents=amount_cents, reason=reason, note=note,
                            requested_by=requested_by, actor_id=getattr(by, 'pk', None))
        if earlier is not None:
            return earlier
        if _closed(locked) or _closed_now(locked):
            raise ActRefused('closed')
        if not (_whole(amount_cents) and amount_cents in BONUS_AMOUNTS):
            raise ActRefused('amount')
        if reason not in BONUS_REASONS:
            raise ActRefused('reason')
        entry = _write(locked, kind=BONUS, amount_cents=amount_cents, reason=reason, note=note,
                       requested_by=requested_by, idem_key=key, actor=by)
        audit.record(locked.practice, 'billing.bonus_given', actor=by, amount_cents=amount_cents, reason=reason,
                     note=bool(note), requested_by=requested_by)
    entry.replayed = False
    return entry


def refund_document(account, *, entry, reason: str, requested_by: str, by, nonce) -> Any:
    """An operator's refund of one charged document (``entry``, its document_charge row or that row's id): its stored
    price back, once per charge - off the charge's bill up to what that bill still owes, the rest (all of it, for a
    charge from the balance or a bill already paid) into the balance; a refund row a part, the first keyed
    refund:<charge>. The same refund posted again (the same operator, reason and Requested by) answers the first row;
    any other is ActRefused('refunded'). ActRefused('not_charged'), ('reason'), ('closed') - for a closed practice, any
    charge but one written after its close (R4-20: a review already running at the close finishes and is charged, and
    that charge is refundable)."""
    _uuid(nonce)  # its form: a refund is keyed by its charge, once
    requested_by = _requested_by(requested_by)
    with transaction.atomic():
        locked = _locked(account)
        charge = _with_document(models.LedgerEntry.objects.filter(pk=getattr(entry, 'pk', entry), account_id=locked.pk,
                                                                  kind=DOCUMENT_CHARGE)).first()
        if charge is None:
            raise ActRefused('not_charged')
        earlier = models.LedgerEntry.objects.filter(idem_key=f'refund:{charge.pk}').first()
        if earlier is not None:
            if (earlier.actor_id, earlier.reason, earlier.requested_by) == (getattr(by, 'pk', None), reason,
                                                                          requested_by):
                earlier.replayed = True
                earlier.parts = sorted(models.LedgerEntry.objects.filter(kind=REFUND, refund_of_id=charge.pk),
                                       key=lambda row: row.idem_key != f'refund:{charge.pk}')  # in the order written
                return earlier
            raise ActRefused('refunded')
        # a practice found closed by the plain read is closed for good: no row lock for it (and so none a whole-
        # practice destruction, holding the practice and then its documents, could meet); one found open is read again
        # under its charge's encounter's and its own row's locks (refutation BC-r3-1-0)
        if (_closed(locked) or _closed_now(locked, charge.encounter_id)) and not (
                charge.created_at > locked.practice.closed_at):
            raise ActRefused('closed')
        if reason not in REFUND_REASONS:
            raise ActRefused('reason')
        amount = -charge.amount_cents
        owed = dict(_outstanding(locked.pk)).get(charge.bill_period, 0) if charge.on_bill else 0
        off_bill = min(amount, owed)
        parts = ([(off_bill, charge.bill_period)] if off_bill else []) + (
            [(amount - off_bill, None)] if amount - off_bill else [])
        rows = []
        for index, (cents, period) in enumerate(parts):
            row = _write(locked, kind=REFUND, amount_cents=cents, on_bill=period is not None, bill_period=period,
                         encounter=charge.encounter, round_number=charge.round_number, refund_of=charge, reason=reason,
                         requested_by=requested_by,
                         idem_key=f'refund:{charge.pk}' if not index else f'refund:{charge.pk}:balance', actor=by)
            audit.record(locked.practice, 'billing.document_refunded', encounter=charge.encounter, actor=by,
                         amount_cents=cents, reason=reason, on_bill=period is not None, refund_of=str(charge.pk),
                         requested_by=requested_by)
            rows.append(row)
    rows[0].replayed, rows[0].parts = False, rows
    return rows[0]


def set_credit_limit(account, *, limit_cents: Optional[int], reason: str, requested_by: str, by, nonce) -> Any:
    """An operator sets the practice's own credit limit (R4-3; 0 or more cents, or None for its tier's again), with a
    CREDIT_LIMIT_REASONS key: its credit_limit_changed ledger row (amount 0; ``limit_cents`` the new limit, None = back
    to the tier's), audited as billing.credit_limit_changed; idempotent by ``nonce``. ActRefused('amount'), ('reason'),
    ('closed'). A limit below the credit in use is allowed: what is available falls below the price, so uploads pause
    until a payment is recorded (credit used is never capped)."""
    key = f'nonce:{_uuid(nonce)}'
    requested_by = _requested_by(requested_by)
    if limit_cents is not None and not _whole(limit_cents):  # whole cents, a used key too (refutation BC-r5-0-2)
        raise ActRefused('amount')
    with transaction.atomic():
        locked = _locked(account)
        _key_locked(key)  # one nonce on two practices at once (refutation BC-r4-1-1)
        earlier = _replayed(key, locked, CREDIT_LIMIT_CHANGED, limit_cents=limit_cents, reason=reason,
                            requested_by=requested_by, actor_id=getattr(by, 'pk', None))
        if earlier is not None:
            return earlier
        if _closed(locked) or _closed_now(locked):
            raise ActRefused('closed')
        if limit_cents is not None and not (_whole(limit_cents) and limit_cents <= CREDIT_LIMIT_MAX_CENTS):
            raise ActRefused('amount')
        if reason not in CREDIT_LIMIT_REASONS:
            raise ActRefused('reason')
        before, now = locked.credit_limit_cents, timezone.now()
        models.BillingAccount.objects.filter(pk=locked.pk).update(
            credit_limit_cents=limit_cents, credit_limit_set_at=now, credit_limit_set_by_id=getattr(by, 'pk', None))
        locked.credit_limit_cents, locked.credit_limit_set_at, locked.credit_limit_set_by_id = (
            limit_cents, now, getattr(by, 'pk', None))
        entry = _write(locked, kind=CREDIT_LIMIT_CHANGED, amount_cents=0, reason=reason, requested_by=requested_by,
                       limit_cents=limit_cents, idem_key=key, actor=by)
        audit.record(locked.practice, 'billing.credit_limit_changed', actor=by, from_cents=before,
                     to_cents=limit_cents, reason=reason, requested_by=requested_by)
    _refresh_instance(account, locked)
    entry.replayed = False
    return entry


# --- an operator's reversal of a recorded payment or a bonus (the lead's R4-19, with the owner's D509) ----------------

NONCE_KEY_CHARS = len('nonce:') + 36  # a form nonce's key: 'nonce:' and a UUID's canonical text


def _row_of(account_id, entry):
    """The ledger row ``entry`` (a LedgerEntry or its id) names in the account, or None; ValueError when it is no id."""
    try:
        return models.LedgerEntry.objects.filter(pk=getattr(entry, 'pk', entry), account_id=account_id).first()
    except (ValidationError, ValueError, TypeError):
        raise ValueError('An entry is a ledger row or its id.') from None


def _reversible(row) -> bool:
    """Whether ``row`` is a recorded payment or bonus - never a reversal row, a charge, a refund or any other row."""
    return row is not None and row.kind in REVERSIBLE and row.reverses_id is None and row.amount_cents > 0


def _act_rows(account_id, row) -> list:
    """The rows of the act ``row`` is a part of, in the order they were written: a payment's every part - its nonce's
    key (nonce:<n>), then nonce:<n>:2, nonce:<n>:3 ... (record_payment) - and a bonus's one row."""
    key = row.idem_key[:NONCE_KEY_CHARS]
    if row.kind != PAYMENT or not (key.startswith('nonce:') and (row.idem_key == key
                                                                 or row.idem_key.startswith(f'{key}:'))):
        return [row]
    rows = models.LedgerEntry.objects.filter(account_id=account_id, kind=PAYMENT, reverses__isnull=True).filter(
        Q(idem_key=key) | Q(idem_key__startswith=f'{key}:'))
    return sorted(rows, key=lambda part: 1 if part.idem_key == key else int(part.idem_key.rsplit(':', 1)[1]))


def _reopens(take, group, today: date) -> bool:
    """Whether a reversal's ``take`` makes its bill owe again in a way that moves its pause day (R4-19, D509 9: "a bill
    that owes again because of a reversal does not pause uploads sooner than 15 days after the reversal"): a take from
    a bill (its ``group``, as _ledger_groups read it before the act) that owed nothing - its rows summed to 0 or more -
    or that still owed but had not reached its pause day on ``today`` (UTC): the amount it owes again gets its fifteen
    days (round 1, INT-r1-1-3: a part payment reversed two days before its bill's pause day paused uploads two days
    later). A bill on or past its pause day while it owed keeps its day: a pause it reached stands, never lifted for
    fifteen days by a correction. A take from the balance reopens nothing."""
    return bool(take.on_bill) and group is not None and (
        (group['total'] or 0) >= 0 or today < _pauses_on(take.bill_period, group.get('reopened')))


def _moved(account_id, act) -> tuple:
    """For ``act``, the rows of the payment a reversal takes back (its parts, in the order written): ({bill period: the
    act's money in the balance - what refunds of that bill's charges, written once the act was recorded, put there
    because the act had paid it - that the balance still holds}, the part of that money covering credit in use) - in
    one statement, the account's balance rows and its payments' rows on bills, in the order written (one moment's rows
    by their keys, so a mocked clock's ties never depend on their ids). ({}, 0), read in no statement, for an act with
    no part on a bill: _takes weighs only a part on a bill against the balance.

    The walk keeps each refund's money in the balance as a lot (its bill, its moment); a refund written before the act
    was recorded never freed the act's money - its lot is other money (round 3 of the integration's refutation,
    INT-r3-1-3). After each instant (its rows as one) whatever the money it follows exceeds of the balance above zero -
    the lots, less what of the act's covers credit, and the act's own balance part above zero - was spent: other money
    first; then the act's own lots, the newest bill's first; then its balance part; then, for a spend made before an
    earlier reversal that took a part on a bill back from the balance, the lots that reversal took, the latest reversed
    first, so each earlier reversal's money is spent the way its own walk read it (round 3, INT-r3-0-0 and INT-r3-1-1:
    one check a bill, a document from the balance had been read as spending the returned check's own money while
    another check's refund money sat beside it; round 4 of the integration's refutation, INT-r4-0-0 and INT-r4-0-1:
    every lot of that bill's month had been ranked so, for every spend, so another check's refund money was spent after
    the act's own and the returned check reopened its bill beside it). That instant's
    charges from the balance of documents uploaded to pay as you go spent it, each up to its price, and the refund of
    such a charge gives its share back (without the act that document would have gone on its bill). The act's lots that
    no such charge spent - credit already in use when the refund came, a prepaid document's charge, another act taken
    back - cover credit in use: without the act that credit would be in use, so its reversal puts it in use again
    (R4-19 3), and money that comes in otherwise (a payment's part in the balance, a bonus, another lot, what a refunded
    charge gives back of other money) repays that credit first (R4-3) (round 3, INT-r3-1-0, INT-r3-0-1, INT-r3-0-2 and
    INT-r3-2-0: such money had been cut with no charge to give it back, so a returned check reopened its bill while the
    balance held its money, or two reversals ended differently by their order). An earlier reversal's row taking a part
    on a bill back from the balance took its own act's money only: that bill's refunds into the balance written once its
    act was recorded and before it, the earliest first up to the part (each less what an earlier reversal took of it),
    the newest of those first up to what it took (round 4, INT-r4-0-1 and INT-r4-0-3: it had been read as taking the
    bill's newest lots - the act's own money among them - so two checks on one bill ended differently by the order of
    their returns); and what those lots no longer hold (a document spent them before it) from its bill's other lots
    written once its act was recorded, those that cannot be this act's money first, the newest first. One taking a part
    in the balance back takes, of what the money above the lots cannot cover, the lots of its act's own bills - those
    that cannot be this act's money first (round 3, INT-r3-2-0's shape Z: a second check that paid the same bill,
    returned; round 4, INT-r4-0-3). A reversal takes a part on a bill back from the act's money first (_takes)."""
    own = {part.bill_period for part in act if part.on_bill}
    if not own:
        return {}, 0
    since, parts = min(part.created_at for part in act), {part.pk for part in act}
    rows = list(models.LedgerEntry.objects.filter(Q(on_bill=False) | Q(kind=PAYMENT), account_id=account_id)
                .order_by('created_at', 'idem_key')
                .values_list('created_at', 'id', 'kind', 'on_bill', 'bill_period', 'idem_key', 'amount_cents',
                             'refund_of_id', 'refund_of__on_bill', 'refund_of__bill_period', 'reverses_id',
                             'reverses__on_bill', 'reverses__bill_period', 'reverses__idem_key',
                             'reverses__amount_cents', 'encounter__billable__method_at_upload', named=True))
    # each recorded payment or bonus (its nonce's key): when it was first written and the bills it paid; and each
    # earlier reversal that took a part on a bill back from the balance: the lots it took (``cuts``) - its own act's
    # money, that bill's refunds into the balance written once its act was recorded and before it, the earliest first
    # up to the part, each less what an earlier reversal took of it; of those, the newest first up to what it took -
    # and, for each lot so taken, the order and the moment of the reversals that took it (``taken``) (round 4 of the
    # integration's refutation, INT-r4-0-1 and INT-r4-0-3)
    started, paid, taken, order, written, cuts = {}, {}, {}, {}, {}, {}
    for row in rows:
        if row.reverses_id is None and row.kind in REVERSIBLE and row.amount_cents > 0:
            started.setdefault(row.idem_key[:NONCE_KEY_CHARS], row.created_at)
            if row.on_bill:
                paid.setdefault(row.idem_key[:NONCE_KEY_CHARS], set()).add(row.bill_period)
        elif row.reverses__on_bill and not row.on_bill:
            begun, room, owned = started.get(row.reverses__idem_key[:NONCE_KEY_CHARS]), row.reverses__amount_cents, []
            for lot in sorted(written):
                if room > 0 and written[lot] > 0 and lot[0] == row.reverses__bill_period and (
                        begun is None or lot[1] >= begun):
                    owned.append((lot, min(room, written[lot])))
                    room -= written[lot]
            index, left = order.setdefault(row.idem_key[:NONCE_KEY_CHARS], len(order)), -row.amount_cents
            cuts[row.id] = []
            for lot, cents in reversed(owned):
                if left > 0:
                    cut = min(left, cents)
                    cuts[row.id].append((lot, cut))
                    taken.setdefault(lot, []).append((index, row.created_at))
                    written[lot], left = written[lot] - cut, left - cut
        elif row.kind == REFUND and not row.on_bill and row.refund_of__on_bill:  # a bill's charge refunded into the
            lot = (row.refund_of__bill_period, row.created_at)  # balance
            written[lot] = written.get(lot, 0) + row.amount_cents

    def mine(lot):  # the act's money: a refund of its bill's charge written once it was recorded
        return lot[0] in own and lot[1] >= since

    def rank(lot, instant):  # the order the balance spends the lots: other money, the act's own, then the lots an
        if mine(lot):  # earlier reversal took back - for a spend before that reversal, the latest reversed first
            return 1, 0, lot
        later = [index for index, ended in taken.get(lot, ()) if instant < ended]
        return (0, max(later), lot) if later else (2, 0, lot)

    def above(lots, below):  # the act's lots above zero: what covers credit is not in the balance to spend
        return sum(max(cents, 0) for lot, cents in lots.items() if mine(lot)) - below

    def tracked(lots, below, kept):  # the money the walk follows that the balance holds above zero
        return sum(max(cents, 0) for cents in lots.values()) - below + kept

    lots, spent_by, balance, below, kept, charges = {}, {}, 0, 0, 0, []
    for index, row in enumerate(rows):
        if not row.on_bill:
            if row.id in parts:  # the act's own part in the balance: what it holds above zero (the credit it repaid
                kept += row.amount_cents - min(row.amount_cents, max(0, -balance))  # never sat above zero)
            elif row.kind == REFUND and row.refund_of__on_bill:  # a bill's charge refunded into the balance: a lot
                lot, cents = (row.refund_of__bill_period, row.created_at), row.amount_cents
                if not mine(lot):  # other money repays the credit the act's money covers first
                    pay = min(below, cents)
                    below, cents = below - pay, cents - pay
                lots[lot] = lots.get(lot, 0) + cents
            elif row.kind == REFUND:  # a charge from the balance refunded: what it spent comes back
                spent = spent_by.pop(row.refund_of_id, {})
                kept += spent.pop(None, 0)  # the act's balance part it spent
                below -= min(below, row.amount_cents - sum(spent.values()))  # other money it spent: repays first
                for lot, share in spent.items():
                    if not mine(lot):
                        pay = min(below, share)
                        below, share = below - pay, share - pay
                    lots[lot] = lots.get(lot, 0) + share
            elif row.reverses_id is not None:  # an earlier reversal took a part back from the balance
                key = row.reverses__idem_key[:NONCE_KEY_CHARS]
                take = -row.amount_cents
                if not row.reverses__on_bill:  # a part in the balance: what the money above the lots cannot cover
                    take = max(0, take - max(0, balance - tracked(lots, below, kept)))
                # a part on a bill: the lots it took (its cuts); then, for what they no longer hold, as for a part in
                # the balance: its act's bills' lots since it, those that cannot be this act's money first, the newest
                # first in each (round 4, INT-r4-0-3)
                periods = {row.reverses__bill_period} if row.reverses__on_bill else paid.get(key, set())
                window = list(cuts.get(row.id, ())) + [
                    (lot, take) for lot in sorted(lots, key=lambda lot: (not mine(lot), lot), reverse=True)
                    if lot[0] in periods and lot[1] >= started.get(key, lot[1])]
                for lot, most in window:
                    if take and lots.get(lot, 0) > 0:
                        cut = min(take, most, lots[lot])
                        lots[lot], take = lots[lot] - cut, take - cut
                        if not lots[lot]:
                            del lots[lot]
                below = min(below, max(0, above(lots, 0)))
            elif row.kind == DOCUMENT_CHARGE and row.encounter__billable__method_at_upload != PREPAID:
                charges.append([row.id, -row.amount_cents])  # a pay-as-you-go document's charge from the balance
            elif row.kind in REVERSIBLE and row.amount_cents > 0:  # a payment's part in the balance or a bonus
                below -= min(below, row.amount_cents)
            balance += row.amount_cents
        if index + 1 < len(rows) and rows[index + 1].created_at == row.created_at:
            continue  # the instant's other rows first
        over = tracked(lots, below, kept) - max(0, balance)  # the balance fell below the money the walk follows
        if over <= 0:
            charges = []
            continue
        ranks = {lot: rank(lot, row.created_at) for lot in lots}  # at this instant: other money, the act's lots,
        ordered = sorted(lots, key=ranks.get, reverse=True)  # its balance part (None), the lots taken back
        for lot in [lot for lot in ordered if ranks[lot][0]] + [None] + [lot for lot in ordered if not ranks[lot][0]]:
            if over <= 0:
                break
            if lot is None:
                room = kept
            else:
                room = max(lots[lot], 0)
                if mine(lot):
                    room = min(room, above(lots, below))
            piece = min(over, max(room, 0))
            over -= piece
            for spender in charges:  # this instant's charges from the balance spent it, each up to its price
                share = min(piece, spender[1])
                if share > 0:
                    spent = spent_by.setdefault(spender[0], {})
                    spent[lot] = spent.get(lot, 0) + share
                    spender[1], piece = spender[1] - share, piece - share
                    if lot is None:
                        kept -= share
                    else:
                        lots[lot] -= share
            if piece > 0 and lot is None:  # taken otherwise: the act's balance part is gone (it comes back as written)
                kept -= piece
            elif piece > 0 and mine(lot):  # no such charge spent the act's lot: it covers credit in use
                below += piece
            elif piece > 0:
                lots[lot] -= piece
        lots = {lot: cents for lot, cents in lots.items() if cents}  # a lot spent to nothing is followed no more
        charges = []
    moved = {}
    for lot, cents in lots.items():
        if mine(lot):
            moved[lot[0]] = moved.get(lot[0], 0) + cents
    return moved, below


def _repaid(account_id, rows) -> int:
    """The credit the act ``rows`` (its parts, in the order written) repaid as it was recorded: a payment repays the
    balance below zero first (R4-3, record_payment), so one with a part on a bill repaid all of it - the balance below
    zero just before its first row (an account's rows are written one act at a time, under its lock), up to its balance
    parts - and up to what refunds of its bills' charges put into the balance once it was recorded: only such a refund
    can have moved its money there (round 3 of the integration's refutation, INT-r3-1-2). In one statement; 0, read in
    no statement, for an act with no part on a bill or none in the balance: _takes weighs only a part on a bill against
    the balance (round 2 of the integration's refutation, INT-r2-0-1 and INT-r2-1-1)."""
    own = sum(part.amount_cents for part in rows if not part.on_bill)
    periods = sorted({part.bill_period for part in rows if part.on_bill})
    if not own or not periods:
        return 0
    first = min(part.created_at for part in rows)
    # and only up to what refunds of its own bills' charges put into the balance after it was recorded: only such a
    # refund can have moved its money there (round 3, INT-r3-1-2: another check's freed money, given back by a later
    # refund of the balance charge that spent it, was taken for the act's bill part - the debt went into credit)
    found = models.LedgerEntry.objects.filter(account_id=account_id, on_bill=False).aggregate(
        before=Sum('amount_cents', filter=Q(created_at__lt=first)),
        later=Sum('amount_cents', filter=Q(kind=REFUND, created_at__gte=first, refund_of__on_bill=True,
                                           refund_of__bill_period__in=periods)))
    return min(own, max(0, -(found['before'] or 0)), max(0, found['later'] or 0))


def _takes(groups, moved, rows, repaid: int) -> list:
    """The rows reversing the act ``rows`` (its parts, in the order written) writes, as Takes: each part taken back
    whole from where its money now is (round 1 of the integration's refutation, INT-r1-0-0 and INT-r1-1-1). A part in
    the balance (credit it repaid, or the rest beyond the bills) from the balance, as written. A part on a bill: first
    from the balance, up to the act's money there (``moved``, _moved: what refunds of that bill's charges written once
    it was recorded put there and the balance still holds - round 2, INT-r2-0-0; round 3) and what the balance holds
    above zero once the act's money above zero is taken - its balance parts less the credit they repaid (``repaid``,
    _repaid), which never sat above zero: its reversal puts that credit in use again (R4-19 3) and leaves the refund's
    money above it (round 2, INT-r2-0-1 and INT-r2-1-1) - with the act's money that covers credit in use (``moved``'s
    second half), which its reversal puts in use again (round 3) - so the bill reads as it would had the payment never
    been recorded; then from the bill, up to what the bill
    shows paid (its charges' stored prices less those refunded on it, plus its rows: _bills_of's paid) - never a bill
    paid below nothing; and any rest from the balance. The two can differ only when a refund moved the part's money
    off its bill: with no refund between, every part is taken from where it was written, as before."""
    moved, below = moved  # _moved's: the act's money in the balance, and how much of it covers credit in use
    balance = sum(group['total'] or 0 for group in groups if not group['on_bill'])
    free = max(0, balance - sum(part.amount_cents for part in rows if not part.on_bill) + repaid) + below
    paid = {group['bill_period']: (group['refunded'] or 0) - (group['charged'] or 0) + (group['total'] or 0)
            for group in groups if group['on_bill']}
    moved, takes = dict(moved), []
    for part in rows:
        if not part.on_bill:
            takes.append(Take(part, part.amount_cents, False, None))
            continue
        period = part.bill_period
        back = min(part.amount_cents, max(0, moved.get(period, 0)), free)
        on_bill = min(part.amount_cents - back, max(0, paid.get(period, 0)))
        back = part.amount_cents - on_bill  # and any rest the bill does not show paid: from the balance too
        moved[period] = moved.get(period, 0) - back
        paid[period] = paid.get(period, 0) - on_bill
        free = max(0, free - back)
        if on_bill:
            takes.append(Take(part, on_bill, True, period))
        if back:
            takes.append(Take(part, back, False, None))
    return takes


def _with_reversal(groups, takes, now: datetime) -> list:
    """``groups`` (_ledger_groups) as they will read once ``takes`` (_takes) are written at ``now``: each take's cents
    taken out of its own group - its bill's, or the balance's (made when the account has no balance row yet) - and out
    of what was paid too for a payment's; and each bill a take reopens (_reopens) reopened at ``now``."""
    found = {(group['on_bill'], group['bill_period']): dict(group) for group in groups}
    held = groups[0].get('held') if groups else None
    for take in takes:
        group = found.setdefault((take.on_bill, take.bill_period), {
            'on_bill': take.on_bill, 'bill_period': take.bill_period, 'total': 0, 'paid': 0, 'charged': None,
            'refunded': None, 'charges': 0, 'refunds': 0, 'reopened': None, 'held': held})
        if _reopens(take, group, now.date()):
            group['reopened'] = now
        group['total'] = (group['total'] or 0) - take.amount_cents
        if take.kind == PAYMENT:
            group['paid'] = (group['paid'] or 0) - take.amount_cents
    return list(found.values())


def reversal(account, entry, *, now: Optional[datetime] = None) -> Optional[Reversal]:
    """What reversing ``entry`` - a recorded payment's row, any part of it (the whole payment is reversed), or a
    bonus's - would do at ``now``: a Reversal (the reverse form's preview, D509 7), read from one snapshot of the
    ledger; None when ``entry`` is no payment or bonus of the account that may be reversed (none, another practice's, a
    charge, a refund, any other row, a reversal, or one reversed already). The writers judge it all again under the
    account's lock: this preview is never the check."""
    now = _utc(now)
    if _new(account):
        return None
    try:
        row = _row_of(account.pk, entry)
    except ValueError:
        return None
    if not _reversible(row):
        return None
    rows = _act_rows(account.pk, row)
    if models.LedgerEntry.objects.filter(reverses__in=rows).exists():
        return None
    held = _held_cents(account.pk)
    groups = _ledger_groups(account.pk, held=True)
    held = _held_with(groups, held)
    takes = _takes(groups, _moved(account.pk, rows), rows, _repaid(account.pk, rows))
    after = _with_reversal(groups, takes, now)
    found = _bills_of(after, now)
    return Reversal(row.kind, rows[0], sum(part.amount_cents for part in rows), takes, REVERSIBLE[row.kind],
                    _figures(account, groups, held, now), _figures(account, after, held, now),
                    [found[period] for period in sorted({take.bill_period for take in takes if take.on_bill})])


def _reverse(kind: str, account, *, entry, reason, requested_by, by, nonce) -> Any:
    key = f'nonce:{_uuid(nonce)}'
    requested_by = _requested_by(requested_by)
    actor_id = getattr(by, 'pk', None)
    with transaction.atomic():
        locked = _locked(account)
        _key_locked(key)  # one nonce on two practices, or two forms at once (refutation BC-r4-1-1)
        row = _row_of(locked.pk, entry)
        earlier = models.LedgerEntry.objects.filter(idem_key=key).first()
        if earlier is not None:  # the same reversal posted again: its rows, as the first call wrote them
            parts = sorted(models.LedgerEntry.objects.filter(Q(idem_key=key) | Q(idem_key__startswith=f'{key}:')),
                           key=lambda part: 1 if part.idem_key == key else int(part.idem_key.rsplit(':', 1)[1]))
            if (earlier.account_id != locked.pk or earlier.kind != kind or earlier.reverses_id is None
                    or (earlier.reason, earlier.requested_by, earlier.actor_id) != (reason, requested_by, actor_id)
                    or row is None or row.pk not in {part.reverses_id for part in parts}):
                raise ValueError('That key names another act.')
            earlier.replayed, earlier.parts = True, parts
            return earlier
        if not _reversible(row) or row.kind != kind:
            raise ActRefused('not_reversible')
        rows = _act_rows(locked.pk, row)
        if models.LedgerEntry.objects.filter(reverses__in=rows).exists():
            raise ActRefused('reversed')  # at most once (and the one-to-one reverses holds it in the database too)
        if reason not in REVERSIBLE[kind]:
            raise ActRefused('reason')
        # allowed for a closed practice too (R4-20): no closed check, and so no practice or encounter row lock. The
        # ledger is read under the account's lock: each part is taken back from where its money now is (_takes: round
        # 1, INT-r1-0-0 and INT-r1-1-1), and a take that makes its bill owe again before its pause day reopens it
        # (_reopens, D509 9) - judged on the day its rows' created_at reads: the rows are written in a savepoint, and
        # one written on another day than the 'today' it was judged on (a midnight between the two clock reads) is
        # rolled back and judged again (round 2 of the integration's refutation, INT-r2-1-2: a row dated its bill's
        # pause day had been marked reopens, lifting a pause the bill had reached for fifteen days)
        groups = _ledger_groups(locked.pk)
        bills = {group['bill_period']: group for group in groups if group['on_bill']}
        takes = _takes(groups, _moved(locked.pk, rows), rows, _repaid(locked.pk, rows))
        while True:
            today = _utc(None).date()
            with transaction.atomic():
                written = [_write(locked, kind=kind, amount_cents=-take.amount_cents, on_bill=take.on_bill,
                                  bill_period=take.bill_period, reverses=take.part, reason=reason,
                                  requested_by=requested_by, reopens=_reopens(take, bills.get(take.bill_period), today),
                                  idem_key=key if not index else f'{key}:{index + 1}', actor=by)
                           for index, take in enumerate(takes)]
                if all(_utc(part.created_at).date() == today for part in written):
                    break
                transaction.set_rollback(True)  # back to the savepoint: no row of this attempt stays
        audit.record(locked.practice, REVERSED_EVENTS[kind], actor=by,
                     amount_cents=sum(part.amount_cents for part in written), reason=reason,
                     reverses=str(rows[0].pk), parts=len(written), requested_by=requested_by)
    written[0].replayed, written[0].parts = False, written
    return written[0]


def reverse_payment(account, *, entry, reason: str, requested_by: str, by, nonce) -> Any:
    """An operator reverses one recorded payment, in full (R4-19): ``entry`` names any of its rows. Each part, in the
    order the payment was written, taken back whole from where its money now is (_takes: on its bill - a bill it paid
    owes again, and one it reopens pauses no sooner than this day plus the pause days: D509 9, the row's reopens - or
    from the balance: credit it repaid is in use again, and money a refund of the bill's charge moved there comes back
    from there while the balance still holds it), in one row or two naming the part it reverses; the payment counts as
    paid no more (R4-3's tier). ``reason``: entered_in_error or
    returned_unpaid. Idempotent by ``nonce`` (nonce:<n>, nonce:<n>:2 ...): the same act posted again answers its first
    row, ``replayed``; that nonce for another act is ValueError. One billing.payment_reversed event. Allowed for a
    closed practice (R4-20). ActRefused('not_reversible'), ('reversed'), ('reason')."""
    return _reverse(PAYMENT, account, entry=entry, reason=reason, requested_by=requested_by, by=by, nonce=nonce)


def reverse_bonus(account, *, entry, reason: str, requested_by: str, by, nonce) -> Any:
    """An operator reverses one bonus, in full (R4-19): its one reversal row takes the bonus back from the balance, even
    if it was spent (the balance may go below zero, into credit, as any charge can). ``reason``: entered_in_error.
    Idempotent by ``nonce``; one billing.bonus_reversed event; allowed for a closed practice (R4-20).
    ActRefused('not_reversible'), ('reversed'), ('reason')."""
    return _reverse(BONUS, account, entry=entry, reason=reason, requested_by=requested_by, by=by, nonce=nonce)


# --- the hooks --------------------------------------------------------------------------------------------------------

def _settle(encounter_id, *, now: Optional[datetime] = None) -> dict:
    """Write what the document's rounds' ends owe: one not-charged row for each failed or cancelled round before its
    first round written done - and for a round resumed after a cancellation, that first run's end, whatever the round is
    now and whenever this runs (refutation BC-r3-2-0) - and its one charge once a round is written done. Idempotent (the
    rows' keys); the account is locked first, then the encounter, and the practice's row at the commit (the module's
    Lock order) - and a charged document, which has nothing more to write, returns before any lock (refutation
    BC-r4-1-0). Reads each round's number, state and finished_at, and when the encounter's code jobs were made and
    which carry a stop request (whether a member stopped that round: "stopped", else "interrupted"; and whether a
    second job, a Resume's, was made in its life).
    ``now`` is the charge's moment, which decides a monthly charge's bill - the clock read once the locks are held when
    it is None, as every caller leaves it (a sweep's own start may be minutes before its writes: refutation
    BC-r1-1-3). {'charged': n, 'not_charged': n}."""
    counts = {'charged': 0, 'not_charged': 0}
    document = models.BillableDocument.objects.filter(encounter_id=encounter_id).first()
    if document is None:  # never billable: an earlier review, before billing, a switch-back's upload
        return counts
    if models.LedgerEntry.objects.filter(kind=DOCUMENT_CHARGE, encounter_id=encounter_id).exists():
        # charged: nothing more is ever written for it (its earlier rounds' rows were written with its charge, in that
        # settle's transaction, and its later rounds are free), so no lock - every refresh of it (a member's decision)
        # queues this settle, and its wait on the document's row while a report of it was made held the practice's
        # account for the render: every upload, restart, act and settle of the practice waited (refutation BC-r4-1-0,
        # release 1's UP-4). The sweep never lists a charged document either (_unsettled)
        return counts
    with transaction.atomic():
        account = _locked(document.account_id)
        encounter = (models.Encounter.objects.select_for_update().only('id', 'workspace_id', 'destroyed_at')
                     .get(pk=encounter_id))
        ended = list(Round.objects.filter(encounter_id=encounter_id).order_by('number')
                     .values_list('number', 'state', 'finished_at'))
        written = set(models.LedgerEntry.objects.filter(encounter_id=encounter_id,
                                                        kind__in=(DOCUMENT_CHARGE, NOT_CHARGED))
                      .values_list('idem_key', flat=True))
        # every code job of the document, oldest first: when it was MADE, and whether a member's stop request stamped
        # it - never when the request came: studio.jobs stamps any job still queued or running, so a Stop can land on
        # a job after its round's end write (run_job saves the job only after it, and a dead worker leaves it
        # running), and a second Stop rewrites the first's time (refutations BC-r2-2-0, BC-r2-2-1)
        code_jobs = list(models.Job.objects.filter(encounter_id=encounter_id, kind=CODE_JOB).order_by('created_at')
                         .values_list('created_at', 'stop_requested_at'))
        done = next(((number, finished) for number, state_, finished in ended if state_ == Round.DONE), None)
        if done is None and encounter.destroyed_at is not None:
            # a tombstone: its rounds were deleted before its charge was written - its first done round is the kept
            # audit row's, at that row's time, its number gone with it (refutations BC-r2-0-0, BC-r2-1-0, BC-r2-3-2)
            finished = (_destroyed_done(encounter_id).order_by('created_at')
                        .values_list('created_at', flat=True).first())
            done = None if finished is None else (None, finished)
        for index, (number, state_, finished) in enumerate(ended):
            if done is not None and number > done[0]:
                continue  # later rounds are free and write nothing
            # the code jobs MADE in the round's own life - after the round before it ended, by the time it ended (or
            # until now, while it is queued or running again) - each with whether a member's Stop stamped it. A round's
            # jobs are made in its life (start_round and resume enqueue them in the round's own transaction, and a
            # round starts only once no job is queued or running), and only a queued or running job is ever stamped,
            # so a request that came after the round ended still names its own round, never the next (refutations
            # BC-r2-2-0, BC-r2-2-1); never the encounter's Stop as it is when the settle runs, which a later restart
            # lifts (refutation BC-r1-2-4)
            began = ended[index - 1][2] if index else None
            stops = [requested is not None for made, requested in code_jobs
                     if (began is None or made > began) and (finished is None or made <= finished)]
            ends = []
            if len(stops) > 1:
                # a second code job made in the round's life is a Resume's (start_round makes its first, and a requeue
                # reuses its job): the round's first run ended cancelled, whatever the round is now - a Resume before
                # that end's settle ran (billing off, a switch-back, a settle failing until the next tick) leaves no
                # trace of it in the round's state, number or finished_at (refutation BC-r3-2-0). Its ending is its
                # first job's Stop, so a later run's Stop never rewrites it: one round history, one ledger
                ends.append((f'nocharge:{encounter_id}:{number}', STOPPED_ENDING if stops[0] else INTERRUPTED_ENDING))
            if state_ in ENDED_STATES and (done is None or number < done[0]):
                # a failed round is never resumed (a retry starts a new number), so its failure is the round's last end
                # and has a key of its own beside its first stop's or interruption's (refutation BC-r1-2-5: one key a
                # round number kept a resumed round's first end, and its failure was never written)
                ends.append((f'nocharge:{encounter_id}:{number}' + (':failed' if state_ == Round.FAILED else ''),
                             FAILED_ENDING if state_ == Round.FAILED
                             else STOPPED_ENDING if any(stops) else INTERRUPTED_ENDING))
            for key, ending in ends:  # a round's first end's key is its cancellations' one key: the first one kept
                if key in written:
                    continue
                written.add(key)
                _write(account, kind=NOT_CHARGED, amount_cents=0, encounter=encounter, round_number=number,
                       reason=ending, idem_key=key)
                audit.record(account.practice, 'billing.not_charged', encounter=encounter, round=number, ended=ending)
                counts['not_charged'] += 1
        key = f'charge:{encounter_id}'
        if done is not None and key not in written:
            number, finished = done
            moment = _utc(now)  # the charge's own moment: the clock once its locks are held, unless given
            on_bill, period = False, None
            if document.method_at_upload == MONTHLY:
                current = figures(account, now=moment)
                if current.balance_cents - current.held_cents < document.price_cents:
                    # the bill of its round's UTC month while that month runs; once it has ended, that bill is closed
                    # (R4-4) and never grows, so the month the charge is written in (refutations BC-r1-0-2, BC-r1-2-7:
                    # a month with nothing else on its bill had no bill row, and a charge settled weeks late went on
                    # it, already past its due and pause days)
                    on_bill, period = True, max(bill_period(finished or moment), bill_period(moment))
                    # and never onto a bill whose row is written, whatever a moment says (BC-r1-1-3: a sweep's start
                    # before midnight, read after another sweep had closed the month)
                    while models.MonthlyBill.objects.filter(account_id=account.pk, period=period).exists():
                        period = _months_before(period, -1)
            entry = _write(account, kind=DOCUMENT_CHARGE, amount_cents=-document.price_cents, on_bill=on_bill,
                           bill_period=period, encounter=encounter, round_number=number, idem_key=key)
            audit.record(account.practice, 'billing.document_charged', encounter=encounter,
                         amount_cents=entry.amount_cents, on_bill=on_bill,
                         bill_period=period.isoformat() if period else None, round=number)
            counts['charged'] += 1
    return counts


def settle_soon(encounter_id) -> None:
    """studio.state.refresh's hook (transaction.on_commit, while billing is on): settle the document's charge or its
    not-charged rows - the account locked first, then the encounter, the practice's row at the commit; a charged
    document's returns before any lock (refutation BC-r4-1-0); idempotent; never raises into its caller (it logs the
    error's class and leaves the work to the sweep)."""
    if not enabled():
        return None
    try:
        _settle(encounter_id)
    except Exception as exc:  # noqa: BLE001 - logged by its class; the sweep settles it
        log.error('billing could not settle a document (%s); the sweep settles it', type(exc).__name__)
    return None


def check_upload(membership) -> Optional[Admission]:
    """studio.intake._create's hook, inside the upload's transaction: None while billing is off, reading nothing. Else
    the practice's billing account, made under its own lock when it has none yet (a data migration is refused), then
    locked; under enforce Refused (UPLOAD_PAUSED_* by the member's role) when uploads are paused; else the Admission
    record_billable writes (the price now, the method now, the mode). A Refused is raised by logic, never after a
    database error, so the transaction stays usable for intake's look at a duplicate attempt."""
    if not enabled():
        return None
    account = account_for(membership.workspace_id, create=True, lock=True)
    current = figures(account)
    if enforced() and current.paused:
        if current.paused == BILL_OVERDUE:
            sentence = UPLOAD_PAUSED_BILL
        elif membership.role == models.Membership.OWNER:
            sentence = UPLOAD_PAUSED_FUNDS_OWNER
        else:
            sentence = UPLOAD_PAUSED_FUNDS_MEMBER
        raise Refused(sentence, code=current.paused)
    return Admission(account.pk, current.price_cents, account.method, mode())


def record_billable(encounter, admission: Optional[Admission]) -> None:
    """studio.intake._create's hook, in the same transaction, before the first round is queued: the document's billable
    row from ``admission`` (nothing for None: billing off, or a document never billable)."""
    if admission is None:
        return None
    if not isinstance(admission, Admission):
        raise TypeError('record_billable takes the Admission check_upload answered.')
    models.BillableDocument.objects.create(encounter=encounter, account_id=admission.account_id,
                                           price_cents=admission.price_cents, method_at_upload=admission.method,
                                           mode=admission.mode)
    return None


def _restart_pause(document) -> Optional[tuple]:
    """Why a restart of ``document`` - billable, not yet charged, its account locked - is refused, or None: (the code,
    the sentence). Its practice's bill overdue (any method); or, for a document uploaded under prepaid, what is
    available without the document's own hold below its stored price. A document uploaded under pay as you go is never
    refused for funds, and a prepaid one is judged at its own stored price, so either may be admitted while the
    practice's figures say uploads are paused for funds (refutation BC-r4-2-1: pinned both ways, RestartTests).
    The sentence is RESTART_PAUSED while the practice's own figures say uploads are paused, else the document's own
    rule's, RESTART_PREPAID_SHORT (refutation BC-r1-2-0: after a switch to pay as you go, or a price change, the
    practice-wide sentence was untrue beside its figures)."""
    account = document.account
    current = figures(account)
    if current.paused == BILL_OVERDUE:
        return BILL_OVERDUE, RESTART_PAUSED
    if document.method_at_upload != PREPAID:
        return None
    own = document.price_cents if _held_documents(account.pk).filter(pk=document.pk).exists() else 0
    available = current.balance_cents - (current.held_cents - own) + current.credit_limit_cents
    if available >= document.price_cents:
        return None
    return NO_FUNDS, RESTART_PAUSED if current.paused else RESTART_PREPAID_SHORT


def _uncharged(encounter_id) -> bool:
    """Whether the document is not yet charged: none of its rounds written done and no charge row. Once False it stays
    False for a live document (a round written done is never undone, a charge row never removed), so a False read
    without a lock holds."""
    return not (Round.objects.filter(encounter_id=encounter_id, state=Round.DONE).exists()
                or models.LedgerEntry.objects.filter(kind=DOCUMENT_CHARGE, encounter_id=encounter_id).exists())


@contextlib.contextmanager
def _guarded_restart(encounter):
    with transaction.atomic():
        document = models.BillableDocument.objects.filter(encounter_id=encounter.pk).first()
        # never billable: never held, never charged, never refused. Charged, or one of its rounds written done: never
        # refused, and a restart never moves its hold (a charge is owed from its first done write), so no account lock -
        # and only such a document has a report to make, whose row studio.exports.create holds across its render: a
        # restart waiting on that row while holding the account held every upload, restart, act and settle of the
        # practice for the render (refutation BC-r4-1-0, release 1's UP-4)
        if document is not None and _uncharged(encounter.pk):
            document.account = _locked(document.account_id)  # the account locked, with its practice's closed_at
            uncharged = _uncharged(encounter.pk)  # read again under the lock: a round written done meanwhile
            # a closed practice starts no coding: the call's own refusal (jobs.CLOSED_MESSAGE) answers it, as intake
            # answers a closed practice's upload before check_upload (refutation BC-r1-2-1; a practice never reopens)
            if enforced() and uncharged and not _closed(document.account):
                refused = _restart_pause(document)
                if refused:
                    code, sentence = refused
                    raise Refused(sentence, code=code)
        yield


def restart_guard(encounter):
    """The hook of every path that starts a document's next round, around its call into studio.jobs or
    studio.decisions - studio.api.answers (answers, a change, a date correction: decisions.record_answers and
    record_changes), studio.api.resume, studio.api.retry, studio.api.addenda (a dictated note with its addenda) and
    studio.operator.retry: a context manager.
    contextlib.nullcontext() while billing is off - no transaction, nothing read. Else a transaction - holding the
    practice's account lock across the restart's commit for a billable document not yet charged (the account first,
    then the encounter, which the restart locks inside it); a document charged or written done, never refused and its
    hold never moved by a restart, takes no lock (refutation BC-r4-1-0: its report's render holds its row) - and under
    enforce Refused for a billable document not yet charged - none of its rounds written done - by its own method's
    rule at its stored price, its own hold aside (_restart_pause): while a bill is overdue, either method; and a
    prepaid document's while what is available is below its stored price - RESTART_PAUSED while the practice's figures
    say uploads are paused, else RESTART_PREPAID_SHORT. So a document uploaded under pay as you go, or a prepaid one its
    stored price still covers after a price rise, is admitted though the figures say uploads are paused for funds
    (refutation BC-r4-2-1: the lead's reading to ratify, NEEDS 1.11, 2.5). A document one of whose rounds was written
    done is charged (or its charge row is on its way), and its later rounds are never refused. Review again
    of an earlier review is never billable, so it is never refused. A closed practice's restart is not judged for money:
    the call's own refusal (jobs.CLOSED_MESSAGE) answers it. A refusal of the call's own (decisions.Refused,
    jobs.Refused) passes through the guard unchanged."""
    if not enabled():
        return contextlib.nullcontext()
    return _guarded_restart(encounter)


def _unsettled(limit: int) -> list:
    """The encounters of billable documents not charged whose rounds owe a row: one written done, one cancelled with no
    not-charged row, or one failed with no 'failed' row (its stop's or interruption's row, if any, is its first end's),
    or - a destroyed document - a done round its kept audit row records (_destroyed_done) - oldest first."""
    charged = models.LedgerEntry.objects.filter(kind=DOCUMENT_CHARGE, encounter_id=OuterRef('encounter_id'))
    done = Round.objects.filter(encounter_id=OuterRef('encounter_id'), state=Round.DONE)
    row = models.LedgerEntry.objects.filter(kind=NOT_CHARGED, encounter_id=OuterRef(OuterRef('encounter_id')),
                                            round_number=OuterRef('number'))
    unwritten = Round.objects.filter(encounter_id=OuterRef('encounter_id')).filter(
        Q(~Exists(row), state=Round.CANCELLED) | Q(~Exists(row.filter(reason=FAILED_ENDING)), state=Round.FAILED))
    return list(models.BillableDocument.objects.filter(~Exists(charged))
                .filter(Q(Exists(done)) | Q(Exists(unwritten)) | Q(Exists(_destroyed_done())))
                .order_by('created_at', 'id').values_list('encounter_id', flat=True)[:limit])


def _close_bills(now: datetime) -> int:
    """Write each MonthlyBill whose UTC month has ended (once: unique per account and month), with its audit event."""
    closed = models.MonthlyBill.objects.filter(account_id=OuterRef('account_id'), period=OuterRef('bill_period'))
    pending = sorted(set(models.LedgerEntry.objects.filter(on_bill=True, bill_period__lt=bill_period(now))
                         .filter(~Exists(closed)).order_by().values_list('account_id', 'bill_period')))
    written = 0
    for account_id, period in pending:
        try:
            with transaction.atomic():
                account = _locked(account_id)
                if models.MonthlyBill.objects.filter(account_id=account_id, period=period).exists():
                    continue
                bill = _bills_of([group for group in _ledger_groups(account_id) if group['bill_period'] == period],
                                 now)[period]
                models.MonthlyBill.objects.create(account=account, period=period, documents=bill.documents,
                                                  amount_cents=max(bill.amount_cents, 0), closed_at=now)
                audit.record(account.practice, 'billing.bill_closed', period=period.isoformat(),
                             documents=bill.documents, amount_cents=max(bill.amount_cents, 0))
                written += 1
        except Exception as exc:  # noqa: BLE001 - logged by its class; the next tick tries again
            log.error('billing could not close a monthly bill (%s)', type(exc).__name__)
    return written


def _months_before(period: date, count: int) -> date:
    months = period.year * 12 + period.month - 1 - count
    return date(months // 12, months % 12 + 1, 1)


def _overdue_bills(now: datetime) -> int:
    """Record billing.bill_overdue for each closed bill whose pause day came (in the last OVERDUE_LOOKBACK_DAYS) while
    it was unpaid - once, and again once a reversal reopened it (_reopens; R4-19): its pause day is then
    the later of its own and that reversal's date plus the pause days (_pauses_on, D509 9), so it is recorded on that
    day, never before, and a record made before the newest reopening of the bill does not count. The pause itself is
    the figures', from the dates; this is its record."""
    today, current = now.date(), bill_period(now)
    lookback = today - timedelta(days=OVERDUE_LOOKBACK_DAYS)
    periods = [period for period in (_months_before(current, count) for count in range(1, 5))
               if lookback <= bill_pauses_on(period) <= today]
    # and a bill a reversal reopened, however long after its own pause day: those whose newest reopening is recent
    # enough for its pause day to fall in the window
    since = datetime.combine(lookback - timedelta(days=bill_pause_days()), dt_time(0), tzinfo=dt_timezone.utc)
    reopened = models.LedgerEntry.objects.filter(account_id=OuterRef('account_id'), on_bill=True,
                                                 bill_period=OuterRef('period'), reopens=True, created_at__gte=since)
    written = 0
    for bill in (models.MonthlyBill.objects.filter(Q(period__in=periods) | Q(Exists(reopened)))
                 .order_by('period', 'account_id')):
        try:
            with transaction.atomic():
                account = _locked(bill.account_id)
                owed = dict(_outstanding(account.pk)).get(bill.period, 0)
                if owed <= 0:
                    continue
                last = (models.LedgerEntry.objects.filter(account_id=account.pk, on_bill=True,
                                                          bill_period=bill.period, reopens=True)
                        .aggregate(last=Max('created_at'))['last'])
                if not lookback <= _pauses_on(bill.period, last) <= today:
                    continue  # not yet past its pause day (a reversal moved it), or past the window
                recorded = models.AuditEvent.objects.filter(workspace_id=account.workspace_id,
                                                            event='billing.bill_overdue',
                                                            data__period=bill.period.isoformat())
                if last is not None:  # reopened: a record made before it was owed again is the earlier overdue's
                    recorded = recorded.filter(created_at__gte=last)
                if recorded.exists():
                    continue
                audit.record(account.practice, 'billing.bill_overdue', period=bill.period.isoformat(),
                             amount_cents=owed)
                written += 1
        except Exception as exc:  # noqa: BLE001 - logged by its class; the next tick tries again
            log.error('billing could not record an overdue bill (%s)', type(exc).__name__)
    return written


def sweep(now: Optional[datetime] = None) -> Optional[dict]:
    """studio.maintenance.billing_sweep's call, every tick while billing is on: the safety net of settle_soon (every
    billable document whose round ended with no row yet, SWEEP_DOCUMENTS a tick), then each monthly bill whose month
    closed, then each bill that became overdue. Its counts (ids and counts only); None while billing is off."""
    if not enabled():
        return None
    now = _utc(now)
    counts = {'documents': 0, 'charged': 0, 'not_charged': 0, 'failed': 0}
    for encounter_id in _unsettled(SWEEP_DOCUMENTS):
        try:
            settled = _settle(encounter_id)  # its charge's moment is its own write's, never this sweep's start
        except Exception as exc:  # noqa: BLE001 - logged by its class; the next tick tries again
            log.error('billing could not settle a document in its sweep (%s)', type(exc).__name__)
            counts['failed'] += 1
            continue
        counts['documents'] += 1
        counts['charged'] += settled['charged']
        counts['not_charged'] += settled['not_charged']
    counts['bills_closed'] = _close_bills(now)
    counts['bills_overdue'] = _overdue_bills(now)
    return counts


def worker_start() -> None:
    """run_worker's hook, once as the worker starts: None while billing is off, reading nothing. Else the startup sweep
    (what a switch-back window or a stopped worker left). Never raises."""
    if not enabled():
        return None
    try:
        sweep()
    except Exception as exc:  # noqa: BLE001 - logged by its class; the worker's ticks sweep again
        log.error('billing\'s startup sweep failed (%s)', type(exc).__name__)
    return None
