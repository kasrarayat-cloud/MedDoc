"""Who may use Dictation Studio, and the one gate in front of every Dictation URL (lane F; SPEC 3.2 and 3.11, DS-4,
DS-D-29, DS-D-36, DS-D-37; the build plan's D-DB-7; revision 5's V1-D-23).

- may_dictate(membership): an active owner or reviewer whose account is a person. CPT Studio's installer provisions
  "CPT Studio review agent" as a reviewer in every practice (ops/install.py, provision.py), and can_review is true for
  it, so can_review alone would let an automated agent dictate and sign a note as a doctor (D-DB-7).
- on_for(membership): the only reader of the switch. True only when all five hold, each read at call time: the global
  switch (settings.DICTATION) is on; the practice's latest DictationAccess row is on; the practice is open; the member
  may dictate; and not (settings.SYNTHETIC_ONLY false while dictation.owed.OWED is not empty). The gate, the sidebar
  link and the worker's claim ask it; the sweeps never do (DS-D-45).
- dictation_view(view): the gate, in studio.operator.operator_view's shape. Any request that is not signed in with an
  active membership passing on_for gets exactly what an unknown URL gets, Django's own 404, before the sign-in check,
  the client contract, the CSRF check or the method is read; it is csrf_exempt and runs csrf_protect after the gate;
  `/dictation` answers what `/dictationx` answers (should_append_slash False); a session read that is the gate's own is
  undone. api_view sits inside it, so its 401, 409 and JSON 404 reach only a doctor who may use the studio.

Nothing else reads settings.DICTATION (tests/test_dictation_switch.py holds this by reading the sources). Nothing here is
a system check or runs at import.
"""
import functools

from django.conf import settings
from django.http import Http404
from django.views.decorators.csrf import csrf_protect

from studio import access as house_access
from studio import operator as house_operator
from studio.models import User

from studio import specialty as studio_specialty

from . import owed
from .models import DictationAccess

# Set on every view the gate wraps, to the gate's own wrapper, so a test can find a Dictation route that is not behind
# it: getattr(callback, GATE_MARK) is callback holds only when the gate is the outermost layer (functools.wraps copies
# the mark onto any decorator put around the gate, but there it names the inner wrapper, not the callback).
GATE_MARK = 'dictation_gate'


def specialties(workspace) -> list:
    """Every specialty ``workspace`` codes - studio.specialty.held: its first (its Category's slug), then those an
    operator added (D572) - whose own note types Dictation offers it, with the general set (DESIGN 9.3 (b)), wherever
    it used to read the workspace's one category."""
    return studio_specialty.held(workspace)


def global_on() -> bool:
    """Whether the global switch (settings.DICTATION, the installer's constant) is on: the one reading of it, for a
    caller that reports the switch rather than deciding access (manage.py dictation_access)."""
    return settings.DICTATION == 'on'


def may_dictate(membership) -> bool:
    """Whether ``membership`` may dictate and sign: active, an owner or reviewer (can_review), and held by a person's
    active account, never an automated agent's (D-DB-7)."""
    if membership is None or not membership.can_review:
        return False
    user = membership.user
    return user.actor_kind == User.HUMAN and user.is_active


def switch_rows(workspace):
    """The practice switch's rows of ``workspace`` (its pk, or an OuterRef to one), the latest first: the ONE reading of
    the switch - practice_on reads it, and so does the dictation loop's claim (worker.claim_next, the verifier's V2).
    Rows are append-only and written one at a time by an operator's ruled act, so the highest id is the latest."""
    return DictationAccess.objects.filter(workspace_id=workspace).order_by('-id')


def practice_on(workspace_id) -> bool:
    """Whether the practice's latest DictationAccess row says on (switch_rows); no row is off."""
    return list(switch_rows(workspace_id).values_list('on', flat=True)[:1]) == [True]


def on_for(membership) -> bool:
    """Whether Dictation is on for ``membership`` (see the module): the five conditions, each read now."""
    if not global_on():
        return False
    if not may_dictate(membership):
        return False
    if membership.workspace.closed_at is not None:
        return False
    if not settings.SYNTHETIC_ONLY and owed.OWED:
        return False
    return practice_on(membership.workspace_id)


def gate_membership(request):
    """The membership the gate admits for ``request``, or None: the signed-in account's active membership, the one CPT
    Studio's own page serves (studio.access.active_membership: one login serves one workspace), when on_for holds."""
    user = getattr(request, 'user', None)
    if user is None or not user.is_authenticated:
        return None
    try:
        membership = house_access.active_membership(user)
    except Http404:
        return None
    return membership if on_for(membership) else None


def dictation_view(view):
    """The gate around a Dictation view (see the module). The admitted membership is ``request.dictation_membership``
    inside the view."""
    protected = csrf_protect(view)

    @functools.wraps(view)
    def wrapper(request, *args, **kwargs):
        # as operator_view: the session policy (studio.sessions.SessionPolicyMiddleware) reads a signed-in request's
        # session before any view, and an unknown URL's answer carries what that read brings; a read that is the gate's
        # own (a request with no session cookie, read here to learn there is no user) is undone
        read_before = getattr(getattr(request, 'session', None), 'accessed', False)
        membership = gate_membership(request)
        if membership is None:
            if not read_before:
                house_operator._as_an_unknown_url(request)
            raise Http404()
        request.dictation_membership = membership
        return protected(request, *args, **kwargs)
    wrapper.csrf_exempt = True  # the CSRF check is the doctor's, after the gate (csrf_protect above)
    wrapper.should_append_slash = False  # /dictation answers what /dictationx answers (CommonMiddleware's APPEND_SLASH)
    setattr(wrapper, GATE_MARK, wrapper)
    return wrapper
