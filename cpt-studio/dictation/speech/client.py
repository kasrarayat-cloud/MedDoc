"""The speech engine of a mode, and the live gate (DS-16, DS-18; SPEC 3.4 "The send discipline" step 2; V1-D-23; lane W).

- engine(mode): the transport of settings.SPEECH_MODE (or ``mode``), like the coder's coder(): `live` the real send
  (dictation.speech.transport, imported here only when live, so neither the web nor a fake or replay run loads the
  sender), `fake` the fake with SPEECH_FAKE_SCRIPT's script, `replay` the recorded answers of SPEECH_REPLAY_DIR, and
  None when `disabled` (nothing can be sent). Every engine answers send(request) and delete(request) with an Answer, and
  says whether it calls a vendor (`calls_vendor`), bills (`bills`) and can delete a vendor copy (`can_delete`).
- live_gate(dictation, requester): '' when a live send may go, else the refusal (fixed words; the stage fails
  `unavailable` and nothing is sent). A live send needs ALL of: settings.SYNTHETIC_ONLY true (V1-D-23: the gate refuses
  every send while it is false, until Dictation's real-patient work exists - read at call time, never cached); the
  dictation attested synthetic; for a visit, that everybody in the room said yes (dictation.visit.agreed);
  SPEECH_AUTHORIZATION_REF set (the owner's recorded go for live speech sends: never the coder's AUTHORIZATION_REF, which
  covers no new vendor); and a requester who may dictate in the dictation's practice
  (an active owner or reviewer whose account is a person: dictation.access.may_dictate). The fake and the replay call
  nothing, so the gate is the live send's alone.
"""
from __future__ import annotations

from django.conf import settings

from studio import models as house

from .. import visit

LIVE, FAKE, REPLAY, DISABLED = 'live', 'fake', 'replay', 'disabled'
NOT_SYNTHETIC_ONLY = 'Transcription needs this installation to hold synthetic data only.'
NOT_ATTESTED = 'Transcription needs a dictation attested as synthetic.'
NOT_AGREED = 'Transcription of a visit needs everybody in the room to have agreed.'
NOT_AUTHORIZED = 'Transcription is not authorized on this installation.'
NOT_A_DOCTOR = 'Only a doctor of this practice who may dictate can start transcription.'


def engine(mode: str | None = None):
    """The transport of ``mode`` (settings.SPEECH_MODE by default), or None when speech is disabled."""
    mode = mode or settings.SPEECH_MODE
    if mode == LIVE:
        from . import transport  # here, not at the top: only a live worker loads the sender
        return transport.LiveTransport()
    if mode == FAKE:
        from . import fake
        return fake.FakeTransport(script=fake.load_script(settings.SPEECH_FAKE_SCRIPT or fake.DEFAULT_SCRIPT))
    if mode == REPLAY:
        from . import replay
        return replay.ReplayTransport(settings.SPEECH_REPLAY_DIR)
    return None


def live_gate(dictation, requester) -> str:
    """'' when a live send of ``dictation`` for ``requester`` (a User, or None) may go; else the refusal."""
    from ..access import may_dictate

    if settings.SYNTHETIC_ONLY is not True:
        return NOT_SYNTHETIC_ONLY
    if dictation.attested_at is None:
        return NOT_ATTESTED
    if not visit.agreed(dictation):
        return NOT_AGREED
    if not settings.SPEECH_AUTHORIZATION_REF:
        return NOT_AUTHORIZED
    if requester is None:
        return NOT_A_DOCTOR
    membership = house.Membership.objects.filter(user_id=getattr(requester, 'pk', requester),
                                                 workspace_id=dictation.workspace_id).first()
    if not may_dictate(membership):
        return NOT_A_DOCTOR
    return ''
