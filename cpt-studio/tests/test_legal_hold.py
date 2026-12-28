"""A practice's legal hold (studio.legal_hold): while it stands nothing of the practice is deleted, and once it is
released what came due goes. Each test holds one practice and leaves another beside it with the same things due, so a
hold that stops everything, or nothing, fails too. Synthetic data only."""
import hashlib
import importlib.util
import io
import os
import tempfile
import uuid
from pathlib import Path
from unittest import mock

from django.core.management import CommandError, call_command
from django.db import OperationalError, connection, transaction
from django.test import SimpleTestCase, TestCase, override_settings

from dictation import models as dm
from dictation import sweeps, worker
from dictation.speech import fake
from studio import disposal, file_crypto, legal_hold, maintenance, models, storage
from tests import dictation_support as ds
from tests.support import coding as f
from tests.support import operator as ops
from tests.test_admin_console import PLAIN_STATIC, use_throttle
from tests.test_dictation_sweeps import DAY, NOW, SweepCase
from tests.test_disposal import PracticeCase, RepairCase, changed_rows, installer_idle, reason_file, snapshot

ROOT = Path(__file__).resolve().parents[1]
KEPT = 'Kept for now: your practice must keep all its records'


def hold(workspace, on=True):
    return models.LegalHold.objects.create(workspace_id=workspace.pk, on=on, by='Synthetic Operator',
                                           reason_sha256='0' * 64)


def another_can() -> dict:
    """What somebody else, on a connection of their own, could do at this moment: set a hold, delete something."""
    other = connection.copy()
    try:
        with other.cursor() as cursor:
            cursor.execute('SELECT pg_try_advisory_xact_lock_shared(%s)', [legal_hold.LOCK_KEY])
            delete = cursor.fetchone()[0]
            cursor.execute('SELECT pg_try_advisory_xact_lock(%s)', [legal_hold.LOCK_KEY])
            return {'delete': delete, 'set': cursor.fetchone()[0]}
    finally:
        other.close()


def no_hold_meanwhile(test, act, reads='is_held', times=1):
    """``act`` deletes: when it reads the hold (legal_hold.``reads``, ``times`` times), nobody can set one until its
    transaction ends, and everybody else can go on deleting."""
    seen, real = [], getattr(legal_hold, reads)

    def read(*args):
        seen.append(another_can())
        return real(*args)
    with transaction.atomic():
        test.assertEqual(another_can(), {'delete': True, 'set': True}, 'the control: nothing is being deleted')
        with mock.patch.object(legal_hold, reads, read):
            act()
        transaction.set_rollback(True)  # its locks end with it
    test.assertEqual(seen, [{'delete': True, 'set': False}] * times)


class MigrationTests(SimpleTestCase):
    def test_it_makes_one_new_table_and_the_installers_gate_reads_it_safe(self):
        spec = importlib.util.spec_from_file_location('install_legal_hold', ROOT / 'ops' / 'install.py')
        install = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(install)
        folder = ROOT / 'studio' / 'migrations'
        self.assertEqual(install.migration_verdict((folder / '0033_legal_hold.py').read_text(encoding='utf-8')),
                         {'safe': True, 'why': ['LegalHold: a new table no older revision reads']})
        self.assertEqual(sorted(path.stem for path in folder.glob('0*.py'))[-2:],
                         ['0033_legal_hold', '0034_workspace_time_zone'])  # tests/test_zones.py's


class CommandTests(TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder, self.ws = folder.name, ds.practice()

    def act(self, value, *, workspace=None, by='Ada Lovelace', text='Synthetic: letter of counsel, matter 9001.'):
        out = io.StringIO()
        call_command('legal_hold', '--workspace-id', str(workspace or self.ws.pk), '--hold', value, '--by', by,
                     '--reason-file', reason_file(self.folder, text), stdout=out)
        return out.getvalue()

    def test_the_latest_act_decides_and_each_is_recorded_without_its_reason(self):
        text, other = 'Synthetic: letter of counsel, matter 9001.', ds.practice()
        self.assertFalse(legal_hold.is_held(self.ws.pk))
        for value, held in (('on', True), ('off', False), ('on', True)):
            out = self.act(value, text=text)
            self.assertIn(f'{self.ws.pk}: {value}', out)
            self.assertEqual(legal_hold.is_held(self.ws.pk), held)
            self.assertEqual(legal_hold.practices(), {self.ws.pk} if held else set())
            self.assertFalse(legal_hold.is_held(other.pk))
        rows = list(models.LegalHold.objects.values_list('workspace_id', 'on', 'by', 'reason_sha256'))
        digest = hashlib.sha256(text.encode()).hexdigest()
        self.assertEqual(rows, [(self.ws.pk, on, 'Ada Lovelace', digest) for on in (True, False, True)])
        events = models.SecurityEvent.objects.filter(event='legal_hold.set')
        self.assertEqual({(event.workspace_id, event.actor_label) for event in events}, {(self.ws.pk, 'Ada Lovelace')})
        self.assertEqual(sorted(event.data['row'] for event in events),
                         list(models.LegalHold.objects.values_list('pk', flat=True)))
        self.assertNotIn('9001', out + repr([event.data for event in events]))

    def test_what_changes_nothing_or_names_no_one_is_refused(self):
        def refused(expect, *args, **kwargs):
            before = models.LegalHold.objects.count()
            with self.assertRaisesMessage(CommandError, expect):
                self.act(*args, **kwargs)
            self.assertEqual(models.LegalHold.objects.count(), before)
        refused('is not under a legal hold', 'off')
        refused('No practice has the id', 'on', workspace=uuid.uuid4())
        refused('must be a UUID', 'on', workspace='Gastroenterology')
        refused('role', 'on', by='operator')
        refused('empty', 'on', text='  \n')
        self.act('on')
        refused('is already under a legal hold', 'on')

    def test_it_waits_for_the_deletions_under_way(self):
        other = connection.copy()  # somebody else's deletion
        self.addCleanup(other.close)
        with other.cursor() as cursor:
            cursor.execute('SELECT pg_advisory_lock_shared(%s)', [legal_hold.LOCK_KEY])
        with connection.cursor() as cursor:
            cursor.execute("SET LOCAL lock_timeout = '200ms'")
        with self.assertRaises(OperationalError):
            self.act('on')
        self.assertFalse(models.LegalHold.objects.exists())
        with other.cursor() as cursor:
            cursor.execute('SELECT pg_advisory_unlock_shared(%s)', [legal_hold.LOCK_KEY])
        self.act('on')
        self.assertTrue(legal_hold.is_held(self.ws.pk))

    def test_a_closed_practice_can_be_held(self):
        models.Workspace.objects.filter(pk=self.ws.pk).update(closed_at=NOW)
        self.act('on')
        self.assertTrue(legal_hold.is_held(self.ws.pk))


class DictationTests(SweepCase):
    """The sweeps, Discard, the vendor's copies and the dates shown; ``self.ws`` is held, ``other`` is not."""

    def due(self, workspace):
        """One signed dictation whose recording is due, one unsigned dictation due, and an orphan file."""
        _, membership = ds.reviewer(workspace)
        signed = ds.dictation(membership, state=dm.Dictation.SIGNED, now=NOW - 31 * DAY, signed_at=NOW - 31 * DAY)
        unsigned = ds.dictation(membership, state=dm.Dictation.TRANSCRIBED, now=NOW - 31 * DAY)
        for dictation in (signed, unsigned):
            self.with_audio(dictation)
        orphan = self.folder(signed) / ('a' * 48 + '.pcm')
        orphan.write_bytes(b'synthetic')
        self.date_files(signed, NOW - 40 * DAY)
        return signed, unsigned, orphan

    def there(self, due):
        signed, unsigned, orphan = due
        return (len(self.files(signed)), dm.Dictation.objects.filter(pk=unsigned.pk).exists(),
                len(self.files(unsigned)), orphan.exists())

    def test_the_sweeps_keep_everything_of_a_held_practice_and_go_on_beside_it(self):
        other = ds.practice()
        held, free = self.due(self.ws), self.due(other)
        bare = [ds.practice(), ds.practice()]  # practices with no dictation left: their own folder goes too
        empty = [self.state / 'dictation' / str(workspace.pk) / str(uuid.uuid4()) for workspace in (self.ws, other)]
        empty += [self.state / 'dictation' / str(workspace.pk) for workspace in bare]
        for folder in empty:
            folder.mkdir()
        hold(self.ws)
        hold(bare[0])
        counts = self.sweep()
        self.assertEqual(self.there(held), (3, True, 2, True))
        self.assertEqual(self.there(free), (0, False, 0, False))
        self.assertEqual([folder.exists() for folder in empty], [True, False, True, False])
        self.assertEqual({name: counts[name] for name in ('audio_deleted', 'expired', 'skipped_legal_hold',
                                                          'skipped_locked', 'failed')},
                         {'audio_deleted': 1, 'expired': 1, 'skipped_legal_hold': 2, 'skipped_locked': 0, 'failed': 0})
        self.assertEqual(self.sweep_events()[-1].data['skipped_legal_hold'], 2)
        hold(self.ws, on=False)
        hold(bare[0], on=False)
        self.sweep()
        self.assertEqual(self.there(held), (0, False, 0, False))  # released: what came due goes
        self.assertFalse(empty[0].exists() or empty[2].exists())

    def test_what_a_held_practice_has_due_is_not_taken_up_at_every_pass(self):
        """However much came due under a long hold, no other practice's dictation waits for a look at each of it."""
        free = self.due(ds.practice())
        self.due(self.ws)
        hold(self.ws)
        taken = []
        for name in ('_delete_audio', '_expire'):
            real = getattr(sweeps, name)
            patched = mock.patch.object(sweeps, name, lambda pk, *args, real=real: (taken.append(pk), real(pk, *args))[1])
            patched.start()
            self.addCleanup(patched.stop)
        self.assertEqual(self.sweep()['skipped_legal_hold'], 2)
        self.assertEqual(taken, [free[0].pk, free[1].pk])

    def test_a_hold_set_since_the_pass_began_keeps_what_is_due_and_is_counted_as_one(self):
        held = self.due(self.ws)
        hold(self.ws)
        began, real = [set()], legal_hold.practices  # what the pass read when it began, then what is so
        with mock.patch.object(legal_hold, 'practices', lambda: began.pop() if began else real()):
            counts = self.sweep()
        self.assertEqual((counts['skipped_legal_hold'], counts['skipped_locked']), (2, 0))
        self.assertEqual(self.there(held), (3, True, 2, True))

    def test_no_hold_is_answered_while_something_is_being_deleted(self):
        signed, unsigned, _ = self.due(self.ws)
        mine, cut = ds.dictation(self.membership, state=dm.Dictation.TRANSCRIBED), NOW - 30 * DAY
        with self.captureOnCommitCallbacks() as after_a_commit:
            sweeps._unlink_after_commit(lambda *_: None, self.ws.pk, mine.pk)
        for name, act, reads in (
                ('a recording', lambda: sweeps._delete_audio(signed.pk, NOW, cut), 'is_held'),
                ('the files of what is gone', after_a_commit[0], 'is_held'),
                ('an unsigned dictation', lambda: sweeps._expire(unsigned.pk, cut, NOW), 'is_held'),
                ('what a doctor discards', lambda: sweeps.discard(mine, self.doctor), 'is_held'),
                ('dictation files no row names', lambda: sweeps.sweep_orphans(NOW), 'practices'),
                ('document files no row names', lambda: maintenance.remove_orphan_files([]), 'practices')):
            with self.subTest(deletes=name):
                no_hold_meanwhile(self, act, reads)

    def test_a_hold_answered_before_the_files_of_a_deletion_went_keeps_them(self):
        """The rows go with the commit, which gives the lock back, and their files after it."""
        signed, unsigned, _ = self.due(self.ws)
        mine, cut = ds.dictation(self.membership, state=dm.Dictation.TRANSCRIBED), NOW - 30 * DAY
        self.with_audio(mine)
        for name, act, dictation in (
                ('a recording', lambda: sweeps._delete_audio(signed.pk, NOW, cut), signed),
                ('an unsigned dictation', lambda: sweeps._expire(unsigned.pk, cut, NOW), unsigned),
                ('what a doctor discards', lambda: sweeps.discard(mine, self.doctor), mine)):
            with self.subTest(deletes=name):
                files = self.files(dictation)
                with self.captureOnCommitCallbacks() as after_the_commit:
                    act()
                hold(self.ws)
                for unlink in after_the_commit:
                    unlink()
                hold(self.ws, on=False)
                self.assertTrue(files)
                self.assertEqual(self.files(dictation), files)
                self.date_files(dictation, NOW - 40 * DAY)
        self.sweep()  # released: files no row names go
        self.assertEqual([self.files(dictation) for dictation in (signed, unsigned, mine)], [[], [], []])

    @override_settings(DICTATION='on')
    def test_a_doctor_cannot_discard_and_is_told_why_in_place_of_a_date(self):
        mine = ds.dictation(self.membership, state=dm.Dictation.TRANSCRIBED)
        deleted = ds.dictation(self.membership, state=dm.Dictation.SIGNED, signed_at=NOW)
        dm.Dictation.objects.filter(pk=deleted.pk).update(audio_deleted_at=NOW)
        client = ds.doctor_client(self.doctor)

        def shown():
            listed = client.get('/api/dictations').json()
            self.assertIs(listed['held'], legal_hold.is_held(self.ws.pk))
            rows = {row['id']: row['times']['deletion'] for row in listed['dictations']}
            for dictation in (mine, deleted):
                self.assertEqual(client.get(f'/api/dictations/{dictation.pk}').json()['times']['deletion'],
                                 rows[str(dictation.pk)])
            return rows[str(mine.pk)], rows[str(deleted.pk)]
        gone = shown()[1]
        self.assertIn('was deleted on', gone)
        hold(self.ws)
        self.assertEqual(shown(), (KEPT, gone))
        self.assertIs(client.get(f'/api/dictations/{mine.pk}').json()['held'], True)
        with override_settings(STORAGES=PLAIN_STATIC):
            self.assertIn('data-held="1"', client.get('/dictation/').content.decode())  # so the page offers no Discard
        answer = client.post(f'/api/dictations/{mine.pk}/discard')
        self.assertEqual((answer.status_code, answer.json()['error']),
                         (409, sweeps.DISCARD_REFUSALS[sweeps.LEGAL_HOLD]))
        self.assertTrue(dm.Dictation.objects.filter(pk=mine.pk).exists())
        hold(self.ws, on=False)
        self.assertNotEqual(shown()[0], KEPT)
        self.assertIs(client.get(f'/api/dictations/{mine.pk}').json()['held'], False)
        self.assertEqual(client.post(f'/api/dictations/{mine.pk}/discard').status_code, 200)

    @override_settings(DICTATION='on')
    def test_a_step_under_way_changes_nothing_of_it(self):
        client, said = ds.doctor_client(self.doctor), {'words': 'synthetic'}
        for purpose in (dm.DictationRun.TRANSCRIBE, dm.DictationRun.PICK_TYPE, dm.DictationRun.WRITE_NOTE):
            for state in sweeps.IN_FLIGHT:
                with self.subTest(purpose=purpose, state=state):
                    mine = ds.dictation(self.membership, state=dm.Dictation.WRITING)
                    run = ds.speech_run(mine, state=state)
                    dm.DictationRun.objects.filter(pk=run.pk).update(purpose=purpose, request_body=said)
                    hold(self.ws)
                    answer = client.post(f'/api/dictations/{mine.pk}/discard')
                    self.assertEqual((answer.status_code, answer.json()['error']),
                                     (409, sweeps.DISCARD_REFUSALS[sweeps.LEGAL_HOLD]))
                    self.assertEqual(list(mine.runs.values_list('state', 'request_body')), [(state, said)])
                    hold(self.ws, on=False)
                    self.assertEqual(client.post(f'/api/dictations/{mine.pk}/discard').status_code, 200)
                    self.assertFalse(dm.Dictation.objects.filter(pk=mine.pk).exists())

    @override_settings(DICTATION_VENDOR_DELETE='delete')
    def test_the_vendors_copy_of_a_held_practice_waits_too(self):
        other, sender = ds.practice(), fake.FakeTransport()
        for index, workspace in enumerate((self.ws, other)):
            dm.VendorCopyDeletion.objects.create(
                account=dm.DictationRun.ELEVENLABS, transcription_id=f'synthLEGAL0000000000{index}', no_id=False,
                workspace_id=workspace.pk, dictation_id=uuid.uuid4(), run_id=uuid.uuid4(),
                origin=dm.VendorCopyDeletion.SWEEP)
        hold(self.ws)
        self.assertEqual(worker.drain_vendor_copies(sender, limit=1)['done'], 1)  # it takes no place in the batch either
        done = dm.VendorCopyDeletionDone.objects.values_list('queue__workspace_id', flat=True)
        self.assertEqual(list(done), [other.pk])
        hold(self.ws, on=False)
        self.assertEqual(worker.drain_vendor_copies(sender)['done'], 1)

    @override_settings(DICTATION_VENDOR_DELETE='delete')
    def test_a_hold_set_between_two_requests_keeps_the_copies_not_yet_asked_for(self):
        for index in range(3):
            dm.VendorCopyDeletion.objects.create(
                account=dm.DictationRun.ELEVENLABS, transcription_id=f'synthLEGAL1000000000{index}', no_id=False,
                workspace_id=self.ws.pk, dictation_id=uuid.uuid4(), run_id=uuid.uuid4(),
                origin=dm.VendorCopyDeletion.SWEEP)
        sender = fake.FakeTransport()
        real = sender.delete
        sender.delete = lambda request: (hold(self.ws), real(request))[1]  # set while the first request is out
        self.assertEqual(worker.drain_vendor_copies(sender)['sent'], 1)
        self.assertEqual(dm.VendorCopyDeletionDone.objects.count(), 1)


class PracticeTests(PracticeCase, TestCase):
    def test_nothing_of_it_is_planned_or_destroyed_until_the_hold_is_released(self):
        self.seed()
        plan = self.close_and_plan()
        hold(self.ws)
        before = snapshot()
        for act in (lambda: self.execute(plan), lambda: self.plan('--workspace', self.ws.pk),
                    lambda: self.plan('--encounter', self.a_note.pk)):
            with self.assertRaisesMessage(CommandError, 'under a legal hold'):
                act()
        self.assertEqual(changed_rows(before, snapshot()), set())
        self.plan('--encounter', self.b_note.pk)  # the other practice is not held
        hold(self.ws, on=False)
        self.execute(plan)
        left = models.Encounter.objects.filter(destroyed_at__isnull=True)
        self.assertEqual((left.filter(workspace=self.ws).count(), left.filter(workspace=self.other_ws).count()), (0, 2))
        self.assertEqual(models.LegalHold.objects.count(), 2)  # the acts stay, as the audit rows do

    def test_no_hold_is_answered_while_a_practice_is_being_destroyed(self):
        self.seed()
        plan = self.close_and_plan()
        # read for its rows, and once more for the key of its sealed files, which goes last
        no_hold_meanwhile(self, lambda: self.execute(plan), times=1 + file_crypto.enabled())

    def plan(self, scope, pk):
        return self.command('--plan', scope, str(pk), '--by', 'Synthetic Operator', '--reason-file',
                            reason_file(self.scratch.name))

    @override_settings(STORAGES=PLAIN_STATIC)
    def test_its_files_no_row_names_are_kept_and_the_console_says_it_is_held(self):
        names = [storage.store_original(ws.pk, b'%PDF-1.7 a failed upload %%EOF', 'orphan.pdf')[0]
                 for ws in (self.ws, self.other_ws)]
        for name in names:
            os.utime(storage.stored_path(name), (1, 1))
        use_throttle(self)
        console = ops.admin_client(f.user('platform-operator'))
        page = f'/ops/workspaces/{self.ws.pk}'
        self.assertNotContains(console.get(page), 'Legal hold')
        hold(self.ws)
        self.assertContains(console.get(page), 'Legal hold')
        self.assertEqual(maintenance.sweep_orphan_files(delete=True)['deleted'], 1)
        self.assertEqual([storage.stored_path(name).exists() for name in names], [True, False])


class ReplayTests(RepairCase, TestCase):
    """After a restore from a backup older than two disposals, one practice of the two under a hold set again."""

    def test_the_held_practices_entry_waits_and_the_other_is_carried_out(self):
        self.seed()
        for enc in (self.a_note, self.b_note):
            self.assertIsNone(self.carry_out(self.plan_document(enc))[1])
        entries = [str(pk) for pk in models.DisposalEvent.objects.filter(stage='completed').order_by('created_at')
                   .values_list('pk', flat=True)]
        ledger = self.ledger_file()
        self.forget_the_ledger()
        for enc in (self.a_note, self.b_note):
            self.restore_document(enc, 'again')
        hold(self.ws)

        def destroyed():
            return [models.Encounter.objects.get(pk=enc.pk).destroyed_at is not None for enc in (self.a_note, self.b_note)]
        self.assertIn(f'Ledger entry {entries[0]}', dry := self.dispose_command('--replay-ledger', str(ledger))[0])
        self.assertEqual(dry.count(disposal.HELD), 1)
        self.assertEqual(destroyed(), [False, False])
        output, error = self.replay(ledger)
        self.assertEqual(destroyed(), [False, True])
        self.assertEqual(output.count(disposal.HELD), 1)
        self.assertIn(f'1 ledger entry ({entries[0]}) of a practice under a legal hold', error)
        hold(self.ws, on=False)
        self.assertIsNone(self.replay(ledger)[1])
        self.assertEqual(destroyed(), [True, True])

    def test_a_member_of_both_keeps_their_account_while_one_is_held(self):
        self.seed()
        for workspace in (self.ws, self.other_ws):
            self.assertIsNone(self.carry_out(self.close_and_plan(workspace))[1])
        ledger = self.ledger_file()
        self.forget_the_ledger()
        # as the backup had it: both closed, neither destroyed, their member with an account
        models.Membership.objects.filter(user=self.reviewer).update(active=True)
        self.reviewer.is_active = True
        self.reviewer.set_password('synthetic-pass-123!')
        self.reviewer.save(update_fields=['is_active', 'password'])
        hold(self.ws)

        def account():
            self.reviewer.refresh_from_db()
            return self.reviewer.is_active, self.reviewer.has_usable_password()
        self.replay(ledger)
        self.assertEqual(account(), (True, True))
        self.assertTrue(models.Membership.objects.get(user=self.reviewer, workspace=self.ws).active)
        hold(self.ws, on=False)
        self.assertIsNone(self.replay(ledger)[1])
        self.assertEqual(account(), (False, False))
