"""The live speech transport (DS-18; SPEC 3.4 "HTTP"; D2 7.5; lane W). WORKER ONLY: the web never imports this module
(tests/test_web_process.py holds it: `dictation.speech.transport` and `dictation.worker` are among the probe's markers,
and httpx2 among the libraries the web must not load). The worker loads it at its start (dictation.worker imports it,
and studio/management/commands/run_worker.py imports dictation.worker), so a release that cannot load it stops there,
never at a dictation.

- One host, `https://api.elevenlabs.io`, and two paths: `POST /v1/speech-to-text` and
  `DELETE /v1/speech-to-text/transcripts/<one quoted id>`. Every request is checked against them before anything opens:
  another method, host, scheme, port, path, query or fragment sends nothing, and neither does a recording whose address
  is not the one in force (elevenlabs.create_url: Zero Retention Mode for real patients). This is the egress bound on a
  host with no network control (the web and the worker share a plain bridge).
- httpx2 directly (already pinned as the Anthropic SDK's transport: no vendor SDK, no new pin): no retries
  (HTTPTransport(retries=0)), no redirects (a 3xx is an answer, and an unknown outcome), the proxy environment ignored
  (trust_env off), TLS verified. Timeouts: connect 20 s, write 120 s, read SPEECH_READ_TIMEOUT_SECONDS (300) for a
  transcription and 60 s for a delete, pool 20 s. The body is asked for uncompressed and read up to 8 MiB; a longer one
  is not kept (TOO_LARGE: dictation.speech.elevenlabs reads it as unreadable, at its worst case).
- The key (dictation.speech.credentials) is read at send time from settings.SPEECH_CREDENTIALS_FILE and put in the one
  header `xi-api-key`; nothing else about the key, the patient, the doctor or the practice is sent. Nothing logged, kept
  or raised from here holds the key: an error names its exception's type and fixed words, never the exception's text.
- How a send ends: an answer (its status and body); `not_sent` when nothing can have left this process (the key
  refused, a connection never made, no pool slot); `timeout`, `lost` or `raised` when the request had begun and no
  whole answer was read - each an unknown outcome, never sent again.
"""
from __future__ import annotations

import logging
import time
from urllib.parse import quote, urlsplit

import httpx2
from django.conf import settings

from . import contract, credentials, elevenlabs

log = logging.getLogger(__name__)

HOST = elevenlabs.HOST
HOSTNAME = 'api.elevenlabs.io'
DELETE_PATH = elevenlabs.DELETE_PATH
MAX_ANSWER_BYTES = 8 * 1024 * 1024
CONNECT_SECONDS, WRITE_SECONDS, POOL_SECONDS = 20, 120, 20
DELETE_READ_SECONDS = 60
KEY_HEADER = 'xi-api-key'
REQUEST_ID_HEADERS = ('request-id', 'x-request-id')
# errors raised before any byte of the request can have left this process
NOT_SENT_ERRORS = (httpx2.ConnectError, httpx2.ConnectTimeout, httpx2.PoolTimeout, httpx2.UnsupportedProtocol,
                   httpx2.InvalidURL, httpx2.ProxyError)


class TransportRefused(Exception):
    """A request outside the one host and two paths: nothing was opened or sent."""


def checked_url(request: contract.Request) -> str:
    """``request``'s URL when it is exactly the create URL in force (POST) or one delete URL (DELETE); TransportRefused
    else."""
    url = request.url if isinstance(request.url, str) else ''
    if request.method == 'POST' and url == elevenlabs.create_url():
        return url
    parts = urlsplit(url)
    if (parts.scheme != 'https' or parts.netloc != HOSTNAME or parts.query or parts.fragment
            or url != f'https://{HOSTNAME}{parts.path}'):
        raise TransportRefused('A speech request names another host or form; nothing was sent.')
    if request.method == 'DELETE' and parts.path.startswith(DELETE_PATH):
        ident = request.stored.get('transcription_id') if isinstance(request.stored, dict) else None
        if (isinstance(ident, str) and ident and '/' not in parts.path[len(DELETE_PATH):]
                and parts.path == DELETE_PATH + quote(ident, safe='')):
            return url
    raise TransportRefused('A speech request names another path or method; nothing was sent.')


def client(read_seconds: float, *, transport=None) -> httpx2.Client:
    """The one client shape: no retries, no redirects, no proxy from the environment, TLS verified, the timeouts above.
    ``transport``: a test's httpx2 transport (MockTransport); the real one is HTTPTransport(retries=0)."""
    return httpx2.Client(
        transport=transport or httpx2.HTTPTransport(retries=0, trust_env=False, verify=True),
        trust_env=False, follow_redirects=False, verify=True,
        timeout=httpx2.Timeout(connect=CONNECT_SECONDS, read=read_seconds, write=WRITE_SECONDS, pool=POOL_SECONDS))


class LiveTransport:
    """The live send (see the module). ``credentials_file``, ``read_timeout`` and ``http_transport`` are a test's."""
    mode = 'live'
    calls_vendor = True
    bills = True
    can_delete = True

    def __init__(self, *, credentials_file: str | None = None, read_timeout: float | None = None, http_transport=None):
        self.credentials_file = credentials_file
        self.read_timeout = read_timeout
        self.http_transport = http_transport

    def _key(self) -> str:
        path = self.credentials_file if self.credentials_file is not None else settings.SPEECH_CREDENTIALS_FILE
        return credentials.load(path)

    def send(self, request: contract.Request) -> contract.Answer:
        read = self.read_timeout if self.read_timeout is not None else settings.SPEECH_READ_TIMEOUT_SECONDS
        return self._exchange(request, read_seconds=read)

    def delete(self, request: contract.Request) -> contract.Answer:
        return self._exchange(request, read_seconds=DELETE_READ_SECONDS)

    def _exchange(self, request: contract.Request, *, read_seconds: float) -> contract.Answer:
        try:
            url = checked_url(request)
        except TransportRefused as exc:
            return contract.Answer(sent=False, failure=contract.NOT_SENT, error=str(exc))
        try:
            key = self._key()
        except credentials.CredentialsError as exc:
            return contract.Answer(sent=False, failure=contract.NOT_SENT, error=str(exc))
        headers = {KEY_HEADER: key, 'accept': 'application/json', 'accept-encoding': 'identity'}
        arguments = {'headers': headers}
        if request.method == 'POST':
            arguments['data'] = dict(request.fields)
            arguments['files'] = [(request.file_field, (request.file_name, bytes(request.data), request.media_type))]
        started = time.monotonic()
        status, body, request_id, complete = None, b'', '', False

        def latency():
            return round((time.monotonic() - started) * 1000, 1)
        try:
            with client(read_seconds, transport=self.http_transport) as http:
                with http.stream(request.method, url, **arguments) as response:
                    status = response.status_code
                    request_id = next((response.headers[name] for name in REQUEST_ID_HEADERS
                                       if name in response.headers), '')
                    chunks, size = [], 0
                    for chunk in response.iter_bytes():
                        size += len(chunk)
                        if size > MAX_ANSWER_BYTES:
                            return contract.Answer(status=status, request_id=request_id[:120], latency_ms=latency(),
                                                   failure=contract.TOO_LARGE,
                                                   error='The answer was over 8 MiB and was not kept.')
                        chunks.append(chunk)
                    body, complete = b''.join(chunks), True
        except NOT_SENT_ERRORS as exc:
            if status is None:
                return contract.Answer(sent=False, failure=contract.NOT_SENT, latency_ms=latency(),
                                       error=f'{type(exc).__name__}: no connection was made; nothing was sent.')
            failure = contract.LOST
            reason = type(exc).__name__
        except httpx2.TimeoutException as exc:
            failure, reason = contract.TIMEOUT, type(exc).__name__
        except httpx2.TransportError as exc:
            failure, reason = contract.LOST, type(exc).__name__
        except Exception as exc:  # noqa: BLE001 - the request had begun: it may have reached the vendor
            failure, reason = contract.RAISED, type(exc).__name__
        else:
            return contract.Answer(status=status, body=body, request_id=(request_id or '')[:120], latency_ms=latency())
        if complete and status is not None:
            # the whole answer was read before the error (closing the connection, say): it is the answer
            return contract.Answer(status=status, body=body, request_id=(request_id or '')[:120], latency_ms=latency())
        log.warning('a speech request ended with %s after it began; its outcome is unknown', reason)
        return contract.Answer(sent=True, failure=failure, latency_ms=latency(),
                               error=f'{reason}: the request may have reached the vendor; its outcome is not known.')
