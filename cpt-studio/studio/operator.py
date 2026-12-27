"""The platform-operator console (BUILD-SPEC 9): server-rendered pages under /ops/.

An operator is a person's account (actor_kind human: release 1, C3) holding an OperatorGrant that no OperatorRevocation
ended - nothing else. An automated account is never one, whatever grant row it has, and is refused a grant. No workspace
role confers it (a practice owner is not an operator) and nothing here reads a Membership to decide it. Grants are
recorded by the ``grant_operator`` management command only, never over HTTP, each tied to an approval
(authorization_ref) and a review date; a revocation also ends every session of the account; both write a SecurityEvent.

The console answers only on admin.quillmd.com, and only to a session that passed the second factor at the admin door
(release 1, B3 and B2: may_use_console). Every URL under /ops/ answers anyone else - signed out, a member of any role,
the owner of any workspace, a revoked operator, an operator with a password alone or with a session from cpt.quillmd.com,
any request on any other host - exactly what an unknown URL answers (Django's 404), before the method, the body, the CSRF
token or any record is read, so the surface's existence is not disclosed. On the console's own host, admin.quillmd.com
(D396; studio.hosts), a signed-out request goes to the operator sign-in first - a GET or HEAD back to the page asked for
(302), any other method to the console's front page (303) - and the 404 holds for every signed-in request that may not
use the console. An operator's read of an encounter page
or its original is audited as ``operator.viewed`` (never shown to customers: their activity is a fixed set of sentences,
studio.customer). Vendor and model names, usage, costs, hashes and request ids are shown here; this is the record.

    GET  /ops/                               every encounter of every workspace (title, workspace, state, rounds,
                                             latest round's cost, updated) and the standing holds, with their release
    GET  /ops/encounters/<id>                its rounds (trigger, state, failure, cost, context), each run (models, served
                                             by a fallback, tokens, cost, latency, state, ids), the reader's and the
                                             checker's whole answers, the final codes, every review of the checker that
                                             belongs to no line (in full, with the lines it reaches), every question id
                                             a line, review or missed code gave that names no question (D370), the
                                             question ids both answers defined, decisions, answers, audit events, and
                                             the original with its sha256
    GET  /ops/encounters/<id>/original       the original exactly as stored, with its sha256
    POST /ops/encounters/<id>/reconcile      the reconciliation of an unknown run: run, note (at least 12 characters)
    POST /ops/encounters/<id>/retry          a new round of a failed latest round (jobs.retry)
    POST /ops/holds/release                  every standing hold released: note (jobs.release_holds)
    GET  /ops/answers/holds                  release 3, the kill switch (R3-13): the standing answer holds, and the
                                             documents whose latest round rests on a found answer used since the date
                                             given (?since=YYYY-MM-DD), ids and counts only, recorded as ops.list
    POST /ops/answers/holds                  an answer hold: note, and optionally withdraw_since (every found answer in
                                             force whose use was recorded on or after that day is withdrawn); or
                                             withdraw_again: a standing hold's withdrawal run again under the same hold
                                             (for one whose withdrawal did not run: the page names what it left)
    POST /ops/answers/release                every standing answer hold released: note

Every POST carries the CSRF token (checked after the gate, for operators only) and answers with a redirect to the page
it came from, or that page again with the refusal and a 4xx status.
"""
from __future__ import annotations

import functools
import json
import re
from datetime import date, datetime, time as dt_time, timedelta, timezone as dt_timezone
from decimal import Decimal
from importlib import import_module

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import DatabaseError, IntegrityError, transaction
from django.db.models import Count, Exists, OuterRef, Q, Subquery
from django.http import Http404, HttpResponse, HttpResponseRedirect
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.csrf import csrf_protect

from . import (audit, billing, bulk, customer, hosts, jobs, models, pagecheck, paging, quotecheck, read_audit,
               request_meta, second_factor, security_events, sessions, specialty, spend, state)
from .fable import pricing
from .fable import quotecheck as fable_quotecheck
from .fable import result as fable_result
from .fable import specialty as fable_specialty
from .reference.importers import ANESTHESIA_BASE_UNITS, HCPCS_CODES, HCPCS_MODIFIERS, MUE, PTP
from .storage import OriginalCorrupted

MAX_REASON_CHARS = 2000
MAX_NOTE_CHARS = 2000
LIST_LIMIT = 200
ANSWER_TEXT_CHARS = 400_000  # a run's stored answer shown at most this long
UNSTORABLE = re.compile('[\x00\ud800-\udfff]')
# What the console calls each run it shows: the coder's four sends (jobs.PURPOSE_LABELS, D-X-68), the bulk upload's
# three date reads (studio.dates: A, B and the referee C) and, from D572, the specialty check's three
# (studio.fable.specialty.RUN_LABELS), kept apart so jobs.PURPOSE_LABELS stays the coder's own (tests/test_answer_holds.py
# pins it to studio_run_round3's four purposes), and from release 4.7 the quote check's one (R47-5:
# studio.fable.quotecheck.RUN_LABELS). One map: the merge of main's release 4.2 into the bulk upload met two definitions
# of it, the later of which would have dropped the date reads' labels.
RUN_LABELS = {**jobs.PURPOSE_LABELS, bulk.DATE_READER: 'Date of service read (the text)',
              bulk.DATE_VIEWER: 'Date of service read (the pages as printed)',
              bulk.DATE_REFEREE: 'Date of service referee', **fable_specialty.RUN_LABELS,
              jobs.COUNT_REFUSED: 'Token count refused',  # release 4.6 (R46-7): the run a held count leaves
              **fable_quotecheck.RUN_LABELS}
DONE = {'reconciled': 'The reconciliation was recorded.', 'retried': 'A new coding round was queued.',
        'released': 'The standing holds were released.'}


# --- who is an operator -------------------------------------------------------------------------------------------

def active_grant(user):
    """The user's operator grant that no revocation ended (the oldest), or None. Reads no Membership."""
    if user is None or not getattr(user, 'pk', None):
        return None
    return (models.OperatorGrant.objects.filter(user_id=user.pk, revocation__isnull=True)
            .order_by('created_at', 'pk').first())


def is_operator(user) -> bool:
    """Whether ``user`` is a platform operator now: signed in, active, a person's account (release 1, C3: an automated
    account never holds operator power, whatever grant row it has), and holding a grant no revocation ended. A workspace
    role never makes one, and no Membership is read: the account is already loaded, so this is one query."""
    if not getattr(user, 'is_authenticated', False) or not getattr(user, 'is_active', False):
        return False
    if getattr(user, 'actor_kind', None) != models.User.HUMAN:
        return False
    return models.OperatorGrant.objects.filter(user_id=user.pk, revocation__isnull=True).exists()


def clean_reason(text) -> str:
    """A grant's or revocation's reason as recorded: the file's text, stripped; refused when empty, too long or not
    storable (PostgreSQL text holds no NUL)."""
    reason = str(text or '').strip()
    if not reason:
        raise ValueError('The reason file is empty.')
    if len(reason) > MAX_REASON_CHARS:
        raise ValueError(f'The reason can be at most {MAX_REASON_CHARS} characters.')
    if UNSTORABLE.search(reason):
        raise ValueError('The reason contains a NUL character or an invalid Unicode code point.')
    return reason


AGENT_GRANT_REFUSED = ('An automated account cannot be an operator: operator power is for people only (release 1, '
                       'C3); nothing was recorded.')
AUTHORIZATION_REF_CHARS = 200  # OperatorGrant.authorization_ref
REVIEW_MONTHS = 12  # a grant's review date is at most this far away (ADM-8, ADM-13)


def clean_authorization_ref(text) -> str:
    """The approval a grant rests on (for example a committed ruling's path, or a declaration and its commit): stripped;
    refused when empty, too long, or holding a character that cannot be stored or seen."""
    value = str(text or '').strip()
    if not value:
        raise ValueError('The authorization reference is required: the approval the grant rests on.')
    if len(value) > AUTHORIZATION_REF_CHARS:
        raise ValueError(f'The authorization reference can be at most {AUTHORIZATION_REF_CHARS} characters.')
    if UNSTORABLE.search(value) or any(ord(ch) < 32 for ch in value):
        raise ValueError('The authorization reference contains a control character or an invalid Unicode code point.')
    return value


def review_limit(today):
    """The latest review date a grant made ``today`` may carry: the same day REVIEW_MONTHS months later (the 28th for a
    29 February that year has none)."""
    month = today.month - 1 + REVIEW_MONTHS
    year, month = today.year + month // 12, month % 12 + 1
    for day in (today.day, 30, 29, 28):
        try:
            return today.replace(year=year, month=month, day=day)
        except ValueError:
            continue
    raise ValueError('No review date could be computed.')  # unreachable: every month has a 28th


def clean_review_by(value, today=None):
    """A grant's review date (a date, or YYYY-MM-DD): refused when it is not a date, already past, or more than
    REVIEW_MONTHS months away."""
    today = today or timezone.localdate()
    if isinstance(value, str):
        try:
            value = date.fromisoformat(value.strip()) if re.fullmatch(r'\d{4}-\d{2}-\d{2}', value.strip()) else None
        except ValueError:
            value = None
    if not isinstance(value, date) or isinstance(value, datetime):
        raise ValueError('The review date is a date, YYYY-MM-DD.')
    if value < today:
        raise ValueError('The review date has already passed.')
    if value > review_limit(today):
        raise ValueError(f'The review date can be at most {REVIEW_MONTHS} months away (by {review_limit(today)}).')
    return value


REGRANT_REFUSED = ("This account's operator access was revoked before: a new grant needs an explicit regrant "
                   '(grant_operator --regrant), which the installer passes only when its committed declaration names '
                   'the regrant.')

# The installer's two platform-operator accounts (ops/install.py OPERATOR_ACCOUNTS_SPEC; tests/test_provision.py holds
# the two lists equal). Provisioning never makes either a member of a practice or sets its password.
INSTALLER_OPERATOR_USERNAMES = frozenset({'ops-agent', 'platform-operator'})


def was_revoked(user) -> bool:
    """Whether any operator grant of ``user`` was ever revoked (an OperatorRevocation row exists)."""
    return models.OperatorRevocation.objects.filter(grant__user_id=user.pk).exists()


def operator_account_reason(username) -> str:
    """Why ``username`` is an operator's account, which provisioning refuses in every role (release 1, the installer
    lens) - or ''. Either it is named in the installer's operator accounts (letter case and outer space aside), or it is
    an account that holds an operator grant no revocation ended."""
    name = str(username or '').strip()
    if name.casefold() in INSTALLER_OPERATOR_USERNAMES:
        return "it is one of the installer's operator accounts"
    user = models.User.objects.filter(username=name).first()
    if user is not None and active_grant(user) is not None:
        return 'it holds an operator grant'
    return ''


def grant(user, reason, granted_by, *, authorization_ref=None, review_by=None, regrant=False):
    """Record a grant for ``user`` (the management command's one write) with the approval it rests on and the date it
    must be reviewed by, and a SecurityEvent operator.granted. (grant, created): an operator who already holds a grant
    keeps it and nothing is written. An automated account is refused (ValueError) - operator power is for people only.
    An account whose operator access was ever revoked is refused (ValueError REGRANT_REFUSED) unless ``regrant`` is
    true; a regrant is recorded on its SecurityEvent (regrant: true).

    grant_operator requires the approval, the review date and the named person who runs it (release 1, C3) and is the
    only path that records a grant outside the tests; here both are checked when given (tests.support.operator, Lane 1's
    shared helper, grants a test operator with the reason and the label alone)."""
    if getattr(user, 'actor_kind', None) != models.User.HUMAN:
        raise ValueError(AGENT_GRANT_REFUSED)
    existing = active_grant(user)
    if existing is not None:
        return existing, False
    revoked_before = was_revoked(user)
    if revoked_before and not regrant:
        raise ValueError(REGRANT_REFUSED)
    reason = clean_reason(reason)
    reference = clean_authorization_ref(authorization_ref) if authorization_ref is not None else None
    review = clean_review_by(review_by) if review_by is not None else None
    label = str(granted_by or '')[:120]
    record = models.OperatorGrant.objects.create(user=user, reason=reason, granted_by=label,
                                                 authorization_ref=reference, review_by=review)
    security_events.record('operator.granted', actor_label=label, subject=user, grant=record.pk, review_by=review,
                           **({'regrant': True} if revoked_before else {}))
    return record, True


def revoke(user, reason, revoked_by):
    """End every grant of ``user`` that no revocation ended, end every session of the account at once (release 1, C3:
    studio.sessions.end_sessions) and write a SecurityEvent operator.revoked; the revocations recorded (none, and
    nothing ended or written, when there was none)."""
    reason = clean_reason(reason)
    label = str(revoked_by or '')[:120]
    out = []
    for item in models.OperatorGrant.objects.filter(user_id=user.pk, revocation__isnull=True).order_by('created_at'):
        out.append(models.OperatorRevocation.objects.create(grant=item, reason=reason, revoked_by=label))
    if out:
        ended = sessions.end_sessions(user)
        security_events.record('operator.revoked', actor_label=label, subject=user,
                               grants=[item.grant_id for item in out], sessions_ended=ended)
    return out


# --- the gate -----------------------------------------------------------------------------------------------------

def _as_an_unknown_url(request):
    """Leave ``request``'s session exactly as an unknown URL leaves it - never read: the gate had to read it to know the
    user, and SessionMiddleware answers a request whose session was read with "Vary: Cookie" (and deletes a stale
    session cookie it loaded), which an unknown URL's 404 never carries."""
    if hasattr(request, 'session'):
        store = import_module(settings.SESSION_ENGINE).SessionStore
        request.session = store(request.COOKIES.get(settings.SESSION_COOKIE_NAME))


def may_use_console(request) -> bool:
    """Whether ``request`` reaches the console (release 1, B3 and B2 step 4): all three must hold - the request is on the
    admin host (studio.hosts.is_admin_host: admin.quillmd.com, read from the Host header Django checked; never
    X-Forwarded-Host), its session passed the second factor at the admin door (studio.second_factor.satisfied: a password
    alone, a session opened at cpt.quillmd.com or one from before release 1 never does), and its account is a person
    holding an operator grant (is_operator). The host is read first, so on any other host the session is not read."""
    return hosts.is_admin_host(request) and second_factor.satisfied(request) and is_operator(request.user)


def operator_view(view):
    """Any request that may not use the console (may_use_console) gets exactly what an unknown URL gets - Django's 404 -
    before the method, the body, the CSRF token or the record is read; an operator who passed the second factor on the
    admin host gets the view. Django resolves a URL before CsrfViewMiddleware runs and an unknown URL stops there, so the
    global CSRF check is skipped here (csrf_exempt) and the same check (csrf_protect) runs after the gate, for operators
    only; no operator URL is reached by appending a slash. On the admin host (admin.quillmd.com, D396)
    studio.hosts.signed_out_to_sign_in first sends any signed-out request to the operator sign-in (a GET or HEAD back to
    the page, any other method to the front page with a 303); this gate answers every signed-in request that may not use
    the console, there as on cpt.quillmd.com, where the console answers nobody (release 1, B3)."""
    protected = csrf_protect(_fail_closed(view))

    @functools.wraps(view)
    def wrapper(request, *args, **kwargs):
        # release 1 (Lanes 2 and 3 combined): the session policy (studio.sessions.SessionPolicyMiddleware) reads the
        # session before every view, so an unknown URL's answer already carries what that read brings (Vary: Cookie, or
        # the session cookie's deletion when the policy ended a session carried to the other door). When the policy read
        # it, the gate leaves the session exactly as the policy left it; only a read that is the gate's own is undone.
        read_before = getattr(getattr(request, 'session', None), 'accessed', False)
        if not may_use_console(request):
            if not read_before:
                _as_an_unknown_url(request)
            raise Http404()
        return protected(request, *args, **kwargs)
    wrapper.csrf_exempt = True  # the CSRF check is the operator's, after the gate (csrf_protect above)
    wrapper.should_append_slash = False  # /ops answers what /opsx answers (CommonMiddleware's APPEND_SLASH)
    return wrapper


def _fail_closed(view):
    """A console view whose read cannot be recorded (studio.read_audit.NotRecorded, raised before the page or file is
    built from it) answers 503 with read_audit.NOT_RECORDED and nothing else (release 1, C1; RELEASE-1-SPEC 2.2)."""
    @functools.wraps(view)
    def answer(request, *args, **kwargs):
        try:
            return view(request, *args, **kwargs)
        except read_audit.NotRecorded:
            return HttpResponse(read_audit.NOT_RECORDED, status=503, content_type='text/plain; charset=utf-8')
    return answer


def _methods(*allowed):
    def decorate(view):
        @functools.wraps(view)
        def wrapper(request, *args, **kwargs):
            if request.method not in allowed:
                return HttpResponse(status=405, headers={'Allow': ', '.join(allowed)})
            return view(request, *args, **kwargs)
        return wrapper
    return decorate


def _encounter(encounter_id):
    """The encounter a console route names; 404 for none, and for a disposal's tombstone (release 1, D1: nothing of
    it is left to show)."""
    try:
        return models.Encounter.objects.select_related('workspace', 'created_by', 'current_revision').get(
            pk=encounter_id, destroyed_at__isnull=True)
    except (models.Encounter.DoesNotExist, ValueError, TypeError, ValidationError):
        raise Http404()


def _see_other(url):
    response = HttpResponseRedirect(url)
    response.status_code = 303
    return response


def _pretty(value) -> str:
    return json.dumps(value, indent=1, ensure_ascii=False, sort_keys=True, default=str)


# --- what the pages show --------------------------------------------------------------------------------------------

def round_runs(round_):
    return list(models.ProviderRun.objects.filter(purpose__in=jobs.PURPOSES, scope__round=str(round_.pk))
                .select_related('reconciled_by').order_by('created_at', 'pk'))


def runs_cost(runs):
    """(the known cost of ``runs`` as a string, how many have no known cost): studio.spend's reading, the Spending page's
    own (refutation r2, figures-1) - a run still being sent, of unknown outcome or not priceable counts apart, a run that
    sent nothing, was cancelled or was refused before answering costs nothing, and a run only reserved is not counted."""
    total, unpriced = Decimal(0), 0
    for run in runs:
        if run.state == models.ProviderRun.RESERVED and not run.sent:
            continue
        cost, _worst = spend.run_spend(run)
        if cost is None:
            unpriced += 1
        else:
            total += cost
    return pricing.usd(total), unpriced


def _answer_text(run) -> str:
    """The run's whole stored answer as text: the message's text blocks, or the stored bytes when they are no message."""
    if not run.response_bytes:
        return ''
    try:
        text = fable_result.message_text(jobs.stored_message(run))
    except ValueError:
        text = bytes(run.response_bytes).decode('utf-8', 'replace')
    return text[:ANSWER_TEXT_CHARS]


def _tokens(usage) -> dict:
    usage = usage if isinstance(usage, dict) else {}
    keys = ('input_tokens', 'output_tokens', 'cache_creation_input_tokens', 'cache_read_input_tokens')
    iterations = usage.get('iterations') if isinstance(usage.get('iterations'), list) else []
    return {**{key: usage.get(key) for key in keys}, 'iterations': len(iterations)}


def run_view(run, *, content=False) -> dict:
    """A run's card. Its cost is studio.spend's reading, its round's and the Spending page's own (refutation r3, r3-1):
    the known cost, or none yet; beside it, what its stored usage prices at whenever that differs (a run in flight or of
    unknown outcome, a replay, a run that sent nothing), and the worst case it was reserved at. Its whole answer, the
    request as stored and the vendor's error text are content (release 1, C2): read only with ``content``."""
    scope = run.scope if isinstance(run.scope, dict) else {}
    known, _worst = spend.run_spend(run)
    priced = jobs.run_cost(run)
    return {'run': run, 'role': RUN_LABELS.get(run.purpose, run.purpose),  # release 3, D-X-68; D572
            'fallback': bool(scope.get('fallback')), 'tokens': _tokens(run.usage),
            'cost': pricing.usd(known) if known is not None else None,
            'usage_priced': pricing.usd(priced) if priced is not None and priced != known else None,
            # a run only reserved has sent nothing yet: its round does not count it (runs_cost), nor does its card (r4-5)
            'reserved_only': run.state == models.ProviderRun.RESERVED and not run.sent,
            'worst_usd': scope.get('worst_usd'),
            'counted_input_tokens': scope.get('input_tokens_counted'), 'stop_reason': scope.get('stop_reason'),
            'failure_kind': scope.get('failure_kind'), 'error_type': scope.get('error_type'),
            'can_reconcile': run.state == models.ProviderRun.UNKNOWN and run.reconciled_at is None,
            'answer': _answer_text(run) if content else '', 'request': _pretty(run.request_body) if content else '',
            'error': run.error if content else ''}


def page_check_view(round_):
    """Release 4.5 (studio.pagecheck): a round's page check as its card shows it, with the content closed - it holds no
    document content (numbers, booleans and fixed words) -: the state, the file's page count, each warning's kind and
    pages, why it was not made or which pages were not read (the page's own sentence), the check's version and the PDF's
    sha256. None when the round has no check (a paste, a text file, a round not yet at its check or coded by release
    4.4), which the card says apart from a check that could not be made."""
    stored = getattr(round_, 'page_facts', None)
    check = pagecheck.page_check(stored)
    if check is None:
        return None
    return {'state': check['state'], 'pages': check['pages'], 'text': check['text'],
            'warnings': [(item['kind'], pagecheck.pages_phrase(item['pages'])) for item in check['warnings']],
            'version': stored.get('version'), 'pdf_sha256': stored.get('pdf_sha256')}


def round_view(round_, *, content=False) -> dict:
    """A round's card: its metadata always - trigger, state, failure kind, times, cost, revision, the converted PDF's
    sha256, the counts of its codes, questions and answers, and each run's card - and, with ``content`` (release 1, C2),
    what the coding review read and wrote: the practice's values - the date of service it read, the corrected one when
    the practice corrected it (jobs.CORRECTED_DATE_KEY, the date the round was coded and its lists read for), beside the
    document's first (refutation round 2, A-r2-clinical-4) -, the answers, the codes, the questions, the reviews,
    the citations and both final answers."""
    runs = round_runs(round_)
    cost, unpriced = runs_cost(runs)
    context = round_.context if isinstance(round_.context, dict) else {}
    answers = context.get('answers') if isinstance(context.get('answers'), list) else []
    codes = [item for item in round_.codes or () if isinstance(item, dict)]
    questions = [item for item in round_.questions or () if isinstance(item, dict)]
    view = {'round': round_, 'cost': cost, 'unpriced': unpriced, 'runs': [run_view(run, content=content) for run in runs],
            'answer_count': len(answers), 'code_count': len(codes), 'question_count': len(questions),
            # release 4 (lane OP; the console design's round card): how many diagnoses the round stored - a count, shown
            # with the content closed as the codes' count is; None while it stores no list: a round made with ICD-10-CM
            # off, or one made with it on that is not done (studio.jobs writes the list with the codes, round 1's OP-r1-0-2)
            'diagnosis_count': (len([item for item in round_.diagnoses if isinstance(item, dict)])
                                if isinstance(round_.diagnoses, list) else None),
            # the ICD-10 mode the round was made with (customer.round_icd10_mode: jobs.round_icd10, the reading the
            # practice's page and reports share; its context only, no statement) - None only for a round made with
            # ICD-10-CM off, so the card says "off" for that round alone
            'icd10_mode': customer.round_icd10_mode(round_),
            # release 3 (R3-12): an automatic round is labelled "automatic, after round N" wherever rounds and their runs
            # are listed - N its round's number (one statement, for an automatic round only)
            'automatic_after': (models.CodingRound.objects.filter(pk=round_.automatic_from_id)
                                .values_list('number', flat=True).first() if round_.automatic_from_id else None),
            # release 4.5: the page check, shown with the content closed (page_check_view; the round's own column)
            'page_check': page_check_view(round_),
            # release 4.7 (R47-5): the quote check - with the content closed its fixed words and counts, with it open
            # each line's reading (studio.quotecheck.card: the round's own stored rows, no statement, never a quote)
            'quote_check': quotecheck.card(round_, content=content)}
    if not content:
        return view
    done = round_.state == models.CodingRound.DONE
    return {**view, 'service_date': context.get('service_date'),
            'service_date_corrected': context.get(jobs.CORRECTED_DATE_KEY), 'insurance': context.get('insurance'),
            # where that first date came from: entered at upload, read from the note, or entered by a person on a batch
            # file's card - as the page and the reports say it (bulk.first_words; REFUTE-13's R13-MERGE-2)
            'first_how': bulk.first_words(round_.encounter) or 'entered at upload',
            'answers': answers,
            # modifiers the coding review did not give stay None (shown "not given", FIX-SPEC 2), never read as none
            'codes': [{**code, 'modifiers': code.get('modifiers') if isinstance(code.get('modifiers'), list) else None}
                      for code in codes],
            'questions': questions,
            # every review of a done round that belongs to no line, in full (FIX-SPEC-2 section 3): fable.result's own
            # placement over the round's stored lines
            'unmatched': [{'number': item['number'], 'reaches': item['reaches'], 'json': _pretty(item['review'])}
                          for item in (fable_result.unmatched_reviews(round_.codes, round_.checker_result)
                                       if done else ())],
            # every reference to a question id that names no question (D370): it carried no text, so the customer saw
            # none from it - fable.result's own reading over the two answers as stored, here because this is where the
            # round's whole record is read, and the customer is never shown it (a needs_answer line no question names
            # still gets a question the member can answer)
            'dangling': [{**item, 'reference': json.dumps(item['reference'], ensure_ascii=False)}
                         for item in (fable_result.dangling_references(round_.reader_result, round_.checker_result)
                                      if done else ())],
            # every question id both the reader and the checker defined, case aside (D370 round 2, F3): a reference of
            # the checker's to it reaches every question carrying it in either answer - one question where their texts
            # are the same (round 3, G1) - and the code never chooses among them; shown, as written, beside the ids
            # that name no question, read the same way from the two stored answers
            'shared_ids': [json.dumps(ident, ensure_ascii=False)
                           for ident in (fable_result.shared_ids(round_.reader_result, round_.checker_result)
                                         if done else ())],
            'problems': [item for item in round_.problems or () if isinstance(item, str)],
            # release 4 (lane OP; the console design's "Diagnoses (ICD-10-CM)"): content, as the final codes are
            'diagnoses': diagnosis_view(round_),
            'citations': _pretty(round_.citations or {}), 'reader_result': _pretty(round_.reader_result),
            'checker_result': _pretty(round_.checker_result)}


def diagnosis_view(round_) -> list:
    """The diagnoses table of a done round with its content open (release 4, lane OP): each stored D and E row
    (studio.customer.diagnosis_rows, the reading the practice's page and its reports share) with its letter A to L
    (diagnosis_letters), its code, its final status, its second check, and the official title and list note stored with
    it (stored_reference: what was recorded when the round was coded; the console checks nothing again). Shown only
    while the document's content is open; read from the round as stored, never changed."""
    rows = customer.diagnosis_rows(round_)
    letters = customer.diagnosis_letters(rows)
    out = []
    for row in rows:
        stored = customer.stored_reference(row)
        check = row.get('second_check') if isinstance(row.get('second_check'), dict) else None
        out.append({'line': row['line'], 'letter': letters.get(row['line'], ''), 'code': row['code'],
                    'status': row['status'], 'listed_by': row.get('listed_by') if isinstance(row.get('listed_by'), str)
                    else '', 'reason': row.get('reason') if isinstance(row.get('reason'), str) else '',
                    'second_check': check, 'title': stored['title'], 'note': stored['text']})
    return out


def no_round_label(encounter) -> str:
    """The console's label of a document with no coding round: a bulk upload's own state (studio.bulk: only its
    documents take those states), read from the stored state alone - the list defers the document's values and reads
    no content - else an earlier review."""
    return bulk.LABELS.get(encounter.state, 'Earlier review')


def holds_view():
    # release 3 (D-X-68): each hold's run is named by its purpose's label (RUN_LABELS; ops_index.html). Release 4.6
    # (R46-7): a hold a refused token count set shows the operator's words of the control count's refusal - a request
    # with no document in it, so the account's answer and never the document's; the API's words of a request that
    # carried the document are content (release 1, C2: run_view), so a count held on its own status shows none
    return [{'hold': hold, 'run': hold.run, 'purpose_label': RUN_LABELS.get(hold.run.purpose, hold.run.purpose),
             'words': hold.run.error if hold.run.purpose == jobs.COUNT_REFUSED and isinstance(hold.run.scope, dict)
             and hold.run.scope.get('control') else ''}
            for hold in jobs.standing_holds().select_related('run')]


def encounter_view(encounter, *, open_until=None, **extra) -> dict:
    """The encounter page (release 1, C2): its metadata always - the practice, the reference, state, times, who added
    it, the original's type, size and sha256, every round's and run's metadata, the decisions by action, the number of
    answers, the audit events without their data, the standing holds and the acts that need no content (retry,
    reconcile) - and, while its content is open in this session (``open_until``, an epoch second), the content too:
    the title, the original's name and download, the practice's values, the decisions, the answers, the events' data,
    and each round's codes, questions, reviews, citations and both final answers."""
    content = open_until is not None
    rounds = list(models.CodingRound.objects.filter(encounter_id=encounter.pk).order_by('-number'))
    latest = rounds[0] if rounds else None
    source = encounter.files.order_by('uploaded_at', 'pk').first()
    revision = encounter.current_revision
    events = [{'event': event, 'data': _pretty(event.data) if content else ''}
              for event in encounter.audit_events.select_related('actor').order_by('created_at', 'pk')]
    failed = latest is not None and latest.state == models.CodingRound.FAILED
    # D572: a document the specialty check stopped waits for the practice's own choice, and one it chose not to code is
    # final - jobs.retry refuses an operator both - so neither is offered the retry
    chosen_by_practice = failed and latest.failure_kind in (state.SPECIALTY_STOP, state.SPECIALTY_NOT_CODED)
    # a send of the failed round that may have reached the vendor with no outcome known waits for the reconcile first:
    # jobs.retry refuses it until then (FIX-SPEC 4), so the retry is not offered
    waits = failed and not chosen_by_practice and jobs.awaiting_reconcile(latest)
    decisions = list(models.CodeDecision.objects.filter(encounter_id=encounter.pk)
                     .select_related('reviewer', 'round').order_by('sequence'))
    actions = {}
    for decision in decisions:
        actions[decision.action] = actions.get(decision.action, 0) + 1
    # a word-processing upload downloads as the PDF the coding review read, and by name as itself (customer, C6): a Word
    # file, and from release 4.6 an old Word, RTF or OpenDocument file, each named for what it is
    word = source is not None and source.media_type in customer.WORD_TYPES
    # release 4 (lane OP; the console design's document total): what the document's current version has spent against
    # the per-document ceiling, by studio.spend's reading (revision_spend), one statement
    total = document_total(revision_spend({encounter.current_revision_id}).get(encounter.current_revision_id))
    return {'error': None, 'done': None,  # the notice slots, named so the page never looks a missing one up (r2, figures-4)
            'total': total, 'ceiling_text': total['ceiling_text'],
            'encounter': encounter, 'reference': short_reference(encounter.pk),
            'state_label': state.label(encounter.state) if latest else no_round_label(encounter),
            # the bulk upload (studio.bulk): the reads of the document's date of service, before its round 1
            'date_runs': [run_view(run, content=content) for run in models.ProviderRun.objects.filter(
                encounter_id=encounter.pk, purpose__in=bulk.DATE_PURPOSES).select_related('reconciled_by')
                .order_by('created_at', 'pk')],
            'source': source, 'revision': revision,
            'pasted_chars': len(revision.pasted_text or '') if revision is not None and source is None else None,
            'rounds': [round_view(round_, content=content) for round_ in rounds],
            'can_retry': failed and not chosen_by_practice and not jobs.busy(encounter) and not waits,
            # REPAIR-1, STATES-1: a stop still waits for the practice's choice; Don't code it, once chosen, is final
            'retry_waits': waits, 'practice_chooses': failed and latest.failure_kind == state.SPECIALTY_STOP,
            'practice_chose': failed and latest.failure_kind == state.SPECIALTY_NOT_CODED,
            # D572: the Specialty check card (its verified words only with the content open) and the check's runs
            'specialty_card': specialty.card(rounds, content=content),
            'specialty_runs': [run_view(run, content=content) for run in specialty.runs_of(encounter)],
            # release 4.7 (R47-5): the quote check's runs, each with its reconcile when its outcome is not known - they
            # count on the Spending page and against no coding limit
            'quote_check_runs': [run_view(run, content=content) for run in quotecheck.runs_of(encounter)],
            'decision_counts': sorted(actions.items()), 'decision_total': len(decisions),
            'answer_total': models.CodingAnswer.objects.filter(encounter_id=encounter.pk).count(),
            'decisions': decisions if content else [],
            'answers': list(models.CodingAnswer.objects.filter(encounter_id=encounter.pk)
                            .select_related('answered_by', 'round').order_by('answered_at', 'pk')) if content else [],
            'events': events, 'holds': holds_view(), 'release': settings.RELEASE_SHA, 'section': 'encounters',
            'note_chars': jobs.RECONCILE_NOTE_CHARS,
            # release 1, C2: the content is opened with a reason and a reference, for this session only
            'content': content, 'open_until': open_until, 'reasons': list(CONTENT_REASONS.items()),
            'open_until_at': datetime.fromtimestamp(open_until, tz=dt_timezone.utc) if content else None,
            'reference_chars': REFERENCE_CHARS, 'grant_minutes': settings.CONTENT_GRANT_SECONDS // 60,
            # release 1, C6: a Word document's download is its converted PDF; the Word file is asked for by name
            'word': word, 'converted': word and customer.converted_view(encounter) is not None,
            'word_name': WORD_NAMES.get(source.media_type, 'Word file') if word else '', **extra}


def _note(request, limit=MAX_NOTE_CHARS) -> str:
    note = request.POST.get('note', '')
    if UNSTORABLE.search(note):
        raise jobs.Refused(NOTE_UNSTORABLE)
    if len(note) > limit:
        raise jobs.Refused(f'The note can be at most {limit:,} characters.')
    return note


# --- the reads (release 1, C1) and the content an operator opens (C2) --------------------------------------------------
# Every console page that shows a document - the list, a document's page, its content, its original - and the lists
# across practices (studio.console) writes its AccessRecord before the page or file is built from it; a read that cannot
# be recorded answers 503 and nothing else (_fail_closed). A refused act answers 303 back to its GET page with an error
# code, so a page with data is never served without its row (TEC-9 (2)).
#
# The console shows less by default (ORG-19 (4)-(6)): lists name a document by its short reference, never its title or
# file name, and a document's page opens on its metadata. Its content opens for one document, in this session only, for
# CONTENT_GRANT_SECONDS, once the operator gives one of the fixed reasons and a reference (a ticket or request number),
# recorded as ops.content_open (D24). The original is served only while it is open, named by the reference.

CONTENT_SESSION_KEY = 'cpt_ops_content'  # {encounter id: the epoch second its content stays open until}
CONTENT_REASONS = {
    'support_request': "A practice's support request",
    'failed_processing': 'Failed or stuck processing',
    'security_investigation': 'A security investigation',
    'practice_check': 'A check the practice asked for',
}
REFERENCE_CHARS = 60
# a ticket or request number: letters, digits, spaces and . _ : / # -, with at least one digit - so a name alone, which
# could be a patient's, is never taken for one
REFERENCE_RE = re.compile(r'[A-Za-z0-9][A-Za-z0-9 ._:/#-]*')
REFERENCE_RULE = (f'Give the ticket or request number this opening answers (at most {REFERENCE_CHARS} letters, digits, '
                  'spaces and . _ : / # -, with at least one digit) - never patient details.')
OPEN_FIRST = 'Open the content first, with a reason.'
# release 4.6 (R46-F): what the encounter page calls a word-processing original it offers by name (a Word file - .docx or
# .doc - when it is none of these)
WORD_NAMES = {'application/rtf': 'RTF file', 'application/vnd.oasis.opendocument.text': 'OpenDocument file'}
NOTE_UNSTORABLE = 'The note contains a NUL character or an invalid Unicode code point.'
TEXT_PLAIN = 'text/plain; charset=utf-8'
DONE['opened'] = 'The content of this document is open in this session.'
# Why an act was refused, by code (the 303's ?error=): every sentence the acts can answer. A refusal whose sentence is
# not here (a new one of studio.jobs) reads REFUSED_ELSE, never its own text in a URL.
ERRORS = {
    'run': 'That run is not part of this document.',
    'reconcile-only': 'Only an unreconciled unknown outcome can be reconciled.',
    'note-short': f'Write a note of at least {jobs.RECONCILE_NOTE_CHARS} characters saying what was found.',
    'note-long': f'The note can be at most {MAX_NOTE_CHARS:,} characters.',
    'note-unstorable': NOTE_UNSTORABLE,
    'busy': jobs.BUSY_MESSAGE,
    'retry-nothing': jobs.RETRY_NOTHING,
    'reconcile-first': jobs.RECONCILE_FIRST,
    'release-note': 'A release needs a note saying why the hold may end.',
    'no-hold': 'No hold was standing.',
    'reason': 'Choose why the content is opened.',
    'reference': REFERENCE_RULE,
    'refused': 'That could not be done. Reload the page and try again.',
    'billing': billing.OPERATOR_RESTART_REFUSED,  # release 4 (S0): the retry of a document not yet charged, paused
    # D572: a document the specialty check stopped waits for a person at the practice; one not coded is final
    'specialty': jobs.SPECIALTY_PRACTICE_ONLY,
    'not-coded': jobs.NOT_CODED_MESSAGE,
}
REFUSED_ELSE = 'refused'


def short_reference(encounter_id) -> str:
    """A document's short reference: the first 8 characters of its id - what every console list names it by."""
    return str(encounter_id)[:8]


def clean_reference(text) -> str:
    """The reference an opening of content gives (REFERENCE_RULE), stripped; ValueError otherwise."""
    value = ' '.join(str(text or '').split())
    if not value or len(value) > REFERENCE_CHARS or not REFERENCE_RE.fullmatch(value) or not any(
            ch.isdigit() for ch in value):
        raise ValueError(REFERENCE_RULE)
    return value


def _grants(request) -> dict:
    value = request.session.get(CONTENT_SESSION_KEY)
    return value if isinstance(value, dict) else {}


def _second(value):
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def content_open_until(request, encounter_id):
    """The epoch second the content of ``encounter_id`` stays open until in this session, or None: never opened in this
    session, or its time is up."""
    until = _second(_grants(request).get(str(encounter_id)))
    return until if until is not None and until > request_meta.epoch_seconds() else None


def _open_content(request, encounter_id) -> int:
    """Open the content of ``encounter_id`` in this session for CONTENT_GRANT_SECONDS (a grant that ran out is dropped);
    the epoch second it stays open until."""
    now = request_meta.epoch_seconds()
    grants = {key: until for key, until in _grants(request).items() if (_second(until) or 0) > now}
    grants[str(encounter_id)] = now + settings.CONTENT_GRANT_SECONDS
    request.session[CONTENT_SESSION_KEY] = grants
    return grants[str(encounter_id)]


def _record(request, view, encounter, **fields):
    """The AccessRecord of a read of one document by the operator (read_audit.record), before it is served."""
    return read_audit.record(request, view=view, workspace_id=encounter.workspace_id, encounter_ids=[encounter.pk],
                             **fields)


def _error_code(message) -> str:
    return next((code for code, sentence in ERRORS.items() if sentence == message), REFUSED_ELSE)


def _refused(encounter, code):
    """A refused act on a document's page: 303 back to its page, which names the refusal by its code (ERRORS)."""
    return _see_other(f'/ops/encounters/{encounter.pk}?error={code}')


# --- the pages ------------------------------------------------------------------------------------------------------

# --- the Encounters list's search, filters and pages (release 4, lane OP; the console design's Encounters, MA 4.2) -------
# The list is searched by a document's reference only - its first characters, hexadecimal - and narrowed by an open
# practice and a state, each chosen from a list. Nothing that is a document's content is searched (no title, file name,
# value or code: a search that matched one would tell an operator what the content gate keeps closed), and the words a
# person types never reach the read record: ops.list's filters hold the practice's id, the state's fixed word, whether a
# reference was searched (true, never the characters) and the page's cursor - each only when given, so the first page with
# nothing chosen records what release 3 recorded. Pages are read by position over (updated, id), newest first: a document
# updated while the pages are read moves to the first page, and no page repeats a row of an earlier one.

EARLIER = 'earlier'  # the state filter's word for a document with no coding round: an earlier review
LIST_STATES = (state.PROCESSING, state.STOPPED, state.FAILED, state.AWAITING_ANSWER, state.NEEDS_REVIEW, state.READY,
               state.REVIEWED, state.NO_CODES, state.OTHER_SPECIALTY, state.NOT_CODED)  # D572: the last two
STATE_CHOICES = tuple((value, state.label(value)) for value in LIST_STATES) + ((EARLIER, 'Earlier review'),)
REFERENCE_SEARCH_RE = re.compile(r'[0-9a-f][0-9a-f-]{0,35}')
REFERENCE_SEARCH_RULE = ("Search by a document's reference: its first characters, the digits 0 to 9 and the letters a "
                         "to f, as every list shows it.")


def list_choices(request) -> dict:
    """What the Encounters list is narrowed by, read from the request: ``workspace`` (an open practice, or None),
    ``state`` (a word of STATE_CHOICES, or ''), ``reference`` (the searched characters, lower case, or '') and
    ``refused`` (REFERENCE_SEARCH_RULE when the search box held anything else, which then narrows nothing)."""
    wanted = request.GET.get('workspace', '')
    workspace = None
    if isinstance(wanted, str) and wanted:
        try:
            workspace = models.Workspace.objects.filter(pk=wanted, closed_at__isnull=True).first()
        except (ValueError, ValidationError):
            workspace = None
    chosen = request.GET.get('state', '')
    chosen = chosen if chosen in dict(STATE_CHOICES) else ''
    typed = request.GET.get('q', '')
    typed = ''.join(typed.split()).lower() if isinstance(typed, str) else ''
    refused = ''
    if typed and not REFERENCE_SEARCH_RE.fullmatch(typed):
        typed, refused = '', REFERENCE_SEARCH_RULE
    return {'workspace': workspace, 'state': chosen, 'reference': typed, 'refused': refused}


def narrowed(queryset, choices):
    """``queryset`` (documents) narrowed by list_choices' ``choices``: the practice, the state - a document of a stored
    state with a coding round, or one with none for EARLIER, as the list labels each - and the reference's first
    characters (the id's text, as the list shows it)."""
    if choices['workspace'] is not None:
        queryset = queryset.filter(workspace=choices['workspace'])
    if choices['state']:
        has_round = Exists(models.CodingRound.objects.filter(encounter_id=OuterRef('pk')))
        queryset = (queryset.filter(~has_round) if choices['state'] == EARLIER
                    else queryset.filter(has_round, state=choices['state']))
    if choices['reference']:
        queryset = queryset.filter(pk__startswith=choices['reference'])
    return queryset


def updated_before(queryset, raw):
    """(``queryset`` limited to the documents after the cursor ``raw`` in the list's order - updated, then id, newest
    first - the cursor); the queryset as it is with no cursor; (None, '') when the cursor cannot be read. The cursor is
    studio.paging's own shape (a time and an id), over the document's updated time."""
    if not raw:
        return queryset, ''
    position = paging.parse(raw)
    if position is None:
        return None, ''
    moment, key = position
    return queryset.filter(updated_at__lte=moment).filter(Q(updated_at__lt=moment) | Q(updated_at=moment, pk__lt=key)), raw


def list_filters(choices, before) -> dict:
    """ops.list's filters for the Encounters list: only what was chosen - the practice's id, the state's word, that a
    reference was searched (never its characters), the cursor - so a first page with nothing chosen records none."""
    filters = {'workspace': choices['workspace'].pk if choices['workspace'] is not None else None,
               'state': choices['state'] or None, 'reference': True if choices['reference'] else None,
               'before': before or None}
    return {name: value for name, value in filters.items() if value is not None}


def revision_spend(revision_ids) -> dict:
    """{revision id: {'known', 'unpriced', 'worst', 'counted'}} of the coding runs on those revisions (jobs.PURPOSES), one
    statement: each run's known cost or, for one whose cost is not known, the worst case it was reserved at - studio.spend's
    reading, the console's one - and ``counted``, the sum the per-document ceiling reads (studio.jobs.spent_usd counts a
    run of unknown cost at its worst case). Revisions with no run read zero."""
    out = {key: {'known': Decimal(0), 'unpriced': 0, 'worst': Decimal(0)} for key in revision_ids if key is not None}
    if out:
        # requested_model with the row: jobs.run_cost prices a run at its model's rates (the cost release's item 6)
        for run in models.ProviderRun.objects.filter(revision_id__in=list(out), purpose__in=jobs.PURPOSES).only(
                'id', 'revision', 'usage', 'scope', 'state', 'http_status', 'sent', 'endpoint', 'requested_model'):
            cost, worst = spend.run_spend(run)
            entry = out[run.revision_id]
            if cost is None:
                entry['unpriced'] += 1
                entry['worst'] += worst
            else:
                entry['known'] += cost
    return {key: {**value, 'counted': value['known'] + value['worst']} for key, value in out.items()}


def document_total(spent) -> dict:
    """The document total a page shows from revision_spend's entry: the known cost (to the cent and exactly), the runs
    of unknown cost and their worst case, what the ceiling counts, the ceiling, and the meter's value (the counted sum,
    capped at the ceiling for the meter alone)."""
    ceiling = jobs.ceiling_usd()
    spent = spent or {'known': Decimal(0), 'unpriced': 0, 'worst': Decimal(0), 'counted': Decimal(0)}
    counted = spent['counted']
    return {'known': pricing.usd(spent['known']), 'known_text': _dollars(spent['known']), 'unpriced': spent['unpriced'],
            'worst_text': _dollars(spent['worst']), 'counted_text': _dollars(counted), 'ceiling_text': _dollars(ceiling),
            'meter': f'{min(counted, ceiling):f}' if ceiling > 0 else '0', 'meter_max': f'{ceiling:f}',
            'over': counted > ceiling}


def _dollars(amount) -> str:
    from .console import dollars  # here: studio.console imports this module at its top
    return dollars(amount)


@operator_view
@_methods('GET')
@read_audit.phi_read(read_audit.OPS_LIST)
def index(request):
    """Every open workspace's documents, most recently updated first, LIST_LIMIT a page, each by its short reference -
    searched by reference and narrowed by practice and state (list_choices), recorded as ops.list with the documents
    shown and what was chosen (list_filters) - and the standing holds. A destroyed document's tombstone and the
    documents of a closed practice are left out (release 1, D1: a closed practice drops out of the routine lists)."""
    rows = []
    listed = models.Encounter.objects.filter(destroyed_at__isnull=True, workspace__closed_at__isnull=True)
    choices = list_choices(request)
    chosen = narrowed(listed, choices)
    paged, before = updated_before(chosen, request.GET.get('before', ''))
    window = (list(paged.select_related('workspace').defer('title', 'user_values')
                   .annotate(rounds_count=Count('rounds')).order_by('-updated_at', '-pk')[:LIST_LIMIT + 1])
              if paged is not None else [])
    encounters = window[:LIST_LIMIT]
    spent = revision_spend({encounter.current_revision_id for encounter in encounters})
    for encounter in encounters:
        latest = state.latest_round(encounter)
        cost, unpriced = runs_cost(round_runs(latest)) if latest is not None else (None, 0)
        rows.append({'encounter': encounter, 'reference': short_reference(encounter.pk), 'latest': latest, 'cost': cost,
                     'unpriced': unpriced, 'total': document_total(spent.get(encounter.current_revision_id)),
                     'state_label': state.label(encounter.state) if latest is not None else no_round_label(encounter)})
    read_audit.record(request, view=read_audit.OPS_LIST, encounter_ids=[row['encounter'].pk for row in rows],
                      count=len(rows), filters=list_filters(choices, before) or None)
    daily = last_daily_maintenance()
    query = '&'.join(part for part in (
        f'q={choices["reference"]}' if choices['reference'] else '',
        f'workspace={choices["workspace"].pk}' if choices['workspace'] is not None else '',
        f'state={choices["state"]}' if choices['state'] else '') if part)
    return render(request, 'studio/ops_index.html', {
        'rows': rows, 'total': chosen.count(), 'every': listed.count(), 'limit': LIST_LIMIT, 'holds': holds_view(),
        'icd10cm': icd10cm_lists_view(daily),  # release 3, lane R (R3-4, D-X-50)
        'code_files': code_files_view(daily),  # ruling TW-1
        'closed': models.Workspace.objects.filter(closed_at__isnull=False).count(),
        'error': ERRORS.get(request.GET.get('error', '')) or choices['refused'] or (
            'That page address could not be read. The newest documents are shown from the start link below.'
            if paged is None else None),
        'done': DONE.get(request.GET.get('done', '')),
        'release': settings.RELEASE_SHA, 'mode': settings.CODING_MODE, 'section': 'encounters',
        'choices': choices, 'state_choices': STATE_CHOICES, 'query': query, 'earlier': bool(before),
        'unreadable': paged is None, 'older': paging.cursor_of(encounters[-1].updated_at, encounters[-1].pk)
        if len(window) > LIST_LIMIT else '', 'searched': bool(query),
        'workspaces': list(models.Workspace.objects.filter(closed_at__isnull=True).order_by('name', 'pk')),
        'ceiling_text': _dollars(jobs.ceiling_usd())})


def last_daily_maintenance():
    """The last daily maintenance's record, {'created_at', 'data'}, or None: one statement, for the two cards below."""
    from . import maintenance  # here, as studio.jobs reads it: maintenance reads modules this one reads too
    return (models.SecurityEvent.objects.filter(event=maintenance.DAILY_EVENT).order_by('-created_at', '-pk')
            .values('created_at', 'data').first())


def icd10cm_lists_view(daily) -> dict:
    """The ICD-10-CM lists' line on the front page (release 3, R3-4; D-X-50), read from the last daily maintenance
    record ``daily`` (studio.maintenance.icd10cm_staleness), never by a query of the lists themselves: {'sentence',
    'warn', 'at'}. A warning when the newest release ends within the staleness window with no successor installed, when
    none is installed, or when the daily run could not read them. Counts only."""
    from . import maintenance
    if daily is None:
        return {'sentence': 'ICD-10-CM lists: no daily maintenance has run yet, so their state is not known.',
                'warn': False, 'at': None}
    data = daily['data'] if isinstance(daily['data'], dict) else {}
    releases, days, stale = (data.get(key) for key in ('icd10cm_releases', 'icd10cm_days_left', 'icd10cm_stale'))
    failed = data.get('failed') if isinstance(data.get('failed'), list) else []
    if maintenance.ICD10CM_STEP in failed:
        return {'sentence': 'ICD-10-CM lists: the last daily maintenance could not read them.', 'warn': True,
                'at': daily['created_at']}
    if type(releases) is not int:
        return {'sentence': 'ICD-10-CM lists: not read by a daily maintenance yet.', 'warn': False,
                'at': daily['created_at']}
    if releases == 0:
        return {'sentence': 'ICD-10-CM lists: none installed.', 'warn': True, 'at': daily['created_at']}
    installed = f'ICD-10-CM lists: {releases} release{"" if releases == 1 else "s"} installed'
    if type(days) is not int:
        return {'sentence': f'{installed}.', 'warn': False, 'at': daily['created_at']}
    when = ('ends today' if days == 0 else f'ends in {days} day{"" if days == 1 else "s"}' if days > 0
            else f'ended {-days} day{"" if days == -1 else "s"} ago')
    if stale == 1:
        # every release's fiscal year ends on 30 September (icd10cm_release_fy_end): once the newest has ended, that
        # 1 October has passed and the next release is due now (refutation round 1, R-r1-read-3)
        by = 'before 1 October' if days >= 0 else 'now'
        return {'sentence': f'{installed}; the newest {when} and no successor is installed (staleness count: 1). '
                            f'Install the next release {by} (ops/INSTALL.md, The ICD-10-CM lists).',
                'warn': True, 'at': daily['created_at']}
    return {'sentence': f'{installed}; the newest {when} (staleness count: 0).', 'warn': False,
            'at': daily['created_at']}


# What the operator reads for each kind of CMS file a coding round reads by its date of service, in the order named
# (every such kind and no other: tests/test_tables_watch.py): what the files are for, and what the second check, which
# alone is told what they hold, goes by for a document dated after their last day
CODE_FILES = {MUE: ('unit limits', "without CMS's unit limits"),
              PTP: ('pairs of codes not paid together', "without CMS's pairs of codes not paid together"),
              HCPCS_MODIFIERS: ('modifiers', "without CMS's descriptions of the modifiers"),
              HCPCS_CODES: ('drug and supply codes', 'with the old list of drug and supply codes'),
              ANESTHESIA_BASE_UNITS: ('anesthesia base units', "without CMS's anesthesia base units")}


def code_files_view(daily, today=None) -> dict:
    """The card beside it (rulings TW-1 and TW-2): which other files of codes run out, by the last days the same record
    holds (studio.maintenance.code_files), counted from ``today``: {'lines', 'warn', 'at'}. A line for the files of CMS
    that end on one day, from CODE_FILES_WARN_DAYS before it, with what a document dated later is checked with
    (CODE_FILES) and the quarter whose files are missing. A line for the yearly sheet, from CODE_YEAR_WARN_DAYS. Else
    the day all of them reach. A record another release left (a switch-back) never takes the page down, which also holds
    the release of the standing holds: a kind only that one knows is not named, days in another form are said not to be
    read."""
    from . import maintenance
    data = daily['data'] if daily and isinstance(daily['data'], dict) else {}
    at = daily['created_at'] if daily else None
    today, lines = today or timezone.localdate(), []
    try:
        last_days = {name: date.fromisoformat(day) for name, day in data[maintenance.CODE_FILES_STEP]}
        sheet = last_days[maintenance.CODE_YEAR]
    except (KeyError, TypeError, ValueError):
        failed = maintenance.CODE_FILES_STEP in data or (
            isinstance(data.get('failed'), list) and maintenance.CODE_FILES_STEP in data['failed'])
        return {'warn': failed, 'at': at, 'lines': [
            'No daily maintenance has run yet, so these days are not known.' if daily is None else
            'The last daily maintenance could not read these days.' if failed else
            'The last daily maintenance did not read these days yet; the next one does.']}
    ends = {kind: last_days[kind] for kind in CODE_FILES if kind in last_days}

    def written(day) -> str:
        return f'{day:%B} {day.day}, {day.year}'

    def when(day, verb) -> str:
        """'end on March 31, 2027, in 30 days', 'end today, March 31, 2027', 'ended on March 31, 2027, 1 day ago'."""
        left = (day - today).days
        days = f'{abs(left)} day{"" if abs(left) == 1 else "s"}'
        return (f'{verb} today, {written(day)}' if left == 0 else f'{verb} on {written(day)}, in {days}' if left > 0
                else f'ended on {written(day)}, {days} ago')

    for day in sorted(set(ends.values())):
        if (day - today).days <= maintenance.CODE_FILES_WARN_DAYS:
            ending = [kind for kind in ends if ends[kind] == day]
            files = specialty.joined(f'the {CODE_FILES[kind][0]}' for kind in ending)
            later = specialty.joined(CODE_FILES[kind][1] for kind in ending)
            following = specialty.joined(dict.fromkeys(
                f'the next {CODE_FILES[kind][0]}' if kind == ANESTHESIA_BASE_UNITS else
                f'the files for the quarter that begins on {written(day + timedelta(days=1))}' for kind in ending))
            lines.append(f"The CMS files for {files} {when(day, 'end')}. A document dated later is checked {later}. "
                         f"Install {following} (ops/INSTALL.md, Release 4.1's reference facts).")
    if (sheet - today).days <= maintenance.CODE_YEAR_WARN_DAYS:
        lines.append(f"The yearly sheet of procedure codes {when(sheet, 'ends')}. A document dated later is coded without "
                     f'the changes of {sheet.year + 1}. Have the sheet of {sheet.year + 1} made and installed '
                     '(ops/INSTALL.md, The procedure codes of a new year).')
    warn = bool(lines)
    if not ends:
        lines.append("No CMS file for today is installed here, so documents are checked without CMS's unit limits, "
                     'descriptions of the modifiers and list of drug and supply codes.')
    return {'warn': warn, 'at': at, 'lines': lines or [
        f'All of them reach at least {written(min([*ends.values(), sheet]))}.']}


@operator_view
@_methods('GET')
@read_audit.phi_read(read_audit.OPS_DETAIL)
def encounter_page(request, encounter_id):
    """One document's page: its metadata, and its content while it is open in this session (encounter_view), recorded
    as ops.detail on every view, with whether its content was shown."""
    encounter = _encounter(encounter_id)
    open_until = content_open_until(request, encounter.pk)
    _record(request, read_audit.OPS_DETAIL, encounter, filters={'content': open_until is not None})
    from . import billing_console  # here, not at the top: studio.billing_console reads this module (lane BS's)
    return render(request, 'studio/ops_encounter.html', encounter_view(
        encounter, open_until=open_until, done=DONE.get(request.GET.get('done', '')),
        error=ERRORS.get(request.GET.get('error', '')),
        # release 4 (lane S0's slot; lane BS's fragment ops_billing_line.html): "Charged to the practice", or None
        billing_line=billing_console.encounter_line(encounter)))


@operator_view
@_methods('POST')
@read_audit.phi_read(read_audit.OPS_CONTENT_OPEN)
def content_open(request, encounter_id):
    """Open one document's content for CONTENT_GRANT_SECONDS in this session (release 1, C2; D24): one of the fixed
    reasons and a reference, both required, recorded as ops.content_open with both before anything opens. No second key
    touch: every opening is recorded with its reason."""
    encounter = _encounter(encounter_id)
    reason = request.POST.get('reason', '')
    if not isinstance(reason, str) or reason not in CONTENT_REASONS:
        return _refused(encounter, 'reason')
    try:
        reference = clean_reference(request.POST.get('reference', ''))
    except ValueError:
        return _refused(encounter, 'reference')
    _record(request, read_audit.OPS_CONTENT_OPEN, encounter, reason=f'{reason}: {reference}')
    _open_content(request, encounter.pk)
    return _see_other(f'/ops/encounters/{encounter.pk}?done=opened')


@operator_view
@_methods('GET')
@read_audit.phi_read(read_audit.OPS_ORIGINAL)
def original(request, encounter_id):
    """The upload, while the document's content is open in this session (403 OPEN_FIRST otherwise), named
    encounter-<reference>.<extension> and with its sha256 - a Word document's converted PDF, the Word file itself with
    format=original (release 1, C6: customer.download_content) - recorded as ops.original with its format."""
    encounter = _encounter(encounter_id)
    if content_open_until(request, encounter.pk) is None:
        return HttpResponse(OPEN_FIRST, status=403, content_type=TEXT_PLAIN)
    try:
        # the record's converted PDF (converted_view), as the page above names it: kept after a later round refused the
        # file, which the doctor's page no longer shows (customer.shown_view)
        found = customer.download_content(encounter, original=request.GET.get('format') == customer.ORIGINAL,
                                          recorded=True)
    except customer.OriginalOnly:
        return HttpResponse(customer.ORIGINAL_ONLY, status=409, content_type=TEXT_PLAIN)
    except (OriginalCorrupted, OSError):
        return HttpResponse('The stored original no longer matches its recorded sha256 or cannot be read.',
                            status=409, content_type=TEXT_PLAIN)
    if found is None:
        raise Http404()
    _record(request, read_audit.OPS_ORIGINAL, encounter, filters={'format': found.fmt})
    response = HttpResponse(found.data, content_type=found.content_type)
    response['Content-Disposition'] = (f'attachment; filename="encounter-{short_reference(encounter.pk)}.'
                                       f'{found.extension}"')
    response['X-Content-SHA256'] = found.sha256
    return response


@operator_view
@_methods('POST')
def reconcile(request, encounter_id):
    """Record the reconciliation of one unknown run (jobs.reconcile): who looked, when and what they found. It queues
    nothing; a retry starts a new round."""
    encounter = _encounter(encounter_id)
    try:
        run = encounter.provider_runs.get(pk=request.POST.get('run', ''))
    except (models.ProviderRun.DoesNotExist, ValueError, ValidationError):
        return _refused(encounter, 'run')
    try:
        recorded = jobs.reconcile(encounter, run, request.user, _note(request))
    except jobs.Refused as exc:
        return _refused(encounter, _error_code(str(exc)))
    if recorded is None:
        return _refused(encounter, 'reconcile-only')
    return _see_other(f'/ops/encounters/{encounter.pk}?done=reconciled')


@operator_view
@_methods('POST')
def retry(request, encounter_id):
    """A new round of the encounter's failed latest round (jobs.retry), requested by the operator."""
    encounter = _encounter(encounter_id)
    try:
        with billing.restart_guard(encounter):  # release 4 (lane S0's hook): nothing while billing is off
            jobs.retry(encounter, request.user)
    except jobs.Refused as exc:
        return _refused(encounter, _error_code(str(exc)))
    except billing.Refused:
        return _refused(encounter, 'billing')
    return _see_other(f'/ops/encounters/{encounter.pk}?done=retried')


@operator_view
@_methods('POST')
def release_holds(request):
    """Release every standing hold, each with a release naming this operator and the note (jobs.release_holds); a
    refusal answers 303 back to the console's first page with its code."""
    try:
        released = jobs.release_holds(user=request.user, note=_note(request))
    except jobs.Refused as exc:
        return _see_other(f'/ops/?error={_error_code(str(exc))}')
    if not released:
        return _see_other('/ops/?error=no-hold')
    return _see_other('/ops/?done=released')


# --- the answer hold (release 3, the kill switch: FEATURES-SPEC R3-13; D-F-19, D-F-36; ruling D-X-69 and the lead's
# decision 5 of 2026-11-28) ------------------------------------------------------------------------------------------------
# The holds page is a read of the documents it lists: its GET writes ops.list naming them, with the filters
# {"list": "answer_holds", "since": the date}, before the page is built - a row that cannot be written answers 503 and
# nothing else (_fail_closed). Both POSTs are acts: each answers a redirect back to the page with its result's or its
# refusal's code and records no read. Ids and counts only: a document by its short reference and id, its practice by its
# id, never a title, a file name or a found answer's words. The hold itself is studio.jobs' (the answer hold): a hold set
# here takes the hold's lock exclusive, and so does its withdrawal, which therefore sees every use recorded before it and
# reads the hold again under it, and so does a release, which refuses while a withdrawal is still owed (refutation round
# 2, A-r2-clinical-1 and A-r2-repairs-2). The withdrawal also cancels each queued round carrying an answer it withdraws,
# automatic or started by a member (his own "Use", or any send while it was in force); a running one finishes, and the
# list marks it for a person (studio.jobs: a withdrawal and the rounds already made; the lead's decisions A-Q4 and A-Q1).

ANSWER_HOLDS_URL = '/ops/answers/holds'
ANSWER_HOLDS_LIST = 'answer_holds'  # the page's ops.list filter "list", apart from the console's first page (none)
DATE_TEXT = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}')
WITHDRAW_SINCE_RULE = 'The withdrawal date is a date, YYYY-MM-DD, no later than today (UTC).'
ERRORS.update({
    'answer-note': 'A hold needs a note saying why the document search is held.',
    'withdraw-since': WITHDRAW_SINCE_RULE,
    # refutation round 1 (A-r1-withdraw-0, A-r1-idempotent-2): the hold stands, its withdrawal rolled back whole
    'withdrawal-not-run': ('The answer hold is set, but its withdrawal did not run: no found answer was withdrawn. The '
                           'row of the hold below names the found answers still in force; withdraw them from there.'),
    'withdraw-again': 'That is not a standing answer hold with a withdrawal date.',
    # refutation round 2 (A-r2-clinical-1): a release never erases a withdrawal that is still owed
    'withdrawal-owed': ('No hold was released: the withdrawal of a hold did not run, and its row below names the found '
                        'answers still in force. Withdraw them, then release.'),
    # refutation round 2 (A-r2-repairs-2): the hold was released between its setting and its withdrawal
    'hold-released': ('The answer hold was set, but it was released before its withdrawal ran: no found answer was '
                      'withdrawn.'),
})
DONE.update({
    'answers-held': ('The answer hold is set: until it is released, no found answer is accepted or used and no '
                     'automatic round is queued.'),
    'answers-released': 'The answer holds were released. A withdrawn found answer stays withdrawn.',
    'answers-withdrawn': 'The withdrawal of the hold ran: no found answer used since its date is still in force.',
})


class WithdrawalNotRun(Exception):
    """A hold's withdrawal failed in its own transaction (a database error: a lost connection, a deadlock, a refusal at
    commit) and was rolled back whole - no found answer was withdrawn, no round cancelled - while the hold, committed
    before it, stands (set_answer_hold). The holds page names what is still in force; run_withdrawal runs it again."""


class HoldReleased(WithdrawalNotRun):
    """The hold no longer stood when its withdrawal took the hold's exclusive lock - released in between, by another
    operator or another tab (refutation round 2, A-r2-repairs-2): nothing is withdrawn, because a use recorded after the
    release is none of that hold's."""


class WithdrawalOwed(Exception):
    """A release refused, with nothing released, while a standing hold given a withdrawal date still leaves found
    answers in force used since that date - its withdrawal did not run (refutation round 2, A-r2-clinical-1)."""


def _day_start(day):
    """The start of ``day`` (a date) in UTC: the day an act is recorded on, as the console's pages file their days."""
    return datetime.combine(day, dt_time.min, tzinfo=dt_timezone.utc)


def _date_given(value):
    """A date written YYYY-MM-DD, or None for anything else - nothing given included."""
    text = value.strip() if isinstance(value, str) else ''
    if not DATE_TEXT.fullmatch(text):
        return None
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


def clean_withdraw_since(value):
    """A hold's withdraw_since as the form gives it: None when nothing is given; else a date no later than today (UTC);
    ValueError (WITHDRAW_SINCE_RULE) for anything else - a day still to come would withdraw nothing now and could only
    mislead."""
    if not (isinstance(value, str) and value.strip()):
        return None
    day = _date_given(value)
    if day is None or day > timezone.localdate():
        raise ValueError(WITHDRAW_SINCE_RULE)
    return day


def in_force_used_since(day):
    """The found answers in force - accepted, their latest act a use - whose use was recorded on or after the start of
    ``day`` (UTC): what a hold given that withdraw_since withdraws (withdraw_found_answers), and, for a standing hold,
    what its withdrawal left in force (the holds page: while a hold stands no use is recorded, so a withdrawal that ran
    leaves none and one that did not run leaves them all). One rule, one name."""
    Action = models.FoundAnswerAction
    latest = Action.objects.filter(found_answer=OuterRef('pk')).order_by('-pk')
    return (models.FoundAnswer.objects.filter(accepted=True)
            .annotate(last_action=Subquery(latest.values('action')[:1]),
                      last_at=Subquery(latest.values('created_at')[:1]))
            .filter(last_action__in=Action.USES, last_at__gte=_day_start(day)))


def withdraw_found_answers(hold, user) -> dict:
    """The withdrawal of a hold given withdraw_since (R3-13; D-F-36), made once the hold is committed, under the hold's
    exclusive lock (run_withdrawal): every found answer in force - accepted, its latest act a use - whose use was
    recorded on or after the start of that day (UTC) (in_force_used_since) gets a WITHDRAWN act naming ``user``, and
    each document so touched one audit row answers.found_withdrawn {count, hold}. A found answer is in force only while
    its latest act is a use, so a withdrawn one leaves every later context; a release reinstates none. A QUEUED round
    carrying one of them, whoever started it, is cancelled with its job (studio.jobs.cancel_withdrawn_rounds; the
    lead's decisions A-Q4 of 2026-11-28 and A-Q1 of decisions-4), and its document's row adds cancelled_round and
    cancelled_number; a running one finishes, and the holds list names it. {encounter id: how many were withdrawn}."""
    Action = models.FoundAnswerAction
    in_force = (in_force_used_since(hold.withdraw_since).select_related('round__encounter__workspace')
                .order_by('round__encounter_id', 'created_at', 'pk'))
    counts, encounters, withdrawn = {}, {}, {}
    for found in in_force:
        Action.objects.create(found_answer=found, action=Action.WITHDRAWN, actor=user)
        encounter = found.round.encounter
        encounters[encounter.pk] = encounter
        counts[encounter.pk] = counts.get(encounter.pk, 0) + 1
        withdrawn.setdefault(encounter.pk, set()).add(str(found.pk))
    cancelled = jobs.cancel_withdrawn_rounds(withdrawn)
    for key, count in counts.items():
        extra = ({'cancelled_round': str(cancelled[key].pk), 'cancelled_number': cancelled[key].number}
                 if key in cancelled else {})
        audit.record(encounters[key].workspace, 'answers.found_withdrawn', encounter=encounters[key], actor=user,
                     count=count, hold=str(hold.pk), **extra)
    return counts


def set_answer_hold(*, user, note, withdraw_since=None):
    """Set an answer hold (R3-13) naming ``user``, with ``note`` and, when given, ``withdraw_since``. The AnswerHold row is
    committed in a transaction of its own, after the hold's exclusive lock (studio.jobs: the answer hold), so the hold
    stands even if its withdrawal fails; the withdrawal follows in a second transaction under the same lock
    (run_withdrawal). Nothing is lost between the two: every use in flight committed before the hold, and every act after
    it reads the hold, so no use can be recorded in between while the hold stands - and a release in between, the one way
    it can stop standing, is seen by the withdrawal, which reads the hold again under its lock and then withdraws nothing
    (refutation round 2, A-r2-repairs-2). (the hold, {encounter id: how many found answers were withdrawn there});
    WithdrawalNotRun, the hold standing, when its withdrawal failed (refutation round 1, A-r1-withdraw-0), and its
    HoldReleased when the hold was released before its withdrawal took the lock."""
    with transaction.atomic():
        jobs.answer_hold_lock(exclusive=True)
        hold = models.AnswerHold.objects.create(note=note, set_by=user, withdraw_since=withdraw_since)
    withdrawn = {}
    if withdraw_since is not None:
        withdrawn = run_withdrawal(hold, user)
    return hold, withdrawn


def run_withdrawal(hold, user) -> dict:
    """The withdrawal a standing ``hold`` given withdraw_since owes (withdraw_found_answers), in a transaction of its own
    under the hold's exclusive lock: when the hold is set (set_answer_hold), and again under the same hold when the
    operator asks for it from the holds page - for a hold whose withdrawal did not run, whose row names the found answers
    it left in force (refutation round 1, A-r1-idempotent-2). Run again, it withdraws exactly what is still in force and
    used since that day, so a second run after one that ran finds nothing. Under the lock it first reads again that the
    hold still stands: a hold released since it was looked up withdraws nothing, and HoldReleased is raised - a use
    recorded after that release is none of its (refutation round 2, A-r2-repairs-2). A database error rolls the
    withdrawal back whole and is raised as WithdrawalNotRun. {encounter id: how many found answers were withdrawn
    there}."""
    try:
        with transaction.atomic():
            jobs.answer_hold_lock(exclusive=True)
            if not jobs.standing_answer_holds().filter(pk=hold.pk).exists():
                raise HoldReleased(str(hold.pk))
            return withdraw_found_answers(hold, user)
    except DatabaseError as exc:
        raise WithdrawalNotRun(str(hold.pk)) from exc


def release_answer_holds(*, user, note):
    """End every standing answer hold with an AnswerHoldRelease naming ``user`` and ``note``; the releases recorded (a
    hold released concurrently is skipped). A release reinstates no withdrawn found answer: the withdrawal is an act of
    its own, and nothing undoes it. Under the hold's exclusive lock, and refused whole - WithdrawalOwed, nothing
    released - while any standing hold given a withdrawal date still leaves found answers in force used since that date
    (in_force_used_since): its withdrawal did not run, and a release would erase the only trace of it and close the
    door that runs it again (refutation round 2, A-r2-clinical-1). While a hold stands no use is recorded, so the check
    is exact; the lock keeps it so until the releases commit."""
    released = []
    with transaction.atomic():
        jobs.answer_hold_lock(exclusive=True)
        holds = list(jobs.standing_answer_holds())
        if any(hold.withdraw_since is not None and in_force_used_since(hold.withdraw_since).exists() for hold in holds):
            raise WithdrawalOwed()
        for hold in holds:
            try:
                with transaction.atomic():
                    released.append(models.AnswerHoldRelease.objects.create(hold=hold, released_by=user, note=note))
            except IntegrityError:
                continue
    return released


def resting_on_found(since, *, limit=LIST_LIMIT):
    """(rows, total) of the holds page's list (R3-13; D-F-36): the documents whose latest round rests on a found answer
    used on or after the start of ``since`` (a date, UTC). A round rests on the found answers its context was coded
    with - the entries of its context's "found", each naming its found_answer (studio.jobs.context_snapshot) - so a
    round started after a found answer was rejected, changed or withdrawn rests on it no longer, and one started before
    still does. Each row, ids and counts only: the document's id and short reference, its practice's id, its latest
    round's number and state, how many found answers used since that day the round rests on, how many of those are
    withdrawn now, ``person``: whether that round carries a withdrawn found answer, whoever started it, so that only a
    person may approve its lines (studio.jobs.automatic_carries_withdrawn; the lead's decisions A-Q4 and A-Q1), and
    ``agent_approvals``: on a round so marked, how many of its lines stand approved by an agent - approvals recorded
    before the withdrawal, which stand and are listed here for a person, never revoked (standing_agent_approvals; the
    lead's decision A-Q2), 0 on any other round. Every round marked ``person`` is listed, newest first - none is ever
    cut, so no approval an agent made before a withdrawal falls off the page (refutation round 1, A-r1-agent-0) -, then
    the other latest rounds newest first, at most ``limit`` rows in all unless more are so marked. ``total``: how many
    documents there are. A destroyed document keeps no found answer (its disposal removes them) and is never listed."""
    Action = models.FoundAnswerAction
    used, practice = {}, {}
    for found_id, encounter_id, workspace_id in (
            Action.objects.filter(action__in=Action.USES, created_at__gte=_day_start(since),
                                  found_answer__round__encounter__destroyed_at__isnull=True)
            .values_list('found_answer_id', 'found_answer__round__encounter_id',
                         'found_answer__round__encounter__workspace_id')):
        used.setdefault(encounter_id, set()).add(str(found_id))
        practice[encounter_id] = workspace_id
    if not used:
        return [], 0
    latest = (models.CodingRound.objects.filter(encounter_id__in=list(used)).order_by('encounter_id', '-number')
              .distinct('encounter_id').only('pk', 'encounter_id', 'number', 'context', 'created_at', 'state',
                                             'automatic_from'))
    resting = []
    for round_ in latest:
        named = jobs.found_named(round_)
        ids = named & used[round_.encounter_id]
        if ids:
            resting.append((round_, ids))
    resting.sort(key=lambda item: (item[0].created_at, str(item[0].pk)), reverse=True)
    # the lead's decisions A-Q4 and A-Q1: a round carrying a withdrawn found answer - cancelled by the withdrawal while
    # queued, still running (it finishes), or done - is named for a person, by the rule studio.decisions.record applies;
    # read over every resting round, before any cut: a round so named is never cut from the list (A-Q2: the approvals
    # an agent made on it before the withdrawal are listed for a person - refutation round 1, A-r1-agent-0), and they
    # come first, then the others newest first up to ``limit`` in all
    ever = jobs.ever_withdrawn({found for round_, _ in resting for found in jobs.found_named(round_)})
    person = {round_.pk: jobs.automatic_carries_withdrawn(round_, ever) for round_, _ in resting}
    flagged = [item for item in resting if person[item[0].pk]]
    shown = flagged + [item for item in resting if not person[item[0].pk]][:max(limit - len(flagged), 0)]
    last_acts = {str(found): action for found, action in (
        Action.objects.filter(found_answer_id__in=sorted({found for _, ids in shown for found in ids}))
        .order_by('found_answer_id', '-pk').distinct('found_answer_id').values_list('found_answer_id', 'action'))}
    approved = standing_agent_approvals([round_ for round_, _ in shown if person[round_.pk]])
    rows = [{'encounter_id': round_.encounter_id, 'reference': short_reference(round_.encounter_id),
             'workspace_id': practice[round_.encounter_id], 'round': round_.number, 'state': round_.state,
             'used': len(ids), 'withdrawn': sum(1 for found in ids if last_acts.get(found) == Action.WITHDRAWN),
             'person': person[round_.pk], 'agent_approvals': approved.get(round_.pk, 0)}
            for round_, ids in shown]
    return rows, len(resting)


def standing_agent_approvals(rounds) -> dict:
    """{round id: how many of its lines stand approved by an agent} of ``rounds``: each line's current decision
    (studio.state.current_of - the latest by sequence, a revoke leaving none) an approval by an automated agent; a round
    with none is left out. The holds list counts them on a round carrying a withdrawn found answer: an agent's approvals
    recorded before the withdrawal stand - the withdrawal revokes nothing - and are listed for a person (the lead's
    decision A-Q2 of decisions-4). One statement; none for no rounds."""
    Decision = models.CodeDecision
    decisions_of = {}
    if rounds:
        for decision in (Decision.objects.filter(round_id__in=[round_.pk for round_ in rounds])
                         .only('round', 'line', 'action', 'reviewer_kind', 'sequence').order_by('round_id', 'sequence')):
            decisions_of.setdefault(decision.round_id, []).append(decision)
    counts = {}
    for key, decisions in decisions_of.items():
        count = sum(1 for decision in state.current_of(decisions).values()
                    if decision.action == Decision.APPROVE and decision.reviewer_kind == models.User.AGENT)
        if count:
            counts[key] = count
    return counts


def _withdrawn_by(holds) -> dict:
    """{hold id: (documents, found answers)} each of ``holds`` withdrew, read from its answers.found_withdrawn rows."""
    out = {}
    events = models.AuditEvent.objects.filter(event='answers.found_withdrawn',
                                              data__hold__in=[str(hold.pk) for hold in holds])
    for data in events.values_list('data', flat=True):
        key = data.get('hold') if isinstance(data, dict) else None
        count = data.get('count') if isinstance(data, dict) else None
        documents, answers = out.get(key, (0, 0))
        out[key] = (documents + 1, answers + (count if type(count) is int else 0))
    return out


def _hold_answers(request):
    """POST /ops/answers/holds: an answer hold with this operator's note and, optionally, withdraw_since
    (set_answer_hold) - or, given withdraw_again, a standing hold's withdrawal run again (_withdraw_again); each refusal
    a 303 back to the holds page with its code. A hold whose withdrawal failed stands, and says so: withdrawal-not-run
    (refutation round 1, A-r1-withdraw-0), never the 'hold set' sentence."""
    again = request.POST.get('withdraw_again', '')
    if again:
        return _withdraw_again(request, again)
    try:
        note = _note(request).strip()
    except jobs.Refused as exc:
        return _see_other(f'{ANSWER_HOLDS_URL}?error={_error_code(str(exc))}')
    if not note:
        return _see_other(f'{ANSWER_HOLDS_URL}?error=answer-note')
    try:
        since = clean_withdraw_since(request.POST.get('withdraw_since', ''))
    except ValueError:
        return _see_other(f'{ANSWER_HOLDS_URL}?error=withdraw-since')
    try:
        set_answer_hold(user=request.user, note=note, withdraw_since=since)
    except HoldReleased:
        return _see_other(f'{ANSWER_HOLDS_URL}?error=hold-released')
    except WithdrawalNotRun:
        return _see_other(f'{ANSWER_HOLDS_URL}?error=withdrawal-not-run')
    return _see_other(f'{ANSWER_HOLDS_URL}?done=answers-held')


def _withdraw_again(request, ident):
    """POST /ops/answers/holds with withdraw_again (a hold's id): the withdrawal of that standing hold given
    withdraw_since run again under the same hold (run_withdrawal) - the act the holds page offers beside a hold whose
    withdrawal left found answers in force (refutation round 1, A-r1-idempotent-2). Its audit rows name that hold; run
    when nothing is left, it withdraws nothing. A hold released after this lookup - its withdrawal reads the hold again
    under its lock - withdraws nothing and answers as a released hold does (refutation round 2, A-r2-repairs-2). Records
    no read."""
    try:
        hold = jobs.standing_answer_holds().filter(withdraw_since__isnull=False).get(pk=ident)
    except (models.AnswerHold.DoesNotExist, ValueError, ValidationError):
        return _see_other(f'{ANSWER_HOLDS_URL}?error=withdraw-again')
    try:
        run_withdrawal(hold, request.user)
    except HoldReleased:
        return _see_other(f'{ANSWER_HOLDS_URL}?error=withdraw-again')
    except WithdrawalNotRun:
        return _see_other(f'{ANSWER_HOLDS_URL}?error=withdrawal-not-run')
    return _see_other(f'{ANSWER_HOLDS_URL}?done=answers-withdrawn')


@operator_view
@_methods('GET', 'POST')
@read_audit.phi_read(read_audit.OPS_LIST)
def answer_holds(request):
    """GET: the holds page - the standing answer holds with what each withdrew, the forms that set and release them,
    and the documents whose latest round rests on a found answer used since ?since=YYYY-MM-DD (resting_on_found; none
    without a date), recorded as ops.list naming the documents shown before the page is built. POST: an act
    (_hold_answers), answering a redirect - never the list - and recording no read."""
    if request.method == 'POST':
        return _hold_answers(request)
    since = _date_given(request.GET.get('since', ''))
    rows, total = resting_on_found(since, limit=LIST_LIMIT) if since is not None else ([], 0)
    read_audit.record(request, view=read_audit.OPS_LIST, encounter_ids=[row['encounter_id'] for row in rows],
                      count=len(rows), filters={'list': ANSWER_HOLDS_LIST, 'since': since})
    holds = list(jobs.standing_answer_holds().select_related('set_by'))
    withdrew = _withdrawn_by(holds)
    # what each hold's withdrawal left in force (in_force_used_since: none after one that ran, every one after one that
    # did not run - refutation round 1, A-r1-withdraw-0 and A-r1-idempotent-2), a count only
    return render(request, 'studio/ops_answer_holds.html', {
        'holds': [{'hold': hold, 'documents': withdrew.get(str(hold.pk), (0, 0))[0],
                   'withdrawn': withdrew.get(str(hold.pk), (0, 0))[1],
                   'not_withdrawn': in_force_used_since(hold.withdraw_since).count() if hold.withdraw_since else 0}
                  for hold in holds],
        'since': since, 'rows': rows, 'total': total, 'limit': LIST_LIMIT, 'note_chars': MAX_NOTE_CHARS,
        'error': ERRORS.get(request.GET.get('error', '')), 'done': DONE.get(request.GET.get('done', '')),
        # release 4 (lane OP): the menu's "Answer holds", under Encounters, marks this page
        'release': settings.RELEASE_SHA, 'section': 'holds'})


@operator_view
@_methods('POST')
def release_answers(request):
    """POST /ops/answers/release: every standing answer hold released with this operator's note
    (release_answer_holds); a refusal answers 303 back to the holds page with its code - withdrawal-owed, nothing
    released, while a hold's withdrawal is still owed (refutation round 2, A-r2-clinical-1)."""
    try:
        note = _note(request).strip()
    except jobs.Refused as exc:
        return _see_other(f'{ANSWER_HOLDS_URL}?error={_error_code(str(exc))}')
    if not note:
        return _see_other(f'{ANSWER_HOLDS_URL}?error=release-note')
    try:
        released = release_answer_holds(user=request.user, note=note)
    except WithdrawalOwed:
        return _see_other(f'{ANSWER_HOLDS_URL}?error=withdrawal-owed')
    if not released:
        return _see_other(f'{ANSWER_HOLDS_URL}?error=no-hold')
    return _see_other(f'{ANSWER_HOLDS_URL}?done=answers-released')
