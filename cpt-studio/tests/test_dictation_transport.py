"""DS-18, the live speech transport (dictation.speech.transport, credentials; lane W). No network: every exchange goes
through httpx2's MockTransport, a test's handler standing in for the vendor. The key in every test is a canary the test
writes itself into its own temporary folder; no real key file is opened.

Mutation W-8 (the web importing the transport) is killed by tests/test_web_process.py, whose probe markers list
`dictation.speech.transport` and `dictation.worker`; this module holds the rest of DS-18.
"""
import json
import logging
import os
import tempfile
from pathlib import Path
from unittest import mock

import httpx2
from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import timezone

from dictation import jobs, worker
from dictation import models as dm
from dictation.speech import client, contract, credentials, elevenlabs, fake, transport
from studio import models as house
from tests import dictation_speech_support as speech
from tests import dictation_support as ds

CANARY_KEY = 'sk_canary_W_lane_000000000000000000000000000000'
PATIENT = speech.CANARY


def key_file(folder, content=None, *, name='speech.env') -> str:
    path = Path(folder) / name
    path.write_text(f'ELEVENLABS_API_KEY={CANARY_KEY}\n' if content is None else content, encoding='utf-8')
    return str(path)


class Recorder:
    """A MockTransport handler that records what reached the wire and answers as told."""

    def __init__(self, status=200, content=None, *, raises=None, headers=None):
        self.status, self.content, self.raises, self.headers = status, content, raises, headers or {}
        self.requests = []

    def __call__(self, request):
        self.requests.append({'method': request.method, 'url': str(request.url), 'headers': dict(request.headers),
                              'body': request.read()})
        if self.raises is not None:
            raise self.raises(f'synthetic {self.raises.__name__}', request=request)
        content = self.content
        if content is None:
            content = json.dumps(fake.vendor_body(fake.script_from_text('Synthetic words.'), duration_ms=2000,
                                                  transcription_id='synthTRANSPORT000001')).encode()
        return httpx2.Response(self.status, content=content, headers=self.headers)


def live(folder, handler, **kwargs):
    return transport.LiveTransport(credentials_file=key_file(folder), http_transport=httpx2.MockTransport(handler),
                                   **kwargs)


def request_of(seconds=1.0):
    return elevenlabs.build(elevenlabs.audio_of(speech.wav(seconds)))


class OneHostTwoPathsTests(SimpleTestCase):
    def test_every_built_request_names_the_host_and_one_of_the_two_paths(self):
        self.assertEqual(transport.checked_url(request_of()), 'https://api.elevenlabs.io/v1/speech-to-text')
        delete = elevenlabs.delete_request('synthTRANSPORT000001')
        self.assertEqual(transport.checked_url(delete),
                         'https://api.elevenlabs.io/v1/speech-to-text/transcripts/synthTRANSPORT000001')

    def test_a_real_recording_goes_only_where_the_vendor_keeps_nothing(self):
        plain, zero = 'https://api.elevenlabs.io/v1/speech-to-text', elevenlabs.ZERO_RETENTION_URL
        self.assertEqual(zero, f'{plain}?enable_logging=false')
        real = (False, None, 0, 1, 'True')  # whatever is not True itself
        for synthetic_only, asked, refused in ((True, plain, zero), *((value, zero, plain) for value in real)):
            with self.subTest(synthetic_only=synthetic_only), override_settings(SYNTHETIC_ONLY=synthetic_only):
                request = request_of()
                self.assertEqual((transport.checked_url(request), request.stored['url']), (asked, asked))
                with self.assertRaises(transport.TransportRefused):
                    transport.checked_url(contract.Request(method='POST', url=refused))

    def test_anything_else_is_refused_before_anything_opens(self):
        good, delete = request_of(), elevenlabs.delete_request('synthTRANSPORT000001')
        for label, changed in (
                ('http', contract.Request(method='POST', url='http://api.elevenlabs.io/v1/speech-to-text')),
                ('another host', contract.Request(method='POST', url='https://api.us.elevenlabs.io/v1/speech-to-text')),
                ('a port', contract.Request(method='POST', url='https://api.elevenlabs.io:443/v1/speech-to-text')),
                ('user info', contract.Request(method='POST', url='https://x@api.elevenlabs.io/v1/speech-to-text')),
                ('a query', contract.Request(method='POST',
                                             url='https://api.elevenlabs.io/v1/speech-to-text?enable_logging=true')),
                ('a fragment', contract.Request(method='POST', url='https://api.elevenlabs.io/v1/speech-to-text#x')),
                ('another path', contract.Request(method='POST', url='https://api.elevenlabs.io/v1/text-to-speech')),
                ('GET', contract.Request(method='GET', url=good.url)),
                ('POST to the delete path', contract.Request(method='POST', url=delete.url, stored=delete.stored)),
                ('DELETE of the create path', contract.Request(method='DELETE', url=good.url)),
                ('DELETE naming another id', contract.Request(method='DELETE', url=delete.url,
                                                              stored={'transcription_id': 'synthOTHER0000000001'})),
                ('DELETE with a deeper path', contract.Request(
                    method='DELETE', url=delete.url + '/audio', stored={'transcription_id': 'synthTRANSPORT000001'})),
                ('no url', contract.Request(method='POST', url=None)),
        ):
            with self.subTest(label):
                with self.assertRaises(transport.TransportRefused):
                    transport.checked_url(changed)

    def test_a_refused_request_sends_nothing(self):
        handler = Recorder()
        with tempfile.TemporaryDirectory() as folder:
            given = live(folder, handler).send(contract.Request(method='POST', url='https://example.org/'))
        self.assertEqual((given.failure, given.sent, handler.requests), (contract.NOT_SENT, False, []))


class ClientShapeTests(SimpleTestCase):
    def test_no_retries_no_redirects_no_proxy_environment_tls_checked(self):
        made = transport.client(300)
        try:
            self.assertIs(made.follow_redirects, False)
            self.assertIs(made.trust_env, False)
            pool = made._transport._pool
            self.assertEqual(pool._retries, 0)
            self.assertEqual((made.timeout.connect, made.timeout.read, made.timeout.write, made.timeout.pool),
                             (20, 300, 120, 20))
        finally:
            made.close()

    def test_a_redirect_is_an_answer_never_followed(self):
        handler = Recorder(302, b'', headers={'location': 'https://elsewhere.example/'})
        with tempfile.TemporaryDirectory() as folder:
            given = live(folder, handler).send(request_of())
        self.assertEqual(given.status, 302)
        self.assertEqual(len(handler.requests), 1)
        self.assertEqual(elevenlabs.read(given).state, jobs.UNKNOWN)

    def test_the_proxy_environment_is_ignored(self):
        handler = Recorder()
        with tempfile.TemporaryDirectory() as folder, \
                mock.patch.dict(os.environ, {'HTTPS_PROXY': 'http://127.0.0.1:9', 'ALL_PROXY': 'http://127.0.0.1:9'}):
            given = live(folder, handler).send(request_of())
        self.assertEqual(given.status, 200)


class WireTests(SimpleTestCase):
    def test_the_wire_carries_the_fields_in_order_the_file_and_the_key_header_only(self):
        handler = Recorder()
        request = request_of(1.5)
        with tempfile.TemporaryDirectory() as folder:
            given = live(folder, handler).send(request)
        self.assertEqual(given.status, 200)
        sent = handler.requests[0]
        self.assertEqual((sent['method'], sent['url']), ('POST', 'https://api.elevenlabs.io/v1/speech-to-text'))
        self.assertEqual(sent['headers']['xi-api-key'], CANARY_KEY)
        self.assertEqual(sent['headers']['accept-encoding'], 'identity')
        body = sent['body']
        positions = [body.index(f'name="{name}"'.encode()) for name, _ in elevenlabs.FIELDS]
        self.assertEqual(positions, sorted(positions))  # the pinned order
        for name, value in elevenlabs.FIELDS:
            self.assertIn(f'name="{name}"\r\n\r\n{value}\r\n'.encode(), body)
        self.assertIn(b'name="file"; filename="dictation.wav"\r\nContent-Type: audio/wav\r\n\r\nRIFF', body)
        self.assertIn(request.data, body)
        self.assertNotIn(b'keyterms', body)
        self.assertNotIn(b'enable_logging', body)

    def test_an_answer_over_8_mib_is_not_kept(self):
        handler = Recorder(200, b'x' * (transport.MAX_ANSWER_BYTES + 1))
        with tempfile.TemporaryDirectory() as folder:
            given = live(folder, handler).send(request_of())
        self.assertEqual((given.status, given.failure, given.body), (200, contract.TOO_LARGE, b''))
        outcome = elevenlabs.read(given)
        self.assertEqual((outcome.state, outcome.transcription_id), (jobs.SUCCEEDED, ''))
        self.assertTrue(jobs.leaves_unnamed_copy('transcribe', outcome.state, outcome.http_status, ''))
        exactly = Recorder(200, b'y' * transport.MAX_ANSWER_BYTES)
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(len(live(folder, exactly).send(request_of()).body), transport.MAX_ANSWER_BYTES)

    def test_how_a_send_ends_without_an_answer(self):
        rows = ((httpx2.ConnectError, contract.NOT_SENT, False), (httpx2.ConnectTimeout, contract.NOT_SENT, False),
                (httpx2.PoolTimeout, contract.NOT_SENT, False), (httpx2.ReadTimeout, contract.TIMEOUT, True),
                (httpx2.WriteTimeout, contract.TIMEOUT, True), (httpx2.ReadError, contract.LOST, True),
                (httpx2.RemoteProtocolError, contract.LOST, True), (httpx2.WriteError, contract.LOST, True))
        for error, failure, sent in rows:
            with self.subTest(error=error.__name__), tempfile.TemporaryDirectory() as folder:
                given = live(folder, Recorder(raises=error)).send(request_of())
                self.assertEqual((given.failure, given.sent, given.status), (failure, sent, None))
                self.assertNotIn(CANARY_KEY, given.error)

    def test_any_other_error_after_the_send_began_is_unknown(self):
        def handler(request):
            raise RuntimeError(f'synthetic failure carrying {request.headers["xi-api-key"]}')
        with tempfile.TemporaryDirectory() as folder, self.assertLogs('dictation.speech.transport', 'WARNING') as logs:
            given = live(folder, handler).send(request_of())
        self.assertEqual((given.failure, given.sent), (contract.RAISED, True))
        self.assertNotIn(CANARY_KEY, given.error)  # the exception's text is never kept: its type only
        self.assertNotIn(CANARY_KEY, '\n'.join(logs.output))
        self.assertEqual(elevenlabs.read(given).state, jobs.UNKNOWN)

    def test_the_delete_sends_method_path_and_key_only(self):
        handler = Recorder(204, b'')
        with tempfile.TemporaryDirectory() as folder:
            given = live(folder, handler).delete(elevenlabs.delete_request('synthTRANSPORT000001'))
        self.assertEqual(given.status, 204)
        sent = handler.requests[0]
        self.assertEqual((sent['method'], sent['url'], sent['body']),
                         ('DELETE', 'https://api.elevenlabs.io/v1/speech-to-text/transcripts/synthTRANSPORT000001',
                          b''))


class CredentialsTests(SimpleTestCase):
    def test_the_accepted_forms(self):
        for content in (f'ELEVENLABS_API_KEY={CANARY_KEY}\n', f'ELEVENLABS_API_KEY={CANARY_KEY}',
                        f'# the speech key\n\nexport ELEVENLABS_API_KEY="{CANARY_KEY}"\n',
                        f"  ELEVENLABS_API_KEY = '{CANARY_KEY}'  \n"):
            with self.subTest(content=content.replace(CANARY_KEY, '<key>')), tempfile.TemporaryDirectory() as folder:
                self.assertEqual(credentials.load(key_file(folder, content)), CANARY_KEY)

    def test_every_refusal_names_no_byte_of_the_file(self):
        refusals = (
            f'ELEVENLABS_API_KEY={CANARY_KEY}\nELEVENLABS_API_KEY={CANARY_KEY}\n',
            f'ELEVENLABS_API_KEY={CANARY_KEY}\nOTHER_KEY={CANARY_KEY}\n',
            f'{CANARY_KEY}\n', 'ELEVENLABS_API_KEY=\n', f'ELEVENLABS_API_KEY={CANARY_KEY} {CANARY_KEY}\n',
            f'ELEVENLABS_API_KEY="{CANARY_KEY}\n', '', '# nothing\n', f'OPENAI_API_KEY={CANARY_KEY}\n',
            f'ELEVENLABS_API_KEY={"k" * 513}\n',
        )
        for content in refusals:
            with self.subTest(content=content.replace(CANARY_KEY, '<key>')[:60]), \
                    tempfile.TemporaryDirectory() as folder:
                with self.assertRaises(credentials.CredentialsError) as refused:
                    credentials.load(key_file(folder, content))
                self.assertNotIn(CANARY_KEY, str(refused.exception))
                self.assertNotIn('k' * 20, str(refused.exception))

    def test_the_file_itself_is_checked(self):
        with tempfile.TemporaryDirectory() as folder:
            real = key_file(folder)
            link = Path(folder) / 'link.env'
            link.symlink_to(real)
            too_big = key_file(folder, f'ELEVENLABS_API_KEY={CANARY_KEY}\n' + '#' * 32_001, name='big.env')
            binary = Path(folder) / 'binary.env'
            binary.write_bytes(b'ELEVENLABS_API_KEY=\xff\xfe\n')
            for path in ('', 'relative/speech.env', str(link), str(Path(folder) / 'missing.env'), folder, too_big,
                         str(binary)):
                with self.subTest(path=path.replace(folder, '<folder>')):
                    with self.assertRaises(credentials.CredentialsError) as refused:
                        credentials.load(path)
                    self.assertNotIn(CANARY_KEY, str(refused.exception))

    def test_a_refused_key_file_sends_nothing(self):
        handler = Recorder()
        with tempfile.TemporaryDirectory() as folder:
            sender = transport.LiveTransport(credentials_file=key_file(folder, 'NOPE=1\n'),
                                             http_transport=httpx2.MockTransport(handler))
            given = sender.send(request_of())
        self.assertEqual((given.failure, given.sent, handler.requests), (contract.NOT_SENT, False, []))
        self.assertEqual(elevenlabs.read(given).state, jobs.NOT_SENT)


@override_settings(DICTATION='on', SPEECH_MODE='live', SYNTHETIC_ONLY=True,
                   SPEECH_AUTHORIZATION_REF='docs/foundation/rulings/synthetic-speech-go.md')
class CanaryThroughALiveSendTests(TestCase):
    """A canary key in a credentials file the test writes, and a canary patient typed on the dictation, through a
    whole live transcription on a mock transport answering each way: the key appears in no log, row, audit row,
    security event or exception, and the patient in no field, header, file name or stored request."""

    def scan(self):
        rows = []
        for model in (dm.DictationRun, dm.TranscriptVersion, dm.VendorCopyDeletion, dm.DictationHold,
                      dm.DictationJob, house.AuditEvent, house.SecurityEvent):
            for row in model.objects.all():
                rows.append(json.dumps({field.name: str(getattr(row, field.attname)) for field in row._meta.fields}))
        return '\n'.join(rows)

    def test_neither_canary_leaves_where_it_belongs(self):
        workspace = ds.practice()
        _, membership = ds.reviewer(workspace)
        answers = ((200, None), (401, b'{"detail": {"code": "invalid_api_key"}}'), (500, b''),
                   (None, httpx2.ReadTimeout))
        for status, content in answers:
            with self.subTest(status=status), tempfile.TemporaryDirectory() as folder, speech.memory_store() as store:
                handler = Recorder(status or 200, content if isinstance(content, bytes) or content is None else None,
                                   raises=content if isinstance(content, type) else None)
                sender = live(folder, handler)
                dictation, _ = speech.recorded(membership, [speech.pcm(16_000)], store=store,
                                               typed=dict(ds.TYPED, patient=f'{PATIENT} Canary'))
                with mock.patch.object(client, 'engine', return_value=sender), \
                        mock.patch('dictation.sweeps.run', return_value={}), \
                        self.assertLogs('dictation', logging.DEBUG) as logs:
                    logging.getLogger('dictation').info('scan marker')
                    worker.tick(timezone.now(), engine=sender)
                wire = repr(handler.requests)
                self.assertEqual(len(handler.requests), 1)
                self.assertNotIn(PATIENT, wire)
                self.assertNotIn(PATIENT.encode(), handler.requests[0]['body'])
                self.assertNotIn(CANARY_KEY, self.scan())
                self.assertNotIn(CANARY_KEY, '\n'.join(logs.output))
                run = dm.DictationRun.objects.filter(dictation=dictation).latest('created_at')
                self.assertNotIn(PATIENT, json.dumps(run.request_body))
                self.assertNotIn(CANARY_KEY, json.dumps(run.request_body) + run.error)
                if jobs.standing_holds(dm.DictationRun.ELEVENLABS).exists():  # the 401's hold: the next case sends
                    jobs.release_holds(dm.DictationRun.ELEVENLABS, by='Synthetic Operator',
                                       note='released by the canary test between its cases')
