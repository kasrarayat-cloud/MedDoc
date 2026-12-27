"""What a doctor or a member reads while the key of the stored files cannot be had (F1; studio.file_crypto reads it
afresh at every use, so a running web and worker meet its absence at their next step, and are over it with the next
one after).

Everywhere a stored file is opened or made: nobody is told that a file is damaged, gone or must be recorded again, and
everybody is told to try again. Nothing is lost by the attempt, and what was refused then works once the key is there.

The real routes, stages and stores. Synthetic data only; every key is made here and lives in the test's environment."""
from __future__ import annotations

import io
import json
import os
import tempfile
import uuid
from pathlib import Path
from unittest import mock

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import CommandError, call_command
from django.db.models import QuerySet
from django.test import override_settings
from django.utils import timezone

from dictation import audio_store, visit, worker
from dictation import jobs as dictation_jobs
from dictation import models as dm
from dictation.speech import audio, fake
from dictation.speech import client as speech_client
from studio import bulk, file_crypto, jobs, models, sealing, state
from studio.fable import document as fable_document
from tests import dictation_speech_support as speech
from tests import dictation_support as ds
from tests import test_r2_word as word
from tests.support import coding as f
from tests.support import operator as ops
from tests.support import rounds as r
from tests.test_dictation_review import ReviewCase
from tests.test_dictation_start import start_body
from tests.test_dictation_visit import visit_body
from tests.test_dictation_visit_speech import ONE, TWO
from tests.test_fable_document import private_tempdir
from tests.test_frontend import PLAIN_STATIC
from tests.test_lost_key import taken
from tests.test_operator_console import open_content
from tests.test_sealed_files import Sealing, kek_text

NOT_NOW = 'The stored document cannot be opened right now. Try again later.'
# what a round keeps, and is still read once the key is back or where the document itself opens
NOT_THIS_TIME = "This document's files could not be opened or saved this time. Try again later."
RECORDING = 'Transcription is not available right now. Try again later.'
# what no answer may say while only the key is away
UNTRUE = ('unchanged', 'damaged', 'changed', 'gone', 'lost', 'record it again', 'recorded again', 'upload it again')


def sentence(answer) -> str:
    """The one sentence of a refusal: the JSON's own, the operator's plain text, or the one the page of signed documents
    shows."""
    if 'json' in answer['Content-Type']:
        return answer.json()['error']
    return answer.content.decode('utf-8') if 'plain' in answer['Content-Type'] else answer.context['problem']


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

    def report(self, encounter, kind='draft', fmt='pdf'):
        return self.member.post(f'/api/encounters/{encounter.pk}/reports', json.dumps(
            {'kind': kind, 'fmt': fmt, 'round': 1}), content_type='application/json')

    def segment(self, dictation, number=1):
        return self.doctor.post(f'/api/dictations/{dictation.pk}/segments', speech.pcm(1600),
                                content_type='application/octet-stream', HTTP_X_DICTATION_SEGMENT=str(number),
                                HTTP_X_DICTATION_KEY=str(uuid.uuid4()),
                                HTTP_X_DICTATION_START=str(dictation.client_key))

    def recorded(self, *, queue=True):
        return speech.recorded(self.membership, [speech.pcm(16_000)], store=audio_store, queue=queue)[0]


class WebTests(KeyAwayCase):
    def test_every_answer_says_to_try_again_and_nothing_against_the_file(self):
        coded, unreported = self.done(), self.done()
        made, approved = self.report(coded), self.decide(unreported, 'L1', '45385', 'approve')
        self.assertEqual((made.status_code, approved.status_code), (201, 201), (made.content, approved.content))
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
                'an Excel file made': self.report(unreported, 'approved', 'xlsx'),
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
            **dict.fromkeys(('a report made', 'an Excel file made'),
                            (503, 'The file cannot be made right now. Nothing was saved. Try again later.')),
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
            with self.subTest(label), self.assertLogs('dictation.views', 'ERROR') as logged:
                found = answers()
                self.assertEqual([record.getMessage() for record in logged.records], [  # what no answer says
                    f'dictation {pk}: a stored file could not be opened or stored ({why})' for pk, why in (
                        (recording.pk, 'KeyUnavailable'), (played.pk, 'no_key'), (signed.pk, 'no_key'))])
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
                **dict.fromkeys(said, 200), 'an upload': 201, 'a report made': 201, 'an Excel file made': 201,
                'a piece of a recording': 201})

    def stored(self):
        """Every stored file's name, documents' and dictations'."""
        for root in (audio_store.root_path(), type(self)._override.options['ORIGINALS_DIR']):
            yield from (str(path.relative_to(root)) for path in root.rglob('*') if path.is_file())

    def test_a_practice_that_has_no_key_yet_is_given_none_under_another_one(self):
        """Its first files would be lost once the right key is back, and no install and no sealing would run again."""
        f.upload(f.encounter(self.other_ws, self.outsider), self.outsider)  # the right key has made a third one's
        to_sign, recording = self.in_review(), ds.dictation(self.membership, state=dm.Dictation.RECORDING)
        shown, drawn = self.review(to_sign)['shown_sha256'], self.drawn(to_sign)

        def first_files():
            with self.captureOnCommitCallbacks(execute=True):
                return [answer.status_code for answer in (
                    self.upload(), self.segment(recording), self.sign(to_sign, shown, **drawn))]
        self.kek(kek_text())
        self.assertEqual(first_files(), [500, 503, 503])
        self.assertEqual(list(models.FileKey.objects.values_list('workspace_id', flat=True)), [self.other_ws.pk])
        self.kek(self.right)
        self.assertEqual(first_files(), [201, 201, 200])
        self.assertEqual(sealing.unopened_keys(), [])

    def test_no_visit_is_begun_of_which_nothing_could_be_stored(self):
        """Its page would go on recording for an hour with nothing but its own memory; a dictation's stops at the first
        piece that is not stored."""
        def begun(body) -> int:
            answer = self.doctor.post('/api/dictations', json.dumps(body), content_type='application/json')
            if answer.status_code == 503:
                self.assertEqual(sentence(answer), 'The recording cannot be stored right now. Try again later.')
            return answer.status_code
        self.recorded()
        rows, there = models.FileKey.objects.filter(workspace_id=self.practice.pk), dm.Dictation.objects.count()
        whole = bytes(rows.get().wrapped_key)
        self.kek(None)
        self.assertEqual([begun(visit_body()), begun(start_body())], [503, 201])
        self.turn('off')  # nothing is sealed then, and no key is asked for
        self.assertEqual(begun(visit_body()), 201)
        self.turn('on')
        self.kek(self.right)
        QuerySet.update(rows, wrapped_key=whole[:-1] + bytes([whole[-1] ^ 1]))
        self.assertEqual(begun(visit_body()), 503)
        QuerySet.update(rows, wrapped_key=whole)
        self.assertEqual(dm.Dictation.objects.count(), there + 2)
        self.assertEqual(begun(visit_body()), 201)

    def test_practices_whose_keys_are_gone_from_the_database_store_nothing_until_they_are_back(self):
        """A database put back from a backup older than the keys, beside the files as they are. With a second key what
        came in since would be lost, too, once the right one is back."""
        f.upload(f.encounter(self.other_ws, self.outsider), self.outsider)  # a third practice's, whose row stands
        coded, to_sign = self.done(), self.in_review()
        recording = ds.dictation(self.membership, state=dm.Dictation.RECORDING)
        self.assertEqual(self.segment(recording).status_code, 201)
        shown, drawn = self.review(to_sign)['shown_sha256'], self.drawn(to_sign)

        def further_files():
            with self.captureOnCommitCallbacks(execute=True):
                return [answer.status_code for answer in (
                    self.upload(), self.segment(recording, 2), self.report(coded), self.sign(to_sign, shown, **drawn))]
        back = [taken(models.FileKey.objects.exclude(workspace_id=self.other_ws.pk)),
                taken(dm.RecordingKey.objects.all())]
        files = sorted(self.stored())
        self.assertEqual(further_files(), [500, 503, 503, 503])
        self.assertEqual(sorted(self.stored()), files)
        self.assertEqual(list(models.FileKey.objects.values_list('workspace_id', flat=True)), [self.other_ws.pk])
        self.assertFalse(dm.RecordingKey.objects.exists())
        for put in back:
            put()
        self.assertEqual(further_files(), [201, 201, 201, 200])
        self.assertEqual(sealing.unopened_keys(), [])


class WorkerTests(KeyAwayCase):
    def test_a_round_ends_with_that_sentence_sends_nothing_and_is_coded_once_tried_again(self):
        encounter = self.started()
        self.kek(None)
        coder = self.use(f.FakeCoder())  # it fails the test if anything is sent
        self.run_next()
        round_ = state.latest_round(encounter)
        self.assertEqual((round_.state, round_.failure_kind, round_.error),
                         (models.CodingRound.FAILED, 'storage', NOT_THIS_TIME))
        self.assertEqual(coder.calls, [])
        self.kek(self.right)  # the document opens, and the round says the same until it is tried again
        self.assertEqual(self.member.get(f'/api/encounters/{encounter.pk}/original').status_code, 200)
        self.assertIn(NOT_THIS_TIME, self.member.get(f'/api/encounters/{encounter.pk}').content.decode('utf-8'))
        again = self.member.post(f'/api/encounters/{encounter.pk}/retry', '{}', content_type='application/json')
        self.assertEqual(again.status_code, 201, again.content)
        self.assertEqual(self.code_round(encounter).state, models.CodingRound.DONE)

    def test_a_converted_document_is_coded_on_the_pages_that_were_kept_or_not_at_all(self):
        """A Word file and an RTF stored before anything was sealed: they open without a key, and the PDF made of them
        since does not - nor could one be kept for the page."""
        private_tempdir(self)
        for name, data, media_type in (('synthetic.docx', word.CLEAN_WORD, word.DOCX),
                                       ('synthetic.rtf', b'{\\rtf1 A synthetic note.}', 'application/rtf')):
            with self.subTest(name):
                self.turn('off')
                encounter = f.encounter(self.ws, self.reviewer, service_date='2026-11-02', insurance='medicare')
                f.upload(encounter, self.reviewer, data=data, filename=name, media_type=media_type)
                self.turn('on')
                not_now = (models.CodingRound.FAILED, 'storage', NOT_THIS_TIME)
                self.kek(None)
                jobs.start_round(encounter, encounter.current_revision, models.CodingRound.UPLOAD, self.reviewer)
                self.assertEqual(self.converted(encounter, word.STORED_PDF), (not_now, 1, 0))
                opened = self.member.get(f'/api/encounters/{encounter.pk}/original?format=original')  # it is plain
                self.assertEqual((opened.status_code, opened.content), (200, data))
                self.kek(self.right)
                jobs.retry(encounter, self.reviewer)
                self.assertEqual(self.converted(encounter, word.STORED_PDF), ((models.CodingRound.DONE, '', ''), 1, 2))
                kept = self.member.get(f'/api/encounters/{encounter.pk}/original?view=1')
                self.assertEqual((kept.status_code, kept.content), (200, word.STORED_PDF))
                self.kek(None)
                jobs.start_round(encounter, encounter.current_revision, models.CodingRound.ANSWERS, self.reviewer)
                self.assertEqual(self.converted(encounter, word.FRESH_PDF), (not_now, 0, 0))
                self.kek(self.right)
                jobs.retry(encounter, self.reviewer)
                self.assertEqual(self.converted(encounter, word.FRESH_PDF), ((models.CodingRound.DONE, '', ''), 0, 2))

    def converted(self, encounter, pdf) -> tuple:
        """The queued round, run where a conversion would make ``pdf``: (how it ended, conversions, requests sent)."""
        coder = self.use(f.FakeCoder(reader=f.succeeded(r.reader_message(r.READER)),
                                     checker=f.succeeded(r.checker_message(r.CHECKER))))
        with mock.patch.object(fable_document, 'convert_docx', return_value=pdf) as as_word, \
                mock.patch.object(fable_document, 'convert_upload', return_value=pdf) as as_other:
            self.run_next()
        ended, conversions = state.latest_round(encounter), as_word.call_count + as_other.call_count
        return (ended.state, ended.failure_kind, ended.error), conversions, len(coder.calls)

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
        """The recording itself sealed, or stored before anything was: its key is needed for the WAV made of it then; or that
        WAV made already, by a try before."""
        for switch, joined in (('on', False), ('off', False), ('on', True)):
            with self.subTest(recorded_while=switch, joined=joined):
                self.kek(self.right)
                self.turn(switch)
                dictation = self.recorded()
                self.turn('on')
                if joined:
                    worker._the_wav(dictation, now=timezone.now())
                kept = self.pieces(dictation)
                self.kek(None)
                with self.assertLogs('dictation.worker', 'ERROR') as logged:
                    sent = self.worker_runs()
                self.assertEqual([record.getMessage() for record in logged.records], [
                    f'dictation {dictation.pk}: its recording could not be opened or stored '
                    f'({"no_key" if switch == "on" else "KeyUnavailable"})'])  # opened, or made of plain pieces
                dictation.refresh_from_db()
                self.assertEqual((dictation.state, dictation.failure_kind),
                                 (dm.Dictation.FAILED, dictation_jobs.UNAVAILABLE))
                self.assertEqual(dictation_jobs.transcription_text(dictation.failure_kind), RECORDING)
                self.assertEqual((sent, self.pieces(dictation), dictation.wav_name > ''), ([], kept, joined))
                self.kek(self.right)
                again = self.doctor.post(f'/api/dictations/{dictation.pk}/transcribe-again', '{}',
                                         content_type='application/json')
                self.assertEqual(again.status_code, 200, again.content)
                self.assertEqual(len(self.worker_runs()), 1)
                dictation.refresh_from_db()
                self.assertEqual(dictation.state, dm.Dictation.TRANSCRIBED)

    def test_a_visit_waits_for_the_key_and_is_then_written_down_whole_each_part_sent_once(self):
        """Nobody can record a visit again. The key is away when its turn comes, and goes away again once the first of its
        two parts is heard."""
        takes = [speech.noise(2, seed=seed) for seed in range(2)]
        made, _ = speech.recorded_visit(self.membership, [takes[0], ('paused:30', takes[1])], store=audio_store,
                                        piece=32_000)
        kept = self.pieces(made)
        self.assertEqual(len(kept), 4)

        def sent(service) -> list:
            """Which takes the worker sends."""
            with mock.patch.object(speech_client, 'engine', return_value=service):
                worker.run_job(worker.claim_next())
            made.refresh_from_db()
            return [takes.index(one['data'][audio.HEADER_BYTES:]) for one in service.sent]
        for key, goes, first in ((None, None, []), (self.right, lambda _: self.kek(None), [0])):
            with self.subTest(sent=first):
                self.kek(key)
                with self.assertLogs('dictation.worker', 'ERROR') as logged:
                    self.assertEqual(sent(speech.InTurn(ONE, before_send=goes)), first)
                self.assertEqual([record.getMessage() for record in logged.records], [
                    f'dictation {made.pk}: its recording could not be opened or stored (no_key)'])
                self.assertEqual((made.state, made.failure_kind), (dm.Dictation.FAILED, dictation_jobs.UNAVAILABLE))
                self.assertEqual(dictation_jobs.transcription_text(made.failure_kind, visit=True), RECORDING)
                self.assertEqual((self.pieces(made), dm.DictationRun.objects.count()), (kept, len(first)))
                self.kek(self.right)
                again = self.doctor.post(f'/api/dictations/{made.pk}/transcribe-again', '{}',
                                         content_type='application/json')
                self.assertEqual(again.status_code, 200, again.content)
        self.assertEqual(sent(speech.InTurn(TWO)), [1])
        self.assertEqual((made.state, self.pieces(made)), (dm.Dictation.WRITING, kept))
        version = dm.TranscriptVersion.objects.get(dictation=made)
        self.assertEqual(' '.join(line['text'] for line in visit.lines(version.text, version.segments)),
                         f'{ONE.text} {TWO.text}')

    def test_a_damaged_row_of_a_recordings_key_is_no_damaged_sound(self):
        """Told that the recording could not be read back, a doctor would dictate anew what lies there whole."""
        made, _ = speech.recorded_visit(self.membership, [speech.noise(2)], store=audio_store, piece=32_000)
        rows = dm.RecordingKey.objects.filter(dictation=made)
        whole = bytes(rows.get().wrapped_key)
        QuerySet.update(rows, wrapped_key=whole[:-1] + bytes([whole[-1] ^ 1]))
        self.assertEqual(self.worker_runs(), [])
        made.refresh_from_db()
        self.assertEqual((made.state, made.failure_kind), (dm.Dictation.FAILED, dictation_jobs.UNAVAILABLE))
        for write in ((), ('--write', '--by', 'Synthetic Operator')):
            with self.subTest(write), self.assertRaises(CommandError) as refused:
                call_command('seal_stored_files', *write, stdout=io.StringIO())
            self.assertEqual(str(refused.exception).count('cannot be read or sealed now'), len(self.pieces(made)))
        QuerySet.update(rows, wrapped_key=whole)
        self.assertEqual(self.doctor.post(f'/api/dictations/{made.pk}/transcribe-again', '{}',
                                          content_type='application/json').status_code, 200)
        self.assertEqual(len(self.worker_runs()), 1)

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
        """A file that is changed, missing or behind a disk that does not answer is told as before: to its practice, and
        to the operator who opened the document in the console."""
        encounter = self.done()
        path = self.stored_file(encounter)
        operator = ops.admin_client(f.user('platform-operator'))
        open_content(operator, encounter)

        def told() -> list:
            answers = (self.member.get(f'/api/encounters/{encounter.pk}/original'),
                       operator.get(f'/ops/encounters/{encounter.pk}/original'))
            return [(answer.status_code, '' if answer.status_code == 200 else sentence(answer)) for answer in answers]
        whole = path.read_bytes()
        self.assertEqual(told(), [(200, '')] * 2)
        path.write_bytes(whole[:-1] + bytes([whole[-1] ^ 1]))
        self.assertEqual(told(), [(409, fable_document.STORAGE_TEXT)] * 2)
        path.unlink()
        self.assertEqual(told(), [(409, fable_document.STORAGE_TEXT)] * 2)
        path.write_bytes(whole)
        self.kek(None)
        self.assertEqual(told(), [(409, NOT_NOW)] * 2)
        self.kek(self.right)
        self.assertEqual(told(), [(200, '')] * 2)

    def test_an_export_that_cannot_open_the_files_says_that_it_is_the_key(self):
        self.done()
        self.kek(None)
        with tempfile.TemporaryDirectory() as folder:
            reason, out = Path(folder, 'reason.txt'), Path(folder, 'export')
            reason.write_text('Synthetic: the practice asked for its data.', encoding='utf-8')
            with self.assertRaisesMessage(CommandError, 'The key of a stored file cannot be had (StoreKeyUnavailable); '
                                                        'the export was abandoned and nothing was kept.'):
                call_command('export_workspace', '--workspace', str(self.ws.pk), '--out', str(out), '--by',
                             'Synthetic Operator', '--reason-file', str(reason))
            self.assertFalse(out.exists())

    def stored_file(self, encounter):
        return type(self)._override.options['ORIGINALS_DIR'] / encounter.files.get().storage_name
