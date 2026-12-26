"""DS-17, the fake and the replay (dictation.speech.fake, replay; lane W). Synthetic only: no vendor call.

The fake replaces only the transport: the real builder made every request below, and the real parser and error map
(dictation.speech.elevenlabs.read) read every answer. The before_send hook test is the proof "reserved before any
network traffic" (mutation W-6's first half fails it: the run would not be sending, or its row not written, when the
send happens).
"""
import ast
import json
import tempfile
from dataclasses import replace
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import timezone

from dictation import jobs, worker
from dictation import models as dm
from dictation.speech import client, contract, elevenlabs, fake, replay
from studio import models as house
from tests import dictation_speech_support as speech
from tests import dictation_support as ds

SPEECH = Path(settings.BASE_DIR) / 'dictation' / 'speech'
HTTP_LIBRARIES = ('httpx', 'httpx2', 'httpcore', 'requests', 'urllib3', 'urllib.request', 'http.client', 'http',
                  'socket', 'ssl', 'aiohttp', 'anthropic', 'websocket', 'websockets', 'pycurl', 'elevenlabs')


def imported_names(path: Path) -> set:
    names = set()
    for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            names.add(node.module)
    return names


def request_of(seconds=2.0):
    return elevenlabs.build(elevenlabs.audio_of(speech.wav(seconds)))


class NoHttpLibraryTests(SimpleTestCase):
    def test_neither_the_fake_nor_the_replay_imports_an_http_library(self):
        for name in ('fake.py', 'replay.py'):
            with self.subTest(module=name):
                found = imported_names(SPEECH / name)
                self.assertTrue(found, 'the reader saw no import at all, so it proves nothing')
                for library in HTTP_LIBRARIES:
                    self.assertFalse(any(module == library or module.startswith(library + '.') for module in found),
                                     f'{name} imports {library}')

    def test_the_reader_sees_an_http_import_when_there_is_one(self):
        """The control: the same reader finds the live transport's httpx2."""
        self.assertIn('httpx2', imported_names(SPEECH / 'transport.py'))


class BehaviourTests(SimpleTestCase):
    """Each behaviour reaches its outcome and its hold through the real error map."""
    EXPECTED = {
        'ok': (jobs.SUCCEEDED, '', ''),
        'busy': (jobs.FAILED, jobs.BUSY, ''),
        'hold_auth': (jobs.FAILED, jobs.HOLD, jobs.AUTH),
        'hold_payment': (jobs.FAILED, jobs.HOLD, jobs.QUOTA),
        'hold_permission': (jobs.FAILED, jobs.HOLD, jobs.PERMISSION),
        'hold_refused': (jobs.FAILED, jobs.HOLD, jobs.REFUSED),
        'hold_quota_429': (jobs.FAILED, jobs.HOLD, jobs.QUOTA),
        'hold_unknown_429': (jobs.FAILED, jobs.HOLD, jobs.QUOTA),
        'refused_audio': (jobs.FAILED, jobs.DOCUMENT, ''),
        'refused_422': (jobs.FAILED, jobs.DOCUMENT, ''),
        'timeout_after_send': (jobs.UNKNOWN, jobs.UNKNOWN_KIND, ''),
        'lost_after_send': (jobs.UNKNOWN, jobs.UNKNOWN_KIND, ''),
        'gateway_502': (jobs.UNKNOWN, jobs.UNKNOWN_KIND, ''),
        'gateway_504': (jobs.UNKNOWN, jobs.UNKNOWN_KIND, ''),
        'server_500': (jobs.FAILED, jobs.FAILED_KIND, ''),
        'server_501': (jobs.FAILED, jobs.FAILED_KIND, ''),
        'unavailable_503': (jobs.FAILED, jobs.BUSY, ''),
        'accepted_202': (jobs.UNKNOWN, jobs.UNKNOWN_KIND, ''),
        'redirect_302': (jobs.UNKNOWN, jobs.UNKNOWN_KIND, ''),
        'bad_json': (jobs.SUCCEEDED, '', ''),
        'shape_drift': (jobs.SUCCEEDED, '', ''),
        'drift_keeps_id': (jobs.SUCCEEDED, '', ''),
        'times_out_of_range': (jobs.SUCCEEDED, '', ''),
        'duration_longer': (jobs.SUCCEEDED, '', ''),
        'empty': (jobs.SUCCEEDED, '', ''),
        'event_tag': (jobs.SUCCEEDED, '', ''),
        'masked': (jobs.SUCCEEDED, '', ''),
        'too_large': (jobs.SUCCEEDED, '', ''),
        'not_sent': (jobs.NOT_SENT, jobs.UNAVAILABLE, ''),
    }

    def test_every_behaviour_is_covered(self):
        self.assertEqual(set(self.EXPECTED) | {'raised_after_send'}, set(fake.BEHAVIOURS))

    def test_each_behaviour_reaches_its_outcome_and_hold(self):
        request = request_of()
        for behaviour, (state, kind, hold) in self.EXPECTED.items():
            with self.subTest(behaviour=behaviour):
                transport = fake.FakeTransport(behaviour)
                outcome = elevenlabs.read(transport.send(request))
                self.assertEqual((outcome.state, outcome.failure_kind, outcome.hold), (state, kind, hold))
                self.assertEqual(len(transport.sent), 1)

    def test_the_fake_receives_the_request_as_built_and_bills_nothing(self):
        request = request_of(3)
        transport = fake.FakeTransport()
        given = transport.send(request)
        sent = transport.sent[0]
        self.assertEqual((sent['method'], sent['url'], sent['file_name'], sent['media_type']),
                         ('POST', elevenlabs.CREATE_URL, 'dictation.wav', 'audio/wav'))
        self.assertEqual(sent['fields'], elevenlabs.FIELDS)
        self.assertTrue(sent['data'].startswith(b'RIFF'))
        self.assertEqual((transport.calls_vendor, transport.bills), (False, False))
        answer = json.loads(given.body)
        self.assertEqual(answer['transcription_id'], 'fake' + request.sha256[:16])
        self.assertEqual(len(answer['transcription_id']), 20)
        self.assertEqual(answer['audio_duration_secs'], 3.0)  # our duration, echoed

    def test_the_raising_behaviour_raises_after_recording_the_send(self):
        transport = fake.FakeTransport('raised_after_send')
        with self.assertRaises(RuntimeError):
            transport.send(request_of())
        self.assertEqual(len(transport.sent), 1)

    def test_an_unknown_behaviour_is_refused(self):
        with self.assertRaises(ValueError):
            fake.FakeTransport('sometimes')


class ScriptTests(SimpleTestCase):
    def test_every_script_file_loads_rebuilds_its_text_and_keeps_time_in_order(self):
        files = sorted((Path(settings.BASE_DIR) / 'tests' / 'fixtures' / 'speech' / 'scripts').glob('*.json'))
        self.assertGreaterEqual(len(files), 3)
        self.assertIn(fake.DEFAULT_SCRIPT, [path.stem for path in files])
        for path in files:
            with self.subTest(script=path.name):
                script = fake.load_script(path.stem)
                self.assertEqual(' '.join(word[0] for word in script.words), script.text)
                starts = [word[1] for word in script.words]
                self.assertEqual(starts, sorted(starts))
                self.assertTrue(all(start < end for _, start, end, _ in script.words))
                self.assertTrue(json.loads(path.read_text())['synthetic'])

    def test_a_script_is_named_never_a_path(self):
        for name in ('../secret', '/etc/passwd', 'Upper', '', 'a' * 65, None):
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    fake.load_script(name)

    def test_script_from_text_is_fixed_rules_only(self):
        first, again = fake.script_from_text('one three'), fake.script_from_text('one three')
        self.assertEqual(first, again)
        self.assertEqual(first.words, (('one', 300, 465, -0.05), ('three', 585, 860, -0.05)))


class VoiceTests(SimpleTestCase):
    """Who says each word of a visit is told only where the request asked for it: every other answer stays, to the byte,
    what it was."""

    def test_a_visits_script_names_who_says_each_word(self):
        script = fake.load_script('visit_short')
        self.assertEqual(len(script.voices), len(script.words))
        self.assertEqual(set(script.voices), {0, 1, 2})
        self.assertEqual(fake.script_of_lines([(0, 'one two'), (None, 'three')]).voices, (0, 0, None))
        self.assertEqual(fake.load_script('egd_short').voices, ())

    def test_the_answer_names_the_speakers_only_when_asked(self):
        script = fake.script_of_lines([(0, 'Good morning.'), (1, 'Morning.'), (None, 'Yes.')])
        request = request_of(10)
        asked = replace(request, fields=tuple(
            (name, 'true' if name == 'diarize' else value) for name, value in request.fields))
        self.assertNotEqual(asked.fields, request.fields)
        for behaviour in ('ok', 'event_tag'):
            with self.subTest(behaviour=behaviour):
                transport = fake.FakeTransport(behaviour, script=script, transcription_id='synthVOICES000000001')
                plain, told = (json.loads(transport.send(one).body) for one in (request, asked))
                self.assertFalse(any('speaker_id' in item for item in plain['words']))
                self.assertEqual([item['speaker_id'] for item in told['words'] if item['type'] == 'word'],
                                 ['speaker_0', 'speaker_0', 'speaker_1', None])
                self.assertEqual({**told, 'words': [{key: value for key, value in item.items() if key != 'speaker_id'}
                                                    for item in told['words']]}, plain)
                self.assertTrue(all('speaker_id' in item for item in told['words']))

    def test_one_persons_script_has_one_speaker(self):
        body = fake.vendor_body(fake.script_from_text('Only one person.'), duration_ms=9000, voices=True,
                                transcription_id='synthVOICES000000002')
        self.assertEqual({item['speaker_id'] for item in body['words']}, {'speaker_0'})


class ReplayTests(SimpleTestCase):
    def test_a_recorded_answer_replays_through_the_real_parser_and_calls_nothing(self):
        request = request_of()
        value = fake.vendor_body(fake.load_script('egd_short'), duration_ms=2000,
                                 transcription_id='synthREPLAY000000001')
        with tempfile.TemporaryDirectory() as folder:
            replay.record(folder, request.sha256, 200, json.dumps(value).encode())
            transport = replay.ReplayTransport(folder)
            outcome = elevenlabs.read(transport.send(request))
        self.assertEqual((outcome.state, outcome.transcription_id), (jobs.SUCCEEDED, 'synthREPLAY000000001'))
        self.assertEqual((transport.calls_vendor, transport.bills, transport.can_delete), (False, False, False))

    def test_a_missing_or_malformed_record_sends_nothing(self):
        request = request_of()
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(replay.ReplayTransport(folder).send(request).failure, contract.NOT_SENT)
            path = Path(folder) / f'{request.sha256}.json'
            for content in ('not json', '[]', '{"status": "200", "body_base64": ""}',
                            '{"status": 200, "body_base64": "!!!"}', '{"status": true, "body_base64": ""}'):
                with self.subTest(content=content):
                    path.write_text(content)
                    given = replay.ReplayTransport(folder).send(request)
                    self.assertEqual((given.failure, given.sent), (contract.NOT_SENT, False))
        self.assertEqual(replay.ReplayTransport('').send(request).failure, contract.NOT_SENT)
        self.assertEqual(replay.ReplayTransport('/nowhere').delete(elevenlabs.delete_request('synthREPLAY000000001'))
                         .failure, contract.NOT_SENT)


class EngineTests(SimpleTestCase):
    def test_each_mode_gives_its_engine(self):
        self.assertIsNone(client.engine('disabled'))
        with override_settings(SPEECH_FAKE_SCRIPT='egd_short'):
            made = client.engine('fake')
        self.assertIsInstance(made, fake.FakeTransport)
        self.assertEqual(made.script.name, 'egd_short')
        with override_settings(SPEECH_REPLAY_DIR='/nowhere'):
            self.assertIsInstance(client.engine('replay'), replay.ReplayTransport)
        from dictation.speech import transport
        self.assertIsInstance(client.engine('live'), transport.LiveTransport)
        with override_settings(SPEECH_MODE='disabled'):
            self.assertIsNone(client.engine())


@override_settings(DICTATION='on')
class BeforeSendHookTests(TestCase):
    """At the moment of sending, the run is `sending` and its `dictation.speech_sending` row exists."""

    def test_the_hook_sees_the_run_sending_and_its_row(self):
        workspace = ds.practice()
        _, membership = ds.reviewer(workspace)
        seen = {}

        def before_send(request):
            run = dm.DictationRun.objects.get(request_sha256=request.sha256)
            seen['state'] = run.state
            seen['reserved_before'] = run.worst_case_units is not None and run.created_at <= timezone.now()
            seen['rows'] = list(house.AuditEvent.objects.filter(event='dictation.speech_sending')
                                .values_list('data', flat=True))
            seen['run'] = str(run.pk)
        with speech.memory_store() as store:
            dictation, job = speech.recorded(membership, [speech.pcm(16_000)], store=store)
            transport = fake.FakeTransport(before_send=before_send)
            with mock.patch.object(client, 'engine', return_value=transport), \
                    mock.patch('dictation.sweeps.run', return_value={}):
                worker.tick(timezone.now(), engine=transport)
        self.assertEqual(seen['state'], dm.DictationRun.SENDING)
        self.assertTrue(seen['reserved_before'])
        self.assertEqual(len(seen['rows']), 1)
        self.assertEqual(seen['rows'][0]['run'], seen['run'])
        self.assertEqual(seen['rows'][0]['dictation'], str(dictation.pk))
        self.assertEqual(len(transport.sent), 1)
