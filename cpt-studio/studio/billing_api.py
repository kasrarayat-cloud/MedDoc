"""Release 4 (the lead's R4-1 to R4-7, on the owner's D477-D479): the customer's billing API - LANE BS's module.

The requests, answers and refusals are frozen in /home/claude/cpt-r4-20261130/s0/CONTRACT.md, section J, and in
ops/verification/customer-contract.json (billing_session, billing, billing_funds_request, billing_method):

    GET  /api/billing                 summary: the practice's billing block (J1), one page of its ledger (?before=<the
                                      cursor the last page gave>), its monthly bills and its requests to add funds -
                                      recorded as member.billing, naming the documents whose titles the page shows,
                                      before it is served (J2)
    GET  /api/billing/activity.csv    activity_csv: the whole ledger as a CSV, a browser navigation (outside the client
                                      contract, as a report's download is), recorded as member.billing_download (J3)
    POST /api/billing/funds-request   funds_request: an owner's request to add funds {amount_cents, client_key} (R4-5):
                                      CPT Studio sends the payment details; nothing is paid on this site (J4)
    POST /api/billing/method          method: an owner's switch {method: prepaid | monthly} (J5)
    session_block(membership)         GET /api/session's 'billing' (J1): None while billing is off, reading nothing

While billing is off (the default) the block is None and no endpoint reads or records anything: past the gates every
customer API view keeps (CONTRACT section R: 401 signed out, 405 to the other method, 409 to another page build - the
CSV never), each answers 404 {"error": "Not found."} (J2 to J5): the API's not-found answer, not release 3's HTML 404
for an address it never had (G1: no billing row written, nothing refused; round 1 of the integration's refutation,
INT-r1-5-1). Every member reads; only the practice's
active owners act (403 otherwise, with the sentence the page shows); another practice's member reads nothing of this
one, because every read is scoped through the caller's own active membership, as studio.api's are.

Every figure is lane BC's (studio.billing, CONTRACT section P2): the block, the ledger page, the bills and the acts.
This module adds only what a page shows of them - never a balance, a hold, a state or a documents-left figure computed
again - with four readings the contract's functions leave to it, each exact by the contract's own rules and each named
in lane BS's NEEDS.md for the lead:

- A ledger row's balance after it (J2's balance_after_cents): the ledger is append-only and the balance is the sum of
  the amounts not on a bill (R17), so the newest row's balance after is the account's balance and each older row's is
  the next newer one's less that newer row's amount. A first page starts from lane BC's balance; a later page from the
  sum of the not-on-bill amounts of the rows older than its cursor, which names the last row shown (studio.paging's
  form). Both read one REPEATABLE READ snapshot, so no row lands between the balance read and the page read - under no
  row lock (round 1, BS-r1-0-2): the account's lock is lane BC's writers' (an upload's check, the worker's settle, a
  restart, an operator's act), and no member's read, a viewer's download of the whole ledger included, ever makes one
  of them wait. A row on a monthly bill moves no balance and shows none.
- Which method a method_changed row started (J2's "Pay as you go started" or "Prepaid balance started"): every account
  starts prepaid and a change to the method it already has is refused (same_method), so each such row switches the
  method; the newest one started the method in force, and each older one the other method of the next newer one.
- How a not_charged round ended, and the limit a credit_limit_changed row set: neither is a field of the row in CONTRACT
  section M. A not_charged row's ending is read from the row itself first - lane BC writes failed, stopped or
  interrupted into its reason (a fixed key, section M), and writes a round stopped or interrupted, resumed and then
  failed as two rows of one round number, so the round's last event would give both rows its ending (round 2,
  BS-r2-1-3 and BS-r2-2-4; NEEDS 3) - and only for a row that carries none from the audit event lane BC writes with it
  (section A: billing.not_charged's round and ended, by its document and round). The limit is read from
  billing.credit_limit_changed's to_cents, the k-th newest event for the k-th newest row, only while the two counts
  agree - else no detail rather than a wrong one.
- Which rows are parts of one act (round 4, BS-r4-2-0): lane BC writes one payment received, or one document's refund,
  as a row a part - each bill it goes to, then the rest into the balance - keyed by the payment's form nonce
  (nonce:<n>, then nonce:<n>:<k>) or naming the refund's charge (refund_of). A part's detail says what of the act's
  whole it is and where it went ("$8.00 of $80.00, to the November 2026 bill"), the whole summed over every row of the
  act, on any page, in the page's snapshot; an act of one row reads as before.

Never on a customer answer: an AI cost, a username (a member who asked to add funds reads by their own name, or as
UNNAMED_ASKER when they have none of their own: round 1, BS-r1-1-3), an operator's name (an operator's act reads as
CPT Studio's, studio.customer.OPERATOR), the "Requested by" of an operator's act, or a
key or word the customer denylist forbids (CONTRACT S0-7: "credit" only in "credit limit" and its own phrases).

D358 and D461: nothing here reads a note's meaning or changes a code Fable returned. Billing reads three fields of a
coding round - state, number and finished_at - and nothing else of it; this module reads none of a round at all.

Imports: this module may import studio.api, studio.customer, studio.billing and studio.models at its top (studio.customer
imports it only inside session_json); studio.billing_console imports it, never the reverse.
"""
from __future__ import annotations

import csv
import io
import re
import uuid
from datetime import timezone as dt_timezone
from typing import Any, NamedTuple, Optional

from django.db import transaction
from django.db.models import Count, Exists, OuterRef, Q, Subquery, Sum
from django.db.models.functions import Substr
from django.http import Http404, HttpResponse, JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from . import billing, customer, models, paging, read_audit
from .access import active_membership
from .api import ApiError, _payload, _recorded, api_view

# --- the customer's sentences (fixed words; the page shows each as served) --------------------------------------------
OWNERS_FUNDS = "Only your practice's owners can add funds."
OWNERS_METHOD = "Only your practice's owners can change how it pays."
CLOSED = 'This practice is closed, so its billing cannot change. Its documents can still be read.'
NOT_SAVED = 'This change could not be saved. Reload the page and try again.'
FUNDS_KEY = 'The request key must be a UUID.'
FUNDS_MONTHLY = 'Your practice pays on a monthly bill, so it has no prepaid balance to add funds to.'
FUNDS_OTHER_PRACTICE = 'That request was made for another practice. Reload the page and try again.'
FUNDS_RECEIVED = 'CPT Studio received your request for {amount}. It will send your practice the payment details.'
METHOD_UNKNOWN = 'Choose how your practice pays: prepaid or monthly.'
METHOD_SAME = 'Your practice already pays that way.'
# Round 2, BS-r2-0-0 (R4-3): uploads paused for funds start again when CPT Studio records a payment or raises the limit,
# and a limit CPT Studio set is its own act - no credit limit applies to pay as you go (CONTRACT P2), so an owner's
# switch to it is held while either stands. Never the word "credit" (S0-7 allows it in no other JSON value).
METHOD_HELD = ('Your practice cannot switch to pay as you go while its uploads are paused, or while CPT Studio has set '
               'its limit. Ask CPT Studio to change how it pays.')
METHOD_DONE = {billing.MONTHLY: 'Your method is now pay as you go.',
               billing.PREPAID: 'Your method is now a prepaid balance.'}
CURSOR_UNREADABLE = 'That part of the account activity could not be read. Open it again.'

# --- the ledger's words (J2: the server writes each row's text and detail) --------------------------------------------
TEXTS = {billing.DOCUMENT_CHARGE: 'Document', billing.NOT_CHARGED: 'Not charged', billing.PAYMENT: 'Payment received',
         billing.BONUS: 'Bonus from CPT Studio', billing.REFUND: 'Refund from CPT Studio',
         billing.FUNDS_REQUESTED: 'Funds requested', billing.CREDIT_LIMIT_CHANGED: 'Credit limit changed by CPT Studio'}
METHOD_STARTED = {billing.MONTHLY: 'Pay as you go started', billing.PREPAID: 'Prepaid balance started'}
OTHER_METHOD = {billing.PREPAID: billing.MONTHLY, billing.MONTHLY: billing.PREPAID}
# billing.not_charged's 'ended' (CONTRACT section A), and the sentence of a round whose event is not found
ENDED = {'failed': 'The coding review could not finish.', 'stopped': 'The coding review was stopped.',
         'interrupted': 'The coding review was interrupted.'}
DID_NOT_FINISH = 'The coding review did not finish.'
BY_CPT_STUDIO = 'By CPT Studio'  # a method an operator changed, at an owner's request (never the operator's name)
LIMIT_SET = 'The new limit is {amount}'
LIMIT_TIER = 'Back to the limit your payments give'
DESTROYED = 'A destroyed document'
ASKED_BY = '{amount}, asked by {who}'
# A payment received or a document's refund that lane BC writes as more than one row - its record_payment writes a part
# for each bill still owed, in the order they pause, and the rest into the balance; its refund_document the part off the
# charge's bill and the rest into the balance - reads as one act: each part says what of the act's whole it is and where
# it went, never as a whole act of its own (round 4, BS-r4-2-0: one check read as two payments received, one refund as
# two refunds). An act of one row reads as before.
PART_OF = '{part} of {whole}, {where}'
PART_WHERE = {billing.PAYMENT: 'to the {month} bill', billing.REFUND: 'off the {month} bill'}
PART_A_BILL = {billing.PAYMENT: 'to a monthly bill', billing.REFUND: 'off a monthly bill'}  # a bill with no month
PART_BALANCE = 'into the balance'
# A reversal's row (the lead's R4-19, the owner's D509 10): the practice reads it in these words, with its date and its
# amount - never an operator's name, never Requested by, and no word that blames the practice for an operator's mistake.
# Its detail names the payment or bonus it reverses and, for a payment written in parts, what each part takes back
REVERSED_TEXT = {(billing.PAYMENT, billing.ENTERED_IN_ERROR): 'Payment reversed: entered in error',
                 (billing.PAYMENT, billing.RETURNED_UNPAID): ('Payment reversed: returned unpaid (the check or transfer '
                                                              'did not clear)'),
                 (billing.BONUS, billing.ENTERED_IN_ERROR): 'Bonus reversed: entered in error'}
REVERSED_KIND = {billing.PAYMENT: 'Payment reversed', billing.BONUS: 'Bonus reversed'}  # a reason with no words
REVERSES_PAYMENT = 'It reverses the payment of {amount} received on {day}{how}.'
REVERSES_BONUS = 'It reverses the bonus of {amount} given on {day}.'
REVERSAL_WHERE = 'owed again on the {month} bill'
REVERSAL_BALANCE = 'taken back from the balance'
REVERSAL = 'reversal'  # the act of a reversal's rows (_act_of), by the reversal's own form nonce
NONCE_KEY = 'nonce:'  # a payment's rows are keyed nonce:<the form's nonce>, then nonce:<the nonce>:<k> (lane BC)
NONCE_CHARS = 36  # a nonce as a key spells it: a UUID's canonical text
# J1's 'by' for an asker with no name of their own - no display name, or one that is the username (manage.py provision's
# default): never a username on the practice's surfaces (round 1, BS-r1-1-3). The console keeps the label: in its
# Requests table, its Who, and its own reading of the ledger's "asked by" detail (read_account's console; round 3,
# BS-r3-1-4)
UNNAMED_ASKER = 'an owner of your practice'
NOT_CHARGED_EVENT, CREDIT_LIMIT_EVENT = 'billing.not_charged', 'billing.credit_limit_changed'

# J3: the CSV's columns, in order (never Credit or Debit), and the first characters a spreadsheet reads as a formula
CSV_HEADER = ('When', 'What', 'Document', 'Amount', 'On the monthly bill', 'Balance after')
FORMULA_START = ('=', '+', '-', '@', '\t', '\r')
# ... and a ';' inside a cell starts another cell where a spreadsheet's list separator is ';' (most continental
# European locales), which honours a quote only as a cell's first character: a formula's character after a ';', past
# any white space or quote, gets an apostrophe too (round 2, BS-r2-2-5) - and so does the end of the cell: a quoted
# cell whose ';' has nothing after it but white space or quotes ended at the writer's closing quote, where a ';' reader
# opened a quoted cell that ran past the record's line break into the next record (round 4, BS-r4-2-1)
INNER_FORMULA = re.compile(r'(;[ \t\r\n\xa0"]*)(?=[=+\-@]|\Z)')
# ... and a line break inside a quoted cell ends a ';' reader's record there, since that reader honours the quote only as
# a cell's first character, so whatever follows opens the next record; a tab opens a cell FORMULA_START calls live.
# Every run of tabs, carriage returns and line feeds in a text cell is written as one space before the rules above
# apply (round 3, BS-r3-2-0): titles, notes, references and Requested by are one line already, but an account's display
# name - which manage.py provision stores as given - reaches the files as an asker's name and the console's Who
CELL_BREAKS = re.compile(r'[\t\r\n]+')
CLIENT_KEY = re.compile(r'[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}')
# The words a practice never reads (CORE-UX-DESIGN.md section 0 rule 6; the customer denylist's word rules), whole words
# in any case: text an operator types that the practice reads - a bonus's note, a payment's reference - holds none
NEVER_READ = re.compile(r'\b(?:credits?|tokens?|costs?|providers?)\b', re.IGNORECASE)
# ... nor anything a hard rule of the customer denylist catches (round 1, BS-r1-2-0: a trace, a request or rule id, a
# vendor, an HTTP status, a latency, an endpoint, a console address, a vendor-style id and the rest of rule 6). The
# denylist (ops/verification/customer-denylist.json) is repeated here because ops/ is not in the image
# (deploy/.dockerignore), as studio.customer repeats its name rules; tests/test_billing_api.py pins every hard rule of
# the file to this copy and this copy's allowed strings to the file's. never_read reads them as ops/scan_customer.py
# does: the allowed strings removed first, then each rule ASCII-only and case-insensitive, or with its case as written.
# Every hard rule covers the page (dom), the JSON and the files, where a note or a reference is served.
DENYLIST_ALLOWED = (
    'cpt-studio-customer-report@1',
    'cpt-studio-customer-report@2',
    'cpt-studio-customer-export@3',
    'cpt-studio-customer-export@4',
    'cpt-studio-record-bundle@1',
    'cpt-studio-practice-export@1',
    'cpt.quillmd.com',
)
DENYLIST_HARD = (  # (the rule's id, its source, whether it reads case as written)
    ('provider_name', r'(?<![a-z0-9])(?:corti|astra|fable|openai|anthropic|claude|gemini|google)(?![a-z0-9])', False),
    ('provider_name_joined', r'(?:Corti|Astra|Fable|Openai|OpenAI|Anthropic|Claude|Gemini|Google)(?=[A-Z])'
                             r'|(?<=[a-z])(?:Corti|Astra|Fable|Openai|OpenAI|Anthropic|Claude|Gemini|Google)', True),
    ('model_id', r'\b(?:gpt|claude|gemini)-[a-z0-9]', False),
    ('interpreter_model', r'\b(?:gemini-4-(?:argon|carbon)|claude-fable-5-2)\b', False),
    ('adapter_version', r'@cptstudio-\d|\bcpt-studio:[a-z]', False),
    ('versioned_id', r'\b[a-z][a-z0-9]*[._-][a-z_][a-z0-9_]*@\d+\b', False),
    ('long_hex', r'(?<![0-9a-f])[0-9a-f]{32,}(?![0-9a-f])', False),
    ('vendor_id', r'\b(?:req|resp|msg|call|chatcmpl|toolu)[_-][a-z0-9]{6,}', False),
    ('rule_id', r'\b(?:provider|services?|evidence|pfs|mue|cpt|ncci|scope|facts|context|extraction|reference)'
                r'\.[a-z_]{2,}\b', False),
    ('rule_id_word', r'\brule[ _-]?ids?\b', False),
    ('vendor', r'\bvendors?\b', False),
    ('token', r'\btokens?\b', False),
    ('credit', r'\bcredits?\b', False),
    ('trace', r'\b(?:traces?|traceback)\b', False),
    ('trace_link', r'#trace\b|/trace\b', False),
    ('operator_url', r'/ops/', False),
    ('admin_host', r'(?<![a-z0-9.-])admin\.quillmd\.com(?![a-z0-9-])', False),
    ('sha256', r'\bsha-?256\b', False),
    ('tool_call', r'\btool[ _-]?(?:calls?|loops?|use)\b', False),
    ('request_id', r'\b(?:request|response)[ _-]?ids?\b', False),
    ('estimated_cost', r'\bestimated[ _-]?costs?\b|\bcost[ _-]?usd\b', False),
    ('latency', r'\blatency(?:[ _-]?ms)?\b', False),
    ('http_status', r'\bHTTP\s?\d{3}\b', False),
    ('endpoint', r'\bendpoints?\b', False),
    ('replay', r'\breplay(?:ed|s)?\b', False),
    ('provider_machinery', r'\bprovider[ _-](?:runs?|modes?|responses?|requests?|usage|calls?|errors?|names?|outcomes?'
                           r'|results?|locks?)\b', False),
    ('model_words', r'\bmodels?[ _-](?:requested|answered|ids?|names?)\b|\b(?:requested|returned)[ _-]models?\b',
     False),
    ('orchestration', r'\b(?:orchestrat[a-z]*|adapters?)\b', False),
)
_DENYLIST_RULES = tuple(re.compile(source, re.ASCII if case_sensitive else re.ASCII | re.IGNORECASE)
                        for _rule, source, case_sensitive in DENYLIST_HARD)
_DENYLIST_ALLOWED_LONGEST_FIRST = tuple(sorted(DENYLIST_ALLOWED, key=len, reverse=True))
REQUESTS_SHOWN = 10  # the newest requests to add funds the billing page lists
INTEGER_PKS = frozenset({'AutoField', 'BigAutoField', 'SmallAutoField', 'IntegerField', 'BigIntegerField',
                         'SmallIntegerField', 'PositiveIntegerField', 'PositiveBigIntegerField'})


# --- money as the pages show it: integer cents only ------------------------------------------------------------------

def cents(value) -> int:
    """``value`` when it is a whole number of cents (an int, never a bool); TypeError otherwise - a billing figure that
    is anything else is never served (R19: integer cents only; no float, no Decimal)."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError('A billing amount is a whole number of cents.')
    return value


def cents_or_none(value) -> Optional[int]:
    return None if value is None else cents(value)


def whole(value) -> int:
    """``value`` when it is a whole number (an int, never a bool): a count lane BC gives (documents, documents left)."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError('A billing count is a whole number.')
    return value


def money(value) -> str:
    """Cents as dollars to the cent: 800 -> '$8.00', -800 -> '-$8.00', 200000 -> '$2,000.00', 1 -> '$0.01'."""
    value = cents(value)
    whole, part = divmod(abs(value), 100)
    return f'{"-" if value < 0 else ""}${whole:,}.{part:02d}'


def dollars(value) -> str:
    """Cents as the bounds sentence names them: whole dollars without cents ('$8', '$2,000'), else money()."""
    value = cents(value)
    return f'{"-" if value < 0 else ""}${abs(value) // 100:,}' if value % 100 == 0 else money(value)


def plain_amount(value) -> str:
    """Cents as a CSV amount (J3): '-8.00', '80.00', '0.00' - no sign for zero, no dollar sign, no separators."""
    value = cents(value)
    whole, part = divmod(abs(value), 100)
    return f'{"-" if value < 0 else ""}{whole}.{part:02d}'


def neutral(cell) -> str:
    """A CSV cell a spreadsheet never reads as a formula (J3): written on one line, every run of tabs and line breaks
    one space (CELL_BREAKS), then a cell whose first character, or first after leading white space, is one of
    FORMULA_START gets a leading apostrophe, and so does a formula's character after a ';' inside it, or the cell's end
    after a ';' (INNER_FORMULA), for a spreadsheet that reads ';' as its list separator. Amounts are written by
    plain_amount and never pass here."""
    text = INNER_FORMULA.sub(r"\1'", CELL_BREAKS.sub(' ', '' if cell is None else str(cell)))
    if text and (text[0] in FORMULA_START or text.lstrip(' \t\r\n ')[:1] in FORMULA_START[:4]):
        return "'" + text
    return text


def sentence(text) -> str:
    return text if not text or text[-1] in '.!?' else f'{text}.'


def never_read(text) -> bool:
    """Whether ``text``, typed by an operator for the practice to read, holds a word the practice never reads
    (NEVER_READ), an AI vendor's or model's name (studio.customer.shown would change it) or anything a hard rule of the
    customer denylist catches (DENYLIST_HARD, read as ops/scan_customer.py reads it: the allowed strings removed first):
    such text is refused where it is typed (the console's acts, billing_grant), and served through customer.shown
    wherever it came from."""
    text = text or ''
    cleaned = text
    for allowed in _DENYLIST_ALLOWED_LONGEST_FIRST:
        cleaned = cleaned.replace(allowed, ' ')
    return (bool(NEVER_READ.search(text)) or customer.shown(text) != text
            or any(rule.search(cleaned) for rule in _DENYLIST_RULES))


# --- the block (J1) -----------------------------------------------------------------------------------------------

def bill_json(bill) -> Optional[dict]:
    """J1's bill from lane BC's Bill, or None."""
    if bill is None:
        return None
    return {'period': bill.period.isoformat(), 'documents': whole(bill.documents), 'amount_cents': cents(bill.amount_cents),
            'paid_cents': cents(bill.paid_cents), 'state': bill.state, 'due_on': bill.due_on.isoformat(),
            'pauses_on': bill.pauses_on.isoformat()}


class Request(NamedTuple):
    """A request to add funds as both pages read it: lane BC's FundsRequest row, whether a payment recorded names it,
    the label of the member who asked (the console's, which may be the username) and the name the practice reads
    (``shown``: the label, or UNNAMED_ASKER for an asker with no name of their own - J1, never a username)."""
    row: Any
    answered: bool
    by: str
    shown: str


def _with_person(queryset):
    """``queryset`` of requests to add funds, each with the asking account's name, username and kind and whether a
    payment names it - in its own statement (CONTRACT section M's fields; no join a page reads twice)."""
    person = models.User.objects.filter(pk=OuterRef('requested_by_id'))
    # a payment naming it that stands: one reversed answers it no more (R4-19), so it can be answered again
    reversed_rows = models.LedgerEntry.objects.filter(reverses_id=OuterRef('pk'))
    paid = models.LedgerEntry.objects.filter(funds_request_id=OuterRef('pk'), kind=billing.PAYMENT,
                                             reverses__isnull=True).filter(~Exists(reversed_rows))
    return queryset.annotate(bs_answered=Exists(paid), bs_name=Subquery(person.values('display_name')[:1]),
                             bs_username=Subquery(person.values('username')[:1]),
                             bs_kind=Subquery(person.values('actor_kind')[:1]))


def _requests(rows) -> list:
    found = []
    for row in rows:
        name, username = row.bs_name or '', row.bs_username or ''
        label = models.User(display_name=name, username=username, actor_kind=row.bs_kind or models.User.HUMAN).label()
        found.append(Request(row, bool(row.bs_answered), label, label if name and name != username else UNNAMED_ASKER))
    return found


def requests_of(account, *, limit) -> list:
    """The account's newest requests to add funds (at most ``limit``), newest first, as Request - one statement."""
    return _requests(_with_person(models.FundsRequest.objects.filter(account_id=account.pk))
                     .order_by('-created_at', '-pk')[:limit])


def request_json(request_row: Optional[Request]) -> Optional[dict]:
    """J1's funds_request: its id, amount, when, who asked (the member's label, or UNNAMED_ASKER for an asker with no
    name of their own: never a username) and whether a payment recorded answers it."""
    if request_row is None:
        return None
    row = request_row.row
    return {'id': str(row.pk), 'amount_cents': cents(row.amount_cents), 'at': customer.iso(row.created_at),
            'by': request_row.shown, 'answered': request_row.answered}


def block_json(figures, membership, newest: Optional[Request]) -> dict:
    """J1's billing_session from lane BC's Figures for ``membership``'s practice. can_upload: whether an upload would be
    admitted now, a viewer's role aside - an open practice, and not paused while billing refuses (under record nothing is
    refused); can_act: an active owner of an open practice (who may ask to add funds and change the method)."""
    workspace = membership.workspace
    open_practice = workspace.closed_at is None
    return {'method': figures.method, 'price_cents': cents(figures.price_cents),
            'balance_cents': cents(figures.balance_cents), 'held_cents': cents(figures.held_cents),
            'credit_limit_cents': cents(figures.credit_limit_cents),
            'credit_used_cents': cents(figures.credit_used_cents),
            'available_cents': cents_or_none(figures.available_cents),
            'documents_left': None if figures.documents_left is None else whole(figures.documents_left),
            'state': figures.state, 'paused': figures.paused,
            'can_upload': open_practice and not (billing.enforced() and figures.paused is not None),
            'can_act': (open_practice and bool(membership.active)
                        and membership.role == models.Membership.OWNER),
            'bill': bill_json(figures.open_bill), 'unpaid_bill': bill_json(figures.unpaid_bill),
            'funds_request': request_json(newest)}


def session_block(membership):
    """GET /api/session's 'billing' (CONTRACT section J1): None while billing is off - nothing read. Otherwise the block
    of ``membership``'s practice: lane BC's account (made under its own lock the first time a practice's billing is
    read) and figures, and the newest request to add funds with whether it was answered - this module's one statement.
    Never an AI cost, a username or an operator's name."""
    if not billing.enabled():
        return None
    account = billing.account_for(membership.workspace, create=True)
    figures = billing.figures(account)
    newest = requests_of(account, limit=1)
    return block_json(figures, membership, newest[0] if newest else None)


# --- the ledger as both pages read it ---------------------------------------------------------------------------

class Line(NamedTuple):
    """One ledger row as a page shows it: lane BC's LedgerEntry, its text and detail (the server's words, J2) and the
    balance after it (None for a row on a monthly bill, which moves no balance)."""
    entry: Any
    text: str
    detail: Optional[str]
    balance_after: Optional[int]


class Top(NamedTuple):
    """What a ledger page starts from: the balance after its newest row, the method in force after it, and how many
    credit_limit_changed rows are newer than it."""
    balance: int
    method: str
    newer_limits: int


class Read(NamedTuple):
    account: Any
    figures: Any
    lines: list
    next: Optional[str]
    bills: list
    requests: list


def integer_pk() -> bool:
    """Whether lane BC's LedgerEntry has an integer primary key (studio.paging reads a cursor's id by its kind)."""
    return models.LedgerEntry._meta.pk.get_internal_type() in INTEGER_PKS


def cursor_readable(raw) -> bool:
    """Whether ``raw`` is a ledger cursor exactly as studio.paging writes one (the form lane BC's ledger_page gives)."""
    position = paging.parse(raw, integer_pk=integer_pk())
    return position is not None and paging.cursor_of(*position) == raw


def _top(account, figures, before) -> Top:
    """The balance, the method and the newer limit rows a page starts from (see the module): lane BC's figures for a
    first page; for a later one, one statement over the account's rows by the cursor's position - the not-on-bill
    amounts of the rows older than it, and the method_changed and credit_limit_changed rows at it or newer."""
    if before is None:
        return Top(cents(figures.balance_cents), figures.method, 0)
    moment, key = paging.parse(before, integer_pk=integer_pk())
    older = Q(created_at__lt=moment) | Q(created_at=moment, pk__lt=key)
    found = models.LedgerEntry.objects.filter(account_id=account.pk).aggregate(
        balance=Sum('amount_cents', filter=older & Q(on_bill=False)),
        methods=Count('pk', filter=~older & Q(kind=billing.METHOD_CHANGED)),
        limits=Count('pk', filter=~older & Q(kind=billing.CREDIT_LIMIT_CHANGED)))
    method = figures.method if found['methods'] % 2 == 0 else OTHER_METHOD[figures.method]
    return Top(found['balance'] or 0, method, found['limits'])


def ended_of(workspace_id, entries) -> dict:
    """{(document id, round number): how it ended} for the not_charged rows among ``entries`` of the practice
    ``workspace_id``, from billing.not_charged (CONTRACT section A: its document, round and ended) - one statement, only
    when there are such rows; the newest event of a round wins (AuditEvent's order), so it is ended_by's reading of a
    row that carries no ending of its own."""
    wanted = {entry.encounter_id for entry in entries if entry.kind == billing.NOT_CHARGED and entry.encounter_id}
    if not wanted:
        return {}
    found = {}
    for encounter_id, data in models.AuditEvent.objects.filter(
            workspace_id=workspace_id, event=NOT_CHARGED_EVENT, encounter_id__in=wanted).values_list(
            'encounter_id', 'data'):
        if isinstance(data, dict) and type(data.get('round')) is int and data.get('ended') in ENDED:
            found[(str(encounter_id), data['round'])] = data['ended']
    return found


def ended_by(entry, ended) -> Optional[str]:
    """How the round of the not_charged row ``entry`` ended: the row's own ending first - lane BC writes failed,
    stopped or interrupted into its reason, and writes a round stopped or interrupted, resumed and then failed as two
    rows of one round number, each with its own ending (round 2, BS-r2-1-3 and BS-r2-2-4; NEEDS 3's closing) - else,
    for a row that carries none, its round's billing.not_charged event (``ended``, from ended_of), else None."""
    if entry.reason in ENDED:
        return entry.reason
    return ended.get((str(entry.encounter_id), entry.round_number))


def _asked(entries, *, console=False) -> dict:
    """{funds request id: (its amount, its asker's name)} for the funds_requested rows among ``entries``: the name the
    practice reads (Request.shown: the label, or UNNAMED_ASKER) for the detail its page and its CSV show, or with
    ``console`` the label the console keeps (Request.by), for the console's account page and export (round 3,
    BS-r3-1-4: never words addressed to the practice in the operator's record)."""
    wanted = {entry.funds_request_id for entry in entries
              if entry.kind == billing.FUNDS_REQUESTED and entry.funds_request_id is not None}
    if not wanted:
        return {}
    return {item.row.pk: (item.row.amount_cents, item.by if console else item.shown)
            for item in _requests(_with_person(models.FundsRequest.objects.filter(pk__in=wanted)))}


def _limits(account, entries, newer) -> dict:
    """{entry id: its detail} for the credit_limit_changed rows among ``entries`` (newest first), each the limit its
    billing.credit_limit_changed event set (to_cents; null: the tier's again) - the k-th newest event for the k-th newest
    row, ``newer`` such rows being newer than this page. Both are written in one of lane BC's transactions under the
    account's lock, so their orders agree; while their counts differ, no row gets a detail (never a wrong limit)."""
    rows = [entry for entry in entries if entry.kind == billing.CREDIT_LIMIT_CHANGED]
    if not rows:
        return {}
    events = models.AuditEvent.objects.filter(workspace_id=account.workspace_id, event=CREDIT_LIMIT_EVENT)
    if events.count() != models.LedgerEntry.objects.filter(account_id=account.pk,
                                                           kind=billing.CREDIT_LIMIT_CHANGED).count():
        return {}
    found = {}
    data_rows = events.order_by('-created_at', '-pk').values_list('data', flat=True)[newer:newer + len(rows)]
    for entry, data in zip(rows, data_rows):
        to = data.get('to_cents', 'absent') if isinstance(data, dict) else 'absent'
        if to is None:
            found[entry.pk] = LIMIT_TIER
        elif type(to) is int and to >= 0:
            found[entry.pk] = LIMIT_SET.format(amount=money(to))
    return found


def _act_of(entry):
    """The act a payment's or a refund's row is a part of: a payment's form nonce (lane BC keys the first part
    nonce:<nonce> and each later one nonce:<nonce>:<k>, as its record_payment reads them back), a refund's charge
    (refund_of: lane BC's refund:<charge> and refund:<charge>:balance, once per charge); None for any other row, and
    for a payment keyed otherwise (round 4, BS-r4-2-0). A reversal's rows (R4-19) are one act of their own, by the
    reversal's form nonce (lane BC keys them as a payment's: nonce:<n>, then nonce:<n>:<k>)."""
    if getattr(entry, 'reverses_id', None) is not None:
        key = entry.idem_key or ''
        return (REVERSAL, key[len(NONCE_KEY):len(NONCE_KEY) + NONCE_CHARS]) if key.startswith(NONCE_KEY) else None
    if entry.kind == billing.PAYMENT:
        key = entry.idem_key or ''
        return (billing.PAYMENT, key[len(NONCE_KEY):len(NONCE_KEY) + NONCE_CHARS]) if key.startswith(NONCE_KEY) else None
    if entry.kind == billing.REFUND and entry.refund_of_id is not None:
        return (billing.REFUND, entry.refund_of_id)
    return None


def _wholes(account, entries) -> dict:
    """{act: (its whole in cents, how many rows it has)} for the payments and refunds ``entries`` hold a row of - every
    row of each, on this page or any other: one statement over the account's rows, only when there are such rows (inside
    the page's snapshot, so its parts are the page's own moment). Round 4, BS-r4-2-0."""
    acts = {act for act in map(_act_of, entries) if act is not None}
    if not acts:
        return {}
    nonces = sorted(key for kind, key in acts if kind == billing.PAYMENT)
    reversals = sorted(key for kind, key in acts if kind == REVERSAL)
    charges = sorted(key for kind, key in acts if kind == billing.REFUND)
    rows = (models.LedgerEntry.objects.filter(account_id=account.pk)
            .annotate(bs_act=Substr('idem_key', len(NONCE_KEY) + 1, NONCE_CHARS))
            .filter(Q(kind=billing.PAYMENT, reverses__isnull=True, idem_key__startswith=NONCE_KEY, bs_act__in=nonces)
                    | Q(reverses__isnull=False, idem_key__startswith=NONCE_KEY, bs_act__in=reversals)
                    | Q(kind=billing.REFUND, refund_of_id__in=charges))
            .values_list('kind', 'idem_key', 'refund_of_id', 'reverses_id', 'amount_cents', named=True))
    found = {}
    for row in rows:
        act = _act_of(row)
        whole, count = found.get(act, (0, 0))
        found[act] = (whole + cents(row.amount_cents), count + 1)
    return found


def _part(entry, wholes) -> str:
    """What of its act a payment's or a refund's row is - '$8.00 of $80.00, to the November 2026 bill', '$72.00 of
    $80.00, into the balance' - or '' for an act of one row (round 4, BS-r4-2-0)."""
    whole, count = wholes.get(_act_of(entry), (0, 1))
    if count < 2:
        return ''
    if getattr(entry, 'reverses_id', None) is not None:  # what each part of a reversal takes back, and from where
        where = (REVERSAL_WHERE.format(month=entry.bill_period.strftime('%B %Y')) if entry.on_bill and entry.bill_period
                 else REVERSAL_BALANCE)
        return PART_OF.format(part=money(-entry.amount_cents), whole=money(-whole), where=where)
    if entry.on_bill:
        where = (PART_WHERE[entry.kind].format(month=entry.bill_period.strftime('%B %Y')) if entry.bill_period
                 else PART_A_BILL[entry.kind])
    else:
        where = PART_BALANCE
    return PART_OF.format(part=money(entry.amount_cents), whole=money(whole), where=where)


def day_words(day) -> str:
    """A day as the practice reads it in a sentence: '20 November 2026'."""
    return f'{day.day} {day.strftime("%B %Y")}'


def _reversal_detail(entry, wholes) -> str:
    """A reversal's row's detail (R4-19): the payment it reverses - its whole amount, the day it was received, how and
    its reference - or the bonus - its amount and the day it was given - and, for a reversal in parts, what this part
    takes back and from where. Never the operator who reversed it, never who asked."""
    whole, _count = wholes.get(_act_of(entry), (entry.amount_cents, 1))
    reversed_row = entry.reverses  # loaded with the page (lane BC's ledger_page)
    if entry.kind == billing.PAYMENT:
        how = ', '.join(part for part in (billing.PAID_BY.get(reversed_row.paid_by),
                                          customer.shown(reversed_row.reference or '')) if part)
        received = reversed_row.received_on or reversed_row.created_at.astimezone(dt_timezone.utc).date()
        head = REVERSES_PAYMENT.format(amount=money(-whole), day=day_words(received), how=f' ({how})' if how else '')
    else:
        head = REVERSES_BONUS.format(amount=money(-whole),
                                     day=day_words(reversed_row.created_at.astimezone(dt_timezone.utc).date()))
    return ' '.join(part for part in (head, sentence(_part(entry, wholes))) if part)


def text_of(entry) -> str:
    """A row's text (J2): its kind's words, or a reversal's own (REVERSED_TEXT, by what it reverses and why)."""
    if getattr(entry, 'reverses_id', None) is not None:
        return REVERSED_TEXT.get((entry.kind, entry.reason), REVERSED_KIND.get(entry.kind, TEXTS[entry.kind]))
    return TEXTS[entry.kind]


def _detail(entry, ended, asked, limits, wholes) -> Optional[str]:
    kind = entry.kind
    if getattr(entry, 'reverses_id', None) is not None:
        return _reversal_detail(entry, wholes)
    if kind == billing.NOT_CHARGED:
        how = ended_by(entry, ended)
        return ENDED[how] if how else DID_NOT_FINISH
    if kind == billing.PAYMENT:
        how = billing.PAID_BY.get(entry.paid_by)
        said = ', '.join(part for part in (how, customer.shown(entry.reference)) if part)
        return ': '.join(part for part in (said, _part(entry, wholes)) if part) or None  # a part says so (BS-r4-2-0)
    if kind == billing.BONUS:
        reason = billing.BONUS_REASONS.get(entry.reason)
        note = customer.shown(entry.note or '')
        return ' '.join(part for part in (sentence(reason) if reason else '', note) if part) or None
    if kind == billing.REFUND:
        reason = billing.REFUND_REASONS.get(entry.reason)
        said = (sentence(reason) if reason else '', sentence(_part(entry, wholes)))  # a part says so (BS-r4-2-0)
        return ' '.join(part for part in said if part) or None
    if kind == billing.FUNDS_REQUESTED:
        found = asked.get(entry.funds_request_id)
        return ASKED_BY.format(amount=money(found[0]), who=found[1]) if found else None
    if kind == billing.CREDIT_LIMIT_CHANGED:
        return limits.get(entry.pk)
    return None  # a document's charge: its title is its document


def describe(account, entries, top: Top, *, console=False) -> list:
    """``entries`` (one page of lane BC's ledger, or all of it, newest first) as Lines, from ``top`` (see _top); with
    ``console``, an asker's name is the label the console keeps (_asked)."""
    balance, method = top.balance, top.method
    ended = ended_of(account.workspace_id, entries)
    asked, limits = _asked(entries, console=console), _limits(account, entries, top.newer_limits)
    wholes = _wholes(account, entries)  # the acts lane BC writes in parts (round 4, BS-r4-2-0)
    lines = []
    for entry in entries:
        amount = cents(entry.amount_cents)
        after = None if entry.on_bill else balance
        if not entry.on_bill:
            balance -= amount
        if entry.kind == billing.METHOD_CHANGED:
            text, detail = METHOD_STARTED[method], (BY_CPT_STUDIO if entry.requested_by else None)
            method = OTHER_METHOD[method]
        else:
            text, detail = text_of(entry), _detail(entry, ended, asked, limits, wholes)
        lines.append(Line(entry, text, detail, after))
    return lines


def read_account(workspace, *, before=None, every_page=False, console=False) -> Read:
    """One practice's account as a billing page reads it, in one snapshot and under no row lock (see the module): lane
    BC's account (made the first time it is read, under its own lock, before the snapshot, so the snapshot never meets
    a row it cannot see) and figures, one page of its ledger - every page with ``every_page`` - with each row's words
    and balance after, its bills and its newest requests to add funds. Production's views open no transaction (no
    ATOMIC_REQUESTS; api_view and operator_view open none), so the read is always the outermost one there; inside a
    caller's transaction (a test's) it takes the account's lock, as it did before, since the isolation of a transaction
    already begun cannot change. ``console``: the console's reading of the rows' words (describe's)."""
    billing.account_for(workspace, create=True)
    outermost = not transaction.get_connection().in_atomic_block
    with transaction.atomic():
        if outermost:  # before any other statement: every statement below reads the snapshot the next one takes
            with transaction.get_connection().cursor() as cursor:
                cursor.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ')
        account = billing.account_for(workspace, lock=not outermost)
        figures = billing.figures(account)
        top = _top(account, figures, None if every_page else before)
        # the console reads no title (round 1, INT-r1-4-0): a document is named by its reference there
        entries, after = billing.ledger_page(account, before=None if every_page else before, titles=not console)
        entries = list(entries)
        seen = set()
        while every_page and after is not None:
            if after in seen:
                raise RuntimeError('studio.billing.ledger_page gave the same cursor twice.')
            seen.add(after)
            more, after = billing.ledger_page(account, before=after, titles=not console)
            entries.extend(more)
        lines = describe(account, entries, top, console=console)
        bills = list(billing.bills(account))
        asks = requests_of(account, limit=REQUESTS_SHOWN)
    return Read(account, figures, lines, None if every_page else after, bills, asks)


def document_json(entry, workspace_id) -> Optional[dict]:
    """J2's document: the document a row names - its id and title, or "A destroyed document" with no id - or None for a
    row that names none. A document of another practice is never named (a defence: lane BC's rows are the account's)."""
    if entry.encounter_id is None:
        return None
    encounter = entry.encounter
    if encounter is None or encounter.workspace_id != workspace_id:
        return None
    if encounter.destroyed_at is not None:
        return {'id': None, 'title': DESTROYED}
    return {'id': str(encounter.pk), 'title': encounter.title}


def titled(lines, workspace_id) -> list:
    """The documents whose titles ``lines`` show, in order, once each: what member.billing and member.billing_download
    name."""
    shown = []
    for line in lines:
        document = document_json(line.entry, workspace_id)
        if document is not None and document['id'] is not None and document['id'] not in shown:
            shown.append(document['id'])
    return shown


def ledger_json(lines, workspace_id) -> list:
    return [{'id': str(line.entry.pk), 'at': customer.iso(line.entry.created_at), 'kind': line.entry.kind,
             'text': line.text, 'detail': line.detail, 'document': document_json(line.entry, workspace_id),
             'amount_cents': cents(line.entry.amount_cents), 'on_bill': bool(line.entry.on_bill),
             'bill_period': line.entry.bill_period.isoformat() if line.entry.bill_period else None,
             'balance_after_cents': line.balance_after} for line in lines]


def on_bill_cell(entry) -> str:
    """The CSV's 'On the monthly bill': the bill's month (YYYY-MM) for a row on a bill, else empty."""
    if not entry.on_bill:
        return ''
    return entry.bill_period.strftime('%Y-%m') if entry.bill_period else 'Yes'


def what_cell(line) -> str:
    return line.text if not line.detail else f'{line.text}: {line.detail}'


def csv_bytes(header, rows) -> bytes:
    """RFC 4180 text (CR LF), UTF-8."""
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator='\r\n')
    writer.writerow(header)
    writer.writerows(rows)
    return buffer.getvalue().encode('utf-8')


def utc_today():
    return timezone.now().astimezone(dt_timezone.utc).date()


# --- the views ------------------------------------------------------------------------------------------------------

def _on():
    """Every endpoint's first question once the gates before it have answered (require_GET or require_POST: 405;
    api_view: 401 signed out, 409 another page build): while billing is off, 404 {"error": "Not found."} (CONTRACT J2
    to J5), reading and recording nothing."""
    if not billing.enabled():
        raise Http404()


def _before(request) -> Optional[str]:
    """The ledger cursor a GET asks for, or None for the newest page; 400 for a parameter given twice or one that is no
    cursor of the ledger's (read before anything is read or recorded)."""
    values = request.GET.getlist('before')
    if not values:
        return None
    if len(values) > 1 or not cursor_readable(values[0]):
        raise ApiError(400, CURSOR_UNREADABLE)
    return values[0]


def _owner(membership) -> bool:
    return bool(membership.active) and membership.role == models.Membership.OWNER


def _still_owner(membership) -> bool:
    """Whether ``membership`` is still an active owner's, read again once an act holds the account's lock - as
    studio.api's _set_member_access judges its owner again under its lock (round 3, BS-r3-0-0): an owner whose access
    another owner turned off, whom CPT Studio made another role, or whose account CPT Studio switched off while the act
    waited for the lock is refused, and nothing is written. A plain read (under READ COMMITTED it sees every change
    committed during the wait), never a lock on the membership: a practice's disposal locks its workspace and then
    writes its memberships, so a BillingAccount -> Membership lock order would meet it head on."""
    return models.Membership.objects.filter(pk=membership.pk, active=True, role=models.Membership.OWNER,
                                            user__is_active=True).exists()


@require_GET
@api_view
@read_audit.phi_read(read_audit.MEMBER_BILLING)
def summary(request):
    """GET /api/billing (CONTRACT J2): any member's read of the practice's billing, recorded as member.billing - the
    practice, the documents whose titles the page's ledger shows, the rows served, when, and the cursor asked for -
    before it is served (503 NOT_RECORDED, with nothing, when it cannot be)."""
    _on()
    membership = active_membership(request.user)
    before = _before(request)
    as_of = timezone.now()
    read = read_account(membership.workspace, before=before)
    ledger = ledger_json(read.lines, membership.workspace_id)
    _recorded(request, read_audit.MEMBER_BILLING, workspace_id=membership.workspace_id,
              encounter_ids=titled(read.lines, membership.workspace_id), count=len(ledger), as_of=as_of,
              filters={'before': before})
    return JsonResponse({'billing': block_json(read.figures, membership, read.requests[0] if read.requests else None),
                         'ledger': ledger, 'next': read.next, 'bills': [bill_json(bill) for bill in read.bills],
                         'funds_requests': [request_json(item) for item in read.requests],
                         'workspace': str(membership.workspace_id)})


@require_GET
@api_view(contract=False)
@read_audit.phi_read(read_audit.MEMBER_BILLING_DOWNLOAD)
def activity_csv(request):
    """GET /api/billing/activity.csv (CONTRACT J3): the whole ledger, newest first, as the billing page words it, with
    each row's balance after; every cell a spreadsheet would read as a formula made inert (neutral). Recorded as
    member.billing_download naming the documents whose titles it lists, before it is served."""
    _on()
    membership = active_membership(request.user)
    read = read_account(membership.workspace, every_page=True)
    rows = []
    for line in read.lines:
        document = document_json(line.entry, membership.workspace_id)
        rows.append([customer.iso(line.entry.created_at), neutral(what_cell(line)),
                     neutral(document['title']) if document else '', plain_amount(line.entry.amount_cents),
                     on_bill_cell(line.entry),
                     plain_amount(line.balance_after) if line.balance_after is not None else ''])
    _recorded(request, read_audit.MEMBER_BILLING_DOWNLOAD, workspace_id=membership.workspace_id,
              encounter_ids=titled(read.lines, membership.workspace_id), count=len(rows))
    response = HttpResponse(csv_bytes(CSV_HEADER, rows), content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="cpt-studio-billing-{utc_today().isoformat()}.csv"'
    return response


def amount_rule() -> str:
    """J4's 400 sentence, from the settings' bounds and the price (lane BC's readers)."""
    least, most = billing.funds_request_bounds()
    return (f'Give an amount between {dollars(least)} and {dollars(most)}, a multiple of '
            f'{dollars(billing.price_cents())}.')


def _amount_asked(value) -> int:
    """The amount an owner asks for: whole cents between the bounds and a multiple of the price; 400 otherwise."""
    least, most = billing.funds_request_bounds()
    price = billing.price_cents()
    if isinstance(value, bool) or not isinstance(value, int) or not least <= value <= most or value % price:
        raise ApiError(400, amount_rule())
    return value


@require_POST
@api_view
def funds_request(request):
    """POST /api/billing/funds-request (CONTRACT J4; R4-5): an owner of a prepaid practice asks CPT Studio for the
    payment details of an amount. 201 {funds_request, message}, or 200 with the same request for its client_key again;
    403 another role, 400 the body, 409 a monthly account, a closed practice or a key used for another practice; 404
    while billing is off. Nothing is paid on this site; lane BC's request_funds writes the request, its ledger row of
    amount 0 and its audit event.

    The amount of a new request is lane BS's rule, checked before lane BC is asked anything - neither its account nor
    its writer (round 1, BS-r1-1-5). The attempt's request is looked for again under the account's lock, the lock lane
    BC's writer takes first, so a second POST of one attempt sent while the first is in flight waits for the first's
    commit and answers its request with 200, never a second 201 (round 1, BS-r1-1-2). The owner is judged again under
    that lock too (_still_owner; round 3, BS-r3-0-0): an owner who lost the practice while the request waited for it is
    refused 403, and nothing is written."""
    _on()
    membership = active_membership(request.user)
    if not _owner(membership):
        raise ApiError(403, OWNERS_FUNDS)
    data = _payload(request)
    key = data.get('client_key')
    if not isinstance(key, str) or not CLIENT_KEY.fullmatch(key):
        raise ApiError(400, FUNDS_KEY)
    key = uuid.UUID(key)
    attempt = models.FundsRequest.objects.filter(requested_by_id=request.user.pk, client_key=key)
    earlier = attempt.first()
    amount = None if earlier is not None else _amount_asked(data.get('amount_cents'))
    with transaction.atomic():  # the account's lock first (CONTRACT P2): one attempt's POSTs are judged in turn
        account = billing.account_for(membership.workspace, create=True, lock=True)
        if not _still_owner(membership):  # the owner again, under the lock (round 3, BS-r3-0-0)
            raise ApiError(403, OWNERS_FUNDS)
        if earlier is None:
            earlier = attempt.first()
        if earlier is not None:  # the same attempt again: its request, never a second one
            if earlier.account_id != account.pk:
                raise ApiError(409, FUNDS_OTHER_PRACTICE)
            row, status = earlier, 200
        else:
            try:
                row = billing.request_funds(account, amount_cents=amount, by=request.user, client_key=key)
            except billing.ActRefused as refused:
                raise _act_refusal(refused) from None
            except ValueError:  # the key another practice's request holds at once (round 1, INT-r1-3-1): as once
                raise ApiError(409, FUNDS_OTHER_PRACTICE) from None  # that request has committed - never a 500
            status = 201
    answered = _requests(_with_person(models.FundsRequest.objects.filter(pk=row.pk)))
    return JsonResponse({'funds_request': request_json(answered[0]),
                         'message': FUNDS_RECEIVED.format(amount=money(row.amount_cents))}, status=status)


def _act_refusal(refused) -> ApiError:
    """An owner's act lane BC's rule refused (ActRefused), as the page reads it."""
    if refused.code == 'amount':
        return ApiError(400, amount_rule())
    if refused.code == 'not_prepaid':
        return ApiError(409, FUNDS_MONTHLY)
    if refused.code == 'same_method':
        return ApiError(409, METHOD_SAME)
    if refused.code == 'closed':
        return ApiError(409, CLOSED)
    return ApiError(409, NOT_SAVED)


@require_POST
@api_view
def method(request):
    """POST /api/billing/method (CONTRACT J5): an owner switches how the practice pays. 200 {billing, message}: the
    block as it now stands. 403 another role, 400 an unknown method, 409 the method it already has or a closed practice,
    404 while billing is off. Lane BC's change_method writes the method_changed row and its audit event.

    Held (409 METHOD_HELD, round 2, BS-r2-0-0; R4-3): a switch to pay as you go - where no credit limit applies - while
    the practice's uploads are paused (enforce: what the block's can_upload says; under record nothing is paused) or
    while CPT Studio has set its own limit. Only a switch is held: a practice that already pays as it goes is answered
    with its method in force (409 METHOD_SAME, lane BC's same_method), whatever its limit or pause (round 3, BS-r3-1-0
    and BS-r3-2-1). Each of those ends only by an operator's act, with the key (a payment
    recorded, a higher limit, the tier's limit again); an owner's switch would otherwise end it alone. The console's
    switch stays the operator's decision, and a switch to a prepaid balance is never held. Judged and made under the
    account's lock, the lock every writer of lane BC's takes first, so nothing lands between the check and the
    switch - the owner judged again under it too (_still_owner; round 3, BS-r3-0-0: an owner who lost the practice
    while the switch waited for the lock is refused 403, and nothing is written)."""
    _on()
    membership = active_membership(request.user)
    if not _owner(membership):
        raise ApiError(403, OWNERS_METHOD)
    wanted = _payload(request).get('method')
    if not isinstance(wanted, str) or wanted not in METHOD_DONE:
        raise ApiError(400, METHOD_UNKNOWN)
    with transaction.atomic():  # the account's lock first (CONTRACT P2): judged and switched in one moment
        account = billing.account_for(membership.workspace, create=True, lock=True)
        if not _still_owner(membership):  # the owner again, under the lock (round 3, BS-r3-0-0)
            raise ApiError(403, OWNERS_METHOD)
        if membership.workspace.closed_at is not None:  # a closed practice's terms change by no act (lane BC's too)
            raise ApiError(409, CLOSED)
        # only a real switch to pay as you go is held: a practice that already pays as it goes goes on to lane BC's
        # same_method, J5's 409 for the method in force (round 3, BS-r3-1-0 and BS-r3-2-1)
        if wanted == billing.MONTHLY and account.method != billing.MONTHLY and (
                account.credit_limit_cents is not None
                or (billing.enforced() and billing.figures(account).paused is not None)):
            raise ApiError(409, METHOD_HELD)
        try:
            billing.change_method(account, method=wanted, by=request.user)
        except billing.ActRefused as refused:
            raise _act_refusal(refused) from None
    return JsonResponse({'billing': session_block(membership), 'message': METHOD_DONE[wanted]})
