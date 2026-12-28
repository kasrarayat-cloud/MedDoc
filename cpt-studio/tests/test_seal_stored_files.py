"""What was stored before files were sealed, sealed by one act (F1; studio.sealing, `manage.py seal_stored_files`).

- It refuses while files are not being sealed, without the key-encryption key, and with one that is not the site's own.
- Without --write it counts and writes nothing: no row, no key, no file, no record.
- With it every kind of stored file is sealed in its place - originals, converted PDFs, reports, a dictation's segments,
  recording and signed files -, reads as before, and shows none of its words on the disk or in the database.
- What does not match its record, is missing or cannot be read is left exactly as it is, counted and named by its row's id;
  so is everything of a practice under a legal hold, and of one whose file key is damaged.
- Killed at any point - a process ended as kill -9 ends one -, it leaves every file readable, and run again it finishes.

Synthetic data only; every key is made here and lives in the test's environment."""
from __future__ import annotations

import contextlib
import hashlib
import io
import os
import re
import signal
import stat
import tempfile
import threading
import traceback
import uuid
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from django.conf import settings
from django.core.management import CommandError, call_command
from django.db import connection
from django.db.models import QuerySet
from django.test import TestCase, TransactionTestCase, override_settings
from django.utils import timezone

from dictation import audio_store, recording_key, sweeps, worker
from dictation import models as dm
from dictation.speech import audio
from dictation.speech import client as speech_client
from studio import disposal, exports, file_crypto, legal_hold, maintenance, models, sealing, storage
from tests import dictation_speech_support as speech
from tests import dictation_support as ds
from tests.support import coding as f
from tests.test_disposal import changed_rows, installer_idle, legacy, snapshot
from tests.test_legal_hold import another_can, hold
from tests.test_sealed_files import LOOKALIKE, PDF, SENTENCE, Sealing, kek_text

KINDS = ('original', 'converted', 'report', 'segment', 'recording', 'note')
OLDER = 'older report'  # one of the engine before the Fable build: a table of its own, which nothing reads any more
VACUUMED = ['studio_exportartifact', 'studio_reportartifact']
BY = 'Synthetic Operator'  # who runs an act that writes
Event = models.SecurityEvent


class StoredCase(Sealing):
    """Practices whose files were all stored while the switch was off, each file holding SENTENCE; then it is on."""
    switch = 'off'

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.state = Path(folder.name)
        override = override_settings(STATE_DIR=self.state, ORIGINALS_DIR=self.state / 'originals')
        override.enable()
        self.addCleanup(override.disable)
        super().setUp()

    def practice(self):
        """One stored file of every kind, the converted PDF named by two rounds; {kind: its naming row's id} in ``pks``."""
        ws = ds.practice()
        user, membership = ds.owner(ws)
        encounter = f.encounter(ws, user)
        revision = f.upload(encounter, user, data=PDF)
        view, digest, _ = storage.store_original(ws.pk, PDF + b'converted', 'converted.pdf')
        rounds = [models.CodingRound.objects.create(
            encounter=encounter, revision=revision, number=number, trigger='upload', context={},
            state=models.CodingRound.FAILED,
            view_pdf_storage_name=view, view_pdf_sha256=digest) for number in (1, 2)]
        text = b'An export of this note. ' + SENTENCE
        report = models.ExportArtifact.objects.create(
            encounter=encounter, round=rounds[0], kind='draft', fmt='txt', filename='CPT-Studio-draft.txt', content=text,
            sha256=hashlib.sha256(text).hexdigest(), created_by=user)
        dictation = ds.dictation(membership, state=dm.Dictation.SIGNED)
        part = audio_store.store_segment(dictation, b'\x01\x00' + SENTENCE)
        segment = dm.AudioSegment.objects.create(dictation=dictation, index=0, client_key=uuid.uuid4(), size=part.size,
                                                 sha256=part.sha256, stored_name=part.name)
        wav = audio_store.store_wav(dictation, b'RIFF' + SENTENCE)
        dm.Dictation.objects.filter(pk=dictation.pk).update(wav_name=wav.name, wav_sha256=wav.sha256, wav_size=wav.size)
        dictation.refresh_from_db()
        printed = audio_store.store_note_file(dictation, 'pdf', PDF + b'signed')
        note = dm.NoteFile.objects.create(signature=dictation.signature, fmt='pdf', stored_name=printed.name,
                                          download_name='QuillMD-note.pdf', sha256=printed.sha256, size=printed.size,
                                          renderer_version='synthetic@1')
        original = encounter.files.get()
        return SimpleNamespace(
            ws=ws, user=user, encounter=encounter, dictation=dictation, view=view,
            pks={'original': original.pk, 'converted': min(row.pk for row in rounds), 'report': report.pk,
                 'segment': segment.pk, 'recording': dictation.pk, 'note': note.pk},
            paths={'original': storage.stored_path(original.storage_name), 'converted': storage.stored_path(view),
                   **{kind: audio_store.practice_folder(ws.pk) / str(dictation.pk) / stored.name
                      for kind, stored in (('segment', part), ('recording', wav), ('note', printed))}})

    def older_report(self, made):
        """The row of an older report of the practice's document, as that engine kept one."""
        legacy(made.encounter, made.user, 'sealed')
        text, rows = b'An older export. ' + SENTENCE, models.ReportArtifact.objects.filter(encounter=made.encounter)
        QuerySet.update(rows, content=text, sha256=hashlib.sha256(text).hexdigest())
        return rows.get()

    def reads(self, made) -> dict:
        """{kind: its bytes}, each as the app's own reader gives it; an older report's, when there is one, too."""
        view = SimpleNamespace(storage_name=made.view, sha256=models.CodingRound.objects.filter(
            view_pdf_storage_name=made.view).first().view_pdf_sha256)
        segment, note = dm.AudioSegment.objects.get(pk=made.pks['segment']), dm.NoteFile.objects.get(pk=made.pks['note'])
        dictation = dm.Dictation.objects.get(pk=made.dictation.pk)
        older = models.ReportArtifact.objects.filter(encounter=made.encounter)
        return {**{OLDER: exports.stored_bytes(made.ws.pk, row) for row in older},
                'original': storage.read_own_original(made.ws.pk, made.encounter.files.get()),
                'converted': storage.read_own_original(made.ws.pk, view),
                'report': exports.stored_bytes(made.ws.pk, models.ExportArtifact.objects.get(pk=made.pks['report'])),
                'segment': audio_store.read_segment(dictation, segment.stored_name, segment.sha256),
                'recording': audio_store.read_wav(dictation, dictation.wav_name, dictation.wav_sha256),
                'note': audio_store.read_note_file(dictation, note.stored_name, note.sha256)}

    def stored(self, made) -> dict:
        """{kind: its bytes as they are stored}, past every reader."""
        with connection.cursor() as cursor:
            cursor.execute('SELECT content FROM studio_exportartifact WHERE id = %s', [made.pks['report']])
            report = bytes(cursor.fetchone()[0])
        return {'report': report, **{kind: path.read_bytes() for kind, path in made.paths.items()}}

    def on_disk(self) -> dict:
        """{path: (its bytes, when it was last changed)} of every file of the state folder."""
        return {path: (path.read_bytes(), path.lstat().st_mtime_ns) for path in self.state.rglob('*') if path.is_file()}

    def assertSealed(self, made, reads, kinds=KINDS):
        """``kinds`` stand sealed and every other file plain; all read as ``reads`` has them, and no copy is left."""
        stored = self.stored(made)
        self.assertEqual({kind for kind in KINDS if stored[kind] != reads[kind]}, set(kinds))
        for kind in kinds:
            self.assertTrue(file_crypto.is_sealed(stored[kind]) or recording_key.is_sealed(stored[kind]), kind)
            self.assertNotIn(SENTENCE, stored[kind])
        self.assertEqual(self.reads(made), reads)
        self.assertEqual(self.copies(), [])

    def copies(self) -> list:
        return [path for path in self.state.rglob(f'*{storage.SEALING_SUFFIX}')]

    def act(self, *args) -> str:
        out = io.StringIO()
        call_command('seal_stored_files', *args, *(('--by', BY) if '--write' in args else ()), stdout=out)
        return out.getvalue()

    def refused(self, *args) -> tuple:
        """(what it printed, what it was refused with)."""
        out = io.StringIO()
        with self.assertRaises(CommandError) as refusal:
            call_command('seal_stored_files', *args, *(('--by', BY) if '--write' in args else ()), stdout=out)
        return out.getvalue(), str(refusal.exception)


class RefusedTests(StoredCase, TestCase):
    def assertUntouched(self, *args):
        rows, files = snapshot(), self.on_disk()
        out, refusal = self.refused(*args)
        self.assertEqual(out, '')
        self.assertEqual((changed_rows(rows, snapshot()), self.on_disk()), (set(), files))
        return refusal

    def test_it_does_nothing_while_files_are_not_being_sealed(self):
        self.practice()
        for args in ((), ('--write',)):
            self.assertIn('FILES_ENCRYPTION is off', self.assertUntouched(*args))

    def test_it_does_nothing_without_the_sites_key(self):
        self.practice()
        self.turn('on')
        for text in (None, 'not a key'):
            self.kek(text)
            for args in ((), ('--write',)):
                self.assertIn('no usable key', self.assertUntouched(*args))

    def test_it_does_nothing_with_a_key_that_is_not_the_one_the_files_are_sealed_with(self):
        """Another key would make every practice that has none a key the right one does not open."""
        made, _ = self.practice(), self.practice()
        self.turn('on')
        storage.seal_record(made.ws.pk, 'key', b'')
        self.kek(kek_text())
        for args in ((), ('--write',)):
            refusal = self.assertUntouched(*args)
            for said in ('opens none of the file keys of 1 practice(s)', 'not the key their files were sealed with',
                         'or their rows in studio_filekey are damaged', str(made.ws.pk), 'Put the right one back',
                         'if it is the right one, put those rows back from a database backup'):
                self.assertIn(said, refusal)
        self.assertEqual(models.FileKey.objects.count(), 1)

    def test_a_destroyed_practices_key_stops_nobody(self):
        self.turn('on')
        gone, made = ds.practice(), self.practice()
        storage.seal_record(gone.pk, 'key', b'')
        models.FileKey.objects.filter(workspace_id=gone.pk).update(wrapped_key=bytes(60), destroyed_at=timezone.now())
        self.assertEqual(sealing.unopened_keys(), [])
        self.act()
        self.assertEqual(self.reads(made)['original'], PDF)

    def test_an_unknown_practice_or_a_limit_that_is_none_is_refused(self):
        self.turn('on')
        self.assertIn('No practice has the id', self.assertUntouched('--workspace-id', str(uuid.uuid4())))
        self.assertIn('must be a UUID', self.assertUntouched('--workspace-id', 'Synthetic GI practice'))
        for args in (('--write', '--limit', '0'), ('--limit', '3')):
            self.assertIn('--limit is a whole number', self.assertUntouched(*args))

    def test_sealing_names_the_person_who_runs_it(self):
        self.practice()
        self.turn('on')
        rows, files = snapshot(), self.on_disk()
        for by in ((), ('--by', 'Platform operator')):  # nobody, and a role
            with self.assertRaisesRegex(CommandError, '--by'):
                call_command('seal_stored_files', '--write', *by, stdout=io.StringIO())
        self.assertEqual((changed_rows(rows, snapshot()), self.on_disk()), (set(), files))


class CountTests(StoredCase, TestCase):
    def test_a_run_without_write_counts_and_writes_nothing(self):
        self.practice(), self.practice()
        self.turn('on')
        rows, files = snapshot(), self.on_disk()
        self.assertEqual(self.act(), 'Counted, nothing written. Still plain: 12 (originals 2, converted PDFs 2, reports 2, '
                                     'recording segments 2, recordings 2, signed files 2). Sealed already: 0. Left under a '
                                     'legal hold: 0.\n')
        self.assertEqual((changed_rows(rows, snapshot()), self.on_disk()), (set(), files))
        self.assertFalse(models.FileKey.objects.exists() or Event.objects.filter(event=sealing.EVENT).exists())

    def test_it_counts_what_stands_sealed_beside_what_stands_plain(self):
        self.practice()
        self.turn('on')
        self.act('--write', '--limit', '2')
        f.upload(f.encounter(ds.practice(), f.user()), f.user(), data=PDF)  # one stored since
        self.assertIn('Still plain: 4 (originals 0, converted PDFs 0, reports 1, recording segments 1, recordings 1, signed '
                      'files 1). Sealed already: 3.', self.act())


class SealTests(StoredCase, TestCase):
    def test_every_stored_file_is_sealed_in_its_place_and_reads_as_before(self):
        made, other = self.practice(), self.practice()
        reads, other_reads, before = self.reads(made), self.reads(other), self.on_disk()
        rows = snapshot()
        self.turn('on')
        with mock.patch.object(disposal, '_vacuum') as vacuum:
            out = self.act('--write')
        self.assertIn('Sealed now: 12 (originals 2, converted PDFs 2, reports 2, recording segments 2, recordings 2, signed '
                      'files 2). Sealed already: 0. Left under a legal hold: 0.', out)
        vacuum.assert_called_once_with(VACUUMED)  # the old reports' pages
        for practice, expected in ((made, reads), (other, other_reads)):
            self.assertSealed(practice, expected)
            for path in practice.paths.values():
                self.assertEqual((stat.S_IMODE(path.stat().st_mode), path.stat().st_nlink), (0o600, 1))
        self.assertEqual(set(self.on_disk()), set(before))  # the same names, no file more
        # what the database gained: the keys and the run's record; what changed in it: the reports' bytes
        self.assertEqual({table for table, _ in changed_rows(rows, snapshot())},
                         {'studio_exportartifact', 'studio_filekey', 'studio_securityevent', 'dictation_recordingkey'})
        self.assertEqual((models.FileKey.objects.count(), dm.RecordingKey.objects.count()), (2, 2))
        event = Event.objects.get(event=sealing.EVENT)
        self.assertEqual(event.data, {'sealed': 12, 'already': 0, 'held': 0, 'changed': 0, 'missing': 0, 'no_key': 0,
                                      'failed': 0, 'more': False, 'problems': [], 'damaged': []})
        self.assertEqual(event.actor_label, BY)
        self.turn('off')  # a read never asks the switch
        self.assertEqual(self.reads(made), reads)

    def test_a_report_of_the_engine_before_is_sealed_too_and_nothing_else_of_its_row_changes(self):
        made = self.practice()
        row = self.older_report(made)
        reads, rows = self.reads(made), snapshot()
        self.assertIn(SENTENCE, reads[OLDER])
        self.turn('on')
        self.assertIn('Still plain: 7 (originals 1, converted PDFs 1, reports 2, ', self.act())
        with mock.patch.object(disposal, '_vacuum') as vacuum:
            self.assertIn('Sealed now: 7 (originals 1, converted PDFs 1, reports 2, ', self.act('--write'))
        vacuum.assert_called_once_with(VACUUMED)
        self.assertSealed(made, reads)
        before, after = rows['studio_reportartifact'][row.pk], snapshot()['studio_reportartifact'][row.pk]
        self.assertEqual({name for name in before if before[name] != after[name]}, {'content'})
        self.assertTrue(file_crypto.is_sealed(bytes(after['content'])))
        self.assertNotIn(SENTENCE, bytes(after['content']))
        self.assertIn('Sealed already: 7.', self.act())

    def test_a_second_run_finds_nothing_left_and_changes_nothing(self):
        made = self.practice()
        reads = self.reads(made)
        self.turn('on')
        self.act('--write')
        before = self.on_disk()
        with mock.patch.object(disposal, '_vacuum') as vacuum:
            self.assertIn('Still plain: 0 (', self.act())
            vacuum.assert_not_called()  # a count changes nothing
            self.assertIn('Sealed now: 0 (', self.act('--write'))
        vacuum.assert_called_once_with(VACUUMED)  # the run that sealed them may have been stopped
        self.assertEqual(self.on_disk(), before)
        self.assertSealed(made, reads)
        self.assertEqual(maintenance.verify_originals(every_file=True)['ok'], 2)  # the weekly check reads them

    def test_the_weekly_check_opens_sealed_files_and_tells_a_missing_key_from_a_change(self):
        made = self.practice()
        self.turn('on')
        self.act('--write')
        right, path = os.environ[file_crypto.KEK_NAME], made.paths['original']

        def found():
            counts = maintenance.verify_originals(every_file=True)
            return {name: count for name, count in counts.items() if count and name != 'checked'}
        self.assertEqual(found(), {'ok': 2})
        for text in (None, kek_text()):
            with self.subTest(kek=text and len(text)):
                self.kek(text)
                self.assertEqual(found(), {'unreadable': 2})
        self.kek(right)
        path.write_bytes(path.read_bytes()[:-1])
        self.assertEqual(found(), {'ok': 1, 'mismatch': 1})

    def test_one_practice_alone_and_a_few_at_a_time(self):
        made, other = self.practice(), self.practice()
        reads, other_reads = self.reads(made), self.reads(other)
        self.turn('on')
        self.act('--write', '--workspace-id', str(other.ws.pk))
        self.assertSealed(other, other_reads)
        self.assertSealed(made, reads, kinds=())
        self.assertEqual(Event.objects.get(event=sealing.EVENT).workspace_id, other.ws.pk)
        out = self.act('--write', '--limit', '4')
        self.assertIn('Sealed now: 4 (', out)
        self.assertIn('It stopped at its limit of 4: run it again for the rest.', out)
        self.assertSealed(made, reads, kinds=KINDS[:4])
        out = self.act('--write', '--limit', '4')
        self.assertIn('Sealed now: 2 (', out)
        self.assertNotIn('limit of', out)
        self.assertSealed(made, reads)

    def test_a_dictations_file_goes_only_after_its_copy_was_opened_and_synced(self):
        """What is on the disk at the rename, and the folder synced after it: audio_store.seal_in_place, as
        tests/test_sealed_files.py holds of storage.seal_in_place."""
        made, real = self.practice(), os.replace
        dictation = dm.Dictation.objects.get(pk=made.dictation.pk)
        for kind in ('segment', 'recording', 'note'):
            path, seen = made.paths[kind], []
            plain = path.read_bytes()

            def replace(copy, name, **folders):
                seen.append(((path.parent / name).read_bytes(), (path.parent / copy).read_bytes(), synced.call_count))
                return real(copy, name, **folders)
            with self.subTest(kind), mock.patch.object(audio_store.os, 'fsync', wraps=os.fsync) as synced, \
                    mock.patch.object(audio_store.os, 'replace', side_effect=replace):
                self.assertIs(audio_store.seal_in_place(dictation, path.name, hashlib.sha256(plain).hexdigest()), True)
                ((old, new, syncs),) = seen
                self.assertEqual((old, path.read_bytes()), (plain, new))
                self.assertNotIn(SENTENCE, new)
                self.assertEqual((syncs, synced.call_count), (1, 2))  # the copy before the rename, the folder after it

    def test_a_text_file_that_begins_as_a_sealed_one_does_is_plain_and_is_sealed(self):
        user = f.user()
        encounter = f.encounter(ds.practice(), user)
        f.upload(encounter, user, data=LOOKALIKE, filename='note.txt', media_type='text/plain')
        file = encounter.files.get()
        self.turn('on')
        storage.seal_record(encounter.workspace_id, 'key', b'')
        self.assertEqual(sealing.sealed_now(), {'originals': False, 'reports': False})
        self.assertIn('Sealed now: 1 (', self.act('--write'))
        self.assertNotIn(SENTENCE, storage.stored_path(file.storage_name).read_bytes())
        self.assertEqual(storage.read_original(file), LOOKALIKE)
        self.assertEqual(sealing.sealed_now(), {'originals': True, 'reports': False})

    def test_what_a_way_back_must_know_is_told_without_a_key(self):
        """studio.sealing.sealed_now, which the installer asks before it starts a pair (ops/install.py)."""
        made, none = self.practice(), {'originals': False, 'reports': False}
        self.turn('on')
        with mock.patch.object(storage, '_read_bytes', wraps=storage._read_bytes) as reads:
            self.assertEqual(sealing.sealed_now(), none)
        self.assertEqual({call.args for call in reads.call_args_list},  # a plain file is known by its first bytes
                         {(made.paths[kind], 37) for kind in ('original', 'converted')})
        self.act('--write')
        self.turn('off')
        self.kek(None)
        models.FileKey.objects.all().delete()  # a database from before the keys: the files are sealed all the same
        self.assertEqual(sealing.sealed_now(), {'originals': True, 'reports': True})
        with mock.patch.object(storage, '_read_bytes', side_effect=PermissionError), self.assertRaises(PermissionError):
            sealing.sealed_now()  # there and unreadable: nobody can say, so nobody does
        made.paths['original'].unlink()
        self.assertEqual(sealing.sealed_now(), {'originals': True, 'reports': True})  # the converted PDF
        made.paths['converted'].unlink()
        self.assertEqual(sealing.sealed_now(), {'originals': False, 'reports': True})
        with override_settings(ORIGINALS_DIR=self.state / 'lost'):  # the whole store gone, as a restore can find it
            self.assertEqual(sealing.sealed_now(), {'originals': False, 'reports': True})
            self.assertFalse((self.state / 'lost').exists())

    @override_settings(DICTATION='on', SYNTHETIC_ONLY=True)
    def test_a_visit_is_sealed_while_it_is_recorded_and_is_written_down_whole(self):
        """Its sound stays in its pieces: two were stored before the act, which stops between them, and two come in later."""
        take, said = speech.noise(4), []

        def store_segment(dictation, data):
            if dictation.segments.count() == 2:
                self.turn('on')
                said.extend((self.act(), self.act('--write', '--limit', '1')))
            return audio_store.store_segment(dictation, data)
        made, job = speech.recorded_visit(ds.owner(ds.practice())[1], [take], piece=32_000,
                                          store=SimpleNamespace(store_segment=store_segment))
        pieces = list(made.segments.order_by('index'))
        folder = audio_store.practice_folder(made.workspace_id) / str(made.pk)

        def sealed() -> list:
            return [recording_key.is_sealed((folder / piece.stored_name).read_bytes()) for piece in pieces]
        self.assertEqual(sealed(), [True, False, True, True])
        service = speech.InTurn(speech.fake.load_script('visit_short'))
        with mock.patch.object(speech_client, 'engine', return_value=service):
            worker.run_job(worker.claim_next())
        job.refresh_from_db()
        self.assertEqual((job.state, [one['data'][audio.HEADER_BYTES:] == take for one in service.sent]),
                         (job.SUCCEEDED, [True]))
        said.append(self.act('--write'))
        for out, counted, already in zip(said, ('Still plain: 2', 'Sealed now: 1', 'Sealed now: 1'), (0, 0, 3)):
            segments = counted.split()[-1]
            self.assertIn(f'{counted} (originals 0, converted PDFs 0, reports 0, recording segments {segments}, recordings '
                          f'0, signed files 0). Sealed already: {already}.', out)
        self.assertEqual((sealed(), b''.join(audio_store.read_segment(made, piece.stored_name, piece.sha256)
                                             for piece in pieces) == take), ([True] * 4, True))

    def test_a_report_that_only_begins_as_a_sealed_one_does_is_plain(self):
        made = self.practice()
        with connection.cursor() as cursor:
            cursor.execute('UPDATE studio_exportartifact SET content = %s, sha256 = %s WHERE id = %s',
                           [LOOKALIKE, hashlib.sha256(LOOKALIKE).hexdigest(), made.pks['report']])
        self.turn('on')
        storage.seal_record(made.ws.pk, 'key', b'')
        self.assertEqual(sealing.sealed_now(), {'originals': False, 'reports': False})
        self.act('--write')
        self.assertEqual(sealing.sealed_now(), {'originals': True, 'reports': True})
        self.assertEqual(self.reads(made)['report'], LOOKALIKE)


class LeftAloneTests(StoredCase, TestCase):
    """What cannot be sealed safely is left as it is, counted and named by its row's id; the rest is sealed."""

    def problem(self, spoil, outcome, kind='original'):
        """The act with one file spoilt: that file named, untouched, and every other one sealed."""
        made = self.practice()
        reads = self.reads(made)
        spoil(made)
        self.turn('on')
        before = self.stored(made) if outcome != 'missing' else None
        rest = len(KINDS) - 1
        out, refusal = self.refused('--workspace-id', str(made.ws.pk))
        self.assertIn(f'Still plain: {rest} (', out)
        self.assertIn(str(made.pks[kind]), refusal)
        out, refusal = self.refused('--write', '--workspace-id', str(made.ws.pk))
        self.assertIn(f'Sealed now: {rest} (', out)
        self.assertTrue(refusal.startswith('1 stored file(s) were left as they are.'), refusal)
        self.assertIn(str(made.pks[kind]), refusal)
        self.assertNotIn(SENTENCE.decode(), refusal)
        event = Event.objects.filter(event=sealing.EVENT).latest('created_at')
        self.assertEqual((event.data['sealed'], event.data[outcome]), (rest, 1))
        self.assertEqual(event.data['problems'], [[outcome, kind, str(made.pks[kind])]])
        if before is not None:
            self.assertEqual(self.stored(made)[kind], before[kind])
        self.assertEqual(self.copies(), [])
        return made, reads

    def test_a_file_whose_bytes_are_not_the_recorded_ones(self):
        for kind in ('original', 'converted', 'segment', 'recording', 'note'):
            with self.subTest(kind=kind):
                self.turn('off')
                self.problem(lambda made, kind=kind: made.paths[kind].write_bytes(PDF + b'another file'), 'changed', kind)

    def test_a_report_whose_bytes_are_not_the_recorded_ones(self):
        def spoil(made):
            with connection.cursor() as cursor:
                cursor.execute('UPDATE studio_exportartifact SET content = %s WHERE id = %s',
                               [b'another file', made.pks['report']])
        self.problem(spoil, 'changed', 'report')

    def test_a_file_that_is_missing(self):
        for kind in ('original', 'recording'):
            with self.subTest(kind=kind):
                self.turn('off')
                self.problem(lambda made, kind=kind: made.paths[kind].unlink(), 'missing', kind)

    def test_a_link_in_a_files_place_is_never_followed(self):
        outside = self.state / 'outside.pdf'
        for kind in ('original', 'note'):
            with self.subTest(kind=kind):
                self.turn('off')

                def spoil(made, kind=kind):
                    outside.write_bytes(made.paths[kind].read_bytes())
                    made.paths[kind].unlink()
                    made.paths[kind].symlink_to(outside)
                made, _ = self.problem(spoil, 'changed', kind)
                self.assertTrue(made.paths[kind].is_symlink())
                self.assertIn(SENTENCE, outside.read_bytes())

    def test_a_row_that_names_another_practices_file(self):
        made, other = self.practice(), self.practice()
        plain = other.paths['converted'].read_bytes()
        models.CodingRound.objects.filter(view_pdf_storage_name=made.view).update(
            view_pdf_storage_name=other.view, view_pdf_sha256=hashlib.sha256(plain).hexdigest())
        self.turn('on')
        _, refusal = self.refused('--write', '--workspace-id', str(made.ws.pk))
        self.assertIn(f'converted PDF of round {made.pks["converted"]}: not the recorded bytes', refusal)
        self.assertEqual(other.paths['converted'].read_bytes(), plain)

    def test_a_file_that_cannot_be_written_now(self):
        """A full disk: nothing changes, no copy is left, and the next run seals it."""
        made = self.practice()
        reads = self.reads(made)
        self.turn('on')
        for seam in (mock.patch.object(storage.os, 'fsync', side_effect=OSError(28, 'No space left on device')),
                     mock.patch.object(storage.os, 'replace', side_effect=OSError(28, 'No space left on device'))):
            with seam:
                out, refusal = self.refused('--write')
            self.assertIn('Sealed now: ', out)
            self.assertTrue(refusal.startswith('5 stored file(s) were left as they are.'), refusal)
            self.assertEqual(refusal.count('cannot be read or sealed now'), 5)
            self.assertSealed(made, reads, kinds=('report',))  # the one that lies in the database
        self.act('--write')
        self.assertSealed(made, reads)

    def test_a_key_that_changes_in_the_middle_of_a_run_replaces_no_file_of_a_practice_that_has_none(self):
        """The site's key is asked for when a run begins. Under one that stands there later no practice is made a key:
        its plain files would be gone, and in their place sealed ones that the right key does not open."""
        first, second = self.practice(), self.practice()
        reads, plain = [self.reads(made) for made in (first, second)], self.stored(second)
        self.turn('on')
        right, other, step = os.environ[file_crypto.KEK_NAME], kek_text(), sealing._step

        def and_the_key_changes(*args):
            outcome = step(*args)
            os.environ[file_crypto.KEK_NAME] = other
            return outcome
        with mock.patch.object(sealing, '_step', and_the_key_changes):
            out, refusal = self.refused('--write')
        self.assertIn('Sealed now: 1 (originals 1, ', out)
        left = [pk for made in (first, second) for kind, pk in made.pks.items() if (made, kind) != (first, 'original')]
        self.assertEqual([str(pk) for pk in left if f'{pk}: cannot be read or sealed now' not in refusal], [])
        self.assertEqual((self.stored(second), models.FileKey.objects.count()), (plain, 1))
        self.kek(right)
        self.act('--write')
        for made, read in zip((first, second), reads):
            self.assertSealed(made, read)

    def test_a_missing_piece_of_a_recording_that_is_whole_is_told_from_a_loss_as_the_manual_says(self):
        """A worker killed while it removes the pieces it joined leaves a row that names one that is gone."""
        joined, lost = (self.practice() for _ in range(2))
        dm.Dictation.objects.filter(pk=lost.dictation.pk).update(wav_name='')  # not joined yet: the piece was all of it
        for made in (joined, lost):
            made.paths['segment'].unlink()
        self.turn('on')
        for _ in range(2):  # and every run says it again
            _, refusal = self.refused('--write')
            self.assertEqual(refusal.count('segment '), 2)
            self.assertNotIn('recording of dictation', refusal)
        manual = (Path(settings.BASE_DIR) / 'ops' / 'INSTALL.md').read_text(encoding='utf-8')
        [question] = re.findall(r'docker exec cpt-studio-db psql [^"]*"(select [^"]*<id>)"', manual)
        for made, stored in ((joined, True), (lost, False)):
            with connection.cursor() as cursor:
                cursor.execute(question.replace('<id>', str(made.pks['segment'])))
                self.assertEqual(cursor.fetchall(), [(stored,)])

    def test_a_copy_that_does_not_read_back_never_takes_the_files_place(self):
        for module, spared in ((storage, KINDS[2:]), (audio_store, KINDS[:3])):
            with self.subTest(module.__name__):
                self.turn('off')
                made, real = self.practice(), module._read_back
                reads = self.reads(made)
                self.turn('on')

                def another(*args, real=real):
                    blob = real(*args)
                    return blob[:-1] + bytes([blob[-1] ^ 1])
                with mock.patch.object(module, '_read_back', side_effect=another):
                    _, refusal = self.refused('--write', '--workspace-id', str(made.ws.pk))
                self.assertTrue(refusal.startswith(f'{6 - len(spared)} stored file(s) were left as they are.'), refusal)
                self.assertSealed(made, reads, kinds=spared)
                self.act('--write', '--workspace-id', str(made.ws.pk))
                self.assertSealed(made, reads)

    def test_nothing_of_a_practice_under_a_legal_hold_is_touched(self):
        made, other = self.practice(), self.practice()
        reads, other_reads = self.reads(made), self.reads(other)
        hold(made.ws)
        self.turn('on')
        before = self.stored(made)
        self.assertIn('Still plain: 6 (', self.act())
        out = self.act('--write')
        self.assertIn('Sealed now: 6 (', out)
        self.assertIn('Left under a legal hold: 6.', out)
        self.assertEqual(self.stored(made), before)
        self.assertFalse(models.FileKey.objects.filter(workspace_id=made.ws.pk).exists())
        self.assertSealed(other, other_reads)
        hold(made.ws, on=False)
        self.act('--write')
        self.assertSealed(made, reads)

    def test_what_is_sealed_of_a_practice_under_a_legal_hold_is_counted_so_and_what_cannot_be_read_is_named(self):
        made = self.practice()
        reads = self.reads(made)
        self.turn('on')
        self.act('--write', '--limit', '4')
        hold(made.ws)
        rows, files = snapshot(), self.on_disk()
        self.assertIn('Still plain: 0 (', out := self.act())
        self.assertIn('Sealed already: 4. Left under a legal hold: 2.', out)
        self.assertEqual((changed_rows(rows, snapshot()), self.on_disk()), (set(), files))
        self.assertIn('Sealed already: 4. Left under a legal hold: 2.', self.act('--write'))
        self.assertSealed(made, reads, kinds=KINDS[:4])
        event = Event.objects.filter(event=sealing.EVENT).latest('created_at')
        self.assertEqual({name: event.data[name] for name in ('sealed', 'already', 'held')},
                         {'sealed': 0, 'already': 4, 'held': 2})
        made.paths['note'].unlink()
        out, refusal = self.refused('--write')
        self.assertIn('Sealed already: 4. Left under a legal hold: 1.', out)
        self.assertIn(f'signed file {made.pks["note"]}: missing', refusal)

    def test_a_hold_set_while_it_runs_is_read_under_the_lock_of_the_deletions(self):
        made = self.practice()
        self.turn('on')
        seen, real = [], legal_hold.is_held

        def read(workspace_id):
            seen.append(another_can())
            if len(seen) == 3:  # the second file's own reading
                hold(made.ws)
            return real(workspace_id)
        with mock.patch.object(legal_hold, 'is_held', read):
            out = self.act('--write')
        self.assertEqual(seen[0], {'delete': True, 'set': True})  # the practice's first reading, before any lock
        self.assertEqual(seen[1], {'delete': True, 'set': False})  # a file's: nobody sets one until it is done
        self.assertIn('Sealed now: 1 (', out)
        self.assertIn('Left under a legal hold: 5.', out)

    def test_a_file_whose_row_went_since_it_was_listed_is_passed_over(self):
        made, _ = self.practice(), self.turn('on')
        listed = [step for step in sealing._stored(made.ws.pk) if step[0].name == 'segment']
        self.assertEqual(len(listed), 1)
        dm.AudioSegment.objects.update(removed_at=timezone.now())
        before = self.on_disk()
        for kind, pk, lock_id in listed:
            self.assertEqual(sealing._step(kind, made.ws.pk, pk, lock_id, True, {}), sealing.GONE)
        self.assertEqual(self.on_disk(), before)
        for kind in sealing.KINDS:
            self.assertEqual(sealing._step(kind, made.ws.pk, 1 if kind.name == 'segment' else uuid.uuid4(), uuid.uuid4(),
                                           True, {}), sealing.GONE)
        # no key for a recording, or a practice, that is not there any more
        self.assertFalse(dm.RecordingKey.objects.exists() or models.FileKey.objects.exists())

    def test_a_disposal_planned_before_the_files_were_sealed_is_planned_again(self):
        """A plan names every file as it lies on the disk: what the act changed since makes it stale, and nothing goes."""
        made = self.practice()
        disposal.close(made.ws.pk, by='Synthetic Operator', reason='Synthetic: closed.')
        plan = disposal.plan(disposal.workspace_scope(made.ws.pk), by='Synthetic Operator', reason='Synthetic: closed.')
        self.turn('on')
        self.act('--write')
        reads = self.reads(made)

        def execute(plan):
            with installer_idle():
                return disposal.execute(plan.pk, by='Synthetic Operator', approved_by='Synthetic Approver',
                                        authorization_ref='synthetic@0000000')
        with self.assertRaisesRegex(disposal.Refused, 'stale'):
            execute(plan)
        self.assertEqual(self.reads(made), reads)
        execute(disposal.plan(disposal.workspace_scope(made.ws.pk), by='Synthetic Operator', reason='Synthetic: closed.'))
        self.assertFalse(made.paths['original'].exists() or made.paths['recording'].exists())
        self.assertIsNotNone(models.FileKey.objects.get(workspace_id=made.ws.pk).destroyed_at)


class DamagedKeyTests(StoredCase, TestCase):
    """One practice's row in studio_filekey is damaged beside another's that opens, so the site's key is the right one.
    That practice is left out whole and named; every other is sealed, also one with no file key yet, whose first is made
    though the damaged row is the first of all."""

    def setUp(self):
        super().setUp()
        made, self.new = {each.ws.pk: each for each in (self.practice(), self.practice())}, self.practice()
        self.read = {each.ws.pk: self.reads(each) for each in (*made.values(), self.new)}
        self.turn('on')
        for pk in made:
            storage.seal_record(pk, 'key', b'')
        rows = list(models.FileKey.objects.order_by('pk'))
        self.damaged, self.fine = (made[row.workspace_id] for row in rows)
        self.row, self.whole = models.FileKey.objects.filter(pk=rows[0].pk), bytes(rows[0].wrapped_key)
        self.row.update(wrapped_key=self.whole[:-1] + bytes([self.whole[-1] ^ 1]))
        self.told = ('The file keys of 1 practice(s) are damaged in the database (studio_filekey): '
                     f'{self.damaged.ws.pk}. ')

    def test_it_is_left_out_and_named_and_every_other_practice_is_sealed(self):
        rows, files, row = snapshot(), self.on_disk(), self.row.get().wrapped_key
        out, refusal = self.refused()
        self.assertIn('Still plain: 12 (', out)
        self.assertIn(self.told, out)
        self.assertIn('a damaged file key was left out', refusal)
        self.assertEqual((changed_rows(rows, snapshot()), self.on_disk()), (set(), files))
        out, refusal = self.refused('--write')
        self.assertIn('Sealed now: 12 (', out)
        for said in (self.told, 'until those rows are put back from a database backup', 'itself is right'):
            self.assertIn(said, out)
        self.assertIn('a damaged file key was left out', refusal)
        self.assertNotIn('were left as they are', refusal)
        for made in (self.fine, self.new):
            self.assertSealed(made, self.read[made.ws.pk])
        # nothing of it is sealed, under its own key or another: its files, its row, and no key for its recording
        self.assertSealed(self.damaged, self.read[self.damaged.ws.pk], kinds=())
        self.assertEqual({path: self.on_disk()[path] for path in self.damaged.paths.values()},
                         {path: files[path] for path in self.damaged.paths.values()})
        self.assertEqual((self.row.get().wrapped_key, models.FileKey.objects.count()), (row, 3))
        self.assertFalse(dm.RecordingKey.objects.filter(dictation=self.damaged.dictation).exists())
        self.assertEqual(Event.objects.get(event=sealing.EVENT).data, {
            'sealed': 12, 'already': 0, 'held': 0, 'changed': 0, 'missing': 0, 'no_key': 0, 'failed': 0, 'more': False,
            'problems': [], 'damaged': [str(self.damaged.ws.pk)]})

    def test_once_its_row_is_back_the_next_run_seals_it(self):
        self.refused('--write')
        self.row.update(wrapped_key=self.whole)
        out = self.act('--write')
        self.assertIn('Sealed now: 6 (', out)
        self.assertNotIn('damaged', out)
        for made in (self.damaged, self.fine, self.new):
            self.assertSealed(made, self.read[made.ws.pk])

    def test_a_run_for_one_practice_tells_it_too_and_fails_for_that_one_alone(self):
        for made in (self.fine, self.new):
            out = self.act('--write', '--workspace-id', str(made.ws.pk))
            self.assertIn('Sealed now: 6 (', out)
            self.assertIn(self.told, out)
            self.assertSealed(made, self.read[made.ws.pk])
        out, refusal = self.refused('--write', '--workspace-id', str(self.damaged.ws.pk))
        self.assertIn('Sealed now: 0 (', out)
        self.assertIn(self.told, out)
        self.assertIn('a damaged file key was left out', refusal)
        self.assertSealed(self.damaged, self.read[self.damaged.ws.pk], kinds=())


class KilledTests(StoredCase, TransactionTestCase):
    """The act in a process of its own, ended where kill -9 would end it: nothing after that point runs, no clean-up, no
    commit. Every file still reads, and the next run finishes."""

    DEAD = 9

    def killed(self, made, *patches):
        """The act on the practice in a child process that a patch ends (die)."""
        events = Event.objects.filter(event=sealing.EVENT)
        recorded = events.count()
        pid = os.fork()
        if pid == 0:
            try:
                self.parents = connection.connection  # the parent's connection: neither used nor closed by this process
                connection.connection = None
                with contextlib.ExitStack() as seams:
                    for patch in patches:
                        seams.enter_context(patch)
                    self.act('--write', '--workspace-id', str(made.ws.pk))
            except BaseException:  # noqa: BLE001 - shown, and the child ends here whatever it is
                traceback.print_exc()
            finally:
                os._exit(0)  # its end when no patch ended it
        _, status = os.waitpid(pid, 0)
        self.assertEqual(os.waitstatus_to_exitcode(status), self.DEAD, 'the point was never reached')
        self.assertEqual(events.count(), recorded)  # a run records itself last: one that is killed leaves no event

    @classmethod
    def die(cls, *args, **kwargs):
        os._exit(cls.DEAD)

    def after(self, owner, name, when=lambda *args: True):
        """``owner.name`` patched: once it has done its work - the first time ``when`` says so - the process ends."""
        real = getattr(owner, name)

        def act(*args, **kwargs):
            answer = real(*args, **kwargs)
            if when(*args):
                self.die()
            return answer
        return mock.patch.object(owner, name, act)

    def before(self, owner, name, when=lambda *args: True):
        real = getattr(owner, name)

        def act(*args, **kwargs):
            if when(*args):
                self.die()
            return real(*args, **kwargs)
        return mock.patch.object(owner, name, act)

    def half_written(self, suffix):
        """The copy of a file with ``suffix`` written half way, on the disk, when the process ends."""
        opening, real_open, real_fdopen = [], os.open, os.fdopen

        def opened(path, *args, **kwargs):
            fd = real_open(path, *args, **kwargs)
            if str(path).endswith(f'{suffix}{storage.SEALING_SUFFIX}'):
                opening.append(fd)
            return fd

        def fdopen(fd, *args, **kwargs):
            if fd not in opening:
                return real_fdopen(fd, *args, **kwargs)

            class Half:
                def __enter__(self):
                    return self

                def __exit__(self, *exc):
                    os._exit(1)  # not reached: write() ends the process

                def write(self, blob):
                    os.write(fd, blob[:len(blob) // 2])
                    KilledTests.die()
            return Half()
        return [mock.patch.object(os, 'open', opened), mock.patch.object(os, 'fdopen', fdopen)]

    def assertFinishes(self, made, reads, *, sealed, copies=0):
        """What the dead process left - ``sealed`` kinds, ``copies`` unfinished copies, every file reading as before -,
        and a new run ends the work."""
        self.assertEqual(self.reads(made), reads)
        stored = self.stored(made)
        self.assertEqual({kind for kind in KINDS if stored[kind] != reads[kind]}, set(sealed))
        self.assertEqual(len(self.copies()), copies)
        self.act('--write', '--workspace-id', str(made.ws.pk))
        self.assertSealed(made, reads)

    def test_every_point_a_stored_files_sealing_can_end_at(self):
        def copy_of(suffix):
            return lambda source, *args: str(source).endswith(f'{suffix}{storage.SEALING_SUFFIX}')
        first = ('original',)
        points = {
            'the key is committed, nothing sealed': (lambda: [self.after(sealing, 'make_key')], (), 0),
            'half the copy is written': (lambda: self.half_written('.pdf'), (), 1),
            'the copy is written and checked': (lambda: [self.before(os, 'replace')], (), 1),
            'the copy took the name': (lambda: [self.after(os, 'replace')], first, 0),
            'the folder is synced': (lambda: [self.after(storage, 'sync_folder')], first, 0),
            'half a segment is written': (lambda: self.half_written('.pcm'), KINDS[:3], 1),
            'a segment is written and checked': (lambda: [self.before(os, 'replace', copy_of('.pcm'))], KINDS[:3], 1),
            'a segment took the name': (lambda: [self.after(os, 'replace', copy_of('.pcm'))], KINDS[:4], 0),
            'a recording took the name': (lambda: [self.after(os, 'replace', copy_of('.wav'))], KINDS[:5], 0),
        }
        for point, (patches, sealed, copies) in points.items():
            with self.subTest(point):
                self.turn('off')
                made = self.practice()
                reads = self.reads(made)
                self.turn('on')
                self.killed(made, *patches())
                self.assertFinishes(made, reads, sealed=sealed, copies=copies)

    def test_every_point_a_reports_sealing_can_end_at(self):
        written = []

        def second(*args):  # seal_in_place reads the row back once it is written: before its commit
            written.append(args)
            return len(written) == 2
        points = {'the row is written, not committed': (lambda: [self.after(exports, '_as_made', second)], KINDS[:2]),
                  'the row is committed': (lambda: [self.after(sealing.Run, 'add', lambda run, kind, *args: kind == 'report')],
                                           KINDS[:3])}
        for point, (patches, sealed) in points.items():
            with self.subTest(point):
                self.turn('off')
                made = self.practice()
                reads = self.reads(made)
                self.turn('on')
                self.killed(made, *patches())
                self.assertFinishes(made, reads, sealed=sealed)

    def stopped(self) -> int:
        """The status the act ends with when a signal ends it."""
        with self.assertRaises(SystemExit) as ended:
            call_command('seal_stored_files', '--write', '--by', BY, stdout=io.StringIO(), stderr=io.StringIO())
        return ended.exception.code

    def test_a_stop_signal_ends_it_with_every_file_whole_and_its_run_recorded(self):
        """The installer's docker stop, at its ceiling; a terminal that went away; Ctrl-C."""
        # the test runner's own Ctrl-C handler is set aside: a command has Python's
        self.addCleanup(signal.signal, signal.SIGINT, signal.signal(signal.SIGINT, signal.default_int_handler))
        real = os.replace
        for number, status in ((signal.SIGTERM, 143), (signal.SIGHUP, 129), (signal.SIGINT, 130)):
            with self.subTest(number.name):
                self.turn('off')
                made = self.practice()
                reads = self.reads(made)
                self.turn('on')
                replaced = []

                def replace(*args, **kwargs):
                    if replaced:  # the second file's copy is written and checked, and does not take the name
                        signal.raise_signal(number)
                    replaced.append(args)
                    return real(*args, **kwargs)
                handlers = [signal.getsignal(name) for name in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT)]
                with mock.patch.object(os, 'replace', replace):
                    self.assertEqual(self.stopped(), status)
                self.assertEqual([signal.getsignal(name) for name in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT)],
                                 handlers)
                event = Event.objects.filter(event=sealing.EVENT).latest('created_at')
                self.assertEqual((event.data['sealed'], event.data['more'], event.actor_label), (1, True, BY))
                self.assertFinishes(made, reads, sealed=('original',), copies=len(self.copies()))
                self.assertIs(Event.objects.filter(event=sealing.EVENT).latest('created_at').data['more'], False)

    def test_a_stop_signal_while_the_database_is_waited_for_ends_it_and_is_recorded_too(self):
        made = self.practice()
        reads = self.reads(made)
        self.turn('on')
        real, timers = legal_hold.is_held, []

        def waits(practice):
            if len(timers) == 1:  # in the first file's own transaction
                timers.append(threading.Timer(0.3, os.kill, (os.getpid(), signal.SIGTERM)))
                timers[-1].start()
                with connection.cursor() as cursor:
                    cursor.execute('SELECT pg_sleep(30)')
            timers.append(None)
            return real(practice)
        with mock.patch.object(legal_hold, 'is_held', waits):
            self.assertEqual(self.stopped(), 143)
        event = Event.objects.get(event=sealing.EVENT)
        self.assertEqual((event.data['sealed'], event.data['more']), (0, True))
        self.assertFinishes(made, reads, sealed=())

    def test_a_recordings_own_key_is_committed_before_its_first_file_is_sealed(self):
        made = self.practice()
        reads = self.reads(made)
        self.turn('on')
        self.killed(made, self.after(sealing, 'make_key', lambda kind, *args: kind.recording))
        self.assertTrue(dm.RecordingKey.objects.filter(dictation_id=made.dictation.pk).exists())
        self.assertFinishes(made, reads, sealed=KINDS[:3])

    def test_the_document_is_locked_while_its_file_changes_and_free_afterwards(self):
        """A disposal of the document waits for the file under way, and the file's step for a disposal."""
        made = self.practice()
        self.turn('on')
        free, real = [], os.replace

        def replace(source, *args, **kwargs):
            table, pk = (('studio_encounter', made.encounter.pk) if str(source).endswith('.pdf.sealing') and not kwargs
                         else ('dictation_dictation', made.dictation.pk))
            other = connection.copy()
            try:
                with other.cursor() as cursor:
                    cursor.execute(f'SELECT id FROM {table} WHERE id = %s FOR UPDATE SKIP LOCKED', [pk])
                    free.append(cursor.fetchone() is not None)
            finally:
                other.close()
            return real(source, *args, **kwargs)
        with mock.patch.object(os, 'replace', replace):
            self.act('--write')
        self.assertEqual(free, [False] * 5)
        with connection.cursor() as cursor:
            cursor.execute('SELECT id FROM studio_encounter WHERE id = %s FOR UPDATE NOWAIT', [made.encounter.pk])
            self.assertIsNotNone(cursor.fetchone())

    def test_a_real_run_vacuums_the_reports_table(self):
        self.practice()
        self.turn('on')
        with mock.patch.object(disposal, '_vacuum', wraps=disposal._vacuum) as vacuum:
            self.act('--write')
        vacuum.assert_called_once_with(VACUUMED)

    def test_the_run_after_a_stopped_one_vacuums_what_that_one_sealed(self):
        """The old reports' bytes lie in the table's freed pages until then, and the stopped run had no VACUUM."""
        made = self.practice()
        reads = self.reads(made)
        self.turn('on')
        real = sealing.Run.add

        def add(run, kind, *args):
            real(run, kind, *args)
            if kind == 'report':
                signal.raise_signal(signal.SIGTERM)
        with mock.patch.object(disposal, '_vacuum', wraps=disposal._vacuum) as vacuum:
            with mock.patch.object(sealing.Run, 'add', add):
                self.assertEqual(self.stopped(), 143)
            vacuum.assert_not_called()
            self.assertSealed(made, reads, kinds=KINDS[:3])
            self.act('--write')
        vacuum.assert_called_once_with(VACUUMED)
        self.assertSealed(made, reads)


class LeftCopyTests(StoredCase, TestCase):
    """A copy that a killed run left is no file of anybody's: the sweeps remove it, never the file beside it."""

    def test_the_sweeps_remove_a_copy_once_it_is_an_hour_old(self):
        made = self.practice()
        reads, old = self.reads(made), (timezone.now() - timedelta(hours=2)).timestamp()
        copies = [path.with_name(storage.sealing_copy(path.name)) for path in made.paths.values()]
        for path in copies:
            path.write_bytes(b'half of a sealed file')
        self.assertEqual(maintenance.sweep_orphan_files(delete=True)['deleted'], 0)  # a run may still be writing it
        self.assertEqual(sweeps.sweep_orphans(timezone.now())['orphan_files'], 0)
        for path in copies:
            os.utime(path, (old, old))
        self.assertEqual(maintenance.sweep_orphan_files(delete=True)['deleted'], 2)
        self.assertEqual(sweeps.sweep_orphans(timezone.now())['orphan_files'], 3)
        self.assertEqual((self.copies(), self.reads(made)), ([], reads))

    def test_no_reader_takes_a_copys_name(self):
        made = self.practice()
        name = storage.sealing_copy(made.encounter.files.get().storage_name)
        self.assertIsNone(re.fullmatch(storage.STORAGE_NAME_RE, name))
        with self.assertRaises(storage.OriginalCorrupted):
            storage.read_own_original(made.ws.pk, SimpleNamespace(storage_name=name, sha256='0' * 64))
        with self.assertRaises(audio_store.StoreRefused):
            audio_store.read_wav(made.dictation, storage.sealing_copy(made.dictation.wav_name), '0' * 64)
