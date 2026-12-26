"""The ElevenLabs adapter: the request built, the answer read (DS-16; SPEC 3.4 "What is sent", "What comes back",
"Errors and holds"; V1-D-7; D-DB-20; lane W). Pure: no network, no database, no clock. The fake, the replay and the live
transport all hand their answer to the same read() and transcript(), so the parser is the one the live send uses.

THE ONE REQUEST (SPEC:969-983; V1-D-7 one engine; V1-D-6 no key terms). `POST https://api.elevenlabs.io/v1/speech-to-text`,
multipart: the fields of FIELDS in that order, then the file `dictation.wav` (`audio/wav`), the stored WAV as is. A part
of a visit goes the same way with VISIT_FIELDS, which ask for its voices (`diarize=true`) and differ in nothing else. No
`keyterms`. While settings.SYNTHETIC_ONLY is false the address asks for Zero Retention Mode (create_url), which the
vendor grants an enterprise account alone. Never `transcript_edit`, `entity_redaction`, `entity_detection`, `webhook`, `source_url`, `cloud_storage_url`,
`use_multi_channel`, `numbers_format`, `num_speakers`, `no_verbatim=true` or a dictation's `diarize=true`, and nothing about
the patient, the doctor, the practice or the document in any field, header or file name: build() is given the audio and
the options and nothing else. The model is `scribe_v2_medical` and nothing else: build() refuses any other
settings.SPEECH_ENGINE.
**Provisional** until the probe's answer (or, on the owner's "no", the first live send) is read by a person (D-DB-20);
tests/test_dictation_adapter.py pins it, and a mismatch is fixed with its pin before any further live send.

THE DELETE (V1-D-22's drain): `DELETE https://api.elevenlabs.io/v1/speech-to-text/transcripts/<id>` - method, path and
the id only, the id URL-quoted whole (it is checked readable first: dictation.jobs.readable_id).

READING AN ANSWER (read): the error map of SPEC 3.4, failing closed where it is silent -
- 200: succeeded; its transcription_id kept when it is readable (else a copy we cannot name: dictation.jobs);
- 202 (an asynchronous answer we never ask for), any other 1xx, 2xx or 3xx (redirects are not followed), 502, 504, a
  timeout, a lost connection or any other error after the request began: unknown - it may have reached the vendor;
- 400, 422: failed `document`; 401, 402, 403, 404: failed, hold auth, quota, permission, refused;
- 429: busy when positively identified (its detail's code - or, without one, its type, or its status - is
  rate_limit_exceeded, concurrent_limit_exceeded or system_busy), any other 429 a quota hold (fail closed);
- 503: failed `busy`; 500 and any other 5xx: failed `failed`; any other 4xx: failed `failed`;
- an answer over the 8 MiB the transport reads: its body is not kept; a 200 so is succeeded with no readable id.
The vendor's free-text message is never copied into the outcome's error (the raw answer is kept as received).

PARSING (transcript): `text` is never changed; every `words[]` item kept - `word` items as words, `audio_event` items
as events (never dropped), `spacing` items only for their text; character offsets by concatenating the items when that
rebuilds `text`, else a forward search, else `aligned` is False; times in whole ms (half up) with the range check
`0 <= start <= end <= duration + 1000` and starts in order (`timing_valid`), never clamped; a logprob kept as given,
None when absent or not finite, never a 0-1 confidence. Required: `text` (a string), `words` (a list of objects, each
with a string `text` and a `type` of word, spacing or audio_event) and a readable `transcription_id`; a missing or
mistyped required field, or an unknown item type, is Unreadable (shape drift). read(raw) and transcript(raw) are
deterministic: the same bytes give the same transcript, so a stored transcript can be checked against its raw answer.
A word's voice is its `speaker_id` where that is a string. Of a visit's answer only the words are required: an id, a
voice, a time, the language or the length that is missing or wrong is None there, never a reason to lose what was said.
Its `text` and its `words[]` say the same twice. Where they are not alike they are laid side by side (_side_by_side):
a forward search would take the next word like a missing one for it, and the lines from there on for somebody else's.
The fuller of the two is its text: the items in a row where `text` is empty, ends early or lacks a sentence. How many
words only one of the two has is told (`unplaced`).
"""
from __future__ import annotations

import dataclasses
import difflib
import json
import math
import re
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Optional
from urllib.parse import quote

from django.conf import settings

from .. import jobs
from . import audio, contract

ENGINE = 'elevenlabs'
MODEL = 'scribe_v2_medical'
ADAPTER_VERSION = 'cptstudio-speech-elevenlabs@1'
HOST = 'https://api.elevenlabs.io'
CREATE_PATH = '/v1/speech-to-text'
DELETE_PATH = '/v1/speech-to-text/transcripts/'
CREATE_URL = HOST + CREATE_PATH
ZERO_RETENTION_URL = CREATE_URL + '?enable_logging=false'
FILE_FIELD, FILE_NAME, MEDIA_TYPE = 'file', 'dictation.wav', 'audio/wav'
LANGUAGE = 'en'
# The form fields, in the order the transport writes them (SPEC:969-983), every value as the multipart form carries it.
FIELDS = (
    ('model_id', MODEL),
    ('language_code', LANGUAGE),
    ('timestamps_granularity', 'word'),
    ('tag_audio_events', 'false'),
    ('diarize', 'false'),
    ('no_verbatim', 'false'),
    ('temperature', '0'),
    ('seed', '0'),
)
VISIT_FIELDS = tuple((name, 'true' if name == 'diarize' else value) for name, value in FIELDS)
HOLD_STATUS = {401: jobs.AUTH, 402: jobs.QUOTA, 403: jobs.PERMISSION, 404: jobs.REFUSED}
DOCUMENT_STATUS = (400, 422)
UNKNOWN_STATUS = (502, 504)
BUSY_429 = ('rate_limit_exceeded', 'concurrent_limit_exceeded', 'system_busy')
ITEM_WORD, ITEM_SPACING, ITEM_EVENT = 'word', 'spacing', 'audio_event'
USAGE_BASIS = 'audio_duration_secs as the vendor answered it'
SLACK_MS = 1000  # a word may end up to this long after the recording's end before timing_valid is False
CODE_CHARS = 60


class EngineRefused(Exception):
    """The request cannot be built: another engine is configured, or the audio is not the one accepted WAV."""


class Unreadable(Exception):
    """The answer is not the vendor's documented shape (bad JSON or shape drift): the stage fails `unreadable`."""


# --- the request ---------------------------------------------------------------------------------------------------------

def create_url() -> str:
    """Where a recording is sent, read at call time: a real one only where the vendor keeps neither it nor its words."""
    return CREATE_URL if settings.SYNTHETIC_ONLY is True else ZERO_RETENTION_URL


def audio_of(data: bytes) -> contract.Audio:
    """The contract's Audio of one stored WAV, its length counted from its samples (AudioRefused for any other shape)."""
    info = audio.read_wav(data)
    return contract.Audio(data=bytes(data), sha256=contract.sha256_hex(bytes(data)), frames=info.frames,
                          duration_ms=info.duration_ms, whole_seconds=info.whole_seconds)


def build(recording: contract.Audio, options: contract.Options = contract.Options()) -> contract.Request:
    """The one request for ``recording`` (see the module); EngineRefused for another engine or language, or audio
    whose bytes do not match its sha256 or the accepted shape."""
    if settings.SPEECH_ENGINE != MODEL:
        raise EngineRefused('The speech engine is not scribe_v2_medical; nothing was built.')
    if options.language != LANGUAGE:
        raise EngineRefused('Only US English is transcribed; nothing was built.')
    data = bytes(recording.data)
    if contract.sha256_hex(data) != recording.sha256:
        raise EngineRefused('The audio does not match its sha256; nothing was built.')
    try:
        info = audio.read_wav(data)
    except audio.AudioRefused:
        raise EngineRefused('The audio is not the one accepted WAV; nothing was built.') from None
    if info.frames != recording.frames:
        raise EngineRefused('The audio does not hold the frames it was measured at; nothing was built.')
    url = create_url()
    fields = VISIT_FIELDS if options.voices else FIELDS
    stored = {
        'method': 'POST',
        'url': url,
        'fields': [[name, value] for name, value in fields],
        'file': {'field': FILE_FIELD, 'filename': FILE_NAME, 'media_type': MEDIA_TYPE, 'sha256': recording.sha256,
                 'bytes': len(data)},
    }
    return contract.Request(method='POST', url=url, fields=fields, file_field=FILE_FIELD, file_name=FILE_NAME,
                            media_type=MEDIA_TYPE, data=data, model=MODEL, stored=stored,
                            sha256=contract.sha256_hex(contract.canonical(stored)))


def delete_request(transcription_id: str) -> contract.Request:
    """The vendor-copy delete of ``transcription_id``: method, path and id only (EngineRefused for an unreadable id)."""
    if not jobs.readable_id(transcription_id):
        raise EngineRefused('The transcription id is not readable; nothing was built.')
    url = HOST + DELETE_PATH + quote(transcription_id, safe='')
    stored = {'method': 'DELETE', 'url': url, 'transcription_id': transcription_id}
    return contract.Request(method='DELETE', url=url, model='', stored=stored,
                            sha256=contract.sha256_hex(contract.canonical(stored)))


# --- reading an answer -----------------------------------------------------------------------------------------------------

def _json(body: bytes):
    try:
        return json.loads(bytes(body or b'').decode('utf-8'))
    except (UnicodeDecodeError, ValueError, RecursionError):
        return None


def _detail(body: bytes) -> dict:
    found = _json(body)
    detail = found.get('detail') if isinstance(found, dict) else None
    return detail if isinstance(detail, dict) else {}


def _first_named(detail: dict):
    """The most specific error name the detail gives: its code, else its type, else its status (None when none is a
    string)."""
    for key in ('code', 'type', 'status'):
        value = detail.get(key)
        if value is not None:
            return value if isinstance(value, str) else None
    return None


def vendor_code(body: bytes) -> str:
    """The vendor's error name, when it is a short identifier (else ''): fixed words, never its free-text message."""
    name = _first_named(_detail(body))
    if isinstance(name, str) and 0 < len(name) <= CODE_CHARS and all(ch.isascii() and (ch.isalnum() or ch in '_.-')
                                                                      for ch in name):
        return name
    return ''


def identified_busy(body: bytes) -> bool:
    """Whether a 429's body names one of BUSY_429 as its most specific error name (any other, or none: a quota hold)."""
    return _first_named(_detail(body)) in BUSY_429


def transcription_id_of(body: bytes) -> str:
    """The readable transcription_id of a 200's body, else '' (bad JSON, drift, or an id no path may carry)."""
    found = _json(body)
    value = found.get('transcription_id') if isinstance(found, dict) else None
    return value if jobs.readable_id(value) else ''


def vendor_seconds(body: bytes):
    """The vendor's `audio_duration_secs` when it is a finite number at least 0, else None."""
    found = _json(body)
    value = found.get('audio_duration_secs') if isinstance(found, dict) else None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
        return None
    return value


def read(answer: contract.Answer) -> jobs.Outcome:
    """The outcome of one create request's ``answer`` (see the module's error map)."""
    common = {'latency_ms': answer.latency_ms, 'request_id': (answer.request_id or '')[:120]}
    if answer.failure == contract.NOT_SENT or not answer.sent:
        return jobs.Outcome(state=jobs.NOT_SENT, sent=False, failure_kind=jobs.UNAVAILABLE,
                            error=answer.error or 'Nothing was sent.', **common)
    if answer.failure in (contract.TIMEOUT, contract.LOST, contract.RAISED):
        return jobs.Outcome(state=jobs.UNKNOWN, sent=True, failure_kind=jobs.UNKNOWN_KIND,
                            error=answer.error or 'The request may have reached the vendor; its outcome is not known.',
                            **common)
    status = answer.status
    if isinstance(status, bool) or not isinstance(status, int):
        return jobs.Outcome(state=jobs.UNKNOWN, sent=True, failure_kind=jobs.UNKNOWN_KIND,
                            error='An answer arrived with no status; its outcome is not known.', **common)
    too_large = answer.failure == contract.TOO_LARGE
    body = b'' if too_large else bytes(answer.body or b'')
    if status == 200:
        seconds = vendor_seconds(body)
        usage = {'audio_duration_secs': seconds} if seconds is not None else {}
        return jobs.Outcome(state=jobs.SUCCEEDED, sent=True, http_status=200, response_bytes=body,
                            transcription_id=transcription_id_of(body), usage=usage,
                            usage_basis=USAGE_BASIS if usage else '',
                            error='The answer was over the size read and was not kept.' if too_large else '',
                            **common)
    code = vendor_code(body)
    named = f' ({code})' if code else ''
    if status < 400 or status in UNKNOWN_STATUS or status > 599:
        return jobs.Outcome(state=jobs.UNKNOWN, sent=True, failure_kind=jobs.UNKNOWN_KIND, http_status=status,
                            response_bytes=body, vendor_code=code,
                            error=f'HTTP {status}{named}: the request may have reached the vendor; its outcome is not '
                                  'known.', **common)
    failed = {'state': jobs.FAILED, 'sent': True, 'http_status': status, 'response_bytes': body, 'vendor_code': code}
    if status in DOCUMENT_STATUS:
        return jobs.Outcome(failure_kind=jobs.DOCUMENT, error=f'HTTP {status}{named}: the audio was refused.',
                            **failed, **common)
    if status in HOLD_STATUS:
        return jobs.Outcome(failure_kind=jobs.HOLD, hold=HOLD_STATUS[status],
                            error=f'HTTP {status}{named}: the account refused the request; speech sends are held.',
                            **failed, **common)
    if status == 429:
        if identified_busy(body):
            return jobs.Outcome(failure_kind=jobs.BUSY, error=f'HTTP 429{named}: busy.', **failed, **common)
        return jobs.Outcome(failure_kind=jobs.HOLD, hold=jobs.QUOTA,
                            error=f'HTTP 429{named}: not an identified rate limit; held as a quota refusal.',
                            **failed, **common)
    if status == 503:
        return jobs.Outcome(failure_kind=jobs.BUSY, error=f'HTTP 503{named}: busy.', **failed, **common)
    return jobs.Outcome(failure_kind=jobs.FAILED_KIND, error=f'HTTP {status}{named}: the request failed.', **failed,
                        **common)


# --- parsing a 200 ---------------------------------------------------------------------------------------------------------

def _ms(value) -> Optional[int]:
    """Seconds as whole milliseconds, half up; None for no value or a non-finite one; Unreadable for a non-number."""
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise Unreadable('A time is not a number.')
    if not math.isfinite(value):
        return None
    try:
        return int((Decimal(str(value)) * 1000).quantize(Decimal(1), rounding=ROUND_HALF_UP))
    except InvalidOperation:
        return None


def _visit_ms(value, last: int) -> Optional[int]:
    """_ms of a visit's word: None too where it is no number, or no place in the recording, which ends at ``last``."""
    try:
        found = _ms(value)
    except (Unreadable, OverflowError):
        return None
    return found if found is not None and 0 <= found <= last else None


# A character PostgreSQL's text cannot store (NUL) or UTF-8 cannot encode (a lone surrogate): the house's own rule
# (studio.api.UNSTORABLE), copied so the speech adapter imports no web module.
_UNSTORABLE = re.compile('[\x00\ud800-\udfff]')


def _logprob(value) -> Optional[float]:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise Unreadable('A logprob is not a number.')
    return float(value) if math.isfinite(value) else None


# A word as _side_by_side compares it: its letters and digits. The quote or sign it begins with is of its place too.
_SPOKEN = re.compile(r'(?:(?<!\S)[^\w\s]+)?(\w+)')


def _side_by_side(text: str, words: list) -> tuple:
    """(the ``words`` that ``text`` has, each in its place there, how many words only ``text`` has, how many only the
    list). The two are compared as sequences, the longest stretch they share first, so a word that only one of them has
    moves no other. A capital, a stop or a space that differs makes no other word; a noise the text lacks is no word."""
    ours = list(_SPOKEN.finditer(text))
    theirs = [(said, word) for word in words for said in _SPOKEN.findall(word.text)]
    same = difflib.SequenceMatcher(None, [one[1].lower() for one in ours], [said.lower() for said, _ in theirs],
                                   autojunk=False)
    placed = [dataclasses.replace(theirs[b + n][1], char_start=ours[a + n].start(), char_end=ours[a + n].end())
              for a, b, size in same.get_matching_blocks() for n in range(size)]
    said = sum(word.kind == contract.WORD for _, word in theirs)
    found = sum(word.kind == contract.WORD for word in placed)
    return placed, len(ours) - len(placed), said - found


def transcript(body: bytes, *, duration_ms: int, boundaries_ms=(), visit: bool = False) -> contract.Transcript:
    """The transcript of a 200's ``body`` (see the module), for a recording of ``duration_ms`` (our count, from the
    samples); ``boundaries_ms`` are the takes' starts after the first (segments@1); ``visit``: it is a part of a visit.
    Unreadable for bad JSON or drift."""
    found = _json(body)
    if not isinstance(found, dict):
        raise Unreadable('The answer is not a JSON object.')
    text, items = found.get('text'), found.get('words')
    if not isinstance(text, str):
        raise Unreadable('The answer has no text.')
    if not isinstance(items, list):
        raise Unreadable('The answer has no word list.')
    if not visit and not jobs.readable_id(found.get('transcription_id')):
        raise Unreadable('The answer has no readable transcription id.')
    language = None if visit else found.get('language_code')
    if language is not None and not isinstance(language, str):
        raise Unreadable('The answer\'s language is not a string.')
    if language is not None and _UNSTORABLE.search(language):
        # SV-3 of the review repair's own attack: the transcript's sha256 could not encode it, and the stage failed for
        # good on every Try again; unreadable here, before any statement
        raise Unreadable('The answer\'s language holds a character the database cannot store.')
    seconds = vendor_seconds(body) if visit else found.get('audio_duration_secs')
    if seconds is not None and (isinstance(seconds, bool) or not isinstance(seconds, (int, float))):
        raise Unreadable('The answer\'s duration is not a number.')
    vendor_ms = _ms(seconds)
    if _UNSTORABLE.search(text):
        raise Unreadable('The answer\'s text holds a character the database cannot store.')
    parsed, last = [], duration_ms + SLACK_MS  # (item text, kind or None for spacing, start_ms, end_ms, logprob, voice)
    for item in items:
        if not isinstance(item, dict) or not isinstance(item.get('text'), str) or not isinstance(item.get('type'), str):
            raise Unreadable('A word item is not an object with a text and a type.')
        if _UNSTORABLE.search(item['text']):
            # ACC-2 (the review repair): a NUL or a lone surrogate the database refuses would fail the transcript's
            # insert, and the database's error would carry the statement's literals - the dictated words - into the
            # worker's log; such an answer is unreadable here, before any statement is made
            raise Unreadable('A word item holds a character the database cannot store.')
        kind = {ITEM_WORD: contract.WORD, ITEM_EVENT: contract.EVENT, ITEM_SPACING: None}.get(item['type'], '?')
        if kind == '?':
            raise Unreadable('A word item has a type the adapter does not read.')
        start, end, logprob, voice = (item.get(name) for name in ('start', 'end', 'logprob', 'speaker_id'))
        said = (_visit_ms(start, last), _visit_ms(end, last), None) if visit else (_ms(start), _ms(end), _logprob(logprob))
        parsed.append((item['text'], kind, *said, voice if isinstance(voice, str) and voice else None))
    own = ''.join(entry[0] for entry in parsed)
    if visit and own != text and all(entry[0] == entry[0].strip() for entry in parsed):
        # no item brings a space: one stands between each two
        parsed = [one for entry in parsed for one in ((' ', None, None, None, None, None), entry)][1:]
        own = ''.join(entry[0] for entry in parsed)
    concatenated = visit or own == text  # a visit's words are placed in their own text, and then set beside the other
    words, cursor, aligned = [], 0, True
    for entry_text, kind, start_ms, end_ms, logprob, voice in parsed:
        if concatenated:
            # the items rebuild the text exactly: each sits where the items before it end
            char_start, cursor = cursor, cursor + len(entry_text)
            char_end = cursor
            if kind is None:
                continue
        else:
            if kind is None:
                continue  # a spacing item is found by the next word's forward search
            position = text.find(entry_text, cursor) if entry_text else -1
            if position < 0:
                char_start = char_end = None
                aligned = False
            else:
                char_start, char_end = position, position + len(entry_text)
                cursor = char_end
        words.append(contract.Word(i=len(words), text=entry_text, kind=kind, char_start=char_start, char_end=char_end,
                                   start_ms=start_ms, end_ms=end_ms, logprob=logprob, voice=voice))
    unplaced = 0
    if visit and own != text:
        placed, only_text, only_words = _side_by_side(text, words)
        text, words = (own, words) if only_words > only_text else (text, placed)
        unplaced = only_text + only_words
    timed = [word for word in words if word.start_ms is not None or word.end_ms is not None]
    timing_valid, previous = True, None
    for word in words:
        if word.start_ms is None or word.end_ms is None:
            timing_valid = False
            continue
        if not 0 <= word.start_ms <= word.end_ms <= last:
            timing_valid = False
        if previous is not None and word.start_ms < previous:
            timing_valid = False
        previous = word.start_ms
    signal = 'logprob' if any(word.logprob is not None for word in words) else 'none'
    return contract.Transcript(
        text=text, words=tuple(words),
        segments=contract.segments_of(text, words, boundaries_ms if timing_valid else ()),
        language=language, timing='word' if timed else 'none', signal=signal, aligned=aligned,
        timing_valid=timing_valid and bool(words), vendor_duration_ms=vendor_ms, unplaced=unplaced)
