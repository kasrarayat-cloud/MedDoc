"""The note writer's request (lane T, T2; SPEC 3.6 "The request"; DS-22 as revision 5 shrinks it; V1-D-23).

One plain Messages API call per note: ``client.messages.stream(...)`` then ``get_final_message()``, through the SDK's
NON-beta namespace (the coder uses only the beta one, studio/fable/client.py), with the SDK client the coder's own
LiveCoder.client() makes (the coder's credentials file read by path at send time, max_retries=0: the SDK sends nothing
again by itself; the one automatic write again, of an EMPTY answer, is the stage's own job, D700, dictation.note.stage
step 10). The request holds exactly model, max_tokens, system, messages and output_config (effort and the answer
schema lane N's dictation.note.schema.answer_schema builds); no betas, fallbacks, tools, citations, thread, container,
mcp_servers, context_management, temperature, thinking, metadata or cache control (SPEC 3.6, DS-D-13).

That automatic write again is sent in the request's TEXT FORM (text_form, D734): the same request with output_config's
format removed (its effort kept) and the same answer schema written into the system text instead, after TEXT_FORM_LEAD.
Why: under the json_schema format the writer sometimes ends its turn right after thinking (its thinking had planned the
full note), and the format then closes the answer as the minimal valid JSON - fits true, every list empty: an EMPTY note
- in about 20-40% of sends, at every effort and with every instruction the lab tried; without the format, the schema in
the system text, 16 of 16 lab sends wrote the full note, the 7 of the final form read by the strict reader directly
(the lead's D727-D734; the lab's V6, whose request text_form makes byte for byte). Its answer is read from its one text
block with ONE surrounding code fence stripped at most (text_form_answer), then by the same strict reader: anything
else is the unreadable answer it always was. The first send is unchanged: build's request, its answer read as it is.

The input, in order (SPEC 3.6, less revision 5's cuts): the system text (dictation.note.prompt.NOTE_SYSTEM); the
template as plain text with the other enabled template's id, title and printed title; the confirmed transcript as one
text document titled "Dictation", one segment per line as ``S12 | words`` (labels S1..Sn in order, SPEC 3.5); and the
instruction. For a template with a table section ONLY (lane B's B6j, the lead's D885 (1), after the owner's Fable answer
D884: which spoken copy a table value came from is the writer's to say, not code's to guess) every word of that document
carries a letter label just before it, ``S12 | [aa]Reflux [ab]of ...`` (labelled_document): one label per word as
str.split cuts the segment (as dictation.note.checks.Transcript counts words), numbered across the WHOLE dictation in
segment order, so label k is the word at Transcript position k - two lower-case letters for the first 676 words ('aa' to
'zz'), three after, never a digit (a digit beside a number would invite a mix-up); the writer copies each quoted word's
label into the source's `tags` (dictation.note.prompt.LABEL_RULES; dictation.note.schema) and the checks only check them.
Every other note's document is transcript_document's, byte for byte, and so is what the pick read and the line check send
(they call transcript_document). **Never sent** (SPEC 3.6): audio, the machine transcript, the typed fields (the patient, the date of birth,
the date of service, the place of service, insurance, the referring clinician), the name to print, the practice's name,
settings, wordings, vendor names. The stored request keeps the text in full and its identity is the sha256 of its
canonical JSON (the coder's form); NOTE_MODE=replay reads the recorded final message by that sha256 and calls nothing.

- build(template, others, segments, schema): the request, pure (no database, no settings, no SDK);
- for_draft(dictation, transcript, template): the production request (lane N's answer_schema);
- text_form(request), text_form_answer(text): D734's text form of a request, pure, and the reading of its answer's text
  (one surrounding code fence stripped at most): the stage's automatic write again sends the one and reads the other;
- live_gate_problem(dictation, requested_by): '' when a live send may go, else why not (V1-D-23);
- worst_case_usd(counted), usd_units(amount): the coder's own worst-case formula, one attempt (DS-D-43's units);
- LiveNoteWriter, ReplayNoteWriter, writer(mode): the senders; count_input_tokens and send.

The SDK (anthropic and its transport) and the coder's client are imported inside the functions that send, never at the
top: the web imports Dictation's modules and loads no AI library (R2-4, tests/test_web_process.py).
"""
from __future__ import annotations

import copy
import hashlib
import json
import logging
import re
import time
import unicodedata
from dataclasses import dataclass, replace
from decimal import ROUND_CEILING, Decimal
from pathlib import Path
from typing import Any, Callable, Optional

from django.conf import settings

from studio.fable import UNAVAILABLE
from studio.fable import pricing

from . import prompt
from .schema import table_sections

log = logging.getLogger(__name__)

NOTE_MODEL = pricing.MODEL  # claude-fable-5-2, the house model (studio/fable/client.py MODEL; one vendor, D441)
NOTE_MAX_TOKENS = 32_000  # SPEC 3.6: thinking and the answer share it; about 3x the largest output once measured
NOTE_EFFORT = 'high'  # SPEC 3.6 and DS-22: "start with high"; apart from settings.CODING_EFFORT
REQUEST_VERSION = 'dictation-note-request@1'  # DictationRun.adapter_version of a note run
DOCUMENT_TITLE = 'Dictation'
TEXT_MEDIA_TYPE = 'text/plain'
INSTRUCTION = 'Write the draft note for this dictation.'
REQUEST_KEYS = ('model', 'max_tokens', 'system', 'messages', 'output_config')
COUNT_KEYS = ('model', 'system', 'messages', 'output_config')  # count_tokens takes no max_tokens
# What a note request never carries, at any depth (SPEC 3.6; the brief's list and SPEC's table).
FORBIDDEN_KEYS = ('betas', 'fallbacks', 'tools', 'tool_choice', 'citations', 'thread', 'container', 'mcp_servers',
                  'context_management', 'temperature', 'top_p', 'top_k', 'thinking', 'cache_control', 'metadata',
                  'service_tier', 'stop_sequences')
LIVE, REPLAY, DISABLED = 'live', 'replay', 'disabled'
BASE_URL = 'https://api.anthropic.com'
ENDPOINT = f'{BASE_URL}/v1/messages'
UNITS_PER_USD = Decimal(100_000_000)  # DS-D-43: money is whole units of $0.00000001, rounded up
SEGMENT_LABEL = 'S{}'
# lane B's B6j (the lead's D885 (1)): a table template's transcript document labels each word - letters only
LABEL_LETTERS = 'abcdefghijklmnopqrstuvwxyz'
# Characters that would end a line of the transcript document (str.splitlines' set) or that the database cannot hold.
LINE_ENDS = frozenset('\n\r\x0b\x0c\x1c\x1d\x1e\x85  \x00')
# D734: the form of the stage's automatic write again (text_form): no output_config.format, the schema in the system
TEXT_FORM = 'text'
# D734: the words before the answer schema in a text form's system text, word for word the lab's V6 (lab.py
# V6_SCHEMA_LEAD), whose 7 of 7 sends were written and read by the strict reader directly
TEXT_FORM_LEAD = ('Write the answer as one JSON object and nothing else. It must follow this JSON Schema exactly: '
                  'every required property, no other property, each value of the type and the values the schema '
                  'allows.')
# D734: ONE code fence around the whole answer text - opened by ``` or ```json and a line feed, closed by a line feed
# and ``` - with nothing outside it but JSON white space (RFC 8259: space, tab, line feed, carriage return)
TEXT_FORM_FENCE = re.compile(r'[ \t\n\r]*```(?:json)?\n(?P<inside>.*)\n```[ \t\n\r]*', re.DOTALL)

# The live gate's refusals (fixed words; nothing of the dictation in them).
NOT_SYNTHETIC_ONLY = 'Notes are written only while this installation is synthetic-only.'
NOT_AUTHORIZED = 'Note writing is not authorized on this installation.'
NOT_ATTESTED = 'The dictation is not attested as synthetic by its doctor.'
NOT_THE_AUTHOR = 'Only the dictating doctor can have the note written.'
NOT_ALLOWED = 'The dictating doctor cannot dictate in this practice.'


class RequestRefused(Exception):
    """A request cannot be built from what it was given (a transcript with no segment, a segment holding a line end);
    ``reason`` names the rule in fixed words, never the text."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


def canonical(value: Any) -> bytes:
    """The exact bytes a request is hashed and stored as: the coder's canonical JSON (studio/fable/client.py
    `canonical`, the same form; copied so this module never loads the coder's client and its SDK)."""
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')


@dataclass(frozen=True)
class NoteRequest:
    params: dict  # the keyword arguments of client.messages.stream, and the stored request (the text in full)
    sha256: str  # of canonical(params): the request's identity and its replay key
    text_sha256: str  # of the transcript document's text, as sent
    template_ref: str  # id@version of the chosen template
    template_sha256: str
    other_template_ids: tuple
    segment_count: int


def segment_texts(segments) -> list:
    """The confirmed transcript's segments as texts, in order (TranscriptVersion.segments: each a string, or an object
    whose `text` is one, with an optional `label` that must be its place's S1..Sn). RequestRefused otherwise."""
    if not isinstance(segments, (list, tuple)) or not segments:
        raise RequestRefused('the confirmed transcript has no segment')
    texts = []
    for index, segment in enumerate(segments):
        label = SEGMENT_LABEL.format(index + 1)
        if isinstance(segment, dict):
            if segment.get('label', label) != label:
                raise RequestRefused(f'segment {index + 1} carries another label')
            segment = segment.get('text')
        if not isinstance(segment, str) or not segment.strip():
            raise RequestRefused(f'segment {index + 1} holds no text')
        if any(character in LINE_ENDS for character in segment):
            raise RequestRefused(f'segment {index + 1} holds a line end')
        if unicodedata.normalize('NFC', segment) != segment:
            raise RequestRefused(f'segment {index + 1} is not canonical (NFC)')
        texts.append(segment)
    return texts


def transcript_document(texts) -> str:
    """The transcript as the writer reads it: one segment per line, ``S12 | words`` (SPEC 3.6 input 4)."""
    return '\n'.join(f'{SEGMENT_LABEL.format(index)} | {text}' for index, text in enumerate(texts, 1))


def word_label(position: int) -> str:
    """The letter label of the word at transcript ``position`` (lane B's B6j, the lead's D885 (1)): two lower-case
    letters for the first 676 words ('aa' to 'zz'), three for the next 17,576, and so on - letters only, never a digit,
    and no label the start of another's run of the same length (each length a block of its own)."""
    if type(position) is not int or position < 0:
        raise ValueError('a word position is a whole number from 0')
    size, base = 2, 0
    while position >= base + len(LABEL_LETTERS) ** size:
        base += len(LABEL_LETTERS) ** size
        size += 1
    rest, letters = position - base, []
    for _ in range(size):
        rest, letter = divmod(rest, len(LABEL_LETTERS))
        letters.append(LABEL_LETTERS[letter])
    return ''.join(reversed(letters))


def labelled_document(texts) -> str:
    """A table template's transcript as the writer reads it (lane B's B6j, the lead's D885 (1)): one segment per line,
    ``S12 | [aa]Reflux [ab]of ...`` - each word as str.split cuts its segment (dictation.note.checks.Transcript's words)
    with its label just before it (word_label), the labels numbering the WHOLE dictation in segment order, so label k is
    the word at Transcript position k."""
    lines, position = [], 0
    for index, text in enumerate(texts, 1):
        words = []
        for word in text.split():
            words.append(f'[{word_label(position)}]{word}')
            position += 1
        lines.append(f"{SEGMENT_LABEL.format(index)} | {' '.join(words)}")
    return '\n'.join(lines)


def build(template, others, segments, schema) -> NoteRequest:
    """The request for ``segments`` (the confirmed transcript's) under ``template`` (a dictation.library.Template),
    telling the writer of ``others`` (the other enabled templates), with ``schema`` (lane N's answer schema) as the
    output format. Pure: it reads no database, no setting and no clock."""
    if not isinstance(schema, dict) or not schema:
        raise RequestRefused('the answer schema is not a JSON schema object')
    others = tuple(others)
    if any(other.id == template.id for other in others):
        raise RequestRefused('the chosen template is among the others')
    texts = segment_texts(segments)
    # lane B's B6j (the lead's D885 (1)): a template with a table section is sent its transcript labelled, word by word
    document = labelled_document(texts) if table_sections(template) else transcript_document(texts)
    params = {
        'model': NOTE_MODEL,
        'max_tokens': NOTE_MAX_TOKENS,
        'system': prompt.NOTE_SYSTEM,
        'messages': [{'role': 'user', 'content': [
            {'type': 'text', 'text': prompt.template_text(template, others)},
            {'type': 'document', 'title': DOCUMENT_TITLE,
             'source': {'type': 'text', 'media_type': TEXT_MEDIA_TYPE, 'data': document}},
            {'type': 'text', 'text': INSTRUCTION},
        ]}],
        'output_config': {'effort': NOTE_EFFORT, 'format': {'type': 'json_schema', 'schema': copy.deepcopy(schema)}},
    }
    try:
        body = canonical(params)
    except (TypeError, ValueError):
        raise RequestRefused('the answer schema is not JSON') from None
    return NoteRequest(params=json.loads(body), sha256=hashlib.sha256(body).hexdigest(),
                       text_sha256=hashlib.sha256(document.encode('utf-8')).hexdigest(),
                       template_ref=template.ref, template_sha256=template.sha256,
                       other_template_ids=tuple(other.id for other in others), segment_count=len(texts))


def for_draft(dictation, transcript, template) -> NoteRequest:
    """The production request for ``dictation``'s confirmed ``transcript`` (a TranscriptVersion of kind doctor) under
    ``template``: the other templates its practice's category is offered (D562) and lane N's answer schema for them.
    Only the transcript's segments and the practice's category are read from the rows; nothing typed is."""
    from dictation import library
    from dictation.note import schema as note_schema

    from dictation import access  # each held specialty's own note types, then the general set (DESIGN 9.3 (b))
    others = library.other_templates(template, access.specialties(dictation.workspace))
    answer_schema = note_schema.answer_schema(template, tuple(other.id for other in others))
    return build(template, others, transcript.segments, answer_schema)


def text_form(request: NoteRequest) -> NoteRequest:
    """D734: ``request`` (build's: its answer schema sent as output_config's json_schema format) in its TEXT FORM - the
    request the stage's automatic write again of an EMPTY answer sends. Exactly two things change: output_config loses
    its format (its effort kept), and the system text gains, after a blank line, TEXT_FORM_LEAD, a line feed and that
    same schema as compact JSON (ensure_ascii False, separators ',' and ':', its keys in the stored request's order) -
    the lab's V6, byte for byte. Every other key is a copy of ``request``'s, which is left as it was, and so is every
    other field; the sha256 is recomputed as build computes it (of the canonical JSON, the params kept as that JSON
    reads back). Pure. RequestRefused when ``request`` holds no json_schema format, a text form included: the schema is
    never written into the system text twice."""
    params = copy.deepcopy(request.params)
    config = params.get('output_config')
    answer_format = config.get('format') if isinstance(config, dict) else None
    if not (isinstance(answer_format, dict) and answer_format.get('type') == 'json_schema'
            and isinstance(answer_format.get('schema'), dict) and isinstance(params.get('system'), str)):
        raise RequestRefused('the request holds no answer schema to write into its system text')
    params['output_config'] = {key: value for key, value in config.items() if key != 'format'}
    params['system'] = (params['system'] + '\n\n' + TEXT_FORM_LEAD + '\n'
                        + json.dumps(answer_format['schema'], ensure_ascii=False, separators=(',', ':')))
    body = canonical(params)
    return replace(request, params=json.loads(body), sha256=hashlib.sha256(body).hexdigest())


def text_form_answer(text: Optional[str]) -> Optional[str]:
    """D734: the answer text of a TEXT FORM request (text_form) - its final message's one text block (answer_text) - as
    the strict reader is given it: with ONE surrounding code fence stripped (TEXT_FORM_FENCE: the whole text one fence,
    ```json or ```, with nothing outside it but JSON white space), or as it is. Nothing else is taken away or looked
    for: what is left is read whole by dictation.note.schema.read_answer, so a second fence, a word before or after
    the object or its fence, and a truncated object are the unreadable answer (N1) they always were. None stays
    None. Never used for the first send, whose answer is read as it comes (the json_schema format sends no fence)."""
    if not isinstance(text, str):
        return text
    fence = TEXT_FORM_FENCE.fullmatch(text)
    return fence.group('inside') if fence else text


def count_params(request: NoteRequest) -> dict:
    """The token count's keyword arguments: the request's model, system, messages and output_config."""
    return {key: request.params[key] for key in COUNT_KEYS}


def forbidden_keys_in(value) -> list:
    """Every FORBIDDEN_KEYS name found as an object key anywhere in ``value`` (the answer schema's own properties
    included, which is why a schema must not name one)."""
    found = []
    if isinstance(value, dict):
        for key, item in value.items():
            if key in FORBIDDEN_KEYS:
                found.append(key)
            found += forbidden_keys_in(item)
    elif isinstance(value, list):
        for item in value:
            found += forbidden_keys_in(item)
    return found


def live_gate_problem(dictation, requested_by) -> str:
    """Why a LIVE note send for ``dictation`` may not go, or '' (V1-D-23; the coder's _live_gate, studio/jobs.py,
    copied): the installation synthetic-only (settings.SYNTHETIC_ONLY, read now), the owner's recorded go named
    (NOTE_AUTHORIZATION_REF), the dictation attested synthetic by its own doctor, the request his, and he still a
    person who may dictate in the practice (dictation.access.may_dictate). Replay and the fake call nothing and need
    no gate."""
    from dictation import access
    from studio.models import Membership

    if not settings.SYNTHETIC_ONLY:
        return NOT_SYNTHETIC_ONLY
    if not settings.NOTE_AUTHORIZATION_REF:
        return NOT_AUTHORIZED
    if dictation.attested_at is None or dictation.attested_by_id is None \
            or dictation.attested_by_id != dictation.author_id:
        return NOT_ATTESTED
    if requested_by is None or dictation.author_id is None or requested_by.pk != dictation.author_id:
        return NOT_THE_AUTHOR
    membership = Membership.objects.filter(user_id=dictation.author_id, workspace_id=dictation.workspace_id,
                                           active=True).select_related('user').first()
    if not access.may_dictate(membership):
        return NOT_ALLOWED
    return ''


def worst_case_usd(counted: int) -> Decimal:
    """The most one note send can cost (SPEC 3.6): the coder's formula (studio.fable.pricing.worst_case_usd), one
    attempt (no fallbacks), the input as the free token count counted it, at NOTE_MAX_TOKENS. ValueError with no
    count: then nothing is sent."""
    return pricing.worst_case_usd(counted, NOTE_MAX_TOKENS, attempts=1)


def usd_units(amount: Decimal) -> int:
    """``amount`` US dollars in whole units of $0.00000001, rounded up (DS-D-43)."""
    return int((Decimal(amount) * UNITS_PER_USD).to_integral_value(rounding=ROUND_CEILING))


def _not_sent(error: str):
    from studio.fable import client as fable_client

    return fable_client.Outcome(state=fable_client.NOT_SENT_STATE, sent=False, failure_kind=UNAVAILABLE, error=error)


# What an errored stream that produced nothing reported: no message_start arrived, so no token was counted or written
# (FAIL3-R2-1 of round 2: such a run had no usage and counted at its whole worst case, $1.336 at 32,000 tokens)
NOTHING_STREAMED = {'input_tokens': 0, 'output_tokens': 0}


def _reported_usage(stream) -> dict:
    """The usage an errored stream reported before its error event, as the API reports usage: NOTHING_STREAMED when no
    message_start arrived; the message snapshot's (message_start's input count) when nothing was written yet; {} - not
    known, so the run counts at its worst case, as an unpriced run does - once any content was streamed (a text delta
    moves no usage count, so the output written so far is not reported) or when the snapshot's usage cannot be read."""
    try:
        snapshot = stream.current_message_snapshot
    except AssertionError:  # the SDK asserts a snapshot: none means no message_start arrived
        snapshot = None
    if snapshot is None:
        return dict(NOTHING_STREAMED)
    if getattr(snapshot, 'content', None):  # the writer had begun: what it wrote is not counted anywhere
        return {}
    try:
        usage = snapshot.usage.model_dump(mode='json', exclude_none=True)
    except Exception:  # noqa: BLE001 - an unreadable usage is priced as none: the worst case stands
        return {}
    return usage if isinstance(usage, dict) else {}


def _close(sdk):
    closing = getattr(sdk, 'close', None)
    if callable(closing):
        try:
            closing()
        except Exception:  # noqa: BLE001 - what was asked is already in hand
            log.warning('the SDK client of a note request could not be closed')


class LiveNoteWriter:
    """The live API, through the non-beta namespace. ``sdk``: the SDK client class (tests pass a fake, or the real one
    over an in-memory transport); the client is the coder's own LiveCoder.client(): the key read now from the coder's
    credentials file, max_retries=0, the coder's timeouts."""
    mode, endpoint = LIVE, ENDPOINT

    def __init__(self, *, credentials_file: Optional[str] = None, read_timeout: Optional[float] = None,
                 sdk: Optional[Callable[..., Any]] = None):
        self.credentials_file = credentials_file
        self.read_timeout = read_timeout
        self.sdk = sdk

    def client(self):
        from studio.fable import client as fable_client

        return fable_client.LiveCoder(credentials_file=self.credentials_file, read_timeout=self.read_timeout,
                                      sdk=self.sdk).client()

    def count_input_tokens(self, request: NoteRequest) -> Optional[int]:
        """The request's input tokens by the API's free token count (POST /v1/messages/count_tokens, non-beta), or
        None when it cannot be had (the credentials refused, any error, an answer that is not a whole positive number):
        then nothing is sent. Never raises; logs only the error's type."""
        import anthropic

        from studio.fable import client as fable_client

        try:
            sdk = self.client()
        except Exception as exc:  # noqa: BLE001 - the credentials refused or the client not made: nothing is sent
            log.warning('the token count of a note request was not made (%s); nothing is sent', type(exc).__name__)
            return None
        try:
            counted = sdk.messages.count_tokens(
                **count_params(request),
                timeout=anthropic.Timeout(connect=fable_client.CONNECT_SECONDS, read=fable_client.COUNT_READ_SECONDS,
                                          write=fable_client.WRITE_SECONDS, pool=fable_client.POOL_SECONDS))
        except Exception as exc:  # noqa: BLE001 - a count that failed bills nothing; the send is not made
            log.warning('the token count of a note request failed (%s); nothing is sent', type(exc).__name__)
            return None
        finally:
            _close(sdk)
        tokens = getattr(counted, 'input_tokens', None)
        if type(tokens) is int and tokens > 0:
            return tokens
        log.warning('the token count of a note request answered no whole number of tokens; nothing is sent')
        return None

    def send(self, request: NoteRequest):
        """One streamed send of ``request``; its outcome (studio.fable.client.Outcome, read by the coder's own
        message_outcome, status_outcome and unknown_outcome)."""
        import anthropic

        from studio.fable import client as fable_client

        try:
            sdk = self.client()
        except fable_client.fable_credentials.CredentialsError as exc:
            return _not_sent(str(exc))
        except Exception as exc:  # noqa: BLE001 - nothing was sent; the type alone is recorded
            return _not_sent(f'The SDK client could not be made ({type(exc).__name__}); nothing was sent.')
        started, request_id, stream = time.monotonic(), '', None

        def latency():
            return round((time.monotonic() - started) * 1000, 1)
        try:
            with sdk.messages.stream(**request.params) as stream:
                request_id = getattr(stream, 'request_id', '') or ''
                message = stream.get_final_message()
            data = message.model_dump(mode='json')
        except anthropic.APIStatusError as exc:
            outcome = fable_client.status_outcome(exc, latency_ms=latency(), request_id=request_id)
            if stream is None:  # an HTTP error status: the stream never opened (held_units: an answered 4xx/5xx)
                return outcome
            # FAIL3-R2-1: an error event inside the stream, whose status is the stream's (200) - an overload arrives so.
            # Its record carries what the stream reported before it, so the run counts at that cost: nothing when it
            # produced nothing, never its whole worst case for a send the vendor answered with an error
            return replace(outcome, usage=_reported_usage(stream))
        except anthropic.APIConnectionError as exc:  # a timeout included
            return fable_client.unknown_outcome(exc, latency_ms=latency(), request_id=request_id)
        except Exception as exc:  # noqa: BLE001 - the request had started: it may have reached the vendor
            log.warning('a note request ended with %s; its outcome is unknown', type(exc).__name__)
            return fable_client.unknown_outcome(exc, latency_ms=latency(), request_id=request_id)
        finally:
            _close(sdk)
        if not isinstance(data, dict):
            return fable_client.unknown_outcome(TypeError('the final message is not an object'), latency_ms=latency(),
                                                request_id=request_id)
        return fable_client.message_outcome(data, sent=True, latency_ms=latency(), request_id=request_id)


class ReplayNoteWriter:
    """Recorded final messages, keyed by the request's sha256 (``<directory>/<sha256>.json``); calls nothing, sends
    nothing and bills nothing. dictation.note.replay_answers stores hand-written ones for the walk and the free test
    instance (D-DB-26)."""
    mode, endpoint = REPLAY, ''

    def __init__(self, directory: str):
        self.directory = directory

    def send(self, request: NoteRequest):
        from studio.fable import client as fable_client

        if not self.directory:
            return _not_sent('No note replay directory is configured; nothing was sent.')
        try:
            message = json.loads((Path(self.directory) / f'{request.sha256}.json').read_bytes())
        except FileNotFoundError:
            return _not_sent('No recorded answer exists for this note request; nothing was sent.')
        except (OSError, ValueError):
            return _not_sent('The recorded answer for this note request could not be read; nothing was sent.')
        if not isinstance(message, dict):
            return _not_sent('The recorded answer for this note request is not a message; nothing was sent.')
        return fable_client.message_outcome(message, sent=False)


def writer(mode: Optional[str] = None):
    """The note writer of ``mode`` (settings.NOTE_MODE, read now, by default), or None when notes are disabled."""
    mode = mode or settings.NOTE_MODE
    if mode == LIVE:
        return LiveNoteWriter()
    if mode == REPLAY:
        return ReplayNoteWriter(settings.NOTE_REPLAY_DIR)
    return None


def answer_text(message) -> Optional[str]:
    """The text of the final message's one text block (the structured answer), or None when it holds none or more
    than one (thinking blocks, which hold no text with display at its default, are passed over)."""
    if not isinstance(message, dict) or not isinstance(message.get('content'), list):
        return None
    texts = [block.get('text') for block in message['content'] if isinstance(block, dict)
             and block.get('type') == 'text']
    if len(texts) != 1 or not isinstance(texts[0], str):
        return None
    return texts[0]
