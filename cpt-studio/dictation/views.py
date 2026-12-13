"""Dictation Studio's API views (lane A owns this module; BUILD-PLAN 2.2; SPEC 3.2-3.3 and 3.5, DS-10 to DS-13; revision
5's V1-D-3, V1-D-4, V1-D-11, V1-D-15, V1-D-22, V1-D-24). ops/verification/dictation-contract.json is their contract:
every answer's keys, every refusal's sentence (SENTENCES) and every capture header's shape, held there by
tests/test_dictation_api.py.

Every view is reached only through dictation/urls.py, wrapped as dictation.access.dictation_view(require_*(
studio.api.api_view(view))) - the gate outermost - so a body runs only for a signed-in doctor for whom
dictation.access.on_for holds; ``request.dictation_membership`` is his membership. Three rules hold everywhere:
- A route that names a dictation answers only the doctor who started it (dictation.reads.scoped, DS-D-36): another
  doctor's, another practice's and a missing dictation are the same 404, with a refused row when it exists.
- Every act answers ids, states, counts and sha256 values only (DS-D-41): never a typed field, a transcript, a sentence
  of the note or the name to print. The page reads text back through the recorded reads (the list and the detail).
- A read writes its AccessRecord before any byte leaves (dictation.reads.record), or answers 503 and serves nothing;
  every time a read shows is the print zone's text (dictation.reads.times), and while the zone cannot load the list and
  the detail answer V1-D-3's sentence and carry no time.
Every refusal writes nothing: each is raised before the first write, or inside the transaction that would have written.
Nothing here is a rule about what a doctor said (D441, SPEC 2.4): every check compares characters, positions, counts,
hashes or ids.
"""
from __future__ import annotations

import bisect
import hashlib
import json
import math
import re
import unicodedata
import uuid
from collections import Counter
from datetime import date
from difflib import SequenceMatcher

from django.conf import settings
from django.db import IntegrityError, transaction
from django.http import Http404, HttpResponse, JsonResponse
from django.utils import timezone

from studio import api as house_api
from studio import audit, console, file_crypto, read_audit, request_meta
from studio import customer as house_customer
from studio import jobs as house_jobs
from studio.fable.document import canonical_text
from studio.models import Membership, User

from . import access, audio_store, handoff, library, printzone, reads, sweeps
from .models import (AudioSegment, Dictation, DictationJob, DictationLink, DictationRun, NoteDraft, NoteFile,
                     NoteSignature, PrintName, TranscriptVersion)
from .note import compose, linecheck, pick
from .note.request import LINE_ENDS

# --- the sentences a doctor reads (ops/verification/dictation-contract.json's "sentences": a test holds them equal) ---

SENTENCES = {
    'attestation_required': 'Confirm that the dictation is synthetic and contains no real patient information.',
    'template_required': 'Choose the note type before you dictate.',
    'template_unavailable': 'That note type is not available. Choose another.',
    # lane B's B2 (Auto mode, the lead's D777; BUILD-PLAN 4.1): an Auto start names no type; the doctor's own choice
    'auto_and_template': 'Choose Auto or one note type, not both. Reload the page and start again.',
    'type_unreadable': 'The note type could not be read. Reload the page and choose it again.',
    'type_not_now': 'The note type cannot be chosen now. Reload the page.',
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
    'name_not_printable': 'Your name to print cannot be printed on a note. Change it before you dictate.',
    'practice_name_not_printable': "This practice's name cannot be printed on a note, so a dictation cannot start. Ask "
                                   'CPT Studio to correct it.',
    'segment_raw_only': 'Send each piece of the recording as raw audio.',
    'segment_index_required': 'Each piece of the recording must carry its number, 1 to 60.',
    'segment_key_required': 'Each piece of the recording must carry its key.',
    'segment_empty': 'A piece of the recording cannot be empty.',
    'segment_not_whole': 'A piece of the recording must hold whole 16-bit samples.',
    'segment_too_large': 'A piece of the recording can be at most 480,000 bytes.',
    'segment_timing_unreadable': "The recording's timing could not be read. Reload the page.",
    'segment_not_stored': 'This piece of the recording could not be stored. Try again.',
    'dictation_finished': 'This dictation is finished. Nothing more can be added to it.',
    'recording_full': 'The recording has reached its length limit. Finish this dictation and start a new one for the '
                      'rest.',
    'segment_conflict': 'Another piece of the recording was already stored under this number or key. Reload the page.',
    'finish_counts_required': 'Send the number of pieces and the bytes recorded.',
    'capture_unreadable': "The recording's capture counts could not be read. Reload the page.",
    'nothing_recorded': 'Nothing was recorded. Hold to talk, then press Finish.',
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
    # FID-6 (the review repair): a line separator lane T's request refuses inside a sentence (a paste's U+2028, ...)
    'words_line_break': 'The words hold a line break that cannot be kept, often from a paste. Retype that part and '
                        'confirm again.',
    'plays_unreadable': 'The play count must be a whole number.',
    'words_not_ready': 'There are no words to confirm yet.',
    'words_changed': 'The words changed since this page was loaded. Reload the page.',
    'words_already_confirmed': 'The words were already confirmed.',
    'file_not_signed': 'This note is not signed yet, so it has no file to download.',
    'file_unreadable': 'The file could not be read. Try again later.',
    'signed_not_discarded': 'A signed note cannot be discarded.',
    'discard_while_sending': 'Transcribing. You can discard it when this ends.',
    # the review repair (laneINT2/REVIEW-REPAIR-1.md): ACC-3, PAGE-1, FAIL-5
    'discard_while_writing': 'Writing the note. You can discard it when this ends.',
    # repair 3's attack, LC5-A: a check of the chosen lines in flight (D609)
    'discard_while_checking': 'The lines you chose are being checked. You can discard it when this ends.',
    # round 5's D5FAIL-1 (D627): a check the server's bound ended, its send not finished
    'discard_while_check_sends': 'The check of your lines ended, but its send has not finished. You can discard it when '
                                 'that send ends.',
    # lane B's B2 (D777): a read of an Auto dictation's note type in flight (dictation.sweeps.PICKING)
    'discard_while_picking': 'The note type is being chosen from what you said. You can discard it when this ends.',
    # lane B's B6k (the owner's D889): the table checker's or the referee's read in flight
    'discard_while_table_checks': 'A second reading of your dictation is checking the table rows. You can discard it '
                                  'when this ends.',
    # D784 (the lead's, in B1's repair): the same two for a note whose template has a table, PARKED with the check over
    # each row: with it on its rows are checked too; as it ships compose.table_note is false and neither is sent
    'discard_while_checking_rows': 'The table rows and any lines you chose are being checked. You can discard it when '
                                   'this ends.',
    'discard_while_check_sends_rows': 'The check of your table rows and lines ended, but its send has not finished. You '
                                      'can discard it when that send ends.',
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
    'print_name_not_printable': 'The name to print holds a character a note cannot print. Type it without that '
                                'character.',
    'print_name_no_ink': 'The name to print would print nothing. Type it as it should print.',
    'print_name_username': 'The name to print cannot be your sign-in name. Type your name as it should print on a note.',
    'print_name_person_only': 'Only a person can set a name to print.',
    'zone_unavailable': printzone.ZONE_UNAVAILABLE,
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

_SEGMENT_INDEX = re.compile(r'(?:[1-9]|[1-5][0-9]|60)')
_UUID_TEXT = re.compile(r'[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}')
_OFFSETS = re.compile(r'(?:[0-9]{1,7}(?:,[0-9]{1,7}){0,399})?')
_CAPTURE = re.compile(r'[0-9]{1,6},[0-9]{1,6}')
_PART = re.compile(r'(?:0|[1-9][0-9]{0,3})')
_SHA256 = re.compile(r'[0-9a-f]{64}')
_DATE = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}')
# segments@1's text rule (SPEC 3.5): a segment ends after '.', '?' or '!' followed by white space, and at a line break
_SENTENCE_BREAK = re.compile(r'(?<=[.?!])[^\S\n]+')
OFFSET_HEADERS = ('X-Dictation-Presses', 'X-Dictation-Prerolls', 'X-Dictation-Releases')
FILE_TYPES = {NoteFile.PDF: 'application/pdf',
              NoteFile.DOCX: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'}


def _refuse(status, name):
    """Answer ``status`` with the contract's sentence ``name`` (studio.api.api_view turns this into the JSON answer)."""
    raise house_api.ApiError(status, SENTENCES[name])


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


def print_name_problem(value, user):
    """(the stored form, None) when ``value`` may be ``user``'s name to print, else (the stored form or '', the name of
    the contract's sentence). Every rule is applied to the stored form (V1-D-3): no character that cannot be seen or typed
    (studio.console.hidden_in, before and after normalising, as the console reads a name), at most 120 characters, not
    empty, a letter or digit, printable exactly (N11), some ink, and not the account's username case-folded - compared
    after both are normalised, so a username in another case or padded with any white space is the username."""
    if not isinstance(value, str):
        return '', 'print_name_required'
    if console.hidden_in(value):
        return '', 'print_name_hidden'
    stored = normalised_name(value)
    if console.hidden_in(stored):
        return stored, 'print_name_hidden'
    if len(stored) > PRINT_NAME_CHARS:
        return stored, 'print_name_too_long'
    if not stored:
        return stored, 'print_name_required'
    if not any(ch.isalnum() for ch in stored):
        return stored, 'print_name_letter'
    if not prints_exactly(stored):
        return stored, 'print_name_not_printable'
    if prints_no_ink(stored):
        return stored, 'print_name_no_ink'
    if stored.casefold() == normalised_name(user.get_username()).casefold():
        return stored, 'print_name_username'
    return stored, None


def name_in_force(membership):
    """The membership's latest PrintName row (append-only: the highest id is in force), or None."""
    return PrintName.objects.filter(membership_id=membership.pk).order_by('-id').first()


def name_in_force_problem(membership, user):
    """None when the membership's name to print in force may print, else the contract's sentence name: 'name_unset' (no
    row, or a row holding nothing), 'name_not_printable' (a row that fails a rule, or is not in the stored form). The
    start asks it here (V1-D-3); lane N's sign may ask the same."""
    row = name_in_force(membership)
    if row is None or not row.name.strip():
        return 'name_unset'
    stored, problem = print_name_problem(row.name, user)
    if problem is not None or stored != row.name:
        return 'name_not_printable'
    return None


def print_name_payload(membership, user) -> dict:
    """The doctor's name to print in force, for his own recorded reads: whether one is set, the name, and whether it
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


def _record_field(record, name):
    """A field of one of lane T's template records, as a mapping's key or an attribute."""
    if isinstance(record, dict):
        return record.get(name)
    return getattr(record, name, None)


def enabled_template(template_id, version, category):
    """(id, version, sha256) of the template ``template_id`` at ``version`` that a practice of the category ``category``
    is offered (dictation.library.offered, lane T; D562), or None for one it is not offered - or whose record does not
    give its sha256 (a start never stores a template it cannot name exactly)."""
    for record in library.enabled_templates(category):
        if _record_field(record, 'id') == template_id and _record_field(record, 'version') == version:
            digest = _record_field(record, 'sha256')
            if isinstance(digest, str) and _SHA256.fullmatch(digest):
                return template_id, version, digest
            return None
    return None


def _same_start(stored, user, template_id, version, typed, auto=False) -> bool:
    """Whether ``stored`` is the dictation this start repeats: its author's, started the same way with the same typed
    fields - by hand in the same template, or in Auto (B2), whatever type its reads or the doctor stored on it since."""
    if auto:
        return stored.author_id == user.pk and stored.choose_mode == Dictation.AUTO and stored.typed == typed
    return (stored.author_id == user.pk and stored.choose_mode == Dictation.DOCTOR and stored.template_id == template_id
            and stored.template_version == version and stored.typed == typed)


def start(request, membership):
    """POST /api/dictations: a new dictation (the contract's "start"). Every refusal writes nothing; a repeat of the
    page's start (its client_key, with the same template and typed fields) answers the stored dictation.

    Auto mode (lane B's B2: the lead's D777; BUILD-PLAN 4.1): a body whose `auto` is true - and that names no template_id
    and no template_version (else 'auto_and_template') - starts a dictation with no note type (template '' / 0 / '',
    choose_mode auto), audited dictation.started with auto: its type is read from his confirmed words
    (dictation.note.pick) or chosen by him. Any other value of `auto` is a start by hand, refused and stored exactly as
    before. Every other refusal of the start holds for it alike; its repeat is the same key, author, mode and typed
    fields, whatever type it holds since."""
    data = house_api._payload(request)
    if data.get('synthetic_attestation') is not True:
        _refuse(400, 'attestation_required')
    auto = data.get('auto') is True
    if auto:
        if 'template_id' in data or 'template_version' in data:
            _refuse(400, 'auto_and_template')
        template_id, version = '', 0
    else:
        template_id, version = data.get('template_id'), data.get('template_version')
        if not isinstance(template_id, str) or not template_id or not _whole(version, low=1):
            _refuse(400, 'template_required')
    client_key = _uuid_value(data.get('client_key'), 'client_key_required')
    typed = _typed(data.get('typed'))
    mic = _mic_settings(data.get('mic_settings'))
    stored = Dictation.objects.filter(workspace_id=membership.workspace_id, client_key=client_key).first()
    if stored is not None:
        if _same_start(stored, request.user, template_id, version, typed, auto):
            return JsonResponse({'id': str(stored.pk), 'state': stored.state}, status=200)
        _refuse(409, 'client_key_used')
    problem = name_in_force_problem(membership, request.user)
    if problem is not None:
        _refuse(409, problem)
    if not practice_name_prints(membership.workspace):
        _refuse(409, 'practice_name_not_printable')
    try:
        printzone.zone()
    except printzone.ZoneUnavailable:
        _refuse(503, 'zone_unavailable')
    if auto:
        chosen = ('', 0, '')  # no type yet (B2): read from his words once he confirms them, or chosen by him
    else:
        chosen = enabled_template(template_id, version, access.specialties(membership.workspace))  # DESIGN 9.3 (b)
        if chosen is None:
            _refuse(400, 'template_unavailable')
    now = timezone.now()
    try:
        with transaction.atomic():
            made = Dictation.objects.create(
                workspace_id=membership.workspace_id, author=request.user, client_key=client_key, attested_at=now,
                attested_by=request.user, template_id=chosen[0], template_version=chosen[1], template_sha256=chosen[2],
                choose_mode=Dictation.AUTO if auto else Dictation.DOCTOR,
                typed=typed, state=Dictation.RECORDING, mic_settings=mic, last_change_at=now)
            audit.record(membership.workspace, 'dictation.started', actor=request.user, dictation=str(made.pk),
                         template=chosen[0], version=chosen[1], **({'auto': True} if auto else {}))
    except IntegrityError:  # the same key started at the same moment: the other start won; answer as a repeat
        stored = Dictation.objects.filter(workspace_id=membership.workspace_id, client_key=client_key).first()
        if stored is not None and _same_start(stored, request.user, template_id, version, typed, auto):
            return JsonResponse({'id': str(stored.pk), 'state': stored.state}, status=200)
        _refuse(409, 'client_key_used')
    return JsonResponse({'id': str(made.pk), 'state': made.state}, status=201)


# --- the list (GET) and the start (POST) share one address, as the house's /api/encounters does --------------------

def _list_row(dictation) -> dict:
    return {'id': str(dictation.pk), 'state': dictation.state, 'failure_kind': dictation.failure_kind,
            'template': {'id': dictation.template_id, 'version': dictation.template_version},
            'times': reads.times(dictation)}


@read_audit.phi_read(read_audit.DICTATION_LIST)
def dictations(request):
    """GET: the doctor's own dictations (the contract's "list"), unsigned first then signed, at most LIST_ROWS, with his
    name to print; recorded as dictation.list naming the dictations shown, before the answer - at most one row a minute
    per sign-in for the same dictations in the same order (dictation.reads.list_seen_recently). POST: start()."""
    membership = request.dictation_membership
    if request.method == 'POST':
        return start(request, membership)
    own = Dictation.objects.filter(workspace_id=membership.workspace_id, author_id=request.user.pk)
    unsigned = list(own.filter(signed_at__isnull=True).order_by('-created_at', '-pk')[:LIST_ROWS + 1])
    more = len(unsigned) > LIST_ROWS
    unsigned = unsigned[:LIST_ROWS]
    room = LIST_ROWS - len(unsigned)
    signed = list(own.filter(signed_at__isnull=False).order_by('-signed_at', '-pk')[:room + 1])
    more = more or len(signed) > room
    shown = unsigned + signed[:room]
    try:
        rows = [_list_row(item) for item in shown]
    except printzone.ZoneUnavailable:
        _refuse(503, 'zone_unavailable')
    answer = {'dictations': rows, 'more': more, 'print_name': print_name_payload(membership, request.user)}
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


def _run(dictation, purpose):
    run = DictationRun.objects.filter(dictation=dictation, purpose=purpose).order_by('-created_at').first()
    return None if run is None else {'state': run.state, 'outcome': run.outcome}


def audio_parts(size) -> int:
    """How many parts of at most AUDIO_PART_BYTES a stored WAV of ``size`` bytes is served in."""
    return max(1, -(-int(size) // AUDIO_PART_BYTES))


def types_named(dictation) -> list:
    """The ids of the note types Auto's reads named (lane B's B2: dictation.note.pick's record, ids only) that the doctor
    sees first while ``dictation`` waits at "Choose the note type" (Dictation.CHOOSING) - its latest read's `offered`
    when that read ended at his choice - in their order; [] in every other state, or when the read named none."""
    if dictation.state != Dictation.CHOOSING:
        return []
    record = (DictationJob.objects.filter(dictation_id=dictation.pk, kind=DictationJob.PICK_TYPE)
              .order_by('-created_at', '-id').values_list('result', flat=True).first())
    if not isinstance(record, dict) or record.get(pick.OUTCOME) != pick.CHOOSING:
        return []
    named = record.get(pick.OFFERED)
    if not isinstance(named, list):
        return []
    return [item for item in dict.fromkeys(named) if isinstance(item, str) and item]


def offered_types(dictation) -> list:
    """types_named, less any type the practice is no longer offered (its specialties changed since the read): ids only,
    the buttons the choose screen draws before "Another type" (BUILD-PLAN 2.2)."""
    named = types_named(dictation)
    if not named:
        return []
    try:
        offered = {template_id for template_id, _version in library.offered(access.specialties(dictation.workspace))}
    except library.TemplateUnavailable:
        return []
    return [template_id for template_id in named if template_id in offered]


def _detail_payload(request, dictation) -> dict:
    """Everything the detail read answers (the contract's "detail"); printzone.ZoneUnavailable while the zone cannot
    load, raised before anything is recorded."""
    membership = request.dictation_membership
    times = reads.times(dictation)
    segments = [{'index': row['index'], 'size': row['size']}
                for row in AudioSegment.objects.filter(dictation=dictation).order_by('index').values('index', 'size')]
    audio = None
    if dictation.wav_name and dictation.wav_size and dictation.audio_deleted_at is None:
        audio = {'parts': audio_parts(dictation.wav_size), 'bytes': dictation.wav_size, 'ms': dictation.audio_ms}
    draft = NoteDraft.objects.filter(dictation=dictation, replaced_at__isnull=True).order_by('-id').first()
    job = DictationJob.objects.filter(dictation=dictation).order_by('-created_at', '-id').first()
    machine = _latest_transcript(dictation, TranscriptVersion.MACHINE)
    files = set(NoteFile.objects.filter(signature__dictation=dictation).values_list('fmt', flat=True))
    link = DictationLink.objects.filter(dictation=dictation).select_related('revision').first()
    # FAIL-1: signed while its practice's uploads were paused, a coded note's coding waits; a letter is never coded
    # (D562: dictation.handoff.coded, read for the signed draft's template), so its coding never waits
    waits = False
    if dictation.state == Dictation.SIGNED and link is None:
        signed = NoteSignature.objects.filter(dictation=dictation).values_list(
            'draft__template_id', 'draft__template_version').first()
        waits = signed is not None and handoff.coded(*signed)
    return {
        'id': str(dictation.pk), 'state': dictation.state, 'failure_kind': dictation.failure_kind,
        # the start's key, which every upload and Finish names again (PAGE-1: X-Dictation-Start)
        'client_key': str(dictation.client_key),
        'template': {'id': dictation.template_id, 'version': dictation.template_version},
        # lane B's B2 (D777): how its type is chosen (doctor or auto), and the types Auto's reads named for him to see
        # first while it waits at "Choose the note type" (ids only; [] in every other state)
        'choose_mode': dictation.choose_mode,
        'offered_types': offered_types(dictation),
        'typed_as_started': {name: str((dictation.typed or {}).get(name, '')) for name in TYPED_FIELDS},
        'times': times, 'segments': segments, 'audio': audio,
        # machine_sha256 (DICT-R-10, laneINT2/WALK-REPAIR.md): the machine transcript's digest again, under the key the
        # confirmation sends it back by, so the page's source never carries the bare word its hygiene scan refuses
        # (DS-32: the shared denylist's pattern on the page bundle)
        'transcript': {'machine': _transcript(machine),
                       'doctor': _transcript(_latest_transcript(dictation, TranscriptVersion.DOCTOR)),
                       'machine_sha256': None if machine is None else machine.sha256},
        'review': compose.review_payload(dictation) if draft is not None else None,
        'processing': {'job': None if job is None else {'kind': job.kind, 'state': job.state},
                       'speech_run': _run(dictation, DictationRun.TRANSCRIBE),
                       'note_run': _run(dictation, DictationRun.WRITE_NOTE),
                       'responding': house_jobs.worker_responding(name='dictation')},
        'files': {NoteFile.PDF: NoteFile.PDF in files, NoteFile.DOCX: NoteFile.DOCX in files},
        'coded_document': None if link is None else str(link.revision.encounter_id),
        # FAIL-1: signed while its practice's uploads were paused, its coding waits (dictation.handoff, the worker's
        # hand-off of waiting notes starts it when they start again); never a letter's
        'coding_waits': waits,
        'print_name': print_name_payload(membership, request.user),
    }


@read_audit.phi_read(read_audit.DICTATION_DETAIL)
def detail(request, dictation_id):
    """GET /api/dictations/<id>: the doctor's own dictation (the contract's "detail"): its state, times, recording,
    transcripts, lane N's review payload and what is processing; recorded as dictation.detail before the answer, at most
    one row a minute per sign-in and dictation (dictation.reads.detail_seen_recently)."""
    dictation = reads.scoped(request, dictation_id, kind=reads.DETAIL)
    # D619 (5): a check of his lines no dictation thread took up in time ends now as "could not be checked" - the
    # page's poll of a review whose check is out reads here, so a check never blocks Sign without end
    linecheck.end_unclaimed(dictation)
    try:
        answer = _detail_payload(request, dictation)
    except printzone.ZoneUnavailable:
        _refuse(503, 'zone_unavailable')
    if not reads.detail_seen_recently(request, dictation.pk):
        _recorded(request, reads.DETAIL, dictation.workspace_id, reads.dictation_filters(dictation.pk))
    return JsonResponse(answer)


# --- segments (DS-11, V1-D-24) ----------------------------------------------------------------------------------------

def _offset_values(text):
    return [int(item) for item in text.split(',')] if text else []


def capture_offsets(request, samples):
    """The three offset headers of a segment of ``samples`` samples, verbatim, when each is digits and commas in
    V1-D-24's shape (absent or empty: none); press and pre-roll lists of equal length; each press below the segment's
    sample count, each release at most it, each pre-roll at most DICTATION_PREROLL_MS x 16. Anything else refused."""
    texts = []
    for header in OFFSET_HEADERS:
        text = request.headers.get(header, '')
        if not isinstance(text, str) or not text.isascii() or not _OFFSETS.fullmatch(text):
            _refuse(400, 'segment_timing_unreadable')
        texts.append(text)
    presses, prerolls, releases = (_offset_values(text) for text in texts)
    if (len(presses) != len(prerolls) or any(press >= samples for press in presses)
            or any(release > samples for release in releases)
            or any(preroll > settings.DICTATION_PREROLL_MS * SAMPLES_PER_MS for preroll in prerolls)):
        _refuse(400, 'segment_timing_unreadable')
    return texts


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
    presses, prerolls, releases = capture_offsets(request, len(data) // 2)
    digest = _sha256(data)
    with transaction.atomic():
        locked = Dictation.objects.select_for_update().get(pk=dictation.pk)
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
        if sum(row.size for row in stored.values()) + len(data) > settings.DICTATION_MAX_SECONDS * BYTES_PER_SECOND:
            _refuse(409, 'recording_full')  # refused whole: a recording is never cut
        try:
            saved = audio_store.store_segment(locked, data)
        except (audio_store.StoreRefused, file_crypto.FileCryptoError, OSError):
            _refuse(503, 'segment_not_stored')
        if saved.sha256 != digest or saved.size != len(data):
            _refuse(503, 'segment_not_stored')
        row = AudioSegment.objects.create(
            dictation=locked, index=index, client_key=key, size=len(data), sha256=digest,
            request_id=request_meta.request_id(request), stored_name=saved.name, presses=presses, prerolls=prerolls,
            releases=releases)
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
    segments, numbered 1 to the count; X-Dictation-Capture's two counts are stored; the transcription is queued."""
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
        locked = Dictation.objects.select_for_update().get(pk=dictation.pk)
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

@read_audit.phi_read(read_audit.DICTATION_AUDIO)
def audio(request, dictation_id):
    """GET /api/dictations/<id>/audio?part=<n> (the contract's "audio"): part n of the stored WAV, opened by its own
    format through dictation.audio_store (never the stored bytes: a sealed WAV is opened first), recorded as
    dictation.audio before any byte, one row per part."""
    dictation = reads.scoped(request, dictation_id, kind=reads.AUDIO)
    asked = request.GET.getlist('part')
    if len(asked) != 1 or not asked[0].isascii() or not _PART.fullmatch(asked[0]):
        _refuse(400, 'audio_part_required')
    part = int(asked[0])
    if dictation.audio_deleted_at is not None:
        _refuse(409, 'audio_deleted')
    if not dictation.wav_name or not dictation.wav_size:
        _refuse(409, 'audio_not_ready')
    if part >= audio_parts(dictation.wav_size):
        _refuse(400, 'audio_part_required')
    try:
        wav = audio_store.read_wav(dictation, dictation.wav_name, dictation.wav_sha256)
    except (audio_store.StoreRefused, file_crypto.FileCryptoError, OSError):
        _refuse(409, 'audio_unreadable')
    if len(wav) != dictation.wav_size:
        _refuse(409, 'audio_unreadable')
    piece = wav[part * AUDIO_PART_BYTES:(part + 1) * AUDIO_PART_BYTES]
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

    An Auto dictation with no type yet (lane B's B2: the lead's D777; BUILD-PLAN 4.1) queues the read of its type
    instead - one pick_type job, his, read 1 (dictation.note.pick) - never a note in no type; it is `writing`
    throughout its reads, and the pick then stores the type the two reads agreed on and queues its note, or asks him."""
    membership = request.dictation_membership
    dictation = reads.scoped(request, dictation_id, kind=reads.DETAIL, route='transcript')
    data = house_api._payload(request)
    text, shown, plays = data.get('text'), data.get('machine_sha256'), data.get('plays', 0)
    if not isinstance(text, str) or not isinstance(shown, str) or not _SHA256.fullmatch(shown):
        _refuse(400, 'transcript_unreadable')
    if not _whole(plays, high=1_000_000):
        _refuse(400, 'plays_unreadable')
    if house_api.UNSTORABLE.search(text):
        _refuse(400, 'words_unstorable')
    if len(text) > TRANSCRIPT_CHARS:
        _refuse(400, 'words_too_long')
    confirmed = canonical_text(text)
    if not confirmed.split():
        _refuse(400, 'words_required')
    # FID-6: a line end other than LF (U+2028, U+2029, U+0085, VT, FF, FS, GS, RS) stays inside a segment, and lane T's
    # request refuses every such segment - so words confirmed with one could never get a note: refused here, unchanged
    if any(ch in LINE_ENDS and ch != '\n' for ch in confirmed):
        _refuse(400, 'words_line_break')
    with transaction.atomic():
        locked = Dictation.objects.select_for_update().get(pk=dictation.pk)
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
        if locked.choose_mode == Dictation.AUTO and locked.template_id == '':
            # B2: its type is read first (dictation.note.pick, read 1); the reads queue its note once a type is stored
            job = DictationJob.objects.create(dictation=locked, kind=DictationJob.PICK_TYPE, requested_by=request.user)
        else:
            job = DictationJob.objects.create(
                dictation=locked, kind=DictationJob.WRITE_NOTE, requested_by=request.user,
                params={'template_id': locked.template_id, 'template_version': locked.template_version})
        locked.state, locked.last_change_at = Dictation.WRITING, timezone.now()
        locked.save(update_fields=['state', 'last_change_at'])
        audit.record(membership.workspace, 'dictation.transcript_confirmed', actor=request.user,
                     dictation=str(locked.pk), transcript=version.pk, **counts)
    return JsonResponse(_transcript_answer(locked, version, job), status=201)


# --- his choice of an Auto dictation's note type (lane B's B2: the lead's D777; BUILD-PLAN 4.1) -----------------------

def offered_template(template_id, category):
    """(id, version, sha256) of the template ``template_id`` a practice of the category ``category`` is offered now, at
    the version it is offered (dictation.library.offered: D562; D777's Q3), compared exactly; None for a type it is not
    offered, for a record that does not give its version and sha256 (nothing is stored that cannot be named exactly),
    and when the list cannot be read."""
    try:
        records = library.enabled_templates(category)
    except library.TemplateUnavailable:
        return None
    for record in records:
        if _record_field(record, 'id') == template_id:
            version, digest = _record_field(record, 'version'), _record_field(record, 'sha256')
            if _whole(version, low=1) and isinstance(digest, str) and _SHA256.fullmatch(digest):
                return template_id, version, digest
            return None
    return None


def choose_type(request, dictation_id):
    """POST /api/dictations/<id>/choose-type {template} (the contract's "choose_type"): the doctor's choice of the note
    type of his Auto dictation waiting at "Choose the note type" (Dictation.CHOOSING: Auto's reads named two types,
    none, or disagreed, or could not be made - dictation.note.pick). One his practice is offered now, at its offered
    version (offered_template, the start's rule), whether the reads named it or not: in one transaction under the
    dictation's lock the type stored (id, version, sha256 - the writer's stage holds the dictation to them), the
    dictation `writing`, and ONE write_note job queued with them, his, the params Confirm gives a type he chose at the
    start; audited dictation.type_chosen {dictation, job, template, version, named: whether the reads named it}.
    Refused, writing nothing: any other body (400 type_unreadable), a type not offered (400 template_unavailable), a
    dictation not waiting for his choice - another state, a type stored, no confirmed words, a job of it queued or
    running, a run of it in flight (409 type_not_now; as Write it again and Try again: the read's end moves the
    dictation to `choosing` and the loop marks its job ended just after, so a choice never meets the stale sweep's
    end of that job, dictation.worker.mark_stale) - and while a send of it waits for an operator (409, DS-D-12)."""
    membership = request.dictation_membership
    dictation = reads.scoped(request, dictation_id, kind=reads.DETAIL, route='choose-type')
    data = house_api._payload(request)
    if set(data) != {'template'} or not isinstance(data['template'], str) or not data['template']:
        _refuse(400, 'type_unreadable')
    chosen = offered_template(data['template'], access.specialties(membership.workspace))
    if chosen is None:
        _refuse(400, 'template_unavailable')
    with transaction.atomic():
        locked = Dictation.objects.select_for_update().get(pk=dictation.pk)
        if (locked.state != Dictation.CHOOSING or locked.choose_mode != Dictation.AUTO or locked.template_id != ''
                or not TranscriptVersion.objects.filter(dictation=locked, kind=TranscriptVersion.DOCTOR).exists()
                or DictationJob.objects.filter(dictation=locked, state__in=(DictationJob.QUEUED,
                                                                            DictationJob.RUNNING)).exists()
                or DictationRun.objects.filter(dictation=locked, state__in=(DictationRun.RESERVED,
                                                                            DictationRun.SENDING)).exists()):
            _refuse(409, 'type_not_now')
        if DictationRun.objects.filter(dictation=locked, state=DictationRun.UNKNOWN,
                                       reconciled_at__isnull=True).exists():
            _refuse(409, 'transcribe_again_operator')
        named = chosen[0] in types_named(locked)
        now = timezone.now()
        locked.template_id, locked.template_version, locked.template_sha256 = chosen
        locked.state, locked.failure_kind, locked.last_change_at = Dictation.WRITING, '', now
        locked.save(update_fields=['template_id', 'template_version', 'template_sha256', 'state', 'failure_kind',
                                   'last_change_at'])
        job = DictationJob.objects.create(dictation=locked, kind=DictationJob.WRITE_NOTE, requested_by=request.user,
                                          params={'template_id': chosen[0], 'template_version': chosen[1]})
        audit.record(membership.workspace, 'dictation.type_chosen', actor=request.user, dictation=str(locked.pk),
                     job=job.pk, template=chosen[0], version=chosen[1], named=named)
    return JsonResponse({'id': str(locked.pk), 'state': locked.state, 'job': job.pk})


# --- Discard (V1-D-22) ------------------------------------------------------------------------------------------------

def discard(request, dictation_id):
    """POST /api/dictations/<id>/discard (the contract's "discard"): under the dictation's lock, refused while a
    transcription run of it is reserved or sending (V1-D-22: no deletion meets a send in flight) and for a signed note;
    else removed at once by dictation.sweeps.discard (lane F2), in the same transaction."""
    membership = request.dictation_membership
    dictation = reads.scoped(request, dictation_id, kind=reads.DETAIL, route='discard')
    with transaction.atomic():
        locked = Dictation.objects.select_for_update().get(pk=dictation.pk)
        if locked.signed_at is not None or locked.state == Dictation.SIGNED:
            _refuse(409, 'signed_not_discarded')
        if DictationRun.objects.filter(dictation=locked, purpose=DictationRun.TRANSCRIBE,
                                       state__in=(DictationRun.RESERVED, DictationRun.SENDING)).exists():
            _refuse(409, 'discard_while_sending')
        try:
            sweeps.discard(locked, request.user)
        except sweeps.DiscardRefused as refused:
            # each of lane F2's refusals with its own true sentence (ACC-3): never "Transcribing" for another reason
            if refused.reason in (sweeps.NOT_AUTHOR, sweeps.GONE):
                raise Http404() from None
            name = {sweeps.SIGNED: 'signed_not_discarded', sweeps.WRITING: 'discard_while_writing',
                    sweeps.CHECKING: 'discard_while_checking', sweeps.CHECK_SENDING: 'discard_while_check_sends',
                    sweeps.PICKING: 'discard_while_picking',
                    sweeps.TABLE_CHECKING: 'discard_while_table_checks'}.get(refused.reason, 'discard_while_sending')
            if refused.reason in (sweeps.CHECKING, sweeps.CHECK_SENDING) and compose.table_note(locked):
                # D784, PARKED with the check over each row: with it on, a table note's check reads its rows too, and says
                # so (compose.table_note is false as it ships)
                name += '_rows'
            _refuse(409, name)
        # the one dictation.discarded row of the act (the contract: lane A writes it; ACC-4)
        audit.record(membership.workspace, 'dictation.discarded', actor=request.user, dictation=str(dictation.pk))
    return JsonResponse({'id': str(dictation.pk), 'discarded': True})


# --- Try again of a transcription (FAIL-5) ----------------------------------------------------------------------------

# A failed transcription a new run may cure (SPEC 3.4: busy "is offered to the doctor as 'Try again', which is a new
# run"; lane W's sentences say "Try again" for these): never one the vendor refused the audio for, too long, unreadable,
# at the ceiling, or whose stored audio could not be read back.
TRANSCRIBE_AGAIN_KINDS = ('busy', 'failed', 'unknown', 'reconcile', 'hold', 'unavailable')


def transcribe_again(request, dictation_id):
    """POST /api/dictations/<id>/transcribe-again (the contract's "transcribe_again"): the doctor's Try again of a
    transcription that failed for a passing reason - one transcribe job queued again for the stored recording, under
    the dictation's lock. Lane W's stage reuses a paid answer of the same request (never resent, FAIL-6) and sends
    anything else once, inside the ceiling. Refused, writing nothing, for any other state or failure, while a job is
    queued or running or a run is reserved or sending, while an unknown run waits for an operator (DS-D-12), and while a
    hold of the speech account stands."""
    membership = request.dictation_membership
    dictation = reads.scoped(request, dictation_id, kind=reads.DETAIL, route='transcribe-again')
    data = house_api._payload(request)
    if data:
        _refuse(400, 'transcribe_again_not_now')
    from . import jobs as dictation_jobs
    with transaction.atomic():
        locked = Dictation.objects.select_for_update().get(pk=dictation.pk)
        if (locked.state != Dictation.FAILED or locked.finished_at is None
                or locked.failure_kind not in TRANSCRIBE_AGAIN_KINDS
                or TranscriptVersion.objects.filter(dictation=locked).exists()
                or DictationJob.objects.filter(dictation=locked, state__in=(DictationJob.QUEUED,
                                                                            DictationJob.RUNNING)).exists()
                or DictationRun.objects.filter(dictation=locked, state__in=(DictationRun.RESERVED,
                                                                            DictationRun.SENDING)).exists()):
            _refuse(409, 'transcribe_again_not_now')
        if DictationRun.objects.filter(dictation=locked, state=DictationRun.UNKNOWN,
                                       reconciled_at__isnull=True).exists():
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
    except (audio_store.StoreRefused, file_crypto.FileCryptoError, OSError):
        _refuse(409, 'file_unreadable')
    if len(data) != row.size:
        _refuse(409, 'file_unreadable')
    return dictation, row, data


def _download(row, data):
    response = HttpResponse(data, content_type=FILE_TYPES[row.fmt])
    fallback = f'note.{row.fmt}'
    response['Content-Disposition'] = f'attachment; filename="{house_customer.safe_name(row.download_name, fallback)}"'
    return response


@read_audit.phi_read(read_audit.DICTATION_FILE)
def file_pdf(request, dictation_id):
    """GET /api/dictations/<id>/files/pdf: the PDF stored at signing, recorded as dictation.file before any byte."""
    dictation, row, data = _signed_file(request, dictation_id, NoteFile.PDF)
    _recorded(request, reads.FILE, dictation.workspace_id, reads.dictation_filters(dictation.pk, format=NoteFile.PDF))
    return _download(row, data)


@read_audit.phi_read(read_audit.DICTATION_FILE)
def file_docx(request, dictation_id):
    """GET /api/dictations/<id>/files/docx: the Word file stored at signing, recorded as dictation.file first."""
    dictation, row, data = _signed_file(request, dictation_id, NoteFile.DOCX)
    _recorded(request, reads.FILE, dictation.workspace_id, reads.dictation_filters(dictation.pk, format=NoteFile.DOCX))
    return _download(row, data)


# --- the name to print (V1-D-3) ---------------------------------------------------------------------------------------

def print_name(request):
    """POST /api/dictation-print-name (the contract's "print_name"): the doctor's own name to print, stored in its
    normalised form after every rule, as an append-only PrintName row of his membership; the same name again writes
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
