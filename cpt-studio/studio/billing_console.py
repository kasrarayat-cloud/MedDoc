"""Release 4 (the lead's R4-1 to R4-7, on the owner's D477-D479): the operator console's billing pages and acts - LANE
BS's module. Frozen in /home/claude/cpt-r4-20261130/s0/CONTRACT.md, sections T, R and A:

    GET  /ops/billing                              index: every practice's account by its figures (closed practices
                                                   too), recorded as ops.billing; no document is named
    GET  /ops/billing/export.csv                   export_csv: every account's ledger as a CSV, documents by reference,
                                                   recorded as ops.billing_export naming the documents it lists
    GET  /ops/billing/<workspace>                  account: one practice's account, bills, requests to add funds and
                                                   ledger (documents by reference), recorded as ops.billing_account
    POST /ops/billing/<workspace>/payment          payment: a payment received, recorded (R4-5: bank transfer or check);
                                                   with reverses=<a row of a payment>, that payment reversed (R4-19)
    POST /ops/billing/<workspace>/bonus            bonus: a bonus into the balance; with reverses=<its row>, a bonus
                                                   reversed (R4-19)
    POST /ops/billing/<workspace>/refund           refund: one charged document's refund
    POST /ops/billing/<workspace>/method           method: how the practice pays, on an owner's request
    POST /ops/billing/<workspace>/credit-limit     credit_limit: the practice's own credit limit, or its tier's again
    workspace_card(workspace)                      the workspace page's Billing card (ops_billing_card.html), or None
    encounter_line(encounter)                      the document page's "Charged to the practice" (ops_billing_line.html),
                                                   or None

Behind the console's own gate (studio.operator.operator_view): anyone who may not use the console gets exactly what an
unknown URL gets. While billing is off every page and act answers the operator what an unknown URL answers too (404:
release 3 had no such address), reading and recording nothing, and both fragments draw nothing (G1).

Every act: POST, the console's CSRF check, studio.second_factor.requires_recent_second_factor() (the key within five
minutes; the step-up redirect, the form not sent again), "Requested by" (studio.console's rule: at most 120 characters;
never in the practice's Billing view or its CSV, nor in the audit rows of its end-of-contract export: round 1,
BS-r1-1-4, and the integration's round 1, INT-r1-2-0), a reason from its fixed list for a bonus, a refund and a credit
limit (a payment's is how it was received; a change of method has none - CONTRACT P2 gives none, nor does the design),
and a guard against the form sent again. For a payment, a bonus and a credit limit that guard is the form's nonce, which
lane BC's writer keys its row by (CONTRACT section M: nonce:<uuid>): a nonce that already has a row is refused here as
"already sent" and writes nothing - judged under the account's lock, the lock lane BC's writer takes first, so a form
sent again while the first send is still in flight waits for its commit and is refused too (round 2, BS-r2-1-1).
A refund's nonce is read for its form only: CONTRACT M keys a refund by its charge (refund:<entry>), never by the nonce,
so a refund is once per charge (lane BC's 'refunded'; round 1, BS-r1-1-0), and a refund lane BC answers as a replay of
the charge's earlier one is answered 'refunded' too (round 3, BS-r3-1-1). A change of method carries the number of
changes of the method its page was drawn after: a form sent again once the method has changed since - its owner
switching back meanwhile included - is refused as out of date ('form'; round 1, BS-r1-0-1), but when the one change
since is that form's own (this operator, this Requested by, the method it asks for now in force) it is the form sent
twice, answered as already sent ('reused'; round 4, BS-r4-1-0); a change to the method in force is refused
('same_method'). A closed practice's account takes three acts only (the lead's R4-20): the payment of what it still
owes, the refund of a charge written after its close, and the reversal of a payment or a bonus - lane BC judges each
under the account's lock ('closed' beyond them); a bonus, a credit limit and a change of method are refused before
anything is read, as before. A reversal (the lead's R4-19, with the owner's D509) is drawn first as the account page's
reverse form (?reverse=<the row>): lane BC's preview of what it will do - the entry, its amount, which bill owes again
and how much, and the practice's balance, available funds and uploads after - then posted to the payment's or the
bonus's route with the key, Requested by, a reason from REVERSAL_REASONS and the form's nonce, judged again by lane BC
under the account's lock: the page's offer is never the check. Each act answers 303 back to the
account's page with ?done=<code> or ?error=<code> - fixed words, never text in an address. Lane BC's writers write each
act's row and its audit event (CONTRACT P2); this module writes none itself.

Every page is recorded before it is built (studio.read_audit; the console's _fail_closed answers 503 when it cannot be),
names documents by reference only - never a title, a file name or anything of a document's content - and shows the
practice's money as lane BC computes it (studio.billing_api's readings, the same the practice reads).

D358 and D461: nothing here reads a note's meaning or changes a code Fable returned. Of a coding round this module reads
its state and number only (the document line's "held"), never its codes, questions, answers or results.

Imports: this module may import studio.operator, studio.console, studio.billing, studio.billing_api, studio.models,
studio.jobs and studio.spend at its top; studio.operator and studio.console import it only inside the two pages that
include its fragments.
"""
from __future__ import annotations

import functools
import re
import uuid
from datetime import date, datetime, time as dt_time, timezone as dt_timezone

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Exists, Max, OuterRef, Sum, Value
from django.db.models.functions import Replace, Upper
from django.http import Http404, HttpResponse
from django.shortcuts import render
from django.utils import timezone

from . import billing, billing_api, bulk, console, customer, jobs, models, read_audit, spend
from .operator import _methods, _see_other, clean_reference, operator_view, short_reference
from .second_factor import requires_recent_second_factor

money = billing_api.money
METHODS = {billing.PREPAID: 'Prepaid balance', billing.MONTHLY: 'Pay as you go'}
# The status chip (the design's A:165, without its card): the key, its words and its tone (the console's chip classes).
# 'unrefused': under record lane BC's figures still read a practice paused, but nothing is refused (CONTRACT section 9),
# as the session block's can_upload reads it - so the practice uploads, and is never said to be unable to (round 3,
# BS-r3-2-3)
CHIPS = {'closed': ('Closed', ''), billing.PAUSED: ('Cannot upload', 'bad'), billing.LOW: ('Low balance', 'warn'),
         billing.OK: ('Can upload', 'ok'), 'unrefused': ('Would be paused', 'warn')}
SYSTEM = 'CPT Studio'  # who a row with no actor reads as (lane BC's settle and sweep, a ruled act)
REFUNDS_LISTED = 100  # the newest charged documents with no refund yet the refund form offers
BEFORE_BILLING = 'Not charged: uploaded while billing was off'
NOT_CHARGED_LINE = {'failed': 'Not charged: the coding review could not finish',
                    'stopped': 'Not charged: the coding review was stopped',
                    'interrupted': 'Not charged: the coding review was interrupted',
                    None: 'Not charged: the coding review did not finish'}
NOT_CHARGED_YET = 'Not charged yet'
# a document of a batch before its round 1 (studio.bulk: REFUTE-3's MONEY-2): its price held - prepaid - while its date
# of service is read or waits for a person, as billing's own hold reads it (_held_documents); never charged left out
WAITING_FOR_DATE = '{price} held until its date of service is known and its coding review finishes'
WAITING_FOR_DATE_MONTHLY = '{price}, charged when its coding review finishes, once its date of service is known'
LEFT_OUT_LINE = 'Not charged: left out when its date of service was asked for'
# Lane BC's backstop against a typed amount far beyond any real one: it refuses a payment, or an own credit limit,
# above it as 'amount' (its PAYMENT_MAX_CENTS = CREDIT_LIMIT_MAX_CENTS; lane BC's NEEDS item 8 leaves it the lead's to
# keep or drop). S0's stub names no such figure, so it is repeated here for the two sentences an operator reads, and
# tests/test_billing_console.py pins it to lane BC's own at the join (round 2, BS-r2-2-1)
BACKSTOP_CENTS = 10_000_000
DONE = {
    'payment': 'The payment was recorded. The practice sees it in its account activity.',
    'bonus': 'The bonus was added. The practice sees it in its account activity, with its reason.',
    'refund': 'The document was refunded. The practice sees the refund in its account activity, with its reason.',
    'method': 'How the practice pays was changed. The price of a document stays the same.',
    'credit_limit': "The practice's credit limit was changed. The practice sees the change in its account activity.",
    # R4-19: a reversal, as the practice reads it - its reason in plain words, never who reversed it or who asked
    'payment_reversed': ('The payment was reversed. The practice sees the reversal in its account activity, with its '
                         'reason; any bill it paid is owed again.'),
    'bonus_reversed': 'The bonus was reversed. The practice sees the reversal in its account activity, with its reason.',
    # round 2, BS-r2-0-0: a practice that pays as it goes has no credit limit (CONTRACT P2), so the act never claims
    # the limit holds its uploads there
    'credit_limit_monthly': ("The practice's credit limit was changed. It pays as it goes, where no credit limit "
                             'applies: the limit applies once it pays from a prepaid balance again. The practice sees '
                             'the change in its account activity.'),
}
ERRORS = {
    # R4-20: a closed practice's account takes three acts only, each judged by lane BC under the account's lock
    'closed': ('This practice is closed, so that cannot be done for it: only a payment of what it still owes, the refund '
               'of a document charged after it closed, and the reversal of a payment or a bonus can be recorded.'),
    'requested_by': ('Say who at the practice asked for this: at most 120 characters, with a letter or digit, never '
                     'patient details.'),
    'reason': 'Choose a reason from the list.',
    'amount': 'Choose one of the amounts offered.',
    # cents_of's rule (K9), stated as it reads: whole dollars or exactly two decimals (round 4, BS-r4-2-4)
    'payment_amount': ('Give the amount received in whole dollars or with exactly two decimals, such as 80 or 80.50: '
                       f'more than $0.00 and at most {money(BACKSTOP_CENTS)}.'),
    'paid_by': 'Choose how the payment was received: a bank transfer or a check.',
    'reference': ("Give the payment's reference: at most 60 letters, digits, spaces and . _ : / # -, with at least "
                  "one digit - never patient details, and nothing the practice never reads (credit, token, cost, "
                  "provider, an AI vendor's name, or a system detail such as a trace, a request id, an HTTP status "
                  "or a console address)."),
    'received_on': 'Give the day the payment was received, YYYY-MM-DD, no later than today (UTC).',
    'funds_request': "That request to add funds is not one of this practice's.",
    'answered': ('That request to add funds already has a payment recorded, so nothing more was done. The page shows '
                 'the account as it is now.'),
    'same_reference': ('A payment received that way with that reference is already recorded for this practice, so '
                       'nothing was done. If this is another payment with the same reference, tick "Another payment '
                       'with the same reference" and send it again.'),
    'limit': ('Give the credit limit in whole dollars or with exactly two decimals, such as 40 or 40.50 (0 to '
              f'{money(BACKSTOP_CENTS)}), or choose the limit its payments give.'),
    'note': ('The note for the practice can be at most 200 characters, with a letter or digit, no character that '
             "cannot be seen, and nothing the practice never reads (credit, token, cost, provider, an AI vendor's "
             'name, or a system detail such as a trace, a request id, an HTTP status or a console address).'),
    'method': 'Choose how the practice pays: a prepaid balance or pay as you go.',
    'same_method': 'The practice already pays that way: nothing changed.',
    'not_charged': 'That document has no charge of this practice to refund.',
    'refunded': 'That document was already refunded.',
    'not_prepaid': 'That act is for a prepaid account only.',
    'bill_paid': 'That bill is already paid.',
    'form': 'This form is out of date. Reload the page and try again.',
    'reused': 'This form was already sent, so nothing more was done. The page shows the account as it is now.',
    'refused': 'That could not be done. Reload the page and try again.',
    # R4-19: a reversal's own refusals (lane BC's codes, judged under the account's lock)
    'reversed': 'That payment or bonus was already reversed, so nothing more was done.',
    'not_reversible': ('Only a recorded payment or bonus of this practice can be reversed - never a charge, a refund, '
                       'a hold or a reversal - and a payment by the payment form, a bonus by the bonus form.'),
}
# R4-19: why a reversal is refused before its form is drawn (the account page's ?reverse=<row> names no such row)
NOT_REVERSIBLE = ('That entry cannot be reversed: only a recorded payment or bonus of this practice that was not '
                  'reversed yet can be, never a charge, a refund, a hold or a reversal.')
REVERSAL_ACTIONS = {billing.PAYMENT: ('payment', 'payment'), billing.BONUS: ('bonus', 'bonus')}  # (its words, its route)
# a closed practice's reverse form: its uploads are refused for its close, never for its money (round 1, INT-r1-1-5)
CLOSED_UPLOADS = 'Uploads stay refused: the practice is closed, whatever its money.'
EXPORT_HEADER = ('Practice', 'Practice id', 'When', 'What', 'Document', 'Who', 'Amount', 'On the monthly bill',
                 'Balance after', 'Requested by')
DOLLARS = re.compile(r'([0-9]{1,7})(?:\.([0-9]{2}))?')
DAY = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}')
CHANGES = re.compile(r'[0-9]{1,9}')  # the method form's count of changes, as the page writes it
ROUND_RUNNING = (models.CodingRound.QUEUED, models.CodingRound.RUNNING)  # a review yet to finish (round 5, BS-r5-0-0)


class Refusal(Exception):
    """An act this module refuses before lane BC is asked: ``code``, a key of ERRORS."""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


def _billing_on(view):
    """While billing is off, the operator gets what an unknown URL answers (404), before anything is read - after the
    console's gate and its method check (S0's route tests hold a console route's 405 to the other method)."""
    @functools.wraps(view)
    def wrapper(request, *args, **kwargs):
        if not billing.enabled():
            raise Http404()
        return view(request, *args, **kwargs)
    return wrapper


# --- what a page shows ------------------------------------------------------------------------------------------

def chip(workspace, figures) -> dict:
    """The status chip: a closed practice's; else, under record, a practice its figures read paused is one that would be
    paused once billing refuses, never one that cannot upload (round 3, BS-r3-2-3); else its state's."""
    if workspace.closed_at is not None:
        key = 'closed'
    elif figures.state == billing.PAUSED and not billing.enforced():
        key = 'unrefused'
    else:
        key = figures.state
    text, tone = CHIPS[key]
    return {'text': text, 'tone': tone}


def _day_text(value) -> str:
    return value.isoformat() if value is not None else ''


def _bill(bill):
    if bill is None:
        return None
    return {'period': bill.period.strftime('%B %Y'), 'documents': bill.documents, 'amount': money(bill.amount_cents),
            'paid': money(bill.paid_cents), 'state': bill.state, 'due_on': bill.due_on.isoformat(),
            'pauses_on': bill.pauses_on.isoformat()}


def summary(workspace, account, figures) -> dict:
    """The account card's figures, as lane BC gives them, in the console's words."""
    prepaid = figures.method == billing.PREPAID
    own = getattr(account, 'credit_limit_cents', None) is not None
    return {'method': METHODS.get(figures.method, figures.method), 'prepaid': prepaid,
            'price': money(figures.price_cents), 'balance': money(figures.balance_cents),
            'balance_cents': figures.balance_cents, 'held': money(figures.held_cents),
            # a balance below zero is owed (R4-3; CONTRACT J1: below 0 while credit is in use): round 2, BS-r2-2-3
            'owed': money(-figures.balance_cents) if figures.balance_cents < 0 else '',
            'limit': money(figures.credit_limit_cents),
            'limit_source': 'its own, set by CPT Studio' if own else 'from what it has paid in total',
            'used': money(figures.credit_used_cents) if figures.credit_used_cents > 0 else '',
            'available': money(figures.available_cents) if figures.available_cents is not None else '',
            'documents_left': figures.documents_left, 'paid': money(figures.paid_total_cents),
            'bill': _bill(figures.open_bill), 'unpaid': _bill(figures.unpaid_bill)}


def paused_sentence(figures) -> str:
    """Why the practice cannot upload, for the account page's notice; none under record, where nothing is refused and
    the practice uploads (CONTRACT section 9; round 3, BS-r3-2-3)."""
    if not billing.enforced():
        return ''
    if figures.paused == billing.NO_FUNDS:
        return ('What it has available, credit included, is below the price of one document. A payment recorded, a '
                'bonus or a higher credit limit lets it upload again.')
    if figures.paused == billing.BILL_OVERDUE:
        return (f'A monthly bill is unpaid {billing.bill_pause_days()} days past its due date. Recording its payment '
                'lets it upload again.')
    return ''


def people_of(lines) -> dict:
    return models.User.objects.in_bulk({line.entry.actor_id for line in lines if line.entry.actor_id})


def who(people, actor_id) -> str:
    """The console's Who: the account's label and username (the record), or CPT Studio for a row with no actor."""
    person = people.get(actor_id) if actor_id is not None else None
    return SYSTEM if person is None else f'{person.label()} ({person.get_username()})'


def reference_of(entry) -> dict | None:
    """A document a row names, by its short reference only - never its title."""
    if entry.encounter_id is None:
        return None
    encounter = entry.encounter
    return {'reference': short_reference(entry.encounter_id), 'url': f'/ops/encounters/{entry.encounter_id}',
            'destroyed': encounter is None or encounter.destroyed_at is not None}


def line_view(line, people, offered=frozenset()) -> dict:
    entry = line.entry
    return {'when': customer.iso(entry.created_at), 'what': line.text, 'detail': line.detail,
            # R4-19: the reverse form's address, on a recorded payment or bonus no reversal reverses (``offered``)
            'reverse': f'?reverse={entry.pk}#reverse' if entry.pk in offered else '',
            'requested_by': entry.requested_by, 'document': reference_of(entry), 'who': who(people, entry.actor_id),
            'amount': money(entry.amount_cents), 'on_bill': bool(entry.on_bill),
            'period': entry.bill_period.strftime('%B %Y') if entry.on_bill and entry.bill_period else '',
            'after': money(line.balance_after) if line.balance_after is not None else ''}


def standing_payments():
    """The payment rows that stand (R4-19): recorded payments - no reversal row - that no reversal reverses."""
    reversed_rows = models.LedgerEntry.objects.filter(reverses_id=OuterRef('pk'))
    return models.LedgerEntry.objects.filter(kind=billing.PAYMENT, reverses__isnull=True).filter(~Exists(reversed_rows))


def last_payments() -> dict:
    """{account id: when its newest payment that stands was made} - one statement over every account (a reversed
    payment added no funds: R4-19)."""
    return dict(standing_payments().values('account_id').annotate(last=Max('created_at'))
                .values_list('account_id', 'last'))


def month_start():
    now = timezone.now().astimezone(dt_timezone.utc)
    return datetime.combine(date(now.year, now.month, 1), dt_time(0), tzinfo=dt_timezone.utc)


def method_changes(account) -> int:
    """How many times the account's method has changed - its method_changed rows, which only grow (CONTRACT M: the
    ledger is append-only) - or 0 for a practice with no account yet: what the method form carries as drawn, and what
    the act compares it with (round 1, BS-r1-0-1)."""
    if account is None:
        return 0
    return models.LedgerEntry.objects.filter(account_id=account.pk, kind=billing.METHOD_CHANGED).count()


def own_change(account, wanted, user, requested_by) -> bool:
    """Whether the newest change of the account's method is the one a method form asks for, made by this operator with
    this Requested by - the method ``wanted`` in force (the locked row's), the newest method_changed row this operator's
    with this Requested by: read under the account's lock when exactly one change was made since the form was drawn, it
    is that form sent twice (a double click, a resend), whose change stands - answered as already sent ('reused'), never
    as out of date (round 4, BS-r4-1-0). The method is compared on the account, which every writer changes, never on
    the row's reason (lane BC writes the new method there; CONTRACT M names no such field)."""
    newest = (models.LedgerEntry.objects.filter(account_id=account.pk, kind=billing.METHOD_CHANGED)
              .order_by('-created_at', '-pk').first())
    return (newest is not None and account.method == wanted and newest.actor_id == user.pk
            and newest.requested_by == requested_by)


def refundable(account, *, closed_at=None) -> list:
    """The account's newest charged documents (at most REFUNDS_LISTED) with no refund yet: the refund form's choice -
    for a closed practice (``closed_at``), only the charges written after its close (R4-20)."""
    refunded = models.LedgerEntry.objects.filter(refund_of_id=OuterRef('pk'))
    query = models.LedgerEntry.objects.filter(account_id=account.pk, kind=billing.DOCUMENT_CHARGE)
    if closed_at is not None:
        query = query.filter(created_at__gt=closed_at)
    return list(query.annotate(bs_refunded=Exists(refunded)).filter(bs_refunded=False)
                .order_by('-created_at', '-pk')[:REFUNDS_LISTED])


def reversible(lines) -> set:
    """The ids of the rows among ``lines`` a reversal may be offered on (R4-19, D509 7): a recorded payment or bonus,
    never a reversal row, that no reversal reverses - one statement. The offer is never the check: lane BC judges the
    act again under the account's lock."""
    offered = {line.entry.pk for line in lines if line.entry.kind in billing.REVERSIBLE
               and getattr(line.entry, 'reverses_id', None) is None and line.entry.amount_cents > 0}
    if not offered:
        return set()
    return offered - set(models.LedgerEntry.objects.filter(reverses_id__in=offered).values_list('reverses_id',
                                                                                              flat=True))


def reverse_form(workspace, account, raw) -> dict:
    """The account page's reverse form (R4-19, D509 7) for the row ``raw`` names: what the reversal will do, from lane
    BC's preview - the entry and its amount, each part and where it is taken back from, each bill that owes again (how
    much, its due day and the day it pauses uploads), and the practice's balance, available funds, credit limit, paid in
    total and uploads now and after - or why no reversal is offered on it."""
    found = billing.reversal(account, uuid.UUID(raw)) if billing_api.CLIENT_KEY.fullmatch(raw or '') else None
    if found is None:
        return {'error': NOT_REVERSIBLE}
    entry, before, after = found.entry, found.before, found.after
    what, route = REVERSAL_ACTIONS[found.kind]
    if found.kind == billing.PAYMENT:
        how = ', '.join(part for part in (billing.PAID_BY.get(entry.paid_by), entry.reference) if part)
        described = (f'The payment of {money(found.amount_cents)} received on {_day_text(entry.received_on)}'
                     f'{f" ({how})" if how else ""}, recorded {customer.iso(entry.created_at)}.')
    else:
        reason = billing.BONUS_REASONS.get(entry.reason, '')
        described = (f'The bonus of {money(found.amount_cents)} given {customer.iso(entry.created_at)}'
                     f'{f" ({reason})" if reason else ""}.')
    if workspace.closed_at is not None:  # R4-20: a closed practice takes no upload, whatever its money (intake, D1)
        uploads = CLOSED_UPLOADS  # round 1, INT-r1-1-5: never "Uploads stay open", nor a pause for money
    elif not billing.enforced():
        uploads = 'Nothing is refused while billing records only.'
    elif after.paused == billing.NO_FUNDS:
        uploads = ('Uploads pause at once: what it has available, credit included, falls below the price of one '
                   'document.')
    elif after.paused == billing.BILL_OVERDUE:
        uploads = 'Uploads stay paused: a monthly bill is unpaid past its pause day.'
    else:
        uploads = 'Uploads stay open.' + (' A bill owed again pauses them from its pause day if it is not paid.'
                                          if found.bills else '')
    return {'what': what, 'action': f'/ops/billing/{workspace.pk}/{route}', 'entry': str(entry.pk),
            'described': described, 'amount': money(found.amount_cents),
            'parts': [{'amount': money(row.amount_cents),
                       'where': f"the {row.bill_period.strftime('%B %Y')} bill" if row.on_bill else 'the balance'}
                      for row in found.parts],
            'bills': [{'period': bill.period.strftime('%B %Y'), 'owed': money(bill.amount_cents - bill.paid_cents),
                       'due_on': bill.due_on.isoformat(), 'pauses_on': bill.pauses_on.isoformat()}
                      for bill in found.bills],
            'prepaid': after.method == billing.PREPAID,
            'balance': (money(before.balance_cents), money(after.balance_cents)),
            'available': (money(before.available_cents) if before.available_cents is not None else '',
                          money(after.available_cents) if after.available_cents is not None else ''),
            'documents_left': after.documents_left,
            'limit': (money(before.credit_limit_cents), money(after.credit_limit_cents)),
            'paid': (money(before.paid_total_cents), money(after.paid_total_cents)),
            'used': money(after.credit_used_cents) if after.credit_used_cents > 0 else '',
            'uploads': uploads, 'reasons': [(key, billing.REVERSAL_REASONS[key]) for key in found.reasons],
            'nonce': str(uuid.uuid4())}


# --- the pages -----------------------------------------------------------------------------------------------------

@operator_view
@_methods('GET')
@_billing_on
@read_audit.phi_read(read_audit.OPS_BILLING)
def index(request):
    """Every practice's account, open and closed, by lane BC's figures, with the four tiles and the practices that
    cannot upload - recorded as ops.billing before the page is built (it names no document)."""
    workspaces = list(models.Workspace.objects.select_related('category').order_by('name', 'pk'))
    accounts = []
    for workspace in workspaces:
        account = billing.account_for(workspace, create=True)
        accounts.append((workspace, account, billing.figures(account)))
    paid = last_payments()
    moved = (models.LedgerEntry.objects.filter(kind__in=(billing.BONUS, billing.REFUND), created_at__gte=month_start())
             .aggregate(total=Sum('amount_cents'))['total'] or 0)
    rows, stuck = [], []
    for workspace, account, figures in accounts:
        state = chip(workspace, figures)
        row = {'name': workspace.name, 'url': f'/ops/billing/{workspace.pk}', 'specialty': workspace.category.name,
               'method': METHODS.get(figures.method, figures.method),
               'available': money(figures.available_cents) if figures.available_cents is not None else '—',
               'documents_left': figures.documents_left, 'held': money(figures.held_cents),
               'bill': money(figures.open_bill.amount_cents) if figures.open_bill else '—',
               'chip': state['text'], 'tone': state['tone'],
               'last_paid': _day_text(paid[account.pk].date()) if account.pk in paid else 'Never'}
        rows.append(row)
        # cannot upload: paused while billing refuses - under record nothing is refused (round 3, BS-r3-2-3)
        if workspace.closed_at is None and figures.state == billing.PAUSED and billing.enforced():
            stuck.append(row)
    open_count = sum(1 for workspace, _account, _figures in accounts if workspace.closed_at is None)
    # money held is the balances above zero; a balance below zero is owed, and the two are never netted (round 2,
    # BS-r2-2-3) - what is owed is not CONTRACT's credit_used, which also counts holds beyond the balance
    owed = sum(max(-figures.balance_cents, 0) for _w, _a, figures in accounts)
    tiles = {'balances': money(sum(max(figures.balance_cents, 0) for _w, _a, figures in accounts)),
             'owed': money(owed) if owed else '',
             'bills': money(sum(figures.open_bill.amount_cents for _w, _a, figures in accounts if figures.open_bill)),
             'moved': money(moved), 'stuck': len(stuck), 'open': open_count}
    average = spend.average_document_cost(30)
    read_audit.record(request, view=read_audit.OPS_BILLING, encounter_ids=[], count=len(rows))
    return render(request, 'studio/ops_billing.html', console._context(
        'billing', rows=rows, stuck=stuck, tiles=tiles, price=money(billing.price_cents()),
        average=console.dollars(average) if average is not None else None, ceiling=console.dollars(jobs.ceiling_usd()),
        due_days=billing.bill_due_days(), pause_days=billing.bill_pause_days()))


@operator_view
@_methods('GET')
@_billing_on
@read_audit.phi_read(read_audit.OPS_BILLING_ACCOUNT)
def account(request, workspace_id):
    """One practice's account: lane BC's figures, its bills, its requests to add funds, one page of its ledger (newest
    first, ?before=<cursor> for an older one; documents by reference) and the acts' forms - for a closed practice only
    the three it takes (R4-20) - with, for ?reverse=<a row>, the reverse form and lane BC's preview of what the reversal
    will do (R4-19, D509 7) - recorded as ops.billing_account, naming every document the page names, before it is
    built."""
    workspace = console._workspace(workspace_id)
    raw = request.GET.get('before', '')
    before = raw if raw and billing_api.cursor_readable(raw) else None
    drawn = method_changes(billing.account_for(workspace))  # before the read: a change meanwhile makes the form stale
    read = billing_api.read_account(workspace, before=before, console=True)  # the asker's label (round 3, BS-r3-1-4)
    closed = workspace.closed_at is not None
    charges = refundable(read.account, closed_at=workspace.closed_at)  # a closed practice's: after its close (R4-20)
    people = people_of(read.lines)
    offered = reversible(read.lines)
    lines = [line_view(line, people, offered) for line in read.lines]
    asked = request.GET.get('reverse', '')
    reverse = reverse_form(workspace, read.account, asked) if asked else None
    owed = billing.owed_cents(read.account) if closed else None  # a closed practice's payment, at most (R4-20)
    named = list(dict.fromkeys([str(line.entry.encounter_id) for line in read.lines if line.entry.encounter_id]
                               + [str(entry.encounter_id) for entry in charges if entry.encounter_id]))
    paid = last_payments().get(read.account.pk)
    read_audit.record(request, view=read_audit.OPS_BILLING_ACCOUNT, workspace_id=workspace.pk, encounter_ids=named,
                      count=len(lines), filters={'before': before})
    figures = read.figures
    return render(request, 'studio/ops_billing_account.html', console._context(
        'billing', workspace=workspace, chip=chip(workspace, figures), figures=summary(workspace, read.account, figures),
        # a closed practice cannot upload whatever its money: no payment, bonus or limit lets it (round 1, INT-r1-1-5)
        paused='' if closed else paused_sentence(figures), closed=closed, unreadable=bool(raw) and before is None, lines=lines,
        older=read.next, newest=before is not None, last_paid=_day_text(paid.date()) if paid else 'Never',
        reverse=reverse, owed=money(owed) if owed else '', owes_nothing=owed == 0,
        bills=[_bill(bill) for bill in read.bills],
        requests=[{'id': str(item.row.pk), 'at': customer.iso(item.row.created_at), 'amount': money(item.row.amount_cents),
                   'by': item.by, 'answered': item.answered} for item in read.requests],
        charges=[{'document': str(entry.encounter_id), 'reference': short_reference(entry.encounter_id),
                  'amount': money(-entry.amount_cents), 'at': customer.iso(entry.created_at)}
                 for entry in charges if entry.encounter_id],
        bonus_amounts=[(str(amount), f'{money(amount)} ({amount // billing.price_cents()} document'
                                     f'{"" if amount // billing.price_cents() == 1 else "s"})')
                       for amount in billing.BONUS_AMOUNTS],
        bonus_reasons=list(billing.BONUS_REASONS.items()), refund_reasons=list(billing.REFUND_REASONS.items()),
        limit_reasons=list(billing.CREDIT_LIMIT_REASONS.items()), paid_by=list(billing.PAID_BY.items()),
        methods=list(METHODS.items()), method=figures.method, method_changes=drawn,
        today=billing_api.utc_today().isoformat(),
        nonces={name: str(uuid.uuid4()) for name in ('payment', 'bonus', 'refund', 'limit')},
        done=DONE.get(request.GET.get('done', '')), error=ERRORS.get(request.GET.get('error', ''))))


@operator_view
@_methods('GET')
@_billing_on
@read_audit.phi_read(read_audit.OPS_BILLING_EXPORT)
def export_csv(request):
    """Every practice's ledger, newest first within each practice, as a CSV - documents by reference only, each cell a
    spreadsheet would read as a formula made inert - recorded as ops.billing_export naming the documents it lists."""
    rows, named = [], []
    for workspace in models.Workspace.objects.order_by('name', 'pk'):
        read = billing_api.read_account(workspace, every_page=True, console=True)
        people = people_of(read.lines)
        for line in read.lines:
            entry = line.entry
            document = reference_of(entry)
            if entry.encounter_id:
                named.append(str(entry.encounter_id))
            rows.append([billing_api.neutral(workspace.name), str(workspace.pk), customer.iso(entry.created_at),
                         billing_api.neutral(billing_api.what_cell(line)),
                         (f"{document['reference']} (destroyed)" if document['destroyed'] else document['reference'])
                         if document else '', billing_api.neutral(who(people, entry.actor_id)),
                         billing_api.plain_amount(entry.amount_cents), billing_api.on_bill_cell(entry),
                         billing_api.plain_amount(line.balance_after) if line.balance_after is not None else '',
                         billing_api.neutral(entry.requested_by)])
    read_audit.record(request, view=read_audit.OPS_BILLING_EXPORT, encounter_ids=list(dict.fromkeys(named)),
                      count=len(rows))
    response = HttpResponse(billing_api.csv_bytes(EXPORT_HEADER, rows), content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = (f'attachment; filename="cpt-studio-billing-all-'
                                       f'{billing_api.utc_today().isoformat()}.csv"')
    return response


# --- the acts ------------------------------------------------------------------------------------------------------

def _back(workspace, key, code):
    return _see_other(f'/ops/billing/{workspace.pk}?{key}={code}')


def _act(request, workspace_id, done, act, *, amount='refused', closed=False):
    """Run ``act(workspace)``: 303 back to the account's page with ?done=<the DONE code ``act`` answers, else
    ``done``>, or ?error=<code> for a refusal of this module's (Refusal) or of lane BC's rules (ActRefused) - a closed
    practice's before anything is read, unless ``closed``: an act R4-20 allows a closed practice (a payment, the refund
    of a charge written after its close, a reversal), which lane BC judges under the account's lock. Lane BC's 'amount'
    is answered by ``amount``, the act's own amount sentence (a bonus's listed amounts, a payment's or a credit limit's
    dollars: round 2, BS-r2-2-1); an act with none reads the general refusal, never another act's sentence."""
    workspace = console._workspace(workspace_id)
    try:
        if workspace.closed_at is not None and not closed:
            raise Refusal('closed')
        answered = act(workspace)
    except Refusal as refused:
        return _back(workspace, 'error', refused.code)
    except billing.ActRefused as refused:
        code = amount if refused.code == 'amount' else refused.code
        return _back(workspace, 'error', code if code in ERRORS else 'refused')
    return _back(workspace, 'done', answered if answered in DONE else done)


def _requested_by(request) -> str:
    try:
        return console._requested_by(request)
    except console.Refused:
        raise Refusal('requested_by') from None


def _choice(request, name, choices, code) -> str:
    value = request.POST.get(name, '')
    if not isinstance(value, str) or value not in choices:
        raise Refusal(code)
    return value


def _nonce(request) -> uuid.UUID:
    """The form's nonce (a UUID the page made); 'form' when the form carries none."""
    value = request.POST.get('nonce', '')
    if not isinstance(value, str) or not billing_api.CLIENT_KEY.fullmatch(value):
        raise Refusal('form')
    return uuid.UUID(value)


def _unused(nonce):
    """A nonce lane BC already keyed a row by (nonce:<uuid>, CONTRACT section M) is a form sent before: refused, so the
    second send writes nothing whatever it asks."""
    if models.LedgerEntry.objects.filter(idem_key=f'nonce:{nonce}').exists():
        raise Refusal('reused')


def _reverse(request, workspace, kind):
    """A reversal (R4-19): the row it names (``reverses``, a UUID), a reason from REVERSAL_REASONS, Requested by and the
    form's nonce - under the account's lock, the nonce unused, then lane BC's writer, which judges again that the row is
    a recorded payment (``kind`` payment) or bonus of this practice no reversal reverses, and the reason its kind allows.
    A nonce lane BC finds naming another act (another practice's form at once) is a form sent again too ('reused')."""
    requested_by = _requested_by(request)
    reason = _choice(request, 'reason', billing.REVERSAL_REASONS, 'reason')
    nonce = _nonce(request)
    named = request.POST.get('reverses', '')
    if not isinstance(named, str) or not billing_api.CLIENT_KEY.fullmatch(named):
        raise Refusal('not_reversible')
    writer = billing.reverse_payment if kind == billing.PAYMENT else billing.reverse_bonus
    with transaction.atomic():  # the account's lock first (CONTRACT P2): forms sent at once are judged in turn
        account = billing.account_for(workspace, create=True, lock=True)
        _unused(nonce)
        try:
            writer(account, entry=uuid.UUID(named), reason=reason, requested_by=requested_by, by=request.user,
                   nonce=nonce)
        except ValueError:
            raise Refusal('reused') from None
    return f'{kind}_reversed'


def cents_of(value):
    """Dollars as typed - whole digits, or with exactly two decimals - as whole cents; None for anything else (no
    float is ever made)."""
    text = value.strip() if isinstance(value, str) else ''
    found = DOLLARS.fullmatch(text)
    if found is None:
        return None
    return int(found.group(1)) * 100 + int(found.group(2) or 0)


def reference_key(text):
    """A payment's reference as same_reference compares it - case and spaces aside (round 2, BS-r2-1-0 and BS-r2-2-0):
    upper case with every space removed, of a column's name or of a Value, so 'CHK 1001', 'chk1001' and 'C HK 10 01'
    are one reference. Exact: clean_reference leaves ' ' as a reference's only white space and lets through ASCII only
    (studio.operator.REFERENCE_RE, as lane BC's own rule), and both sides go through the database's UPPER, as iexact
    did."""
    return Replace(Upper(text), Value(' '), Value(''))


def day_of(value):
    """A day as YYYY-MM-DD, no later than today (UTC); None otherwise."""
    if not isinstance(value, str) or not DAY.fullmatch(value):
        return None
    try:
        day = date.fromisoformat(value)
    except ValueError:
        return None
    return day if day <= billing_api.utc_today() else None


def _note(request) -> str:
    """A bonus's note for the practice (console._field's rules, at most 200 characters), refused when it holds a word the
    practice never reads (billing_api.never_read)."""
    try:
        note = console._field(request, 'note', limit=200, label='The note')
    except console.Refused:
        raise Refusal('note') from None
    if billing_api.never_read(note):
        raise Refusal('note')
    return note


@operator_view
@_methods('POST')
@_billing_on
@requires_recent_second_factor()
def payment(request, workspace_id):
    """A payment received (R4-5): the amount in dollars, bank transfer or check, its reference, the day it was received,
    the request to add funds it answers (optional), Requested by and the form's nonce. One payment received is recorded
    once (round 1, BS-r1-2-1; BL 3.2 keyed a payment by its outside reference, and CONTRACT M keys it by the form's nonce
    alone, which every load of the page makes afresh): under the account's lock - the lock lane BC's writer takes first,
    so forms sent at once are judged in turn - a payment naming a request that a payment already answers is refused
    ('answered'; the page offers only one no payment answers), and so is one received the same way with a reference
    already recorded for this practice, case and spaces aside - every space, a space typed or left out inside it
    included (reference_key; round 2, BS-r2-1-0 and BS-r2-2-0) - ('same_reference'), unless the form says it is
    another payment with the same reference. A payment reversed stands no more (R4-19): it answers its request no more
    and its reference blocks no other. With ``reverses`` (the row of a payment) the form is the payment's reversal
    (_reverse). Both are allowed for a closed practice (R4-20): lane BC records a closed practice's payment up to what it
    still owes, and refuses it 'closed' beyond."""
    def act(workspace):
        if 'reverses' in request.POST:
            return _reverse(request, workspace, billing.PAYMENT)
        requested_by = _requested_by(request)
        amount = cents_of(request.POST.get('amount'))
        if not amount:
            raise Refusal('payment_amount')
        paid_by = _choice(request, 'paid_by', billing.PAID_BY, 'paid_by')
        try:
            reference = clean_reference(request.POST.get('reference'))
        except ValueError:
            raise Refusal('reference') from None
        if billing_api.never_read(reference):  # the practice reads it (CONTRACT J2's payment detail)
            raise Refusal('reference')
        received_on = day_of(request.POST.get('received_on'))
        if received_on is None:
            raise Refusal('received_on')
        nonce = _nonce(request)
        with transaction.atomic():  # the account's lock first (CONTRACT P2): forms sent at once are judged in turn
            account = billing.account_for(workspace, create=True, lock=True)
            _unused(nonce)
            asked, funds_request = request.POST.get('funds_request', ''), None
            if asked:
                try:
                    funds_request = models.FundsRequest.objects.filter(pk=asked, account_id=account.pk).first()
                except (ValueError, TypeError, ValidationError):
                    funds_request = None
                if funds_request is None:
                    raise Refusal('funds_request')
                if standing_payments().filter(funds_request_id=funds_request.pk).exists():
                    raise Refusal('answered')
            if request.POST.get('same_reference') != 'yes' and standing_payments().filter(
                    account_id=account.pk, paid_by=paid_by).alias(
                    same_key=reference_key('reference')).filter(same_key=reference_key(Value(reference))).exists():
                raise Refusal('same_reference')
            try:
                billing.record_payment(account, amount_cents=amount, paid_by=paid_by, reference=reference,
                                       received_on=received_on, requested_by=requested_by, by=request.user,
                                       nonce=nonce, funds_request=funds_request)
            except ValueError:  # one nonce another practice's act keys at once (INT-r1-3-1): as _reverse answers
                raise Refusal('reused') from None
    return _act(request, workspace_id, 'payment', act, amount='payment_amount', closed=True)


@operator_view
@_methods('POST')
@_billing_on
@requires_recent_second_factor()
def bonus(request, workspace_id):
    """A bonus into the balance: one of the fixed amounts, a reason from its list, an optional note the practice reads
    (at most 200 characters), Requested by and the form's nonce. With ``reverses`` (a bonus's row) the form is the
    bonus's reversal (_reverse), which a closed practice takes too (R4-20); a closed practice's bonus is refused before
    anything is read."""
    def act(workspace):
        if 'reverses' in request.POST:
            return _reverse(request, workspace, billing.BONUS)
        requested_by = _requested_by(request)
        amount = {str(value): value for value in billing.BONUS_AMOUNTS}.get(request.POST.get('amount'))
        if amount is None:
            raise Refusal('amount')
        reason = _choice(request, 'reason', billing.BONUS_REASONS, 'reason')
        note = _note(request)
        nonce = _nonce(request)
        with transaction.atomic():  # the account's lock first, as a payment's: forms sent at once are judged in turn
            account = billing.account_for(workspace, create=True, lock=True)
            _unused(nonce)
            try:
                billing.give_bonus(account, amount_cents=amount, reason=reason, note=note, requested_by=requested_by,
                                   by=request.user, nonce=nonce)
            except ValueError:  # one nonce another practice's act keys at once (INT-r1-3-1): as _reverse answers
                raise Refusal('reused') from None
    return _act(request, workspace_id, 'bonus', act, amount='amount', closed='reverses' in request.POST)


@operator_view
@_methods('POST')
@_billing_on
@requires_recent_second_factor()
def refund(request, workspace_id):
    """The refund of one charged document of this practice (named by its id), a reason from its list, Requested by and
    the form's nonce, which is read for its form only (round 1, BS-r1-1-0): CONTRACT M keys a refund by its charge,
    refund:<entry>, so the same form sent again naming another charged document refunds that document too, once, and
    the nonce keys no row. Once per charge: lane BC answers the same refund sent again (the same operator, reason and
    Requested by) with its first row, marked replayed, which writes nothing - answered here as 'refunded', the document
    already refunded, as is any other refund of that charge, which lane BC refuses ('refunded'); never 'done' for a send
    that refunded nothing (round 3, BS-r3-1-1). Not 'reused': the nonce keys no row, so a form sent again and a second
    tab cannot be told apart, and "already refunded" is true of both. A closed practice's refund reaches lane BC, which
    refunds a charge written after its close and refuses any other 'closed' (R4-20)."""
    def act(workspace):
        requested_by = _requested_by(request)
        reason = _choice(request, 'reason', billing.REFUND_REASONS, 'reason')
        nonce = _nonce(request)
        document = request.POST.get('document', '')
        if not isinstance(document, str) or not billing_api.CLIENT_KEY.fullmatch(document):
            raise Refusal('not_charged')
        account = billing.account_for(workspace)
        entry = None if account is None else models.LedgerEntry.objects.filter(
            account_id=account.pk, encounter_id=uuid.UUID(document), kind=billing.DOCUMENT_CHARGE).first()
        if entry is None:
            raise Refusal('not_charged')
        row = billing.refund_document(account, entry=entry, reason=reason, requested_by=requested_by, by=request.user,
                                      nonce=nonce)
        if getattr(row, 'replayed', False):  # lane BC answered the charge's earlier refund: nothing was written
            raise Refusal('refunded')
    return _act(request, workspace_id, 'refund', act, closed=True)


@operator_view
@_methods('POST')
@_billing_on
@requires_recent_second_factor()
def method(request, workspace_id):
    """How the practice pays, changed on an owner's request (the practice can switch by itself, but not to pay as you go
    while its uploads are paused or its own limit is set - billing_api.METHOD_HELD, round 2: this switch is the
    operator's decision, made whatever the pause or the limit): prepaid or monthly,
    Requested by, and the number of changes of the method the page was drawn after (its hidden 'changes'). No reason
    list exists for a change of method (CONTRACT P2; the design shows none), and P2's change_method takes no nonce - M
    keys its row by a fresh one - so the form's guard against being sent again is that count (round 1, BS-r1-0-1 and
    BS-r1-1-1): compared under the account's lock with the method_changed rows as they now stand, it refuses as out of
    date ('form') a form sent again once the method has changed since the page was drawn - the practice's owner
    switching back meanwhile included - and a second tab drawn before such a change, writing nothing. When the one
    change since the page was drawn is this form's own - this operator's, with this Requested by, the method it asks for
    in force (own_change) - the form was sent twice (a double click, a resend, in flight or after): its change stands,
    and it is answered as already sent ('reused'), writing nothing more, never told to try again (round 4, BS-r4-1-0).
    A change to the method in force is refused ('same_method'). The contract's "a reason key, a form nonce" for this act
    is NEEDS 20."""
    def act(workspace):
        requested_by = _requested_by(request)
        wanted = _choice(request, 'method', METHODS, 'method')
        drawn = request.POST.get('changes', '')
        if not isinstance(drawn, str) or not CHANGES.fullmatch(drawn):
            raise Refusal('form')
        with transaction.atomic():  # the account's lock first (CONTRACT P2): a change made meanwhile is counted
            account = billing.account_for(workspace, create=True, lock=True)
            changes = method_changes(account)
            if changes == int(drawn) + 1 and own_change(account, wanted, request.user, requested_by):
                raise Refusal('reused')  # this form sent twice: the change it asks for was made, once (BS-r4-1-0)
            if changes != int(drawn):
                raise Refusal('form')
            billing.change_method(account, method=wanted, by=request.user, requested_by=requested_by)
    return _act(request, workspace_id, 'method', act)


@operator_view
@_methods('POST')
@_billing_on
@requires_recent_second_factor()
def credit_limit(request, workspace_id):
    """The practice's own credit limit (R4-3: in dollars, 0 or more) or its tier's again ('tier'), a reason from its
    list, Requested by and the form's nonce. On a practice that pays as it goes no credit limit applies (CONTRACT P2):
    the act is done all the same - the limit applies once the practice pays from a prepaid balance again, and while its
    own limit is set its owners cannot switch to pay as you go by themselves (billing_api.METHOD_HELD) - and answers
    'credit_limit_monthly', which says so (round 2, BS-r2-0-0)."""
    def act(workspace):
        requested_by = _requested_by(request)
        use = request.POST.get('use', '')
        if use == 'tier':
            limit = None
        elif use == 'own':
            limit = cents_of(request.POST.get('limit'))
            if limit is None:
                raise Refusal('limit')
        else:
            raise Refusal('limit')
        reason = _choice(request, 'reason', billing.CREDIT_LIMIT_REASONS, 'reason')
        nonce = _nonce(request)
        with transaction.atomic():  # the account's lock first, as a payment's: forms sent at once are judged in turn
            account = billing.account_for(workspace, create=True, lock=True)
            _unused(nonce)
            try:
                billing.set_credit_limit(account, limit_cents=limit, reason=reason, requested_by=requested_by,
                                         by=request.user, nonce=nonce)
            except ValueError:  # one nonce another practice's act keys at once (INT-r1-3-1): as _reverse answers
                raise Refusal('reused') from None
            return 'credit_limit_monthly' if account.method == billing.MONTHLY else None
    return _act(request, workspace_id, 'credit_limit', act, amount='limit')


# --- the two fragments (CONTRACT T2, T3) -------------------------------------------------------------------------

def workspace_card(workspace):
    """The context of the workspace page's Billing card (CONTRACT section T2), or None - nothing read - while billing
    is off; the fragment then draws nothing. Its status, how the practice pays, the price, and what is available or on
    this month's bill, with a link to the account."""
    if not billing.enabled():
        return None
    account = billing.account_for(workspace, create=True)
    figures = billing.figures(account)
    price = money(figures.price_cents)
    if figures.method == billing.MONTHLY:
        on_bill = money(figures.open_bill.amount_cents) if figures.open_bill else money(0)
        line = f"Pay as you go, {price} a document. {on_bill} on this month's bill."
    else:
        line = f'Prepaid balance, {price} a document. {money(figures.available_cents)} available.'
        if figures.credit_used_cents > 0:
            line += f' Using credit: {money(figures.credit_used_cents)} of {money(figures.credit_limit_cents)}.'
    state = chip(workspace, figures)
    return {'url': f'/ops/billing/{workspace.pk}', 'chip': state['text'], 'tone': state['tone'], 'line': line}


def encounter_line(encounter):
    """The context of the document page's "Charged to the practice" row (CONTRACT section T3), or None - nothing read -
    while billing is off; the fragment then draws nothing. One of: its charge ("$8.00, from the balance" or "on the
    monthly bill", ", then refunded"); once one of its rounds was written done and until its charge row is written,
    whatever a later round did (round 4, BS-r4-2-2), that a coding review finished and its charge is not recorded yet -
    its price held, prepaid - and never that it waits for the review to finish, which a finished review made untrue
    (round 5, BS-r5-0-0); while a round is queued or running and none was written done, its price held until the
    review finishes (the design's sentence, A:264) (or, for a document paid as it goes, that it is charged when its
    review finishes - from the balance when that covers the price, else onto the bill (CONTRACT P2), so neither sentence
    names a destination before the charge row: round 2, BS-r2-2-2, which departs from BL S8's literal "charged to the
    bill"); why it was not charged; or that it was uploaded while billing was off (no billable row)."""
    if not billing.enabled():
        return None
    url = f'/ops/billing/{encounter.workspace_id}'
    billable = models.BillableDocument.objects.filter(encounter_id=encounter.pk).first()
    if billable is None:
        return {'text': BEFORE_BILLING, 'url': url}
    entries = list(models.LedgerEntry.objects.filter(
        encounter_id=encounter.pk, kind__in=(billing.DOCUMENT_CHARGE, billing.REFUND, billing.NOT_CHARGED))
        .order_by('-created_at', '-pk'))
    charge = next((entry for entry in entries if entry.kind == billing.DOCUMENT_CHARGE), None)
    if charge is not None:
        text = f"{money(-charge.amount_cents)}, {'on the monthly bill' if charge.on_bill else 'from the balance'}"
        if any(entry.kind == billing.REFUND for entry in entries):
            text += ', then refunded'
        return {'text': text, 'url': url}
    # every round's state, newest first, in one statement: a round written done owes the charge whatever a later round
    # did (R4-2; CONTRACT P2's charge), and lane BC holds a prepaid one's price until the settle or the sweep writes the
    # charge row (its _held_documents), so the line reads held - or, paid as it goes, its price - never "Not charged"
    # meanwhile (round 4, BS-r4-2-2); and it says that a review finished, never "until the coding review finishes": no
    # review need be running, and the hold becomes the charge, never released (round 5, BS-r5-0-0)
    states = list(models.CodingRound.objects.filter(encounter_id=encounter.pk).order_by('-number')
                  .values_list('state', flat=True))
    latest = states[0] if states else None
    price, prepaid = money(billable.price_cents), billable.method_at_upload == billing.PREPAID
    if models.CodingRound.DONE in states:  # a review finished: its charge is owed, its row not written yet
        text = (f'{price} held: a coding review finished, and its charge is not recorded yet' if prepaid
                else f'{price}: a coding review finished, and its charge is not recorded yet')
        return {'text': text, 'url': url}
    if latest in ROUND_RUNNING:  # the design's sentence (A:264), while the review runs and none has finished
        text = (f'{price} held until the coding review finishes' if prepaid
                else f'{price}, charged when the coding review finishes')
        return {'text': text, 'url': url}
    waiting = bulk.pending_state(encounter) if latest is None else None  # the stored state alone: no statement
    if waiting == bulk.LEFT_OUT:
        return {'text': LEFT_OUT_LINE, 'url': url}
    if waiting in bulk.WAITING:
        return {'text': (WAITING_FOR_DATE if prepaid else WAITING_FOR_DATE_MONTHLY).format(price=price), 'url': url}
    newest = next((entry for entry in entries if entry.kind == billing.NOT_CHARGED), None)
    if newest is None:
        return {'text': NOT_CHARGED_YET if latest is None else NOT_CHARGED_LINE[None], 'url': url}
    # the row's own ending first, as the ledger reads it (round 2, BS-r2-1-3 and BS-r2-2-4), else its round's event
    ended = billing_api.ended_by(newest, billing_api.ended_of(encounter.workspace_id, [newest]))
    return {'text': NOT_CHARGED_LINE[ended], 'url': url}
