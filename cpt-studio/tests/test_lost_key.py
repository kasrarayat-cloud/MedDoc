"""The row of a key is gone while what it sealed still lies there (F1; studio.file_crypto, dictation.recording_key):
a practice's own (studio_filekey), or one recording's (dictation_recordingkey), as in a database put back from a backup
older than the key.

A second key would open none of it, and the lost row could not go back in beside it. So none is made: nothing is stored
for that practice, or for that recording, and the act seals nothing of it, until the row is back - and then everything
opens -, or until nothing of it lies sealed any more. A practice of which nothing lies sealed is given its first key as
ever, also when two first files come at the same moment.

Synthetic data only; every key is made here and lives in the test's environment."""
from __future__ import annotations

import contextlib
import errno
import itertools
import os
import uuid
from types import SimpleNamespace
from unittest import mock

from django.db import transaction
from django.db.models import QuerySet
from django.test import TestCase, TransactionTestCase

from dictation import audio_store
from dictation import models as dm
from studio import disposal, exports, file_crypto, models, sealing, storage
from tests import dictation_support as ds
from tests.support import coding as f
from tests.test_billing_races import in_a_thread, waiting_on_a_lock
from tests.test_dictation_store import before_call
from tests.test_disposal import changed_rows, installer_idle, snapshot
from tests.test_seal_stored_files import KINDS, OLDER, StoredCase
from tests.test_sealed_files import PDF, SENTENCE

# one more file of each kind, and what its store refuses it with
REFUSED = {'original': storage.StoreKeyUnavailable, 'report': exports.NotMade,
           **dict.fromkeys(('segment', 'recording', 'note'), file_crypto.KeyUnavailable)}
STORED = dict.fromkeys(REFUSED)
LEFT, NO_KEY = 'cannot be read or sealed now', 'no key opens it'  # what the act says of a file that it left


@contextlib.contextmanager
def withheld(path):
    """The disk does not give the file at ``path``: whoever opens it is refused, root too."""
    real = os.open

    def opened(name, *args, **kwargs):
        if os.path.basename(os.fspath(name)) == path.name:
            raise PermissionError(errno.EACCES, 'synthetic')
        return real(name, *args, **kwargs)
    with mock.patch.object(os, 'open', opened):
        yield


def taken(rows):
    """``rows`` out of their table, as a database from before them has it; what puts them back as they were."""
    model, kept = rows.model, list(rows.values())
    rows._raw_delete('default')
    return lambda: model.objects.bulk_create([model(**row) for row in kept])


class LostCase(StoredCase):
    def sealed(self, *kinds) -> tuple:
        """(a practice of which ``kinds`` lie sealed and everything else plain, how its files read)."""
        self.turn('off')
        made = self.practice()
        self.older_report(made)
        reads = self.reads(made)
        self.turn('on')
        for kind, pk, lock_id in sealing._stored(made.ws.pk):
            if (OLDER if kind.lock is models.ReportArtifact else kind.name) in kinds:
                self.assertEqual(sealing._step(kind, made.ws.pk, pk, lock_id, True, {}), sealing.SEALED)
        return made, reads

    def stores(self, made) -> dict:
        """What comes of storing one more file of each kind for the practice: {kind: what refused it, or None}."""
        practice, dictation = made.ws.pk, dm.Dictation.objects.get(pk=made.dictation.pk)
        found = {}
        for kind, store in {
                'original': lambda: storage.store_original(practice, PDF, 'synthetic.pdf'),
                'report': lambda: exports._kept(practice, uuid.uuid4(), SENTENCE, 'pdf'),
                'segment': lambda: audio_store.store_segment(dictation, SENTENCE),
                'recording': lambda: audio_store.store_wav(dictation, SENTENCE),
                'note': lambda: audio_store.store_note_file(dictation, 'pdf', PDF)}.items():
            try:
                store()
                found[kind] = None
            except tuple(REFUSED.values()) as refused:
                found[kind] = type(refused)
        return found


class PracticeTests(LostCase, TestCase):
    def setUp(self):
        super().setUp()
        self.turn('on')
        storage.seal_record(ds.practice().pk, 'key', b'')  # another practice's: the site's own key is seen to be right

    def lost(self, made):
        """The practice's key and its recording's out of the database; what puts both back."""
        back = [taken(models.FileKey.objects.filter(workspace_id=made.ws.pk)),
                taken(dm.RecordingKey.objects.filter(dictation=made.dictation))]
        return lambda: [put() for put in back]

    def test_whatever_of_it_lies_sealed_it_stores_nothing_and_gets_no_second_key(self):
        for kind in (*KINDS, OLDER):
            with self.subTest(sealed=kind):
                made, reads = self.sealed(kind)
                back = self.lost(made)
                rows, files = snapshot(), self.on_disk()
                self.assertEqual(self.stores(made), REFUSED)
                self.assertEqual((changed_rows(rows, snapshot()), self.on_disk()), (set(), files))
                back()
                self.assertEqual(self.reads(made), reads)
                self.assertEqual(self.stores(made), STORED)

    def test_a_visit_is_found_by_its_pieces_and_is_recorded_on_once_the_rows_are_back(self):
        """All that lies sealed of its practice is what was recorded of it so far."""
        ws = ds.practice()
        made = SimpleNamespace(ws=ws, dictation=ds.visit(ds.owner(ws)[1]))
        piece = audio_store.store_segment(made.dictation, SENTENCE)
        dm.AudioSegment.objects.create(dictation=made.dictation, index=1, client_key=uuid.uuid4(), size=piece.size,
                                       sha256=piece.sha256, stored_name=piece.name)
        back = self.lost(made)
        rows, files = snapshot(), self.on_disk()
        self.assertEqual(self.stores(made), REFUSED)
        self.assertEqual((changed_rows(rows, snapshot()), self.on_disk()), (set(), files))
        back()
        self.assertEqual(self.stores(made), STORED)
        self.assertEqual(audio_store.read_segment(made.dictation, piece.name, piece.sha256), SENTENCE)

    def test_a_file_that_cannot_be_read_now_may_be_a_sealed_one_and_one_missing_or_changed_is_none(self):
        """Nobody can say that the first is plain, so no key is made beside it; the others hold up nothing."""
        made, _ = self.sealed()
        with mock.patch.object(storage, '_read_bytes', side_effect=PermissionError):
            self.assertEqual(self.stores(made), REFUSED)
        made.paths['original'].write_bytes(PDF + b'changed')
        made.paths['converted'].unlink()
        self.assertEqual(self.stores(made), STORED)

    def test_a_file_whose_row_is_gone_when_it_is_read_is_none(self):
        """Deleted since the files were listed."""
        made, gone = self.sealed()[0], self.sealed('original')[0]
        with mock.patch.object(sealing, '_stored', return_value=list(sealing._stored(gone.ws.pk))):
            self.assertEqual(self.stores(made), STORED)

    def test_a_recording_that_is_deleted_as_it_is_looked_at_is_none(self):
        """Between whatever two calls of the file system: it is missing then, and never one that cannot be read now."""
        made, _ = self.sealed()
        folder = made.paths['segment'].parent
        for number in itertools.count(1):
            gone = []
            with before_call(number, lambda: gone.append(folder.rename(folder.with_name('gone')))):
                self.assertFalse(sealing.key_is_lost(made.ws.pk), number)
            if not gone:
                break
            folder.with_name('gone').rename(folder)
        self.assertGreater(number, 20, 'the control: that many points there are')

    def test_the_act_names_what_it_left_and_seals_the_others(self):
        (made, reads), other = self.sealed('original', 'segment'), self.sealed()
        back, before = self.lost(made), self.stored(made)
        out, refusal = self.refused()
        self.assertIn('Still plain: 12 (originals 1, converted PDFs 2, reports 4, recording segments 1, recordings 2, '
                      'signed files 2). Sealed already: 0.', out)
        self.assertEqual((refusal.count(NO_KEY), refusal.count(LEFT)), (2, 0))
        with mock.patch.object(sealing, 'key_is_lost', wraps=sealing.key_is_lost) as asked:
            out, refusal = self.refused('--write')
        self.assertIn('Sealed now: 7 (', out)
        # a plain one, which there is no key to seal with, is not told as one that no key opens
        self.assertEqual((refusal.count(NO_KEY), refusal.count(LEFT)), (2, 5))
        for named in (f'original {made.pks["original"]}', f'segment {made.pks["segment"]}'):
            self.assertIn(f'{named}: {NO_KEY}', refusal)
        event = models.SecurityEvent.objects.filter(event=sealing.EVENT).latest('created_at').data
        self.assertEqual([event[each] for each in ('sealed', 'no_key', 'failed')], [7, 2, 5])
        # each answer has read the files of its practice, or of its recording: it is asked for once, not at every file
        self.assertCountEqual([call.args for call in asked.call_args_list], [
            args for each in (made, other[0]) for args in ((each.ws.pk,), (each.ws.pk, each.dictation.pk))])
        self.assertSealed(*other)
        self.assertEqual(self.stored(made), before)
        self.assertFalse(models.FileKey.objects.filter(workspace_id=made.ws.pk).exists()
                         or dm.RecordingKey.objects.filter(dictation=made.dictation).exists())
        back()
        self.assertIn('Sealed now: 5 (', self.act('--write'))
        self.assertSealed(made, reads)

    def test_of_a_plain_file_the_act_never_says_that_no_key_opens_it(self):
        """A practice that has no key yet, of which the disk does not give one file: nobody can say that this one lies
        plain, so no first key is made, and nothing of the practice is sealed. But no key of it is missing."""
        made, reads = self.sealed()
        before, keys = self.stored(made), models.FileKey.objects.count()
        for kind in ('original', 'note'):  # a document's, and a dictation's
            with self.subTest(kind), withheld(made.paths[kind]):
                out, refusal = self.refused('--write', '--workspace-id', str(made.ws.pk))
                self.assertIn('Sealed now: 0 (', out)
                self.assertEqual((refusal.count(LEFT), refusal.count(NO_KEY)), (7, 0))
        self.assertEqual((self.stored(made), models.FileKey.objects.count()), (before, keys))
        self.act('--write', '--workspace-id', str(made.ws.pk))
        self.assertSealed(made, reads)

    def test_it_stores_again_once_nothing_of_it_lies_sealed_any_more(self):
        """What ops/INSTALL.md says of rows that are gone for good."""
        made, reads = self.sealed('original')
        self.lost(made)
        self.assertEqual(self.stores(made), REFUSED)
        plan = disposal.plan(disposal.document_scope(made.encounter.pk), by='Synthetic Operator',
                             reason='Synthetic: its file is lost.')
        with installer_idle():
            disposal.execute(plan.pk, by='Synthetic Operator', approved_by='Synthetic Approver',
                             authorization_ref='synthetic@0000000')
        self.assertEqual(self.stores(made), STORED)
        for kind in ('segment', 'recording', 'note'):
            self.assertEqual(made.paths[kind].read_bytes(), reads[kind])


class RecordingTests(LostCase, TestCase):
    def test_a_recording_gets_no_second_key_of_its_own_and_holds_up_no_other(self):
        for kind in ('segment', 'recording'):
            with self.subTest(sealed=kind):
                made, reads = self.sealed(kind)
                back = taken(dm.RecordingKey.objects.filter(dictation=made.dictation))
                before, own = self.stored(made), ('segment', 'recording')
                self.assertEqual(self.stores(made), {**STORED, **{each: REFUSED[each] for each in own}})
                another = ds.dictation(models.Membership.objects.get(workspace=made.ws))
                with mock.patch.object(storage, '_read_bytes', side_effect=PermissionError):  # a document's: not asked
                    piece = audio_store.store_segment(another, SENTENCE)
                self.assertEqual(audio_store.read_segment(another, piece.name, piece.sha256), SENTENCE)
                _, refusal = self.refused('--write', '--workspace-id', str(made.ws.pk))
                self.assertTrue(refusal.startswith('2 stored file(s) were left as they are.'), refusal)
                for each, named in (('segment', 'segment'), ('recording', 'recording of dictation')):
                    self.assertIn(f'{named} {made.pks[each]}: {NO_KEY if each == kind else LEFT}', refusal)
                self.assertEqual({each: self.stored(made)[each] for each in own}, {each: before[each] for each in own})
                self.assertFalse(dm.RecordingKey.objects.filter(dictation=made.dictation).exists())
                back()
                self.assertEqual((self.reads(made), self.stores(made)), (reads, STORED))
                self.act('--write', '--workspace-id', str(made.ws.pk))
                self.assertSealed(made, reads)

    def test_a_damaged_row_is_told_apart_from_a_file_that_the_disk_does_not_give(self):
        """For the first ops/INSTALL.md has the row deleted and put back; for the second no row is deleted."""
        made, reads = self.sealed('segment', 'recording', 'note')
        rows = dm.RecordingKey.objects.filter(dictation=made.dictation)
        whole = bytes(rows.get().wrapped_key)
        QuerySet.update(rows, wrapped_key=whole[:-1] + bytes([whole[-1] ^ 1]))
        for write in ((), ('--write',)):
            with self.subTest(write), withheld(made.paths['note']):
                _, refusal = self.refused(*write, '--workspace-id', str(made.ws.pk))
                self.assertTrue(refusal.startswith('3 stored file(s) were left as they are.'), refusal)
                for named, said in ((f'segment {made.pks["segment"]}', NO_KEY),
                                    (f'recording of dictation {made.pks["recording"]}', NO_KEY),
                                    (f'signed file {made.pks["note"]}', LEFT)):
                    self.assertIn(f'{named}: {said}', refusal)
        QuerySet.update(rows, wrapped_key=whole)
        self.act('--workspace-id', str(made.ws.pk))
        self.assertSealed(made, reads)


class FirstFilesTests(LostCase, TransactionTestCase):
    """Two first files of a practice, and of a recording, that has no key yet, each in a transaction of its own: one
    key, and both open."""

    def setUp(self):
        super().setUp()
        self.turn('on')
        self.ws = ds.practice()
        self.user, membership = ds.owner(self.ws)
        self.dictation = ds.dictation(membership)

    def upload(self):
        f.upload(f.encounter(self.ws, self.user), self.user, data=PDF)

    def piece(self):
        part = audio_store.store_segment(self.dictation, SENTENCE)
        dm.AudioSegment.objects.create(dictation=self.dictation, index=self.dictation.segments.count(), size=part.size,
                                       client_key=uuid.uuid4(), sha256=part.sha256, stored_name=part.name)

    def assertOneKey(self, store):
        if store == self.upload:
            self.assertEqual([storage.read_own_original(self.ws.pk, row) for row in models.SourceFile.objects.all()],
                             [PDF, PDF])
            self.assertEqual(models.FileKey.objects.count(), 1)
        else:
            self.assertEqual([audio_store.read_segment(self.dictation, row.stored_name, row.sha256)
                              for row in dm.AudioSegment.objects.all()], [SENTENCE, SENTENCE])
            self.assertEqual(dm.RecordingKey.objects.count(), 1)

    def test_the_second_waits_for_the_first_and_is_sealed_with_its_key(self):
        for store in (self.upload, self.piece):
            with self.subTest(store.__name__):
                with transaction.atomic():
                    store()  # its key is made and not committed
                    second = in_a_thread(store)
                    self.assertTrue(waiting_on_a_lock(1))
                second.join(60)
                self.assertOneKey(store)

    def test_the_first_is_committed_while_the_second_looks_at_what_lies_sealed(self):
        real = sealing.key_is_lost
        for store in (self.upload, self.piece):
            looked = []

            def meanwhile(*args, store=store, looked=looked):
                looked.append(args)
                if len(looked) == 1:
                    in_a_thread(store).join(60)
                return real(*args)
            with self.subTest(store.__name__), mock.patch.object(sealing, 'key_is_lost', meanwhile):
                with transaction.atomic():
                    store()
                self.assertGreater(len(looked), 1)
                self.assertOneKey(store)
