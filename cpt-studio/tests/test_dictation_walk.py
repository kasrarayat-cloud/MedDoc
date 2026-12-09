"""Dictation Studio's browser walk, the build plan's G7, through the real lanes and the shipped page in a real browser
(laneINT2's walk repair, WALK-REPAIR.md; DICT-R-1 to DICT-R-8). SPEC 1 (what the doctor sees), 3.2-3.9 and 5.5 lens 1:
"what the doctor saw is what is signed, coded and printed".

DictationWalkTests drives the live application in Chromium (tests/frontend/dictation_walk_browser.cjs): its own
templates, sessions and policy, its static files collected with the manifest storage the image builds with and served by
WhiteNoise in its own middleware, lane A's routes on the site's URLconf. Chromium's fake microphone plays a synthetic WAV
this test writes (speech-like tones, no voice); the page records it through its own worklet and uploads it. Lane W's
transcription stage and lane T's note-writing stage run on lane W's own jobs (dictation.worker.claim_next and run_job),
here, when the walk asks: SPEECH_MODE replay (the answer recorded under the sha256 of the request lane W builds from the
stored segments: synthetic words, timed across the recording) and NOTE_MODE replay (dictation.note.replay_answers'
hand-written colonoscopy answer). No vendor and no AI service is called; every run records nothing sent.

What the walk holds, each step's request answered 200 or 201 by the real server:
- the list, the start, the segments (each segment's own offsets, DICT-R-7, as lane W reads them back), Finish, the
  transcription, the words screen (lane A's audio parts played, a word tapped at lane W's own times), the confirmation
  (lane A's body, DICT-R-8), the note, every open part acted on by the page's own buttons, the Sign, the signed screen,
  both downloads as the browser saved them, the list again, and a second dictation discarded;
- byte for byte, as tests/test_dictation_sign_path.py holds the same path: the lines the browser rendered are the review
  payload's lines; joined by LF they are its shown text, whose sha256 the page's Sign carried and the signature stores
  (N12); the signed text is the rendered text less its two identity lines, a line end and lane R's signature line; the
  coded document is the signed text (N13); both downloaded files are the stored files, the Word file's paragraphs and
  the PDF's text the signed lines (DICT-R-6);
- the refusals a doctor can meet on the way, each answered with its sentence shown on the page and nothing written: a
  name to print that is his sign-in name (400), words confirmed empty (400), a typed answer saved with nothing typed
  (409), and a Sign made after another tab of his changed the note (409 changed);
- lane B's B2, A7 (BUILD-PLAN 2.2, 4.1, 4.4; the lead's D777): every walk's Dictate screen opens in Auto, the picker's
  first choice, with Auto's two lines and no section cue; a walk by hand chooses its type there (its start the one it
  always sent, and no banner on its note), and AutoWalkTests never chooses one (its start lane A's Auto body).
It is skipped where node or Playwright is not installed, the reason beginning 'no Playwright at' (as
tests/test_session_news.py's). CPT_STUDIO_LIVE_PORTS ('first-last') keeps the live server to a range of ports. Synthetic
data only; nothing beyond 127.0.0.1.
"""
from __future__ import annotations

import array
import base64
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
import threading
import unittest
from unittest import mock
import wave
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.test import LiveServerTestCase, override_settings

from dictation import audio_store, library, worker
from dictation import models as dm
from dictation.note import compose, replay_answers
from dictation.render import note_document, note_docx, note_pdf
from dictation.speech import audio, elevenlabs, fake, replay
from studio import models as house
from studio.fable import document as fable_document
from tests import dictation_line_check as lc
from tests import dictation_support as ds
from tests import dictation_template_fixtures as template_fixtures
from tests import test_dictation_sign_path as sign_path
from tests.support import rounds as r
from tests.test_session_news import _TheSiteItself, _live_port, _playwright

ROOT = Path(settings.BASE_DIR)
DRIVER = ROOT / 'tests' / 'frontend' / 'dictation_walk_browser.cjs'
CONTRACT = sign_path.CONTRACT
PASSWORD = 'synthetic-pass-123!'  # tests.dictation_support.account's
NAME = sign_path.NAME  # 'Dr Walk Synthetic': the sign path test's signature line pattern names it
PLACE = 'Synthetic Endoscopy Center Two'
ANSWER = sign_path.TYPED
TYPED = {'patient': 'ZZPATIENTZZ Synthetic', 'date_of_birth': '1970-01-01', 'date_of_service': '2027-01-14',
         'place_of_service': 'Synthetic Endoscopy Center', 'insurance': 'commercial',
         'referring_clinician': 'Dr Referring Example'}
CONFIRMED = replay_answers.confirmed_text('colonoscopy')
# what the replayed speech answer says: the replayed colonoscopy with one word misheard, which the doctor fixes by typing
MACHINE = CONFIRMED.replace('to the cecum,', 'to the secum,', 1)
TRANSCRIPTION_ID = 'synthWALK00000000001'
HOLDS_MS = (17000, 6000)  # take 1 is released in segment 2 (past 15 s of kept audio); take 2 is pressed there
TAP = 5  # the word the walk taps on the words screen
WAV_SECONDS = 45
WAV_RATE = 48000
WALK_SECONDS = 900


def route(name):
    return next(item for item in CONTRACT['routes'] if item['name'] == name)


def synthetic_wav(path: Path, seconds=WAV_SECONDS, rate=WAV_RATE):
    """A speech-like synthetic WAV (tones at a voice's pitch in syllable-like bursts; no voice, nothing real), 16-bit
    mono, as Chromium's fake microphone plays a file."""
    table = [math.sin(2 * math.pi * k / 4096) for k in range(4096)]
    frames = array.array('h')
    for n in range(int(seconds * rate)):
        t = n / rate
        syllable = table[int(4096 * t / 0.21) % 4096]
        voice = (0.5 * table[int(4096 * 140 * t) % 4096] + 0.25 * table[int(4096 * 280 * t) % 4096]
                 + 0.12 * table[int(4096 * 560 * t) % 4096])
        frames.append(int(0.35 * 32767 * max(0.0, syllable) ** 2 * voice))
    with wave.open(str(path), 'wb') as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes(frames.tobytes())


class DictationWalkTests(LiveServerTestCase):
    """G7 in Chromium: one doctor dictates, confirms, acts on every open part, signs and downloads; then discards a
    second dictation (tests/frontend/dictation_walk_browser.cjs). The dictation is the class's: a gastroenterology
    practice's colonoscopy here (replay_answers.FIXED['colonoscopy']); OrthopedicWalkTests walks another category's
    own template the same way (D562)."""

    host = '127.0.0.1'
    static_handler = _TheSiteItself
    maxDiff = None
    FIXTURE_NAME = 'colonoscopy'
    FIXTURE = replay_answers.FIXED['colonoscopy']
    TITLE = 'Colonoscopy'  # the template's picker title, as the page names the dictation
    MISHEARD = ('to the cecum,', 'to the secum,')  # the one word the speech answer mishears and the doctor fixes
    KEPT = 'the record number is nine nine one.'  # the identifier the doctor puts back, or None
    confirmed = CONFIRMED
    machine = MACHINE
    # lane B's B2, A7: what a walk chooses at the Dictate screen (by hand its template; AutoWalkTests 'auto'), the
    # page's name for the dictation until its note is written (a walk by hand: its type's title from the start), the
    # Sign box's first words, the review's note-type banner (none by hand), the start's keys and the runs it makes
    CHOICE = None
    TITLE_BEFORE = None
    SIGN_BOX = 'Sign this note for ZZPATIENTZZ Synthetic'
    BANNER = None
    START_KEYS = ['client_key', 'template_id', 'template_version', 'typed', 'synthetic_attestation', 'mic_settings']
    RUNS = (dm.DictationRun.TRANSCRIBE, dm.DictationRun.WRITE_NOTE, dm.DictationRun.CHECK_LINES)

    @classmethod
    def store_answers(cls, directory):
        """The note writer's replayed answers, stored under the sha256 of the requests the stage will build."""
        replay_answers.store_all(directory)

    @classmethod
    def make_practice(cls):
        return ds.practice()

    @classmethod
    def setUpClass(cls):
        if shutil.which('node') is None:
            raise unittest.SkipTest('no Playwright at any path: node is not installed')
        if not (Path(_playwright()) / 'package.json').exists():
            raise unittest.SkipTest(f'no Playwright at {_playwright()}')
        cls.port = _live_port()
        cls._tmp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        root = Path(cls._tmp.name)
        for name in ('static', 'originals', 'state', 'speech', 'note', 'audio'):
            (root / name).mkdir()
        cls.root = root
        cls._settings = override_settings(
            STATIC_ROOT=root / 'static', ORIGINALS_DIR=root / 'originals', STATE_DIR=str(root / 'state'),
            DICTATION='on', SYNTHETIC_ONLY=True, SPEECH_MODE='replay', SPEECH_REPLAY_DIR=str(root / 'speech'),
            NOTE_MODE='replay', NOTE_REPLAY_DIR=str(root / 'note'), FILES_ENCRYPTION='off', FILES_KEK_FILE='')
        cls._settings.enable()
        cls.store_answers(root / 'note')
        call_command('collectstatic', interactive=False, verbosity=0)  # the manifest storage, as the image is built
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls._settings.disable()
        cls._tmp.cleanup()

    # --- the worker's part, when the walk asks -----------------------------------------------------------------------
    def transcribe(self, dictation_id):
        """Lane W's transcription stage on lane W's own job, SPEECH_MODE replay: the answer recorded under the sha256 of
        the request lane W builds from the stored segments (dictation.worker's WAV, dictation.speech.elevenlabs.build),
        synthetic words timed across the recording, in the vendor's own JSON (dictation.speech.fake.vendor_body)."""
        dictation = dm.Dictation.objects.get(pk=dictation_id)
        self.assertEqual(dictation.state, dm.Dictation.TRANSCRIBING)
        rows = list(dm.AudioSegment.objects.filter(dictation=dictation).order_by('index'))
        wav = audio.build_wav([(row.index, bytes(audio_store.read_segment(dictation, row.stored_name, row.sha256)))
                               for row in rows])
        recording = elevenlabs.audio_of(wav)
        request = elevenlabs.build(recording)
        words = self.machine.split(' ')
        span = (recording.duration_ms - 600) / len(words)
        script = fake.Script(name='walk', text=self.machine, words=tuple(
            (word, 300 + int(k * span), 300 + int(k * span + 0.8 * span), -0.05) for k, word in enumerate(words)))
        body = fake.vendor_body(script, duration_ms=recording.duration_ms, transcription_id=TRANSCRIPTION_ID)
        replay.record(self.root / 'speech', request.sha256, 200, json.dumps(body).encode('utf-8'))
        job = worker.claim_next()
        self.assertEqual((str(job.dictation_id), job.kind), (dictation_id, dm.DictationJob.TRANSCRIBE))
        self.assertEqual(worker.run_job(job), dm.DictationJob.SUCCEEDED)
        dictation.refresh_from_db()
        self.assertEqual(dictation.state, dm.Dictation.TRANSCRIBED)
        self.recording = {'request': request.sha256, 'duration_ms': recording.duration_ms}
        return {'state': dictation.state, 'duration_ms': recording.duration_ms}

    def write(self, dictation_id):
        """Lane T's write_note stage on lane W's own job, NOTE_MODE replay (the hand-written colonoscopy answer)."""
        job = worker.claim_next()
        self.assertEqual((str(job.dictation_id), job.kind), (dictation_id, dm.DictationJob.WRITE_NOTE))
        self.assertEqual(worker.run_job(job), dm.DictationJob.SUCCEEDED)
        dictation = dm.Dictation.objects.get(pk=dictation_id)
        self.assertEqual(dictation.state, dm.Dictation.REVIEW)
        return {'state': dictation.state}

    def snapshot(self, dictation_id=None):
        """What any refusal must leave as it was: every row an act writes, and the audit rows."""
        dictation = dm.Dictation.objects.filter(pk=dictation_id).first() if dictation_id else None
        return {
            'state': dictation.state if dictation else None,
            'print_names': list(dm.PrintName.objects.order_by('id').values_list('name', flat=True)),
            'transcripts': list(dm.TranscriptVersion.objects.order_by('id').values_list('kind', flat=True)),
            'jobs': list(dm.DictationJob.objects.order_by('id').values_list('kind', flat=True)),
            'edits': dm.NoteEdit.objects.count(), 'decisions': dm.NoteDecision.objects.count(),
            'drafts': dm.NoteDraft.objects.count(), 'signatures': dm.NoteSignature.objects.count(),
            'files': dm.NoteFile.objects.count(), 'links': dm.DictationLink.objects.count(),
            'encounters': house.Encounter.objects.count(),
            'audit': list(house.AuditEvent.objects.filter(event__startswith='dictation.').order_by('created_at', 'id')
                          .values_list('event', flat=True)),
        }

    def answer(self, question, snapshots):
        if question['ask'] == 'transcribe':
            return self.transcribe(question['id'])
        if question['ask'] == 'write':
            return self.write(question['id'])
        if question['ask'] == 'check':  # D609: Sign's first step, the check of the chosen lines (replay: they agree)
            dictation = dm.Dictation.objects.get(pk=question['id'])
            return {'state': lc.run_queued(dictation),
                    'line_check': compose.review_payload(dictation)['line_check']}
        if question['ask'] == 'snapshot':
            taken = self.snapshot(question.get('id'))
            snapshots[question['label']] = taken
            return taken
        self.fail(f'the walk asked something this test does not answer: {question}')

    def run_walk(self, user):
        wav = self.root / 'audio' / 'walk.wav'
        synthetic_wav(wav)
        given = {'username': user.get_username(), 'name': NAME, 'wav': str(wav),
                 'template': self.CHOICE or self.FIXTURE.template[0], 'typed': TYPED, 'holds': HOLDS_MS, 'tap': TAP,
                 'confirmed': self.confirmed, 'answer': ANSWER, 'place': PLACE}
        env = {**os.environ, 'DICTATION_WALK_INPUT': json.dumps(given), 'DICTATION_WALK_PASSWORD': PASSWORD}
        steps, snapshots = {}, {}
        with tempfile.TemporaryFile(mode='w+', dir=self.root) as errors:
            walk = subprocess.Popen(['node', str(DRIVER), self.live_server_url], cwd=ROOT, env=env, text=True,
                                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=errors)
            watchdog = threading.Timer(WALK_SECONDS, walk.kill)
            watchdog.start()
            try:
                for line in walk.stdout:
                    kind, _, rest = line.rstrip('\n').partition(' ')
                    if kind == 'ASK':
                        walk.stdin.write(json.dumps(self.answer(json.loads(rest), snapshots)) + '\n')
                        walk.stdin.flush()
                    elif kind == 'STEP':
                        name, _, data = rest.partition(' ')
                        steps[name] = json.loads(data)
                    elif kind == 'DONE':
                        break
                    elif kind == 'ERROR':
                        errors.seek(0)
                        self.fail(f'the walk stopped at {list(steps)[-1:]}: {rest}\n{errors.read()[-3000:]}')
                walk.stdin.close()
                walk.wait(timeout=120)
            finally:
                watchdog.cancel()
                if walk.poll() is None:
                    walk.kill()
                    walk.wait()
            errors.seek(0)
            self.assertIn('log', steps, f'the walk ended early, after {list(steps)}: {errors.read()[-3000:]}')
        return steps, snapshots

    # --- the walk -----------------------------------------------------------------------------------------------------
    def test_a_doctor_dictates_confirms_acts_on_every_part_signs_and_downloads_through_the_real_lanes(self):
        practice = self.make_practice()
        user, _ = ds.member(practice)  # no name to print yet: the page asks for it
        steps, snapshots = self.run_walk(user)
        log = steps['log']
        dictation = dm.Dictation.objects.get(pk=steps['recorded']['id'])
        self.assertEqual(log['errors'], [], 'the page raised no error')
        self.assertTheDictateScreenOpenedInAuto(steps, log['requests'])

        self.assertEveryRequestAnsweredAsDesigned(log['requests'], dictation)
        self.assertTheRefusalsWroteNothing(steps, snapshots)
        self.assertTheRecordingMetLaneAAndLaneW(log['requests'], dictation)
        self.assertTheWordsWerePlayedAndConfirmed(steps, dictation)
        self.assertTheNoteWasActedOnAndShownByteForByte(steps, dictation)
        self.assertShownSignedCodedPrintedAndDownloaded(steps, dictation, practice)
        self.assertTheListsAndTheDiscard(steps, log, dictation)
        self.assertNothingWasSentToAVendor()
        signature = dm.NoteSignature.objects.get(dictation=dictation)
        print('DICTATION-WALK ' + json.dumps({  # numbers and sha256 values only: the run's evidence in its log
            'segments': list(dm.AudioSegment.objects.filter(dictation=dictation).order_by('index').values_list(
                'index', 'size', 'presses', 'prerolls', 'releases')),
            'take_starts_ms': list(worker.take_starts_ms(dictation)), 'speech_request': self.recording['request'],
            'acts': len([act for act in steps['acts']['acts'] if not act.get('refused')]),
            'refused': [entry['status'] for entry in log['requests'] if (entry['status'] or 0) >= 400],
            'shown_sha256': signature.shown_sha256, 'text_sha256': signature.text_sha256,
            'files': {row.fmt: row.sha256 for row in dm.NoteFile.objects.filter(signature=signature)},
            'requests': len(log['requests'])}, sort_keys=True), flush=True)

    def assertTheDictateScreenOpenedInAuto(self, steps, requests):
        """Lane B's B2, A7 (BUILD-PLAN 2.2; the lead's D777 Q1): the Dictate screen opened in Auto - the picker's first
        choice, selected, the note types after it - with Auto's two lines (dictation/page.py's) and no section cue; and
        each start carried what was chosen there: a walk by hand its type, as it always did; an Auto walk none."""
        from dictation import page as dictation_page
        opened = steps['dictate']
        self.assertEqual(opened['chosen'], 'auto')
        self.assertEqual(opened['options'][0], ['auto', 'Auto: chosen from what you say'])
        self.assertEqual([value for value, _ in opened['options'][1:]],
                         [record.id for record in library.enabled_templates(self.FIXTURE.category)])
        self.assertEqual(opened['lines'], list(dictation_page.AUTO_LINES))
        self.assertEqual(opened['cues'], [])
        starts = [entry['json'] for entry in requests
                  if entry['method'] == 'POST' and entry['path'] == '/api/dictations']
        self.assertEqual(len(starts), 2, 'the walk\'s dictation and the one it discards')
        for start in starts:
            self.assertEqual(list(start), self.START_KEYS)

    def assertEveryRequestAnsweredAsDesigned(self, requests, dictation):
        """Every request answered 200 or 201, but exactly the four refusals the walk makes, each where it is made."""
        refused = [(entry['method'], re.sub(r'[0-9a-f-]{36}', '<id>', entry['path']), entry['status'])
                   for entry in requests if entry['status'] is None or entry['status'] >= 400]
        self.assertEqual([entry['status'] for entry in requests if entry['path'] == '/login/' and entry['method'] == 'POST'],
                         [302], 'signed in')
        self.assertEqual(refused, [('POST', '/api/dictation-print-name', 400), ('POST', '/api/dictations/<id>/transcript', 400),
                                   ('POST', '/api/dictations/<id>/note', 409), ('POST', '/api/dictations/<id>/sign', 409)])
        # the two files are browser navigations: each answered 200 and became a download, which the browser reports as
        # the navigation aborted (its bytes are read below, as saved)
        files = [(entry['path'].rsplit('/', 1)[-1], entry['status'], entry.get('failed')) for entry in requests
                 if '/files/' in entry['path']]
        self.assertEqual(files, [('pdf', 200, 'net::ERR_ABORTED'), ('docx', 200, 'net::ERR_ABORTED')])
        self.assertFalse([entry for entry in requests if entry.get('failed') and '/files/' not in entry['path']])
        made = {}
        for entry in requests:
            key = (entry['method'], re.sub(r'[0-9a-f-]{36}', '<id>', re.sub(r'\?part=\d+$', '?part=<n>', entry['path'])))
            made.setdefault(key, set()).add(entry['status'])
        for key, statuses in {
            ('GET', '/api/dictations'): {200}, ('POST', '/api/dictations'): {201},
            ('POST', '/api/dictations/<id>/segments'): {201}, ('POST', '/api/dictations/<id>/finish'): {200},
            ('GET', '/api/dictations/<id>'): {200}, ('GET', '/api/dictations/<id>/audio?part=<n>'): {200},
            ('POST', '/api/dictations/<id>/transcript'): {201, 400}, ('POST', '/api/dictations/<id>/note'): {200, 409},
            ('POST', '/api/dictations/<id>/sign'): {200, 409}, ('POST', '/api/dictations/<id>/discard'): {200},
            ('POST', '/api/dictations/<id>/check-lines'): {200},
            ('POST', '/api/dictation-print-name'): {200, 400},
        }.items():
            with self.subTest(request=key):
                self.assertEqual(made.get(key), statuses)

    def assertTheRefusalsWroteNothing(self, steps, snapshots):
        sentences = CONTRACT['sentences']
        self.assertEqual(steps['name-refused']['text'], sentences['print_name_username'])
        self.assertEqual(steps['words-refused']['text'], sentences['words_required'])
        refused_act = next(act for act in steps['acts']['acts'] if act.get('refused'))
        self.assertEqual((refused_act['status'], refused_act['text']), (409, 'Type the text, or choose another action.'))
        self.assertEqual((steps['sign-refused']['edited'], steps['sign-refused']['status']), (200, 409))
        self.assertEqual(steps['sign-refused']['text'],
                         'The note changed since this page loaded. Reload the page and check it again.')
        for label in ('name-refused', 'words-refused', 'act-refused', 'sign-refused'):
            with self.subTest(refusal=label):
                self.assertEqual(snapshots[f'{label}-after'], snapshots[f'{label}-before'], 'a refusal writes nothing')

    def assertTheRecordingMetLaneAAndLaneW(self, requests, dictation):
        """The segments lane A stored hold each segment's own offsets (DICT-R-7), as the page sent them; lane W reads the
        second take's start from them, and the transcript's segments follow that press."""
        uploads = [entry for entry in requests if entry['path'].endswith('/segments')]
        self.assertEqual([int(entry['headers']['x-dictation-segment']) for entry in uploads], [1, 2])
        rows = list(dm.AudioSegment.objects.filter(dictation=dictation).order_by('index'))
        offsets = lambda text: [int(item) for item in text.split(',')] if text else []  # noqa: E731
        for entry, row in zip(uploads, rows):
            samples = row.size // 2
            self.assertEqual((row.presses, row.prerolls, row.releases),
                             (entry['headers']['x-dictation-presses'], entry['headers']['x-dictation-prerolls'],
                              entry['headers']['x-dictation-releases']))
            self.assertTrue(all(at < samples for at in offsets(row.presses)), row.presses)
            self.assertTrue(all(at <= samples for at in offsets(row.releases)), row.releases)
        one, two = rows
        self.assertEqual((len(offsets(one.presses)), len(offsets(one.releases))), (1, 0), 'take 1 pressed in segment 1')
        self.assertEqual((len(offsets(two.presses)), len(offsets(two.releases))), (1, 2),
                         'take 1 released, take 2 pressed and released, in segment 2')
        second_start = one.size // 2 + offsets(two.presses)[0] - offsets(two.prerolls)[0]
        self.assertEqual(worker.take_starts_ms(dictation), (second_start * 1000 // audio.RATE,))
        machine = dm.TranscriptVersion.objects.get(dictation=dictation, kind=dm.TranscriptVersion.MACHINE)
        boundary = next(word for word in machine.words if word['start_ms'] >= second_start * 1000 // audio.RATE)
        self.assertIn(boundary['char_start'], [segment['char_start'] for segment in machine.segments],
                      'the machine transcript starts a segment at the second press')
        self.assertEqual(dictation.segment_count, 2)
        self.assertEqual(dictation.byte_total, sum(row.size for row in rows))

    def assertPlayedWhole(self, played, dictation):
        """Play all: from 0, for the whole decoded recording (the browser decodes it at its own rate, so its length is
        the stored WAV's to within a millisecond or two)."""
        offset, length, buffer = played
        self.assertEqual((offset, length), (0, buffer))
        self.assertAlmostEqual(length, dictation.audio_ms / 1000, delta=0.003)

    def assertTheWordsWerePlayedAndConfirmed(self, steps, dictation):
        words = steps['words']
        machine = dm.TranscriptVersion.objects.get(dictation=dictation, kind=dm.TranscriptVersion.MACHINE)
        started = steps['log']['answers']['detail']['transcribed']['times']['started']
        self.assertEqual(words['subtitle'], f'{self.TITLE_BEFORE or self.TITLE} - {started}')
        self.assertEqual(words['buttons'], self.machine.split(' '))
        self.assertPlayedWhole(words['play_all'], dictation)
        tapped = [word for word in machine.words if word['kind'] == 'word'][TAP]
        start, end = max(0, tapped['start_ms'] / 1000 - 0.5), tapped['end_ms'] / 1000 + 0.5
        self.assertEqual([round(value, 3) for value in words['tap'][:2]], [round(start, 3), round(end - start, 3)],
                         'a tapped word plays from half a second before it, at lane W\'s own times')
        doctor = dm.TranscriptVersion.objects.get(dictation=dictation, kind=dm.TranscriptVersion.DOCTOR)
        self.assertEqual(doctor.text, self.confirmed)
        confirmed = house.AuditEvent.objects.get(event='dictation.transcript_confirmed')
        self.assertEqual((confirmed.data['words_changed'], confirmed.data['plays']), (1, 1),
                         'one word fixed; the one tap, as the page counted it')
        self.assertEqual(steps['writing'], {'progress': 'Writing the note', 'title': self.TITLE_BEFORE or self.TITLE})

    def assertTheNoteWasActedOnAndShownByteForByte(self, steps, dictation):
        first = steps['note']
        self.assertEqual(first['type'], self.BANNER, 'the note-type banner: an Auto dictation\'s alone (lane B\'s A7)')
        self.assertGreater(first['open_count'], 0)
        self.assertEqual(first['open'], str(first['open_count']))
        self.assertPlayedWhole(first['play_all'], dictation)
        doctor = dm.TranscriptVersion.objects.get(dictation=dictation, kind=dm.TranscriptVersion.DOCTOR)
        positions = first['entry']['positions']
        start = max(0, doctor.words[positions[0]]['start_ms'] / 1000 - 0.5)
        end = doctor.words[positions[-1]]['end_ms'] / 1000 + 0.5
        self.assertEqual([round(value, 3) for value in first['entry']['play'][:2]], [round(start, 3), round(end - start, 3)],
                         'an entry plays from lane A\'s confirmed words\' times')
        acts = steps['acts']
        self.assertIsNone(acts['ask'])
        taken = [act for act in acts['acts'] if not act.get('refused')]
        self.assertGreaterEqual(len(taken), first['open_count'])
        for act in taken:
            with self.subTest(act=act['dataset']):
                self.assertEqual(act['status'], 200)
                self.assertLess(act['open_after'], act['open_before'])
        # D609: every fixed line he chose by one click was marked as his, the one-click buttons named their lines, and
        # Sign's first step checked them - read only meanwhile, the check's end opening the Sign box
        checked = steps['checked']
        self.assertEqual((checked['status'], checked['sign_disabled'], checked['text']), (200, True,
                                                                                          'Checking the lines you chose against your dictation…'))
        self.assertGreater(checked['chosen'], 0, 'the acts chose at least one fixed line')
        # a one-click button names its line: "Add: <line>", or on a question he answered "Instead: <line>" (the attack's F3)
        self.assertTrue(all(label.startswith(('Add: ', 'Instead: ')) or label == 'Type it' for label in checked['fact_buttons']),
                        checked['fact_buttons'])
        self.assertTrue(any(label.startswith('Add: ') for label in checked['fact_buttons']), checked['fact_buttons'])
        self.assertEqual(checked['ran'], {'state': dm.DictationJob.SUCCEEDED,
                                          'line_check': {'state': 'done', 'lines': checked['chosen'],
                                                         'checked': checked['chosen']}})
        self.assertTrue(checked['box'].startswith(self.SIGN_BOX), checked['box'])
        # what the browser rendered is the payload's lines, the shown text and its sha256 (DICT-R-3, DICT-R-4)
        final = steps['drawn']
        note = final['review']
        self.assertEqual(r.scan_customer().shape_problems(note, {'ref': 'review'}, types=CONTRACT['types']), [])
        self.assertEqual(final['lines'], [line['text'] for line in note['lines']])
        self.assertEqual('\n'.join(final['lines']), note['shown_text'])
        self.assertEqual(hashlib.sha256('\n'.join(final['lines']).encode('utf-8')).hexdigest(), note['shown_sha256'])
        self.assertEqual((note['open_count'], note['can_sign']), (0, True))
        self.assertIn(f'Place of service: {PLACE}', final['lines'], 'the other tab\'s change, read again after the refusal')
        self.assertNotIn(f'Place of service: {PLACE}', steps['sign-refused']['stale_lines'])
        self.assertEqual(steps['sign-refused']['sign_box'],
                         f'{self.SIGN_BOX}, born 1 Jan 1970, as {NAME}? It will be printed as PDF '
                         'and Word and sent for coding.')

    def assertShownSignedCodedPrintedAndDownloaded(self, steps, dictation, practice):
        final = steps['drawn']
        lines = final['lines']
        signature = dm.NoteSignature.objects.get(dictation=dictation)
        sign = next(entry for entry in steps['log']['requests'] if entry['path'].endswith('/sign') and entry['status'] == 200)
        refused = next(entry for entry in steps['log']['requests'] if entry['path'].endswith('/sign') and entry['status'] == 409)
        # N12: each Sign carried the sha256 of the text drawn when it was pressed; the signature stores the one signed
        self.assertEqual(refused['json'], {'shown_sha256': steps['sign-refused']['stale_sha256']})
        self.assertEqual(sign['json'], {'shown_sha256': hashlib.sha256('\n'.join(lines).encode('utf-8')).hexdigest()})
        self.assertEqual(signature.shown_sha256, sign['json']['shown_sha256'])
        identity, rest = lines[:2], lines[2:]
        self.assertEqual(identity, ['Patient: ZZPATIENTZZ Synthetic', 'Date of birth: 1 Jan 1970'])
        template = library.load(*self.FIXTURE.template)
        self.assertEqual(rest[:6], [template.print_title, 'Date of service: 14 Jan 2027', f'Place of service: {PLACE}',
                                    f'{template.clinician_label}: {NAME}', 'Referring clinician: Dr Referring Example',
                                    ''])
        signed = signature.text
        signature_line = signed.split('\n')[-1]
        self.assertEqual(signed, '\n'.join(rest) + '\n' + signature_line)
        self.assertRegex(signature_line, sign_path.SIGNATURE_LINE)
        self.assertNotIn('ZZPATIENTZZ', signed)
        self.assertIn(ANSWER, signed)
        if self.KEPT:
            self.assertIn(self.KEPT, signed)  # the identifier put back, as the doctor chose
        self.assertEqual(signature.text_sha256, hashlib.sha256(signed.encode('utf-8')).hexdigest())
        # N13: the coded document is the signed text
        link = dm.DictationLink.objects.get(dictation=dictation)
        coded = fable_document.prepare(link.revision)
        self.assertEqual((coded.block['source']['data'], coded.data), (signed, signed.encode('utf-8')))
        self.assertEqual((coded.sha256, link.text_sha256), (signature.text_sha256, signature.text_sha256))
        encounter = house.Encounter.objects.get(workspace=practice)
        self.assertEqual(encounter.pk, link.revision.encounter_id)
        # the signed screen, from lane A's signed detail
        detail = steps['log']['answers']['detail']['signed']
        self.assertEqual(r.scan_customer().shape_problems(detail['review'], {'ref': 'review_signed'}, types=CONTRACT['types']), [])
        screen = steps['signed']
        self.assertEqual((screen['status'], screen['title']), (200, detail['times']['signed']))
        self.assertEqual(screen['note'], [f'{detail["times"]["deletion"]}.'])
        self.assertEqual(screen['coded'], f'/#doc/{encounter.pk}')
        self.assertEqual(screen['downloads'], [['Download PDF', f'/api/dictations/{dictation.pk}/files/pdf'],
                                               ['Download Word', f'/api/dictations/{dictation.pk}/files/docx']])
        # both files as the browser saved them: the stored files, named by lane R's reference; their text the signed lines
        reference = note_document.reference(signature.pk)
        files = {row.fmt: row for row in dm.NoteFile.objects.filter(signature=signature)}
        saved = {}
        for fmt, module in (('pdf', note_pdf), ('docx', note_docx)):
            download = steps[f'download-{fmt}']
            data = base64.b64decode(download['base64'])
            self.assertEqual((download['sha256'], hashlib.sha256(data).hexdigest(), len(data)),
                             (files[fmt].sha256, files[fmt].sha256, files[fmt].size))
            self.assertEqual(download['name'], files[fmt].download_name)
            self.assertEqual((files[fmt].download_name, files[fmt].renderer_version),
                             (f'QuillMD-note-{reference}-v1.{fmt}', module.VERSION))
            saved[fmt] = data
        header = rest[:rest.index('')]
        word = sign_path.SignPathTests.word_paragraphs(self, saved['docx'])
        self.assertEqual(word, [practice.name] + header[:1] + identity + header[1:]
                         + sign_path.SignPathTests.as_word(self, final['review']) + [signature_line])
        pdf = sign_path.squeeze(sign_path.SignPathTests.pdf_text(self, saved['pdf']))
        at = 0
        for line in [practice.name] + header[:1] + identity + [line for line in signed.split('\n')[1:] if line]:
            found = pdf.find(sign_path.squeeze(line), at)
            self.assertNotEqual(found, -1, f'not in the PDF in order: {line!r}')
            at = found + len(sign_path.squeeze(line))
        for event in house.AuditEvent.objects.filter(event__startswith='dictation.'):
            recorded = json.dumps(event.data)
            for words in ('ZZPATIENTZZ', NAME, PLACE, ANSWER, 'Synthetic Endoscopy Center'):
                self.assertNotIn(words, recorded, event.event)

    def assertTheListsAndTheDiscard(self, steps, log, dictation):
        self.assertEqual((steps['list-empty']['rows'], steps['list-empty']['empty']),
                         (0, ['Nothing to finish.', 'No signed notes yet.']))
        lists = log['answers']['list']
        for answer in lists:
            self.assertEqual(r.scan_customer().shape_problems(answer, {'keys': route('list')['answer']['keys']},
                                                              types=CONTRACT['types']), [])
        ready = next(answer for answer in lists if any(row['state'] == 'transcribed' for row in answer['dictations']))
        row = next(item for item in ready['dictations'] if item['id'] == str(dictation.pk))
        self.assertEqual(steps['list-transcribed']['rows'],
                         [[self.TITLE_BEFORE or self.TITLE, row['times']['started'], 'Words ready to check',
                           row['times']['deletion']]])
        signed = lists[-1]
        row = next(item for item in signed['dictations'] if item['id'] == str(dictation.pk))
        self.assertEqual(steps['list-signed']['rows'],
                         [[str(dictation.pk), self.TITLE, row['times']['started'], 'Signed', row['times']['deletion']]])
        self.assertRegex(row['times']['deletion'], r'^The recording is deleted on \d{1,2} [A-Z][a-z]{2} \d{4}$')
        discarded = steps['discarded']
        self.assertEqual((discarded['status'], discarded['rows']), (200, [str(dictation.pk)]))
        self.assertTrue(discarded['asked_first'], 'Discard asks first: one click sends nothing (PAGE-8)')
        self.assertFalse(dm.Dictation.objects.filter(pk=discarded['id']).exists())
        self.assertEqual(list(dm.Dictation.objects.values_list('pk', flat=True)), [dictation.pk])
        self.assertTrue(house.AuditEvent.objects.filter(event='dictation.discarded', data__dictation=discarded['id']).exists())

    def assertNothingWasSentToAVendor(self):
        runs = list(dm.DictationRun.objects.order_by('created_at').values_list('purpose', 'state', 'sent'))
        # D609: the check of the chosen lines, replayed like the note; lane B's B2: an Auto walk's two reads of its type
        self.assertEqual(runs, [(purpose, dm.DictationRun.SUCCEEDED, False) for purpose in self.RUNS])


class OrthopedicWalkTests(DictationWalkTests):
    """G7 for another category (D562): an orthopedic practice's doctor dictates with the orthopedic arthroscopy template
    - offered to his practice by its category, picked from the page's own list - confirms, acts on every open part,
    signs and downloads through the same real lanes, in replay mode, held to every claim the GI walk is held to: the
    note's header line is the template's own clinician label, and the signed, coded and printed texts are one text.
    The dictation is tests/dictation_template_fixtures.py's; its answer is stored for the request the stage builds in
    an orthopedic practice."""

    FIXTURE_NAME = 'ortho.arthroscopy'
    FIXTURE = template_fixtures.FIXTURES['ortho.arthroscopy']
    TITLE = 'Knee or shoulder arthroscopy'
    MISHEARD = ('meniscectomy,', 'menisectomy,')
    KEPT = None
    confirmed = ' '.join(FIXTURE.segments)
    machine = confirmed.replace(*MISHEARD, 1)

    @classmethod
    def store_answers(cls, directory):
        with mock.patch.dict(replay_answers.FIXED, {cls.FIXTURE_NAME: cls.FIXTURE}):
            replay_answers.store(cls.FIXTURE_NAME, directory)

    @classmethod
    def make_practice(cls):
        return ds.practice(slug=cls.FIXTURE.category)


def pick_answer(directory, dictation, read, first, second='', quote=''):
    """Auto's read ``read`` (1 or 2) of ``dictation``'s note type answered from ``directory`` (NOTE_MODE replay: the
    answer stored under the sha256 of the request dictation.note.pick builds for that read - nothing sent, nothing
    billed), {first, second, quote} as the pick's text form reads it."""
    from dictation.note import pick, stage
    from dictation.note import request as note_request
    request, _types = pick.for_pick(dictation, stage.confirmed_transcript(dictation), read)
    message = {'id': 'msg_synthetic_pick', 'type': 'message', 'role': 'assistant', 'model': note_request.NOTE_MODEL,
               'content': [{'type': 'text', 'text': json.dumps({'first': first, 'second': second, 'quote': quote})}],
               'stop_reason': 'end_turn', 'stop_sequence': None, 'usage': {'input_tokens': 0, 'output_tokens': 0}}
    (Path(directory) / f'{request.sha256}.json').write_text(json.dumps(message), encoding='utf-8')


class AutoWalkTests(DictationWalkTests):
    """Lane B's B2, A7 (BUILD-PLAN 2.2, 4.1, 4.4; the lead's D777): the GI walk in Auto - the doctor never chooses a
    type. The Dictate screen opens in Auto, and its microphone arms with no type chosen by hand (canArm); its start is
    lane A's Auto body. Once he confirms his words, Auto's two reads (dictation.note.pick on lane W's loop; replayed:
    both name the colonoscopy, quoting his first words) agree, the type is stored and the note written in it - the page
    names the dictation 'Dictation' until then. The review says "Written as Colonoscopy (printed as Colonoscopy
    Report) - Change" (the picker title he knows, then the printed title: B2's repair WT-2, D795), the Sign box names the
    type so, and what is signed, coded, printed and downloaded is held to every claim the walk by hand is held to: the
    note of the type written, its printed title, its clinician line - nothing prints that Auto chose it."""

    CHOICE = 'auto'
    TITLE_BEFORE = 'Dictation'
    SIGN_BOX = 'Sign this note, written as Colonoscopy (printed as Colonoscopy Report), for ZZPATIENTZZ Synthetic'
    BANNER = 'Written as Colonoscopy (printed as Colonoscopy Report) - Change'
    START_KEYS = ['client_key', 'auto', 'typed', 'synthetic_attestation', 'mic_settings']
    RUNS = (dm.DictationRun.TRANSCRIBE, dm.DictationRun.PICK_TYPE, dm.DictationRun.PICK_TYPE,
            dm.DictationRun.WRITE_NOTE, dm.DictationRun.CHECK_LINES)
    QUOTE = 'Procedure was a colonoscopy'  # his first words, as the fixture's first segment holds them

    def write(self, dictation_id):
        """Auto's two reads of the type on lane W's loop (replay: both name the colonoscopy), then lane T's write of the
        note in the type they agreed on, as a walk by hand's."""
        dictation = dm.Dictation.objects.get(pk=dictation_id)
        self.assertEqual((dictation.choose_mode, dictation.template_id, dictation.state),
                         (dm.Dictation.AUTO, '', dm.Dictation.WRITING))
        for read in (1, 2):
            pick_answer(self.root / 'note', dictation, read, self.FIXTURE.template[0], quote=self.QUOTE)
            job = worker.claim_next()
            self.assertEqual((str(job.dictation_id), job.kind), (dictation_id, dm.DictationJob.PICK_TYPE))
            self.assertEqual(worker.run_job(job), dm.DictationJob.SUCCEEDED)
        dictation.refresh_from_db()
        template = library.load(*self.FIXTURE.template)
        self.assertEqual(
            (dictation.template_id, dictation.template_version, dictation.template_sha256, dictation.state),
            (template.id, template.version, template.sha256, dm.Dictation.WRITING))
        return super().write(dictation_id)
