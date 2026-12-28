"""Setting up the passkeys a doctor signs with (dictation.passkeys). Behind the gate, as every Dictation route.

    passkeys  GET   {passkeys: [{id, label, added, used}], asked}: the doctor's own, in words, and what signing asks
              POST  {credential, label}  keeps the one the browser just made, and answers the same
    options   POST  {password, passkey}  what the browser needs to make one, once the doctor has shown it is they: by
                    their password while the account has none, else by a passkey it has, which is asked for first

What the browser makes is kept only beside the passkeys it was asked for beside (_beside): one asked for on the password
alone is never the account's second, and none is kept once CPT Studio removed the one that vouched for it.
"""
from __future__ import annotations

from django.conf import settings
from django.db import transaction
from django.http import JsonResponse

from studio import api as house_api
from studio import audit, security_events, sessions, zones
from studio import second_factor as factor
from studio.operator import is_operator
from studio.views import password_refusal

from . import passkeys as rules
from . import printzone

SCOPE = 'dictation.passkeys'
MOST = 10  # an account's passkeys at once
ADD, CONFIRM = 'passkey_add', 'passkey_confirm'  # what a challenge is for (second_factor)
LABEL = 'Passkey'  # when none is typed

SHAPE = 'The request could not be read. Reload the page and try again.'
PASSWORD = 'Type your password to set up your first passkey.'
OPERATORS = '.signing'  # an operator's tries here are counted apart (options)
KNOWN = 'That passkey is already set up.'
FULL = f'An account can have {MOST} passkeys at most. Ask CPT Studio to remove the ones you have.'


def refused(why):
    """A Refused of the rules as the page is answered."""
    return house_api.ApiError(409, why.message, refusal=why.why)


def counted(request):
    """Every ask that makes or checks a challenge counts against the doctor's own limit."""
    house_api._limited(request, SCOPE, request.user.pk, settings.DICTATION_PASSKEY_LIMIT_PER_MEMBER,
                       workspace_id=request.dictation_membership.workspace_id)


def _payload(request, **kinds):
    """The request's JSON object holding exactly ``kinds``' keys, each of one of its types and no text that nothing can
    store or hash; 400 otherwise."""
    data = house_api._payload(request)
    if (set(data) != set(kinds) or any(type(data[key]) not in kind for key, kind in kinds.items())
            or any(isinstance(value, str) and house_api.UNSTORABLE.search(value) for value in data.values())):
        raise house_api.ApiError(400, SHAPE)
    return data


def _beside(user) -> str:
    """The passkeys the account has now, as a new one's challenges are bound to them."""
    return 'beside:' + ','.join(sorted(str(pk) for pk in rules.keys(user).values_list('pk', flat=True)))


def _in_words(key, zone) -> dict:
    return {'id': str(key.pk), 'label': key.label, 'added': f'Set up on {printzone.day(key.created_at, zone)}',
            'used': f'Last used {printzone.stamp(key.last_used_at, zone)}' if key.last_used_at else 'Not used yet'}


def passkeys(request):
    """GET and POST /api/dictation-passkeys (the module)."""
    zone = zones.name_of(request.dictation_membership.workspace)
    try:
        printzone.zone(zone)  # refuses first, before anything is kept, while no time can be shown
        if request.method == 'POST':
            _keep(request)
    except rules.Refused as why:
        raise refused(why) from None
    except printzone.ZoneUnavailable:
        raise house_api.ApiError(503, printzone.ZONE_UNAVAILABLE) from None
    return JsonResponse({'passkeys': [_in_words(key, zone) for key in rules.keys(request.user)],
                         'asked': rules.asked(request.user)})


def _keep(request):
    counted(request)
    data = _payload(request, credential=(dict,), label=(str,))
    user, beside = request.user, _beside(request.user)
    try:
        label = factor.clean_label(data['label'].strip() or LABEL)
    except factor.Refused:
        raise house_api.ApiError(400, SHAPE) from None
    with rules.worded():
        made = factor.checked_registration(request, user, data['credential'], label, ADD, rules.party(), beside)
    with transaction.atomic():
        # the account first (studio.session_store's lock order), which whoever removes its passkeys locks too: under it
        # this session still stands, and so do the passkeys this one was asked for beside
        if not sessions.act_still_stands(request, user):
            raise rules.Refused(sessions.SESSION_ENDED, 'session_ended')
        if _beside(user) != beside:
            raise rules.Refused(rules.EXPIRED, 'passkey_expired')
        try:
            key = factor.store_key(user, made, rules.party())
        except factor.Refused:
            raise rules.Refused(KNOWN, 'passkey_known') from None
        security_events.record('passkey.added', actor=user, subject=user, request=request, key=key.pk,
                               keys=rules.keys(user).count())
        for membership in user.memberships.select_related('workspace').order_by('created_at', 'pk'):
            audit.record(membership.workspace, 'dictation.passkey_added', actor=user, passkey=str(key.pk))


def options(request):
    """POST /api/dictation-passkeys/options (the module)."""
    counted(request)
    data = _payload(request, password=(str, type(None)), passkey=(dict, type(None)))
    user, party, beside = request.user, rules.party(), _beside(request.user)
    have = rules.keys(user).count()
    try:
        if have >= MOST:
            raise rules.Refused(FULL, 'passkeys_full')
        if not have:
            # an operator changes this password on the console alone (studio.views.account_security), whose own count of
            # wrong ones nothing typed on the doctors' host may spend
            refusal = PASSWORD if data['password'] is None else password_refusal(
                user, data['password'], OPERATORS if is_operator(user) else '')
            if refusal:
                raise rules.Refused(refusal, 'password')
        elif data['passkey'] is None:
            return JsonResponse({'ask': 'get', 'options': factor.authentication_options(request, user, CONFIRM, party,
                                                                                         beside)})
        else:
            with rules.worded():
                factor.verify_key(request, user, data['passkey'], CONFIRM, party, beside)
    except rules.Refused as why:
        raise refused(why) from None
    return JsonResponse({'ask': 'create', 'options': factor.registration_options(request, user, ADD, party, beside)})
