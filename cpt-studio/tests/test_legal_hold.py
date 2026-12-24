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

from django.core.management import CommandError, call_command
from django.test import SimpleTestCase, TestCase, override_settings

from dictation import models as dm
from dictation import sweeps, worker
from dictation.speech import fake
from studio import disposal, legal_hold, maintenance, models, storage
from tests import dictation_support as ds
from tests.support import coding as f
from tests.support import operator as ops
from tests.test_admin_console import PLAIN_STATIC, use_throttle
from tests.test_dictation_sweeps import DAY, NOW, SweepCase
from tests.test_disposal import PracticeCase, changed_rows, installer_idle, reason_file, snapshot

ROOT = Path(__file__).resolve().parents[1]
KEPT = 'Kept for now: your practice must keep all its records'


def hold(workspace, on=True):
    return models.LegalHold.objects.create(workspace_id=workspace.pk, on=on, by='Synthetic Operator',
                                           reason_sha256='0' * 64)


class MigrationTests(SimpleTestCase):
    def test_it_makes_one_new_table_and_the_installers_gate_reads_it_safe(self):
        spec = importlib.util.spec_from_file_location('install_legal_hold', ROOT / 'ops' / 'install.py')
        install = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(install)
        folder = ROOT / 'studio' / 'migrations'
        self.assertEqual(install.migration_verdict((folder / '0033_legal_hold.py').read_text(encoding='utf-8')),
                         {'safe': True, 'why': ['LegalHold: a new table no older revision reads']})
        self.assertEqual(sorted(path.stem for path in folder.glob('0*.py'))[-1], '0033_legal_hold')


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
        hold(self.ws)
        counts = self.sweep()
        self.assertEqual(self.there(held), (3, True, 2, True))
        self.assertEqual(self.there(free), (0, False, 0, False))
        self.assertEqual({name: counts[name] for name in ('audio_deleted', 'expired', 'skipped_legal_hold',
                                                          'skipped_locked', 'failed')},
                         {'audio_deleted': 1, 'expired': 1, 'skipped_legal_hold': 2, 'skipped_locked': 0, 'failed': 0})
        self.assertEqual(self.sweep_events()[-1].data['skipped_legal_hold'], 2)
        hold(self.ws, on=False)
        self.sweep()
        self.assertEqual(self.there(held), (0, False, 0, False))  # released: what came due goes

    @override_settings(DICTATION='on')
    def test_a_doctor_cannot_discard_and_is_told_why_in_place_of_a_date(self):
        mine = ds.dictation(self.membership, state=dm.Dictation.TRANSCRIBED)
        deleted = ds.dictation(self.membership, state=dm.Dictation.SIGNED, signed_at=NOW)
        dm.Dictation.objects.filter(pk=deleted.pk).update(audio_deleted_at=NOW)
        client = ds.doctor_client(self.doctor)

        def shown():
            rows = {row['id']: row['times']['deletion'] for row in client.get('/api/dictations').json()['dictations']}
            for dictation in (mine, deleted):
                self.assertEqual(client.get(f'/api/dictations/{dictation.pk}').json()['times']['deletion'],
                                 rows[str(dictation.pk)])
            return rows[str(mine.pk)], rows[str(deleted.pk)]
        gone = shown()[1]
        self.assertIn('was deleted on', gone)
        hold(self.ws)
        self.assertEqual(shown(), (KEPT, gone))
        answer = client.post(f'/api/dictations/{mine.pk}/discard')
        self.assertEqual((answer.status_code, answer.json()['error']),
                         (409, sweeps.DISCARD_REFUSALS[sweeps.LEGAL_HOLD]))
        self.assertTrue(dm.Dictation.objects.filter(pk=mine.pk).exists())
        hold(self.ws, on=False)
        self.assertNotEqual(shown()[0], KEPT)
        self.assertEqual(client.post(f'/api/dictations/{mine.pk}/discard').status_code, 200)

    @override_settings(DICTATION_VENDOR_DELETE='delete')
    def test_the_vendors_copy_of_a_held_practice_waits_too(self):
        other, sender = ds.practice(), fake.FakeTransport()
        for index, workspace in enumerate((self.ws, other)):
            dm.VendorCopyDeletion.objects.create(
                account=dm.DictationRun.ELEVENLABS, transcription_id=f'synthLEGAL0000000000{index}', no_id=False,
                workspace_id=workspace.pk, dictation_id=uuid.uuid4(), run_id=uuid.uuid4(),
                origin=dm.VendorCopyDeletion.SWEEP)
        hold(self.ws)
        self.assertEqual(worker.drain_vendor_copies(sender)['done'], 1)
        done = dm.VendorCopyDeletionDone.objects.values_list('queue__workspace_id', flat=True)
        self.assertEqual(list(done), [other.pk])
        hold(self.ws, on=False)
        self.assertEqual(worker.drain_vendor_copies(sender)['done'], 1)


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
