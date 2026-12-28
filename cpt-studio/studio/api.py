"""The customer JSON API (BUILD-SPEC 6; client contract customer-2026-12-31). Session auth; CSRF enforced on every POST by
the middleware; every response no-store (access.SecurityHeadersMiddleware).

Every handler resolves the caller's ACTIVE membership first and scopes every row through it, so another workspace's
records answer 404 (access.py). Changes - an upload, answers, decisions, stop, resume, retry - need the owner or reviewer
role (403 otherwise); any member may read and make exports. Every payload is built by studio.customer and every error
the member reads is one of this module's own sentences (api_view: never an exception's or a stored text). The full
record - runs, models, usage, hashes, the coding review's whole answers - is a platform operator's, under /ops/.

    GET  /api/session                               customer.session_json
    GET  /api/encounters[?list=documents|queue|recent|finished|addenda][&state=<state>][&sort=<sort>][&before=<cursor>]
                                                    customer.list_page: one page of a list (release 2, R2-19), with the
                                                    next page's cursor and, on a first page, the list's total; release
                                                    4 (lane SV, CONTRACT J7): the finished list, and the documents
                                                    list's state filter and sort; ruling DA-18: the addenda list
    POST /api/encounters/search                     {text, before}: customer.search_page, one page of the practice's
                                                    documents whose row holds the words (R2-20)
    POST /api/encounters                            an upload or a paste (multipart); starts coding round 1 - or, with
                                                    batch and workspace (the bulk upload: a PDF, no date, the practice
                                                    the batch was started in), queues its date's read (studio.bulk;
                                                    GET /api/bulk and POST /api/bulk/dates: bulk_api)
    GET  /api/encounters/<id>                       customer.encounter_json
    POST /api/encounters/<id>/answers               {answers: [{question_id, text}]} -> a new round
    POST /api/encounters/<id>/decisions             {round, line, code, action, acknowledgement, note, decision}: one
                                                    line of the round the page shows; an undo names the decision it
                                                    undoes (409 when the round or that decision changed)
    POST /api/encounters/<id>/stop | resume | retry
    POST /api/encounters/<id>/addenda               {round, addenda: [ids]}: ruling DA-18, a dictated note coded again
                                                    with every addendum signed to it -> a new round
    POST /api/encounters/<id>/not-coded              D572: "Don't code it" for a document the specialty check stopped
                                                    (studio.specialty.leave): final, never charged; its "Code it" is
                                                    retry
    POST /api/encounters/<id>/reports               {kind: draft|approved, fmt: pdf|xlsx, round}: the PDF report of
                                                    the round the page shows, or the approved one's Excel file (409
                                                    when it is not the latest; 503 when it cannot be made, nothing
                                                    stored)
    GET  /api/encounters/<id>/original[?view=1]     the download (a Word document's converted PDF; the Word file with
                                                    format=original), or the in-page view (inline)
    GET  /api/reports/<id>/download                 a stored export, exactly as stored
    GET, POST /api/practice-time-zone               DA-27: the practice's time zone and the ones on offer, for an owner,
                                                    who sets it: {time_zone: <name>}

Release 1, C1: every read of a document is recorded before it is served (studio.read_audit; the 503 NOT_RECORDED
answer when it cannot be), and a read of another practice's document or report is the same 404 with a refused row.
"""
import functools
import json
import math
import re
import uuid
from datetime import date, timedelta

from django.conf import settings
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.http import Http404, HttpResponse, HttpResponseNotModified, JsonResponse
from django.utils import timezone
from django.utils.crypto import salted_hmac
from django.utils.http import parse_etags
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from dictation import access as dictation_access
from dictation import handoff, printzone

from . import audit, billing, bulk, client_contract, customer, db_unavailable, decisions, exports, intake, jobs, models
from . import paging, rate, read_audit, request_meta, security_events, session_store, sessions, specialty, zones
from .access import active_membership, scoped_encounter
from .fable.document import storage_text
from .storage import OriginalCorrupted

# PostgreSQL text cannot hold NUL, and a lone surrogate cannot be encoded at all.
UNSTORABLE = re.compile('[\x00\ud800-\udfff]')
REVIEWER_ONLY = 'Your role in this workspace cannot change documents or decisions.'
# release 1, C4: the team (owners only, D15)
OWNERS_ONLY = 'Only an owner of this workspace can see and change its team.'
OWN_ACCESS = 'You cannot turn off your own access. Ask another owner of the workspace, or CPT Studio.'
LAST_OWNER = 'The workspace must keep an owner with access, so this owner stays on.'
ACTIVE_REQUIRED = 'Send active: true or false.'
ROLE_REFUSED = 'Your role cannot do that.'
NOT_SAVED = 'This change could not be saved. Reload the page and try again.'
OTHER_PRACTICE = ('This page shows another practice than the one you are in now, so nothing was changed. Reload the page '
                  'and try again.')
# The coding pipeline's refusals a member may read as they are (studio.jobs: fixed sentences); any other is NOT_SAVED.
# Release 1 adds Lane 4's (D1): a closed practice's and a destroyed document's sentences. They are read by name, so this
# module imports on a tree where studio.jobs does not define them yet; a name it does not define adds nothing. D572 adds
# the specialty check's four: a person's choice only, Code it or Don't code it first, not coded, not waiting.
JOB_REFUSAL_NAMES = ('BUSY_MESSAGE', 'RETRY_NOTHING', 'RECONCILE_FIRST', 'SPECIALTY_PRACTICE_ONLY',
                     'SPECIALTY_CHOOSE_FIRST', 'NOT_CODED_MESSAGE', 'SPECIALTY_NOT_WAITING', 'CLOSED_MESSAGE',
                     'DESTROYED_MESSAGE')


def job_refusals() -> frozenset:
    """The sentences of JOB_REFUSAL_NAMES that studio.jobs defines, read when a refusal is answered."""
    return frozenset(getattr(jobs, name) for name in JOB_REFUSAL_NAMES if isinstance(getattr(jobs, name, None), str))


JOB_REFUSALS = job_refusals()  # as studio.jobs defines them at import
VIEW_CSP = "frame-ancestors 'self'"  # the in-page view of the original: framed by CPT Studio's own page only


class ApiError(Exception):
    def __init__(self, status, message, **details):
        super().__init__(message)
        self.status, self.message, self.details = status, message, details


# --- the limits (release 1, C5; owner decision D8) --------------------------------------------------------------------
# Reports and uploads cost a web worker's time and keep copies of PHI, so each is counted per member - and reports per
# practice too - in fixed windows (studio.rate: the counter is written outside any transaction, so a refused request
# still counts). Over a limit the answer is 429 {"error": "rate_limited", "retry_after": s} with Retry-After: s, and the
# first refusal of a window writes one SecurityEvent <what>.rate_limited (ids and counts). nginx's zones are the outer
# bound (A1). Lane 4's bundle limit (D2) answers the same shape under its own scope, bundle.member.

RATE_LIMITED = 'rate_limited'
EXPORT_MEMBER_SCOPE, EXPORT_WORKSPACE_SCOPE, UPLOAD_MEMBER_SCOPE = 'export.member', 'export.workspace', 'upload.member'
# Release 2 (R2-21, D-R2-13): a member's later list pages and searches, settings.LIST_PAGES_LIMIT_PER_MEMBER; a first
# page and the Overview pay no count, the read record's repeat rule bounds them
LIST_MEMBER_SCOPE = 'list.member'


class RateLimited(Exception):
    """Over a limit: answered 429 with the seconds until the window ends."""

    def __init__(self, retry_after):
        super().__init__(RATE_LIMITED)
        self.retry_after = retry_after


def retry_after(window_seconds, now=None) -> int:
    """Whole seconds until the current window of ``window_seconds`` ends (at least 1)."""
    now = now or timezone.now()
    end = rate.window_start(window_seconds, now) + timedelta(seconds=window_seconds)
    return max(1, math.ceil((end - now).total_seconds()))


def _limited(request, scope, key, limit, *, workspace_id):
    """Count one more of ``scope`` for ``key`` (an account's or a practice's id); RateLimited when that goes over
    ``limit`` - (how many, window seconds), a settings constant - and on the first refusal of the window one SecurityEvent
    <what>.rate_limited naming the account and the practice."""
    allowed, window_seconds = limit
    hits = rate.hit(scope, key, window_seconds=window_seconds)
    if hits <= allowed:
        return
    if hits == allowed + 1:
        security_events.record(f'{scope.split(".")[0]}.rate_limited', actor=request.user, subject=request.user,
                               workspace_id=workspace_id, scope=scope, limit=allowed, window_seconds=window_seconds)
    raise RateLimited(retry_after(window_seconds))


def api_view(view=None, *, contract=True):
    """A customer API view: sign-in required (401), and - unless ``contract`` is False (a download or the in-page view, a
    browser navigation that sends no header of the page's) - the page build the client contract names (409
    client_outdated before the view runs). Errors answer JSON with the member's sentence only."""
    if view is None:
        return functools.partial(api_view, contract=contract)

    @functools.wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse({'error': 'Sign in to continue.'}, status=401)
        if contract and not client_contract.current(request):
            return JsonResponse(client_contract.OUTDATED, status=409)
        try:
            return view(request, *args, **kwargs)
        except RateLimited as exc:  # release 1, C5: the contract's rate_limited answer
            response = JsonResponse({'error': RATE_LIMITED, 'retry_after': exc.retry_after}, status=429)
            response['Retry-After'] = str(exc.retry_after)
            return response
        except ApiError as exc:
            return JsonResponse({'error': exc.message, 'details': exc.details}, status=exc.status)
        except decisions.Refused as exc:
            return JsonResponse({'error': exc.message, 'details': {}}, status=exc.status)
        except jobs.Refused as exc:
            message = str(exc) if str(exc) in job_refusals() else NOT_SAVED
            return JsonResponse({'error': message, 'details': {}}, status=409)
        except billing.Refused as exc:  # release 4 (S0): uploads, or a retry of a document not yet charged, paused
            return JsonResponse({'error': exc.message, 'details': {'billing': exc.code}}, status=409)
        except Http404:
            return JsonResponse({'error': 'Not found.'}, status=404)
        except PermissionDenied as exc:
            return JsonResponse({'error': REVIEWER_ONLY if str(exc) == REVIEWER_ONLY else ROLE_REFUSED}, status=403)
        except ValidationError:
            return JsonResponse({'error': NOT_SAVED, 'details': {}}, status=409)
        except RecursionError:  # a backstop: a nested value that reached code recursing per level
            return JsonResponse({'error': 'The request is nested too deeply.'}, status=400)
    return wrapper


# --- the read records (release 1, C1) -------------------------------------------------------------------------------
# Every read of a document - the list, the document, its in-page view, its download, a report's download - writes its
# AccessRecord before the answer leaves (studio.read_audit.record); a read whose row cannot be written answers 503 with
# the fixed sentence and nothing else (fail closed). A document or report that exists in another practice is answered
# exactly as a missing one (404), with a refused row that shows the probing (TEC-10).

def _recorded(request, view, **fields):
    """The AccessRecord of this read, written before it is served; ApiError 503 (read_audit.NOT_RECORDED, no PHI) when
    it cannot be written - or, when the write met a lost connection, that error, which studio.db_unavailable answers as
    a database that cannot be reached (the same 503, with Retry-After: integrated refutation round 2, I2-4)."""
    try:
        return read_audit.record(request, view=view, **fields)
    except read_audit.NotRecorded as refused:
        db_unavailable.raise_if_lost(refused)
        raise ApiError(503, read_audit.NOT_RECORDED)


def _refused_read(request, view, **fields):
    """The refused row of a read of another practice's document or report. The answer is the same 404 whether or not
    the row could be written: a 503 here would tell an existing document from a missing one."""
    try:
        read_audit.record(request, view=view, outcome=read_audit.REFUSED, **fields)
    except read_audit.NotRecorded:
        pass


def _scoped(request, encounter_id, view):
    """(encounter, membership) as access.scoped_encounter gives them; a document that exists in a practice the caller
    is no active member of is answered the same 404, with a refused row of ``view``; a destroyed document's tombstone is
    answered 404 too (D1)."""
    try:
        encounter, membership = scoped_encounter(request.user, encounter_id)
    except Http404:
        try:
            found = models.Encounter.objects.only('pk', 'workspace_id').get(pk=encounter_id)
        except (models.Encounter.DoesNotExist, ValueError, TypeError, ValidationError):
            raise Http404() from None
        _refused_read(request, view, workspace_id=found.workspace_id, encounter_ids=[found.pk])
        raise Http404() from None
    if encounter.destroyed_at is not None:  # a disposal's tombstone (D1): nothing of it is left to show
        raise Http404()
    return encounter, membership


def _payload(request) -> dict:
    if request.content_type != 'application/json':
        raise ApiError(400, 'Send the request as JSON.')
    try:
        data = json.loads(request.body or b'{}')
    except (ValueError, RecursionError):  # RecursionError: nesting deeper than the parser allows
        raise ApiError(400, 'The request body is not valid JSON.')
    if not isinstance(data, dict):
        raise ApiError(400, 'The request body must be a JSON object.')
    return data


def _require_reviewer(membership):
    if not membership.can_review:
        raise PermissionDenied(REVIEWER_ONLY)


def _storable(value, label):
    """Refuse text the database cannot store exactly, rather than altering what the member submitted."""
    if UNSTORABLE.search(value):
        raise ApiError(400, f'{label} contains a NUL character or an invalid Unicode code point; remove it and try again.')
    return value


# The one date form the page sends. date.fromisoformat alone also reads a basic date and an ISO week date.
_DATE = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}')
# The upload attempt's key, a UUID the page generates per attempt (8-4-4-4-12 hex digits).
_CLIENT_KEY = re.compile(r'[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}')


def _service_date(value):
    if value is None or value == '':
        return ''
    if not isinstance(value, str) or not _DATE.fullmatch(value):
        raise ApiError(400, 'Service date must be a date in YYYY-MM-DD form.')
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError:
        raise ApiError(400, 'Service date must be a date in YYYY-MM-DD form.')


def _insurance(value):
    """Medicare, Medicaid, commercial or other, or not sure ('unknown', also for no value)."""
    if value is None or value == '':
        return 'unknown'
    if not isinstance(value, str) or value not in jobs.INSURANCE:
        raise ApiError(400, 'Choose the insurance: Medicare, Medicaid, commercial or other, or not sure.')
    return value


def _client_key(value):
    if value is None or value == '':
        return None
    if not isinstance(value, str) or not _CLIENT_KEY.fullmatch(value):
        raise ApiError(400, 'The upload key must be a UUID.')
    return uuid.UUID(value)


def _clean_title(raw, fallback):
    title = re.sub(r'\s+', ' ', UNSTORABLE.sub(' ', str(raw or ''))).strip()[:160]
    return title or fallback


@require_GET
@api_view
def session(request):
    membership = active_membership(request.user)
    return JsonResponse(customer.session_json(request.user, membership))


# --- the lists (release 2, R2-19 and R2-21) ---------------------------------------------------------------------------
# GET /api/encounters?list=documents|queue|recent[&before=<cursor>] (no list: documents) answers one page of the list
# (customer.list_page). An unknown list, or a cursor this API cannot read, is answered 400 with one of these sentences,
# before anything is read or recorded; a cursor is exactly one the API gave (studio.paging, written as cursor_of writes
# it), and the recent five have no later page. Each page served is recorded before it leaves - member.list naming the
# documents it showed, in order, with its list and cursor - and a later page first counts toward the member's limit.
# Release 4 (lane SV; CONTRACT J7): list=finished (since the member's previous sign-in, customer.previous_sign_in), and
# for list=documents ?state= and ?sort= - each refused 400 as an unknown list is, before anything is read or recorded,
# when unknown, empty, given twice or given with another list; recorded as the fixed words they are (filters.state,
# filters.sort), and only when asked, so a page asked as release 3 asks it is recorded as release 3 records it. A later
# page by title or date reads its cursor's row first (customer.sorted_position), before the member's limit is counted.
# Ruling DA-18: list=addenda (documents added to of late: customer.addenda_since) is asked and recorded as list=finished
# is, and has no later page, as the recent five have none.

LIST_UNKNOWN = 'That list is not available.'
LIST_CURSOR_UNREADABLE = 'That part of the list could not be read. Open the list again.'


def _cursor_read(raw):
    """``raw`` when it is a cursor exactly as this API writes them (paging.cursor_of of what it names), else None."""
    position = paging.parse(raw)
    return raw if position is not None and paging.cursor_of(*position) == raw else None


def _list_asked(request):
    """(the list a GET /api/encounters asks for, its cursor or None, its state filter or None, its sort or None);
    ApiError 400 for anything else - a list not served, a parameter given twice, a cursor that is no cursor of this
    API, or a cursor on a list of one page. Release 4 (lane SV; CONTRACT J7): ``state`` (one of customer.FILTER_STATES)
    and ``sort`` (one of customer.LIST_SORTS) are the documents list's alone - an unknown or empty one, or either on
    another list, answers LIST_UNKNOWN - and a sorted list's cursor is one its sort writes
    (customer.read_sorted_cursor's form: the row it names is read by the view, sorted_position)."""
    names, cursors = request.GET.getlist('list'), request.GET.getlist('before')
    states, sorts = request.GET.getlist('state'), request.GET.getlist('sort')
    if len(names) > 1 or (names and names[0] not in customer.LIST_NAMES):
        raise ApiError(400, LIST_UNKNOWN)
    which = names[0] if names else customer.LIST_DOCUMENTS
    if (len(states) > 1 or len(sorts) > 1 or ((states or sorts) and which != customer.LIST_DOCUMENTS)
            or (states and states[0] not in customer.FILTER_STATES) or (sorts and sorts[0] not in customer.LIST_SORTS)):
        raise ApiError(400, LIST_UNKNOWN)
    state, sort = (states[0] if states else None), (sorts[0] if sorts else None)
    if not cursors:
        return which, None, state, sort
    if len(cursors) > 1 or which in customer.LISTS_OF_ONE_PAGE:
        raise ApiError(400, LIST_CURSOR_UNREADABLE)
    if (sort or customer.DEFAULT_SORT) == customer.DEFAULT_SORT:
        readable = _cursor_read(cursors[0]) is not None
    else:
        readable = customer.read_sorted_cursor(sort, cursors[0]) is not None
    if not readable:
        raise ApiError(400, LIST_CURSOR_UNREADABLE)
    return which, cursors[0], state, sort


def _later_page_counted(request, membership):
    """A later page or a search counts one hit of list.member (settings.LIST_PAGES_LIMIT_PER_MEMBER); over it, 429
    rate_limited and, at the window's first refusal, one SecurityEvent list.rate_limited - nothing read or recorded."""
    _limited(request, LIST_MEMBER_SCOPE, request.user.pk, settings.LIST_PAGES_LIMIT_PER_MEMBER,
             workspace_id=membership.workspace_id)


def _page_in_practice(page, membership) -> dict:
    """A list or search page naming the practice it was read in (integrated refutation round 1, exact-0): the caller's
    active practice is read on every request, so after the member's access changes a later page or a search may be
    another practice's; the page keeps its first page's practice and draws none of another's (app.js). The membership is
    already read: no statement."""
    return {**page, 'workspace': str(membership.workspace_id)}


@api_view
@read_audit.phi_read(read_audit.MEMBER_LIST)
def encounters(request):
    """GET one page of a list; POST an upload (multipart: file or text, title, service_date, insurance,
    synthetic_attestation, client_key) -> 201 {id}, its coding round 1 queued in the same transaction
    (intake.create_encounter). The bulk upload (studio.bulk) posts each file here with ``batch`` (its batch's id) and
    no service_date: every rule below is the same, and its date is read before its round 1 is made. A page is
    recorded as member.list before it is served (release 2, R2-21): the practice, the documents of that page in the
    order shown, their number, when it was read, and the list and cursor it was asked with - so the record says
    exactly which rows were shown, whatever the page.

    A batch file (the lead's ruling D555, and the owner's default of 2026-12-03) is bound to the practice its batch was
    started in - ``workspace``, which the page sends with every file: the member's active membership of it, or 403, never
    the practice active now (X1) - and has its own limits in place of the member's upload limit (the owner's D636): one
    batch at a time a person until it finishes (any file of a batch while another batch of the person's is still read or
    coded: 409, details.bulk batch_running with that batch - read by intake under the person's account lock, after a
    repeat of this attempt and a file the batch already holds are answered: REFUTE-11's R11S-4) and at most
    settings.BULK_FILES_PER_BATCH files a batch (409, details.bulk batch_full). A file the batch already holds (the same
    bytes, X3) answers 200 {"id", "already_uploaded": true}: its document, nothing made, held, coded or charged again."""
    membership = active_membership(request.user)
    if request.method == 'GET':
        which, before, state, sort = _list_asked(request)
        position = None
        if before is not None and sort in customer.SORT_LOOKED_UP:  # release 4 (lane SV): the cursor's row, read first
            position = customer.sorted_position(membership, sort, before)
            if position is None:
                raise ApiError(400, LIST_CURSOR_UNREADABLE)
        if before is not None:
            _later_page_counted(request, membership)
        as_of = timezone.now()
        # release 4 (lane SV; CONTRACT J7): the finished list's bound - and the addenda's, a sign-in some days old
        by = as_of - timedelta(days=customer.ADDENDA_DAYS) if which == customer.LIST_ADDENDA else None
        since = (customer.previous_sign_in(request.user, request_meta.sign_in_ref(request), by)
                 if which in customer.LISTS_SINCE else None)
        page = customer.list_page(membership, which, before, since=since, now=as_of, state=state,
                                  sort=sort or customer.DEFAULT_SORT, position=position)
        shown = [row['id'] for row in page['encounters']]
        filters = {'list': which, 'before': before}
        if state is not None:  # release 4 (lane SV): the filter and the sort asked, as fixed words; none as release 3
            filters['state'] = state
        if sort is not None:
            filters['sort'] = sort
        _recorded(request, read_audit.MEMBER_LIST, workspace_id=membership.workspace_id, encounter_ids=shown,
                  count=len(shown), as_of=as_of, filters=filters)
        return JsonResponse(_page_in_practice(page, membership))
    if request.method != 'POST':
        raise ApiError(405, 'Method not allowed.')
    batch = None
    if request.POST.get('batch') not in (None, ''):  # the bulk upload (studio.bulk)
        batch = bulk.batch_id(request.POST.get('batch'))
        if batch is None:
            raise ApiError(400, BATCH_FORM)
        membership = _batch_membership(request.user, request.POST.get('workspace'), batch)
        # every file of a batch its person sends is noted before anything of it is read, stored or not: the hold's
        # release waits for a batch that may still be sent though nothing of it is stored (REFUTE-13's R13S-1)
        bulk.note_sent(request.user, membership.workspace, batch)
    _require_reviewer(membership)
    again = batch is not None and request.POST.get('again') == 'yes'  # a file the practice holds, sent again (MONEY-1)
    if request.POST.get('synthetic_attestation') not in ('yes', 'true', 'on'):
        raise ApiError(400, 'Confirm that the document is synthetic and contains no real patient information.')
    upload = request.FILES.get('file')
    text = _storable(request.POST.get('text', ''), 'The pasted text')
    if bool(upload) == bool(text.strip()):
        raise ApiError(400, 'Provide either a file or pasted text.')
    service_date = _service_date(request.POST.get('service_date'))
    insurance = _insurance(request.POST.get('insurance'))
    if batch is not None:
        if service_date:
            raise ApiError(400, BATCH_DATE)
        # (one batch at a time a person until it finishes - the owner's D636 - is read by intake alone, under the person's
        # account lock, after a repeat of this attempt and a file the batch already holds are answered: REFUTE-11's R11S-4)
    else:
        _limited(request, UPLOAD_MEMBER_SCOPE, request.user.pk, settings.UPLOAD_LIMIT_PER_MEMBER,
                 workspace_id=membership.workspace_id)  # C5: before the file is read, stored or queued
    if upload is not None:
        if upload.size > settings.MAX_UPLOAD_BYTES:
            raise ApiError(400, f'The file is larger than {settings.MAX_UPLOAD_BYTES // (1024 * 1024)} MB.')
        data = upload.read(settings.MAX_UPLOAD_BYTES + 1)
        filename = UNSTORABLE.sub('', upload.name)
        fallback_title = filename.rsplit('.', 1)[0][:160] or 'Uploaded document'
    else:
        data, filename = None, ''
        fallback_title = 'Pasted note'
        try:  # and its moment, in the practice's time zone or not at all (DA-27)
            fallback_title += f' {printzone.stamp(timezone.now(), zones.name_of(membership.workspace))}'
        except printzone.ZoneUnavailable:
            pass
    title = _clean_title(request.POST.get('title'), fallback_title)
    client_key = _client_key(request.POST.get('client_key'))
    pasted = '' if upload is not None else text
    try:
        encounter = intake.find_upload(user=request.user, workspace=membership.workspace, client_key=client_key,
                                       data=data, text=pasted)
        if encounter is None:
            encounter = intake.create_encounter(
                membership=membership, user=request.user, title=title, service_date=service_date,
                insurance=insurance, data=data, filename=filename, text=pasted, client_key=client_key, batch=batch,
                again=again)
    except intake.DuplicateUpload as exc:
        encounter = exc.encounter
    except intake.BatchDuplicate as exc:  # X3: the batch already holds these bytes - its document, nothing made again
        return JsonResponse({'id': str(exc.encounter.pk), 'already_uploaded': True}, status=200)
    except intake.EarlierDuplicate as exc:  # REFUTE-3's MONEY-1: the practice holds these bytes - its document named
        raise ApiError(409, bulk.UPLOADED_EARLIER_TEXT, bulk=bulk.UPLOADED_EARLIER, document=str(exc.encounter.pk))
    except intake.BatchPerson:  # another person's first file of this batch came first (REFUTE-3's R3-ACCESS-6)
        raise ApiError(409, bulk.BATCH_PERSON_TEXT, bulk=bulk.BATCH_PERSON)
    except intake.BatchFull:
        raise ApiError(409, bulk.BATCH_FULL_TEXT.format(limit=settings.BULK_FILES_PER_BATCH), bulk=bulk.BATCH_FULL)
    except intake.BatchStopped:  # the person stopped this batch (another tab, say): its page stops on it (R6-MONEY-1)
        raise ApiError(409, bulk.BATCH_STOPPED_TEXT, bulk=bulk.BATCH_STOPPED)
    except intake.AccessEnded as exc:
        raise ApiError(403, REVIEWER_ONLY if exc.role else bulk.BATCH_ACCESS_TEXT)
    except intake.BatchRunning as exc:  # one batch at a time, read again under the account's lock (REFUTE-2's K1)
        raise ApiError(409, bulk.running_text(exc.running), bulk=bulk.BATCH_RUNNING, **bulk.running_details(exc.running))
    except intake.UploadKeyRefused as exc:
        raise ApiError(409, str(exc))
    except intake.PracticeClosed as exc:  # a batch's page stops on it (REFUTE-2's L1); one file's answer as before
        raise ApiError(400, ' '.join(exc.messages), **({'bulk': bulk.BATCH_CLOSED} if batch is not None else {}))
    except ValidationError as exc:  # intake's and storage's own sentences about the file
        raise ApiError(400, ' '.join(exc.messages))
    return JsonResponse({'id': str(encounter.pk)}, status=201)


# the bulk upload's own sentences (studio.bulk): a batch is named by the UUID the page made for it, and its files carry
# no date of service - each one's is read from the note before it is coded
BATCH_FORM = 'The batch must be named by a UUID.'
BATCH_DATE = 'A file of a batch carries no date of service: it is read from the note.'


def _batch_membership(user, value, batch):
    """The member's active membership of the practice a batch file names (``value``: the practice the page started the
    batch in) - never another practice's, whichever is active now (the lead's ruling D555, X1): 400 when it names none,
    403 when the member has no active membership of it (their access there ended mid-batch) or cannot upload there -
    read before anything of the batch is (REFUTE-3's R3-ACCESS-5: a viewer was told another practice's batch apart from
    a new one) - 409 when the batch holds a document of theirs in another practice, or another person's document in this
    one (REFUTE-2's P-PERSON: a colleague signing in on the same browser while a batch runs never has its files put under
    their name). Another practice's documents are never read: a batch id used there tells this caller nothing."""
    practice = bulk.practice_id(value)
    if practice is None:
        raise ApiError(400, bulk.BATCH_PRACTICE_TEXT)
    membership = (models.Membership.objects.select_related('workspace', 'workspace__category')
                  .filter(user=user, workspace_id=practice, active=True).first())
    if membership is None:
        raise ApiError(403, bulk.BATCH_ACCESS_TEXT)
    _require_reviewer(membership)
    if bulk.batch_elsewhere(batch, practice, user):
        raise ApiError(409, bulk.BATCH_OTHER_PRACTICE_TEXT)
    if bulk.batch_other_person(batch, user, practice):  # REFUTE-2's P-PERSON: one batch, one person
        raise ApiError(409, bulk.BATCH_PERSON_TEXT, bulk=bulk.BATCH_PERSON)
    return membership


# --- the search (release 2, R2-20 and R2-21) --------------------------------------------------------------------------
# POST /api/encounters/search {"text": the words, "before": a cursor or null} answers one page of the practice's
# documents whose row holds the words (customer.search_page), in the list's shape with total null. It is a POST, so the
# words - possibly a name - never sit in an address, a query string or an access log; the middleware enforces CSRF and
# the request's body limit. Text that is not text, or blank once trimmed as the page trims, is answered 400; text longer
# than customer.SEARCH_MAX_CHARS characters, not counting the combining dot above (U+0307; customer.search_length), or
# holding a character PostgreSQL text cannot hold (UNSTORABLE), is an empty page, recorded with count 0. Every search
# first counts toward the member's limit (list.member), then is recorded as a member.list row naming the documents
# found, with the filters {"list": "search", "before": cursor} - never the words.

SEARCH_TEXT_REQUIRED = 'Type the words to search for.'


@require_POST
@api_view
@read_audit.phi_read(read_audit.MEMBER_LIST)
def search_encounters(request):
    """One page of a search (see above), recorded before it is served."""
    membership = active_membership(request.user)
    data = _payload(request)
    text, before = data.get('text'), data.get('before')
    words = customer.search_words(text) if isinstance(text, str) else ''
    if not words:
        raise ApiError(400, SEARCH_TEXT_REQUIRED)
    if before is not None and (not isinstance(before, str) or _cursor_read(before) is None):
        raise ApiError(400, LIST_CURSOR_UNREADABLE)
    _later_page_counted(request, membership)
    as_of = timezone.now()
    if customer.search_length(words) > customer.SEARCH_MAX_CHARS or UNSTORABLE.search(words):
        page = {'encounters': [], 'next': None, 'total': None}  # no row's text holds such words, lower-cased or not
    else:
        page = customer.search_page(membership, words, before)
    shown = [row['id'] for row in page['encounters']]
    _recorded(request, read_audit.MEMBER_LIST, workspace_id=membership.workspace_id, encounter_ids=shown,
              count=len(shown), as_of=as_of, filters={'list': 'search', 'before': before})
    return JsonResponse(_page_in_practice(page, membership))


@require_GET
@api_view
@read_audit.phi_read(read_audit.MEMBER_DETAIL)
def encounter_detail(request, encounter_id):
    """The document as the page shows it, recorded as member.detail on every call - except the page's poll while coding
    runs (X-CPT-Poll: 1), which writes at most one row per sign-in and document a minute (read_audit.detail_seen_recently;
    TEC-9 (4)). Who opens it is the request's user, already read by the sign-in: the actions offered need it (an agent
    is never offered an approval the decision refuses, release 3's decisions-6 U-FIX) and read no statement for it.
    Where the coding asks a question about a dictated note, the note's own doctor is told of the note (own_note), while
    they may dictate: an answer can go into the record too, by an addendum, which is theirs alone to make."""
    encounter, membership = _scoped(request, encounter_id, read_audit.MEMBER_DETAIL)
    if not (request_meta.is_poll(request) and read_audit.detail_seen_recently(request, encounter.pk)):
        _recorded(request, read_audit.MEMBER_DETAIL, workspace_id=encounter.workspace_id, encounter_ids=[encounter.pk])
    shown = customer.encounter_json(encounter, membership, user=request.user)
    # a single upload's date settles in the middle of a review: where it came from is told with the result, so that no
    # line comes in above the running card while its Stop is being pressed (a corrected date's own line needs it always)
    if shown['progress']['busy'] and not shown['service_date_corrected'] and not bulk.is_bulk(encounter):
        shown['date_read'] = None
    document = shown['document']
    if shown['questions'] and (document['kind'], document['name']) == (models.SourceRevision.PASTE, customer.DICTATED):
        note = customer.signed_note(encounter).dictation
        if (note.author_id, note.adds_to_id) == (request.user.pk, None) and dictation_access.on_for(membership):
            document['own_note'] = str(note.pk)
    return JsonResponse(shown)


# release 3 (R3-14; ruling D-X-64): api._service_date reads an empty value as no date, which a correction may not be
CORRECTED_DATE_FORM = 'Service date must be a date in YYYY-MM-DD form.'  # the upload's own sentence (_service_date)


@require_POST
@api_view
def answers(request, encounter_id):
    """{answers: [{question_id, text}]} -> 201 {round}: the answers stored and the next round queued with every answer so
    far in its context (decisions.record_answers).

    Release 3 (FEATURES-SPEC R3-14): beside answers - each of which may name chosen_from, the found answer whose passage
    the member chose in a conflict - a send may carry found [{found_answer, use}], changes [{found_answer, text}] and
    service_date, the corrected date of service ("YYYY-MM-DD", validated as at upload; an empty one refused, D-X-64).
    A send with none of them is release 2's, answered exactly as release 2 answers it; any other is
    decisions.record_changes', whose refusals (404 for another encounter's found answer, 403, 400, 409) are its own."""
    data = _payload(request)
    encounter, membership = scoped_encounter(request.user, encounter_id)
    _require_reviewer(membership)
    # Release 4 (lane S0's hook): each send starts the document's next round - after a failed or stopped round a date
    # correction or a change does too, the same restart as a Retry - so each runs inside billing.restart_guard, the one
    # hook every restart passes (nothing while billing is off). The body is read first: a send this API refuses for its
    # shape is answered 400 without the guard.
    if not decisions.release_3_send(data):
        items = decisions.answer_items(data.get('answers'))
        with billing.restart_guard(encounter):
            round_ = decisions.record_answers(encounter, request.user, items)
        return JsonResponse({'round': customer.round_json(round_)}, status=201)
    corrected = ''
    if data.get('service_date') is not None:
        corrected = _service_date(data['service_date'])
        if not corrected:
            raise ApiError(400, CORRECTED_DATE_FORM)
    send = decisions.change_send(data, corrected)
    with billing.restart_guard(encounter):
        round_ = decisions.record_changes(encounter, request.user, send)
    return JsonResponse({'round': customer.round_json(round_)}, status=201)


@require_POST
@api_view
def decide(request, encounter_id):
    """{round: the round number the page shows, line: "L2", code: "20610", action: approve|reject|revoke,
    acknowledgement, note, decision: for an undo, the id of the decision it undoes} -> 201 {id, line, code, action, by,
    at, note} (decisions.record: 409 when the round is not the latest done one, the line is not in it with that code, or
    an undo names a decision that is not the line's current one). The model-words item (the owner's rule of 2026-12-19):
    the code is named, and answered, as every surface shows it (customer.shown_code) - the line's stored code, read back
    from the code shown where the name filter rewrote it (customer.stored_code), is the one recorded."""
    data = _payload(request)
    encounter, membership = scoped_encounter(request.user, encounter_id)
    _require_reviewer(membership)
    named = {'round_number': data.get('round'), 'line': data.get('line'), 'action': data.get('action'),
             'acknowledgement': data.get('acknowledgement'), 'note': data.get('note'), 'decision': data.get('decision')}
    try:
        decision = decisions.record(encounter, request.user, membership, code=data.get('code'), **named)
    except decisions.Refused as refused:
        # the model-words item: a page names a line by the code it shows, so a code the name filter rewrote is read back
        # as that line's stored code (customer.stored_code) and the decision recorded under it; anything else refused
        stored = (customer.stored_code(encounter, data.get('round'), data.get('line'), data.get('code'))
                  if refused.message == decisions.NOT_IN_ROUND else None)
        if stored is None:
            raise
        decision = decisions.record(encounter, request.user, membership, code=stored, **named)
    return JsonResponse({'line': decision.line, 'code': customer.shown_code(decision.code),
                         **customer.decision_json(decision)}, status=201)


@require_POST
@api_view
def stop(request, encounter_id):
    encounter, membership = scoped_encounter(request.user, encounter_id)
    _require_reviewer(membership)
    # the one Stop (D612's third principle: every door, one function, one set of sentences), decided under the
    # document's lock - a held document included (REFUTE-4's R4-MONEY-1, REFUTE-5's R5-READS-2 and R5-MONEY-2)
    result = bulk.stop_document(encounter, request.user)
    if result['outcome'] == 'refused':
        raise ApiError(409, result['error'])
    return JsonResponse({'stopped': result['jobs'], 'outcome': result['outcome'],
                         **({'note': result['note']} if 'note' in result else {})})


@require_POST
@api_view
def resume(request, encounter_id):
    encounter, membership = scoped_encounter(request.user, encounter_id)
    _require_reviewer(membership)
    with billing.restart_guard(encounter):  # release 4 (lane S0's hook): nothing while billing is off
        job = jobs.resume(encounter, request.user)
    if job is None:
        raise ApiError(409, 'There is no stopped coding review to resume.')
    return JsonResponse({'resumed': True}, status=201)


@require_POST
@api_view
def retry(request, encounter_id):
    """A new round of the current revision (trigger retry): for a failed latest round, or for an earlier review (an
    encounter with no round) - decisions.retry. Never for a bulk upload with no round (studio.bulk): its round 1
    waits for its date of service, or it was left out - refused 409 with its own sentence, before the guard.
    decisions.retry would read such a document as an earlier review, so the refusal is here, read from the row
    already loaded (decisions.py, a pinned file of the coding path, is unchanged)."""
    encounter, membership = scoped_encounter(request.user, encounter_id)
    _require_reviewer(membership)
    waiting = bulk.pending_state(encounter)
    if waiting is not None and not models.CodingRound.objects.filter(encounter_id=encounter.pk).exists():
        # a closed practice's own sentence there (R18S-1); to an automated account, said of whoever does it (R19S-2)
        raise ApiError(409, bulk.retry_refused(encounter, waiting,
                                               agent=getattr(request.user, 'actor_kind', None) == models.User.AGENT))
    with billing.restart_guard(encounter):  # release 4 (lane S0's hook): nothing while billing is off
        round_ = decisions.retry(encounter, request.user)
    return JsonResponse({'round': customer.round_json(round_)}, status=201)


@require_POST
@api_view
def addenda(request, encounter_id):
    """{round: the round number the page shows, addenda: the ids of the signed addenda it says the codes were made
    without} -> 201 {round}: the note is coded again with every addendum signed to it, a new round of the document
    (dictation.handoff.code_with_addenda, which refuses it; ruling DA-18)."""
    data = _payload(request)
    encounter, membership = scoped_encounter(request.user, encounter_id)
    _require_reviewer(membership)
    with billing.restart_guard(encounter):  # release 4 (lane S0's hook): nothing while billing is off
        round_ = handoff.code_with_addenda(encounter, request.user, data.get('round'), data.get('addenda'))
    return JsonResponse({'round': customer.round_json(round_)}, status=201)


@require_POST
@api_view
def not_coded(request, encounter_id):
    """D572: "Don't code it" for a document the specialty check stopped (studio.specialty.leave): final and never
    charged - it moves no money, so it needs no billing guard. A member who may review asks; leave refuses anyone but a
    person at the practice (an automated agent included), a document not waiting for the choice, a busy one and a
    destroyed one (409, jobs' sentences). It answers the new state and reads no document."""
    encounter, membership = scoped_encounter(request.user, encounter_id)
    _require_reviewer(membership)
    return JsonResponse({'state': specialty.leave(encounter, request.user)})


@require_POST
@api_view
def create_report(request, encounter_id):
    """{kind: draft|approved, fmt: pdf|xlsx, round: the round number the page shows} -> 201 the export as the page lists
    it, or 200 the stored copy when that report is still current (exports.create, release 1 C5: 400 for any pair but a
    draft or approved PDF and the approved Excel file, exports.makes, D437; 409 when that round is not the latest; 503
    when the file cannot be made, nothing stored). Any member may (owner decision D8: viewers keep making reports),
    within the member's and the practice's limits (429), which count each request that sets out to make a report - one
    that then cannot be made (D-X-28), and one answered with the copy another request made while it waited for the
    document's lock (exports.create), included - and never one answered from a copy current at its first look (lead
    ruling 2026-11-24)."""
    data = _payload(request)
    encounter, _ = scoped_encounter(request.user, encounter_id)
    kind, fmt, round_number = data.get('kind'), data.get('fmt'), data.get('round')
    if not exports.makes(kind, fmt):  # the one pair rule, so a draft spreadsheet is a 400, never create's ValueError
        raise ApiError(400, exports.FORMAT_REQUIRED)
    if type(round_number) is not int or round_number < 1:
        raise ApiError(400, exports.ROUND_REQUIRED)

    def charge():
        """A request about to make a report counts toward the member's and the practice's limits; one answered from a
        copy current at its first look never does (exports.create calls this only once that look found none)."""
        _limited(request, EXPORT_MEMBER_SCOPE, request.user.pk, settings.EXPORT_LIMIT_PER_MEMBER,
                 workspace_id=encounter.workspace_id)
        _limited(request, EXPORT_WORKSPACE_SCOPE, encounter.workspace_id, settings.EXPORT_LIMIT_PER_WORKSPACE,
                 workspace_id=encounter.workspace_id)
    try:
        export = exports.create(encounter, request.user, kind, fmt, round_number=round_number, charge=charge)
    except exports.NotReady as exc:
        raise ApiError(409, exc.message, blockers=exc.blockers)
    except exports.NotMade as exc:
        raise ApiError(503, exc.message)
    return JsonResponse(customer.report_json(export, export.round_id), status=200 if export.reused else 201)


@require_GET
@api_view(contract=False)
@read_audit.phi_read(read_audit.MEMBER_REPORT_DOWNLOAD)
def download_report(request, report_id):
    """A stored export of the caller's workspace, exactly as it was made (exports.download; no hash header), recorded as
    member.report_download (the report and its document); anything else answers 404 - another practice's report with a
    refused row. One that is not the file that was made any more, or whose key cannot be had, answers as a stored file
    does then: 409, and nothing recorded."""
    try:
        export = models.ExportArtifact.objects.select_related('encounter').get(pk=report_id)
    except (models.ExportArtifact.DoesNotExist, ValueError, ValidationError):
        raise Http404()
    workspace_id = export.encounter.workspace_id
    try:
        active_membership(request.user, workspace_id)
    except Http404:
        _refused_read(request, read_audit.MEMBER_REPORT_DOWNLOAD, workspace_id=workspace_id,
                      encounter_ids=[export.encounter_id], export_id=export.pk)
        raise
    try:
        content, content_type, filename = exports.download(export)
    except (OriginalCorrupted, OSError) as unread:
        raise ApiError(409, storage_text(unread))
    _recorded(request, read_audit.MEMBER_REPORT_DOWNLOAD, workspace_id=workspace_id, encounter_ids=[export.encounter_id],
              export_id=export.pk)
    response = HttpResponse(content, content_type=content_type)
    response['Content-Disposition'] = f'attachment; filename="{customer.safe_name(filename, "export")}"'
    return response


# --- the in-page view's validator (release 2, R2-15; D-R2-6, D-R2-7) ---------------------------------------------------
# A PDF view of a stored file carries ETag "<tag>": a UUID-shaped value derived with the site's key from the sign-in
# reference, the document and the stored file's recorded sha256 - so it names no hash, is bound to the sign-in, and is
# made without reading the file. A re-open that names it in If-None-Match (the page sends it only for a view it holds in
# its memory) writes its member.inline row first, with the filters {"shown_from": "page_memory"}, and is answered 304
# with no body and no stored file read; a row that cannot be written answers 503 and nothing else. Anything else - another
# tag, '*', another sign-in, a text or a paste (never tagged), a stored file whose recorded hash changed - is a 200 with
# the bytes, recorded as today. Both stay no-store (access.SecurityHeadersMiddleware): nothing is kept by a proxy.

SHOWN_FROM_PAGE_MEMORY = {'shown_from': 'page_memory'}  # a 304's record: the page drew its own copy
# A Word document's converted view names, on its 200 and its 304 alike, the stored conversion it serves at that read
# (customer.view_conversion_of, the detail's document.view_conversion): the page draws the bytes it holds only when they
# are the conversion the detail it shows names - the click's early view is read before that detail, and a later round
# may store another conversion between the two (integrated refutation round 2, I2-1, viewer-0).
VIEW_CONVERSION_HEADER = 'X-CPT-View-Conversion'


def view_tag(request, encounter, shown):
    """The ETag value of ``shown`` (customer.view_source) for this request's sign-in, or None: only a PDF view of a stored
    file, in a session that carries a sign-in reference, is tagged."""
    sign_in = request_meta.sign_in_ref(request)
    stored = shown.stored
    if stored is None or shown.content_type != customer.PDF or sign_in is None or not getattr(stored, 'sha256', None):
        return None
    return str(uuid.UUID(salted_hmac('studio.api.view_tag', f'{sign_in}:{encounter.pk}:{stored.sha256}',
                                     algorithm='sha256').hexdigest()[:32]))


def _held(request, tag) -> bool:
    """Whether the request's If-None-Match names ``tag``, in its strong or its weak form ('*' never does)."""
    header = request.META.get('HTTP_IF_NONE_MATCH', '')
    return bool(header) and any(item != '*' and item.removeprefix('W/') == f'"{tag}"' for item in parse_etags(header))


@require_GET
@api_view(contract=False)
@read_audit.phi_read(read_audit.MEMBER_DOWNLOAD)  # and member.inline, for view=1
def original(request, encounter_id):
    """The upload as a download (customer.download_content, release 1 C6: a Word document's is the PDF its coding review
    read; the Word file itself only with format=original, which the page asks for after its warning, and the only one
    a Word document with no PDF yet has; a dictated note's is its signed PDF, with format=original its signed Word
    file), recorded as member.download with the format it served; with view=1, what the
    in-page viewer shows (customer.view_source: the PDF or text, the pasted text, a Word document's converted PDF),
    inline and framable by CPT Studio's own page only, recorded as member.inline - or, for a PDF view the page holds
    (its ETag in If-None-Match; release 2, R2-15), a 304 recorded as shown from the page's memory. Each row is written
    before anything is sent."""
    inline = request.GET.get('view') == '1'
    view = read_audit.MEMBER_INLINE if inline else read_audit.MEMBER_DOWNLOAD
    encounter, _ = _scoped(request, encounter_id, view)
    record = {'workspace_id': encounter.workspace_id, 'encounter_ids': [encounter.pk]}
    try:
        if inline:
            shown = customer.view_source(encounter)
            if shown is None:
                raise Http404()
            tag = view_tag(request, encounter, shown)
            if tag is not None and _held(request, tag):
                _recorded(request, view, filters=SHOWN_FROM_PAGE_MEMORY, **record)
                held = HttpResponseNotModified()
                held['ETag'] = f'"{tag}"'
                if shown.conversion:
                    held[VIEW_CONVERSION_HEADER] = shown.conversion
                return held
            data = customer.view_bytes(encounter, shown)
            _recorded(request, view, **record)
            response = HttpResponse(data, content_type=shown.content_type)
            response['Content-Disposition'] = f'inline; filename="{shown.filename}"'
            response['X-Frame-Options'] = 'SAMEORIGIN'
            response['Content-Security-Policy'] = VIEW_CSP
            if tag is not None:
                response['ETag'] = f'"{tag}"'
            if shown.conversion:
                response[VIEW_CONVERSION_HEADER] = shown.conversion
            return response
        try:
            found = customer.download_content(encounter, original=request.GET.get('format') == customer.ORIGINAL)
        except customer.OriginalOnly:
            raise ApiError(409, customer.ORIGINAL_ONLY, original_url=f'/api/encounters/{encounter.pk}/original'
                                                                     f'?format={customer.ORIGINAL}')
        if found is None:
            raise Http404()
    except (OriginalCorrupted, OSError) as unread:
        raise ApiError(409, storage_text(unread))
    _recorded(request, view, filters={'format': found.fmt}, **record)
    response = HttpResponse(found.data, content_type=found.content_type)
    response['Content-Disposition'] = f'attachment; filename="{found.filename}"'
    return response  # no hash header for a customer (the operator's download carries it)


# --- the team (release 1, C4; owner decision D15) --------------------------------------------------------------------

def _owner(request):
    """The caller's active membership when it is an owner's; ApiError 403 OWNERS_ONLY otherwise."""
    membership = active_membership(request.user)
    if membership.role != models.Membership.OWNER or not membership.active:
        raise ApiError(403, OWNERS_ONLY)
    return membership


@require_GET
@api_view
def members(request):
    """GET api/members -> {members: [member]} (customer.members_json), for an owner of the practice."""
    membership = _owner(request)
    return JsonResponse({'members': customer.members_json(membership)})


@require_POST
@api_view
def member_access(request, user_id):
    """POST api/members/<user>/access {active: false|true} -> {member}: that person's access to this practice
    (Membership.active, never the account's is_active), for an owner; refused for the owner's own membership and for
    the practice's last active owner. A person left with no active membership is signed out everywhere. Each change
    writes an AuditEvent member.access_off or member.access_on naming the owner, which the practice's activity shows;
    the person loses the practice at their next request (access.active_membership is read on every one)."""
    data = _payload(request)
    active = data.get('active')
    if not isinstance(active, bool):
        raise ApiError(400, ACTIVE_REQUIRED)
    membership = _owner(request)
    target = _set_member_access(membership, user_id, active, request.user)
    return JsonResponse({'member': customer.member_json(
        target, customer.last_sign_ins([target.user.username]).get(target.user.username))})


def _set_member_access(owner_membership, user_id, active, actor):
    """Set ``user_id``'s access to ``owner_membership``'s practice, decided under one lock on the practice's memberships
    (every one, in id order), so two owners turning each other off at once leave the practice an active owner: the one
    decided second finds the other already off and is refused as the last active owner. The membership changed (or
    found already so)."""
    try:
        with transaction.atomic():
            # the person's account row first, then the practice's memberships: every transaction that ends an account's
            # sessions meets the account before any other row (studio.session_store's lock order), as the console's acts
            # - which lock the person, then update a membership - do (repair round 2 of release 1, S2-3)
            session_store.lock_accounts([user_id])
            rows = list(models.Membership.objects.select_for_update(of=('self',)).select_related('user')
                        .filter(workspace_id=owner_membership.workspace_id).order_by('pk'))
            target = next((row for row in rows if str(row.user_id) == str(user_id)), None)
            if target is None:
                raise Http404()
            if target.pk == owner_membership.pk:
                raise ApiError(409, OWN_ACCESS)
            if (not active and target.role == models.Membership.OWNER and target.active
                    and not any(row.role == models.Membership.OWNER and row.active and row.pk != target.pk
                                for row in rows)):
                raise ApiError(409, LAST_OWNER)
            mine = next((row for row in rows if row.pk == owner_membership.pk), None)
            if mine is None or not mine.active or mine.role != models.Membership.OWNER:
                raise ApiError(403, OWNERS_ONLY)  # no longer an owner with access, by the time the lock was held
            if target.active == active:
                return target
            models.Membership.objects.filter(pk=target.pk).update(active=active)
            target.active = active
            values = {}
            if not active and not models.Membership.objects.filter(user_id=target.user_id, active=True).exists():
                values['sessions_ended'] = sessions.end_sessions(target.user)
            audit.record(owner_membership.workspace, f'member.access_{"on" if active else "off"}', actor=actor,
                         user=str(target.user_id), membership=str(target.pk), role=target.role, **values)
            return target
    except sessions.Refused:
        raise ApiError(409, NOT_SAVED)


@require_http_methods(['GET', 'POST'])
@api_view
def practice_time_zone(request):
    """GET api/practice-time-zone -> {time_zone, chosen, choices}, for an owner of the practice (DA-27): the name of the
    zone in force, whether the practice chose it or has the site's, and the zones on offer. POST {workspace: <the
    practice the page shows>, time_zone: <name>} sets it and answers the same: a person in two practices is in one at a
    time, and an open page can show the other."""
    membership = _owner(request)
    workspace = membership.workspace
    if request.method == 'POST':
        data = _payload(request)
        if data.get('workspace') != str(workspace.pk):
            raise ApiError(409, OTHER_PRACTICE)
        workspace = _set_time_zone(membership, data.get('time_zone'), request.user)
    return JsonResponse({'time_zone': zones.name_of(workspace), 'chosen': workspace.time_zone is not None,
                         'choices': [{'name': name, 'label': label} for name, label in zones.ZONES]})


def _set_time_zone(owner_membership, name, actor):
    """``owner_membership``'s practice, its time zone set to ``name`` (zones.change) under the practice's row lock. The
    owner is judged again under it, as _set_member_access judges its own, and is a person: no automated account sets a
    zone. A zone the practice has chosen already writes nothing."""
    with transaction.atomic():
        workspace = models.Workspace.objects.select_for_update(no_key=True).get(pk=owner_membership.workspace_id)
        if not models.Membership.objects.filter(pk=owner_membership.pk, active=True, role=models.Membership.OWNER,
                                                user__is_active=True, user__actor_kind=models.User.HUMAN).exists():
            raise ApiError(403, OWNERS_ONLY)
        chosen = workspace.time_zone
        try:
            before = zones.change(workspace, name)
        except zones.ChangeRefused as refused:
            raise ApiError(refused.status, refused.message) from None
        if name != chosen:
            audit.record(workspace, 'practice.time_zone', actor=actor, **{'from': before, 'to': name})
    return workspace
