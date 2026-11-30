"""Release 4 (the lead's R4-1 to R4-6): the operator console's billing pages and acts - LANE BS's module.

Lane S0 wrote it as stubs, each answering 501 until lane BS lands - behind the console's own gate, so anyone who may not
use the console gets exactly what an unknown URL gets, as from every other console route (studio.operator.operator_view)
- and the two fragments' context functions, which answer None while billing is off. Frozen in
/home/claude/cpt-r4-20261130/s0/CONTRACT.md, sections T and A:

    GET  /ops/billing                              index: every practice's account, recorded as ops.billing
    GET  /ops/billing/export.csv                   export_csv: the accounts and ledgers as a CSV, ops.billing_export
    GET  /ops/billing/<workspace>                  account: one practice's account and ledger, ops.billing_account
    POST /ops/billing/<workspace>/bonus            bonus: a bonus into the balance
    POST /ops/billing/<workspace>/refund           refund: one charged document's refund
    POST /ops/billing/<workspace>/method           method: how the practice pays, on an owner's request
    POST /ops/billing/<workspace>/payment          payment: a payment received, recorded (R4-5: bank transfer or check)
    POST /ops/billing/<workspace>/credit-limit     credit_limit: the practice's own credit limit, or its tier's again
    workspace_card(workspace)                      the workspace page's Billing card (ops_billing_card.html), or None
    encounter_line(encounter)                      the document page's "Charged to the practice" (ops_billing_line.html),
                                                   or None

Every act: POST, the console's CSRF check, studio.second_factor.requires_recent_second_factor() (the key within five
minutes), "Requested by" (at most 120 characters, never shown to the practice), a reason from its fixed list and a form
nonce; each writes its ledger row and its audit event. Every page is recorded before it is built, names documents by
reference only (never a title), and fails closed. Imports: this module may import studio.operator, studio.console,
studio.billing, studio.models and studio.spend at its top; studio.operator and studio.console import it only inside the
two pages that include its fragments.
"""
from django.http import HttpResponse

from . import billing
from .operator import _methods, operator_view

NOT_YET = 'Not available yet.'


def workspace_card(workspace):
    """The context of the workspace page's Billing card (CONTRACT section T2), or None - nothing read - while billing
    is off; the fragment then draws nothing."""
    if not billing.enabled():
        return None
    return None


def encounter_line(encounter):
    """The context of the document page's "Charged to the practice" row (CONTRACT section T3), or None - nothing read -
    while billing is off; the fragment then draws nothing."""
    if not billing.enabled():
        return None
    return None


def _not_yet():
    return HttpResponse(NOT_YET, status=501, content_type='text/plain; charset=utf-8')


# R4 stub: lane BS replaces this
@operator_view
@_methods('GET')
def index(request):
    """GET /ops/billing. A stub answering 501."""
    return _not_yet()


# R4 stub: lane BS replaces this
@operator_view
@_methods('GET')
def export_csv(request):
    """GET /ops/billing/export.csv. A stub answering 501."""
    return _not_yet()


# R4 stub: lane BS replaces this
@operator_view
@_methods('GET')
def account(request, workspace_id):
    """GET /ops/billing/<workspace>. A stub answering 501."""
    return _not_yet()


# R4 stub: lane BS replaces this
@operator_view
@_methods('POST')
def bonus(request, workspace_id):
    """POST /ops/billing/<workspace>/bonus. A stub answering 501."""
    return _not_yet()


# R4 stub: lane BS replaces this
@operator_view
@_methods('POST')
def refund(request, workspace_id):
    """POST /ops/billing/<workspace>/refund. A stub answering 501."""
    return _not_yet()


# R4 stub: lane BS replaces this
@operator_view
@_methods('POST')
def method(request, workspace_id):
    """POST /ops/billing/<workspace>/method. A stub answering 501."""
    return _not_yet()


# R4 stub: lane BS replaces this
@operator_view
@_methods('POST')
def payment(request, workspace_id):
    """POST /ops/billing/<workspace>/payment. A stub answering 501."""
    return _not_yet()


# R4 stub: lane BS replaces this
@operator_view
@_methods('POST')
def credit_limit(request, workspace_id):
    """POST /ops/billing/<workspace>/credit-limit. A stub answering 501."""
    return _not_yet()
