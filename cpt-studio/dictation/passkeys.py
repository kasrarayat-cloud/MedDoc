"""The passkeys doctors sign with (V1-D-11: a fresh second factor at every signature).

A passkey is a WebAuthn key of the doctor's account, made for the doctors' own host (settings.SIGNING_RP_ID): it opens
nothing, and no key of the console signs here. It is kept in studio's one table of keys, where a removed one keeps its row
- a signature names the one it was made with - and checked by studio.second_factor, as the console's keys are. Every use
checks the person too, by a fingerprint, a face or a PIN, so a session or a computer left open signs nothing.

A signature asks for one (asked) once real patients are allowed, always; before that, from the day the doctor has set
one up, and still when CPT Studio removed it. Its challenge is bound to the very drawing it signs, so what a passkey
approved signs that note and no other.

The routes are views_passkeys' (setting one up) and views_note's (signing). Nobody removes one here: CPT Studio's console
removes a person's passkeys when a device is lost (studio.console), and the next is set up with the password.
"""
from __future__ import annotations

from contextlib import contextmanager

from django.conf import settings
from django.db.models import Count

from studio import second_factor as factor

SIGN = 'passkey_sign'  # what a signature's challenge is for (second_factor)
USE, SET_UP = 'use', 'set_up'  # what a signature asks of the doctor, besides nothing


class Refused(Exception):
    """A step refused: the sentence the doctor reads, and its fixed word."""

    def __init__(self, message, why):
        super().__init__(message)
        self.message, self.why = message, why


EXPIRED = 'That took too long, or another window of yours asked at the same time. Try again.'
NOT_VERIFIED = 'The passkey could not be verified. Try again.'
NEEDED = 'Your passkey is needed to sign. Press Sign again.'
GONE = 'Your passkey was removed since this page was drawn. Look at the page again.'


def party() -> factor.Party:
    return factor.Party(settings.SIGNING_RP_ID, settings.SIGNING_ORIGIN, settings.SIGNING_RP_NAME, person=True)


def keys(user):
    """``user``'s passkeys that were not removed, oldest first."""
    return factor.active_keys(user, party())


def held(users) -> dict:
    """How many passkeys each of ``users`` (ids) has, those with none left out."""
    rows = factor.SecondFactorCredential.objects.filter(rp_id=party().rp_id, removed_at__isnull=True, user__in=users)
    return dict(rows.order_by().values_list('user').annotate(Count('pk')))


def asked(user) -> str:
    """What a signature asks of ``user``: to USE a passkey, to SET_UP one first, or '' for neither. Who has had one is
    asked for the next: the removal of a lost device's never lets a session left open sign without any."""
    removed = list(factor.SecondFactorCredential.objects.filter(user=user, rp_id=party().rp_id)
                   .values_list('removed_at', flat=True))
    if None in removed:
        return USE
    return SET_UP if removed or not settings.SYNTHETIC_ONLY else ''


@contextmanager
def worded():
    """A refusal of the check itself, in the doctor's words."""
    try:
        yield
    except factor.Expired:
        raise Refused(EXPIRED, 'passkey_expired') from None
    except factor.Refused:
        raise Refused(NOT_VERIFIED, 'passkey_not_verified') from None


def _drawing(dictation, shown) -> str:
    return f"{dictation.pk}:{shown['draft']}:{shown['revision']}:{shown['shown_sha256']}"


def to_sign(request, dictation, shown) -> dict:
    """What the browser needs to ask the doctor's passkey for this drawing's signature."""
    if not keys(request.user).exists():
        raise Refused(GONE, 'passkey_gone')
    return factor.authentication_options(request, request.user, SIGN, party(), _drawing(dictation, shown))


def signed_with(request, dictation, shown):
    """The doctor's passkey that approved this very drawing, or Refused; None where the page sent none, which the signing
    transaction judges (still_stands). Outside any transaction: an answer refused after its challenge was found has
    served once all the same."""
    if shown['passkey'] is None:
        return None
    with worded():
        return factor.verify_key(request, request.user, shown['passkey'], SIGN, party(), _drawing(dictation, shown))


def still_stands(user, key):
    """Inside the signing transaction: ``key`` was not removed since it was checked, and cannot be before the transaction
    ends; or, with no key, a signature asks for none. Refused otherwise."""
    if key is None:
        if asked(user):
            raise Refused(NEEDED, 'passkey')
    elif keys(user).select_for_update(no_key=True).filter(pk=key.pk).first() is None:
        raise Refused(GONE, 'passkey_gone')
