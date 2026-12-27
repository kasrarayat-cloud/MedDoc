"""Dictation in the disposal (lane F, F2; DS-8 as revision 5 shrinks it; V1-D-22).

studio.disposal destroys a practice's dictations - every row of every Dictation table, the names to print, every file
under STATE_DIR/dictation/<practice>/ - and a document's disposal the dictation it became, beside the coder's tables, in
the same transaction, the files after the commit, the folder proved empty. Each test names the shape it fails on: a
dictation table or file left (mutation F-12's other half; the widened graph test in tests/test_disposal.py is its first);
a disposal that commits under dictation work in flight or a standing dictation hold (F-13); Anthropic's line dropped or
narrowed, a queued row left out of the certificate's counts, another practice's row counted, a document's certificate
counting a dictation it did not remove, or a failed count printed as a number (F-14); a replay that leaves a restored
dictation. Synthetic data only; files in a temporary STATE_DIR.
"""
import json
import os
import tempfile
import uuid
from datetime import timedelta
from pathlib import Path
from unittest import mock

from django.db import connection, transaction
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from dictation import audio_store, sweeps
from dictation import models as dm
from studio import disposal, models
from tests import dictation_support as ds
from tests.support import coding as f
from tests.test_dictation_discard import before_statement

LAYERS = 'docs/foundation/mutations/synthetic-dictation-disposal.md@0000000'
REASON = 'Synthetic: the practice ended its contract and chose destruction in writing.'
ELEVENLABS = ("ElevenLabs' copies of this practice's dictations, each recording and its transcript in the account's "
              "speech-to-text history: each transcript we can name is deleted by us after our audio is deleted, where "
              "the vendor-copy setting allows it, and kept until the owner's go where it does not; whether that delete "
              "also removes the vendor's recording is not confirmed; those of the dictations this certificate covers "
              "that were not yet deleted when it was made are counted on it; a send whose outcome was never known, "
              "that ended in a server error, or whose answer could not be read may have left copies we cannot name; "
              "its debugging and moderation logs may still keep related data, and deleted items stay in its backups "
              "up to 30 days.")
ANTHROPIC = ("Anthropic's copies of what was sent to write a note (each transcript, every Write again and Try "
             "again included, whether the note was signed, discarded or never finished), until its 30-day retention "
             "ends, unless zero data retention was expressly authorized.")
PCM = b'\x02\x00' * 8000


class DisposalCase(TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.state = Path(self.tmp.name) / 'state'
        override = override_settings(STATE_DIR=self.state, ORIGINALS_DIR=self.state / 'originals')
        override.enable()
        self.addCleanup(override.disable)
        idle = mock.patch.object(disposal, 'switch_in_progress', return_value='')
        idle.start()
        self.addCleanup(idle.stop)
        self.ws, self.other_ws = ds.practice(), ds.practice()
        self.doctor, self.membership = ds.owner(self.ws)
        self.outsider, self.other_membership = ds.owner(self.other_ws)

    def files_for(self, dictation, *, signed=False):
        segment = audio_store.store_segment(dictation, PCM)
        dm.AudioSegment.objects.create(dictation=dictation, index=0, client_key=uuid.uuid4(), size=segment.size,
                                       sha256=segment.sha256, stored_name=segment.name)
        wav = audio_store.store_wav(dictation, b'RIFF' + b'\x00' * 40 + PCM)
        dm.Dictation.objects.filter(pk=dictation.pk).update(wav_name=wav.name, wav_sha256=wav.sha256)
        if signed:
            pdf = audio_store.store_note_file(dictation, 'pdf', b'%PDF-1.7 synthetic dictated note %%EOF')
            dm.NoteFile.objects.create(signature=dictation.signature, fmt='pdf', stored_name=pdf.name,
                                       download_name='QuillMD-note.pdf', sha256=pdf.sha256, size=pdf.size,
                                       renderer_version='synthetic@1')

    def signed(self, membership=None, *, document=False):
        membership = membership or self.membership
        dictation = ds.dictation(membership, state=dm.Dictation.SIGNED)
        self.files_for(dictation, signed=True)
        encounter = None
        if document:
            encounter = f.encounter(membership.workspace, membership.user, title='ZZ-TITLE-MARKER dictated')
            revision = f.paste(encounter, membership.user, text=dictation.signature.text)
            dm.DictationLink.objects.create(dictation=dictation, signature=dictation.signature, revision=revision,
                                            text_sha256=dictation.signature.text_sha256)
        return dictation, encounter

    def unsigned(self, membership=None):
        dictation = ds.dictation(membership or self.membership, state=dm.Dictation.TRANSCRIBED)
        ds.speech_run(dictation)
        self.files_for(dictation)
        return dictation

    def folder(self, dictation):
        return self.state / 'dictation' / str(dictation.workspace_id) / str(dictation.pk)

    def dispose_practice(self, ws=None):
        ws = ws or self.ws
        disposal.close(ws.pk, by='Synthetic Operator', reason=REASON)
        plan = disposal.plan(disposal.workspace_scope(ws.pk), by='Synthetic Operator', reason=REASON)
        event, outcome = disposal.execute(plan.pk, by='Synthetic Operator', approved_by='Synthetic Approver',
                                          authorization_ref=LAYERS)
        return plan, event, outcome

    def dispose_document(self, encounter):
        plan = disposal.plan(disposal.document_scope(encounter.pk), by='Synthetic Operator', reason=REASON)
        event, outcome = disposal.execute(plan.pk, by='Synthetic Operator', approved_by='Synthetic Approver',
                                          authorization_ref=LAYERS)
        return plan, event, outcome

    def rows_of(self, ws):
        """{table: rows} of every Dictation table a disposal deletes, for practice ``ws``."""
        scope = disposal.Scope(disposal.WORKSPACE, ws.pk, ())
        return {model._meta.db_table: disposal.dictation_rows(model, scope).count()
                for model in disposal.dictation_models_listed()}


class PracticeDisposalTests(DisposalCase):
    def test_every_dictation_row_and_file_goes_and_the_queue_and_the_switch_rows_stay(self):
        ds.practice_details(self.membership, phone='555 0100')
        unsigned, (signed, _) = self.unsigned(), self.signed()
        theirs = self.unsigned(self.other_membership)
        before_theirs = self.rows_of(self.other_ws)
        self.assertTrue(all(self.rows_of(self.ws)[model._meta.db_table] for model in
                            (dm.Dictation, dm.AudioSegment, dm.DictationRun, dm.NoteSignature, dm.NoteFile,
                             dm.PrintName, dm.PracticeDetails)))
        plan, event, outcome = self.dispose_practice()
        self.assertEqual(event.stage, models.DisposalEvent.COMPLETED, disposal.certificate(event))
        self.assertEqual(self.rows_of(self.ws), {table: 0 for table in self.rows_of(self.ws)})
        self.assertEqual(plan.counts['rows'][dm.Dictation._meta.db_table], 2)
        for named in (dm.PrintName, dm.PracticeDetails):  # by the signature
            self.assertEqual(event.counts['deleted'][named._meta.db_table], 1)
        self.assertFalse((self.state / 'dictation' / str(self.ws.pk)).exists())  # the folder, proved empty and removed
        self.assertEqual((event.files['remaining'], event.files['deleted']), (0, 5))  # 2 segments, 2 WAVs, 1 PDF
        self.assertTrue(dm.DictationAccess.objects.filter(workspace=self.ws).exists())  # kept, with its reason
        queued = dm.VendorCopyDeletion.objects.filter(workspace_id=self.ws.pk)
        self.assertEqual(sorted(row.dictation_id for row in queued), sorted([unsigned.pk, signed.pk]))
        self.assertEqual({row.origin for row in queued}, {dm.VendorCopyDeletion.DISPOSAL})
        self.assertEqual(self.rows_of(self.other_ws), before_theirs)  # another practice untouched
        self.assertTrue(self.folder(theirs).exists())
        self.assertEqual(event.counts['vendor_copies'],
                         {'confirmed': 0, 'left': 2, 'no_id': 0, 'waiting': 2, 'not_confirmed': 0})

    def test_the_manifest_names_each_dictation_file_and_a_change_makes_the_plan_stale(self):
        dictation = self.unsigned()
        disposal.close(self.ws.pk, by='Synthetic Operator', reason=REASON)
        plan = disposal.plan(disposal.workspace_scope(self.ws.pk), by='Synthetic Operator', reason=REASON)
        manifest = {entry['name']: entry for entry in disposal.plan_manifest(plan)}
        mine = sorted(name for name in manifest if name.startswith(f'dictation/{self.ws.pk}/{dictation.pk}/'))
        self.assertEqual(len(mine), 2)
        for name in mine:
            path = self.folder(dictation) / name.rsplit('/', 1)[1]
            self.assertEqual(manifest[name]['bytes'], path.stat().st_size)
        self.assertEqual(plan.files['files'], 2)
        audio_store.store_segment(dictation, b'\x03\x00' * 10)  # a file added after the plan
        with self.assertRaises(disposal.Refused) as refused:
            disposal.execute(plan.pk, by='Synthetic Operator', approved_by='Synthetic Approver',
                             authorization_ref=LAYERS)
        self.assertIn('stale', ' '.join(refused.exception.reasons))
        self.assertTrue(dm.Dictation.objects.filter(pk=dictation.pk).exists())

    def test_an_entry_the_command_does_not_understand_refuses_with_nothing_destroyed(self):
        dictation = self.unsigned()
        disposal.close(self.ws.pk, by='Synthetic Operator', reason=REASON)
        target = Path(self.tmp.name) / 'elsewhere'
        target.write_bytes(b'not the store\'s')
        (self.folder(dictation) / 'a-link').symlink_to(target)
        with self.assertRaises(disposal.Refused):
            disposal.plan(disposal.workspace_scope(self.ws.pk), by='Synthetic Operator', reason=REASON)
        self.assertTrue(dm.Dictation.objects.filter(pk=dictation.pk).exists())
        self.assertEqual(target.read_bytes(), b'not the store\'s')

    def test_a_linked_store_root_or_folder_refuses_with_nothing_destroyed(self):
        dictation = self.unsigned()
        disposal.close(self.ws.pk, by='Synthetic Operator', reason=REASON)
        root = self.state / 'dictation'
        moved = Path(self.tmp.name) / 'moved-root'
        os.rename(root, moved)
        root.symlink_to(moved, target_is_directory=True)
        try:
            with self.assertRaises(disposal.Refused):
                disposal.plan(disposal.workspace_scope(self.ws.pk), by='Synthetic Operator', reason=REASON)
            self.assertTrue((moved / str(self.ws.pk) / str(dictation.pk)).exists())
            with self.assertRaises(disposal.storage.StoreRefused):  # the root is a link: never followed
                disposal.disk_path(f'dictation/{self.ws.pk}/{dictation.pk}/{"a" * 48}.wav')
        finally:
            root.unlink()
            os.rename(moved, root)
        self.assertTrue(dm.Dictation.objects.filter(pk=dictation.pk).exists())

    def test_both_cannot_reach_lines_verbatim_in_the_tuple_and_in_a_printed_certificate(self):
        self.assertIn(ELEVENLABS, disposal.CANNOT_REACH)
        self.assertIn(ANTHROPIC, disposal.CANNOT_REACH)
        self.assertEqual((disposal.ELEVENLABS_COPIES, disposal.ANTHROPIC_NOTE_COPIES), (ELEVENLABS, ANTHROPIC))
        self.signed()
        _, event, _ = self.dispose_practice()
        text = disposal.certificate(event)
        self.assertIn(f'- {ELEVENLABS}', text)
        self.assertIn(f'- {ANTHROPIC}', text)
        # the coder's own Anthropic line stays as it was beside it
        self.assertIn("Anthropic's copies of what was sent for coding", text)


class OpenWorkTests(DisposalCase):
    """F-13: a disposal never commits under a transcription in flight, a queued note, or a standing dictation hold."""

    def refused_for(self, words):
        with self.assertRaises(disposal.Refused) as refused:
            disposal.plan(disposal.workspace_scope(self.ws.pk), by='Synthetic Operator', reason=REASON)
        self.assertIn(words, ' '.join(refused.exception.reasons))

    def test_each_kind_of_open_work_refuses_until_it_ends(self):
        disposal.close(self.ws.pk, by='Synthetic Operator', reason=REASON)
        dictation = ds.dictation(self.membership, state=dm.Dictation.TRANSCRIBING)
        for state in (dm.DictationJob.QUEUED, dm.DictationJob.RUNNING):
            with self.subTest(job=state):
                job = dm.DictationJob.objects.create(dictation=dictation, kind=dm.DictationJob.TRANSCRIBE, state=state)
                self.refused_for('dictation job(s) are queued or running')
                dm.DictationJob.objects.filter(pk=job.pk).update(state=dm.DictationJob.SUCCEEDED)
        for state in (dm.DictationRun.RESERVED, dm.DictationRun.SENDING):
            with self.subTest(run=state):
                run = ds.speech_run(dictation, state=state)
                self.refused_for('dictation send(s) are reserved or in flight')
                dm.DictationRun.objects.filter(pk=run.pk).update(state=dm.DictationRun.FAILED)
        failed = ds.speech_run(dictation, state=dm.DictationRun.FAILED, transcription_id='')
        hold = dm.DictationHold.objects.create(account='elevenlabs', reason='auth', http_status=401, run=failed)
        self.refused_for('dictation hold(s) set by its runs still stand')
        scope = disposal.workspace_scope(self.ws.pk)
        self.assertEqual(disposal.open_work(scope, holds_only=True),
                         ['1 dictation hold(s) set by its runs still stand; release them first.'])
        dm.DictationHoldRelease.objects.create(hold=hold, released_by=ds.OPERATOR, note='synthetic release')
        plan = disposal.plan(scope, by='Synthetic Operator', reason=REASON)
        self.assertEqual(plan.stage, models.DisposalEvent.PLANNED)

    def test_a_replay_refuses_on_a_standing_hold_but_not_on_work_a_restore_left(self):
        dictation = ds.dictation(self.membership, state=dm.Dictation.TRANSCRIBING)
        dm.DictationJob.objects.create(dictation=dictation, kind=dm.DictationJob.TRANSCRIBE)
        ds.speech_run(dictation, state=dm.DictationRun.SENDING)
        scope = disposal.workspace_scope(self.ws.pk)
        self.assertEqual(disposal.open_work(scope, holds_only=True), [])
        self.assertEqual(len(disposal.open_work(scope)), 2)


class DocumentDisposalTests(DisposalCase):
    def test_a_document_takes_the_dictation_it_became_and_nothing_else(self):
        ds.practice_details(self.membership, phone='555 0100')
        mine, encounter = self.signed(document=True)
        kept, other_encounter = self.signed(document=True)
        unsigned = self.unsigned()
        plan, event, outcome = self.dispose_document(encounter)
        self.assertEqual(event.stage, models.DisposalEvent.COMPLETED, disposal.certificate(event))
        self.assertFalse(dm.Dictation.objects.filter(pk=mine.pk).exists())
        self.assertFalse(self.folder(mine).exists())
        for dictation in (kept, unsigned):
            self.assertTrue(dm.Dictation.objects.filter(pk=dictation.pk).exists())
            self.assertTrue(self.folder(dictation).exists())
        for name in (dm.PrintName, dm.PracticeDetails):  # a document keeps it
            self.assertTrue(name.objects.filter(membership=self.membership).exists())
        self.assertEqual(plan.counts['rows'][dm.DictationLink._meta.db_table], 1)
        self.assertEqual(event.counts['deleted'][dm.DictationLink._meta.db_table], 1)
        self.assertEqual(outcome.dictation_ids, (mine.pk,))
        self.assertEqual(event.counts['vendor_copies'], {'confirmed': 0, 'left': 1, 'no_id': 0, 'waiting': 1,
                                                         'not_confirmed': 0})
        self.assertIn(f'- {ELEVENLABS}', disposal.certificate(event))
        self.assertIn(f'- {ANTHROPIC}', disposal.certificate(event))


class WholeVisitTests(DisposalCase):
    """A visit recorded whole goes with every piece of its sound, with what was said on it, and with its note."""

    def recorded(self, state, *, document=False):
        made, encounter = ds.visit(self.membership, state=state), None
        for index in range(1, 4):
            piece = audio_store.store_segment(made, PCM)
            dm.AudioSegment.objects.create(dictation=made, index=index, client_key=uuid.uuid4(), size=piece.size,
                                           sha256=piece.sha256, stored_name=piece.name)
        if document:
            encounter = f.encounter(self.ws, self.doctor, title='ZZ-TITLE-MARKER a visit')
            ds.handed_over(made, f.paste(encounter, self.doctor, text=made.signature.text))
        return made, encounter

    def test_a_document_takes_the_visit_it_was_made_of_and_no_other(self):
        (mine, encounter), (kept, _) = (self.recorded(dm.Dictation.SIGNED, document=True) for _ in range(2))
        running, _ = self.recorded(dm.Dictation.RECORDING)
        plan, event, outcome = self.dispose_document(encounter)
        self.assertEqual(event.stage, models.DisposalEvent.COMPLETED, disposal.certificate(event))
        self.assertEqual((outcome.dictation_ids, plan.files['files'], event.files['deleted'], event.files['remaining']),
                         ((mine.pk,), 3, 3, 0))
        self.assertEqual([(dm.Dictation.objects.filter(pk=one.pk).exists(), self.folder(one).exists(),
                           dm.TranscriptVersion.objects.filter(dictation_id=one.pk).exists())
                          for one in (mine, kept, running)], [(False,) * 3, (True,) * 3, (True, True, False)])

    def test_a_practice_takes_every_one_also_one_still_recording(self):
        for state in ds.VISIT_STATES:
            self.recorded(state)
        plan, event, _ = self.dispose_practice()
        self.assertEqual(event.stage, models.DisposalEvent.COMPLETED, disposal.certificate(event))
        self.assertEqual(self.rows_of(self.ws), {table: 0 for table in self.rows_of(self.ws)})
        pieces = 3 * len(ds.VISIT_STATES)
        self.assertEqual((plan.files['files'], event.files['deleted'], event.files['remaining']), (pieces, pieces, 0))
        self.assertFalse((self.state / 'dictation' / str(self.ws.pk)).exists())


class AddendumTests(DisposalCase):
    """An addendum (Dictation.adds_to) goes with the document it adds to, signed or not: left out of the scope, the
    document's rows could not be deleted, or the addendum's files and vendor copies would stay uncounted."""

    def added(self, first, *, signed=True):
        made = self.signed()[0] if signed else self.unsigned()
        dm.Dictation.objects.filter(pk=made.pk).update(adds_to=first)
        return made

    def kept(self, dictations):
        return [(dm.Dictation.objects.filter(pk=one.pk).exists(), self.folder(one).exists()) for one in dictations]

    def test_a_document_takes_every_addendum_to_it_in_the_plan_the_counts_and_the_certificate_and_no_other(self):
        (first, encounter), (other, _) = self.signed(document=True), self.signed(document=True)
        mine = [first, self.added(first), self.added(first, signed=False)]
        others = [other, self.added(other), self.unsigned()]
        dictations, files = dm.Dictation._meta.db_table, sum(len(list(self.folder(one).iterdir())) for one in mine)
        plan, event, outcome = self.dispose_document(encounter)
        self.assertEqual(event.stage, models.DisposalEvent.COMPLETED, disposal.certificate(event))
        self.assertEqual((plan.counts['rows'][dictations], event.counts['deleted'][dictations]), (3, 3))
        self.assertEqual((plan.files['files'], event.files['deleted'], event.files['remaining']), (files, files, 0))
        self.assertEqual(set(outcome.dictation_ids), {one.pk for one in mine})
        self.assertEqual(event.counts['vendor_copies']['left'], 3)
        text = disposal.certificate(event)
        self.assertIn(f'{dictations} 3', text)
        self.assertIn('3 copy or copies left', text)
        self.assertEqual((self.kept(mine), self.kept(others)), ([(False, False)] * 3, [(True, True)] * 3))

    def test_a_practice_takes_a_document_and_its_addenda(self):
        first, _ = self.signed(document=True)
        mine = [first, self.added(first), self.added(first, signed=False)]
        plan, event, _ = self.dispose_practice()
        self.assertEqual(event.stage, models.DisposalEvent.COMPLETED, disposal.certificate(event))
        self.assertEqual(plan.counts['rows'][dm.Dictation._meta.db_table], 3)
        self.assertEqual(self.kept(mine), [(False, False)] * 3)

    @override_settings(DICTATION='on')
    def test_a_page_read_while_its_document_is_destroyed_says_that_there_is_none(self):
        """Its own, and that of an addendum signed or only begun: between any two statements of the answer."""
        first, encounter = self.signed(document=True)
        read = (first, self.added(first), self.added(first, signed=False))
        client = ds.doctor_client(self.doctor)
        for made in read:
            number, met, came = 0, [''], []
            while len(met) > number:
                number, before = number + 1, transaction.savepoint()
                with self.subTest(made.state, first=made is first, number=number), before_statement(
                        number, lambda: disposal._delete_dictation_rows(disposal.document_scope(encounter.pk),
                                                                        [one.pk for one in read])) as met:
                    came.append(client.get(f'/api/dictations/{made.pk}').status_code)
                transaction.savepoint_rollback(before)
            self.assertGreater(number, 20, 'the control: that many points there are')
            self.assertEqual((came[-1], set(came)), (200, {200, 404}))

    def test_work_still_under_way_on_an_addendum_refuses_it_with_nothing_destroyed(self):
        first, encounter = self.signed(document=True)
        added = self.added(first, signed=False)
        dm.DictationJob.objects.create(dictation=added, kind=dm.DictationJob.WRITE_NOTE, requested_by=self.doctor)
        with self.assertRaisesMessage(disposal.Refused, '1 dictation job(s) are queued or running.'):
            self.dispose_document(encounter)
        self.assertEqual(self.kept([first, added]), [(True, True)] * 2)

    def test_a_documents_dictations_are_locked_before_their_files_are_read_and_an_addendum_before_its_document(self):
        """An addendum not signed yet is worked on still: a piece of its recording, a send or its signature waits, or finds
        nothing. Sign takes the two rows in the same order. A practice's are not locked: it is closed first."""
        first, encounter = self.signed(document=True)
        added = self.added(first, signed=False)
        read, locked = disposal.scope_files, []

        def files(scope):
            asked = [one['sql'] for one in connection.queries
                     if 'FOR UPDATE' in one['sql'] and f'FROM "{dm.Dictation._meta.db_table}"' in one['sql']]
            with connection.cursor() as cursor:
                for one in asked:  # asked once more, for its rows in the order they were locked in
                    cursor.execute(one)
                    locked.append([pk for pk, in cursor.fetchall()])
            return read(scope)

        with mock.patch.object(disposal, 'scope_files', side_effect=files), CaptureQueriesContext(connection):
            self.dispose_document(encounter)
        self.assertEqual(locked, [[added.pk, first.pk]])
        locked.clear()
        self.unsigned()
        with mock.patch.object(disposal, 'scope_files', side_effect=files) as reads, CaptureQueriesContext(connection):
            self.dispose_practice()
        self.assertEqual((reads.called, any(locked)), (True, False))  # the sweeps' own statements find none

    def test_an_addendum_an_earlier_release_coded_is_disposed_of_before_the_document_it_adds_to(self):
        (first, encounter), (added, coded) = self.signed(document=True), self.signed(document=True)
        dm.Dictation.objects.filter(pk=added.pk).update(adds_to=first)
        with self.assertRaisesMessage(disposal.Refused, f'An addendum to this document was coded as a document of its own '
                                                        f'({coded.pk}): dispose of that one first.'):
            self.dispose_document(encounter)
        with self.assertRaisesMessage(disposal.Refused, f'({coded.pk}): dispose of that one first.'):
            disposal.destroy(disposal.document_scope(encounter.pk), holds_only=True)  # and once more under its locks
        self.assertEqual(self.kept([first, added]), [(True, True)] * 2)
        for document, left in ((coded, [(True, True), (False, False)]), (encounter, [(False, False)] * 2)):
            _plan, event, _ = self.dispose_document(document)
            self.assertEqual(event.stage, models.DisposalEvent.COMPLETED, disposal.certificate(event))
            self.assertEqual(self.kept([first, added]), left)

    def test_a_file_the_orphan_sweep_took_first_is_gone_and_no_failure(self):
        """Once the rows are gone a sweep may take the files before the disposal does."""
        first, encounter = self.signed(document=True)
        remove = disposal._remove_files

        def swept(scope, outcome):
            for path in self.folder(first).iterdir():
                path.unlink()
            return remove(scope, outcome)

        with mock.patch.object(disposal, '_remove_files', side_effect=swept):
            _plan, event, _ = self.dispose_document(encounter)
        self.assertEqual((event.stage, event.files['deleted'], event.files['remaining']), (models.DisposalEvent.COMPLETED, 0, 0),
                         disposal.certificate(event))
        a_folder, a_link = (self.folder(first) / f'{letter * 48}.wav' for letter in 'ab')
        a_folder.mkdir(parents=True)  # and what stands there and is no stored file is left, as ever
        (self.state / 'elsewhere').write_text('kept')
        a_link.symlink_to(self.state / 'elsewhere')
        for left in (a_folder, a_link):
            with self.assertRaises(disposal.storage.StoreRefused):
                disposal._delete_disk_file(f'dictation/{self.ws.pk}/{first.pk}/{left.name}')
        self.assertTrue(a_link.is_symlink())

    def test_a_practice_takes_an_addendum_an_earlier_release_coded_along(self):
        (first, _), (added, _) = self.signed(document=True), self.signed(document=True)
        dm.Dictation.objects.filter(pk=added.pk).update(adds_to=first)
        _plan, event, _ = self.dispose_practice()
        self.assertEqual(event.stage, models.DisposalEvent.COMPLETED, disposal.certificate(event))
        self.assertEqual(self.kept([first, added]), [(False, False)] * 2)

    def test_an_addendum_begun_while_its_document_is_destroyed_stops_it_with_nothing_destroyed(self):
        first, encounter = self.signed(document=True)
        late, delete = self.unsigned(), disposal._delete_dictation_rows

        def begun_meanwhile(scope, ids):  # as another connection commits it, after the scope's dictations were found
            dm.Dictation.objects.filter(pk=late.pk).update(adds_to=first)
            return delete(scope, ids)

        with mock.patch.object(disposal, '_delete_dictation_rows', begun_meanwhile):
            with self.assertRaisesMessage(disposal.NotDestroyed, 'nothing was destroyed'):
                self.dispose_document(encounter)
        self.assertEqual(self.kept([first, late]), [(True, True)] * 2)

    def test_a_legal_hold_keeps_a_document_with_its_addenda(self):
        first, encounter = self.signed(document=True)
        mine = [first, self.added(first), self.added(first, signed=False)]
        held = {'workspace_id': self.ws.pk, 'by': 'Synthetic Operator', 'reason_sha256': '0' * 64}
        models.LegalHold.objects.create(on=True, **held)
        with self.assertRaises(disposal.Refused):
            self.dispose_document(encounter)
        long_after = timezone.now() + timedelta(days=400)
        sweeps.run(long_after)
        self.assertEqual(self.kept(mine), [(True, True)] * 3)
        models.LegalHold.objects.create(on=False, **held)  # and it was the hold that kept the unsigned one
        sweeps.run(long_after)
        self.assertEqual([row for row, _ in self.kept(mine)], [True, True, False])


class VendorCopyCountTests(DisposalCase):
    """V1-D-22's certificate counts: the deletes confirmed and the copies left, by kind, in the disposal's scope."""

    def test_under_delete_with_the_drain_not_run_the_copies_are_left_never_zero(self):
        self.signed()  # its audio still kept: no queue row yet; the disposal writes it
        with override_settings(DICTATION_VENDOR_DELETE='delete'):
            _, event, _ = self.dispose_practice()
        self.assertEqual(event.counts['vendor_copies'], {'confirmed': 0, 'left': 1, 'no_id': 0, 'waiting': 0,
                                                         'not_confirmed': 1})
        text = disposal.certificate(event)
        self.assertIn('0 delete(s) confirmed; 1 copy or copies left', text)
        self.assertIn('1 not yet confirmed deleted', text)
        self.assertNotIn('0 copy or copies left', text)

    def test_each_kind_is_counted_in_the_practices_scope_only(self):
        signed, _ = self.signed()
        done_row = dm.VendorCopyDeletion.objects.create(account='elevenlabs', transcription_id='synth' + 'd' * 15,
                                                        workspace_id=self.ws.pk, dictation_id=uuid.uuid4(),
                                                        run_id=uuid.uuid4(), origin=dm.VendorCopyDeletion.SWEEP)
        dm.VendorCopyDeletionDone.objects.create(queue=done_row, http_status=200)
        discarded = uuid.uuid4()  # a dictation this practice discarded earlier: its no_id row stays and is counted
        dm.VendorCopyDeletion.objects.create(account='elevenlabs', no_id=True, workspace_id=self.ws.pk,
                                             dictation_id=discarded, run_id=None, origin=dm.VendorCopyDeletion.WORKER)
        dm.VendorCopyDeletion.objects.create(account='elevenlabs', transcription_id='synth' + 'e' * 15,
                                             workspace_id=self.other_ws.pk, dictation_id=uuid.uuid4(),
                                             run_id=uuid.uuid4(), origin=dm.VendorCopyDeletion.SWEEP)
        _, event, _ = self.dispose_practice()
        copies = event.counts['vendor_copies']
        self.assertEqual(copies, {'confirmed': 1, 'left': 2, 'no_id': 1, 'waiting': 1, 'not_confirmed': 0})
        in_scope = dm.VendorCopyDeletion.objects.filter(workspace_id=self.ws.pk)
        self.assertEqual(copies['left'], in_scope.filter(done__isnull=True).count())
        self.assertIn('1 may be at the vendor', disposal.certificate(event))
        self.assertIn('1 waiting for the owner\'s go to delete', disposal.certificate(event))

    def test_a_documents_certificate_counts_the_dictation_it_removed_and_no_other(self):
        sweeps_now = timezone.now()
        early = [self.signed()[0] for _ in range(2)]
        for dictation in early:  # signed 31 days ago: the audio sweep writes their waiting rows
            dm.Dictation.objects.filter(pk=dictation.pk).update(signed_at=sweeps_now - timedelta(days=31))
        with self.captureOnCommitCallbacks(execute=True):
            sweeps.run(sweeps_now)
        self.assertEqual(dm.VendorCopyDeletion.objects.filter(dictation_id__in=[d.pk for d in early]).count(), 2)
        third, encounter = self.signed(document=True)
        dm.VendorCopyDeletion.objects.create(account='elevenlabs', no_id=True, workspace_id=self.ws.pk,
                                             dictation_id=third.pk, run_id=None, origin=dm.VendorCopyDeletion.WORKER)
        _, event, _ = self.dispose_document(encounter)
        self.assertEqual(event.counts['vendor_copies'], {'confirmed': 0, 'left': 2, 'no_id': 1, 'waiting': 1,
                                                         'not_confirmed': 0})

    def test_a_count_that_fails_is_not_known_never_a_number_and_the_run_fails(self):
        self.signed()
        with mock.patch.object(disposal, 'vendor_copy_counts', side_effect=RuntimeError('synthetic count failure')):
            _, event, _ = self.dispose_practice()
        self.assertEqual(event.stage, models.DisposalEvent.FAILED)
        self.assertIsNone(event.counts['vendor_copies'])
        self.assertIn('counts: RuntimeError', event.counts['problems'])
        text = disposal.certificate(event)
        self.assertIn('deletes confirmed not known; copies left not known', text)
        self.assertNotIn('copy or copies left (', text)

    def test_an_event_from_before_dictation_prints_no_vendor_line(self):
        self.assertEqual(disposal.vendor_copy_lines({'audit_rows_kept': 3}), [])


class ReplayTests(DisposalCase):
    def test_a_replay_destroys_a_restored_dictation_again(self):
        self.signed()
        keys = list(models.FileKey.objects.values_list('pk', 'wrapped_key'))
        self.dispose_practice()
        ledger = disposal.ledger_lines()
        # a restore from a backup older than the disposal brings a dictation, its files and its name back, and the
        # practice's own key as it was
        for pk, wrapped in keys:
            models.FileKey.objects.filter(pk=pk).update(wrapped_key=wrapped, destroyed_at=None)
        restored = ds.dictation(self.membership, state=dm.Dictation.TRANSCRIBED)
        self.files_for(restored)
        ds.print_name(self.membership, 'Dr Restored Synthetic')
        ds.practice_details(self.membership, phone='555 0100')
        report = disposal.replay(ledger)  # the dry run sees it
        item = next(item for item in report['items'] if item['needed'])
        self.assertTrue(item['remains']['rows'][dm.Dictation._meta.db_table])
        self.assertGreater(item['remains']['files'], 0)
        report = disposal.replay(ledger, execute_it=True, by='Synthetic Operator', approved_by='Synthetic Approver',
                                 authorization_ref=LAYERS)
        self.assertIsNone(report['stopped'], json.dumps(report, default=str)[:2000])
        self.assertFalse(dm.Dictation.objects.filter(pk=restored.pk).exists())
        for name in (dm.PrintName, dm.PracticeDetails):
            self.assertFalse(name.objects.filter(membership__workspace=self.ws).exists())
        self.assertFalse((self.state / 'dictation' / str(self.ws.pk)).exists())
        self.assertFalse(models.FileKey.objects.filter(workspace_id=self.ws.pk, destroyed_at=None).exists())

    def restored(self, encounter):
        """What a backup older than its disposal brings back of a document that was dictated: its dictation."""
        dictation = ds.dictation(self.membership, state=dm.Dictation.SIGNED)
        self.files_for(dictation, signed=True)
        models.Encounter._base_manager.filter(pk=encounter.pk).update(destroyed_at=None, title='ZZ restored', state='ready')
        encounter = models.Encounter._base_manager.get(pk=encounter.pk)
        revision = f.paste(encounter, self.membership.user, text=dictation.signature.text)
        dm.DictationLink.objects.create(dictation=dictation, signature=dictation.signature, revision=revision,
                                        text_sha256=dictation.signature.text_sha256)
        return dictation

    def test_a_replay_goes_on_over_an_addendum_that_an_earlier_entry_destroys(self):
        """A document whose addendum an earlier release coded is disposed of after that one, and a replay after a restore
        does both again in that order; where the ledger holds no disposal of the addendum it refuses, as ever."""
        (first, encounter), (added, coded) = self.signed(document=True), self.signed(document=True)
        dm.Dictation.objects.filter(pk=added.pk).update(adds_to=first)
        for document in (coded, encounter):
            self.dispose_document(document)
        ledger = disposal.ledger_lines()

        def replayed(lines):
            again = [self.restored(encounter), self.restored(coded)]
            dm.Dictation.objects.filter(pk=again[1].pk).update(adds_to=again[0])
            return again, disposal.replay(lines, execute_it=True, by='Synthetic Operator', approved_by='Synthetic Approver',
                                          authorization_ref=LAYERS)

        again, report = replayed(ledger)
        self.assertEqual((report['stopped'], [item['status'] for item in report['items']]),
                         (None, [models.DisposalEvent.COMPLETED] * 2), json.dumps(report, default=str)[:2000])
        self.assertFalse(dm.Dictation.objects.filter(pk__in=[one.pk for one in again]).exists())
        alone = [line for line in ledger if str(coded.pk) not in line]
        self.assertNotEqual(len(alone), len(ledger))
        for lines in (alone, ledger[::-1]):  # none of the addendum's, or only after the document's
            with self.assertRaises(disposal.Refused) as refused:
                replayed(lines)
            self.assertIn(f'({coded.pk}): dispose of that one first.', ' '.join(refused.exception.reasons))
