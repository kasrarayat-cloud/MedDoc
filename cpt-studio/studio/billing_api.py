"""Release 4 (the lead's R4-1 to R4-6): the customer's billing API - LANE BS's module.

Lane S0 wrote it as stubs, each answering 501 until lane BS lands, so the routes, their classification
(tests/test_route_coverage.py) and the session's hook exist from S0 on; the requests, answers and refusals are frozen in
/home/claude/cpt-r4-20261130/s0/CONTRACT.md, section J:

    GET  /api/billing                 summary: the practice's billing and one page of its ledger (?before=<cursor>),
                                      recorded as member.billing naming the documents whose titles the page shows,
                                      before it is served
    GET  /api/billing/activity.csv    activity_csv: the ledger as a CSV, a browser navigation (outside the client
                                      contract, as a report's download is), recorded as member.billing_download
    POST /api/billing/funds-request   funds_request: an owner's request to add funds {amount_cents, client_key} (R4-5):
                                      CPT Studio sends the payment details; nothing is paid on this site
    POST /api/billing/method          method: an owner's switch {method: prepaid | monthly}
    session_block(membership)         GET /api/session's 'billing': None while billing is off, reading nothing

Every member reads, only the practice's owners act (403); another practice's member reads nothing of this one (each
read is scoped through the caller's active membership, as studio.api's are). Imports: this module may import studio.api,
studio.customer, studio.billing and studio.models at its top (studio.customer imports it only inside session_json).
"""
from django.http import JsonResponse
from django.views.decorators.http import require_GET, require_POST

from . import billing
from .api import api_view

NOT_YET = 'This is not available yet.'


def session_block(membership):
    """GET /api/session's 'billing' (CONTRACT section J1): None while billing is off - nothing read. Lane BS: the
    block, in at most two statements, from lane BC's figures; never an AI cost, a username or an operator's name."""
    if not billing.enabled():
        return None
    return None


def _not_yet():
    return JsonResponse({'error': NOT_YET, 'details': {}}, status=501)


# R4 stub: lane BS replaces this
@require_GET
@api_view
def summary(request):
    """GET /api/billing (CONTRACT J2). A stub answering 501."""
    return _not_yet()


# R4 stub: lane BS replaces this
@require_GET
@api_view(contract=False)
def activity_csv(request):
    """GET /api/billing/activity.csv (CONTRACT J3). A stub answering 501."""
    return _not_yet()


# R4 stub: lane BS replaces this
@require_POST
@api_view
def funds_request(request):
    """POST /api/billing/funds-request (CONTRACT J4). A stub answering 501."""
    return _not_yet()


# R4 stub: lane BS replaces this
@require_POST
@api_view
def method(request):
    """POST /api/billing/method (CONTRACT J5). A stub answering 501."""
    return _not_yet()
