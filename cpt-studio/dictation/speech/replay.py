"""The replay transport (DS-17; SPEC 2.7; D2 6.7; lane W): recorded answers, keyed by the request's sha256, read from
SPEECH_REPLAY_DIR/<request sha256>.json. It calls nothing, bills nothing and imports no HTTP library
(tests/test_dictation_fake.py reads this file with ast). The request's sha256 names the audio by its own sha256, so a
recorded vendor answer replays through the real parser without its audio ever being in the tree (the audio is never
committed; DS-35).

A record is JSON: {"status": <the HTTP status>, "body_base64": <the answer's bytes, base64>, "request_id": <optional>}.
record(directory, request_sha256, status, body) writes one (a test's or a tool's, never the product's). A missing,
unreadable or malformed record sends nothing (`not_sent`): a replay never invents an answer. The vendor-copy delete is
never replayed: a replay holds no copy at the vendor to delete.
"""
from __future__ import annotations

import base64
import binascii
import json
import re
from pathlib import Path

from . import contract

SHA256 = re.compile(r'[0-9a-f]{64}')


def record(directory, request_sha256: str, status: int, body: bytes, *, request_id: str = '') -> Path:
    """Write the record of one answer (see the module) and answer its path."""
    if not SHA256.fullmatch(request_sha256 or ''):
        raise ValueError('A replay record is named by a request sha256.')
    path = Path(directory) / f'{request_sha256}.json'
    path.write_text(json.dumps({'status': int(status), 'body_base64': base64.b64encode(bytes(body)).decode('ascii'),
                                'request_id': request_id}, sort_keys=True), encoding='utf-8')
    return path


class ReplayTransport:
    mode = 'replay'
    calls_vendor = False
    bills = False
    can_delete = False

    def __init__(self, directory: str):
        self.directory = directory
        self.sent = []

    def _not_sent(self, error: str) -> contract.Answer:
        return contract.Answer(sent=False, failure=contract.NOT_SENT, error=error)

    def send(self, request: contract.Request) -> contract.Answer:
        self.sent.append(request.sha256)
        if not self.directory:
            return self._not_sent('No replay directory is configured; nothing was sent.')
        if not SHA256.fullmatch(request.sha256 or ''):
            return self._not_sent('The request has no sha256 to replay by; nothing was sent.')
        path = Path(self.directory) / f'{request.sha256}.json'
        try:
            data = json.loads(path.read_text(encoding='utf-8'))
        except FileNotFoundError:
            return self._not_sent('No recorded answer exists for this request; nothing was sent.')
        except (OSError, UnicodeDecodeError, ValueError):
            return self._not_sent('The recorded answer for this request could not be read; nothing was sent.')
        status = data.get('status') if isinstance(data, dict) else None
        encoded = data.get('body_base64') if isinstance(data, dict) else None
        if isinstance(status, bool) or not isinstance(status, int) or not isinstance(encoded, str):
            return self._not_sent('The recorded answer for this request is not a record; nothing was sent.')
        try:
            body = base64.b64decode(encoded, validate=True)
        except (binascii.Error, ValueError):
            return self._not_sent('The recorded answer for this request could not be read; nothing was sent.')
        request_id = data.get('request_id') if isinstance(data.get('request_id'), str) else ''
        return contract.Answer(status=status, body=body, request_id=request_id[:120], latency_ms=0.0)

    def delete(self, request: contract.Request) -> contract.Answer:
        return self._not_sent('A replay deletes nothing.')
