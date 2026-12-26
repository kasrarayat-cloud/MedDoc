"""The fake speech service (DS-17; SPEC 2.7; D2 6; lane W). It replaces ONLY the transport: the real request builder
runs, and the real parser (dictation.speech.elevenlabs) reads the fake's answer, written in ElevenLabs' own JSON shape
(a fake that returned finished objects would leave the parser untested). It imports no HTTP library
(tests/test_dictation_fake.py reads this file with ast), calls nothing and bills nothing; the length cap still applies,
because the worker measures the WAV before any transport sees it.

- FakeTransport(behaviour, script=..., before_send=...): every create request it is handed is recorded in `sent`, and
  every delete in `deletes`; `before_send(request)` is called at the moment of sending, after the run is marked sending
  and its `dictation.speech_sending` row is written, so a test can prove "reserved before any network traffic" instead
  of assuming it. Each behaviour of BEHAVIOURS answers as the vendor would (or fails as a send would):
  ok, busy (an identified 429), each hold (401, 402, 403, 404, a quota 429), an unknown 429, refused audio (400, 422),
  a timeout, a lost connection and an exception after the send began, 502, 504, 500, another 5xx, 503, a 202, a
  redirect, bad JSON, shape drift (the id lost), drift that keeps the id, times out of range, a longer vendor duration,
  empty, an event tag, a masked word, an answer over the size read, and nothing sent.
- Scripts: synthetic text and its words with times (`tests/fixtures/speech/scripts/*.json`, written for the fake, never
  from the paid tests' scripts); script_from_text makes one from plain text by fixed rules (no clock, no random number),
  script_of_lines a visit's, who says each word beside it. The answer names the speakers only where the request asked
  for them (`diarize`), as the vendor's does; one person's script has one.
- `transcription_id`: 'fake' and the first 16 hex characters of the request's sha256 (20 characters, as D-DB-21's
  synthetic ids), unless a test names one.
- SPEECH_MODE=fake with SPEECH_FAKE_SCRIPT=<name> (the test stack, the walk, the free test instance: never an install,
  which allows disabled or live only) gives every dictation that script; its duration echoes ours.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field, replace
from pathlib import Path

from . import audio, contract

BEHAVIOURS = (
    'ok', 'busy', 'hold_auth', 'hold_payment', 'hold_permission', 'hold_refused', 'hold_quota_429', 'hold_unknown_429',
    'refused_audio', 'refused_422', 'timeout_after_send', 'lost_after_send', 'raised_after_send', 'gateway_502',
    'gateway_504', 'server_500', 'server_501', 'unavailable_503', 'accepted_202', 'redirect_302', 'bad_json',
    'shape_drift', 'drift_keeps_id', 'times_out_of_range', 'duration_longer', 'empty', 'event_tag', 'masked',
    'too_large', 'not_sent',
)
DEFAULT_SCRIPT = 'colonoscopy_short'
SCRIPT_NAME = re.compile(r'[a-z0-9][a-z0-9_-]{0,63}')
LANGUAGE = 'eng'
LATENCY_MS = 12.0


def scripts_dir() -> Path:
    from django.conf import settings
    return Path(settings.BASE_DIR) / 'tests' / 'fixtures' / 'speech' / 'scripts'


@dataclass(frozen=True)
class Script:
    """Synthetic text and its words: ((text, start_ms, end_ms, logprob), ...), the text the words joined by one space;
    ``voices``: who says each word, a number from 0 or None where nobody could tell, () for one person's words."""
    name: str
    text: str
    words: tuple = field(default_factory=tuple)
    voices: tuple = ()


def script_from_text(text: str, *, name: str = 'inline', start_ms: int = 300, ms_per_char: int = 55,
                     min_ms: int = 150, gap_ms: int = 120, logprob: float = -0.05) -> Script:
    """A script from plain ``text`` by fixed rules: words split at single spaces, each lasting max(min_ms, ms_per_char
    x its characters), gap_ms apart, every logprob ``logprob``."""
    words, at = [], start_ms
    for piece in text.split(' '):
        if not piece:
            continue
        length = max(min_ms, ms_per_char * len(piece))
        words.append((piece, at, at + length, logprob))
        at += length + gap_ms
    return Script(name=name, text=' '.join(word[0] for word in words), words=tuple(words))


def script_of_lines(lines, *, name: str = 'inline', **timing) -> Script:
    """A visit's script: ``lines`` of (who says it, a number from 0 or None; what they say, its words one space apart),
    timed by script_from_text's rules."""
    made = script_from_text(' '.join(said for _, said in lines), name=name, **timing)
    return replace(made, voices=tuple(who for who, said in lines for _ in said.split(' ')))


def load_script(name: str) -> Script:
    """The script ``name`` (a file under scripts_dir(), by name only: no path is taken from a setting); ValueError for
    a name of another shape or a file that is not a script."""
    if not isinstance(name, str) or not SCRIPT_NAME.fullmatch(name):
        raise ValueError('A fake script is named by a lowercase name, not a path.')
    data = json.loads((scripts_dir() / f'{name}.json').read_text(encoding='utf-8'))
    if isinstance(data, dict) and isinstance(data.get('lines'), list):
        return script_of_lines(data['lines'], name=name)
    if not isinstance(data, dict) or not isinstance(data.get('text'), str):
        raise ValueError('A fake script is an object with a text.')
    if 'words' not in data:
        return script_from_text(data['text'], name=name)
    words = []
    for item in data['words']:
        words.append((str(item['text']), int(item['start_ms']), int(item['end_ms']), float(item.get('logprob', -0.05))))
    return Script(name=name, text=data['text'], words=tuple(words))


def vendor_body(script: Script, *, duration_ms: int, transcription_id: str, events=(), language: str = LANGUAGE,
                voices: bool = False) -> dict:
    """The vendor's 200 answer for ``script``: `text`, `words[]` (word items with spacing items between them, times in
    seconds, logprobs), `language_code`, `transcription_id`, `audio_duration_secs` (our duration). ``events``: audio-
    event items to add, as (text, start_ms, end_ms) after the last word. ``voices``: every item also names its speaker
    (`speaker_id`), a spacing the one before it, an event nobody."""
    who = script.voices or (0,) * len(script.words)

    def by(number):
        return {'speaker_id': None if number is None else f'speaker_{number}'} if voices else {}

    items, previous_end = [], None
    for index, (text, start_ms, end_ms, logprob) in enumerate(script.words):
        if index:
            items.append({'text': ' ', 'type': 'spacing', 'start': previous_end / 1000, 'end': start_ms / 1000,
                          'logprob': 0.0, **by(who[index - 1])})
        items.append({'text': text, 'type': 'word', 'start': start_ms / 1000, 'end': end_ms / 1000,
                      'logprob': logprob, **by(who[index])})
        previous_end = end_ms
    text = script.text
    for event_text, start_ms, end_ms in events:
        items.append({'text': ' ', 'type': 'spacing', 'start': (previous_end or 0) / 1000, 'end': start_ms / 1000,
                      'logprob': 0.0, **by(None)})
        items.append({'text': event_text, 'type': 'audio_event', 'start': start_ms / 1000, 'end': end_ms / 1000,
                      'logprob': -0.2, **by(None)})
        text += ' ' + event_text
        previous_end = end_ms
    return {'language_code': language, 'language_probability': 0.99, 'text': text, 'words': items,
            'transcription_id': transcription_id, 'audio_duration_secs': duration_ms / 1000}


def error_body(code: str, kind: str = '') -> dict:
    """The vendor's error shape: `detail: {type, code, message, request_id}`, synthetic words."""
    return {'detail': {'type': kind or code, 'code': code, 'message': 'Synthetic fake error.',
                       'request_id': 'fake-request'}}


def _bytes(value) -> bytes:
    return json.dumps(value).encode('utf-8')


class FakeTransport:
    """The fake (see the module). ``bills`` is False, as the spec says (the fake bills nothing); a test that drives the
    money path through the worker may set it."""
    mode = 'fake'
    calls_vendor = False
    can_delete = True

    def __init__(self, behaviour: str = 'ok', *, script: Script | None = None, before_send=None, bills: bool = False,
                 transcription_id: str | None = None, delete_status: int = 200):
        if behaviour not in BEHAVIOURS:
            raise ValueError(f'{behaviour!r} is not a fake behaviour.')
        self.behaviour = behaviour
        self.script = script or script_from_text('Synthetic fake transcript for the parser.', name='inline')
        self.before_send = before_send
        self.bills = bills
        self.transcription_id = transcription_id
        self.delete_status = delete_status
        self.sent = []
        self.deletes = []

    def _duration_ms(self, request) -> int:
        try:
            return audio.read_wav(request.data).duration_ms
        except audio.AudioRefused:
            return 0

    def send(self, request: contract.Request) -> contract.Answer:
        self.sent.append({'method': request.method, 'url': request.url, 'fields': tuple(request.fields),
                          'file_field': request.file_field, 'file_name': request.file_name,
                          'media_type': request.media_type, 'data': bytes(request.data), 'sha256': request.sha256})
        if self.before_send is not None:
            self.before_send(request)
        return self.answer(request)

    def answer(self, request: contract.Request) -> contract.Answer:
        behaviour, duration = self.behaviour, self._duration_ms(request)
        tid = self.transcription_id if self.transcription_id is not None else 'fake' + request.sha256[:16]

        def status(code, value):
            return contract.Answer(status=code, body=_bytes(value) if not isinstance(value, bytes) else value,
                                   request_id='fake-request', latency_ms=LATENCY_MS)

        def ended(failure, sent=True):
            return contract.Answer(sent=sent, failure=failure, latency_ms=LATENCY_MS,
                                   error=f'The fake ended the send: {behaviour}.')
        voices = ('diarize', 'true') in tuple(request.fields)
        ok = vendor_body(self.script, duration_ms=duration, transcription_id=tid, voices=voices)
        if behaviour == 'ok':
            return status(200, ok)
        if behaviour == 'busy':
            return status(429, error_body('rate_limit_exceeded'))
        if behaviour == 'hold_auth':
            return status(401, error_body('invalid_api_key', 'authentication_error'))
        if behaviour == 'hold_payment':
            return status(402, error_body('insufficient_credits', 'payment_required'))
        if behaviour == 'hold_permission':
            return status(403, error_body('model_access_denied', 'authorization_error'))
        if behaviour == 'hold_refused':
            return status(404, error_body('model_not_found'))
        if behaviour == 'hold_quota_429':
            return status(429, error_body('daily_generation_limit_reached'))
        if behaviour == 'hold_unknown_429':
            return status(429, b'{"detail": "Too Many Requests"}')
        if behaviour == 'refused_audio':
            return status(400, error_body('invalid_audio', 'invalid_request'))
        if behaviour == 'refused_422':
            return status(422, error_body('validation_error'))
        if behaviour == 'timeout_after_send':
            return ended(contract.TIMEOUT)
        if behaviour == 'lost_after_send':
            return ended(contract.LOST)
        if behaviour == 'raised_after_send':
            raise RuntimeError('synthetic: the fake transport raised after the send began')
        if behaviour in ('gateway_502', 'gateway_504'):
            return status(502 if behaviour == 'gateway_502' else 504, b'<html>Synthetic gateway error</html>')
        if behaviour == 'server_500':
            return status(500, error_body('internal_error'))
        if behaviour == 'server_501':
            return status(501, error_body('not_implemented'))
        if behaviour == 'unavailable_503':
            return status(503, error_body('service_unavailable'))
        if behaviour == 'accepted_202':
            return status(202, {'message': 'Synthetic accepted.', 'transcription_id': tid})
        if behaviour == 'redirect_302':
            return status(302, b'')
        if behaviour == 'bad_json':
            return status(200, b'{"text": "Synthetic', )
        if behaviour == 'shape_drift':
            drifted = dict(ok)
            drifted.pop('transcription_id')
            drifted['segments'] = drifted.pop('words')
            return status(200, drifted)
        if behaviour == 'drift_keeps_id':
            drifted = dict(ok)
            drifted['segments'] = drifted.pop('words')
            return status(200, drifted)
        if behaviour == 'times_out_of_range':
            moved = dict(ok)
            moved['words'] = [dict(item, start=item['start'] + duration / 1000 + 5, end=item['end'] + duration / 1000 + 5)
                              for item in ok['words']]
            return status(200, moved)
        if behaviour == 'duration_longer':
            return status(200, dict(ok, audio_duration_secs=duration / 1000 + 2.5))
        if behaviour == 'empty':
            return status(200, dict(ok, text='', words=[]))
        if behaviour == 'event_tag':
            end = self.script.words[-1][2] if self.script.words else 0
            return status(200, vendor_body(self.script, duration_ms=duration, transcription_id=tid, voices=voices,
                                           events=(('(synthetic cough)', end + 100, end + 400),)))
        if behaviour == 'masked':
            masked = dict(ok)
            words = [dict(item) for item in ok['words']]
            first = next((item for item in words if item['type'] == 'word'), None)
            if first is not None:
                masked['text'] = masked['text'].replace(first['text'], '****', 1)
                first['text'] = '****'
            masked['words'] = words
            return status(200, masked)
        if behaviour == 'too_large':
            return contract.Answer(status=200, body=b'', request_id='fake-request', latency_ms=LATENCY_MS,
                                   failure=contract.TOO_LARGE, error='The fake answered over the size read.')
        return ended(contract.NOT_SENT, sent=False)

    def delete(self, request: contract.Request) -> contract.Answer:
        self.deletes.append({'method': request.method, 'url': request.url,
                             'transcription_id': request.stored.get('transcription_id')})
        return contract.Answer(status=self.delete_status, body=b'', request_id='fake-request', latency_ms=LATENCY_MS)
