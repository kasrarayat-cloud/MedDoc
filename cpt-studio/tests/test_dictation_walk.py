"""The Dictation page in a real browser against the real server: one doctor's whole way, from an empty list to a signed
document and its two files (tests/frontend/dictation_walk_browser.cjs).

Real here: the site's own pages, policy, sessions and static files (collected as the image is built), the recording as
the page's worklet makes it from Chromium's fake microphone, its upload, the dictation loop's own jobs, the review, the
acts, the signature, the printed files and the hand-off to coding. Recorded: what the speech service answers
(dictation.speech.replay) and what each agent answers (tests.dictation_agent_support). Nothing is sent anywhere;
synthetic data only.

LiveDictation is the harness; tests/test_dictation_page_browser.py drives its own scenarios with it. Both are skipped
where node or Playwright is not installed. CPT_STUDIO_LIVE_PORTS ('first-last') keeps the live server to a range of
ports; DICTATION_WALK_SHOTS names a folder for a picture of every screen.
"""
from __future__ import annotations

import array
import json
import math
import os
import shutil
import subprocess
import tempfile
import threading
import unittest
import wave
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.test import LiveServerTestCase, override_settings

from dictation import audio_store, library, worker
from dictation import models as dm
from dictation.speech import audio, elevenlabs, fake, replay
from studio import jobs as house_jobs
from tests import dictation_agent_support as agents
from tests import dictation_support as ds
from tests.test_session_news import _live_port, _playwright, _TheSiteItself

ROOT = Path(settings.BASE_DIR)
PASSWORD = 'synthetic-pass-123!'  # tests.dictation_support.account's
NAME = 'Dr Walk Synthetic'
TYPED = {'patient': 'ZZPATIENTZZ Synthetic', 'date_of_birth': '1970-01-01', 'date_of_service': '2027-01-14',
         'place_of_service': 'Synthetic Endoscopy Center', 'insurance': 'commercial',
         'referring_clinician': 'Dr Referring Example'}
WAV_SECONDS, WAV_RATE = 45, 48000


def synthetic_wav(path: Path) -> None:
    """Tones in syllable-like bursts at a voice's pitch, no voice: 16-bit mono, for Chromium's fake microphone."""
    turn = [math.sin(2 * math.pi * k / 4096) for k in range(4096)]
    frames = array.array('h')
    for n in range(WAV_SECONDS * WAV_RATE):
        t = n / WAV_RATE
        voice = 0.6 * turn[int(4096 * 140 * t) % 4096] + 0.3 * turn[int(4096 * 280 * t) % 4096]
        frames.append(int(11000 * max(0.0, turn[int(4096 * t / 0.21) % 4096]) ** 2 * voice))
    with wave.open(str(path), 'wb') as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(WAV_RATE)
        out.writeframes(frames.tobytes())


class LiveDictation(LiveServerTestCase):
    """The live site with Dictation on, and a browser script run against it."""

    host = '127.0.0.1'
    static_handler = _TheSiteItself
    maxDiff = None

    @classmethod
    def setUpClass(cls):
        if shutil.which('node') is None:
            raise unittest.SkipTest('no Playwright at any path: node is not installed')
        if not (Path(_playwright()) / 'package.json').exists():
            raise unittest.SkipTest(f'no Playwright at {_playwright()}')
        cls.port = _live_port()
        cls._tmp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        cls.root = Path(cls._tmp.name)
        for name in ('static', 'originals', 'state', 'speech'):
            (cls.root / name).mkdir()
        cls._settings = override_settings(
            STATIC_ROOT=cls.root / 'static', ORIGINALS_DIR=cls.root / 'originals', STATE_DIR=str(cls.root / 'state'),
            DICTATION='on', SYNTHETIC_ONLY=True, SPEECH_MODE='replay', SPEECH_REPLAY_DIR=str(cls.root / 'speech'))
        cls._settings.enable()
        synthetic_wav(cls.root / 'voice.wav')
        call_command('collectstatic', interactive=False, verbosity=0)
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls._settings.disable()
        cls._tmp.cleanup()

    def answer(self, question) -> dict:
        self.fail(f'the browser asked something this test does not answer: {question}')

    def drive(self, script, user, *, seconds=600, **given) -> dict:
        """What each STEP of tests/frontend/``script`` showed, by its name, and every request the page made of
        Dictation's routes ('requests'). ``answer`` answers what it asks; an error the page raised fails the test."""
        given = {'username': user.get_username(), 'typed': TYPED, 'wav': str(self.root / 'voice.wav'),
                 'shots': os.environ.get('DICTATION_WALK_SHOTS', ''), **given}
        env = {**os.environ, 'DICTATION_WALK_INPUT': json.dumps(given), 'DICTATION_WALK_PASSWORD': PASSWORD}
        shown = {}
        with tempfile.TemporaryFile(mode='w+', dir=self.root) as errors, subprocess.Popen(
                ['node', str(ROOT / 'tests' / 'frontend' / script), self.live_server_url], cwd=ROOT, env=env, text=True,
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=errors) as run:
            watchdog = threading.Timer(seconds, run.kill)
            watchdog.start()
            try:
                for line in run.stdout:
                    kind, _, rest = line.rstrip('\n').partition(' ')
                    if kind == 'ASK':
                        run.stdin.write(json.dumps(self.answer(json.loads(rest))) + '\n')
                        run.stdin.flush()
                    elif kind == 'STEP':
                        name, _, data = rest.partition(' ')
                        shown[name] = json.loads(data)
                    elif kind == 'ERROR':
                        self.fail(f'stopped after {list(shown)[-1:]}: {rest}')
                run.wait(timeout=60)
            finally:
                watchdog.cancel()
                if run.poll() is None:
                    run.kill()
            errors.seek(0)
            self.assertIn('seen', shown, f'ended after {list(shown)[-1:]}: {errors.read()[-2000:]}')
        seen = shown.pop('seen')
        self.assertEqual(seen['errors'], [], 'the page raised no error')
        return {**shown, 'requests': seen['requests']}


class SpokenDictation(LiveDictation):
    """What a browser script asks of the server besides (`ASK`): what the speech service answers for what was recorded
    (``HEARD``), and the dictation loop's jobs, one at a time."""
    HEARD = ''

    def answer(self, question):
        if question['ask'] == 'transcribe':
            self.record_the_speech_answer(question['id'])
        job = worker.claim_next()
        worker.run_job(job)
        job.refresh_from_db()
        self.assertEqual(job.state, dm.DictationJob.SUCCEEDED, job.kind)
        house_jobs.beat(name=worker.LOOP_BEAT)  # the page reads from it that the service is working
        return {'kind': job.kind}

    def record_the_speech_answer(self, dictation_id):
        """What the speech service answers for the recording as the server holds it."""
        dictation = dm.Dictation.objects.get(pk=dictation_id)
        pieces = dm.AudioSegment.objects.filter(dictation=dictation).order_by('index')
        self.pieces = len(pieces)
        recording = elevenlabs.audio_of(audio.build_wav([
            (piece.index, bytes(audio_store.read_segment(dictation, piece.stored_name, piece.sha256)))
            for piece in pieces]))
        words = self.HEARD.split(' ')
        each = (recording.duration_ms - 600) // len(words)
        body = fake.vendor_body(
            fake.Script(name='walk', text=self.HEARD, words=tuple(
                (word, 300 + at * each, 300 + at * each + each * 4 // 5, -0.05) for at, word in enumerate(words))),
            duration_ms=recording.duration_ms, transcription_id='synthWALK00000000001')
        replay.record(self.root / 'speech', elevenlabs.build(recording).sha256, 200, json.dumps(body).encode('utf-8'))


SAID = ' '.join(agents.SAID)
MISHEARD = SAID.replace('sessile polyp', 'sessle polyp', 1)
LINE = 'Average risk screening, no symptoms.'
SHAPE = 'Pedunculated'
COLUMN = 'Removed with'
CHANGE = 'Move the plan to the top'
HOLDS_MS = (17000, 3000)  # the first take ends in the recording's second piece


def moved_plan():
    """The note with the plan first and what the doctor changed by hand, as the correcting agent answers the change."""
    made = agents.note()
    indication, polyps, plan = made['sections']
    indication['lines'][0]['text'] = LINE
    polyps['rows'][1]['cells'][2] = SHAPE
    polyps['columns'][3] = COLUMN
    return {**made, 'sections': [plan, indication, polyps]}


class DictationWalkTests(SpokenDictation):
    HEARD = MISHEARD  # the words, one misheard
    ANSWERS = {agents.HEAR: [agents.heard()], agents.WRITE: [agents.wrong_note()],
               agents.CHECK: [{'findings': [agents.WRONG_SIZE]}, {'findings': [agents.WRONG_SIZE, agents.DOUBT]},
                              agents.NOTHING_WRONG, agents.NOTHING_WRONG],
               agents.FIX: [agents.wrong_note(), moved_plan()]}

    def test_a_doctor_dictates_reads_the_document_corrects_it_asks_for_a_change_signs_and_takes_both_files(self):
        practice = ds.practice()
        user, _ = ds.member(practice)  # no name to print yet: the page asks for it
        with agents.answering(self.ANSWERS) as given:
            shown = self.drive('dictation_walk_browser.cjs', user, name=NAME, said=SAID, holds=HOLDS_MS, shape=SHAPE,
                               column=COLUMN, line=LINE, change=CHANGE)
        dictation = dm.Dictation.objects.get()
        requests = shown['requests']
        self.assertEqual({request['status'] for request in requests}, {200, 201})
        self.assertEqual({name: wide for name, wide in shown['wide'].items() if wide}, {}, 'every screen fits a phone')
        self.assertEqual(set(shown['wide']), {'list', 'form', 'words', 'writing', 'review', 'row', 'columns', 'line',
                                              'changed since', 'changed', 'box', 'signed'})

        # dictated with Automatic, the words corrected by hand
        self.assertEqual(shown['list'], ['Nothing to finish.', 'No signed documents yet.'])
        self.assertEqual(shown['form']['signer'], NAME)
        self.assertEqual(shown['form']['chosen'], ['auto', 'Automatic (heard from what you say)'])
        self.assertTrue(shown['form']['lines'])
        [start] = [request['body'] for request in requests
                   if (request['method'], request['path']) == ('POST', '/api/dictations')]
        self.assertIs(start['auto'], True)
        self.assertNotIn('template_id', start)
        self.assertEqual(self.pieces, 2)
        self.assertEqual(shown['words']['machine'], MISHEARD)
        self.assertEqual(dictation.transcripts.get(kind=dm.TranscriptVersion.DOCTOR).text, SAID)

        # written step by step, and what the check found drawn beside it
        checking = 'Checking it against your words'
        self.assertEqual(shown['steps'], ['Working out what kind of document this is', 'Writing the document', checking,
                                          'Correcting it', checking])
        review = shown['review']
        kind = library.find(dictation.template_id).name
        self.assertEqual((review['kind'], review['title']), (kind, 'Colonoscopy Report'))
        self.assertEqual(review['findings'], [agents.WRONG_SIZE['note'], agents.DOUBT['note']])
        self.assertEqual(review['rows'], [['Ascending colon', '16 mm', 'Sessile', 'Cold snare'],
                                          ['Sigmoid colon', '4 mm', '', 'Cold forceps']])
        self.assertEqual((review['can_sign'], review['open']), (False, ['2 things to check']))
        checked = shown['checked']
        self.assertEqual((checked['box'], checked['done']), ('edit2', 'Checked against your words before you changed it.'))
        self.assertEqual(checked['rows'], [['Ascending colon', '6 mm', 'Sessile', 'Cold snare'],
                                           ['Sigmoid colon', '4 mm', SHAPE, 'Cold forceps']])
        self.assertEqual((checked['can_sign'], checked['findings'], checked['open']), (True, [], []))
        self.assertEqual((review['columns'][3], checked['columns']), ('Removal', ['Location', 'Size', 'Shape', COLUMN]))

        # what the doctor had changed, read by the check they asked for beside Sign
        again = shown['again']
        self.assertEqual(' '.join(again['offer'].split()), 'You changed it after the check. Check again')
        self.assertEqual((again['steps'], again['offered'], again['done']), ([checking], False, 'Checked against your words.'))
        self.assertEqual((again['can_sign'], again['rows'], again['columns']), (True, checked['rows'], checked['columns']))
        for words in (LINE, SHAPE, COLUMN):
            self.assertIn(words, given.read_by(agents.CHECK)[2])

        # the change asked for in words, made on the document as the doctor had left it
        asked = given.read_by(agents.FIX)[-1]
        for words in (LINE, SHAPE, COLUMN, CHANGE):
            self.assertIn(words, asked)
        change = shown['change']
        self.assertEqual(change['steps'], ['Making your change', checking])
        self.assertEqual(change['said'], [f'You asked: {CHANGE}', 'What changed is marked “Changed” below.'])
        self.assertEqual(change['tags'], ['Changed'])  # the plan, which stands elsewhere; nothing else moved
        self.assertEqual([heading.lower() for heading in change['headings']], ['plan', 'indication', 'polyps'])
        self.assertEqual((change['columns'], change['rows']), (checked['columns'], checked['rows']))

        # signed: the drawing on the screen, its files and its coding
        self.assertIn(f'You sign as {NAME}. The document: {kind}, for ZZPATIENTZZ Synthetic', shown['box'])
        [sign] = [request['body'] for request in requests if request['path'].endswith('/sign')]
        signature = dm.NoteSignature.objects.get(dictation=dictation)
        self.assertEqual(signature.shown_sha256, sign['shown_sha256'])
        self.assertLess(signature.text.lower().index('repeat colonoscopy'), signature.text.index(LINE))
        self.assertIn(SHAPE, signature.text)
        self.assertIn(COLUMN, signature.text)
        self.assertNotIn('16 mm', signature.text)
        self.assertEqual(shown['files'], {file.download_name: file.sha256 for file in signature.files.all()})
        self.assertEqual(shown['signed']['title'], kind)
        self.assertEqual(shown['signed']['coded'], f'/#doc/{dictation.link.revision.encounter_id}')
        self.assertTrue(shown['signed']['at'].startswith('Signed'))
        self.assertEqual(shown['list-signed'], [[str(dictation.pk), 'Signed']])
