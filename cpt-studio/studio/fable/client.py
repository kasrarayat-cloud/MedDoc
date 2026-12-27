"""One coding request and its outcome (BUILD-SPEC 4.1), through Anthropic's official SDK (anthropic==2.11.0).

The request streams the final message (``client.beta.messages.stream(...)`` then ``get_final_message()``) from its
purpose's model at max_tokens 96,000 and its purpose's effort, with the server-side fallbacks in their ``default``
form. The SDK client retries nothing (max_retries=0: no paid request is ever sent again automatically) and its timeout
is anthropic.Timeout (the SDK's transport is httpx2; httpx is never imported).

The model of each send (the bench patch, 2026-12-20; the lead's D1194): settings.CODER_MODEL ('claude-fable-5-2' by
default), or its purpose's own (settings.MODEL_READER, MODEL_CHECKER, MODEL_SPECIALTY, MODEL_QUOTE_CHECK, MODEL_ANSWER,
MODEL_DATE) or its round's (MODEL_ANESTHESIA, MODEL_ANSWERED: studio.jobs.round_model), each one of the models the
documentation names as current (studio.fable.catalog, which holds what the
documentation says of each). build_request takes the model its caller names (CODER_MODEL when it names none): its
max_tokens is MAX_TOKENS, or the model's own maximum output when that is lower (none of the four is: 128K each); the
server-side fallbacks ride only on a model that has them (claude-haiku-5-5 has none: its request carries neither the
parameter nor its beta, so one send is one attempt); the token count is asked with the request's own model (count_params
takes it from the request); the run records the request's model (studio.jobs._send). With every setting at its default
each request is release 4.7's, byte for byte (tests/test_request_identity.py). The worker's start refuses a combination
the documentation says a model does not take (check_configuration, run at this module's import: the worker loads it at
its start, studio/management/commands/run_worker.py), never a document.

Prompt caching (settings.PROMPT_CACHE): 'off', the default, sends no cache marker. 'on' marks each send's system text,
the fixed part every request of its purpose begins with ("Prompt caching covers the full prefix: tools, system, and
messages (in that order), up to and including the block designated with cache_control", build-with-claude/
prompt-caching), so a later send of the same purpose, model and effort within the cache's five minutes reads it at the
cache-read rate. The document block carries no marker: the cache is a prefix, and the reader's and the checker's -
every two purposes' - system texts differ before it ("the cache follows the hierarchy: tools -> system -> messages.
Changes at each level invalidate that level and all subsequent levels"), so no other purpose's send could read a cached
document, and writing it costs 1.25 times its input. Caching works with the document blocks these requests send ("the
top-level document content blocks that serve as the source material for citations can be cached", prompt-caching;
pdf-support: "Cache PDFs with prompt caching"); the count takes a cache marker as it is ("you may provide cache_control
blocks in your token counting request", build-with-claude/token-counting).
A coding round of a new code year (studio.reference.code_year) is sent that year's sheet before its role's text, in a
block of its own that carries the marker whatever PROMPT_CACHE says: the reader's and the checker's requests then begin
with the same tens of thousands of characters, so the checker, sent a minute after the reader to the same model at the
same effort, reads them from the cache, and so does the next document of a bulk upload. With PROMPT_CACHE 'on' the
role's block carries its own marker too. No other request is given such a text.

The outcome of one send:
- a final message: ``succeeded``, or ``failed`` with stop reason ``refusal`` (DECLINED: the whole fallback chain
  declined) or ``max_tokens`` (TOO_LONG); a message served by a fallback model (a ``fallback_message`` entry in
  usage.iterations) is recorded as such (``fallback``) and read like any other;
- an HTTP error, or an error event in the stream (any status): ``failed`` with the status and the error type - an
  account refusal sets a hold (HOLD), a rate limit or an overload is BUSY, the API's refusal of the document DOCUMENT;
- a timeout, a lost connection or anything else once the request has started, or a stream that ended before its
  message did: ``unknown`` - it may have reached the vendor and been billed;
- nothing sent (the credentials file refused, no recording): ``not_sent``, UNAVAILABLE.

Modes (settings.CODING_MODE): ``live`` calls the API with the key read from settings.ANTHROPIC_CREDENTIALS_FILE at send
time (never logged, stored or put in a message); ``replay`` reads a recorded final message from
settings.CODING_REPLAY_DIR/<request sha256>.json and calls nothing; ``disabled`` (the default) has no coder.

The spend check's input (BUILD-SPEC 3.2, FIX-SPEC 4): live, a request's input tokens are counted before it is sent by
the API's free token count (``client.beta.messages.count_tokens`` with the same model, system, messages, output_config
and betas; nothing is generated or billed, and the SDK client retries nothing), LiveCoder.count_input_tokens; when the
count fails for any reason it is None and nothing is sent (studio.jobs fails the round busy, for a human retry - or,
release 4.6 (R46-7), holds it, when what the API answered says the ACCOUNT refused the count: the refusal is kept in
LiveCoder.refused_count, its status, type and stable code, which studio.jobs.account_refusal reads, never the API's
prose, with a free control count of a request with no document in it for a 400 a document's own refusal shares). A
request may bill every attempt it makes: the requested model's and, with server-side fallbacks, each fallback's
(Request.attempts; the ``default`` form retries a declined request once, on the model recommended for its refusal
category), and the spend check counts them all.
"""
from __future__ import annotations

import hashlib
import json
import logging
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Optional

import anthropic
from django.conf import settings

from . import BUSY, DECLINED, DOCUMENT, FAILED, HOLD, TOO_LONG, UNAVAILABLE, UNKNOWN
from . import catalog, pricing
from . import credentials as fable_credentials

log = logging.getLogger(__name__)

MODEL = 'claude-fable-5-2'
MAX_TOKENS = 96_000
BETAS = ('server-side-fallback-2026-07-01',)
FALLBACKS = 'default'
BASE_URL = 'https://api.anthropic.com'
ENDPOINT = f'{BASE_URL}/v1/messages'
WORKSPACE_HEADER = 'anthropic-workspace-id'
CONNECT_SECONDS, WRITE_SECONDS, POOL_SECONDS = 20, 120, 20
COUNT_READ_SECONDS = 60  # the token count's own read timeout: it answers with a number, not a stream
COUNT_KEYS = ('model', 'system', 'messages', 'output_config', 'betas')  # what count_tokens takes of a request
LIVE, REPLAY, DISABLED = 'live', 'replay', 'disabled'
CACHE_MARKER = {'type': 'ephemeral'}  # prompt caching's marker, its five-minute lifetime the default (PROMPT_CACHE on)
# The bench patch: each purpose's model and effort settings - (purpose, model setting, effort setting); the date reads
# run at the coder's effort (CODING_EFFORT)
PURPOSE_SETTINGS = (('reader', 'MODEL_READER', 'READER_EFFORT'), ('checker', 'MODEL_CHECKER', 'CHECKER_EFFORT'),
                    ('specialty check', 'MODEL_SPECIALTY', 'SPECIALTY_CHECK_EFFORT'),
                    ('quote check', 'MODEL_QUOTE_CHECK', 'QUOTE_CHECK_EFFORT'),
                    ('document search', 'MODEL_ANSWER', 'ANSWER_EFFORT'), ('date reads', 'MODEL_DATE', 'CODING_EFFORT'),
                    # the two kinds of round that name their own model (studio.jobs.round_model): an anesthesia round's
                    # reader, checker and quote check, and an answered round's reader and checker, each at its effort
                    ('anesthesia reader', 'MODEL_ANESTHESIA', 'READER_EFFORT'),
                    ('anesthesia checker', 'MODEL_ANESTHESIA', 'CHECKER_EFFORT'),
                    ('anesthesia quote check', 'MODEL_ANESTHESIA', 'QUOTE_CHECK_EFFORT'),
                    ('answered reader', 'MODEL_ANSWERED', 'READER_EFFORT'),
                    ('answered checker', 'MODEL_ANSWERED', 'CHECKER_EFFORT'))
SUCCEEDED_STATE, FAILED_STATE, UNKNOWN_STATE, NOT_SENT_STATE = 'succeeded', 'failed', 'unknown', 'not_sent'
FINISHED_STOPS = ('end_turn', 'stop_sequence')
TOO_LONG_STOPS = ('max_tokens', 'model_context_window_exceeded')
# InterpreterHold.reason of an account refusal (3.3): 401, 402, 403 and 404 (whatever the body), the account error
# types under any other status, and a 429 that is not a rate limit (a spend or quota limit).
AUTH, PERMISSION, QUOTA, REFUSED = 'auth', 'permission', 'quota', 'refused'
HOLD_STATUS = {401: AUTH, 402: QUOTA, 403: PERMISSION, 404: REFUSED}
HOLD_TYPE = {'authentication_error': AUTH, 'permission_error': PERMISSION, 'billing_error': QUOTA}
RATE_LIMIT_TYPE, OVERLOADED_TYPE = 'rate_limit_error', 'overloaded_error'
DOCUMENT_TYPES = ('invalid_request_error', 'request_too_large')
# Release 4.6 (R46-7): the documented spend limits - a refusal whose stable code (the error body's
# error.details.error_code) names one, at the status the pinned SDK documents it with, is the account's, not a rate
# limit: a quota hold, read from the code, never from the API's prose. The repair round (the clinical lens's
# R46-LENS-4): every spend-limit code anthropic 2.11.0's error-class table lists (anthropic._error_classes; its test
# reads that table and fails on one not here) - the monthly cap, a contract's spend limit and a linked organization's -
# where release 4.6 read the monthly cap alone and a contract's refusal was "busy"
SPEND_CAP_CODE = 'enforced_spend_limit_reached'
SPEND_LIMIT_CODES = {SPEND_CAP_CODE: 429, 'contract_spend_limit_reached': 429,
                     'linked_organization_spend_limit_reached': 402}  # code -> the status it is documented with
INVALID_REQUEST_TYPE = 'invalid_request_error'
# InterpreterHold.reason of a 400 invalid_request_error - which no status or type tells from a document's own refusal -
# when a free count of a request with no document in it (the control count) is refused so too: the account's,
# whatever its prose says (no credit left, D1062; studio.jobs.account_refusal)
ACCOUNT = 'account'
# the control count (LiveCoder.count_control): a fixed request with no document and no patient text, counted free with
# the coder's model and betas at the effort asked; CONTROL_UNKNOWN when it could not tell (no answer of the API's)
CONTROL_SYSTEM = 'CPT Studio account check.'
CONTROL_TEXT = 'Count this request.'
CONTROL_UNKNOWN = 'unknown'


def canonical(value: Any) -> bytes:
    """The exact bytes a request or an answer is hashed and stored as."""
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')


@dataclass(frozen=True)
class Request:
    params: dict  # the keyword arguments of client.beta.messages.stream, the document's data included
    stored: dict  # the same with the document's base64 replaced (ProviderRun.request_body)
    sha256: str  # of canonical(stored): the request's identity, and its replay key
    attempts: int  # the attempts one send of it may bill: the requested model's and each fallback's (FIX-SPEC 4)


def fallback_attempts(fallbacks) -> int:
    """How many attempts the server-side ``fallbacks`` parameter may add after the requested model's own: the
    ``default`` form retries a declined request once, on the model recommended for its refusal category
    (refusals-and-fallback: "for categories with no recommended fallback, the refusal stands"); a list tries each model
    it names in turn; none adds none. ValueError for anything else, so a new form is counted before it is sent."""
    if fallbacks is None:
        return 0
    if fallbacks == 'default':
        return 1
    if isinstance(fallbacks, (list, tuple)):
        return len(fallbacks)
    raise ValueError(f'{fallbacks!r} is not a fallbacks value the spend check can count')


def fallback_params(model: str) -> dict:
    """The server-side fallbacks' parameters of a request to ``model``: the beta and the ``default`` form for a model
    that has them, none for one that has none (catalog: claude-haiku-5-5)."""
    return {'betas': list(BETAS), 'fallbacks': FALLBACKS} if catalog.current(model).server_fallback else {}


def build_request(*, system: str, document, instruction: str, effort: str, model: Optional[str] = None,
                  cache: Optional[bool] = None, reference: str = '') -> Request:
    """The request for one read of ``document`` (studio.fable.document.Document) by ``model`` (settings.CODER_MODEL
    when None) at ``effort``; its system text carries a cache marker when ``cache`` (settings.PROMPT_CACHE 'on' when
    None). ``reference``: a text that stands before ``system``, in a block of its own that always carries the marker;
    with none, the request is what it was without the argument, byte for byte. ValueError for a model the documentation
    does not name as current, or an effort it does not take."""
    model = settings.CODER_MODEL if model is None else model
    facts = catalog.current(model)
    if effort not in facts.efforts:
        raise ValueError(f'{model} takes no effort {effort!r}')
    marked = settings.PROMPT_CACHE == 'on' if cache is None else bool(cache)
    fallback = fallback_params(model)

    def told():
        if not reference and not marked:
            return system
        role = {'type': 'text', 'text': system, **({'cache_control': dict(CACHE_MARKER)} if marked else {})}
        before = [{'type': 'text', 'text': reference, 'cache_control': dict(CACHE_MARKER)}] if reference else []
        return [*before, role]

    def body(block):
        return {'model': model, 'max_tokens': min(MAX_TOKENS, facts.max_output), 'system': told(),
                'messages': [{'role': 'user', 'content': [block, {'type': 'text', 'text': instruction}]}],
                'output_config': {'effort': effort}, **fallback}
    stored = body(document.stored_block)
    return Request(params=body(document.block), stored=stored, sha256=hashlib.sha256(canonical(stored)).hexdigest(),
                   attempts=1 + fallback_attempts(fallback.get('fallbacks')))


def control_params(effort: str, model: str = MODEL) -> dict:
    """Release 4.6 (R46-7): the control count's keyword arguments - the refused request's model (the bench patch:
    ``model``, the coder's own by default) and its betas, ``effort``, a fixed system text and one fixed user text: no
    document, no patient text, no file name."""
    return {'model': model, 'system': CONTROL_SYSTEM,
            'messages': [{'role': 'user', 'content': [{'type': 'text', 'text': CONTROL_TEXT}]}],
            'output_config': {'effort': effort}, **{key: value for key, value in fallback_params(model).items()
                                                    if key == 'betas'}}


def control_sha256(effort: str, model: str = MODEL) -> str:
    """The control request's identity, as a counted request's is named in its provider.counting row."""
    return hashlib.sha256(canonical(control_params(effort, model))).hexdigest()


def count_params(request: Request) -> dict:
    """The token count's keyword arguments for ``request``: its model, system, messages (the document included),
    output_config and betas - count_tokens takes no max_tokens and no fallbacks."""
    return {key: request.params[key] for key in COUNT_KEYS if key in request.params}


@dataclass(frozen=True)
class Outcome:
    state: str  # succeeded | failed | unknown | not_sent (ProviderRun's)
    sent: bool
    failure_kind: str = ''  # studio.fable's kinds; '' when succeeded
    http_status: Optional[int] = None
    error_type: str = ''  # the API's error type, or the refusal category
    hold: str = ''  # the InterpreterHold reason this outcome sets, or ''
    message: Optional[dict] = None  # the final message as JSON
    response_bytes: bytes = b''  # the final message JSON, or the error body, as stored
    request_id: str = ''
    returned_model: str = ''
    response_id: str = ''
    usage: dict = field(default_factory=dict)
    fallback: bool = False  # served by a fallback model
    stop_reason: str = ''
    latency_ms: Optional[float] = None
    error: str = ''  # for the operator; never a credential


def message_outcome(message: dict, *, sent: bool, latency_ms: Optional[float] = None, request_id: str = '') -> Outcome:
    """The outcome of a final message (``sent`` False for a replay, which called nothing)."""
    usage = message.get('usage') if isinstance(message.get('usage'), dict) else {}
    iterations = usage.get('iterations') if isinstance(usage.get('iterations'), list) else []
    fallback = any(isinstance(item, dict) and item.get('type') == 'fallback_message' for item in iterations)
    stop = message.get('stop_reason')
    common = dict(sent=sent, http_status=200 if sent else None, message=message, response_bytes=canonical(message),
                  request_id=(request_id or '')[:120], returned_model=str(message.get('model') or '')[:100],
                  response_id=str(message.get('id') or '')[:140], usage=usage, fallback=fallback,
                  stop_reason=stop if isinstance(stop, str) else '', latency_ms=latency_ms)
    if stop in FINISHED_STOPS:
        return Outcome(state=SUCCEEDED_STATE, **common)
    if stop == 'refusal':
        details = message.get('stop_details') if isinstance(message.get('stop_details'), dict) else {}
        category = details.get('category') if isinstance(details.get('category'), str) else ''
        return Outcome(state=FAILED_STATE, failure_kind=DECLINED, error_type=category,
                       error=f'The answer was declined (stop reason refusal{", " + category if category else ""}).',
                       **common)
    if stop in TOO_LONG_STOPS:
        return Outcome(state=FAILED_STATE, failure_kind=TOO_LONG,
                       error=f'The answer stopped at its output limit (stop reason {stop}).', **common)
    if stop is None and sent:
        return Outcome(state=UNKNOWN_STATE, failure_kind=UNKNOWN,
                       error='The stream ended before the message did; what the vendor billed is not known.', **common)
    return Outcome(state=FAILED_STATE, failure_kind=FAILED,
                   error=f'The answer ended with stop reason {stop!r}, which the coding step does not read.', **common)


def error_code(body) -> str:
    """Release 4.6 (R46-7): the API's stable code of an error - its body's error.details.error_code, when that is a
    string - or ''. A code, never the API's prose, which is read by nobody but the operator."""
    error = body.get('error') if isinstance(body, dict) else None
    details = error.get('details') if isinstance(error, dict) else None
    code = details.get('error_code') if isinstance(details, dict) else None
    return code if isinstance(code, str) else ''


def hold_reason(status: Optional[int], error_type: str, error_code: str = '') -> str:
    """The hold an error sets (3.3), or ''. Release 4.6 (R46-7): first, a documented spend limit - a stable code
    (``error_code``) of SPEND_LIMIT_CODES, at the status it is documented with - is a quota hold; then the rules as
    before."""
    if error_code and SPEND_LIMIT_CODES.get(error_code) == status:
        return QUOTA
    if status in HOLD_STATUS:
        return HOLD_STATUS[status]
    if error_type in HOLD_TYPE:
        return HOLD_TYPE[error_type]
    if status == 429 and error_type != RATE_LIMIT_TYPE:
        return QUOTA
    return ''


def count_hold_reason(status: Optional[int], error_type: str, error_code: str = '') -> str:
    """Release 4.6 (R46-7): the hold a refused token count sets - the count's own or the control count's
    (studio.jobs.account_refusal) - on positive evidence of the account alone: hold_reason's, except that a 429 with no
    error type and no spend-limit code of its status (a body that is not the API's error: an edge's rate-limit page -
    the clinical lens's R46-LENS-5) is no evidence, so its round stays busy, as every failed count's was in release
    4.5. A send keeps hold_reason's reading of such a 429 (release 4.5's; Dictation's note writer shares it)."""
    if status == 429 and not error_type and SPEND_LIMIT_CODES.get(error_code) != status:
        return ''
    return hold_reason(status, error_type, error_code)


def status_outcome(exc: anthropic.APIStatusError, *, latency_ms: Optional[float] = None,
                   request_id: str = '', spend_cap: bool = False) -> Outcome:
    """The outcome of an HTTP error, or of an error event inside the stream (its status is then the stream's).
    ``spend_cap`` (release 4.6, R46-7): read the documented spend limits' codes too (hold_reason) - the coder's own sends
    do (LiveCoder.send); Dictation's note writer, which shares this reading, keeps release 4.5's, for Dictation is not
    in this release."""
    status = exc.status_code
    error_type = exc.type if isinstance(exc.type, str) else ''
    hold = hold_reason(status, error_type, error_code(exc.body) if spend_cap else '')
    if hold:
        kind = HOLD
    elif error_type in (RATE_LIMIT_TYPE, OVERLOADED_TYPE) or status in (429, 529):
        kind = BUSY
    elif status == 413 or (status == 400 and error_type in DOCUMENT_TYPES):
        kind = DOCUMENT
    else:
        kind = FAILED
    body = exc.body
    data = canonical(body) if isinstance(body, (dict, list)) else (str(body).encode('utf-8') if body else b'')
    return Outcome(state=FAILED_STATE, sent=True, failure_kind=kind, http_status=status, error_type=error_type,
                   hold=hold, response_bytes=data, request_id=(exc.request_id or request_id or '')[:120],
                   latency_ms=latency_ms, error=operator_words(exc))


def operator_words(exc) -> str:
    """An HTTP error as the operator reads it (never a credential; read by no code): its type, its status and the
    API's own message, at most 300 characters of it."""
    status = getattr(exc, 'status_code', None)
    error_type = exc.type if isinstance(getattr(exc, 'type', None), str) else ''
    detail = exc.api_message if isinstance(getattr(exc, 'api_message', None), str) else ''
    return f'{error_type or "error"} (HTTP {status})' + (f': {detail[:300]}' if detail else '')


@dataclass(frozen=True)
class CountRefusal:
    """Release 4.6 (R46-7): a token count the API refused with an HTTP status - its status, error type and stable
    error code, what studio.jobs.account_refusal decides by - and ``detail``, the operator's words of it
    (operator_words), read by no code."""
    http_status: Optional[int]
    error_type: str
    error_code: str
    detail: str


def count_refusal(exc) -> CountRefusal:
    """The CountRefusal of an anthropic.APIStatusError a count raised; never raises (a field it cannot read is
    empty)."""
    status = getattr(exc, 'status_code', None)
    error_type = exc.type if isinstance(getattr(exc, 'type', None), str) else ''
    return CountRefusal(http_status=status if type(status) is int else None, error_type=error_type,
                        error_code=error_code(getattr(exc, 'body', None)), detail=operator_words(exc))


def unknown_outcome(exc: BaseException, *, sent: bool = True, latency_ms: Optional[float] = None,
                    request_id: str = '') -> Outcome:
    """The outcome of a send that ended in ``exc`` after it started: unknown (or, when it could have sent nothing -
    a replay - not sent)."""
    if not sent:
        return _not_sent(f'{type(exc).__name__}: the replay failed; nothing was sent.')
    return Outcome(state=UNKNOWN_STATE, sent=True, failure_kind=UNKNOWN, latency_ms=latency_ms,
                   request_id=(request_id or '')[:120],
                   error=f'{type(exc).__name__}: the request may have reached the vendor; its outcome is not known.')


def _not_sent(error: str) -> Outcome:
    return Outcome(state=NOT_SENT_STATE, sent=False, failure_kind=UNAVAILABLE, error=error)


class LiveCoder:
    """The live API. ``sdk``: the SDK client class (tests pass a fake with its constructor and stream shape).
    ``refused_count`` (release 4.6, R46-7): what the API answered when it refused the last token count - a
    CountRefusal - or None."""
    mode, endpoint = LIVE, ENDPOINT
    refused_count: Optional[CountRefusal] = None

    def __init__(self, *, credentials_file: Optional[str] = None, read_timeout: Optional[float] = None,
                 sdk: Optional[Callable[..., Any]] = None):
        self.credentials_file = credentials_file
        self.read_timeout = read_timeout
        self.sdk = sdk or anthropic.Anthropic

    def client(self):
        """A fresh SDK client for one send, the key read now; CredentialsError when the file is refused."""
        path = self.credentials_file if self.credentials_file is not None else settings.ANTHROPIC_CREDENTIALS_FILE
        found = fable_credentials.load(path)
        read = self.read_timeout if self.read_timeout is not None else settings.CODING_READ_TIMEOUT_SECONDS
        return self.sdk(api_key=found.api_key, base_url=BASE_URL, max_retries=0,
                        timeout=anthropic.Timeout(connect=CONNECT_SECONDS, read=read, write=WRITE_SECONDS,
                                                  pool=POOL_SECONDS),
                        default_headers={WORKSPACE_HEADER: found.workspace_id} if found.workspace_id else None)

    def count_input_tokens(self, request: Request) -> Optional[int]:
        """The input tokens of ``request`` by the API's free token count (POST /v1/messages/count_tokens), or None when
        it cannot be counted - the credentials refused, an error of any kind, an answer that is not a whole positive
        number - in which case nothing is sent (FIX-SPEC 4). Never raises; logs only the error's type. Release 4.6
        (R46-7): a count the API refused with an HTTP status leaves what it answered in ``refused_count`` (a
        CountRefusal), any other end None there - studio.jobs.account_refusal reads it, never this return value, so
        every caller and every fake reads the count as before."""
        self.refused_count = None
        try:
            sdk = self.client()
        except Exception as exc:  # noqa: BLE001 - the credentials file refused or the client not made: nothing is sent
            log.warning('the token count of a coding request was not made (%s); nothing is sent', type(exc).__name__)
            return None
        try:
            counted = sdk.beta.messages.count_tokens(
                **count_params(request),
                timeout=anthropic.Timeout(connect=CONNECT_SECONDS, read=COUNT_READ_SECONDS, write=WRITE_SECONDS,
                                          pool=POOL_SECONDS))
        except anthropic.APIStatusError as exc:  # the API answered, refusing the count: its answer is kept
            self.refused_count = count_refusal(exc)
            log.warning('the token count of a coding request failed (%s); nothing is sent', type(exc).__name__)
            return None
        except Exception as exc:  # noqa: BLE001 - a count that failed bills nothing; the send is not made
            log.warning('the token count of a coding request failed (%s); nothing is sent', type(exc).__name__)
            return None
        finally:
            closing = getattr(sdk, 'close', None)
            if callable(closing):
                try:
                    closing()
                except Exception:  # noqa: BLE001 - the count is already in hand
                    log.warning('the SDK client could not be closed')
        tokens = getattr(counted, 'input_tokens', None)
        if type(tokens) is int and tokens > 0:
            return tokens
        log.warning('the token count of a coding request answered no whole number of tokens; nothing is sent')
        return None

    def count_control(self, effort: str, model: str = MODEL):
        """Release 4.6 (R46-7): the free count of the control request (control_params: no document, no patient text;
        the bench patch: the refused request's ``model``) with the key read now - a CountRefusal when the API refused
        it, None when it counted it (a whole positive number), CONTROL_UNKNOWN when it cannot tell (the credentials
        refused, a timeout, a lost connection, any other end). It answers studio.jobs.account_refusal's question - the
        account, or this request? - as D1062's hand count did, at no cost. Never raises; logs only the error's type."""
        try:
            sdk = self.client()
        except Exception as exc:  # noqa: BLE001 - the credentials file refused or the client not made
            log.warning('the control count was not made (%s)', type(exc).__name__)
            return CONTROL_UNKNOWN
        try:
            counted = sdk.beta.messages.count_tokens(
                **control_params(effort, model),
                timeout=anthropic.Timeout(connect=CONNECT_SECONDS, read=COUNT_READ_SECONDS, write=WRITE_SECONDS,
                                          pool=POOL_SECONDS))
        except anthropic.APIStatusError as exc:  # the API answered, refusing even a request with no document
            log.warning('the control count was refused (%s)', type(exc).__name__)
            return count_refusal(exc)
        except Exception as exc:  # noqa: BLE001 - no answer of the API's: it cannot tell
            log.warning('the control count failed (%s)', type(exc).__name__)
            return CONTROL_UNKNOWN
        finally:
            closing = getattr(sdk, 'close', None)
            if callable(closing):
                try:
                    closing()
                except Exception:  # noqa: BLE001 - the answer is already in hand
                    log.warning('the SDK client could not be closed')
        tokens = getattr(counted, 'input_tokens', None)
        return None if type(tokens) is int and tokens > 0 else CONTROL_UNKNOWN

    def send(self, request: Request) -> Outcome:
        try:
            sdk = self.client()
        except fable_credentials.CredentialsError as exc:
            return _not_sent(str(exc))
        except Exception as exc:  # noqa: BLE001 - nothing was sent; the type alone is recorded
            return _not_sent(f'The SDK client could not be made ({type(exc).__name__}); nothing was sent.')
        started, request_id = time.monotonic(), ''

        def latency():
            return round((time.monotonic() - started) * 1000, 1)
        try:
            with sdk.beta.messages.stream(**request.params) as stream:
                request_id = getattr(stream, 'request_id', '') or ''
                message = stream.get_final_message()
            data = message.model_dump(mode='json')
        except anthropic.APIStatusError as exc:
            return status_outcome(exc, latency_ms=latency(), request_id=request_id, spend_cap=True)
        except anthropic.APIConnectionError as exc:  # a timeout included
            return unknown_outcome(exc, latency_ms=latency(), request_id=request_id)
        except Exception as exc:  # noqa: BLE001 - the request had started: it may have reached the vendor
            log.warning('a coding request ended with %s; its outcome is unknown', type(exc).__name__)
            return unknown_outcome(exc, latency_ms=latency(), request_id=request_id)
        finally:
            closing = getattr(sdk, 'close', None)
            if callable(closing):
                try:
                    closing()
                except Exception:  # noqa: BLE001 - the answer is already in hand
                    log.warning('the SDK client could not be closed')
        if not isinstance(data, dict):
            return unknown_outcome(TypeError('the final message is not an object'), latency_ms=latency(),
                                   request_id=request_id)
        return message_outcome(data, sent=True, latency_ms=latency(), request_id=request_id)


class ReplayCoder:
    """Recorded final messages, keyed by the request's sha256; calls nothing and sends nothing."""
    mode, endpoint = REPLAY, ''

    def __init__(self, directory: str):
        self.directory = directory

    def send(self, request: Request) -> Outcome:
        if not self.directory:
            return _not_sent('No replay directory is configured; nothing was sent.')
        path = Path(self.directory) / f'{request.sha256}.json'
        try:
            message = json.loads(path.read_bytes())
        except FileNotFoundError:
            return _not_sent('No recorded answer exists for this request; nothing was sent.')
        except (OSError, ValueError):
            return _not_sent('The recorded answer for this request could not be read; nothing was sent.')
        if not isinstance(message, dict):
            return _not_sent('The recorded answer for this request is not a message; nothing was sent.')
        return message_outcome(message, sent=False)


def coder(mode: Optional[str] = None):
    """The coder of ``mode`` (settings.CODING_MODE by default), or None when coding is disabled."""
    mode = mode or settings.CODING_MODE
    if mode == LIVE:
        return LiveCoder()
    if mode == REPLAY:
        return ReplayCoder(settings.CODING_REPLAY_DIR)
    return None


def configuration_problems(conf=None) -> list:
    """What the documentation says the configured sends cannot do (the bench patch), as the operator reads it: per
    purpose (PURPOSE_SETTINGS), a model that is not one of the current models, an effort it does not take, no citations
    or PDF document blocks (every coding read sends a PDF document block, most with citations), no adaptive thinking
    when a request omits thinking (every coding request does), a cache minimum unknown when PROMPT_CACHE is 'on', or a
    model - its own or a fallback target's - with no rates to price its worst case (studio.fable.pricing); and
    CODER_MODEL, CODER_MODELS and PROMPT_CACHE themselves. [] when there is none."""
    conf = settings if conf is None else conf
    problems = []
    named = getattr(conf, 'CODER_MODELS', None)
    if not isinstance(named, (tuple, list)) or not named or any(model not in catalog.CURRENT for model in named):
        problems.append(f'CODER_MODELS {named!r} names a model the documentation does not name as current')
    if getattr(conf, 'CODER_MODEL', None) not in catalog.CURRENT:
        problems.append(f'CODER_MODEL {getattr(conf, "CODER_MODEL", None)!r} is not a current model')
    cache = getattr(conf, 'PROMPT_CACHE', None)
    if cache not in ('off', 'on'):
        problems.append(f'PROMPT_CACHE {cache!r} is neither off nor on')
    for purpose, model_setting, effort_setting in PURPOSE_SETTINGS:
        model, effort = getattr(conf, model_setting, None), getattr(conf, effort_setting, None)
        if model not in catalog.CURRENT:
            problems.append(f'{purpose}: {model_setting} {model!r} is not a current model')
            continue
        facts = catalog.FACTS[model]
        if effort not in facts.efforts:
            problems.append(f'{purpose}: {model} takes no effort {effort!r} ({effort_setting})')
        if not (facts.citations and facts.pdf):
            problems.append(f'{purpose}: {model} takes no PDF document block with citations')
        if not facts.thinks_by_default:
            problems.append(f'{purpose}: {model} does not think when a request omits thinking')
        if cache == 'on' and facts.cache_minimum is None:
            problems.append(f'{purpose}: {model} has no documented prompt cache')
        for priced in (model, *(facts.fallback_targets if facts.server_fallback else ())):
            if priced not in pricing.MODEL_RATES or priced not in catalog.FACTS:
                problems.append(f'{purpose}: no documented rates or facts for {priced}, so no worst case')
    return problems


def check_configuration(conf=None) -> None:
    """ImproperlyConfigured when configuration_problems finds any: the worker's start refuses the configuration, never
    a document."""
    from django.core.exceptions import ImproperlyConfigured

    problems = configuration_problems(conf)
    if problems:
        raise ImproperlyConfigured('The coding step cannot send what is configured: ' + '; '.join(problems) + '.')


# The worker loads this module at its start (studio/management/commands/run_worker.py): a configuration the
# documentation says the models cannot take stops it here. A process whose settings are not loaded checks nothing yet.
if settings.configured:
    check_configuration()
