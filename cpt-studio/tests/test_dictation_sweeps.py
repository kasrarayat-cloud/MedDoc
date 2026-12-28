"""Dictation's sweeps and Discard (lane F, F2; DS-7 as revision 5 shrinks it; V1-D-11's grants; V1-D-22).

An injected clock throughout (21:30 America/Los_Angeles on 14 Jan 2027, never the wall clock); files in a temporary
STATE_DIR, their ages set by os.utime relative to that clock. Each test names the shape it fails on: audio kept past its
window or deleted inside it (mutation F-8: the audio sweep at 29 days); a sweep that asks on_for or the switch, so a
practice switched off, closed, or a doctor whose access was turned off keeps his data (F-9); a queue row for a run with
no transcription_id, none for one with an id, or two for one run (F-10); a Discard that waits for a send in flight, or
loses its runs (F-11; more of it: tests.test_dictation_discard); an orphan swept too young, or a named file swept; a
record holding more than ids and counts; and Discard and the sweeps refused to the app's database role without
Dictation's DELETE grant (the control) and allowed with it. An Auto dictation (AutoSweepTests), whose type '' and
version 0 an anchor holds too, is never taken for one.
"""
import ast
import os
import tempfile
import uuid
import zoneinfo
from datetime import datetime, timedelta, timezone as dt_timezone
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.db import connection, transaction
from django.db.utils import ProgrammingError
from django.test import TestCase, override_settings

from dictation import audio_store, jobs, printzone, sweeps, worker
from dictation import models as dm
from studio import models
from tests import dictation_speech_support as speech
from tests import dictation_support as ds

NOW = datetime(2027, 1, 14, 21, 30, tzinfo=zoneinfo.ZoneInfo('America/Los_Angeles')).astimezone(dt_timezone.utc)
DAY, SECOND = timedelta(days=1), timedelta(seconds=1)
PCM = b'\x01\x00' * 16000
WAV = b'RIFF' + b'\x00' * 40 + PCM


class SweepCase(TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.state = Path(self.tmp.name) / 'state'
        override = override_settings(STATE_DIR=self.state, DICTATION_AUDIO_KEEP_DAYS=30,
                                     DICTATION_UNSIGNED_KEEP_DAYS=30)
        override.enable()
        self.addCleanup(override.disable)
        self.ws = ds.practice()
        self.doctor, self.membership = ds.reviewer(self.ws)

    def sweep(self, now=NOW):
        with self.captureOnCommitCallbacks(execute=True):
            return sweeps.run(now)

    def with_audio(self, dictation, *, when=NOW - 40 * DAY):
        """Store a segment and the WAV for ``dictation`` and record them, as lanes A and W do; their files dated
        ``when``."""
        segment = audio_store.store_segment(dictation, PCM)
        dm.AudioSegment.objects.create(dictation=dictation, index=0, client_key=uuid.uuid4(), size=segment.size,
                                       sha256=segment.sha256, stored_name=segment.name)
        wav = audio_store.store_wav(dictation, WAV)
        dm.Dictation.objects.filter(pk=dictation.pk).update(wav_name=wav.name, wav_sha256=wav.sha256, wav_size=wav.size)
        self.date_files(dictation, when)
        return segment, wav

    def with_note_file(self, dictation, *, when=NOW - 40 * DAY):
        stored = audio_store.store_note_file(dictation, 'pdf', b'%PDF-1.7 synthetic signed note %%EOF')
        dm.NoteFile.objects.create(signature=dictation.signature, fmt='pdf', stored_name=stored.name,
                                   download_name='QuillMD-note.pdf', sha256=stored.sha256, size=stored.size,
                                   renderer_version='synthetic@1')
        self.date_files(dictation, when)
        return stored

    def folder(self, dictation):
        return self.state / 'dictation' / str(dictation.workspace_id) / str(dictation.pk)

    def date_files(self, dictation, when):
        folder = self.folder(dictation)
        for path in folder.iterdir() if folder.exists() else ():
            os.utime(path, (when.timestamp(), when.timestamp()), follow_symlinks=False)

    def files(self, dictation):
        folder = self.folder(dictation)
        return sorted(path.name for path in folder.iterdir()) if folder.exists() else []

    def sweep_events(self):
        return list(models.SecurityEvent.objects.filter(event='dictation.sweep'))


class AudioSweepTests(SweepCase):
    def signed(self, age):
        dictation = ds.dictation(self.membership, state=dm.Dictation.SIGNED, now=NOW - age, signed_at=NOW - age)
        segment, wav = self.with_audio(dictation)
        note = self.with_note_file(dictation)
        return dictation, segment, wav, note

    def test_audio_goes_at_the_window_and_not_a_second_before(self):
        kept, *_ = self.signed(30 * DAY - SECOND)
        gone, segment, wav, note = self.signed(30 * DAY + SECOND)
        counts = self.sweep()
        self.assertEqual(counts['audio_deleted'], 1)
        self.assertEqual(len(self.files(kept)), 3)  # segment, WAV, note file
        self.assertEqual(self.files(gone), [note.name])  # the note file stays; the audio is gone
        gone.refresh_from_db()
        self.assertEqual((gone.audio_deleted_at, gone.wav_name), (NOW, ''))
        self.assertEqual(list(gone.segments.values_list('removed_at', flat=True)), [NOW])
        self.assertTrue(dm.NoteSignature.objects.filter(dictation=gone).exists())  # the rows stay
        kept.refresh_from_db()
        self.assertIsNone(kept.audio_deleted_at)
        self.assertEqual(self.sweep()['audio_deleted'], 0)  # once only

    def test_the_window_binds_the_data_not_the_feature(self):
        """F-9: the sweep never asks on_for, the switch, the access rows, the practice's state or the membership."""
        cases = {}
        for label in ('switch off', 'row off', 'closed', 'membership off', 'never on'):
            ws = ds.practice(on=label != 'never on')
            _, membership = ds.reviewer(ws)
            dictation = ds.dictation(membership, state=dm.Dictation.SIGNED, now=NOW - 31 * DAY,
                                     signed_at=NOW - 31 * DAY)
            self.with_audio(dictation)
            if label == 'row off':
                ds.set_access(ws, False)
            if label == 'closed':
                models.Workspace.objects.filter(pk=ws.pk).update(closed_at=NOW - 2 * DAY)
            if label == 'membership off':
                models.Membership.objects.filter(pk=membership.pk).update(active=False)
            cases[label] = dictation
        with override_settings(DICTATION='off', SYNTHETIC_ONLY=False):
            counts = self.sweep()
        self.assertEqual(counts['audio_deleted'], len(cases))
        for label, dictation in cases.items():
            with self.subTest(case=label):
                self.assertEqual(self.files(dictation), [])
                dictation.refresh_from_db()
                self.assertEqual(dictation.audio_deleted_at, NOW)

    def test_one_queue_row_per_speech_run_that_holds_an_id_and_none_for_another(self):
        dictation, *_ = self.signed(31 * DAY)
        named = dm.DictationRun.objects.get(dictation=dictation, purpose=dm.DictationRun.TRANSCRIBE)
        ds.speech_run(dictation, state=dm.DictationRun.UNKNOWN, transcription_id='', now=NOW - 31 * DAY)
        ds.speech_run(dictation, state=dm.DictationRun.FAILED, transcription_id='', now=NOW - 31 * DAY)
        counts = self.sweep()
        rows = list(dm.VendorCopyDeletion.objects.filter(dictation_id=dictation.pk))
        self.assertEqual([(row.run_id, row.transcription_id, row.no_id, row.origin, row.workspace_id) for row in rows],
                         [(named.pk, named.transcription_id, False, dm.VendorCopyDeletion.SWEEP, self.ws.pk)])
        self.assertEqual(counts['vendor_copies_waiting'], 1)  # the shipped value: 'hold'
        self.assertEqual(dm.VendorCopyDeletion.objects.filter(no_id=True).count(), 0)  # the worker alone writes those


    def test_a_send_in_flight_keeps_it(self):
        for state in (dm.DictationRun.RESERVED, dm.DictationRun.SENDING):
            with self.subTest(state=state):
                kept, *_ = self.signed(31 * DAY)
                run = ds.speech_run(kept, state=state, now=NOW - 31 * DAY)
                self.assertEqual((self.sweep()['audio_deleted'], len(self.files(kept))), (0, 3))
                dm.DictationRun.objects.filter(pk=run.pk).update(state=dm.DictationRun.FAILED)
                self.assertEqual((self.sweep()['audio_deleted'], len(self.files(kept))), (1, 1))


class UnsignedSweepTests(SweepCase):
    def test_an_unsigned_dictation_goes_its_window_after_its_last_change(self):
        kept = ds.dictation(self.membership, state=dm.Dictation.TRANSCRIBED, now=NOW - 30 * DAY + SECOND)
        gone = ds.dictation(self.membership, state=dm.Dictation.TRANSCRIBED, now=NOW - 30 * DAY - SECOND)
        for dictation in (kept, gone):
            self.with_audio(dictation)
            ds.speech_run(dictation, now=NOW - 31 * DAY)
        run = gone.runs.get()
        counts = self.sweep()
        self.assertEqual(counts['expired'], 1)
        self.assertFalse(dm.Dictation.objects.filter(pk=gone.pk).exists())
        for model, _ in sweeps.SWEEP_TABLES:
            with self.subTest(table=model._meta.db_table):
                path = dict(sweeps.SWEEP_TABLES)[model]
                self.assertFalse(model._base_manager.filter(**({f'{path}': gone.pk} if path else {'pk': gone.pk}))
                                 .exists())
        self.assertFalse(self.folder(gone).exists())
        self.assertTrue(dm.Dictation.objects.filter(pk=kept.pk).exists())
        self.assertEqual(len(self.files(kept)), 2)
        row = dm.VendorCopyDeletion.objects.get(dictation_id=gone.pk)  # kept by the queue after the run is gone
        self.assertEqual((row.run_id, row.transcription_id), (run.pk, run.transcription_id))
        expired = models.AuditEvent.objects.get(event='dictation.expired')
        self.assertEqual(expired.data, {'dictation': str(gone.pk), 'rows': expired.data['rows'],
                                        'vendor_copies_queued': 1, 'sends': [jobs.sent_record(run)]})

    def test_an_edit_on_day_20_moves_the_deletion_and_the_date_shown(self):
        dictation = ds.dictation(self.membership, state=dm.Dictation.REVIEW, now=NOW - 31 * DAY)
        self.assertEqual(printzone.deletion_day(dictation.last_change_at, 30, ''), printzone.day(NOW - DAY, ''))
        changed = NOW - 11 * DAY  # an edit on day 20
        dm.Dictation.objects.filter(pk=dictation.pk).update(last_change_at=changed)
        self.assertEqual(self.sweep()['expired'], 0)
        self.assertTrue(dm.Dictation.objects.filter(pk=dictation.pk).exists())
        self.assertEqual(printzone.deletion_day(changed, 30, ''), printzone.day(NOW + 19 * DAY, ''))
        self.assertEqual(self.sweep(NOW + 19 * DAY + SECOND)['expired'], 1)

    def test_a_send_in_flight_keeps_it_and_a_standing_hold_moves_to_an_anchor_while_the_dictation_goes(self):
        """ACC-1 (the review repair): a dictation whose own run set a vendor hold still standing goes at its window
        like any other - audio, words and rows - and the hold stands on a hold anchor (no author, no text, no audio),
        which the first sweep after the hold's release deletes."""
        out = [ds.dictation(self.membership, state=dm.Dictation.TRANSCRIBING, now=NOW - 31 * DAY) for _ in range(2)]
        for one, state in zip(out, (dm.DictationRun.RESERVED, dm.DictationRun.SENDING)):
            ds.speech_run(one, state=state, now=NOW - 31 * DAY)
        held = ds.dictation(self.membership, state=dm.Dictation.FAILED, now=NOW - 31 * DAY)
        self.with_audio(held)
        refused = ds.speech_run(held, state=dm.DictationRun.FAILED, transcription_id='', now=NOW - 31 * DAY)
        hold = dm.DictationHold.objects.create(account='elevenlabs', reason='auth', http_status=401, run=refused)
        counts = self.sweep()
        self.assertEqual((counts['expired'], counts['skipped_in_flight'], counts['skipped_held']), (1, 2, 0))
        self.assertEqual(dm.Dictation.objects.filter(pk__in=[one.pk for one in out]).count(), 2)
        self.assertFalse(dm.Dictation.objects.filter(pk=held.pk).exists())
        self.assertFalse(self.folder(held).exists())
        anchor = dm.Dictation.objects.get(runs=refused)
        self.assertEqual((anchor.author_id, anchor.state, anchor.typed, anchor.workspace_id),
                         (None, sweeps.HELD_ANCHOR, {}, held.workspace_id))
        self.assertTrue(jobs.standing_holds('elevenlabs').filter(pk=hold.pk).exists())
        self.assertEqual([self.sweep()[count] for count in ('expired', 'skipped_held')], [0, 1])  # while the hold stands
        dm.DictationHoldRelease.objects.create(hold=hold, released_by=ds.OPERATOR, note='synthetic release')
        self.assertEqual(self.sweep()['expired'], 1)  # the hold and its release go with it
        self.assertFalse(dm.DictationHold.objects.filter(pk=hold.pk).exists())
        self.assertFalse(dm.Dictation.objects.filter(pk=anchor.pk).exists())


class OrphanSweepTests(SweepCase):
    def test_only_unnamed_files_older_than_an_hour_go(self):
        dictation = ds.dictation(self.membership, state=dm.Dictation.RECORDING, now=NOW)
        segment, wav = self.with_audio(dictation, when=NOW - 3 * 3600 * SECOND)  # named: kept whatever their age
        folder = self.folder(dictation)
        old, young = folder / ('a' * 48 + '.pcm'), folder / ('b' * 48 + '.pcm')
        for path, age in ((old, 2 * 3600), (young, 1800)):
            path.write_bytes(b'synthetic orphan')
            os.utime(path, (NOW.timestamp() - age, NOW.timestamp() - age))
        outside = Path(self.tmp.name) / 'outside-target'
        outside.write_bytes(b'never touched')
        link = folder / ('c' * 48 + '.wav')
        link.symlink_to(outside)
        os.utime(link, (NOW.timestamp() - 7200, NOW.timestamp() - 7200), follow_symlinks=False)
        originals = self.state / 'originals' / str(self.ws.pk)
        originals.mkdir(parents=True)
        (originals / ('d' * 48 + '.pdf')).write_bytes(b'%PDF- not dictation\'s')
        counts = self.sweep()
        self.assertEqual(counts['orphan_files'], 2)
        self.assertEqual(self.files(dictation), sorted([segment.name, wav.name, young.name]))
        self.assertEqual(outside.read_bytes(), b'never touched')
        self.assertTrue((originals / ('d' * 48 + '.pdf')).exists())  # nothing outside STATE_DIR/dictation

    def test_a_piece_the_worker_could_not_remove_goes_with_its_dictations_audio(self):
        """As its log line says: the piece's row names it still, so it is no orphan."""
        dictation, _ = speech.recorded(self.membership, [PCM], store=audio_store, now=NOW, queue=False)
        with mock.patch.object(audio_store, 'remove_file', side_effect=PermissionError), \
                self.assertLogs('dictation.worker', 'WARNING') as logged:
            worker._the_wav(dictation, now=NOW)
        self.assertIn("(PermissionError): it goes with the dictation's audio", logged.output[0])
        self.date_files(dictation, NOW - 2 * 3600 * SECOND)
        self.assertEqual((self.sweep()['orphan_files'], len(self.files(dictation))), (0, 2))  # the piece and the WAV
        dm.Dictation.objects.filter(pk=dictation.pk).update(signed_at=NOW - 31 * DAY)
        self.assertEqual((self.sweep()['audio_deleted'], self.files(dictation)), (1, []))

    def test_the_folders_of_a_dictation_and_a_practice_with_no_row_are_removed_once_empty(self):
        dictation = ds.dictation(self.membership, state=dm.Dictation.RECORDING, now=NOW)
        self.with_audio(dictation, when=NOW - 2 * 3600 * SECOND)
        dm.AudioSegment.objects.filter(dictation=dictation).update(removed_at=NOW)  # its row names it no more
        stray = self.state / 'dictation' / str(uuid.uuid4()) / str(uuid.uuid4())
        stray.mkdir(parents=True)
        counts = self.sweep()
        self.assertEqual(counts['orphan_files'], 1)
        self.assertEqual(counts['folders_removed'], 2)  # the stray dictation's folder, then its practice's
        self.assertTrue(self.folder(dictation).exists())  # a dictation with a row keeps its folder
        self.assertFalse(stray.parent.exists())

    def test_a_practices_folder_that_goes_with_its_last_dictation_meanwhile_ends_no_sweep(self):
        dictation = ds.dictation(self.membership, state=dm.Dictation.RECORDING, now=NOW)
        self.with_audio(dictation, when=NOW - 2 * 3600 * SECOND)
        dm.AudioSegment.objects.filter(dictation=dictation).update(removed_at=NOW)  # an orphan now
        theirs = self.state / 'dictation' / str(uuid.UUID(int=1))  # read before the other one
        theirs.mkdir()
        iterdir = Path.iterdir

        def goes(folder):
            if folder == theirs:
                folder.rmdir()
            return iterdir(folder)
        with mock.patch.object(Path, 'iterdir', goes):
            counts = self.sweep()
        self.assertFalse(theirs.exists())
        self.assertEqual((counts['failed'], counts['orphan_files']), (0, 1))


class WholeVisitTests(SweepCase):
    """A visit recorded whole (dictation.visit), whose sound stays in the pieces it was sent in and is never made one file:
    kept and deleted as a dictation is."""

    def recorded(self, state, *, now=NOW, pieces=3, when=NOW - 40 * DAY):
        """A visit in ``state`` since ``now``, its pieces stored and dated ``when``."""
        made = ds.visit(self.membership, state=state, now=now)
        for index in range(1, pieces + 1):
            piece = audio_store.store_segment(made, PCM)
            dm.AudioSegment.objects.create(dictation=made, index=index, client_key=uuid.uuid4(), size=piece.size,
                                           sha256=piece.sha256, stored_name=piece.name)
        self.date_files(made, when)
        return made

    def assert_nothing_left(self, made):
        for model, path in sweeps.SWEEP_TABLES:
            self.assertFalse(model._base_manager.filter(**{path or 'pk': made.pk}).exists(), model._meta.db_table)
        self.assertFalse(self.folder(made).exists())

    def test_every_piece_goes_with_the_sound_at_the_window_after_the_signature_and_the_talk_stays(self):
        kept, gone = (self.recorded(dm.Dictation.SIGNED, now=NOW - 30 * DAY + ahead) for ahead in (SECOND, -SECOND))
        ds.speech_run(gone, now=NOW - 31 * DAY)  # it was sent in two parts
        note = self.with_note_file(gone)
        self.assertEqual(self.sweep()['audio_deleted'], 1)
        gone.refresh_from_db()
        self.assertEqual((len(self.files(kept)), self.files(gone), gone.audio_deleted_at), (3, [note.name], NOW))
        self.assertEqual(list(gone.segments.values_list('removed_at', flat=True)), [NOW] * 3)
        self.assertEqual((gone.transcripts.count(), dm.NoteSignature.objects.filter(dictation=gone).count()), (1, 1))
        self.assertEqual(dm.VendorCopyDeletion.objects.filter(dictation_id=gone.pk).count(), 2, 'one for each part')
        self.assertEqual(self.sweep()['audio_deleted'], 0)

    def test_one_nobody_signed_goes_whole_at_its_window_also_one_that_was_never_finished(self):
        for state in (dm.Dictation.RECORDING, dm.Dictation.REVIEW, dm.Dictation.FAILED):
            with self.subTest(state=state):
                kept, gone = (self.recorded(state, now=NOW - 30 * DAY + ahead) for ahead in (SECOND, -SECOND))
                self.assertEqual(self.sweep()['expired'], 1)
                self.assert_nothing_left(gone)
                self.assertEqual((dm.Dictation.objects.filter(pk=kept.pk).exists(), len(self.files(kept))), (True, 3))
                told = models.AuditEvent.objects.get(event='dictation.expired', data__dictation=str(gone.pk)).data
                self.assertEqual(told['recorded_as'], 'visit')

    def test_a_discard_takes_all_of_it_at_once(self):
        for state in (dm.Dictation.RECORDING, dm.Dictation.CHOOSING, dm.Dictation.REVIEW, dm.Dictation.FAILED):
            with self.subTest(state=state), self.captureOnCommitCallbacks(execute=True):
                made = self.recorded(state, when=NOW)
                self.assertEqual(len(self.files(made)), 3)
                sweeps.discard(made, self.doctor)
            self.assert_nothing_left(made)

    def test_the_pieces_of_a_living_one_are_nobodys_orphans_however_old(self):
        living = [self.recorded(state, when=NOW - 400 * DAY) for state in ds.VISIT_STATES]
        files = [self.files(one) for one in living]
        stray = self.folder(living[0]) / ('a' * 48 + '.pcm')
        stray.write_bytes(PCM)
        self.date_files(living[0], NOW - 400 * DAY)
        self.assertEqual(self.sweep()['orphan_files'], 1, 'the stray alone')
        self.assertEqual([self.files(one) for one in living], files)

    def test_what_stands_in_for_one_while_a_hold_stands_is_still_a_visits(self):
        """Its runs, which stay, are counted as a visit's on the operator's page."""
        made = self.recorded(dm.Dictation.FAILED, now=NOW - 31 * DAY)
        refused = ds.speech_run(made, state=dm.DictationRun.FAILED, transcription_id='', now=NOW - 31 * DAY)
        dm.DictationHold.objects.create(account='elevenlabs', reason='auth', http_status=401, run=refused)
        self.assertEqual(self.sweep()['expired'], 1)
        anchor = dm.Dictation.objects.get(runs=refused)
        self.assertEqual((anchor.recorded_as, anchor.typed, anchor.agreed_words), ('visit', {}, ''))
        self.assertFalse(self.folder(made).exists())


class SweepRecordTests(SweepCase):
    def test_every_run_writes_one_event_with_counts_only_also_when_it_deleted_nothing(self):
        self.sweep()
        dictation = ds.dictation(self.membership, state=dm.Dictation.SIGNED, now=NOW - 31 * DAY,
                                 signed_at=NOW - 31 * DAY)
        self.with_audio(dictation)
        dm.VendorCopyDeletion.objects.create(account='elevenlabs', no_id=True, workspace_id=self.ws.pk,
                                             dictation_id=dictation.pk, run_id=None, origin=dm.VendorCopyDeletion.WORKER)
        self.sweep()
        events = sorted(self.sweep_events(), key=lambda event: event.data['audio_deleted'])
        self.assertEqual(len(events), 2)
        for event in events:
            self.assertTrue(all(isinstance(value, int) for value in event.data.values()), event.data)
            self.assertEqual((event.workspace_id, event.actor_id, event.subject_id), (None, None, None))
        self.assertEqual(events[0].data['audio_deleted'], 0)
        self.assertEqual((events[1].data['audio_deleted'], events[1].data['vendor_copies_no_id'],
                          events[1].data['vendor_copies_waiting']), (1, 1, 1))
        self.assertEqual(dm.VendorCopyDeletion.objects.filter(no_id=True).count(), 1)  # read, never written

    def test_both_vendor_copy_settings_write_the_same_rows_and_count_them_by_kind(self):
        for value, kind in (('hold', 'vendor_copies_waiting'), ('delete', 'vendor_copies_not_confirmed')):
            with self.subTest(setting=value), override_settings(DICTATION_VENDOR_DELETE=value):
                dictation = ds.dictation(self.membership, state=dm.Dictation.SIGNED, now=NOW - 31 * DAY,
                                         signed_at=NOW - 31 * DAY)
                counts = self.sweep()
                self.assertEqual(dm.VendorCopyDeletion.objects.filter(dictation_id=dictation.pk).count(), 1)
                self.assertGreaterEqual(counts[kind], 1)
                other = 'vendor_copies_not_confirmed' if value == 'hold' else 'vendor_copies_waiting'
                self.assertEqual(counts[other], 0)

    def test_the_sweeps_never_ask_on_for_or_the_switch(self):
        """F-9's source half: dictation/sweeps.py names no on_for, imports no dictation.access."""
        tree = ast.parse(Path(sweeps.__file__).read_text(encoding='utf-8'))
        names = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
        attributes = {node.attr for node in ast.walk(tree) if isinstance(node, ast.Attribute)}
        imported = {alias.name for node in ast.walk(tree) if isinstance(node, (ast.Import, ast.ImportFrom))
                    for alias in node.names} | {node.module for node in ast.walk(tree)
                                               if isinstance(node, ast.ImportFrom) and node.module}
        for word in ('on_for', 'may_dictate', 'practice_on', 'global_on', 'DICTATION'):
            with self.subTest(word=word):
                self.assertNotIn(word, names | attributes)
        self.assertNotIn('access', imported)
        self.assertFalse(any('access' in str(module) for module in imported))


class DiscardTests(SweepCase):
    def unsigned(self, state=dm.Dictation.TRANSCRIBED):
        dictation = ds.dictation(self.membership, state=state, now=NOW - DAY)
        self.with_audio(dictation)
        return dictation

    def discard(self, dictation, by=None):
        with self.captureOnCommitCallbacks(execute=True):
            return sweeps.discard(dictation, by or self.doctor)

    def assert_untouched(self, dictation, files):
        self.assertTrue(dm.Dictation.objects.filter(pk=dictation.pk).exists())
        self.assertEqual(self.files(dictation), files)
        self.assertFalse(models.AuditEvent.objects.filter(event='dictation.discarded').exists())
        self.assertFalse(dm.VendorCopyDeletion.objects.filter(dictation_id=dictation.pk).exists())

    def test_a_send_in_flight_goes_on_without_it(self):
        """F-11: the dictation goes at once whatever is under way. While a send is out its runs stay, bare, on a row
        that stands in for it; a reserved one goes with it, never sent."""
        run_of = dm.DictationRun
        for purpose, state in ((run_of.TRANSCRIBE, run_of.RESERVED), (run_of.TRANSCRIBE, run_of.SENDING),
                               (run_of.WRITE_NOTE, run_of.SENDING)):
            with self.subTest(purpose=purpose, state=state):
                dictation = self.unsigned()
                done = ds.speech_run(dictation, now=NOW - DAY)  # an earlier send that holds an id
                run = ds.speech_run(dictation, state=state, now=NOW - DAY)
                run_of.objects.filter(pk=run.pk).update(purpose=purpose)
                answer, out = self.discard(dictation), state == run_of.SENDING
                self.assertEqual((answer['runs_kept'], answer['vendor_copies_queued'], len(answer['sends'])),
                                 (2, 1, 0) if out else (0, 1, 1))
                self.assertFalse(dm.Dictation.objects.filter(pk=dictation.pk).exists())
                self.assertFalse(self.folder(dictation).exists())
                self.assertEqual(dm.VendorCopyDeletion.objects.get(dictation_id=dictation.pk).run_id, done.pk)
                stands_in = dm.Dictation.objects.filter(client_key=dictation.pk, state=sweeps.HELD_ANCHOR)
                self.assertEqual(set(run_of.objects.filter(dictation__in=stands_in).values_list('pk', flat=True)),
                                 {done.pk, run.pk} if out else set())
                self.assertEqual(run_of.objects.filter(pk__in=[done.pk, run.pk]).count(), 2 if out else 0)

    def test_a_queued_send_is_cancelled_and_the_dictation_goes_at_once(self):
        dictation = self.unsigned(dm.Dictation.TRANSCRIBING)
        job = dm.DictationJob.objects.create(dictation=dictation, kind=dm.DictationJob.TRANSCRIBE)
        answer = self.discard(dictation)
        self.assertEqual((answer['jobs_cancelled'], answer['vendor_copies_queued'], answer['runs_kept']),
                         (1, 0, 0))
        self.assertFalse(dm.DictationJob.objects.filter(pk=job.pk).exists())
        self.assertFalse(dm.Dictation.objects.filter(pk=dictation.pk).exists())
        self.assertFalse(self.folder(dictation).exists())
        # the act's one dictation.discarded row is lane A's (the contract): F2 writes none (ACC-4 of the review repair)
        self.assertFalse(models.AuditEvent.objects.filter(event='dictation.discarded').exists())

    def test_after_a_send_answered_with_an_id_one_row_names_it(self):
        dictation = self.unsigned()
        run = ds.speech_run(dictation, now=NOW - DAY)
        ds.speech_run(dictation, state=dm.DictationRun.FAILED, transcription_id='', now=NOW - DAY)
        self.assertEqual(self.discard(dictation)['vendor_copies_queued'], 1)
        row = dm.VendorCopyDeletion.objects.get(dictation_id=dictation.pk)
        self.assertEqual((row.run_id, row.transcription_id, row.origin, row.no_id),
                         (run.pk, run.transcription_id, dm.VendorCopyDeletion.DISCARD, False))

    def test_refused_for_a_signed_note_another_member_and_a_standing_hold(self):
        signed = ds.dictation(self.membership, state=dm.Dictation.SIGNED, now=NOW - DAY)
        with self.assertRaises(sweeps.DiscardRefused) as refused:
            self.discard(signed)
        self.assertEqual(refused.exception.reason, sweeps.SIGNED)
        mine = self.unsigned()
        other, _ = ds.reviewer(self.ws)
        with self.assertRaises(sweeps.DiscardRefused) as refused:
            self.discard(mine, other)
        self.assertEqual(refused.exception.reason, sweeps.NOT_AUTHOR)
        # FAIL-4 (the review repair): a standing hold its own run set no longer stops the doctor's Discard - the
        # dictation, its audio and its words go at once, and the hold stands on a hold anchor, its run scrubbed
        succeeded = ds.speech_run(mine, now=NOW - DAY)
        dm.DictationRun.objects.filter(pk=succeeded.pk).update(response_bytes=b'{"text": "ZZPATIENTZZ words"}',
                                                               request_body={'synthetic': 'request'},
                                                               error='synthetic words')
        failed = ds.speech_run(mine, state=dm.DictationRun.FAILED, transcription_id='', now=NOW - DAY)
        hold = dm.DictationHold.objects.create(account='elevenlabs', reason='quota', http_status=402, run=failed)
        answer = self.discard(mine)
        self.assertEqual((answer['runs_kept'], answer['vendor_copies_queued']), (2, 1))
        self.assertFalse(dm.Dictation.objects.filter(pk=mine.pk).exists())
        self.assertFalse(self.folder(mine).exists())
        anchor = dm.Dictation.objects.get(runs=failed)
        self.assertEqual((anchor.author_id, anchor.state, anchor.typed), (None, sweeps.HELD_ANCHOR, {}))
        for run in dm.DictationRun.objects.filter(dictation=anchor):
            self.assertEqual((bytes(run.response_bytes), run.request_body, run.error, run.job_id), (b'', {}, '', None))
        self.assertTrue(jobs.standing_holds('elevenlabs').filter(pk=hold.pk).exists())
        row = dm.VendorCopyDeletion.objects.get(dictation_id=mine.pk)  # queued under the dictation, before the move
        self.assertEqual(row.run_id, succeeded.pk)
        with self.assertRaises(sweeps.DiscardRefused) as refused:
            self.discard(mine)
        self.assertEqual(refused.exception.reason, sweeps.GONE)


class AutoSweepTests(SweepCase):
    """An Auto dictation stores template '' / 0 / '' until its type is read or chosen, which an anchor stores too
    (keep_runs): its mode and its state tell them apart, so it is never taken for one - discarded at once and swept at
    its window like any other, and what stands in for it, or keeps a hold its own read set, a NEW anchor, in the
    doctor's mode, `held`, nobody's, which no read of a type ever reads. Each test names the bad shape it fails on: an
    Auto dictation refused or skipped as an anchor, kept past its window, or its hold lost; an anchor made in Auto's
    mode."""

    def auto(self, state=dm.Dictation.WRITING, *, now=NOW - DAY):
        made = ds.dictation(self.membership, state=state, template_id='', template_version=0, now=now)
        dm.Dictation.objects.filter(pk=made.pk).update(template_sha256='', choose_mode=dm.Dictation.AUTO)
        made.refresh_from_db()
        return made

    def pick_run(self, dictation, state):
        return dm.DictationRun.objects.create(
            dictation=dictation, purpose=dm.DictationRun.PICK_TYPE, account=dm.DictationRun.ANTHROPIC, state=state,
            sent=state not in (dm.DictationRun.RESERVED, dm.DictationRun.NOT_SENT), request_sha256=ds.sha(uuid.uuid4().hex),
            requested_by=self.doctor, started_at=NOW - DAY, finished_at=NOW - DAY if state in dm.DictationRun.TERMINAL else None)

    def discard(self, dictation):
        with self.captureOnCommitCallbacks(execute=True):
            return sweeps.discard(dictation, self.doctor)

    def test_a_discard_while_its_type_is_read_is_taken_at_once(self):
        for state, kept in ((dm.DictationRun.RESERVED, 0), (dm.DictationRun.SENDING, 1)):
            with self.subTest(run=state):
                dictation = self.auto()
                self.with_audio(dictation)
                self.pick_run(dictation, state)
                self.assertEqual(self.discard(dictation)['runs_kept'], kept)
                self.assertFalse(dm.Dictation.objects.filter(pk=dictation.pk).exists())
                self.assertFalse(self.folder(dictation).exists())
                self.assertEqual(list(dm.Dictation.objects.filter(client_key=dictation.pk)
                                      .values_list('choose_mode', 'state', 'author')),
                                 [(dm.Dictation.DOCTOR, sweeps.HELD_ANCHOR, None)] * kept)

    def test_an_auto_dictation_is_never_taken_for_a_hold_anchor(self):
        for state in (dm.Dictation.WRITING, dm.Dictation.CHOOSING):
            with self.subTest(dictation=state):
                dictation = self.auto(state)
                refused = self.pick_run(dictation, dm.DictationRun.FAILED)  # its read refused with a hold
                hold = dm.DictationHold.objects.create(account=dm.DictationRun.ANTHROPIC, reason='auth',
                                                       http_status=401, run=refused)
                answer = self.discard(dictation)
                self.assertEqual(answer['runs_kept'], 1)
                self.assertFalse(dm.Dictation.objects.filter(pk=dictation.pk).exists(), 'discarded at once')
                anchor = dm.Dictation.objects.get(runs=refused)
                self.assertNotEqual(anchor.pk, dictation.pk)
                self.assertEqual((anchor.author_id, anchor.state, anchor.choose_mode, anchor.template_id,
                                  anchor.template_version, anchor.typed),
                                 (None, sweeps.HELD_ANCHOR, dm.Dictation.DOCTOR, '', 0, {}))
                self.assertTrue(jobs.standing_holds(dm.DictationRun.ANTHROPIC).filter(pk=hold.pk).exists())
                self.assertFalse(anchor.jobs.exists(), 'no step is ever queued for an anchor')

    def test_an_auto_dictation_at_its_window_is_swept_never_skipped_as_an_anchor(self):
        due = self.auto(dm.Dictation.CHOOSING, now=NOW - 31 * DAY)
        self.with_audio(due)
        refused = self.pick_run(due, dm.DictationRun.FAILED)
        dm.DictationHold.objects.create(account=dm.DictationRun.ANTHROPIC, reason='quota', http_status=402, run=refused)
        counts = self.sweep()
        self.assertEqual((counts['expired'], counts['skipped_held']), (1, 0))
        self.assertFalse(dm.Dictation.objects.filter(pk=due.pk).exists())
        self.assertFalse(self.folder(due).exists())
        anchor = dm.Dictation.objects.get(runs=refused)
        self.assertEqual((anchor.state, anchor.choose_mode, anchor.author_id), (sweeps.HELD_ANCHOR, dm.Dictation.DOCTOR,
                                                                                None))


class AppRoleTests(SweepCase):
    """V1-D-11: release 1b's database roles let the web's and the worker's role INSERT and SELECT on append-only tables;
    Discard and the sweeps delete Dictation's rows as that role. Here a non-superuser role holds the app's reads and
    writes plus Dictation's DELETE grant (dictation.sweeps.DELETE_GRANT_TABLES), and the control is the same role
    without it."""

    def as_role(self, *, grant):
        role = f'dictation_app_{uuid.uuid4().hex[:12]}'
        quote = connection.ops.quote_name
        with connection.cursor() as cursor:
            cursor.execute('SELECT rolsuper FROM pg_roles WHERE rolname = current_user')
            self.assertTrue(cursor.fetchone()[0], 'this test needs a database user that can make a role')
            cursor.execute(f'CREATE ROLE {quote(role)} NOLOGIN NOSUPERUSER')
            cursor.execute(f'GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA public TO {quote(role)}')
            cursor.execute(f'GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {quote(role)}')
            if grant:
                cursor.execute(f'GRANT DELETE ON {", ".join(quote(table) for table in sweeps.DELETE_GRANT_TABLES)} '
                               f'TO {quote(role)}')
            cursor.execute(f'SET ROLE {quote(role)}')
            cursor.execute('SELECT rolsuper FROM pg_roles WHERE rolname = current_user')
            self.assertFalse(cursor.fetchone()[0])
        self.addCleanup(lambda: connection.cursor().execute('RESET ROLE'))

    def setUp(self):
        super().setUp()
        self.discarded = ds.dictation(self.membership, state=dm.Dictation.TRANSCRIBED, now=NOW - DAY)
        ds.speech_run(self.discarded, now=NOW - DAY)
        self.expired = ds.dictation(self.membership, state=dm.Dictation.REVIEW, now=NOW - 31 * DAY)
        run = ds.speech_run(self.expired, now=NOW - 31 * DAY)
        transcript = dm.TranscriptVersion.objects.create(dictation=self.expired, kind='doctor', text='synthetic',
                                                         sha256='0' * 64)
        draft = dm.NoteDraft.objects.create(dictation=self.expired, run=run, transcript=transcript, template_id='x',
                                            template_version=1, template_sha256='0' * 64, answer_sha256='0' * 64)
        dm.NoteEdit.objects.create(draft=draft, op={'kind': 'synthetic'})
        dm.NoteDecision.objects.create(draft=draft, start=0, end=1, choice='leave_out')

    def test_with_dictations_grant_discard_and_the_sweeps_delete_as_the_app(self):
        self.as_role(grant=True)
        with self.captureOnCommitCallbacks(execute=True):
            sweeps.discard(self.discarded, self.doctor)
            counts = sweeps.run(NOW)
        self.assertEqual(counts['expired'], 1)
        self.assertFalse(dm.Dictation.objects.filter(pk__in=[self.discarded.pk, self.expired.pk]).exists())

    def test_with_it_the_audio_sweep_deletes_a_recordings_key_as_the_app(self):
        signed = ds.dictation(self.membership, state=dm.Dictation.SIGNED, now=NOW - 31 * DAY, signed_at=NOW - 31 * DAY)
        dm.RecordingKey.objects.create(dictation=signed, wrapped_key=b'synthetic')
        self.as_role(grant=True)
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(sweeps.run(NOW)['audio_deleted'], 1)
        self.assertFalse(dm.RecordingKey.objects.exists())

    def test_without_it_the_raw_delete_is_refused_and_nothing_changes(self):
        self.as_role(grant=False)
        with self.assertRaises(ProgrammingError), transaction.atomic():
            sweeps.discard(self.discarded, self.doctor)
        self.assertTrue(dm.Dictation.objects.filter(pk=self.discarded.pk).exists())
        counts = sweeps.run(NOW)  # each dictation's failure is counted, never raised
        self.assertEqual((counts['expired'], counts['failed']), (0, 1))
        self.assertTrue(dm.Dictation.objects.filter(pk=self.expired.pk).exists())

    def test_the_grant_list_is_exactly_the_tables_the_sweeps_delete_from(self):
        self.assertEqual(sweeps.DELETE_GRANT_TABLES, tuple(model._meta.db_table for model, _ in sweeps.SWEEP_TABLES))
        self.assertEqual(set(sweeps.DELETE_GRANT_TABLES) & {model._meta.db_table for model, _ in sweeps.SIGNED_TABLES},
                         set())
        source = Path(sweeps.__file__).read_text(encoding='utf-8')
        self.assertEqual(source.count('delete_dictations('), 3)  # Discard, the unsigned sweep, and its definition


class LockTests(SweepCase):
    """Discard and the sweeps lock the dictation's row alone (FOR UPDATE OF it), and a Discard then the rows of its
    sends that are out: a lock taken with a join to the practice would also lock the practice's row, so two Discards of
    one practice would wait on each other, and a sweep's SKIP LOCKED would pass over a dictation whenever anything held
    its practice's row."""

    def test_every_lock_names_the_dictations_table_or_its_sends_only(self):
        from django.test.utils import CaptureQueriesContext
        unsigned = ds.dictation(self.membership, state=dm.Dictation.TRANSCRIBED, now=NOW - DAY)
        ds.dictation(self.membership, state=dm.Dictation.REVIEW, now=NOW - 31 * DAY)
        ds.dictation(self.membership, state=dm.Dictation.SIGNED, now=NOW - 31 * DAY, signed_at=NOW - 31 * DAY)
        with CaptureQueriesContext(connection) as queries, self.captureOnCommitCallbacks(execute=True):
            sweeps.discard(unsigned, self.doctor)
            counts = sweeps.run(NOW)
        self.assertEqual((counts['expired'], counts['audio_deleted']), (1, 1))
        locks = [query['sql'] for query in queries.captured_queries if 'FOR UPDATE' in query['sql']]
        self.assertEqual(len(locks), 4)  # Discard's and its sends', the unsigned sweep's, the audio sweep's
        sends = locks.pop(1)
        self.assertIn(' FROM "dictation_dictationrun" WHERE ', sends)
        self.assertTrue(sends.endswith(' FOR UPDATE'), sends)
        for sql in locks:
            clause = sql.split('FOR UPDATE', 1)[1]
            self.assertTrue(clause.startswith(' OF "dictation_dictation"'), clause)
            self.assertNotIn('studio_workspace', clause)
