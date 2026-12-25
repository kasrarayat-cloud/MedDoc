"""A practice's file key and its disposal (F1's crypto-erase; studio.disposal over studio.file_crypto).

- A practice that never sealed a file has no key, and its disposal says nothing of one: the plan, the events, the
  certificate and the ledger are what they were.
- A whole practice's disposal destroys its key last, its rows committed as deleted and none of its files left. A stray
  sealed copy opens by nothing afterwards. Another practice's key, and a document's disposal, are no part of it.
- What keeps the key - a file that would not go, a legal hold set meanwhile, an error, a stop - is recorded: the run did
  not complete, and a new plan of the practice finishes it. The key is whole or gone at every moment.
- A replay after a restore destroys the key the restore brought back.
- A copy that a sealing run left beside a file goes with the file.

Synthetic practices only; every key is made here and lives in the test's environment."""
from __future__ import annotations

import os
import signal
from pathlib import Path
from unittest import mock

from django.core.management import CommandError
from django.db import OperationalError
from django.db.models import Model
from django.test import SimpleTestCase, TestCase, override_settings

from dictation import audio_store
from studio import disposal, file_crypto, legal_hold, models, storage
from studio.management.commands.dispose import Stopped
from tests import dictation_support as ds
from tests import test_r1_repair_d2 as d2
from tests.test_disposal import RepairCase, installer_idle, read_only, reason_file
from tests.test_legal_hold import hold, no_hold_meanwhile
from tests.test_sealed_files import Sealing

Event, FileKey = models.DisposalEvent, models.FileKey
KEY_TABLE = 'studio_filekey'


class SealedPracticeCase(Sealing, RepairCase):
    """The two synthetic practices of tests.test_disposal, every stored file and report of theirs sealed."""

    def key(self, ws=None):
        return FileKey.objects.get(workspace_id=(ws or self.ws).pk)

    def assertAlive(self, ws=None):
        key = self.key(ws)
        self.assertIsNone(key.destroyed_at)
        self.assertGreater(len(set(bytes(key.wrapped_key))), 8)  # random bytes, not overwritten ones
        file_crypto.seal((ws or self.ws).pk, b'synthetic', 'original:probe')  # and it seals

    def assertDestroyed(self, ws=None):
        key = self.key(ws)
        self.assertIsNotNone(key.destroyed_at)
        self.assertEqual(bytes(key.wrapped_key), bytes(60))  # the wrapped key itself is overwritten, not only marked
        with self.assertRaises(file_crypto.KeyUnavailable):
            file_crypto.seal((ws or self.ws).pk, b'synthetic', 'original:probe')

    def plan_again(self, ws=None):
        self.command('--plan', '--workspace', str((ws or self.ws).pk), '--by', 'Synthetic Operator',
                     '--reason-file', reason_file(self.scratch.name))
        return Event.objects.filter(stage=Event.PLANNED).latest('created_at')

    def last(self):
        return Event.objects.latest('created_at')


class NoKeyTests(SealedPracticeCase, TestCase):
    """While files are not sealed no practice has a key, and nothing of a disposal mentions one."""
    switch = 'off'

    def test_a_practice_with_no_key_is_destroyed_as_before(self):
        self.kek(None)
        self.seed()
        with mock.patch.object(disposal, '_vacuum', wraps=disposal._vacuum) as vacuum:
            plan = self.close_and_plan()
            output = self.execute(plan) + self.command('--ledger')
        dry = self.command('--replay-ledger', str(self.ledger_file()))
        for text in (output, dry):
            self.assertNotIn('file key', text)
            self.assertNotIn('file_key', text)
        self.assertEqual([event.stage for event in Event.objects.order_by('created_at', 'pk')],
                         [Event.CLOSED, Event.PLANNED, Event.COMMITTED, Event.COMPLETED])
        (tables,), _ = vacuum.call_args
        self.assertNotIn(KEY_TABLE, tables)
        self.assertFalse(FileKey.objects.exists())


class KeyDestroyedTests(SealedPracticeCase, TestCase):
    def test_the_key_goes_last_and_only_the_practices_own(self):
        self.seed()
        name = self.a_note.files.get().storage_name
        stray = storage.stored_path(name).read_bytes()  # a copy somebody kept: only the key closes it
        self.assertTrue(file_crypto.open_sealed(self.ws.pk, stray, f'original:{name}').startswith(b'%PDF-'))
        theirs = self.b_note.files.get()
        plan = self.close_and_plan()
        self.assertEqual(plan.counts['file_key'], 'left')
        seen, real = [], FileKey.save

        def save(key, **kwargs):  # what stands when the key goes
            seen.append((models.SourceFile.objects.filter(encounter__workspace=self.ws).count(),
                         models.Encounter.objects.filter(workspace=self.ws, destroyed_at=None).count(),
                         storage.workspace_folder(self.ws.pk).exists()))
            return real(key, **kwargs)
        with mock.patch.object(FileKey, 'save', save), \
                mock.patch.object(disposal, '_vacuum', wraps=disposal._vacuum) as vacuum:
            output = self.execute(plan)
        self.assertEqual(seen, [(0, 0, False)])  # its rows and its files went first
        self.assertDestroyed()
        completed = Event.objects.get(stage=Event.COMPLETED)
        self.assertEqual(completed.counts['file_key'], 'destroyed')
        self.assertIn(disposal.FILE_KEY_LINES['destroyed'], output)
        self.assertIn(FileKey, disposal.KEPT_MODELS)  # its row stays; no path leads there, so test_disposal cannot miss it
        (tables,), _ = vacuum.call_args
        self.assertEqual(set(tables) - set(disposal.touched_tables(disposal.workspace_scope(self.ws.pk))), {KEY_TABLE})
        with self.assertRaises(file_crypto.KeyUnavailable):  # the key-encryption key is still here
            file_crypto.open_sealed(self.ws.pk, stray, f'original:{name}')
        self.assertAlive(self.other_ws)
        self.assertTrue(storage.read_own_original(self.other_ws.pk, theirs).startswith(b'%PDF-'))

    def test_nothing_of_a_disposal_needs_the_sites_key(self):
        """It opens no file, so the installer gives it none; and a site that lost its key can still destroy what is left."""
        self.seed()
        self.kek(None)
        output, error = self.carry_out(self.close_and_plan())
        self.assertIsNone(error, output)
        completed = self.last()
        self.assertEqual((completed.stage, completed.counts['file_key'], completed.files['remaining']),
                         (Event.COMPLETED, 'destroyed', 0))
        self.assertEqual(bytes(self.key().wrapped_key), bytes(60))
        self.assertFalse(storage.workspace_folder(self.ws.pk).exists())

    def test_a_documents_disposal_leaves_the_key_to_the_practices_other_files(self):
        self.seed()
        plan = self.plan_document(self.a_note)
        output, error = self.carry_out(plan)
        self.assertIsNone(error, output)
        self.assertAlive()
        for event in Event.objects.all():
            self.assertNotIn('file_key', event.counts)
        self.assertNotIn('file key', output)
        self.assertTrue(storage.read_own_original(self.ws.pk, self.a_word.files.get()).startswith(b'PK'))

    def test_no_hold_is_answered_while_the_key_is_being_destroyed(self):
        self.seed()
        scope = disposal.workspace_scope(self.ws.pk)
        outcome = disposal.Outcome(deleted={}, tombstones=0, accounts={}, entries=[])
        no_hold_meanwhile(self, lambda: disposal._destroy_file_key(scope, outcome))
        self.assertAlive()  # the probe rolled back


class KeyKeptTests(SealedPracticeCase, TestCase):
    """What keeps the key is recorded, and a new plan of the practice finishes the run."""

    def finish(self):
        output, error = self.carry_out(self.plan_again())
        self.assertIsNone(error, output)
        self.assertDestroyed()
        self.assertEqual((self.last().stage, self.last().counts['file_key']), (Event.COMPLETED, 'destroyed'))

    def assertKept(self, output, error):
        self.assertIn('did not complete', error)
        failed = self.last()
        self.assertEqual((failed.stage, failed.counts['rows_destroyed'], failed.counts['file_key']),
                         (Event.FAILED, 'yes', 'left'))
        self.assertIn(disposal.FILE_KEY_LINES['left'], output)
        self.assertAlive()
        return failed

    def test_a_file_that_would_not_go_keeps_the_key_until_a_new_plan_takes_both(self):
        self.seed()
        plan = self.close_and_plan()
        with read_only(storage.workspace_folder(self.ws.pk)):
            output, error = self.carry_out(plan)
        failed = self.assertKept(output, error)
        self.assertTrue(failed.files['remaining'])
        self.assertEqual(failed.counts['remaining'], {KEY_TABLE: 1})
        self.finish()

    def test_a_hold_set_since_the_rows_went_keeps_the_key_until_it_is_released(self):
        self.seed()
        plan, real = self.close_and_plan(), disposal._remove_files

        def remove(scope, outcome):
            real(scope, outcome)
            hold(self.ws)
        with mock.patch.object(disposal, '_remove_files', side_effect=remove):
            output, error = self.carry_out(plan)
        failed = self.assertKept(output, error)
        self.assertEqual(failed.counts['problems'], ['file key: UnderLegalHold'])
        self.assertIn('What failed after the commit: file key: UnderLegalHold', output)
        with self.assertRaisesRegex(Exception, 'under a legal hold'):
            self.plan_again()
        hold(self.ws, on=False)
        self.finish()

    def test_an_error_while_it_goes_leaves_the_key_whole(self):
        self.seed()
        plan = self.close_and_plan()
        with mock.patch.object(FileKey, 'save', side_effect=OperationalError('synthetic')):
            output, error = self.carry_out(plan)
        self.assertEqual(self.assertKept(output, error).counts['problems'], ['file key: OperationalError'])
        self.finish()

    def test_a_run_that_died_before_the_key_went_is_finished_by_a_replay_or_a_new_plan(self):
        """The process dies with the rows and the files gone and the key not: only the 'committed' event stands."""
        self.seed()
        plan = self.close_and_plan()

        def die(scope, outcome):
            raise KeyboardInterrupt
        with mock.patch.object(disposal, '_destroy_file_key', side_effect=die), \
                mock.patch.object(disposal, '_record', side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
            with installer_idle():
                disposal.execute(plan.pk, by='Synthetic Operator', approved_by='Synthetic Approver',
                                 authorization_ref='synthetic@0000000')
        self.assertEqual(self.last().stage, Event.COMMITTED)
        self.assertFalse(storage.workspace_folder(self.ws.pk).exists())
        self.assertAlive()
        ledger = self.ledger_file()
        self.assertIn('its file key alive', self.command('--replay-ledger', str(ledger)))
        self.assertAlive()  # that was a dry run
        output, error = self.replay(ledger)
        self.assertIsNone(error, output)
        self.assertDestroyed()
        self.assertEqual(self.last().counts['file_key'], 'destroyed')
        self.assertNotIn('its file key alive', self.command('--replay-ledger', str(ledger)))

    def test_a_replay_after_a_restore_destroys_the_key_again_even_when_nothing_else_came_back(self):
        self.seed()
        before = bytes(self.key().wrapped_key)
        self.execute(self.close_and_plan())
        ledger = self.ledger_file()
        self.forget_the_ledger()
        FileKey.objects.filter(workspace_id=self.ws.pk).update(wrapped_key=before, destroyed_at=None)
        self.assertAlive()
        output, error = self.replay(ledger)
        self.assertIsNone(error, output)
        self.assertDestroyed()
        self.assertAlive(self.other_ws)
        self.assertIn('nothing to do', self.replay(ledger)[0])  # once is enough

    def test_what_cannot_be_read_about_the_key_is_said_to_be_unknown(self):
        self.seed()
        plan = self.close_and_plan()
        with mock.patch.object(disposal, 'file_key_state', side_effect=OperationalError('synthetic')):
            output, error = self.carry_out(plan)
        self.assertIn('did not complete', error)
        self.assertEqual(self.last().counts['file_key'], 'unknown')
        self.assertIn(disposal.FILE_KEY_LINES['unknown'], output)


@override_settings(SESSION_ENGINE='studio.session_store')  # the site's store: a whole practice's accounts end too
class StopTests(Sealing, d2.HoldCase):
    """A stop signal and the one step after the commit that writes, each a committed run with one real SIGTERM through
    the command's own handler (tests.test_r1_repair_d2): the key is whole or gone, and the record says which."""

    def destroyed_with_a_stop(self, tracer, fired):
        """The practice closed, planned and destroyed with that one signal; its 'failed' event."""
        self.document('stop')
        reason = reason_file(self.scratch.name)
        for act in ('--close', '--plan'):
            status, _, err = self.dispose(act, '--workspace', str(self.ws.pk), '--by', 'Synthetic Operator',
                                          '--reason-file', reason)
            self.assertEqual(status, 0, err)
        status, out, err = self.execute(Event.objects.get(stage=Event.PLANNED), tracer=tracer)
        self.assertEqual((len(fired), status), (1, 128 + signal.SIGTERM), err[-800:])
        self.assert_names_only_what_committed(out)
        failed = Event.objects.get(stage=Event.FAILED)
        self.assertEqual((failed.counts['rows_destroyed'], failed.counts['problems']), ('yes', ['file key: Stopped']))
        self.assertIn(disposal.FILE_KEY_LINES[failed.counts['file_key']], out)
        self.assertFalse(storage.workspace_folder(self.ws.pk).exists())
        return failed

    @staticmethod
    def saves_the_key(frame, event):
        return event == 'call' and frame.f_code is Model.save.__code__ and isinstance(frame.f_locals.get('self'), FileKey)

    def assertGone(self, failed):
        self.assertEqual(failed.counts['file_key'], 'destroyed')
        key = FileKey.objects.get(workspace_id=self.ws.pk)
        self.assertIsNotNone(key.destroyed_at)
        self.assertEqual(bytes(key.wrapped_key), bytes(60))

    def test_a_stop_as_the_key_is_overwritten_lets_it_go_whole(self):
        tracer, fired = d2.one_signal(d2.after_arming(self.saves_the_key, d2.statement_sent), watch={d2.STATEMENT_GEN})
        with mock.patch.object(disposal, '_cancel_statement_in_flight') as cancel:
            self.assertGone(self.destroyed_with_a_stop(tracer, fired))
        cancel.assert_not_called()  # never around a statement that writes

    def test_a_stop_as_that_commits_lets_it_go_whole(self):
        tracer, fired = d2.one_signal(d2.after_arming(
            self.saves_the_key, lambda frame, event: event == 'line' and frame.f_code is d2.COMMAND_GEN
            and frame.f_lineno == d2.COMMAND_SENT and frame.f_locals.get('command') == b'COMMIT'), watch={d2.COMMAND_GEN})
        self.assertGone(self.destroyed_with_a_stop(tracer, fired))

    def test_a_stop_before_it_is_overwritten_leaves_it_whole_for_a_new_plan(self):
        held = legal_hold.is_held.__code__
        tracer, fired = d2.one_signal(d2.after_arming(
            lambda frame, event: event == 'call' and frame.f_code is held
            and frame.f_back.f_code is disposal._destroy_file_key.__code__, d2.statement_sent), watch={d2.STATEMENT_GEN})
        failed = self.destroyed_with_a_stop(tracer, fired)
        self.assertEqual(failed.counts['file_key'], 'left')
        self.assertIsNone(FileKey.objects.get(workspace_id=self.ws.pk).destroyed_at)
        file_crypto.seal(self.ws.pk, b'synthetic', 'original:probe')  # whole: it still seals
        status, _, err = self.dispose('--plan', '--workspace', str(self.ws.pk), '--by', 'Synthetic Operator',
                                      '--reason-file', reason_file(self.scratch.name))
        self.assertEqual(status, 0, err)
        status, out, err = self.execute(Event.objects.filter(stage=Event.PLANNED).latest('created_at'))
        self.assertEqual(status, 0, err)
        self.assertGone(Event.objects.get(stage=Event.COMPLETED))


class WritingTests(SimpleTestCase):
    def test_only_around_a_write_is_nothing_cancelled(self):
        holding = disposal.StopSignalHold()
        holding.reset(armed=True)
        holding.hold()
        with mock.patch.object(disposal, '_cancel_statement_in_flight', return_value=True) as cancel, \
                mock.patch.object(disposal.connection, 'execute_wrapper'):
            with holding.cancelling():
                with holding.writing():
                    self.assertTrue(holding.keep(Stopped(signal.SIGTERM)))
                cancel.assert_not_called()
                self.assertTrue(holding.keep(Stopped(signal.SIGTERM)))
                cancel.assert_called_once()


class SealingCopyTests(SealedPracticeCase, TestCase):
    """The copy a sealing run left beside a file (storage.sealing_copy) goes with the file, and with no other."""

    def copy_beside(self, name):
        path = storage.stored_path(storage.sealing_copy(name))
        path.write_bytes(b'half of a sealed file')
        return path

    def test_a_documents_disposal_takes_the_copies_beside_its_files_alone(self):
        self.seed()
        view = models.CodingRound.objects.get(encounter=self.a_word).view_pdf_storage_name
        mine = [self.copy_beside(self.a_word.files.get().storage_name), self.copy_beside(view)]
        others = self.copy_beside(self.a_note.files.get().storage_name)
        plan = self.plan_document(self.a_word)
        self.assertEqual(plan.files['files'], 4)
        output, error = self.carry_out(plan)
        self.assertIsNone(error, output)
        self.assertEqual([path.exists() for path in [*mine, others]], [False, False, True])
        completed = Event.objects.get(stage=Event.COMPLETED)
        self.assertEqual((completed.files['deleted'], completed.files['remaining']), (4, 0))

    def test_one_that_would_not_go_is_named_and_a_new_plan_takes_it(self):
        self.seed()
        copy = self.copy_beside(self.a_note.files.get().storage_name)
        with read_only(storage.workspace_folder(self.ws.pk)):
            _, error = self.carry_out(self.plan_document(self.a_note))
        self.assertIn('did not complete', error)
        self.assertIn(f'{self.ws.pk}/{copy.name}', self.last().files['remaining_names'])
        output, error = self.carry_out(self.plan_document(self.a_note))
        self.assertIsNone(error, output)
        self.assertFalse(copy.exists())

    def test_a_link_under_that_name_is_never_followed(self):
        self.seed()
        outside = Path(self.scratch.name) / 'outside.txt'
        outside.write_text('synthetic')
        path = storage.stored_path(storage.sealing_copy(self.a_note.files.get().storage_name))
        path.symlink_to(outside)
        with self.assertRaisesRegex(Exception, 'cannot be read'):
            self.plan_document(self.a_note)
        self.assertTrue(outside.exists())

    def test_a_folder_that_cannot_be_entered_refuses_the_plan_as_before(self):
        """Whether a copy lies there cannot be seen, nor whether the file does: the plan refuses, and says it of the file."""
        if os.geteuid() == 0:
            self.skipTest('root enters a folder of mode 000')
        self.seed()
        folder = storage.workspace_folder(self.ws.pk)
        self.addCleanup(os.chmod, folder, 0o700)
        os.chmod(folder, 0)
        for scope in (('--encounter', str(self.a_note.pk)), ('--workspace', str(self.ws.pk))):
            with self.subTest(scope[0]), self.assertRaisesRegex(CommandError, "outside the practice's own folder"):
                self.command('--plan', *scope, '--by', 'Synthetic Operator', '--reason-file',
                             reason_file(self.scratch.name))
        self.assertFalse(Event.objects.filter(stage=Event.PLANNED).exists())

    def test_a_practices_disposal_takes_every_copy_its_dictations_too(self):
        self.seed()
        copies = [self.copy_beside(self.a_note.files.get().storage_name)]
        dictation = ds.dictation(models.Membership.objects.get(user=self.owner, workspace=self.ws))
        folder = audio_store.root_path() / str(self.ws.pk) / str(dictation.pk)
        folder.mkdir(parents=True, mode=0o700)
        copies.append(folder / f'{"0" * 32}.wav{storage.SEALING_SUFFIX}')
        copies[-1].write_bytes(b'half of a sealed recording')
        output = self.execute(self.close_and_plan())
        self.assertIn('CPT Studio destruction certificate', output)
        self.assertEqual([path.exists() for path in copies], [False, False])
        self.assertDestroyed()
        self.assertFalse(legal_hold.is_held(self.ws.pk))
