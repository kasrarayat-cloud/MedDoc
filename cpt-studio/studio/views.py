"""Health, sign-in/out, the account page and the single-page shell.

The shell's Content-Security-Policy is the site's own (access.SecurityHeadersMiddleware) with frame-src 'self' named, so
the review page's viewer frames the in-page view of the original (GET /api/encounters/<id>/original?view=1, which only
CPT Studio's own pages may frame) and nothing else.

Release 1 (RELEASE-1-SPEC 4, B1 to B7):
- Both doors ask studio.throttle before any password is checked and record every attempt that reaches the check (B1):
  the doctors' door, login_view on cpt.quillmd.com, signs in an account with an active membership and nothing else -
  an account without one gets the wrong-password sentence and the outcome no_access (B3: no operator branch); the
  operator door, admin_login_view on admin.quillmd.com, calls no login() at all: a human operator's right password
  waits for the security key (studio.second_factor.begin, B2), every other account gets the same sentence as a wrong
  password. A staff-set password not replaced within STAFF_PASSWORD_UNUSED_SECONDS is refused at both doors exactly
  like a wrong password (B4). Every sign-in writes the session keys of studio.sessions (its user_logged_in receiver).
  The doctors' door's login() runs under the account's lock with its admission proved again there, and writes its
  session before its commit (_cpt_door_sign_in; repair round 3, locks-4): a sign-in racing an owner's access off is
  served wholly before it (and ended by it) or refused (no_access).
- /account/ (both hosts): a member changes their own password - the current one, the new one twice, the validators;
  this session stays, every other one ends (B4). An operator changes theirs at the admin host only, after the step-up.
  POST /logout/everywhere ends every session of the account, this one included.
- POST /session/activity: the page's activity ping (B5). The session policy has already counted it; it answers how
  long the session has before it idles out.
- /health/ answers a request that came through nginx (it carries X-Forwarded-For) with release_digest instead of the
  release, and the operator sign-in page shows no release (B7).
"""
import hashlib
import json
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import connection, transaction
from django.http import Http404, HttpResponse, HttpResponseNotAllowed, HttpResponseRedirect, JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views import defaults
from django.views.decorators.csrf import csrf_exempt, ensure_csrf_cookie, requires_csrf_token
from django.views.decorators.http import require_GET

from . import audit, customer, rate, request_meta, second_factor, security_events, sessions, specialty, throttle
from .access import SecurityHeadersMiddleware, active_membership
from .api import UNSTORABLE
from .models import LoginAttempt, User
from .operator import is_operator
# the client's address: moved to studio.request_meta (release 1, RELEASE-1-SPEC 3.3); the alias keeps every caller
from .request_meta import client_address as _client  # noqa: F401 (kept: tests pin views._client)


INDEX_CSP = SecurityHeadersMiddleware.CSP.replace("frame-ancestors 'none'", "frame-src 'self'; frame-ancestors 'none'")


def release_digest(release=None) -> str:
    """B7: what /health/ says of the build to a request that came through nginx - the first 16 hex characters of
    sha256(HEALTH_DIGEST_PREFIX + RELEASE_SHA) - so the installer can match its own revision and a visitor learns
    nothing it could look up."""
    text = settings.HEALTH_DIGEST_PREFIX + (settings.RELEASE_SHA if release is None else release)
    return hashlib.sha256(text.encode('utf-8')).hexdigest()[:16]


@require_GET
def health(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
            database = 'ok' if cursor.fetchone() == (1,) else 'error'
    except Exception:  # noqa: BLE001 — health reports, never raises
        database = 'error'
    status = 200 if database == 'ok' else 503
    body = {'status': 'ok' if status == 200 else 'degraded', 'service': 'cpt-studio', 'data_mode': 'synthetic-only'}
    if 'HTTP_X_FORWARDED_FOR' in request.META:  # nginx sets it on every request it proxies (B7)
        body['release_digest'] = release_digest()
    else:  # a probe of the web's own port: the installer's waits, the container's health check
        body['release'] = settings.RELEASE_SHA
    body['database'] = database
    return JsonResponse(body, status=status)


SIGN_IN_REFUSED = 'The username or password is not correct.'


def _signed_out_notice(request, idle_seconds):
    """The sentence a sign-in page shows when the session policy ended the session (B5, item 5), or ''."""
    reason = request.GET.get('reason') or getattr(request, 'cpt_signed_out', None)
    if reason == sessions.IDLE:
        minutes = max(1, idle_seconds // 60)
        return f'You were signed out after {minutes} minutes without activity.'
    if reason == sessions.EXPIRED:
        return 'Your session has ended. Sign in again.'
    if reason == 'key':
        return 'The security key could not be verified. Sign in again.'
    return ''


def _member_door(user):
    return user.memberships.filter(active=True).exists()


def _cpt_door_sign_in(request, user, door, next_url, since):
    """The cpt door's sign-in of ``user``, whom door.check admitted - its password checked (Argon2) and its attempt
    recorded signed_in, both before any lock: the redirect to ``next_url``, or None when it is refused. Its transaction
    takes the account's lock first (studio.session_store's lock order) and proves the admission again under it (repair
    round 3 of release 1, locks-4): sessions.act_still_stands - the account still active and, should the request's
    session name the account, that session still live - and an active membership (the admission's own line, which the
    verification tool's contract reads: ops/test_verify_login.py). An owner's access off, or the console's, served
    between the admission and the lock took the same lock to change it and ended the account's sessions, which this
    sign-in's was not yet among: the sign-in is then refused like an account with no access, and its attempt says so
    (_admission_withdrawn). Else login(), and the session with its link written before the commit
    (sessions.session_saved_before_commit), so an access off served after the sign-in ends it."""
    with second_factor.new_sign_in_only_if_kept(request):
        with transaction.atomic(), sessions.session_saved_before_commit(request):
            if not sessions.act_still_stands(request, user, User.objects.filter(pk=user.pk, is_active=True)):
                user = None
            if user is not None and user.memberships.filter(active=True).exists():
                login(request, user)
                if next_url.startswith('/dictation/'):  # a doctor's tab came from there; without Dictation it is no page
                    from dictation.access import gate_membership
                    next_url = next_url if gate_membership(request) else '/'
                return redirect(next_url)
            _admission_withdrawn(door, since)
    return None


def _admission_withdrawn(door, since):
    """The cpt door's attempt that door.check recorded signed_in at or after ``since``, once the sign-in is refused
    because its admission no longer held under the account's lock: it says no_access - what door.check records for the
    right password of an account the door does not admit, as it would have had the access off come first; neither
    counts toward a delay. One UPDATE of that row alone, found by the name's successful sign-ins of the last minute
    (the studio_login_name_signed_in index; the minute's margin is for a clock step) and its reference."""
    LoginAttempt.objects.filter(
        username=door.username, succeeded=True, created_at__gte=since - timedelta(minutes=1),
        sign_in_ref=door.sign_in_ref, outcome=LoginAttempt.SIGNED_IN).update(outcome=LoginAttempt.NO_ACCESS,
                                                                            succeeded=False)


@ensure_csrf_cookie
def login_view(request):
    if request.method not in ('GET', 'POST'):
        return HttpResponseNotAllowed(['GET', 'POST'])
    next_url = request.POST.get('next') or request.GET.get('next') or '/'
    if not url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()},
                                           require_https=request.is_secure()):
        next_url = '/'
    error = ''
    if request.method == 'POST':
        submitted = request.POST.get('username', '').strip()[:150]
        # A name the database cannot store (NUL, lone surrogate) matches no account; it is
        # still counted, under a storable form, so the throttle sees every attempt.
        username = UNSTORABLE.sub('�', submitted)
        password = request.POST.get('password', '')
        door = throttle.Door(request, request_meta.CPT, username)
        error = door.refusal()  # B1: before any password is checked
        if not error:
            since = timezone.now()  # before the attempt is recorded (_admission_withdrawn finds it from here)
            user = door.check(authenticate(request, username=username, password=password) if username == submitted
                              else None, allowed=_member_door)
            sessions.prepare_sign_in(request, door=request_meta.CPT, sign_in_ref=door.sign_in_ref)
            signed_in = None if user is None else _cpt_door_sign_in(request, user, door, next_url, since)
            if signed_in is not None:
                return signed_in
            # B3: an account with no active membership - a platform operator's included - is refused as a wrong
            # password (recorded no_access); the console is the admin host's alone
            error = SIGN_IN_REFUSED
    context = {'error': error, 'next': next_url,
               'notice': '' if error else _signed_out_notice(request, settings.SESSION_IDLE_MEMBER_SECONDS),
               'username': UNSTORABLE.sub('�', request.POST.get('username', ''))[:150] if error else ''}
    return render(request, 'studio/login.html', context, status=200 if not error else 400)


def logout_view(request):
    if request.method != 'POST':
        return HttpResponseNotAllowed(['POST'])
    logout(request)
    return redirect('/login/')


@ensure_csrf_cookie
@login_required
def index(request):
    # B3: no redirect to the console - an account without an active workspace gets the 404 active_membership gives
    membership = active_membership(request.user)
    # the workspace's specialty, a label the page shows (owner direction 2026-11-22, D390); nothing codes from it - D572:
    # every specialty the practice codes, joined ("A and B"), exactly its one name for a practice of one
    # the page's own timer, armed at load from the session's limits and its tag (studio.sessions.page_config)
    # release 2 (R2-17, D-R2-8): GET /api/session's payload, from the same function, carried in <body data-session-json>
    # (autoescaped), so the page routes at once with no session request; it names no document, so nothing is recorded
    # Dictation Studio's sidebar link (DS-28): shown only when the gate would admit this member (dictation.access.on_for),
    # imported here so nothing of Dictation's is loaded before a doctor's page asks; and the link to what its doctors
    # signed that no coded document holds (D452), where the practice has any
    from dictation.access import on_for as dictation_on_for
    from dictation.practice import documents as signed_documents
    response = render(request, 'studio/index.html', {'release': settings.RELEASE_SHA,
                                                     'specialty': specialty.label(membership.workspace),
                                                     'session_json': json.dumps(customer.session_json(request.user,
                                                                                                      membership)),
                                                     'dictation': dictation_on_for(membership),
                                                     'signed_documents': signed_documents(membership.workspace).exists(),
                                                     **getattr(request, 'cpt_page', {})})
    response.headers['Content-Security-Policy'] = INDEX_CSP
    return response


# The admin host (admin.quillmd.com; owner direction 2026-11-23, DECISIONS D396; cptstudio.urls_admin).
ADMIN_SIGN_IN_REFUSED = 'The username or password is not correct, or the account is not a platform operator.'


@csrf_exempt  # it reads no body and writes nothing: every method gets the redirect (refutation h1, gate-1)
def admin_home(request):
    """admin.quillmd.com/: an operator signed in with the second factor goes to the console, anyone else to the operator
    sign-in - every method alike, so a monitor's HEAD gets the same 302 as a browser's GET (an unsafe request from
    another origin is refused first by studio.hosts.foreign_origin)."""
    return redirect('/ops/' if second_factor.satisfied(request) and is_operator(request.user) else '/login/')


@csrf_exempt  # a redirect only, as admin_home
def admin_ops_slash(request):
    """admin.quillmd.com/ops goes to /ops/ (the full urlconf keeps /ops answering what /opsx answers)."""
    return redirect('/ops/')


@ensure_csrf_cookie
def admin_login_view(request):
    """The operator door on the admin host: login_view's form, CSRF, next rule and throttle, but only a human platform
    operator gets past it, and not into the console yet - the right password waits for the security key
    (studio.second_factor.begin; B2), recorded second_factor_pending. Any other account - a doctor with the right
    password included - gets the same sentence as a wrong password and no session, recorded no_access, which counts
    toward no delay (B1). An operator who is also a member is the operator here: this host has no doctor app. next may
    only name a console page on this host, or the account page."""
    if request.method not in ('GET', 'POST'):
        return HttpResponseNotAllowed(['GET', 'POST'])
    next_url = request.POST.get('next') or request.GET.get('next') or '/ops/'
    if not url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()},
                                           require_https=request.is_secure()):
        next_url = '/ops/'
    next_url = second_factor.safe_next(next_url, request.get_host())
    error = ''
    if request.method == 'POST':
        submitted = request.POST.get('username', '').strip()[:150]
        username = UNSTORABLE.sub('�', submitted)
        password = request.POST.get('password', '')
        door = throttle.Door(request, request_meta.ADMIN, username)
        error = door.refusal()  # B1: before any password is checked
        if not error:
            user = door.check(authenticate(request, username=username, password=password) if username == submitted
                              else None, allowed=second_factor.is_human_operator,
                              success=LoginAttempt.SECOND_FACTOR_PENDING)
            if user is not None:
                second_factor.begin(request, user, door.sign_in_ref, next_url)  # no login() yet (B2, item 2)
                return redirect(second_factor.STEP_UP_PATH)
            error = ADMIN_SIGN_IN_REFUSED
    context = {'error': error, 'next': next_url,
               'notice': '' if error else _signed_out_notice(request, settings.SESSION_IDLE_OPERATOR_SECONDS),
               'username': UNSTORABLE.sub('�', request.POST.get('username', ''))[:150] if error else ''}
    return render(request, 'studio/ops_login.html', context, status=200 if not error else 400)


# --- the account page (B4) --------------------------------------------------------------------------------------------

ACCOUNT_SCOPE = 'account.wrong_password'  # wrong current passwords on /account/, per account and minute
# Every POST of /account/ that runs the password hasher, whatever its outcome, per account and minute (release 1 repair
# round 1, avail-1): at most ACCOUNT_CHECKS_LIMIT in the sign-in window, then refused before any hashing. A change
# hashes twice (the check, the new hash), so an account's page costs at most twice that many Argon2 runs a window.
ACCOUNT_CHECKS_SCOPE = 'account.password_check'
ACCOUNT_CHECKS_LIMIT = 10
WRONG_CURRENT = 'The current password is not correct.'
TOO_MANY_WRONG = 'Too many wrong passwords. Wait {wait} and try again.'
TOO_MANY_CHECKS = 'Too many tries with the password. Wait {wait} and try again.'
NOT_THE_SAME = 'The two new passwords are not the same.'
SAME_AS_BEFORE = 'Choose a new password that is not the one you have now.'
OPERATOR_ON_CONSOLE = ('A platform operator changes this password on the console\'s own account page, with the security '
                       'key.')
CHANGED = 'Your password was changed. Every other session of this account was signed out.'


def _wrong_passwords(user):
    """Wrong current passwords of ``user`` in the sign-in window: counted like a sign-in's failures, at most
    SIGNIN_USER_DELAY_AFTER per SIGNIN_WINDOW_SECONDS (B4: 5 per 15 minutes per account)."""
    since = rate.window_start(throttle.MINUTE, timezone.now() - timedelta(seconds=settings.SIGNIN_WINDOW_SECONDS))
    return rate.count(ACCOUNT_SCOPE, user.pk, since=since)


def password_refusal(user, typed, apart='') -> str:
    """Why ``typed`` is not taken as ``user``'s current password, '' when it is. The place among the window's
    SIGNIN_USER_DELAY_AFTER wrong current passwords is taken before any hashing, in one atomic hit (throttle.reserve),
    so guesses sent in parallel from one session never get more checks than that (refutation r2, finding 10); a right
    current password gives its place back. Every one that comes as far as the hasher also takes a place among the
    account's ACCOUNT_CHECKS_LIMIT checks of the window, in the same way, and keeps it whatever comes of it, so once they
    are used up it is refused before any hashing, and one member of any role cannot keep the web workers hashing
    (refutation of the integrated release, avail-1). One refused before the hasher takes none. ``apart`` names a page
    whose places are counted by themselves, so what is typed there takes none of the account page's."""
    wrong, checks = ACCOUNT_SCOPE + apart, ACCOUNT_CHECKS_SCOPE + apart
    if not throttle.reserve(wrong, user.pk, settings.SIGNIN_USER_DELAY_AFTER):
        return TOO_MANY_WRONG.format(wait=throttle.wait_words(settings.SIGNIN_WINDOW_SECONDS))
    if not throttle.reserve(checks, user.pk, ACCOUNT_CHECKS_LIMIT):
        throttle.give_back(wrong, user.pk)  # refused before the hasher: no wrong password to count
        return TOO_MANY_CHECKS.format(wait=throttle.wait_words(settings.SIGNIN_WINDOW_SECONDS))
    if not user.check_password(typed):
        return WRONG_CURRENT  # its place stays: it is this wrong password's count
    throttle.give_back(wrong, user.pk)
    return ''


def _change_password(request, user):
    """Change ``user``'s password from the account page's form; the refusal sentence, or '' once changed. The current
    password is checked, counted and bounded by password_refusal: a right one with two new ones that differ, the old one
    again or one the validators refuse has used up a check of the window too.

    The change and its records are one transaction (release 1 repair round 1, failclosed-0): the new password, the
    other sessions ended, this session's new key, the SecurityEvent password.changed and the AuditEvent of each
    workspace. A record the database refuses raises out of it and changes nothing - the old password still signs in
    and every session stays - and the request fails (a server error, whose answer saves no session). The other
    sessions are ended before this one's key changes, so a store the console cannot end (sessions.Refused) is refused
    before anything else is touched. The transaction begins with sessions.act_still_stands (the account's lock, then
    this session still live): a change whose own session an end of the account's sessions ended meanwhile is refused
    (sessions.SESSION_ENDED) and changes nothing - it never writes that session again under a new key."""
    current = request.POST.get('current_password', '')
    new = request.POST.get('new_password', '')
    again = request.POST.get('new_password_again', '')
    refusal = password_refusal(user, current)
    if refusal:
        return refusal
    if new != again:
        return NOT_THE_SAME
    if new == current:
        return SAME_AS_BEFORE
    try:
        validate_password(new, user)
    except ValidationError as exc:
        return ' '.join(exc.messages)
    # the new password is hashed (Argon2) before the account's lock is taken, never under it: the lock is held only for
    # the writes (refutation round 4, regression-0: the hash under the lock doubled its hold, and every act ending or
    # opening this account's sessions waited on it). The hash is only set on this object; nothing is saved until the
    # lock is held and this session's row proved again, so a refused change saves nothing.
    user.set_password(new)
    with transaction.atomic():
        # the account first (studio.session_store's lock order), and under its lock this session's own row proved again
        # (sessions.act_still_stands): an end of the account's sessions served after this request loaded its session -
        # a sign-out everywhere in another browser - ended it, and the change, whose update_session_auth_hash would
        # write this session again under a new key, is refused and changes nothing (round 3, the class of locks-0)
        if not sessions.act_still_stands(request, user):
            return sessions.SESSION_ENDED
        user.password_changed_at = timezone.now()
        user.password_change_required_at = None
        user.save(update_fields=['password', 'password_changed_at', 'password_change_required_at'])
        ended = sessions.end_sessions(user, keep_session_key=request.session.session_key)
        update_session_auth_hash(request, user)  # this session stays signed in (it gets a new key)
        security_events.record('password.changed', actor=user, subject=user, request=request,
                               door=request_meta.host_kind(request), sessions_ended=ended)
        for membership in user.memberships.select_related('workspace').order_by('created_at', 'pk'):
            audit.record(membership.workspace, 'member.password_changed', actor=user, user=str(user.pk))
    return ''


def _home_opens(user, on_console):
    """Whether the host's home opens for ``user`` once a forced change is made: the console for an operator's session
    there (the change itself needed its second factor), the doctors' dashboard for an active membership - the very test
    index applies (access.active_membership, B3), so the two cannot drift. An account a practice's disposal kept for an
    off membership elsewhere is still signed in with none (release 3.1's refutation, flow-0): its home answers 404."""
    if on_console:
        return True
    try:
        active_membership(user)
    except Http404:
        return False
    return True


@ensure_csrf_cookie
@login_required
def account_security(request):
    if request.method not in ('GET', 'POST'):
        return HttpResponseNotAllowed(['GET', 'POST'])
    user = request.user
    on_console = request_meta.host_kind(request) == request_meta.ADMIN
    operator = is_operator(user)
    home = '/ops/' if on_console else '/'
    error = ''
    if request.method == 'POST':
        if operator and not on_console:
            error = OPERATOR_ON_CONSOLE
        elif on_console and not second_factor.recent(request):
            response = HttpResponseRedirect(second_factor.step_up_location(sessions.ACCOUNT_PATH))
            response.status_code = 303  # the change is not made; the operator submits it again after the key
            return response
        else:
            required = user.password_change_required_at is not None  # read before the change clears it
            try:
                error = _change_password(request, user)
            except sessions.Refused as refused:
                error = str(refused)
            if not error:
                # the forced change made (a password staff set, B4) goes on to what it opened - the doctors' dashboard,
                # or the console - never back to the form just sent, which looked as if nothing had changed (owner
                # 2026-11-30); a change nobody required, or one whose account has nothing left to open, lands on the
                # page's confirmation, as before
                if required and _home_opens(user, on_console):
                    return redirect(home)
                return redirect(f'{sessions.ACCOUNT_PATH}?done=changed')
    context = {
        'error': error, 'done': CHANGED if request.GET.get('done') == 'changed' and not error else '',
        'required': user.password_change_required_at is not None, 'on_console': on_console,
        'can_change': not (operator and not on_console), 'operator_on_console': OPERATOR_ON_CONSOLE,
        'min_length': settings.PASSWORD_MIN_LENGTH, 'home': home,
        'idle_minutes': sessions.limits(request_meta.ADMIN if on_console else request_meta.CPT)[0] // 60,
        # the page's session tag, which session_news.js names to this browser's app tabs (integrated refutation round 1,
        # session-0): a tab of another session asks the server which session it is in, and leaves
        'session': sessions.session_tag(request),
    }
    if on_console:
        # release 4 (lane OP; the console design's Account and password): the admin host's page is the console's own,
        # in its frame (studio/ops_account.html), with the same form, rules and sentences; the doctors' host keeps
        # studio/account_security.html
        context.update({'operator': operator, 'release': settings.RELEASE_SHA, 'section': 'account',
                        'cap_hours': sessions.limits(request_meta.ADMIN)[1] // 3600})
        return render(request, 'studio/ops_account.html', context, status=200 if not error else 400)
    return render(request, 'studio/account_security.html', context, status=200 if not error else 400)


def logout_everywhere(request):
    """POST: end every session of the signed-in account, this one included (B4, item 2)."""
    if request.method != 'POST':
        return HttpResponseNotAllowed(['POST'])
    user = request.user
    if user.is_authenticated:
        try:
            ended = sessions.end_sessions(user)
        except sessions.Refused as refused:
            return HttpResponse(str(refused), status=refused.status, content_type='text/plain; charset=utf-8')
        security_events.record('sessions.ended_everywhere', actor=user, subject=user, request=request,
                               door=request_meta.host_kind(request), sessions_ended=ended)
        logout(request)
    return redirect('/login/')


def activity_ping(request):
    """POST: the person is active on the page (B5): the ping records the session's activity itself - it has passed the
    CSRF check and will be answered 200 - unless it is marked a poll (X-CPT-Poll: 1: a tab checking which session it is
    in, which is no one's activity); the answer says how long the session has before it idles out and before its
    cap, the warning's lead, and the session's tag (studio.sessions.session_tag: a tab of another session leaves)."""
    if request.method != 'POST':
        return HttpResponseNotAllowed(['POST'])
    if not request.user.is_authenticated:
        return JsonResponse({**sessions.SIGNED_OUT, 'reason': getattr(request, 'cpt_signed_out', None)
                             or sessions.EXPIRED}, status=401)
    if not request_meta.is_poll(request):
        sessions.note_activity(request)
    idle, cap = sessions.remaining(request)
    return JsonResponse({'idle_seconds': idle, 'cap_seconds': cap,
                         'warning_seconds': settings.SESSION_IDLE_WARNING_SECONDS,
                         'session': sessions.session_tag(request)})


# --- release 4 (lane S0): each host's 404 page, from a template its lane restyles -------------------------------------
# The urlconfs' handler404 (cptstudio/urls.py, cptstudio/urls_admin.py; studio.hosts chooses the urlconf by the host):
# studio/error_404.html on cpt.quillmd.com (lane CU's), studio/ops_error_404.html on admin.quillmd.com (lane OP's).
# While its template opens with its '{# R4 stub: lane <ID> restyles this.' comment each answers exactly Django's own
# page_not_found page, as in release 3; its lane deletes the comment as it restyles the page. Before and after, an
# unknown address and a console address refused to anyone who may not use the console (studio.operator.operator_view)
# answer the same status, bytes and headers on each host (tests/test_r4_scaffold.py holds both). A lane restyles its
# template only: a page that reads the session, names the address or names the console would tell a non-operator what
# an unknown address does not.

@requires_csrf_token
def not_found(request, exception):
    """cpt.quillmd.com's handler404."""
    return defaults.page_not_found(request, exception, template_name='studio/error_404.html')


@requires_csrf_token
def admin_not_found(request, exception):
    """admin.quillmd.com's handler404."""
    return defaults.page_not_found(request, exception, template_name='studio/ops_error_404.html')
