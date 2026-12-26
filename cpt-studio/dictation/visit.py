"""A visit recorded whole, doctor and patient together, in place of a doctor's dictation (the ruling's DA-21).

This module holds what is true of a visit and not of a dictation, and every other module asks it: how long one may be and
what it may cost, what the doctor confirms before it starts, the words the page shows for it, and what its note is written
from. Everything else about a visit is a dictation's: its states, its jobs, its note, its signature, how long it is kept.

- Nobody confirms the words of a visit, so its transcript is the machine's alone (TranscriptVersion, kind machine): lines,
  each with the number of its voice as the speech service told them apart. Which voice is the doctor's, and what a line
  means, only the agents say (dictation.agents); nothing here or anywhere in code decides it.
- Its recording stays in its pieces (AudioSegment). It is sent to the speech service in parts, a run for each
  (dictation.worker), so its transcript names no run.
- breaks(): the places where the recording stopped, each with the lines before it, why (PAUSED: the doctor pressed Pause;
  LOST: nothing could be recorded; UNREAD: a part that could not be written down), its length and its place in the sound.
  A LOST one of 0 seconds after the last line: there the recording broke off (broke_off), and nobody knows how much is
  missing.
"""
from __future__ import annotations

import hashlib
import json
from datetime import timedelta

from django.conf import settings

from . import owed
from .models import Dictation, TranscriptVersion
from .speech.audio import BYTES_PER_SECOND

PAUSED, LOST, UNREAD = 'paused', 'lost', 'unread'  # why the recording stopped: the first two also in AudioSegment.gap
DICTATION_PIECES, VISIT_PIECES = 60, 480  # the most pieces a recording is sent in
FULL_PIECE = 480_000  # the bytes of a whole piece: 15 seconds

# --- what the page shows of it (page_data) ---------------------------------------------------------------------------------
AGREED = 'visit-agreed-1'  # the name of AGREED_TEXT's wording: another wording takes another name (Dictation.agreed_words)
AGREED_TEXT = ('This is a role play with a made-up patient. Everyone who can be heard here was told that it is recorded and '
               'that AI drafts the note, and said yes.')
SAY_FIRST = ("I'd like to record our visit so AI can draft my note. The recording goes to outside companies that work for "
             'us. You can say no, or stop me any time; your care stays the same. Is that okay with everyone?')
SAY_ON = "We're recording now, and everyone here has agreed."
TIPS = ('For one patient, in English, in a room of its own, not by video or telephone.',
        'Lay the phone or microphone between you, no headset. On a phone keep the screen on and this page in front.',
        "Switch an iPhone's silent mode off: it can mute the tones that tell you when nothing is recorded.")


IF_ASKED_HELD = ('If they ask: this practice must keep all its records for now, the sound too. The written-out conversation '
                 'is kept with the note.')


def if_asked() -> str:
    return (f'If they ask: the sound is deleted {settings.DICTATION_AUDIO_KEEP_DAYS} days after you sign. The written-out '
            'conversation is kept with the note.')


def page_data() -> dict:
    """What the page needs to offer a visit (ops/verification/dictation-contract.json, types.visit_page)."""
    return {'open': open_now(), 'seconds': settings.VISIT_MAX_SECONDS, 'pieces': VISIT_PIECES, 'agreed': AGREED,
            'agreed_text': AGREED_TEXT, 'say_first': SAY_FIRST, 'if_asked': if_asked(), 'if_asked_held': IF_ASKED_HELD,
            'say_on': SAY_ON, 'tips': list(TIPS)}


# --- what holds for it ----------------------------------------------------------------------------------------------------

def is_visit(dictation) -> bool:
    return dictation.recorded_as == Dictation.VISIT


def agreed(dictation) -> bool:
    """Whether it may be sent and signed as far as the people heard on it go: the doctor confirmed that everybody said yes;
    a dictation holds the doctor alone."""
    return not is_visit(dictation) or dictation.agreed_at is not None


def open_now() -> bool:
    """Whether a visit may be started, or one begun before recorded on: with real patients only once nothing is owed for
    visits (owed.VISIT)."""
    return bool(settings.SYNTHETIC_ONLY or not owed.VISIT)


def max_seconds(dictation) -> int:
    return settings.VISIT_MAX_SECONDS if is_visit(dictation) else settings.DICTATION_MAX_SECONDS


def max_pieces(dictation) -> int:
    return VISIT_PIECES if is_visit(dictation) else DICTATION_PIECES


def ceiling_usd(dictation) -> str:
    """The most its speech and note sends may cost, in US dollars as the setting is written."""
    return settings.VISIT_CEILING_USD if is_visit(dictation) else settings.DICTATION_CEILING_USD


def sound_ms(dictation):
    """How long a visit's sound is, in milliseconds; None before its Finish. Reckoned from the bytes that Finish counts, which
    an earlier release stores too, though it knows no visit and says nowhere how long one is."""
    return None if dictation.byte_total is None else dictation.byte_total * 1000 // BYTES_PER_SECOND


def last_sound(dictation, pieces):
    """When the last sound of a visit's stored ``pieces`` was recorded, each {size, gap, created_at}, in their order: after its
    start by the sound and the breaks they tell, and its start itself while none is stored. Not when the last piece came,
    which may be long after its sound, over a connection or a sign-in that was away; but never later than that. It errs by
    the time that the start's answer took, and to the longer break."""
    if not pieces:
        return dictation.created_at
    told = sum(piece['size'] / BYTES_PER_SECOND + int(piece['gap'].partition(':')[2] or 0) for piece in pieces)
    return min(pieces[-1]['created_at'], dictation.created_at + timedelta(seconds=told))


def broke_off(dictation, pieces) -> bool:
    """Whether a visit's recording ends in the middle of a take, by its stored ``pieces``: a page cuts a take into whole
    ones, and the one with which the take ends names its release, whatever its length. After a whole last one without a
    release the page was gone with what it had not sent, unless the visit was full."""
    sizes = [piece.size for piece in pieces]
    return (sizes[-1:] == [FULL_PIECE] and not pieces[-1].releases and len(sizes) < max_pieces(dictation)
            and sum(sizes) < max_seconds(dictation) * BYTES_PER_SECOND)


# --- what was said ----------------------------------------------------------------------------------------------------------

def lines(text, segments) -> list:
    """What was said, line by line: each its label, its words, its voice's number (None where none is known) and its time in
    the recording. A machine's segment names its place in ``text``; a doctor's holds its words, and no voice."""
    return [{'label': one['label'], 'text': one['text'] if 'text' in one else text[one['char_start']:one['char_end']],
             'voice': one.get('voice'), 'start_ms': one['start_ms'], 'end_ms': one['end_ms']} for one in segments]


def breaks(version) -> list:
    """Where the recording of a visit stopped, in order: [{after, why, seconds, at_ms}], ``after`` the number of lines
    before it; none for a dictation's."""
    return list((version.counts or {}).get('breaks', ()))


def words_of(dictation) -> tuple:
    """(the transcript the note is written from, its lines), or (None, []) while there is none: the words the doctor
    confirmed; for a visit, whose words nobody confirms, the machine's."""
    kept = TranscriptVersion.objects.filter(dictation_id=dictation.pk).order_by('-id')
    version = kept.filter(kind=TranscriptVersion.DOCTOR).first()
    if version is None and is_visit(dictation):
        version = kept.filter(kind=TranscriptVersion.MACHINE).first()
    return (None, []) if version is None else (version, lines(version.text, version.segments))


def transcript_row(text, segments, breaks, **counts) -> dict:
    """The fields of a visit's TranscriptVersion: ``segments`` each {label, char_start, char_end, start_ms, end_ms, voice},
    ``counts`` numbers beside the breaks; its digest is of the words, the voices and the breaks."""
    whole = {'breaks': breaks, 'segments': segments, 'text': text}
    digest = hashlib.sha256(json.dumps(whole, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode())
    return {'kind': TranscriptVersion.MACHINE, 'run': None, 'text': text, 'words': [], 'segments': segments,
            'sha256': digest.hexdigest(), 'counts': {**counts, 'breaks': breaks}}
