"""Dictation Studio's API views (lane A owns this module; BUILD-PLAN 2.2; SPEC 3.2-3.3 and 3.5, DS-10 to DS-13; revision
5's V1-D-3, V1-D-4, V1-D-11, V1-D-15, V1-D-22, V1-D-24). ops/verification/dictation-contract.json is their contract:
every answer's keys, every refusal's sentence (SENTENCES) and every capture header's shape, held there by
tests/test_dictation_api.py.

Every view is reached only through dictation/urls.py, wrapped as dictation.access.dictation_view(require_*(
studio.api.api_view(view))) - the gate outermost - so a body runs only for a signed-in doctor for whom
dictation.access.on_for holds; ``request.dictation_membership`` is their membership. Three rules hold everywhere:
- A route that names a dictation answers only the doctor who started it (dictation.reads.scoped, DS-D-36): another
  doctor's, another practice's and a missing dictation are the same 404, with a refused row when it exists.
- Every act answers ids, states, counts and sha256 values only (DS-D-41): never a typed field, a transcript, a sentence
  of the note or the name to print. The page reads text back through the recorded reads (the list, the detail and the
  words of a visit).
- A read writes its AccessRecord before any byte leaves (dictation.reads.record), or answers 503 and serves nothing;
  every time a read shows is text in the zone its dictation was started in (DA-27; dictation.reads.times), and while a zone
  cannot load the list and the detail answer V1-D-3's sentence and carry no time.
Every refusal writes nothing: each is raised before the first write, or inside the transaction that would have written.
Nothing here is a rule about what a doctor said (D441, SPEC 2.4): every check compares characters, positions, counts,
hashes or ids.
"""
from __future__ import annotations

import bisect
import hashlib
import json
import logging
import math
import re
import unicodedata
import uuid
from collections import Counter
from datetime import date
from difflib import SequenceMatcher

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import Sum
from django.http import Http404, HttpResponse, JsonResponse
from django.utils import timezone

from studio import api as house_api
from studio import audit, console, file_crypto, legal_hold, read_audit, request_meta, zones
from studio import customer as house_customer
from studio import jobs as house_jobs
from studio.fable.document import canonical_text
from studio.models import Membership, User

from . import audio_store, compose, handoff, library, printzone, reads, sweeps, visit
from .models import (AudioSegment, Dictation, DictationJob, DictationLink, DictationRun, NoteFile,
                     NoteSignature, PrintName, TranscriptVersion)
from .render import note_document

log = logging.getLogger(__name__)

# --- the sentences a doctor reads (ops/verification/dictation-contract.json's "sentences": a test holds them equal) ---

SENTENCES = {
    'attestation_required': 'Confirm that the dictation is synthetic and contains no real patient information.',
    # a visit recorded whole (dictation.visit)
    'recorded_as_unreadable': 'How this is recorded could not be read. Reload the page and start again.',
    'agreement_required': 'Confirm that everyone in the room knows about the recording and said yes.',
    'visit_not_open': 'Recording a visit is not open yet. Dictate the note instead.',
    'talk_not_ready': 'The conversation has not been written down yet.',
    'template_required': 'Choose the kind of document before you dictate.',
    'template_unavailable': 'That kind of document is not available. Choose another.',
    # Auto: the start names no type
    'auto_and_template': 'Choose Automatic or one kind of document, not both. Reload the page and start again.',
    'type_unreadable': 'The kind of document could not be read. Reload the page and choose it again.',
    'type_not_now': 'The kind of document cannot be chosen now. Reload the page.',
    'addendum_alone': 'An addendum takes its kind and its visit details from the document it adds to. Reload the page '
                      'and start again.',
    'addendum_to_signed': 'An addendum can only be added to a signed document, and not to another addendum. Reload the '
                          'page.',
    'client_key_required': 'The dictation key must be a UUID.',
    'client_key_used': 'This dictation key was already used for another dictation. Reload the page and start again.',
    'typed_unreadable': 'The visit details could not be read. Reload the page and try again.',
    'date_of_birth_form': 'The date of birth must be a date in YYYY-MM-DD form.',
    'date_of_service_form': 'The date of service must be a date in YYYY-MM-DD form.',
    'insurance_choice': 'Choose the insurance: Medicare, Medicaid, commercial, or not sure.',
    'typed_too_long': 'Each visit detail can be at most 200 characters.',
    'typed_unstorable': 'A visit detail contains a NUL character or an invalid Unicode code point; remove it and try '
                        'again.',
    'mic_unreadable': 'The microphone settings could not be read. Reload the page and try again.',
    'name_unset': 'Set the name to print before your first dictation.',
    'name_not_printable': 'Your name to print cannot be printed on a document. Change it before you dictate.',
    'practice_name_not_printable': "This practice's name cannot be printed, so a dictation cannot start. Ask "
                                   'CPT Studio to correct it.',
    'segment_raw_only': 'Send each piece of the recording as raw audio.',
    'segment_index_required': 'Each piece of the recording must carry its number.',
    'segment_key_required': 'Each piece of the recording must carry its key.',
    'segment_empty': 'A piece of the recording cannot be empty.',
    'segment_not_whole': 'A piece of the recording must hold whole 16-bit samples.',
    'segment_too_large': 'A piece of the recording can be at most 480,000 bytes.',
    'segment_timing_unreadable': "The recording's timing could not be read. Reload the page.",
    'segment_not_stored': 'This piece of the recording could not be stored. Try again.',
    'dictation_finished': 'This dictation is finished. Nothing more can be added to it.',
    'recording_full': 'The recording has reached its length limit. Finish it.',
    'segment_conflict': 'Another piece of the recording was already stored under this number or key. Reload the page.',
    'finish_counts_required': 'Send the number of pieces and the bytes recorded.',
    'capture_unreadable': "The recording's capture counts could not be read. Reload the page.",
    'nothing_recorded': 'Nothing was recorded.',
    'recording_incomplete': 'Not every piece of the recording has been stored yet. Reload the page and press Finish '
                            'again.',
    'already_finished': 'This dictation is already finished.',
    'audio_part_required': 'Name the part of the recording to fetch.',
    'audio_not_ready': 'The recording is not ready yet.',
    'audio_deleted': 'The recording was deleted.',
    'audio_unreadable': 'The recording could not be read. Try again later.',
    'transcript_unreadable': 'The confirmation could not be read. Reload the page and try again.',
    'words_required': 'Confirm at least one word.',
    'words_unstorable': 'The words contain a NUL character or an invalid Unicode code point; remove it and try again.',
    'words_too_long': 'The words can be at most 65,536 characters.',
    # LINE_ENDS: a line separator of a paste (U+2028, ...) would stay inside a line
    'words_line_break': 'The words hold a line break that cannot be kept, often from a paste. Retype that part and '
                        'confirm again.',
    'plays_unreadable': 'The play count must be a whole number.',
    'words_not_ready': 'There are no words to confirm yet.',
    'words_changed': 'The words changed since this page was loaded. Reload the page.',
    'words_already_confirmed': 'The words were already confirmed.',
    'file_not_signed': 'This document is not signed yet, so it has no file to download.',
    'file_unreadable': 'The file could not be read. Try again later.',
    'signed_not_discarded': 'A signed document cannot be discarded.',
    'discard_on_hold': 'Your practice must keep all its records for now, so nothing can be discarded.',
    'start_key_required': 'The recording must name the dictation it was made for. Reload the page.',
    'start_key_other': 'This recording was made for another dictation, so it was not stored. Reload the page.',
    'transcribe_again_not_now': 'This recording cannot be transcribed again now.',
    'transcribe_again_operator': 'A send of this dictation is waiting for CPT Studio to check it, so nothing more can be '
                                 'sent yet.',
    'transcribe_again_held': 'Transcription is paused on this installation. Try again later.',
    'print_name_required': 'Type the name to print.',
    'print_name_hidden': 'The name to print contains a character that cannot be seen or typed.',
    'print_name_too_long': 'The name to print can be at most 120 characters.',
    'print_name_letter': 'The name to print needs at least one letter or digit.',
    'print_name_not_printable': 'The name to print holds a character that cannot be printed. Type it without that '
                                'character.',
    'print_name_no_ink': 'The name to print would print nothing. Type it as it should print.',
    'print_name_username': 'The name to print cannot be your sign-in name. Type your name as it should print.',
    'print_name_person_only': 'Only a person can set a name to print.',
    'zone_unavailable': printzone.ZONE_UNAVAILABLE,
    'visit_not_storable': 'The recording cannot be stored right now. Try again later.',
    'not_recorded': read_audit.NOT_RECORDED,
    'rate_limited': house_api.RATE_LIMITED,
}

# --- limits (the contract's "limits") --------------------------------------------------------------------------------
BYTES_PER_SECOND = 32_000  # 16 kHz, mono, 16-bit
SEGMENT_MAX_BYTES = 480_000  # 15 seconds of pressed audio (DS-D-5)
SEGMENT_SCOPE = 'dictation.segments'  # the rate counter: settings.DICTATION_SEGMENT_LIMIT_PER_MEMBER per account
AUDIO_PART_BYTES = 4 * 1024 * 1024  # each part well inside nginx's response buffers (DS-D-42)
LIST_ROWS = 100
TRANSCRIPT_CHARS = 65_536
PRINT_NAME_CHARS = 120
TYPED_FIELDS = ('patient', 'date_of_birth', 'date_of_service', 'place_of_service', 'insurance', 'referring_clinician')
TYPED_TEXT_CHARS = 200
SAMPLES_PER_MS = 16
# getUserMedia's applied settings the page may store with a dictation (SPEC 3.2; not PHI), with each one's kind; a
# device's or group's id would identify a microphone, and none is accepted
MIC_KEYS = {'echoCancellation': bool, 'noiseSuppression': bool, 'autoGainControl': bool, 'sampleRate': int,
            'channelCount': int, 'sampleSize': int, 'latency': float}

_SEGMENT_INDEX = re.compile(r'[1-9][0-9]{0,2}')  # how many a recording may have: visit.max_pieces
_UUID_TEXT = re.compile(r'[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}')
_OFFSETS = re.compile(r'(?:[0-9]{1,7}(?:,[0-9]{1,7}){0,399})?')
_GAP = re.compile(r'(?:(?:paused|lost):[0-9]{1,5})?')
_CAPTURE = re.compile(r'[0-9]{1,6},[0-9]{1,6}')
_PART = re.compile(r'(?:0|[1-9][0-9]{0,3})')
_SHA256 = re.compile(r'[0-9a-f]{64}')
_DATE = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}')
# segments@1's text rule (SPEC 3.5): a segment ends after '.', '?' or '!' followed by white space, and at a line break
_SENTENCE_BREAK = re.compile(r'(?<=[.?!])[^\S\n]+')
# every line end but LF: the confirmed words are read a line at a time, by the page and by every agent
LINE_ENDS = frozenset('\r\x0b\x0c\x1c\x1d\x1e\x85\u2028\u2029')
OFFSET_HEADERS = ('X-Dictation-Presses', 'X-Dictation-Prerolls', 'X-Dictation-Releases')
FILE_TYPES = {NoteFile.PDF: 'application/pdf',
              NoteFile.DOCX: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'}


def _refuse(status, name):
    """Answer ``status`` with the contract's sentence ``name`` (studio.api.api_view turns this into the JSON answer)."""
    raise house_api.ApiError(status, SENTENCES[name])


def _store_refused(dictation, error, status, name):
    """``_refuse`` where the store could neither open nor keep a file of a dictation: the log alone says why. One
    discarded meanwhile took its files and their key with it: it answers as any that is gone does, and nothing is told."""
    if not Dictation.objects.filter(pk=dictation.pk).exists():
        raise Http404() from None
    log.error('dictation %s: a stored file could not be opened or stored (%s)', dictation.pk, audio_store.why(error))
    _refuse(status, name)


def _canonical(value) -> bytes:
    """The bytes a stored value is hashed as: the coder's own JSON form (studio/fable/client.py canonical)."""
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _whole(value, *, low=0, high=10 ** 9) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and low <= value <= high


def _recorded(request, kind, workspace_id, filters, *, count=None, as_of=None):
    """The served row of this read, before any byte (dictation.reads.record: 503 and nothing served when it fails)."""
    return reads.record(request, kind, workspace_id=workspace_id, filters=filters, count=count, as_of=as_of)


# --- the name to print (V1-D-3) and the practice's printed name ------------------------------------------------------

def normalised_name(value: str) -> str:
    """A name as the console stores one (studio/console.py _field): Unicode NFC, every run of white space - the no-break
    space among them - one space, the ends stripped."""
    return ' '.join(unicodedata.normalize('NFC', value).split())


def _xml_allowed(ch: str) -> bool:
    """XML 1.0's characters, the only ones a Word file can hold."""
    point = ord(ch)
    return (point in (0x9, 0xA, 0xD) or 0x20 <= point <= 0xD7FF or 0xE000 <= point <= 0xFFFD
            or 0x10000 <= point <= 0x10FFFF)


def prints_exactly(text: str) -> bool:
    """N11's printable rule on one printed string (SPEC 3.6): canonical_text leaves it as it is; the PDF's own filters
    change nothing in it (studio.physician_pdf's clean_text, then displayable for each of the report's text fonts, so
    every character can be drawn); and every character is allowed in Word's XML. Characters and positions only."""
    from studio import physician_pdf  # the report's fonts load on first use, never at import
    if canonical_text(text) != text or physician_pdf.clean_text(text) != text:
        return False
    if not all(_xml_allowed(ch) for ch in text):
        return False
    return all(physician_pdf.displayable(text, font) == text
               for font in (physician_pdf.BODY, physician_pdf.BODY_SEMI, physician_pdf.DISPLAY))


def prints_no_ink(text: str) -> bool:
    """Whether ``text`` prints no ink (studio.physician_pdf.blank): nothing, or only characters drawn with no outline."""
    from studio import physician_pdf
    return physician_pdf.blank(text)


# dictation.compose.name_problem's codes, each with its sentence
NAME_PROBLEMS = {'unset': 'print_name_required', 'not_normalised': 'print_name_hidden', 'hidden': 'print_name_hidden',
                 'too_long': 'print_name_too_long', 'no_letter_or_digit': 'print_name_letter',
                 'unprintable': 'print_name_not_printable', 'no_ink': 'print_name_no_ink',
                 'username': 'print_name_username'}


def print_name_problem(value, user):
    """(the stored form, None) when ``value`` may be ``user``'s name to print, else (the stored form or '', the name of
    the contract's sentence). The rule is dictation.compose.name_problem's, applied to the stored form (V1-D-3); a
    character that cannot be seen or typed is refused before normalising too, as the console reads a name."""
    if not isinstance(value, str):
        return '', 'print_name_required'
    if console.hidden_in(value):
        return '', 'print_name_hidden'
    stored = normalised_name(value)
    return stored, NAME_PROBLEMS.get(compose.name_problem(stored, user.get_username()))


def name_in_force(membership):
    """The membership's latest PrintName row (append-only: the highest id is in force), or None."""
    return compose.print_name(membership)


def name_in_force_problem(membership, user):
    """None when the membership's name to print in force may print, else the contract's sentence name: 'name_unset' (no
    row, or a row holding nothing), 'name_not_printable' (a row that fails a rule, or is not in the stored form)."""
    row = name_in_force(membership)
    if row is None or not row.name.strip():
        return 'name_unset'
    stored, problem = print_name_problem(row.name, user)
    if problem is not None or stored != row.name:
        return 'name_not_printable'
    return None


def print_name_payload(membership, user) -> dict:
    """The doctor's name to print in force, for their own recorded reads: whether one is set, the name, and whether it
    may print."""
    row = name_in_force(membership)
    if row is None or not row.name.strip():
        return {'set': False, 'name': None, 'printable': False}
    return {'set': True, 'name': row.name, 'printable': name_in_force_problem(membership, user) is None}


def practice_name_prints(workspace) -> bool:
    """Whether the practice's name (the letterhead, Workspace.name) passes N11 and prints ink (V1-D-3)."""
    name = workspace.name or ''
    return prints_exactly(name) and not prints_no_ink(name)


# --- start ------------------------------------------------------------------------------------------------------------

def _uuid_value(value, refusal):
    if not isinstance(value, str) or not _UUID_TEXT.fullmatch(value):
        _refuse(400, refusal)
    return uuid.UUID(value)


def _valid_date(text: str) -> bool:
    if not _DATE.fullmatch(text):
        return False
    try:
        date.fromisoformat(text)
    except ValueError:
        return False
    return True


def _typed(value) -> dict:
    """The six typed fields (V1-D-3) as stored: exactly those keys, each a string the database can store exactly (never
    changed), at most 200 characters; dates empty or YYYY-MM-DD; insurance empty (not sure) or one of the house's."""
    if (not isinstance(value, dict) or set(value) != set(TYPED_FIELDS)
            or not all(isinstance(item, str) for item in value.values())):
        _refuse(400, 'typed_unreadable')
    typed = {name: value[name] for name in TYPED_FIELDS}
    for text in typed.values():
        if house_api.UNSTORABLE.search(text):
            _refuse(400, 'typed_unstorable')
        if len(text) > TYPED_TEXT_CHARS:
            _refuse(400, 'typed_too_long')
    for name, refusal in (('date_of_birth', 'date_of_birth_form'), ('date_of_service', 'date_of_service_form')):
        if typed[name] and not _valid_date(typed[name]):
            _refuse(400, refusal)
    if typed['insurance'] == '':
        typed['insurance'] = 'unknown'
    elif typed['insurance'] not in house_jobs.INSURANCE:
        _refuse(400, 'insurance_choice')
    return typed


def _mic_settings(value) -> dict:
    """getUserMedia's applied settings (MIC_KEYS), each of its kind or null; nothing else."""
    if value is None:
        return {}
    if not isinstance(value, dict) or len(value) > len(MIC_KEYS):
        _refuse(400, 'mic_unreadable')
    out = {}
    for key, item in value.items():
        kind = MIC_KEYS.get(key)
        if kind is None:
            _refuse(400, 'mic_unreadable')
        if item is not None:
            if kind is bool:
                fits = isinstance(item, bool)
            elif kind is int:
                fits = _whole(item, high=1_000_000)
            else:
                fits = (isinstance(item, (int, float)) and not isinstance(item, bool) and math.isfinite(item)
                        and 0 <= item <= 60)
            if not fits:
                _refuse(400, 'mic_unreadable')
        out[key] = item
    return out


def library_type(type_id, version=None):
    """(id, version, sha256) of the library's type ``type_id`` - at ``version``, when one is named - or None. Any doctor
    may dictate any document of the library, whatever the practice's specialties (the owner's D1304)."""
    kind = library.find(type_id)
    if kind is None or version not in (None, kind.version):
        return None
    return kind.id, kind.version, kind.sha256


def _same_start(stored, user, template_id, version, typed, auto=False, adds_to=None,
                recorded_as=Dictation.DICTATED) -> bool:
    """Whether ``stored`` is the dictation this start repeats: its author's, recorded and started the same way with the
    same typed fields - by hand in the same type, or in Auto, whatever type was stored on it since - or as an addendum to
    the same document."""
    if stored.author_id != user.pk or stored.adds_to_id != adds_to or stored.recorded_as != recorded_as:
        return False
    if adds_to is not None:
        return True
    if auto:
        return stored.choose_mode == Dictation.AUTO and stored.typed == typed
    return (stored.choose_mode == Dictation.DOCTOR and stored.template_id == template_id
            and stored.template_version == version and stored.typed == typed)


def start(request, membership):
    """POST /api/dictations: a new dictation (the contract's "start"). Every refusal writes nothing; a repeat of the
    page's start (its client_key, with the same template and typed fields) answers the stored dictation.

    Auto: a body whose `auto` is true, and that names no template_id and no template_version (else 'auto_and_template'),
    starts a dictation with no type (template '' / 0 / '', choose_mode auto): the hearing agent reads it from the
    confirmed words (dictation.agents), or the doctor chooses it when it cannot. Any other value of `auto` is a start by
    hand. Every other refusal holds for both.

    An addendum: a body with `adds_to`, a signed document of the doctor's own, names no type and no typed field (else
    'addendum_alone'): its type is library.ADDENDUM, and its header that document's as it was signed.

    A visit: `recorded_as` "visit" records doctor and patient together. Its start names the wording its doctor confirmed,
    that everybody in the room was asked and said yes (`everyone_agreed`, visit.AGREED); no other start is asked for it."""
    data = house_api._payload(request)
    if data.get('synthetic_attestation') is not True:
        _refuse(400, 'attestation_required')
    recorded_as = data.get('recorded_as', Dictation.DICTATED)
    if recorded_as not in (Dictation.DICTATED, Dictation.VISIT):
        _refuse(400, 'recorded_as_unreadable')
    whole = recorded_as == Dictation.VISIT
    if whole and data.get('everyone_agreed') != visit.AGREED:
        _refuse(400, 'agreement_required')
    auto, adds_to = data.get('auto') is True, None
    if 'adds_to' in data:
        if {'auto', 'template_id', 'template_version', 'typed', 'recorded_as', 'everyone_agreed'}.intersection(data):
            _refuse(400, 'addendum_alone')
        adds_to = reads.scoped(request, data['adds_to'], kind=reads.DETAIL, route='start').pk
        template_id, version = library.ADDENDUM.id, library.ADDENDUM.version
    elif auto:
        if 'template_id' in data or 'template_version' in data:
            _refuse(400, 'auto_and_template')
        template_id, version = '', 0
    else:
        template_id, version = data.get('template_id'), data.get('template_version')
        if not isinstance(template_id, str) or not template_id or not _whole(version, low=1):
            _refuse(400, 'template_required')
    client_key = _uuid_value(data.get('client_key'), 'client_key_required')
    typed = _typed(data.get('typed')) if adds_to is None else None
    mic = _mic_settings(data.get('mic_settings'))
    stored = Dictation.objects.filter(workspace_id=membership.workspace_id, client_key=client_key).first()
    if stored is not None:
        if _same_start(stored, request.user, template_id, version, typed, auto, adds_to, recorded_as):
            return JsonResponse({'id': str(stored.pk), 'state': stored.state}, status=200)
        _refuse(409, 'client_key_used')
    if Dictation.objects.filter(workspace_id=membership.workspace_id, pk=client_key).exists():
        _refuse(409, 'client_key_used')  # kept for what would stand in for that dictation (sweeps.keep_runs)
    if whole and not visit.open_now():
        _refuse(409, 'visit_not_open')
    problem = name_in_force_problem(membership, request.user)
    if problem is not None:
        _refuse(409, problem)
    if not practice_name_prints(membership.workspace):
        _refuse(409, 'practice_name_not_printable')
    zone = zones.name_of(membership.workspace)  # and the dictation keeps it, whatever the practice chooses later
    try:
        printzone.zone(zone)
    except printzone.ZoneUnavailable:
        _refuse(503, 'zone_unavailable')
    if auto:
        chosen = ('', 0, '')  # no type yet: it is heard in the confirmed words
    elif adds_to is not None:
        chosen = (template_id, version, library.ADDENDUM.sha256)
    else:
        chosen = library_type(template_id, version)
        if chosen is None:
            _refuse(400, 'template_unavailable')
    if whole and file_crypto.enabled():  # told before anybody speaks: a visit's page goes on when a piece is not stored
        try:
            file_crypto.seal(membership.workspace_id, b'', 'key')
        except file_crypto.KeyUnavailable:
            _refuse(503, 'visit_not_storable')
    now = timezone.now()
    try:
        with transaction.atomic():
            if adds_to is not None:
                first = compose.first_locked(adds_to, membership.workspace_id, request.user.pk)
                if first is None:
                    _refuse(409, 'addendum_to_signed')
                typed = compose.signed_fields(first, first.signature)
            made = Dictation.objects.create(
                workspace_id=membership.workspace_id, author=request.user, client_key=client_key, attested_at=now,
                attested_by=request.user, template_id=chosen[0], template_version=chosen[1], template_sha256=chosen[2],
                choose_mode=Dictation.AUTO if auto else Dictation.DOCTOR, adds_to_id=adds_to, recorded_as=recorded_as,
                agreed_at=now if whole else None, agreed_words=visit.AGREED if whole else '',
                time_zone=zone, typed=typed, state=Dictation.RECORDING, mic_settings=mic, last_change_at=now)
            audit.record(membership.workspace, 'dictation.started', actor=request.user, dictation=str(made.pk),
                         template=chosen[0], version=chosen[1], **({'auto': True} if auto else {}),
                         **({'adds_to': str(adds_to)} if adds_to is not None else {}),
                         **({'recorded_as': recorded_as, 'agreed': made.agreed_words} if whole else {}))
    except IntegrityError:  # the same key started at the same moment: the other start won; answer as a repeat
        stored = Dictation.objects.filter(workspace_id=membership.workspace_id, client_key=client_key).first()
        if stored is not None and _same_start(stored, request.user, template_id, version, typed, auto, adds_to,
                                              recorded_as):
            return JsonResponse({'id': str(stored.pk), 'state': stored.state}, status=200)
        _refuse(409, 'client_key_used')
    return JsonResponse({'id': str(made.pk), 'state': made.state}, status=201)


# --- the list (GET) and the start (POST) share one address, as the house's /api/encounters does --------------------

def _type(dictation) -> dict:
    """The type ``dictation`` is written as, with the name the page shows; '' while none is chosen. An addendum's is its
    own, whatever a release before addenda kept there."""
    if dictation.adds_to_id:
        kind = library.ADDENDUM
        return {'id': kind.id, 'version': kind.version, 'name': kind.name}
    return {'id': dictation.template_id, 'version': dictation.template_version,
            'name': compose.kind_of(dictation).name if dictation.template_id else ''}


def addenda(ids) -> dict:
    """The signed addenda to each of the documents ``ids`` that has any, oldest first."""
    found = {}
    for made in Dictation.objects.filter(adds_to__in=ids, state=Dictation.SIGNED).order_by('signed_at'):
        found.setdefault(made.adds_to_id, []).append(_signed(made))
    return found


def _signed(addendum) -> dict:
    return {'id': str(addendum.pk), 'signed': printzone.stamp(addendum.signed_at, addendum.time_zone)}


def _document(dictation):
    """The signed document of ``dictation``'s page - the one an addendum adds to, or itself once it is signed - with its
    header as signed and its addenda; None for any other. On the page of a signed one, which offers another addendum,
    ``begun`` names those its doctor has begun and not signed, oldest first, when there are any: nobody else is ever
    told of one (addenda), and this page is its doctor's alone."""
    first = dictation.adds_to if dictation.adds_to_id else dictation if dictation.state == Dictation.SIGNED else None
    if first is None:
        return None
    signature = first.signature
    added = list(Dictation.objects.filter(adds_to=first).order_by('signed_at', 'created_at'))
    begun = [{'id': str(made.pk), 'begun': printzone.stamp(made.created_at, made.time_zone)} for made in added
             if made.state != Dictation.SIGNED and made.author_id == dictation.author_id]
    return {'id': str(first.pk), 'title': compose.signed_title(signature),
            'reference': note_document.reference(signature.pk),
            'signed': printzone.stamp(signature.signed_at, first.time_zone),
            'fields': compose.header(compose.signed_fields(first, signature)),
            'addenda': [_signed(made) for made in added if made.state == Dictation.SIGNED],
            **({'begun': begun} if begun and dictation.state == Dictation.SIGNED else {})}


def _visits(shown) -> dict:
    """What the row of each visit of ``shown`` tells it by, for nobody chose or dictated a title for it: its patient, and how
    much is recorded, in milliseconds: its length once it is finished, else what its pieces hold so far."""
    visits = [item for item in shown if visit.is_visit(item)]
    lengths = {item.pk: visit.sound_ms(item) for item in visits}
    running = [pk for pk, length in lengths.items() if length is None]
    if running:
        held = dict(AudioSegment.objects.filter(dictation__in=running).values('dictation').annotate(
            bytes=Sum('size')).values_list('dictation', 'bytes'))
        lengths.update({pk: held.get(pk, 0) * 1000 // BYTES_PER_SECOND for pk in running})
    return {pk: {'patient': name, 'ms': lengths[pk]} for pk, name in compose.patient_names(visits).items()}


def _list_row(dictation, held, added, visits) -> dict:
    first = dictation.adds_to
    return {'id': str(dictation.pk), 'state': dictation.state, 'failure_kind': dictation.failure_kind,
            'recorded_as': dictation.recorded_as,
            **({'visit': visits[dictation.pk]} if dictation.pk in visits else {}),
            'template': _type(dictation),
            'adds_to': None if first is None else {'id': str(first.pk), 'name': _type(first)['name'],
                                                   'signed': printzone.stamp(first.signed_at, first.time_zone)},
            'addenda': added.get(dictation.pk, []),
            'times': reads.times(dictation, held=held)}


@read_audit.phi_read(read_audit.DICTATION_LIST)
def dictations(request):
    """GET: the doctor's own dictations (the contract's "list"), unsigned first then signed, at most LIST_ROWS, with their
    name to print; recorded as dictation.list naming the dictations shown, before the answer - at most one row a minute
    per sign-in for the same dictations in the same order (dictation.reads.list_seen_recently). POST: start()."""
    membership = request.dictation_membership
    if request.method == 'POST':
        return start(request, membership)
    own = Dictation.objects.filter(workspace_id=membership.workspace_id, author_id=request.user.pk
                                   ).select_related('adds_to')
    unsigned = list(own.filter(signed_at__isnull=True).order_by('-created_at', '-pk')[:LIST_ROWS + 1])
    more = len(unsigned) > LIST_ROWS
    unsigned = unsigned[:LIST_ROWS]
    room = LIST_ROWS - len(unsigned)
    signed = list(own.filter(signed_at__isnull=False).order_by('-signed_at', '-pk')[:room + 1])
    more = more or len(signed) > room
    shown = unsigned + signed[:room]
    try:
        held = legal_hold.is_held(membership.workspace_id)
        added, visits = addenda([item.pk for item in shown]), _visits(shown)
        rows = [_list_row(item, held, added, visits) for item in shown]
    except printzone.ZoneUnavailable:
        _refuse(503, 'zone_unavailable')
    answer = {'dictations': rows, 'more': more, 'held': held,
              'print_name': print_name_payload(membership, request.user)}
    ids = [row['id'] for row in rows]
    if not reads.list_seen_recently(request, membership.workspace_id, ids):
        _recorded(request, reads.LIST, membership.workspace_id, {'dictations': ids}, count=len(ids),
                  as_of=timezone.now())
    return JsonResponse(answer)


# --- the detail ----------------------------------------------------------------------------------------------------

def _transcript(version):
    if version is None:
        return None
    return {'text': version.text, 'words': version.words, 'segments': version.segments, 'sha256': version.sha256}


def _latest_transcript(dictation, kind):
    return TranscriptVersion.objects.filter(dictation=dictation, kind=kind).order_by('-id').first()


def _transcripts(dictation) -> dict:
    """What the detail tells of what was said: a dictation's two transcripts. A visit's words are `words`' to answer: here,
    where the page asks every few seconds, the digest of the transcript that route answers (visit.words_of), read without
    its text, and where the recording stopped."""
    if visit.is_visit(dictation):
        version = (TranscriptVersion.objects.filter(dictation=dictation).only('sha256', 'counts')
                   .order_by('kind', '-id').first())  # 'doctor' before 'machine'
        return {'machine': None, 'doctor': None, 'machine_sha256': None if version is None else version.sha256,
                'breaks': [] if version is None else visit.breaks(version)}
    machine = _latest_transcript(dictation, TranscriptVersion.MACHINE)
    # machine_sha256 (DICT-R-10, laneINT2/WALK-REPAIR.md): the machine transcript's digest again, under the key the
    # confirmation sends it back by, so the page's source never carries the bare word its hygiene scan refuses
    # (DS-32: the shared denylist's pattern on the page bundle)
    return {'machine': _transcript(machine),
            'doctor': _transcript(_latest_transcript(dictation, TranscriptVersion.DOCTOR)),
            'machine_sha256': None if machine is None else machine.sha256}


def _run(dictation, *purposes):
    """The state and outcome of the newest run for ``purposes``, or None; what it sent and was answered is not read."""
    return (DictationRun.objects.filter(dictation=dictation, purpose__in=purposes).order_by('-created_at')
            .values('state', 'outcome').first())


NOTE_STEPS = (DictationRun.PICK_TYPE, DictationRun.WRITE_NOTE, DictationRun.CHECK_NOTE, DictationRun.FIX_NOTE)


def audio_parts(size) -> int:
    """How many parts of at most AUDIO_PART_BYTES a stored WAV of ``size`` bytes is served in."""
    return max(1, -(-int(size) // AUDIO_PART_BYTES))


def _detail_payload(request, dictation) -> dict:
    """Everything the detail read answers (the contract's "detail"); printzone.ZoneUnavailable while the zone cannot
    load, raised before anything is recorded."""
    membership = request.dictation_membership
    held = legal_hold.is_held(dictation.workspace_id)
    times = reads.times(dictation, held=held)
    pieces = list(AudioSegment.objects.filter(dictation=dictation).order_by('index').values(
        'index', 'size', 'gap', 'created_at'))
    audio, kept = None, dictation.audio_deleted_at is None
    if visit.is_visit(dictation):  # its sound stays in its pieces, and each is a part of it
        if dictation.state == Dictation.RECORDING:
            last = visit.last_sound(dictation, pieces)
            times.update({'last_sound': printzone.stamp(last, dictation.time_zone)} if pieces else {},
                         last_sound_ago=int((timezone.now() - last).total_seconds()))
        if kept and (length := visit.sound_ms(dictation)) is not None:
            audio = {'parts': len(pieces), 'bytes': sum(piece['size'] for piece in pieces), 'ms': length}
    elif kept and dictation.wav_name and dictation.wav_size:
        audio = {'parts': audio_parts(dictation.wav_size), 'bytes': dictation.wav_size, 'ms': dictation.audio_ms}
    job = DictationJob.objects.filter(dictation=dictation).order_by('-created_at', '-id').first()
    files = set(NoteFile.objects.filter(signature__dictation=dictation).values_list('fmt', flat=True))
    link = DictationLink.objects.filter(dictation=dictation).select_related('revision').first()
    # signed while its practice's uploads were paused, a coded note's coding waits; a letter or a schedule is never coded
    waits = False
    if dictation.state == Dictation.SIGNED and link is None:
        signed = NoteSignature.objects.filter(dictation=dictation).values_list('draft_id', flat=True).first()
        waits = signed is not None and handoff.coded(signed)
    return {
        'id': str(dictation.pk), 'state': dictation.state, 'failure_kind': dictation.failure_kind,
        'recorded_as': dictation.recorded_as,
        'agreed': None if dictation.agreed_at is None else printzone.stamp(dictation.agreed_at, dictation.time_zone),
        # the start's key, which every upload and Finish names again (PAGE-1: X-Dictation-Start)
        'client_key': str(dictation.client_key),
        'template': _type(dictation),
        'choose_mode': dictation.choose_mode,
        'typed_as_started': {name: str((dictation.typed or {}).get(name, '')) for name in TYPED_FIELDS},
        'times': times, 'held': held, 'segments': [{'index': piece['index'], 'size': piece['size']} for piece in pieces],
        'audio': audio, 'transcript': _transcripts(dictation),
        'document': _document(dictation),
        'review': compose.review_payload(dictation),
        'processing': {'job': None if job is None else {'kind': job.kind, 'state': job.state},
                       'speech_run': _run(dictation, DictationRun.TRANSCRIBE),
                       'note_run': _run(dictation, *NOTE_STEPS),
                       'waits': reads.waits(dictation.pk),
                       'responding': house_jobs.worker_responding(name='dictation')},
        'files': {NoteFile.PDF: NoteFile.PDF in files, NoteFile.DOCX: NoteFile.DOCX in files},
        'coded_document': None if link is None else str(link.revision.encounter_id),
        'coding_waits': waits,
        'print_name': print_name_payload(membership, request.user),
    }


@read_audit.phi_read(read_audit.DICTATION_DETAIL)
def detail(request, dictation_id):
    """GET /api/dictations/<id>: the doctor's own dictation (the contract's "detail"): its state, times, recording,
    transcripts, lane N's review payload and what is processing; recorded as dictation.detail before the answer, at most
    one row a minute per sign-in and dictation (dictation.reads.detail_seen_recently)."""
    dictation = reads.scoped(request, dictation_id, kind=reads.DETAIL)
    try:
        answer = _detail_payload(request, dictation)
    except printzone.ZoneUnavailable:
        _refuse(503, 'zone_unavailable')
    except (Dictation.DoesNotExist, NoteSignature.DoesNotExist):  # its document destroyed meanwhile (studio.disposal)
        reads.scoped(request, dictation_id, kind=reads.DETAIL)  # then this is a 404
        raise
    if not reads.detail_seen_recently(request, dictation.pk):
        _recorded(request, reads.DETAIL, dictation.workspace_id, reads.dictation_filters(dictation.pk))
    return JsonResponse(answer)


@read_audit.phi_read(read_audit.DICTATION_DETAIL)
def words(request, dictation_id):
    """GET /api/dictations/<id>/words: what was said on a visit, line by line (the contract's "words"). The detail, which
    the page reads every few seconds, names only its digest; every read here writes a row of its own."""
    dictation = reads.scoped(request, dictation_id, kind=reads.DETAIL, route='words')
    if not visit.is_visit(dictation):
        raise Http404()
    version, lines = visit.words_of(dictation)
    if version is None:
        _refuse(409, 'talk_not_ready')
    _recorded(request, reads.DETAIL, dictation.workspace_id, reads.dictation_filters(dictation.pk, words=True))
    return JsonResponse({'id': str(dictation.pk), 'machine_sha256': version.sha256, 'lines': lines,
                         'breaks': visit.breaks(version)})


# --- segments (DS-11, V1-D-24) ----------------------------------------------------------------------------------------

def _offset_values(text):
    return [int(item) for item in text.split(',')] if text else []


def capture_offsets(request, samples, whole=False):
    """The three offset headers of a segment of ``samples`` samples, verbatim, when each is digits and commas in
    V1-D-24's shape (absent or empty: none); press and pre-roll lists of equal length; each press below the segment's
    sample count, each release at most it, each pre-roll at most DICTATION_PREROLL_MS x 16. Of a visit (``whole``) a
    piece holds at most one press, a take's beginning at its first sample, with no pre-roll. Anything else refused."""
    texts = []
    for header in OFFSET_HEADERS:
        text = request.headers.get(header, '')
        if not isinstance(text, str) or not text.isascii() or not _OFFSETS.fullmatch(text):
            _refuse(400, 'segment_timing_unreadable')
        texts.append(text)
    presses, prerolls, releases = (_offset_values(text) for text in texts)
    if (len(presses) != len(prerolls) or any(press >= samples for press in presses)
            or any(release > samples for release in releases)
            or any(preroll > settings.DICTATION_PREROLL_MS * SAMPLES_PER_MS for preroll in prerolls)
            or (whole and (presses, prerolls) not in (([], []), ([0], [0])))):
        _refuse(400, 'segment_timing_unreadable')
    return texts


def capture_gap(request) -> str:
    """X-Dictation-Gap of a visit's piece, verbatim: how long nothing was recorded before it, and why; '' for none."""
    text = request.headers.get('X-Dictation-Gap', '')
    if not isinstance(text, str) or not text.isascii() or not _GAP.fullmatch(text):
        _refuse(400, 'segment_timing_unreadable')
    return text


def _segment_answer(row) -> dict:
    return {'id': row.pk, 'index': row.index, 'size': row.size, 'sha256': row.sha256}


def start_key_matches(request, dictation):
    """PAGE-1 (the review repair): an upload or a Finish names the dictation its page recorded it for twice - the
    path's id, and X-Dictation-Start, that dictation's start key (Dictation.client_key, which the page's start sent and
    the detail gives back): a take recorded on one Dictate screen is never stored in another dictation. Refused before
    anything is read or stored: absent or not a UUID 400, another dictation's 409."""
    named = _uuid_value(request.headers.get('X-Dictation-Start'), 'start_key_required')
    if named != dictation.client_key:
        _refuse(409, 'start_key_other')


def segments(request, dictation_id):
    """POST /api/dictations/<id>/segments: one raw PCM segment (the contract's "segments"). Counted against the
    member's limit first; every refusal stores nothing; a true repeat (index, key and bytes) answers the stored row."""
    membership = request.dictation_membership
    dictation = reads.scoped(request, dictation_id, kind=reads.DETAIL, route='segments')
    # counted outside any transaction, so a refused request still counts (studio.rate)
    house_api._limited(request, SEGMENT_SCOPE, request.user.pk, settings.DICTATION_SEGMENT_LIMIT_PER_MEMBER,
                       workspace_id=membership.workspace_id)
    if request.content_type != 'application/octet-stream':
        _refuse(400, 'segment_raw_only')
    index_text = request.headers.get('X-Dictation-Segment', '')
    if not isinstance(index_text, str) or not index_text.isascii() or not _SEGMENT_INDEX.fullmatch(index_text):
        _refuse(400, 'segment_index_required')
    index = int(index_text)
    key = _uuid_value(request.headers.get('X-Dictation-Key'), 'segment_key_required')
    start_key_matches(request, dictation)
    data = request.body
    if not data:
        _refuse(400, 'segment_empty')
    if len(data) > SEGMENT_MAX_BYTES:
        _refuse(413, 'segment_too_large')
    if len(data) % 2:
        _refuse(400, 'segment_not_whole')
    whole = visit.is_visit(dictation)
    presses, prerolls, releases = capture_offsets(request, len(data) // 2, whole)
    gap = capture_gap(request) if whole else ''
    digest = _sha256(data)
    with transaction.atomic():
        locked = reads.locked(dictation)
        stored = {row.index: row for row in AudioSegment.objects.filter(dictation=locked)}
        same = stored.get(index)
        if same is not None:
            if same.client_key == key and same.sha256 == digest and same.size == len(data):
                return JsonResponse(_segment_answer(same), status=200)
            _refuse(409, 'segment_conflict')
        if any(row.client_key == key for row in stored.values()):
            _refuse(409, 'segment_conflict')
        if locked.finished_at is not None or locked.state != Dictation.RECORDING:
            _refuse(409, 'dictation_finished')
        if whole and not visit.open_now():
            _refuse(409, 'visit_not_open')  # begun before; what is stored of it can still be finished
        if (index > visit.max_pieces(locked) or sum(row.size for row in stored.values()) + len(data)
                > visit.max_seconds(locked) * BYTES_PER_SECOND):
            _refuse(409, 'recording_full')  # refused whole: a recording is never cut
        try:
            saved = audio_store.store_segment(locked, data)
        except (audio_store.StoreRefused, file_crypto.FileCryptoError, OSError) as error:
            _store_refused(locked, error, 503, 'segment_not_stored')
        if saved.sha256 != digest or saved.size != len(data):
            _refuse(503, 'segment_not_stored')
        row = AudioSegment.objects.create(
            dictation=locked, index=index, client_key=key, size=len(data), sha256=digest,
            request_id=request_meta.request_id(request), stored_name=saved.name, presses=presses, prerolls=prerolls,
            releases=releases, gap=gap)
        locked.last_change_at = timezone.now()
        locked.save(update_fields=['last_change_at'])
    return JsonResponse(_segment_answer(row), status=201)


# --- finish -----------------------------------------------------------------------------------------------------------

def segments_sha256(rows) -> str:
    """The sha256 of the segments' sha256 values (lowercase hex) in index order, joined by one line feed, as ASCII."""
    return _sha256('\n'.join(row.sha256 for row in sorted(rows, key=lambda row: row.index)).encode('ascii'))


def _finish_answer(dictation, joined, job) -> dict:
    return {'id': str(dictation.pk), 'state': dictation.state, 'segment_count': dictation.segment_count,
            'byte_total': dictation.byte_total, 'segments_sha256': joined, 'job': None if job is None else job.pk}


def finish(request, dictation_id):
    """POST /api/dictations/<id>/finish (the contract's "finish"): the count and byte total must equal the stored
    segments, numbered 1 to the count; X-Dictation-Capture's two counts are stored; the transcription is queued. The sound
    of a visit stays in its segments, and from now on it can be played."""
    membership = request.dictation_membership
    dictation = reads.scoped(request, dictation_id, kind=reads.DETAIL, route='finish')
    data = house_api._payload(request)
    count, total = data.get('segment_count'), data.get('byte_total')
    if not _whole(count) or not _whole(total):
        _refuse(400, 'finish_counts_required')
    capture = request.headers.get('X-Dictation-Capture', '')
    if not isinstance(capture, str) or not capture.isascii() or not _CAPTURE.fullmatch(capture):
        _refuse(400, 'capture_unreadable')
    start_key_matches(request, dictation)
    drift, clipped = (int(item) for item in capture.split(','))
    with transaction.atomic():
        locked = reads.locked(dictation)
        rows = list(AudioSegment.objects.filter(dictation=locked).order_by('index'))
        joined = segments_sha256(rows)
        if locked.finished_at is not None or locked.state != Dictation.RECORDING:
            if (locked.finished_at is not None and (locked.segment_count, locked.byte_total, locked.capture_drift_takes,
                                                    locked.capture_clipped_takes) == (count, total, drift, clipped)):
                job = DictationJob.objects.filter(dictation=locked, kind=DictationJob.TRANSCRIBE).order_by(
                    '-created_at', '-id').first()
                return JsonResponse(_finish_answer(locked, joined, job))
            _refuse(409, 'already_finished')
        if not rows:
            _refuse(409, 'nothing_recorded')
        if (count != len(rows) or [row.index for row in rows] != list(range(1, count + 1))
                or total != sum(row.size for row in rows)):
            _refuse(409, 'recording_incomplete')
        now = timezone.now()
        locked.segment_count, locked.byte_total = count, total
        locked.capture_drift_takes, locked.capture_clipped_takes = drift, clipped
        locked.state, locked.finished_at, locked.last_change_at = Dictation.TRANSCRIBING, now, now
        locked.save(update_fields=['segment_count', 'byte_total', 'capture_drift_takes', 'capture_clipped_takes',
                                   'state', 'finished_at', 'last_change_at'])
        job = DictationJob.objects.create(dictation=locked, kind=DictationJob.TRANSCRIBE, requested_by=request.user)
        audit.record(membership.workspace, 'dictation.finished', actor=request.user, dictation=str(locked.pk),
                     count=count, bytes=total, segments_sha256=joined)
    return JsonResponse(_finish_answer(locked, joined, job))


# --- the recording, in parts (V1-D-4, V1-D-11) ------------------------------------------------------------------------

def _visit_audio(dictation, part) -> bytes:
    """Piece ``part`` + 1 of a visit's recording, as it was sent; cut out of the WAV where an earlier release, which knows
    no visit, joined its pieces into one and removed their files."""
    if visit.sound_ms(dictation) is None:
        _refuse(409, 'audio_not_ready')
    on = AudioSegment.objects.filter(dictation=dictation, index__gt=part).order_by('index')  # this piece and all after it
    piece = on.first()
    if piece is None:
        _refuse(400, 'audio_part_required')
    if dictation.wav_name:
        start = dictation.wav_size - sum(on.values_list('size', flat=True))
        return audio_store.read_wav(dictation, dictation.wav_name, dictation.wav_sha256)[start:start + piece.size]
    return audio_store.read_segment(dictation, piece.stored_name, piece.sha256)


def _wav_part(dictation, part) -> bytes:
    """Part ``part`` of the WAV made of a dictation's recording."""
    if not dictation.wav_name or not dictation.wav_size:
        _refuse(409, 'audio_not_ready')
    if part >= audio_parts(dictation.wav_size):
        _refuse(400, 'audio_part_required')
    wav = audio_store.read_wav(dictation, dictation.wav_name, dictation.wav_sha256)
    if len(wav) != dictation.wav_size:
        _refuse(409, 'audio_unreadable')
    return wav[part * AUDIO_PART_BYTES:(part + 1) * AUDIO_PART_BYTES]


@read_audit.phi_read(read_audit.DICTATION_AUDIO)
def audio(request, dictation_id):
    """GET /api/dictations/<id>/audio?part=<n> (the contract's "audio"): part n of the stored WAV, or piece n + 1 of a
    visit, opened by its own format through dictation.audio_store (never the stored bytes: a sealed file is opened first),
    recorded as dictation.audio before any byte, one row per part."""
    dictation = reads.scoped(request, dictation_id, kind=reads.AUDIO)
    asked = request.GET.getlist('part')
    if len(asked) != 1 or not asked[0].isascii() or not _PART.fullmatch(asked[0]):
        _refuse(400, 'audio_part_required')
    part = int(asked[0])
    if dictation.audio_deleted_at is not None:
        _refuse(409, 'audio_deleted')
    try:
        piece = (_visit_audio if visit.is_visit(dictation) else _wav_part)(dictation, part)
    except (audio_store.StoreRefused, file_crypto.FileCryptoError, OSError) as error:
        _store_refused(dictation, error, 409, 'audio_unreadable')
    _recorded(request, reads.AUDIO, dictation.workspace_id, reads.dictation_filters(dictation.pk, part=part))
    return HttpResponse(piece, content_type='application/octet-stream')


# --- the confirmed words (SPEC 3.5) -----------------------------------------------------------------------------------

def word_key(word: str) -> str:
    """A word's key, as the checks read one (SPEC 3.6): NFC, leading and trailing punctuation (Unicode category P)
    removed, case-folded."""
    word = unicodedata.normalize('NFC', word)
    start, end = 0, len(word)
    while start < end and unicodedata.category(word[start]).startswith('P'):
        start += 1
    while end > start and unicodedata.category(word[end - 1]).startswith('P'):
        end -= 1
    return word[start:end].casefold()


def _milliseconds(value):
    return value if _whole(value, high=24 * 3600 * 1000) else None


def machine_words(version) -> list:
    """(text, start ms or None, end ms or None) of each word of lane W's stored machine transcript: its ``words`` items
    with a text of their own (not white space, not a spacing or an audio event), with their whole-millisecond times
    (start_ms and end_ms, or start and end); a shape it cannot read gives no times, never a guess."""
    out = []
    for item in version.words if isinstance(version.words, list) else []:
        if not isinstance(item, dict) or not isinstance(item.get('text'), str) or not item['text'].strip():
            continue
        if item.get('type', item.get('kind')) in ('spacing', 'audio_event'):
            continue
        start = _milliseconds(item.get('start_ms', item.get('start')))
        end = _milliseconds(item.get('end_ms', item.get('end')))
        out.append((item['text'], start, end) if start is not None and end is not None and start <= end
                   else (item['text'], None, None))
    return out


# The alignment's bounds (the confirmed words against the machine's, for their times only): a gap of the two word lists
# is compared word by word only when it holds at most GAP_CELLS pairs, since difflib's matcher is worse than quadratic
# on repetitive words (measured: 2,600 words of 'the' against 'the a' took 285 s, past the web's 120 s timeout); a larger
# gap is split at the words found exactly once on each side; one with none, or any gap once ALIGN_BUDGET word visits are
# spent, is left unaligned, and its words have no time (SPEC 3.5's 'or None').
GAP_CELLS = 10_000
ALIGN_BUDGET = 2_000_000


def _increasing(pairs):
    """The longest run of ``pairs`` (sorted by their first position) whose second positions increase."""
    tails, ends, before = [], [], [None] * len(pairs)
    for index, (_i, j) in enumerate(pairs):
        place = bisect.bisect_left(tails, j)
        if place == len(tails):
            tails.append(j)
            ends.append(index)
        else:
            tails[place], ends[place] = j, index
        before[index] = ends[place - 1] if place else None
    run, index = [], ends[-1] if ends else None
    while index is not None:
        run.append(pairs[index])
        index = before[index]
    return run[::-1]


def align_words(a, b):
    """(opcodes, work): how the word keys ``b`` (the confirmed words) map onto ``a`` (the machine's), as difflib's
    (tag, i1, i2, j1, j2) in order, with one more tag, 'unaligned', for a gap left unmatched (see GAP_CELLS); ``work``
    is the word visits spent, never more than about ALIGN_BUDGET. Equal ends first, then the words unique on both sides
    of a gap as anchors (their longest increasing run), then each gap between them the same way. Positions only."""
    out, work = [], 0
    stack = [('gap', 0, len(a), 0, len(b))]
    while stack:
        item = stack.pop()
        if item[0] == 'op':
            out.append(item[1])
            continue
        _, alo, ahi, blo, bhi = item
        head = 0
        while alo + head < ahi and blo + head < bhi and a[alo + head] == b[blo + head]:
            head += 1
        tail = 0
        while ahi - tail > alo + head and bhi - tail > blo + head and a[ahi - 1 - tail] == b[bhi - 1 - tail]:
            tail += 1
        work += head + tail + 1
        middle = []
        mlo, mhi, nlo, nhi = alo + head, ahi - tail, blo + head, bhi - tail
        if mlo == mhi and nlo == nhi:
            pass
        elif mlo == mhi:
            middle = [('op', ('insert', mlo, mlo, nlo, nhi))]
        elif nlo == nhi:
            middle = [('op', ('delete', mlo, mhi, nlo, nlo))]
        elif (mhi - mlo) * (nhi - nlo) <= GAP_CELLS:
            work += (mhi - mlo) * (nhi - nlo)
            middle = [('op', (tag, mlo + i1, mlo + i2, nlo + j1, nlo + j2)) for tag, i1, i2, j1, j2 in
                      SequenceMatcher(None, a[mlo:mhi], b[nlo:nhi], autojunk=False).get_opcodes()]
        elif work > ALIGN_BUDGET:
            middle = [('op', ('unaligned', mlo, mhi, nlo, nhi))]
        else:
            work += (mhi - mlo) + (nhi - nlo)
            seen_a, seen_b = Counter(a[mlo:mhi]), Counter(b[nlo:nhi])
            only_b = {b[j]: j for j in range(nlo, nhi) if seen_b[b[j]] == 1}
            anchors = _increasing([(i, only_b[a[i]]) for i in range(mlo, mhi)
                                   if seen_a[a[i]] == 1 and a[i] in only_b])
            if not anchors:
                middle = [('op', ('unaligned', mlo, mhi, nlo, nhi))]
            else:
                ai, bj = mlo, nlo
                for i, j in anchors:
                    middle += [('gap', ai, i, bj, j), ('op', ('equal', i, i + 1, j, j + 1))]
                    ai, bj = i + 1, j + 1
                middle.append(('gap', ai, mhi, bj, nhi))
        # processed in order: the equal head, the middle, the equal tail (a stack, so pushed in reverse)
        if tail:
            stack.append(('op', ('equal', ahi - tail, ahi, bhi - tail, bhi)))
        stack.extend(reversed(middle))
        if head:
            stack.append(('op', ('equal', alo, alo + head, blo, blo + head)))
    return out, work


def _span(items):
    timed = [(start, end) for _text, start, end in items if start is not None]
    return (min(start for start, _ in timed), max(end for _, end in timed)) if timed else (None, None)


def doctor_transcript(text: str, machine) -> dict:
    """The confirmed words as stored (SPEC 3.5, segments@1): ``text`` (canonical already) cut into segments after each
    '.', '?' or '!' followed by white space and at each line break, each stripped, the empty ones dropped, labelled S1..Sn;
    its words each segment's text split on white space, in label order. Each word keeps the time range of the machine
    word a word-level alignment of the two texts' keys maps to it (a changed word the range of the machine words it
    replaced; an added word none), and each segment the range of its words; positions and characters only. Returns
    {'segments', 'words', 'sha256', 'words_changed'}."""
    pieces = [piece.strip() for line in text.split('\n') for piece in _SENTENCE_BREAK.split(line)]
    labelled = [(f'S{number}', piece) for number, piece in enumerate((p for p in pieces if p), start=1)]
    words = [(label, word) for label, piece in labelled for word in piece.split()]
    spoken = machine_words(machine)
    times = [(None, None)] * len(words)
    changed = 0
    opcodes, _work = align_words([word_key(item[0]) for item in spoken], [word_key(word) for _, word in words])
    for tag, i1, i2, j1, j2 in opcodes:
        if tag == 'equal':
            for offset in range(j2 - j1):
                times[j1 + offset] = spoken[i1 + offset][1:]
        elif tag == 'replace':
            span = _span(spoken[i1:i2])
            for position in range(j1, j2):
                times[position] = span
            changed += max(i2 - i1, j2 - j1)
        elif tag == 'unaligned':  # too large to compare word by word: no time, never a guess
            changed += max(i2 - i1, j2 - j1)
        else:
            changed += (i2 - i1) + (j2 - j1)
    stored_words = [{'text': word, 'segment': label, 'start_ms': start, 'end_ms': end}
                    for (label, word), (start, end) in zip(words, times)]
    by_segment = {}  # one pass: a scan per segment would be quadratic in a text of many short segments
    for item in stored_words:
        by_segment.setdefault(item['segment'], []).append((item['text'], item['start_ms'], item['end_ms']))
    stored_segments = []
    for label, piece in labelled:
        start, end = _span(by_segment.get(label, []))
        stored_segments.append({'label': label, 'text': piece, 'start_ms': start, 'end_ms': end})
    digest = _sha256(_canonical({'kind': TranscriptVersion.DOCTOR, 'segments': stored_segments, 'text': text,
                                 'words': stored_words}))
    return {'segments': stored_segments, 'words': stored_words, 'sha256': digest, 'words_changed': changed}


def _transcript_answer(dictation, version, job) -> dict:
    return {'id': str(dictation.pk), 'state': dictation.state, 'transcript': version.pk, 'sha256': version.sha256,
            'words': len(version.words), 'words_changed': int((version.counts or {}).get('words_changed', 0)),
            'job': None if job is None else job.pk}


def transcript(request, dictation_id):
    """POST /api/dictations/<id>/transcript (the contract's "transcript"): the doctor's confirmed words against the
    machine transcript the page showed, stored canonical (text the database cannot store is refused, never changed), and
    the note queued (one write_note job). The same words again answer the stored version.

    An Auto dictation with no type yet queues the hearing agent's step instead, which stores the type and queues the
    note (dictation.agents); the dictation is `writing` throughout. The words of a visit are nobody's to confirm."""
    membership = request.dictation_membership
    dictation = reads.scoped(request, dictation_id, kind=reads.DETAIL, route='transcript')
    if visit.is_visit(dictation):
        _refuse(409, 'words_not_ready')
    data = house_api._payload(request)
    text, shown, plays = data.get('text'), data.get('machine_sha256'), data.get('plays', 0)
    if not isinstance(text, str) or not isinstance(shown, str) or not _SHA256.fullmatch(shown):
        _refuse(400, 'transcript_unreadable')
    if not _whole(plays, high=1_000_000):
        _refuse(400, 'plays_unreadable')
    if house_api.UNSTORABLE.search(text):
        _refuse(400, 'words_unstorable')
    confirmed = canonical_text(text)
    if max(len(text), len(confirmed)) > TRANSCRIPT_CHARS:  # the form that is kept can be longer than what was typed
        _refuse(400, 'words_too_long')
    if not confirmed.split():
        _refuse(400, 'words_required')
    if any(ch in LINE_ENDS for ch in confirmed):
        _refuse(400, 'words_line_break')
    with transaction.atomic():
        locked = reads.locked(dictation)
        machine = _latest_transcript(locked, TranscriptVersion.MACHINE)
        if machine is None:
            _refuse(409, 'words_not_ready')
        if machine.sha256 != shown:
            _refuse(409, 'words_changed')
        built = doctor_transcript(confirmed, machine)
        earlier = _latest_transcript(locked, TranscriptVersion.DOCTOR)
        if earlier is not None:
            if earlier.sha256 == built['sha256']:
                return JsonResponse(_transcript_answer(locked, earlier, None), status=200)
            _refuse(409, 'words_already_confirmed')
        if locked.state != Dictation.TRANSCRIBED:
            _refuse(409, 'words_not_ready')
        counts = {'words': len(built['words']), 'words_changed': built['words_changed'], 'plays': plays,
                  'segments': len(built['segments'])}
        version = TranscriptVersion.objects.create(
            dictation=locked, kind=TranscriptVersion.DOCTOR, text=confirmed, words=built['words'],
            segments=built['segments'], sha256=built['sha256'], counts=counts, created_by=request.user)
        kind = DictationJob.WRITE_NOTE if locked.template_id else DictationJob.PICK_TYPE
        job = DictationJob.objects.create(dictation=locked, kind=kind, requested_by=request.user)
        locked.state, locked.last_change_at = Dictation.WRITING, timezone.now()
        locked.save(update_fields=['state', 'last_change_at'])
        audit.record(membership.workspace, 'dictation.transcript_confirmed', actor=request.user,
                     dictation=str(locked.pk), transcript=version.pk, **counts)
    return JsonResponse(_transcript_answer(locked, version, job), status=201)


# --- the doctor's choice of an Auto dictation's type ------------------------------------------------------------------

def choose_type(request, dictation_id):
    """POST /api/dictations/<id>/choose-type {template} (the contract's "choose_type"): the doctor's choice of the type
    of an Auto dictation whose type could not be heard (Dictation.CHOOSING): any type of the library, stored with its
    version and sha256, the dictation `writing` and ONE write_note job queued, in one transaction under the dictation's
    lock; audited dictation.type_chosen. Refused, writing nothing: any other body (400 type_unreadable), a type the
    library does not hold (400 template_unavailable), a dictation not waiting for the choice (409 type_not_now) and one
    whose send waits for an operator (409, DS-D-12)."""
    membership = request.dictation_membership
    dictation = reads.scoped(request, dictation_id, kind=reads.DETAIL, route='choose-type')
    data = house_api._payload(request)
    if set(data) != {'template'} or not isinstance(data['template'], str) or not data['template']:
        _refuse(400, 'type_unreadable')
    chosen = library_type(data['template'])
    if chosen is None:
        _refuse(400, 'template_unavailable')
    with transaction.atomic():
        locked = reads.locked(dictation)
        if (locked.state != Dictation.CHOOSING or locked.choose_mode != Dictation.AUTO or locked.template_id != ''
                or visit.words_of(locked)[0] is None
                or DictationJob.objects.filter(dictation=locked, state__in=(DictationJob.QUEUED,
                                                                            DictationJob.RUNNING)).exists()
                or DictationRun.objects.filter(dictation=locked, state__in=(DictationRun.RESERVED,
                                                                            DictationRun.SENDING)).exists()):
            _refuse(409, 'type_not_now')
        if reads.waits(locked.pk):
            _refuse(409, 'transcribe_again_operator')
        now = timezone.now()
        locked.template_id, locked.template_version, locked.template_sha256 = chosen
        locked.state, locked.failure_kind, locked.last_change_at = Dictation.WRITING, '', now
        locked.save(update_fields=['template_id', 'template_version', 'template_sha256', 'state', 'failure_kind',
                                   'last_change_at'])
        job = DictationJob.objects.create(dictation=locked, kind=DictationJob.WRITE_NOTE, requested_by=request.user)
        audit.record(membership.workspace, 'dictation.type_chosen', actor=request.user, dictation=str(locked.pk),
                     job=job.pk, template=chosen[0], version=chosen[1])
    return JsonResponse({'id': str(locked.pk), 'state': locked.state, 'job': job.pk})


# --- Discard (V1-D-22) ------------------------------------------------------------------------------------------------

def discard(request, dictation_id):
    """POST /api/dictations/<id>/discard (the contract's "discard"): under the dictation's lock, refused for a signed
    note; else dictation.sweeps.discard (lane F2) removes it at once, in the same transaction, whatever step of it is
    under way, or refuses under a legal hold."""
    membership = request.dictation_membership
    dictation = reads.scoped(request, dictation_id, kind=reads.DETAIL, route='discard')
    with transaction.atomic():
        locked = reads.locked(dictation)
        if locked.signed_at is not None or locked.state == Dictation.SIGNED:
            _refuse(409, 'signed_not_discarded')
        try:
            gone = sweeps.discard(locked, request.user)
        except sweeps.DiscardRefused as refused:
            if refused.reason in (sweeps.NOT_AUTHOR, sweeps.GONE):
                raise Http404() from None
            _refuse(409, {sweeps.SIGNED: 'signed_not_discarded', sweeps.LEGAL_HOLD: 'discard_on_hold'}[refused.reason])
        # the one dictation.discarded row of the act (the contract: lane A writes it; ACC-4), with what the sends cost that
        # went with it; those kept meanwhile are told by the row they leave (sweeps.sent_records)
        audit.record(membership.workspace, 'dictation.discarded', actor=request.user, dictation=str(dictation.pk),
                     sends=gone['sends'], **({'recorded_as': locked.recorded_as} if visit.is_visit(locked) else {}))
    return JsonResponse({'id': str(dictation.pk), 'discarded': True})


# --- Try again of a transcription (FAIL-5) ----------------------------------------------------------------------------

# A failed transcription a new run may cure (SPEC 3.4: busy "is offered to the doctor as 'Try again', which is a new
# run"; lane W's sentences say "Try again" for these), and one whose stored audio could not be read back: it may have
# been the disk, and nothing was sent. Never one the vendor refused the audio for, too long, unreadable or at the
# ceiling.
TRANSCRIBE_AGAIN_KINDS = ('busy', 'failed', 'unknown', 'reconcile', 'hold', 'unavailable', 'storage')
# A visit cannot be recorded again, and only its parts without an answer are sent again: so it is tried from these too
VISIT_AGAIN_KINDS = (*TRANSCRIBE_AGAIN_KINDS, 'too_long', 'unreadable', 'document')


def transcribe_again(request, dictation_id):
    """POST /api/dictations/<id>/transcribe-again (the contract's "transcribe_again"): the doctor's Try again of a
    transcription that failed for a passing reason - one transcribe job queued again for the stored recording, under
    the dictation's lock. Lane W's stage reuses a paid answer of the same request (never resent, FAIL-6) and sends
    anything else once, inside the ceiling. Refused, writing nothing, for any other state or failure, while a job is
    queued or running or a run is reserved or sending, while an unknown run waits for an operator (DS-D-12; a visit's never
    does: dictation.reads.waits), and while a hold of the speech account stands."""
    membership = request.dictation_membership
    dictation = reads.scoped(request, dictation_id, kind=reads.DETAIL, route='transcribe-again')
    data = house_api._payload(request)
    if data:
        _refuse(400, 'transcribe_again_not_now')
    from . import jobs as dictation_jobs
    with transaction.atomic():
        locked = reads.locked(dictation)
        if (locked.state != Dictation.FAILED or locked.finished_at is None
                or locked.failure_kind not in (VISIT_AGAIN_KINDS if visit.is_visit(locked) else TRANSCRIBE_AGAIN_KINDS)
                or TranscriptVersion.objects.filter(dictation=locked).exists()
                or DictationJob.objects.filter(dictation=locked, state__in=(DictationJob.QUEUED,
                                                                            DictationJob.RUNNING)).exists()
                or DictationRun.objects.filter(dictation=locked, state__in=(DictationRun.RESERVED,
                                                                            DictationRun.SENDING)).exists()):
            _refuse(409, 'transcribe_again_not_now')
        if reads.waits(locked.pk):
            _refuse(409, 'transcribe_again_operator')
        if dictation_jobs.standing_holds(DictationRun.ELEVENLABS).exists():
            _refuse(409, 'transcribe_again_held')
        now = timezone.now()
        job = DictationJob.objects.create(dictation=locked, kind=DictationJob.TRANSCRIBE, requested_by=request.user)
        locked.state, locked.failure_kind, locked.last_change_at = Dictation.TRANSCRIBING, '', now
        locked.save(update_fields=['state', 'failure_kind', 'last_change_at'])
        audit.record(membership.workspace, 'dictation.transcribe_again', actor=request.user, dictation=str(locked.pk),
                     job=job.pk)
    return JsonResponse({'id': str(locked.pk), 'state': locked.state, 'job': job.pk})


# --- the signed note's files (V1-D-11, V1-D-15) ----------------------------------------------------------------------

def _signed_file(request, dictation_id, fmt):
    """(the dictation, its NoteFile of ``fmt``, the file's bytes as stored at signing, opened by their own format) for
    the dictating doctor alone (V1-D-15: no member's download in v1)."""
    dictation = reads.scoped(request, dictation_id, kind=reads.FILE)
    row = NoteFile.objects.filter(signature__dictation=dictation, fmt=fmt).first()
    if dictation.signed_at is None or row is None:
        _refuse(409, 'file_not_signed')
    try:
        data = audio_store.read_note_file(dictation, row.stored_name, row.sha256)
    except (audio_store.StoreRefused, file_crypto.FileCryptoError, OSError) as error:
        _store_refused(dictation, error, 409, 'file_unreadable')
    if len(data) != row.size:
        _refuse(409, 'file_unreadable')
    return dictation, row, data


def download(row, data):
    response = HttpResponse(data, content_type=FILE_TYPES[row.fmt])
    fallback = f'note.{row.fmt}'
    response['Content-Disposition'] = f'attachment; filename="{house_customer.safe_name(row.download_name, fallback)}"'
    return response


@read_audit.phi_read(read_audit.DICTATION_FILE)
def file_pdf(request, dictation_id):
    """GET /api/dictations/<id>/files/pdf: the PDF stored at signing, recorded as dictation.file before any byte."""
    dictation, row, data = _signed_file(request, dictation_id, NoteFile.PDF)
    _recorded(request, reads.FILE, dictation.workspace_id, reads.dictation_filters(dictation.pk, format=NoteFile.PDF))
    return download(row, data)


@read_audit.phi_read(read_audit.DICTATION_FILE)
def file_docx(request, dictation_id):
    """GET /api/dictations/<id>/files/docx: the Word file stored at signing, recorded as dictation.file first."""
    dictation, row, data = _signed_file(request, dictation_id, NoteFile.DOCX)
    _recorded(request, reads.FILE, dictation.workspace_id, reads.dictation_filters(dictation.pk, format=NoteFile.DOCX))
    return download(row, data)


# --- the name to print (V1-D-3) ---------------------------------------------------------------------------------------

def print_name(request):
    """POST /api/dictation-print-name (the contract's "print_name"): the doctor's own name to print, stored in its
    normalised form after every rule, as an append-only PrintName row of their membership; the same name again writes
    nothing. Refused for an automated agent (D-DB-7; the gate already refuses one). Answers ids only."""
    membership = request.dictation_membership
    if request.user.actor_kind != User.HUMAN:
        _refuse(403, 'print_name_person_only')
    data = house_api._payload(request)
    stored, problem = print_name_problem(data.get('name'), request.user)
    if problem is not None:
        _refuse(400, problem)
    with transaction.atomic():
        Membership.objects.select_for_update().get(pk=membership.pk)  # one set at a time per doctor and practice
        current = name_in_force(membership)
        if current is not None and current.name == stored:
            return JsonResponse({'id': current.pk, 'changed': False})
        row = PrintName.objects.create(membership_id=membership.pk, name=stored)
        audit.record(membership.workspace, 'dictation.print_name_set', actor=request.user, print_name=row.pk)
    return JsonResponse({'id': row.pk, 'changed': True})
