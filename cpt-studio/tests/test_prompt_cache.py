"""Release 4.7 (R47-8 (a); the owner's D1079 and D1082): the API's prompt cache, by its cache mark alone - and the proof
that the model is sent the same tokens with the mark as without it.

The switch is settings.PROMPT_CACHE: 'off' (the default, so every other module's pins hold on every head, D-X-41) or
'on' (ops/install.py writes 'on'). With it on, studio.jobs._send gives the reader's, the checker's and the quote check's
requests (jobs.CACHED_PURPOSES) studio.fable.client.CACHE_MARK - the API's 5-minute cache, its default - on the document
block, the first block of the one user message: after the system text and before the instruction, so the varying text
comes after the mark. The request's parameters, its stored form, its sha256 (the replay key and the reuse key), its
attempts and the token count's parameters are as they were; only what goes on the wire carries the mark. Held here three
ways for every request the suite pins today:

1. The request (tests/test_request_identity.py's release-1, ICD-10, corrected-date, document-search and
   release-in-force pins, and tests/test_r2_word.py's clean Word files): through the shipped job path with the switch
   on, each request's sha256, the sha256 of its parameters and its attempts are the pinned values; the parameters it is
   sent, with the mark taken out by this module's own walk (never studio.fable.client's), are its parameters byte for
   byte; and the mark is on the document block of the reader's, the checker's and the quote check's requests alone.
2. The wire: each request through the shipped LiveCoder over an in-memory transport (tests/test_request_identity.py's
   on_the_wire, here keeping the bodies): the token count's body is the pinned body byte for byte, and the send's body
   carries the mark exactly once and, with that one fragment taken out, is the pinned body byte for byte.
3. The requests given no mark - the specialty check's three (tests/test_specialty_requests.py's pins), the answer
   step's two, the bulk upload's date reads (sent by studio.bulk, never by jobs._send) - are sent as built.

It pins what is new, measured twice in two processes on two test databases: each marked request's sent parameters and
its send's body. And the money: a marked send's worst case prices its counted input at the 5-minute cache-write rate
(a cache write costs more than plain input, so the old worst case would no longer bound it); the spending figures price
cache writes and reads as the API reports them (studio.fable.pricing.cost_usd, already); a marked run says so in its
scope, since its stored request is the request without the mark. Synthetic data only; nothing leaves the process."""
import dataclasses
import hashlib
import json
import logging
import tempfile
from decimal import Decimal
from pathlib import Path
from unittest import mock

import anthropic
import httpx2
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, TestCase, override_settings

from studio import dates, jobs, models, operator, spend
from studio.fable import client as fable_client
from studio.fable import pricing
from studio.fable import quotecheck as fq
from studio.fable import specialty as fs
from tests import test_quote_check as qc
from tests import test_quote_check_requests as qcr
from tests import test_r2_word as word
from tests import test_request_identity as ri
from tests import test_specialty_requests as sr
from tests.support import coding as f
from tests.support import rounds as r

ON = {'PROMPT_CACHE': 'on'}
MARK = {'type': 'ephemeral'}  # the API's 5-minute cache, its default: no ttl key
FRAGMENT = b',"cache_control":{"type":"ephemeral"}'  # the mark as the SDK writes it, after its block's last key
MARKED_ROLES = (f.READER_ROLE, f.CHECKER_ROLE, f.QUOTE_CHECK_ROLE)
COUNT_PATH, SEND_PATH = 'POST /v1/messages/count_tokens', 'POST /v1/messages'
Round, Run = models.CodingRound, models.ProviderRun

# The new pins (R47-8 (a)), measured twice, in two processes on two test databases (r47n2, r47n1), equal value for
# value: per release-1 case (tests/test_request_identity.py's CASES), each request as (role, sha256 of its sent
# parameters - the mark on its document block, the document's own bytes included -, sha256 of the send's body as the SDK
# puts it on the wire: anthropic 2.11.0, httpx2 2.16.2, pydantic 2.14.4, requirements.txt's).
MARKED_RELEASE_1 = {
    'txt': (
        ('reader', '622225a40e3a0134621454903ea92715920ac812a7ca94848e1924ef64e6658e',
         'dee83486774e66b7e6033e72c7438b92d86b90e9fb0546d90eede7a3c55949e9'),
        ('checker', '6178f8d88df39bb8235f3481eb3305162d79a8a8cb070e869fe00b398de839cd',
         '9146389d4192f3dde83778729ab5604eff591ee177397f5f13cc9ea6432559e5'),
    ),
    'paste': (
        ('reader', '1499f3cfec381b0b34970330f31cc186bd6fbb4bbcf5c30d6e89f35bab606266',
         'be5dcdf867662a95456b4bd62906be6baa0df5b669f8738a392118d19a3ec295'),
        ('checker', '2ea9c5e570d2f6ec8dcfc04cb8e1ba356ec3199c4a0875289d2724cc864dafd2',
         'fec8e4d206f80eccd589fcf406db3a6d87811dcaa548c9fdd97517f1c2375ce6'),
    ),
    'pdf': (
        ('reader', '5a32513f04d1f8f6d15173a8dbf345c58ffc40ebb3abca4d3d1fdf470e55fd00',
         '2da14ee78f70259053ab507fd70990e4a328281bfa6a4429827bbedcedf60538'),
        ('checker', '67027115a9c5722a377c845fc16576e4551e10d81e9df88329a45f12c55a8108',
         '5ad6fc487f085ef37d8bfb8cc92697cdade8b28bb8268a3b279797ced620e013'),
    ),
    'txt-lf': (
        ('reader', '0d8497ec714d40d9893d7b6e9c56c4265bf0fdb3610dd302964f4c41a80ef906',
         '6c0c993a42ff706cb65674f85b54253383032fccfe48ce00e93cb0ddd5ab9aa0'),
        ('checker', 'f558c39b17cd92c502c2de458de353d7bbe981a9522ebc5d7b63c52eda6092d2',
         'eb75132e4c298d7f8a74a90364e010f4020e9f9350e044be83305073e1234320'),
    ),
    'txt-crlf': (
        ('reader', '0d8497ec714d40d9893d7b6e9c56c4265bf0fdb3610dd302964f4c41a80ef906',
         '6c0c993a42ff706cb65674f85b54253383032fccfe48ce00e93cb0ddd5ab9aa0'),
        ('checker', 'f558c39b17cd92c502c2de458de353d7bbe981a9522ebc5d7b63c52eda6092d2',
         'eb75132e4c298d7f8a74a90364e010f4020e9f9350e044be83305073e1234320'),
    ),
    'txt-cr': (
        ('reader', '0d8497ec714d40d9893d7b6e9c56c4265bf0fdb3610dd302964f4c41a80ef906',
         '6c0c993a42ff706cb65674f85b54253383032fccfe48ce00e93cb0ddd5ab9aa0'),
        ('checker', 'f558c39b17cd92c502c2de458de353d7bbe981a9522ebc5d7b63c52eda6092d2',
         'eb75132e4c298d7f8a74a90364e010f4020e9f9350e044be83305073e1234320'),
    ),
    'txt-kept': (
        ('reader', 'f52ecce0d1076b924c21bfc330e4851fde90f12e90cc4ef08b721acac036991f',
         'a96bc492704850b46ba9b704aa39c60f129115765c47256c3d910bdde7ae8ad6'),
        ('checker', '9a1d89ee31112f25060b896b576e128181e92e62a6d67ef9aad3cf9f949cf7d7',
         'ee884e6fcc16ce30d296768b3754d8f9aa013ee742df9746ec074c9724082d30'),
    ),
    'txt-bom': (
        ('reader', '622225a40e3a0134621454903ea92715920ac812a7ca94848e1924ef64e6658e',
         'dee83486774e66b7e6033e72c7438b92d86b90e9fb0546d90eede7a3c55949e9'),
        ('checker', '6178f8d88df39bb8235f3481eb3305162d79a8a8cb070e869fe00b398de839cd',
         '9146389d4192f3dde83778729ab5604eff591ee177397f5f13cc9ea6432559e5'),
    ),
    'txt-nfc': (
        ('reader', 'e876a90c981a780dfdbaf050da6d9d88095adb2f1ad799acb480af36591aac48',
         '1f840b1fb71f63e082be931dd1ef735984f66ea67fda16af7b0a216e82acce4c'),
        ('checker', '29a8b974a05362340b396bbd0a3e208f44c67b2f2c4265a7a7f0e72e200cbda7',
         'fa4fe3135b1c0bfdb6ba2d3429074bcbcd26cd9b5abc20647a751e6cc9088431'),
    ),
    'txt-nfd': (
        ('reader', 'e876a90c981a780dfdbaf050da6d9d88095adb2f1ad799acb480af36591aac48',
         '1f840b1fb71f63e082be931dd1ef735984f66ea67fda16af7b0a216e82acce4c'),
        ('checker', '29a8b974a05362340b396bbd0a3e208f44c67b2f2c4265a7a7f0e72e200cbda7',
         'fa4fe3135b1c0bfdb6ba2d3429074bcbcd26cd9b5abc20647a751e6cc9088431'),
    ),
    'paste-crlf': (
        ('reader', '1499f3cfec381b0b34970330f31cc186bd6fbb4bbcf5c30d6e89f35bab606266',
         'be5dcdf867662a95456b4bd62906be6baa0df5b669f8738a392118d19a3ec295'),
        ('checker', '2ea9c5e570d2f6ec8dcfc04cb8e1ba356ec3199c4a0875289d2724cc864dafd2',
         'fec8e4d206f80eccd589fcf406db3a6d87811dcaa548c9fdd97517f1c2375ce6'),
    ),
}
# the quote check's request over tests/test_quote_check_requests.py's drawn PDF and FIXED quotes at 'high', marked: (sha256
# of its sent parameters, sha256 of the send's body)
MARKED_QUOTE_CHECK = ('81dbae97d0f9e49744a1ceac2cecbf623615ad6b2d6ebe30269f88f46ffce726',
                      '9dad17076b3bb884e79772a97e86fa0f568d64c82436be3f6b758631b9f2c333')


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def unmarked(value):
    """(``value`` with every 'cache_control' key taken out, how many there were): this module's own walk over a request's
    parameters or a wire body's JSON, never studio.fable.client's."""
    found = []

    def walk(item):
        if isinstance(item, dict):
            found.extend(key for key in item if key == 'cache_control')
            return {key: walk(inner) for key, inner in item.items() if key != 'cache_control'}
        if isinstance(item, list):
            return [walk(inner) for inner in item]
        return item
    return walk(value), len(found)


def wire_bodies(request):
    """The two HTTP bodies the shipped LiveCoder puts on the wire for ``request`` - its token count's, then its send's -
    over tests/test_request_identity.py's in-memory transport (it answers 400; the base URL is a closed local port; the key
    is synthetic and the credentials loader is replaced, so no credentials file is read). AssertionError unless the
    transport saw exactly those two requests, and the coder counted and sent nothing."""
    captured = []

    def refuse(http_request):
        captured.append(http_request)
        return httpx2.Response(400, json={'type': 'error', 'error': {
            'type': 'invalid_request_error', 'message': 'in memory: nothing was sent'}})

    def sdk(**kwargs):
        kwargs['base_url'] = 'http://127.0.0.1:9'
        return anthropic.Anthropic(http_client=httpx2.Client(transport=httpx2.MockTransport(refuse)), **kwargs)

    coder = fable_client.LiveCoder(credentials_file='(synthetic: the loader is replaced)', read_timeout=5, sdk=sdk)
    quiet = logging.root.manager.disable
    logging.disable(logging.CRITICAL)  # the transport's request lines and the coder's warnings about the 400s
    try:
        with mock.patch.object(fable_client.fable_credentials, 'load', return_value=ri.SYNTHETIC_CREDENTIALS):
            counted = coder.count_input_tokens(request)
            outcome = coder.send(request)
    finally:
        logging.disable(quiet)
    where = [f'{sent.method} {sent.url.raw_path.decode()}' for sent in captured]
    if where != [COUNT_PATH, SEND_PATH] or (outcome.http_status, counted) != (400, None):
        raise AssertionError(f'the transport saw {where}, the count gave {counted!r}, the send {outcome.http_status!r}')
    return captured[0].content, captured[1].content


class SentAsPinned:
    """The module docstring's checks 1 and 2, for one round's (role, Request) pairs against their pins."""

    def assert_request(self, role, request, pin) -> int:
        """1: the identities as pinned; the parameters sent, the mark taken out, byte-identical to the parameters; the
        mark on the document block of a marked role's request alone. The number of marks."""
        self.assertEqual((role, request.sha256, sha(fable_client.canonical(request.params)), request.attempts),
                         tuple(pin))
        marks = 1 if role in MARKED_ROLES else 0
        self.assertIs(request.cached, bool(marks), role)
        stripped, count = unmarked(request.sent)
        self.assertEqual(count, marks, role)
        self.assertEqual(fable_client.canonical(stripped), fable_client.canonical(request.params), role)
        self.assertNotIn(b'cache_control', fable_client.canonical(request.stored), role)  # never in the stored form
        if marks:
            self.assertEqual(request.sent['messages'][0]['content'][0]['cache_control'], MARK, role)
            self.assertEqual(request.sent['messages'][0]['content'][0]['type'], 'document', role)
        else:
            self.assertIs(request.sent, request.params, role)  # sent as built: the very object
        return marks

    def assert_wire(self, role, request, marks, wire_pin=None) -> tuple:
        """2: the count's body as pinned; the send's body with the mark ``marks`` times and, that fragment taken out, as
        pinned. ``wire_pin`` None: the same request unmarked, put on the same wire here, is the pin. (sha256 of the sent
        parameters, sha256 of the send's body): the new pin."""
        count_body, send_body = wire_bodies(request)
        if wire_pin is None:
            plain_count, plain_send = wire_bodies(dataclasses.replace(request, cached=False))
            wire_pin = (role, sha(plain_count), sha(plain_send))
        self.assertEqual((role, sha(count_body)), tuple(wire_pin[:2]))  # the count: the parameters, never the mark
        self.assertEqual(send_body.count(FRAGMENT), marks, role)
        self.assertEqual(sha(send_body.replace(FRAGMENT, b'', marks)), wire_pin[2], role)
        sent_json = json.loads(send_body)
        self.assertEqual(unmarked(sent_json)[1], marks, role)
        if marks:
            self.assertEqual(sent_json['messages'][0]['content'][0]['cache_control'], MARK, role)
        return sha(fable_client.canonical(request.sent)), sha(send_body)

    def assert_calls(self, calls, pinned, wire=None) -> tuple:
        """Each request of ``calls`` against ``pinned`` and its wire against ``wire`` (None: the same requests unmarked);
        the new pins as measured: ((role, sha256 of the sent parameters, sha256 of the send's body), ...)."""
        self.assertEqual([role for role, _ in calls], [pin[0] for pin in pinned])
        measured = []
        for index, (role, request) in enumerate(calls):
            with self.subTest(role=role, index=index):
                marks = self.assert_request(role, request, pinned[index])
                measured.append((role, *self.assert_wire(role, request, marks, wire[index] if wire else None)))
        return tuple(measured)


class Originals:
    """A folder of originals of its own (and, with ``state``, a STATE_DIR of its own with no archive installed), as
    tests/test_request_identity.py's classes have."""
    state = False

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._originals = tempfile.TemporaryDirectory()
        folders = {'ORIGINALS_DIR': Path(cls._originals.name)}
        if cls.state:
            cls._state = tempfile.TemporaryDirectory()
            folders['STATE_DIR'] = Path(cls._state.name)
            ri.forget_archives()
        cls._folders = override_settings(**folders)
        cls._folders.enable()

    @classmethod
    def tearDownClass(cls):
        cls._folders.disable()
        cls._originals.cleanup()
        if cls.state:
            cls._state.cleanup()
            ri.forget_archives()
        super().tearDownClass()


# --- the switch and the mark ------------------------------------------------------------------------------------------

class SwitchTests(SimpleTestCase):
    def test_off_by_default_and_the_purposes_it_marks(self):
        self.assertEqual(settings.PROMPT_CACHE, 'off')  # every other module's pins are the release before's
        self.assertEqual(settings.PROMPT_CACHE_MODES, ('off', 'on'))
        self.assertEqual(jobs.prompt_cache(), 'off')
        self.assertEqual(jobs.CACHED_PURPOSES, (jobs.READER, jobs.CHECKER, fq.PURPOSE))
        # the reads a document is given once are never marked: a mark there would only pay the cache's write price
        for purpose in (*fs.PURPOSES, *jobs.ANSWER_PURPOSES, *dates.PURPOSES):
            with self.subTest(purpose=purpose):
                self.assertNotIn(purpose, jobs.CACHED_PURPOSES)

    @override_settings(PROMPT_CACHE='maybe')
    def test_a_value_outside_the_switch_is_refused(self):
        with self.assertRaises(ImproperlyConfigured):
            jobs.prompt_cache()

    def test_the_mark_is_the_apis_five_minute_cache(self):
        self.assertEqual(fable_client.CACHE_MARK, MARK)

    def test_a_request_is_marked_for_its_purpose_with_the_switch_on_only(self):
        request = fable_client.build_request(system='S', document=sr.documents()['paste'], instruction='I',
                                             effort='high')
        for switch in ('off', 'on'):
            with override_settings(PROMPT_CACHE=switch):
                for purpose in (*jobs.PURPOSES, *fs.PURPOSES, fq.PURPOSE):
                    with self.subTest(switch=switch, purpose=purpose):
                        sent = jobs.sent_request(purpose, request)
                        if switch == 'on' and purpose in jobs.CACHED_PURPOSES:
                            self.assertEqual(sent, dataclasses.replace(request, cached=True))
                        else:
                            self.assertIs(sent, request)


class MarkTests(SimpleTestCase):
    """studio.fable.client.cached and Request.sent, over the text file's, the paste's and the PDF's request
    (tests/test_specialty_requests.py's documents, built as studio.fable.document builds them)."""

    def requests(self):
        return {kind: fable_client.build_request(system='S', document=document, instruction='I', effort='high')
                for kind, document in sr.documents().items()}

    def test_the_mark_is_on_the_document_block_and_nothing_else_changes(self):
        for kind, request in self.requests().items():
            with self.subTest(kind=kind):
                params, stored = fable_client.canonical(request.params), fable_client.canonical(request.stored)
                marked = fable_client.cached(request)
                self.assertEqual((marked.sha256, marked.attempts, marked.cached), (request.sha256, request.attempts, True))
                self.assertIs(marked.params, request.params)
                self.assertIs(marked.stored, request.stored)
                block, instruction = request.params['messages'][0]['content']
                sent = marked.sent
                self.assertEqual(sent['messages'][0]['content'][0], {**block, 'cache_control': MARK})
                self.assertIs(sent['messages'][0]['content'][1], instruction)
                self.assertEqual(list(sent), list(request.params))  # the same keys, in the same order
                self.assertEqual({key: value for key, value in sent.items() if key != 'messages'},
                                 {key: value for key, value in request.params.items() if key != 'messages'})
                stripped, count = unmarked(sent)
                self.assertEqual((count, fable_client.canonical(stripped)), (1, params))
                # nothing changed in place (a text document's two blocks are one object)
                self.assertEqual((fable_client.canonical(request.params), fable_client.canonical(request.stored)),
                                 (params, stored))
                self.assertNotIn(b'cache_control', stored)
                self.assertEqual(fable_client.count_params(marked), fable_client.count_params(request))
                self.assertIs(request.sent, request.params)  # unmarked: sent as built

    def test_a_request_of_another_shape_is_never_marked(self):
        request = self.requests()['paste']
        message = request.params['messages'][0]
        block, instruction = message['content']
        for name, messages in (('no message', []),
                               ('two messages', [message, message]),
                               ('one block', [{**message, 'content': [block]}]),
                               ('three blocks', [{**message, 'content': [block, instruction, instruction]}]),
                               ('text first', [{**message, 'content': [instruction, block]}]),
                               ('marked already', [{**message, 'content': [{**block, 'cache_control': MARK},
                                                                           instruction]}])):
            with self.subTest(name), self.assertRaises(ValueError):
                fable_client.cached(dataclasses.replace(request, params={**request.params, 'messages': messages}))

    def test_on_the_wire_only_the_send_carries_the_mark(self):
        for kind, request in self.requests().items():
            with self.subTest(kind=kind):
                plain_count, plain_send = wire_bodies(request)
                count, send = wire_bodies(fable_client.cached(request))
                self.assertEqual(count, plain_count)  # the count's body, byte for byte
                self.assertEqual(send.count(FRAGMENT), 1)
                self.assertEqual(send.replace(FRAGMENT, b'', 1), plain_send)  # the send's, the one fragment out
                self.assertNotIn(b'cache_control', plain_send)


# --- check 1 and check 2 over every request the suite pins ------------------------------------------------------------

@override_settings(**ON)
class TheReleasePinsWithTheMarkTests(Originals, SentAsPinned, TestCase):
    """tests/test_request_identity.py's release-1 pins: its 11 cases, the reader and the checker of each, in a practice
    outside the features' scope and in a gastroenterology one inside it; and tests/test_r2_word.py's clean Word files."""
    maxDiff = None

    def test_each_release_1_request_and_its_wire_with_the_mark(self):
        ws = f.workspace('Requests with the cache mark')
        user = f.member(ws)
        measured = {}
        for case in ri.CASES:
            with self.subTest(case=case):
                calls, final = ri.coded(ws, user, case)
                self.assertEqual(final, Round.DONE)
                measured[case] = self.assert_calls(calls, ri.RELEASE_1_REQUESTS[case], ri.RELEASE_1_WIRE[case])
        if not MARKED_RELEASE_1:  # an empty table shows the measured values, one line
            self.fail(f'measured: {measured!r}')
        self.assertEqual(measured, MARKED_RELEASE_1)

    def test_in_the_features_scope_too(self):
        ws = f.workspace('Requests with the cache mark in the features scope', slug=f.GI)
        user = f.member(ws)
        for case in ri.CASES:
            with self.subTest(case=case):
                calls, final = ri.coded(ws, user, case)
                self.assertEqual(final, Round.DONE)
                self.assertEqual(self.assert_calls(calls, ri.RELEASE_1_REQUESTS[case], ri.RELEASE_1_WIRE[case]),
                                 MARKED_RELEASE_1.get(case))

    def test_each_clean_word_file_with_the_mark(self):
        ws = f.workspace('Word requests with the cache mark', slug=f.GI)
        user = f.member(ws)
        real = word.fable_document.convert_docx
        with override_settings(CONVERTER_SOCKET='', CONVERTER_REQUIRED=False):  # as CleanWordRequestTests sets them
            for label, data in word.PIN_SHAPES.items():
                with self.subTest(label):
                    _docx, _package, pinned = word.RELEASE_1_WORD_REQUESTS[label]
                    enc = f.encounter(ws, user, service_date='2026-11-02', insurance='medicare',
                                      title='Word request case')
                    revision = f.upload(enc, user, data=data, filename='n.docx', media_type=(
                        'application/vnd.openxmlformats-officedocument.wordprocessingml.document'))
                    jobs.start_round(enc, revision, Round.UPLOAD, user)
                    fake = f.FakeCoder(reader=f.succeeded(r.reader_message(r.READER)),
                                       checker=f.succeeded(r.checker_message(r.CHECKER)))
                    with mock.patch.object(fable_client, 'coder', return_value=fake), mock.patch.object(
                            word.fable_document, 'convert_docx',
                            side_effect=lambda d, **kw: real(d, runner=word.laned_pin_pdf, **kw)):
                        jobs.run_job(jobs.claim_next())
                    self.assertEqual(Round.objects.get(encounter=enc).state, Round.DONE)
                    self.assert_calls(list(fake.calls), pinned)  # the wire against the same requests unmarked


@override_settings(**ON)
class TheDiagnosisPinsWithTheMarkTests(Originals, SentAsPinned, TestCase):
    """tests/test_request_identity.py's ICD-10 pins - ICD10=on, ICD10=checker with the pinned release, and with the
    Table-and-Index archive installed - its corrected-date pins and its release-in-force pins."""
    state = True

    def coded(self, settings_, cases=tuple(ri.CASES), helper=ri.coded_dx):
        ws = f.workspace('Diagnosis requests with the cache mark', slug=f.GI)
        user = f.member(ws)
        out = {}
        with override_settings(**settings_):
            for case in cases:
                calls, final, *_ = helper(ws, user, case)
                self.assertEqual(final, Round.DONE, case)
                out[case] = calls
        return out

    def assert_cases(self, measured, pinned, wire):
        for case, calls in measured.items():
            with self.subTest(case=case):
                self.assert_calls(calls, pinned[case], wire[case])

    def test_icd10_on(self):
        self.assert_cases(self.coded(ri.R3_ON), ri.R3_ICD10_ON_REQUESTS, ri.R3_ICD10_ON_WIRE)

    def test_icd10_checker(self):
        ri.install_pinned_release()
        self.assert_cases(self.coded(ri.R3_CHECKER), ri.R3_ICD10_CHECKER_REQUESTS, ri.R3_ICD10_CHECKER_WIRE)

    def test_icd10_checker_with_the_archive_installed(self):
        ri.install_pinned_release()
        with ri.installed_archive():
            measured = self.coded(ri.R3_CHECKER)
        self.assert_cases(measured, ri.R3_ICD10_CHECKER_TABLES_REQUESTS, ri.R3_ICD10_CHECKER_TABLES_WIRE)

    def test_a_corrected_date(self):
        self.assert_cases(self.coded(ri.R3_ON, ri.R3_CORRECTED_CASES, ri.coded_with_corrected_date),
                          ri.R3_CORRECTED_DATE_REQUESTS, ri.R3_CORRECTED_DATE_WIRE)

    def test_the_release_in_force(self):
        ri.install_pinned_releases_with_a_delta()
        self.assert_cases(self.coded(ri.R3_ON, ri.R3_RELEASE_CASES), ri.R3_RELEASE_ON_REQUESTS, ri.R3_RELEASE_ON_WIRE)
        self.assert_cases(self.coded(ri.R3_CHECKER, ri.R3_RELEASE_CASES), ri.R3_RELEASE_CHECKER_REQUESTS,
                          ri.R3_RELEASE_CHECKER_WIRE)


@override_settings(**ON)
class TheDocumentSearchPinsWithTheMarkTests(Originals, SentAsPinned, TestCase):
    """tests/test_request_identity.py's document-search pins: round 1's reader, checker, finder and answer checker and
    the automatic round's reader and checker - the coder's four marked, the search's two sent as built."""

    def searched(self, settings_, corrected):
        ws = f.workspace('Searched requests with the cache mark', slug=f.GI)
        user = f.member(ws)
        out = {}
        with override_settings(**settings_):
            for case in ri.R3_SEARCH_CASES:
                calls, states, _context = ri.searched_requests(ws, user, case, corrected=corrected)
                self.assertEqual(states, [Round.DONE, Round.DONE], case)
                self.assertEqual([role for role, _ in calls], ri.R3_SEARCH_ROLES, case)
                out[case] = calls
        return out

    def test_the_search(self):
        # round 1's reader and checker are release 1's (its pins, and its wire's); the search's two and the automatic
        # round's two are the search's pins
        for case, calls in self.searched(ri.R3_SEARCH, False).items():
            with self.subTest(case=case):
                self.assert_calls(calls, ri.RELEASE_1_REQUESTS[case] + ri.R3_SEARCH_REQUESTS[case],
                                  ri.RELEASE_1_WIRE[case] + ri.R3_SEARCH_WIRE[case])

    def test_the_search_after_a_corrected_date(self):
        # round 1's two are the corrected date's pins; then the search's with the correction
        for case, calls in self.searched(ri.R3_SEARCH_CORRECTED, True).items():
            with self.subTest(case=case):
                self.assert_calls(calls, ri.R3_CORRECTED_DATE_REQUESTS[case] + ri.R3_SEARCH_CORRECTED_REQUESTS[case],
                                  ri.R3_CORRECTED_DATE_WIRE[case] + ri.R3_SEARCH_CORRECTED_WIRE[case])


# --- check 3: the requests given no mark, and the quote check's -------------------------------------------------------

@override_settings(**ON)
class TheSpecialtyCheckIsSentAsBuiltTests(Originals, SentAsPinned, TestCase):
    def test_its_pinned_requests_are_never_marked(self):
        # tests/test_specialty_requests.py's twelve identities, each request as jobs._send would send it
        for kind, document in sr.documents().items():
            for name, practice in sr.PRACTICES.items():
                for purpose in (fs.TEXT, fs.PAGES):
                    with self.subTest(kind=kind, practice=name, purpose=purpose):
                        request = fs.request(document, purpose=purpose, practice=practice, effort='high')
                        self.assertEqual(request.sha256, sr.IDENTITY_PINS[(kind, name, purpose)])
                        self.assertIs(jobs.sent_request(purpose, request), request)
                        self.assertIs(request.sent, request.params)

    @override_settings(SPECIALTY_CHECK='on')
    def test_through_the_job_path_the_checks_reads_are_sent_as_built_and_the_coders_marked(self):
        ws = f.workspace('Checked requests with the cache mark', slug=f.GI)
        user = f.member(ws)
        made = {}
        for switch in ('off', 'on'):
            enc = f.encounter(ws, user, service_date='2026-11-02', insurance='medicare', title='Checked case')
            jobs.start_round(enc, f.paste(enc, user, text=ri.PASTED), Round.UPLOAD, user)
            ours = f.succeeded(f.specialty_message('ours', practice=f.GI))
            fake = f.FakeCoder(reader=f.succeeded(r.reader_message(ri.RELEASE_1_READER)),
                               checker=f.succeeded(r.checker_message(ri.RELEASE_1_CHECKER)), specialty_text=ours,
                               specialty_pages=ours)
            with override_settings(PROMPT_CACHE=switch), mock.patch.object(fable_client, 'coder', return_value=fake):
                jobs.run_job(jobs.claim_next())
            self.assertEqual(Round.objects.get(encounter=enc).state, Round.DONE)
            self.assertEqual(fake.roles(), [f.SPECIALTY_TEXT_ROLE, f.SPECIALTY_PAGES_ROLE, f.READER_ROLE,
                                            f.CHECKER_ROLE])
            made[switch] = list(fake.calls)
        pinned = [(role, request.sha256, sha(fable_client.canonical(request.params)), request.attempts)
                  for role, request in made['off']]
        self.assertTrue(all(not request.cached for _, request in made['off']))
        self.assert_calls(made['on'], pinned)  # the reads as built, the coder's two marked; each wire against unmarked


@override_settings(**ON)
class TheQuoteCheckWithTheMarkTests(SentAsPinned, qc.QuoteCheckCase):
    def test_its_pinned_request_with_the_mark(self):
        request = fq.request(qcr.pdf_document(), sent=qcr.fixed_items()[0], effort='high')
        self.assertEqual(request.sha256, qcr.IDENTITY_PINS[('drawn', 'fixed', 'high')])  # builder Q's pin, as it was
        marked = jobs.sent_request(fq.PURPOSE, request)
        pinned = (f.QUOTE_CHECK_ROLE, request.sha256, sha(fable_client.canonical(request.params)), request.attempts)
        measured = self.assert_calls([(f.QUOTE_CHECK_ROLE, marked)], [pinned])
        if not MARKED_QUOTE_CHECK:  # an empty pin shows the measured value, one line
            self.fail(f'measured: {measured!r}')
        self.assertEqual(measured, ((f.QUOTE_CHECK_ROLE, *MARKED_QUOTE_CHECK),))

    @override_settings(QUOTE_CHECK='on')
    def test_through_the_job_path_the_coders_two_and_the_check_are_marked(self):
        made = {}
        for switch in ('off', 'on'):
            self.document()
            lines = [qc.line('45385', 'ready', qc.quote(qc.Q1, 1)), qc.line('45380', 'ready', qc.quote(qc.Q2, 2))]
            fake = self.fake(lines, check=f.quote_check_answering('as_written'))
            with override_settings(PROMPT_CACHE=switch):
                round_ = self.code(fake)
            self.assertEqual((round_.state, fake.roles()), (Round.DONE, ['reader', 'checker', 'quote_check']))
            made[switch] = (list(fake.calls), self.rows(round_))
        pinned = [(role, request.sha256, sha(fable_client.canonical(request.params)), request.attempts)
                  for role, request in made['off'][0]]
        self.assert_calls(made['on'][0], pinned)
        self.assertEqual(made['on'][1], made['off'][1])  # every row, its reading included, as with the switch off


# --- the money and the record -----------------------------------------------------------------------------------------

class WorstCaseTests(SimpleTestCase):
    def test_a_send_with_no_mark_is_as_before(self):
        for counted, attempts in ((1, 1), (4_000, 2), (31_827, 2), (1_000_000, 3)):
            with self.subTest(counted=counted, attempts=attempts):
                read = attempts * (counted + 2_000) + 96_000 * (attempts * (attempts - 1) // 2)
                expected = (Decimal(read) * Decimal('8.00') + Decimal(attempts * 96_000) * Decimal('40.00')) / 1_000_000
                self.assertEqual(pricing.worst_case_usd(counted, 96_000, attempts=attempts), expected)
                self.assertEqual(str(pricing.worst_case_usd(counted, 96_000, attempts=attempts, cache_write=False)),
                                 str(expected))

    def test_a_marked_send_prices_its_counted_input_at_the_write_rate(self):
        for counted, attempts in ((1, 1), (4_000, 2), (31_827, 2)):
            with self.subTest(counted=counted, attempts=attempts):
                plain = pricing.worst_case_usd(counted, 96_000, attempts=attempts)
                marked = pricing.worst_case_usd(counted, 96_000, attempts=attempts, cache_write=True)
                self.assertEqual(marked - plain, Decimal(attempts * (counted + 2_000)) * Decimal('2.00') / 1_000_000)
                # the most such a send can cost - every counted token written to the cache, every attempt to its limit,
                # each fallback reading the answers before it - stays within it; at the input rate it would not
                worst_usage = {'iterations': [
                    {'input_tokens': 2_000 + 96_000 * attempt, 'cache_creation_input_tokens': counted,
                     'cache_read_input_tokens': 0, 'output_tokens': 96_000} for attempt in range(attempts)]}
                self.assertLessEqual(pricing.cost_usd(worst_usage), marked)
                self.assertGreater(pricing.cost_usd(worst_usage), plain)


@override_settings(**ON)
class TheRunsOfAMarkedRoundTests(Originals, TestCase):
    """A round coded with the switch on, its reader answering with the usage of a cache write and its checker with that
    of a cache read: each run says it was sent with the mark, its worst case is at the write rate, and every spending
    figure prices the cached input as the API reported it."""

    WRITE = f.usage(300, 9_000, cache_creation_input_tokens=14_000)
    READ = f.usage(310, 9_500, cache_read_input_tokens=14_000)

    def code(self, switch):
        ws = f.workspace(f'Runs with the switch {switch}')
        user = f.member(ws)
        enc = f.encounter(ws, user, service_date='2026-11-02', insurance='medicare', title='Runs case')
        jobs.start_round(enc, f.paste(enc, user, text=ri.PASTED), Round.UPLOAD, user)
        fake = f.FakeCoder(reader=f.succeeded(r.reader_message(ri.RELEASE_1_READER, used=self.WRITE)),
                           checker=f.succeeded(r.checker_message(ri.RELEASE_1_CHECKER, used=self.READ)))
        with override_settings(PROMPT_CACHE=switch), mock.patch.object(fable_client, 'coder', return_value=fake):
            jobs.run_job(jobs.claim_next())
        round_ = Round.objects.get(encounter=enc)
        self.assertEqual(round_.state, Round.DONE)
        return round_.reader_run, round_.checker_run

    def test_each_run_says_it_was_sent_with_the_mark_and_is_reserved_at_the_write_rate(self):
        for run in self.code('on'):
            with self.subTest(purpose=run.purpose):
                self.assertIs(run.scope['cached'], True)
                self.assertEqual(run.scope['worst_usd'], pricing.usd(pricing.worst_case_usd(
                    f.COUNTED, fable_client.MAX_TOKENS, attempts=2, cache_write=True)))
                self.assertNotIn('cache_control', json.dumps(run.request_body))  # the stored request: no mark

    def test_with_the_switch_off_nothing_says_so_and_the_worst_case_is_as_before(self):
        for run in self.code('off'):
            with self.subTest(purpose=run.purpose):
                self.assertNotIn('cached', run.scope)
                self.assertEqual(run.scope['worst_usd'], pricing.usd(pricing.worst_case_usd(
                    f.COUNTED, fable_client.MAX_TOKENS, attempts=2)))

    def test_every_spending_figure_prices_the_cached_input_as_the_api_reported_it(self):
        reader, checker = self.code('on')
        wrote = (Decimal(300) * Decimal('8.00') + Decimal(14_000) * Decimal('10.00')
                 + Decimal(9_000) * Decimal('40.00')) / 1_000_000
        read = (Decimal(310) * Decimal('8.00') + Decimal(14_000) * Decimal('0.20')
                + Decimal(9_500) * Decimal('40.00')) / 1_000_000
        for run, cost in ((reader, wrote), (checker, read)):
            with self.subTest(purpose=run.purpose):
                self.assertEqual(pricing.cost_usd(run.usage), cost)
                self.assertEqual(spend.run_spend(run), (cost, None))  # the Spending page's and the console's reading
                self.assertEqual(jobs._held_cost(run), cost)  # the ceiling's
                tokens = operator.run_view(run)['tokens']
                self.assertEqual((tokens['cache_creation_input_tokens'], tokens['cache_read_input_tokens']),
                                 (run.usage['cache_creation_input_tokens'], run.usage['cache_read_input_tokens']))
        self.assertEqual(jobs.spent_usd(reader.revision), wrote + read)

    def test_the_quote_check_runs_card_shows_the_cached_input(self):
        template = (Path(settings.BASE_DIR) / 'studio' / 'templates' / 'studio' / 'ops_encounter.html').read_text(
            encoding='utf-8')
        start = template.index('{% for view in quote_check_runs %}')
        card = template[start:template.index('{% endfor %}', start)]
        self.assertIn('cache write {{ view.tokens.cache_creation_input_tokens|default:"-" }} · cache read '
                      '{{ view.tokens.cache_read_input_tokens|default:"-" }}', card)
