"""A Discard while a step of its dictation is under way, with the stored files sealed (F1; dictation.sweeps.discard over
dictation.audio_store, dictation.recording_key and studio.sealing): the cases of tests.test_dictation_discard again, on
the store itself in the place of the one in memory, and with the switch on.

The recording's own key goes at the press, with its rows, and its files once that is committed. A Discard opens no file
and asks for no key: it is taken while the site's key is away, and where the row of the practice's own is gone. What
stands in for the dictation while its send is out has neither a file nor a key. A copy of a file kept from before opens no
more. What seals the stored files, what asks whether a key is lost and what sweeps the files that no row names pass over
all of it. Synthetic data only; every key is made here and lives in the test's environment."""
from __future__ import annotations

import itertools
import os
import shutil
import tempfile
from pathlib import Path
from unittest import mock

from django.test import override_settings
from django.utils import timezone

from dictation import audio_store, jobs, recording_key, sweeps, worker
from dictation import models as dm
from studio import file_crypto, models, sealing
from tests import dictation_speech_support as speech
from tests import dictation_support as ds
from tests import test_dictation_discard as under_way
from tests.test_dictation_store import before_call
from tests.test_dictation_visit_speech import ONE
from tests.test_sealed_files import kek_text

Run, Dictation = dm.DictationRun, dm.Dictation
SWEEPS, left, holding = under_way.SWEEPS, under_way.left, under_way.holding
# the store's own functions, as they are before a test puts one in memory in their place
STORE = {name: getattr(audio_store, name)
         for name in ('store_segment', 'read_segment', 'store_wav', 'read_wav', 'remove_file')}


class Sealed:
    """Mixin for a DiscardCase: its files are sealed and lie on a disk, and each Discard is judged by them too."""

    def setUp(self):
        super().setUp()
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.enterContext(override_settings(STATE_DIR=Path(folder.name)))
        self.enterContext(mock.patch.multiple(audio_store, **STORE))
        self.enterContext(speech.sealing('on'))
        self.store = audio_store

    def folder(self, made) -> Path:
        return audio_store.practice_folder(made.workspace_id) / str(made.pk)

    def discard(self, made, *, stopped=False):
        """The press and what follows its commit; ``stopped``: the server is stopped between the two, and nothing does.
        ``copies``: what lay stored of it until then."""
        self.copies = {path.name: path.read_bytes() for path in self.folder(made).iterdir()}
        with self.captureOnCommitCallbacks(execute=not stopped):
            super().discard(made)

    def taken(self, made):
        super().taken(made)
        self.assertFalse(self.folder(made).exists())
        self.folder(made).mkdir(parents=True)
        self.assertNothingOpens(made)
        shutil.rmtree(self.folder(made))

    def assertNothingOpens(self, made):
        """Put back where it lay, no copy opens: its key was the recording's own, and is gone."""
        self.assertTrue(self.copies, 'the control: something lay there')
        for name, blob in self.copies.items():
            self.assertTrue(recording_key.is_sealed(blob), name)
            (self.folder(made) / name).write_bytes(blob)
            read = audio_store.read_wav if name.endswith(audio_store.WAV) else audio_store.read_segment
            with self.assertRaises(audio_store.StoreRefused) as refused:
                read(made, name, '0' * 64)
            self.assertEqual(refused.exception.reason, 'no_key')


class SealedDiscardTests(Sealed, under_way.SpeechTests):
    def dictated(self):
        return speech.recorded(self.membership, [speech.pcm(16_000)], store=self.store, typed=under_way.TYPED)[0]

    def test_a_visit_at_whatever_point_of_the_way(self):
        """As with a dictation, also between its pieces and between its parts."""
        number, met, most = 0, [''], []
        while len(met) > number:
            number += 1
            made, job, service = self.visit(), worker.claim_next(), speech.InTurn(ONE, bills=True)

            def pressed():
                self.discard(made)
                most.append(len(service.sent) + Run.objects.filter(state=Run.SENDING).count())
            with self.subTest(number), mock.patch.object(worker.client, 'engine', return_value=service), \
                    self.assertNoLogs('dictation', 'ERROR'), under_way.before_statement(number, pressed) as met:
                worker.run_job(job)
            if len(met) < number:
                break
            self.taken(made)
            self.assertLessEqual(len(service.sent), most.pop(), met[number - 1])
            SWEEPS(timezone.now())
            self.assertEqual((left(), holding()), (set(), set()), met[number - 1])
        self.assertGreater(number, 25, 'the control: that many points there are')
        self.assertEqual((len(service.sent), Dictation.objects.get().state), (2, Dictation.WRITING), 'and without a press')

    def test_as_another_removes_its_files(self):
        """The worker the pieces whose sound it has joined, or the sweep what no row names any more: between whatever two
        calls of the file system the press or the sweep comes, nothing is told and nothing of it is left."""
        def worked():
            self.work(speech.InTurn(ONE, bills=True))

        for name, act, meanwhile in (
                ('the worker', worked, lambda: self.discard(made)),
                ('the press', lambda: self.discard(made),
                 lambda: sweeps.sweep_orphans(timezone.now() + sweeps.ORPHAN_AGE))):
            for number in itertools.count(1):
                made, done = self.dictated(), []
                joined = Dictation.objects.filter(pk=made.pk).exclude(wav_name='')
                with self.subTest(name, number=number), self.assertNoLogs('dictation', 'WARNING'), \
                        before_call(number, lambda: done.append(meanwhile()),
                                    once=joined.exists if act is worked else lambda: True):
                    act()
                if act is worked and not done:
                    self.discard(made)
                self.taken(made)
                SWEEPS(timezone.now())
                self.assertEqual((left(), holding()), (set(), set()), (name, number))
                if not done:
                    break
            self.assertGreater(number, 8, 'the control: that many points there are')

    def test_it_needs_no_key(self):
        """And its practice, of which nothing lies sealed after it, is given its first key as ever."""
        practices = models.FileKey.objects.all()
        for name, lose in (('it is away', lambda: os.environ.pop(file_crypto.KEK_NAME)),
                           ('it is another', lambda: os.environ.update({file_crypto.KEK_NAME: kek_text()})),
                           ("the practice's row is gone", lambda: practices._raw_delete('default'))):
            for make in (self.visit, self.dictated):
                practices._raw_delete('default')
                with self.subTest(name, of=make.__name__), speech.sealing('on'), self.assertNoLogs('dictation', 'ERROR'):
                    made = make()
                    self.assertEqual((practices.count(), dm.RecordingKey.objects.get().dictation_id), (1, made.pk))

                    def pressed(_request):
                        lose()
                        self.discard(made)
                    service = speech.InTurn(ONE, before_send=pressed)
                    self.work(service)
                    self.stands_in(made)
                    self.assertEqual(len(service.sent), 1)
                    self.gone_after(made)

    def test_one_that_was_not_written_down_for_want_of_its_key(self):
        made = self.visit()
        os.environ.pop(file_crypto.KEK_NAME)
        with self.assertLogs('dictation.worker', 'ERROR') as told:
            self.assertFailed(made, self.work(speech.InTurn(ONE)), jobs.UNAVAILABLE)
        self.assertIn('(no_key)', told.output[0])
        self.discard(made)
        self.taken(made)
        self.assertEqual((left(), holding()), (set(), set()))

    def test_while_its_sound_is_played(self):
        """The page has asked for a piece, and the Discard comes before that is read."""
        for name, make in (('read_segment', self.visit), ('read_wav', self.dictated)):
            made, read = make(), getattr(audio_store, name)
            if name == 'read_wav':
                self.work(speech.InTurn(ONE))
            client = ds.doctor_client(self.user)
            path = f'/api/dictations/{made.pk}/audio?part=0'
            self.assertEqual(client.get(path).status_code, 200, 'the control')

            def pressed(*asked):
                self.discard(made)
                return read(*asked)
            with self.subTest(name), mock.patch.object(audio_store, name, side_effect=pressed), \
                    self.assertNoLogs('dictation', 'ERROR'):
                self.assertEqual(client.get(path).status_code, 404)
            self.taken(made)

    def test_what_looks_through_the_stored_files_passes_over_all_of_it(self):
        """The server was stopped before it could remove them, the send is still out, and no row of a key is left."""
        made, seen = self.visit(), []

        def looked_through(_request):
            self.discard(made, stopped=True)
            models.FileKey.objects.all()._raw_delete('default')
            sealed, kept = sealing.run(write=True, by=ds.OPERATOR), Dictation.objects.get()
            seen.append((dict(sealed.counts), sealed.problems, models.FileKey.objects.count(),
                         [sealing.key_is_lost(self.workspace.pk, one) for one in (None, made.pk, kept.pk)]))
        self.work(speech.InTurn(ONE, before_send=looked_through))
        self.assertEqual(seen, [({}, [], 0, [False] * 3)])
        self.assertEqual(left(), {'Dictation', 'DictationJob', 'DictationRun'})
        self.assertEqual({path.name: path.read_bytes() for path in self.folder(made).iterdir()}, self.copies)
        self.assertNothingOpens(made)
        another = self.dictated()  # what no row names holds up nobody's first key
        self.assertEqual((models.FileKey.objects.count(), dm.RecordingKey.objects.get().dictation_id), (1, another.pk))
        for after, removed in ((0 * sweeps.ORPHAN_AGE, 0), (sweeps.ORPHAN_AGE, len(self.copies))):
            self.assertEqual(sweeps.sweep_orphans(timezone.now() + after)['orphan_files'], removed)
        self.assertEqual([self.folder(one).exists() for one in (made, another)], [False, True])

    def test_at_whatever_point_of_the_act_that_seals_what_is_stored(self):
        """It was stored plain, before the switch. The act goes on without it, and names no problem."""
        number, met = 0, ['']
        while len(met) > number:
            number += 1
            models.FileKey.objects.all()._raw_delete('default')
            with override_settings(FILES_ENCRYPTION='off'):
                made = self.visit()
            with self.subTest(number), self.assertNoLogs('dictation', 'ERROR'), \
                    under_way.before_statement(number, lambda: self.discard(made)) as met:
                done = sealing.run(write=True, by=ds.OPERATOR)
            if len(met) < number:
                break
            under_way.DiscardCase.taken(self, made)
            self.assertEqual((done.problems, done.more, self.folder(made).exists(), left(), holding()),
                             ([], False, False, set(), set()), met[number - 1])
        self.assertGreater(number, 12, 'the control: that many points there are')
        self.assertEqual(dict(done.counts), {('segment', sealing.SEALED): 2}, 'and without a press')
