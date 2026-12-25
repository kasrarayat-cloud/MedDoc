"""What a doctor or a member reads while the key of the stored files cannot be had (F1; studio.file_crypto reads it
afresh at every use, so a running web and worker meet its absence at their next step, and are over it with the next
one after).

Everywhere a stored file is opened or made: nobody is told that a file is damaged, gone or must be recorded again, and
everybody is told to try again. Nothing is lost by the attempt, and what was refused then works once the key is there.

The real routes, stages and stores. Synthetic data only; every key is made here and lives in the test's environment."""
from __future__ import annotations

import json
import os
import uuid
from unittest import mock

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.utils import timezone

from dictation import audio_store, worker
from dictation import jobs as dictation_jobs
from dictation import models as dm
from dictation.speech import client as speech_client
from dictation.speech import fake
from studio import bulk, file_crypto, jobs, models, state
from studio.fable import document as fable_document
from tests import dictation_speech_support as speech
from tests import dictation_support as ds
from tests.support import coding as f
from tests.support import rounds as r
from tests.test_dictation_review import ReviewCase
from tests.test_frontend import PLAIN_STATIC
from tests.test_sealed_files import Sealing, kek_text

NOT_NOW = 'The stored document cannot be opened right now. Try again later.'
RECORDING = 'Transcription is not available right now.'
# what no answer may say while only the key is away
UNTRUE = ('unchanged', 'damaged', 'changed', 'gone', 'lost', 'record it again', 'recorded again', 'upload it again')


def sentence(answer) -> str:
    """The one sentence of a refusal: the JSON's own, or the one the page of signed documents shows."""
    return answer.json()['error'] if 'json' in answer['Content-Type'] else answer.context['problem']


@override_settings(STORAGES=PLAIN_STATIC)
class KeyAwayCase(Sealing, r.CustomerCase, ReviewCase):
    """A practice with coded documents and a doctor who dictates; what each stores is sealed."""

    def setUp(self):
        super().setUp()
        self.right = os.environ[file_crypto.KEK_NAME]
        self.doctor, self.member = self.client, self.client_for(self.reviewer)
        self.member.raise_request_exception = False  # an upload's own error is the server's 500, as a browser meets it

    def upload(self, **more):
        return self.member.post('/api/encounters', {
            'file': SimpleUploadedFile('synthetic.pdf', f.PDF_BYTES + os.urandom(8).hex().encode('ascii')),
            'synthetic_attestation': 'yes', 'insurance': 'medicare', **(more or {'service_date': '2026-11-02'})})

    def report(self, encounter):
        return self.member.post(f'/api/encounters/{encounter.pk}/reports', json.dumps(
            {'kind': 'draft', 'fmt': 'pdf', 'round': 1}), content_type='application/json')

    def segment(self, dictation):
        return self.doctor.post(f'/api/dictations/{dictation.pk}/segments', speech.pcm(1600),
                                content_type='application/octet-stream', HTTP_X_DICTATION_SEGMENT='1',
                                HTTP_X_DICTATION_KEY=str(uuid.uuid4()),
                                HTTP_X_DICTATION_START=str(dictation.client_key))

    def recorded(self, *, queue=True):
        return speech.recorded(self.membership, [speech.pcm(16_000)], store=audio_store, queue=queue)[0]


class WebTests(KeyAwayCase):
    def test_every_answer_says_to_try_again_and_nothing_against_the_file(self):
        coded, unreported = self.done(), self.done()
        made = self.report(coded)
        self.assertEqual(made.status_code, 201, made.content)
        to_sign, signed = self.in_review(), self.in_review()
        shown, drawn = self.review(to_sign)['shown_sha256'], self.drawn(to_sign)
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(self.sign(signed).status_code, 200)
        text = dm.NoteSignature.objects.get(dictation=signed).text
        dictated = models.Encounter.objects.get(workspace=self.practice)  # the document that signature made
        played = self.recorded(queue=False)
        worker._the_wav(played, now=timezone.now())
        recording = ds.dictation(self.membership, state=dm.Dictation.RECORDING)

        def answers():
            document = f'/api/encounters/{coded.pk}'
            return {
                'an upload': self.upload(),
                'a document in the page': self.member.get(f'{document}/original?view=1'),
                'a document downloaded': self.member.get(f'{document}/original'),
                'a dictated document downloaded': self.doctor.get(f'/api/encounters/{dictated.pk}/original'),
                'a report made': self.report(unreported),
                'a report downloaded': self.member.get(made.json()['download_url']),
                'a bundle': self.member.get(f'{document}/bundle'),
                'a piece of a recording': self.segment(recording),
                'a recording played': self.doctor.get(f'/api/dictations/{played.pk}/audio?part=0'),
                'a signature': self.sign(to_sign, shown, **drawn),
                'a signed file, for its doctor': self.doctor.get(f'/api/dictations/{signed.pk}/files/pdf'),
                'a signed file, for the practice': self.doctor.get(f'/signed/{signed.pk}/pdf')}
        said = {
            'a document in the page': (409, NOT_NOW), 'a document downloaded': (409, NOT_NOW),
            'a dictated document downloaded': (409, NOT_NOW), 'a report downloaded': (409, NOT_NOW),
            'a bundle': (409, NOT_NOW),
            'a report made': (503, 'The PDF could not be made. Nothing was saved. Try again.'),
            'a piece of a recording': (503, 'This piece of the recording could not be stored. Try again.'),
            'a recording played': (409, 'The recording could not be read. Try again later.'),
            'a signature': (503, 'The document could not be printed and sent for coding, so nothing was signed. '
                                 'Try again.'),
            'a signed file, for its doctor': (409, 'The file could not be read. Try again later.'),
            'a signed file, for the practice': (409, 'This file could not be opened, so nothing was downloaded. Try '
                                                     'again. If it still does not open, tell CPT Studio support.')}
        documents, files = models.Encounter.objects.count(), sorted(self.stored())
        for label, key in (('no key', None), ('another key', kek_text())):
            self.kek(key)
            with self.subTest(label):
                found = answers()
                # no sentence of the server's: the page's own for an error of ours (app.js errorText) says that nothing
                # was changed by the attempt and to try again in a moment
                self.assertEqual(found.pop('an upload').status_code, 500)
                self.assertEqual({place: (answer.status_code, sentence(answer)) for place, answer in found.items()},
                                 said)
                # the signed text is no stored file: Copy text gives it all the same
                copied = self.doctor.get(f'/signed/{signed.pk}/text')
                self.assertEqual((copied.status_code, copied.content.decode('utf-8')), (200, text))
                self.assertEqual((models.Encounter.objects.count(), sorted(self.stored())), (documents, files))
        for place, (_, words) in said.items():
            self.assertIn('ry again', words, place)
            self.assertFalse([word for word in UNTRUE if word in words], place)
        self.kek(self.right)
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual({place: answer.status_code for place, answer in answers().items()}, {
                **dict.fromkeys(said, 200), 'an upload': 201, 'a report made': 201, 'a piece of a recording': 201})

    def stored(self):
        """Every stored file's name, documents' and dictations'."""
        for root in (audio_store.root_path(), type(self)._override.options['ORIGINALS_DIR']):
            yield from (str(path.relative_to(root)) for path in root.rglob('*') if path.is_file())


class WorkerTests(KeyAwayCase):
    def test_a_round_ends_with_that_sentence_sends_nothing_and_is_coded_once_tried_again(self):
        encounter = self.started()
        self.kek(None)
        coder = self.use(f.FakeCoder())  # it fails the test if anything is sent
        self.run_next()
        round_ = state.latest_round(encounter)
        self.assertEqual((round_.state, round_.failure_kind, round_.error),
                         (models.CodingRound.FAILED, 'storage', NOT_NOW))
        self.assertEqual(coder.calls, [])
        self.assertIn(NOT_NOW, self.member.get(f'/api/encounters/{encounter.pk}').content.decode('utf-8'))
        self.kek(self.right)
        again = self.member.post(f'/api/encounters/{encounter.pk}/retry', '{}', content_type='application/json')
        self.assertEqual(again.status_code, 201, again.content)
        self.assertEqual(self.code_round(encounter).state, models.CodingRound.DONE)

    def test_a_bulk_documents_date_can_be_read_again(self):
        self.assertEqual(self.upload(batch=str(uuid.uuid4()), workspace=str(self.ws.pk)).status_code, 201)
        encounter = models.Encounter.objects.get(workspace=self.ws)
        self.kek(None)
        self.assertEqual(self.run_next().kind, bulk.DATE_JOB)
        encounter.refresh_from_db()
        waits = encounter.user_values[bulk.DATE_READ_KEY]
        self.assertEqual((encounter.state, waits['reason'], bulk.can_read_again(waits)),
                         (bulk.NEEDS_DATE, 'unavailable', True))
        self.assertEqual(bulk.read_again(encounter, self.reviewer), {'outcome': 'reading'})

    def test_a_transcription_waits_for_the_key_and_nobody_records_again(self):
        """The recording itself sealed, or stored before anything was: its key is needed for the WAV made of it then."""
        for switch in ('on', 'off'):
            with self.subTest(recorded_while=switch):
                self.kek(self.right)
                self.turn(switch)
                dictation = self.recorded()
                self.turn('on')
                kept = self.pieces(dictation)
                self.kek(None)
                sent = self.worker_runs()
                dictation.refresh_from_db()
                self.assertEqual((dictation.state, dictation.failure_kind),
                                 (dm.Dictation.FAILED, dictation_jobs.UNAVAILABLE))
                self.assertEqual(dictation_jobs.transcription_text(dictation.failure_kind), RECORDING)
                self.assertEqual((sent, self.pieces(dictation), dictation.wav_name), ([], kept, ''))
                self.kek(self.right)
                again = self.doctor.post(f'/api/dictations/{dictation.pk}/transcribe-again', '{}',
                                         content_type='application/json')
                self.assertEqual(again.status_code, 200, again.content)
                self.assertEqual(len(self.worker_runs()), 1)
                dictation.refresh_from_db()
                self.assertEqual(dictation.state, dm.Dictation.TRANSCRIBED)

    def worker_runs(self) -> list:
        """What the speech fake was sent by one pass of the worker."""
        sender = fake.FakeTransport()
        with mock.patch.object(speech_client, 'engine', return_value=sender), \
                mock.patch('dictation.sweeps.run', return_value={}):
            worker.tick(timezone.now(), engine=sender)
        return sender.sent

    def pieces(self, dictation) -> list:
        folder = audio_store.practice_folder(self.practice.pk) / str(dictation.pk)
        return sorted(path.name for path in folder.iterdir())


class SentenceTests(KeyAwayCase):
    def test_only_the_missing_key_is_told_as_not_now(self):
        """A file that is changed, missing or behind a disk that does not answer is told as before."""
        encounter = self.done()
        path = self.stored_file(encounter)
        address = f'/api/encounters/{encounter.pk}/original'
        whole = path.read_bytes()
        self.assertEqual(self.member.get(address).status_code, 200)
        path.write_bytes(whole[:-1] + bytes([whole[-1] ^ 1]))
        self.assertEqual(sentence(self.member.get(address)), fable_document.STORAGE_TEXT)
        path.unlink()
        self.assertEqual(sentence(self.member.get(address)), fable_document.STORAGE_TEXT)
        path.write_bytes(whole)
        self.assertEqual(self.member.get(address).status_code, 200)

    def stored_file(self, encounter):
        return type(self)._override.options['ORIGINALS_DIR'] / encounter.files.get().storage_name
