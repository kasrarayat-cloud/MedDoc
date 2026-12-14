"""The bulk upload's records an earlier revision would act on wrongly (REFUTE-9's R9S-3, the lead's D637), declared to the
installer's switch-back hazards (UNDO_HAZARDS): a batch's document with no coding round - its date being read or waiting
for a person's date ('bulk_date'), or left out by a person ('bulk_left_out'). A revision before the bulk upload reads
each as an earlier review and offers Review again (release 4's studio.decisions.retry_offered: no round, a revision to
code), which codes it with no date read and charges a file a person chose not to code. So the close's answer and
UNDO_HAZARDS_READ name them, a switch-back keeps them whatever the revision it returns to reads (D51) and refuses while
one stands, and rollback-app reads them everywhere, as both refuse on a coding run whose outcome is unknown.

Run as test_install_fable_scripts runs (`manage shell -c`'s way, on a disposable PostgreSQL with this tree's code:
skipped, never passed, without one); synthetic data only.

Run from cpt-studio/:  python3 -B -m unittest discover -s ops -p 'test_install_bulk_hazards.py' -v
"""
import datetime as dt
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import install  # noqa: E402
from test_install import guard_host, release_host  # noqa: E402
from test_install_harness2 import DatabaseTest, run_in_image  # noqa: E402

BATCH = '0b7f3a52-9c1e-4d2a-8f61-2a9e5d0c4b17'  # a synthetic batch's id
OLDER = 'sha256:' + 'd' * 64  # an earlier pair's image (synthetic)
# every reason the revision a switch-back returns to can read as this revision wrote it (target_reads: D51)
TARGET_READS = frozenset({'participant', 'second_review', 'second_review_refused', 'second_review_unread',
                          'member_answer', 'modifier'})


def setUpModule():
    guard_host()  # no test here reaches Docker, sudo, nginx or a live port (test_install)


def tearDownModule():
    try:
        harness2 = sys.modules.get('test_install_harness2')
        if harness2 is not None and 'connection' in harness2._DATABASE:  # this module's database tests made it
            connection = harness2._DATABASE.pop('connection')
            connection.creation.destroy_test_db(harness2._DATABASE.pop('old_name'), verbosity=0)
    finally:
        release_host()


class BulkHazardTests(DatabaseTest):
    def bulk(self, tag, state, *, coded=False, destroyed=False, batch=BATCH):
        """A batch's document (user_values names its batch) in the stored ``state``; with a coding round of its own when
        ``coded``; its PHI destroyed when ``destroyed``."""
        from django.utils import timezone
        from studio import models
        encounter = self.encounter(tag)
        values = {'insurance': 'medicare', **({'batch': batch} if batch else {})}
        models.Encounter.objects.filter(pk=encounter.pk).update(
            state=state, user_values=values, destroyed_at=timezone.now() if destroyed else None)
        if coded:
            models.CodingRound.objects.create(
                encounter=encounter, revision=encounter.current_revision, number=1, trigger='upload',
                context={'service_date': '2026-11-20', 'insurance': 'medicare', 'answers': []}, state='done', codes=[])
        return str(encounter.pk)

    def test_each_batch_document_with_no_round_is_named_and_nothing_else(self):
        reading = self.bulk('reading', 'reading_date')
        waiting = self.bulk('waiting', 'needs_date')
        left = self.bulk('left', 'left_out')
        self.bulk('coded', 'reviewed', coded=True)  # its round is its record, as an earlier revision reads it
        self.bulk('one-file', 'processing', batch=None)  # a one-file upload: no batch
        self.bulk('destroyed', 'left_out', destroyed=True)  # its PHI destroyed: nothing left to code
        self.assertEqual(run_in_image(install.UNDO_HAZARDS_READ, {}), {'hazards': {
            reading: ['bulk_date'], waiting: ['bulk_date'], left: ['bulk_left_out']}})

    def test_the_close_names_them_after_closing_the_date_stage_the_earlier_worker_cannot_run(self):
        from django.utils import timezone
        from studio import models
        reading = self.bulk('reading', 'reading_date')
        left = self.bulk('left', 'left_out')
        encounter = models.Encounter.objects.get(pk=reading)
        job = models.Job.objects.create(
            encounter=encounter, revision=encounter.current_revision, kind='date', state='queued',
            idempotency_key=f'date:{reading}', deadline_at=timezone.now() + dt.timedelta(minutes=30))
        closed = run_in_image(install.CLOSE_STAGES, {
            'since': timezone.now().isoformat(), 'note': 'Closed by the installer: synthetic undo.',
            'code_note': 'Stopped by the installer: synthetic undo.', 'failed_note': 'Failed: synthetic undo.',
            'kinds': ['code']})  # release 4's worker runs no date stage
        self.assertEqual(models.Job.objects.get(pk=job.pk).state, 'failed')
        self.assertEqual(closed['hazards'], {reading: ['bulk_date'], left: ['bulk_left_out']})


class SwitchBackTests(unittest.TestCase):
    def test_no_revision_it_returns_to_reads_them_so_a_switch_back_keeps_and_refuses_on_them(self):
        hazards = {'e1': ['bulk_date'], 'e2': ['bulk_left_out'], 'e3': ['bulk_date', 'unknown']}
        kept = install.switch_back_hazards(hazards, TARGET_READS, {'e1', 'e2', 'e3'})
        self.assertEqual(kept, hazards)
        shown, acting = install.hazards_by_kind(kept)
        self.assertEqual((shown, acting), ({}, hazards))  # what an earlier worker acts on: the old pair is held for them
        self.assertIn('bulk_left_out 1', install.hazard_summary(kept))

    def test_a_document_untouched_since_the_pair_is_the_pairs_own(self):
        # D51's touched filter: one with no record made since this revision's pair holds what that pair left there
        self.assertEqual(install.switch_back_hazards({'e1': ['bulk_date']}, TARGET_READS, set()), {})


# --- REFUTE-10's R10S-1 (the lead's D643): a bulk hazard holds only a switch-back or an undo whose TARGET has no bulk
# upload - the target's stage kinds read from its image, never assumed. Each test below fails on 89699c9ab. -----------------

BULK_KINDS = ['code', 'date']  # this design's worker (studio.jobs.STAGES): a revision that has the bulk upload
NO_BULK_KINDS = ['code']        # release 4's and 4.1's worker: the Fable coding build, no date stage


class CloseReadsTheTargetTests(DatabaseTest):
    def bulk(self, tag, state):
        from studio import models
        encounter = self.encounter(tag)
        models.Encounter.objects.filter(pk=encounter.pk).update(state=state,
                                                                user_values={'insurance': 'medicare', 'batch': BATCH})
        return str(encounter.pk)

    def close(self, kinds):
        from django.utils import timezone
        return run_in_image(install.CLOSE_STAGES, {
            'since': timezone.now().isoformat(), 'note': 'Closed by the installer: synthetic undo.',
            'code_note': 'Stopped by the installer: synthetic undo.', 'failed_note': 'Failed: synthetic undo.',
            'kinds': kinds})

    def test_r10s_1_a_next_worker_that_has_the_bulk_upload_is_held_by_no_bulk_hazard(self):
        left = self.bulk('left', 'left_out')
        waiting = self.bulk('waiting', 'needs_date')
        self.assertEqual(self.close(BULK_KINDS)['hazards'], {}, 'a pair with the bulk upload held for its own states')
        self.assertEqual(self.close(NO_BULK_KINDS)['hazards'], {left: ['bulk_left_out'], waiting: ['bulk_date']})
        self.assertEqual(self.close([])['hazards'], {left: ['bulk_left_out'], waiting: ['bulk_date']},
                         'kinds not read: the fewest assumed, which have no date stage')


class SwitchBackReadsTheTargetTests(unittest.TestCase):
    def test_r10s_1_a_switch_back_to_a_revision_with_the_bulk_upload_keeps_no_bulk_reason(self):
        with mock.patch.object(install, 'app_script', return_value={'reads': []}):
            reads = install.target_reads(OLDER, b'', BULK_KINDS)
            none = install.target_reads(OLDER, b'', NO_BULK_KINDS)
        hazards = {'e1': ['bulk_date'], 'e2': ['bulk_left_out', 'unknown']}
        self.assertEqual(install.switch_back_hazards(hazards, reads, {'e1', 'e2'}), {'e2': ['unknown']})
        self.assertEqual(install.switch_back_hazards(hazards, none, {'e1', 'e2'}), hazards)


class UndoReadsTheTargetTests(DatabaseTest):
    """An app phase that fails after its switch began, whose undo puts the previous pair back: the REAL phase_app in
    test_install_bluegreen's world, its undo's close and put-back and the next worker's kinds read the REAL in-image
    scripts on the disposable database."""

    def setUp(self):
        super().setUp()
        import os
        import tempfile
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        os.chmod(holder.name, 0o700)
        self.tmp = Path(holder.name)

    def world(self, old_kinds):
        import test_install_bluegreen as bg
        real_close, real_put_back = install.close_undone_stages, install.put_back_states

        class World(bg.BlueGreenWorld):
            def close(self, image_id, env_bytes, since, revision, reason, kinds):
                self.act('close', image_id, tuple(kinds))
                self.closes.append({'image': image_id, 'kinds': list(kinds)})
                return self.done(real_close(image_id, env_bytes, since, revision, reason, kinds))

            def put_back(self, closed, older_image, image_id, env_bytes):
                self.act('put_back', older_image)
                return self.done(real_put_back(closed, older_image, image_id, env_bytes))

            def app_script(self, image_id, env_bytes, body, params, **kwargs):
                if body in (install.CLOSE_STAGES, install.PUT_BACK_STATES):
                    return run_in_image(body, params)
                return super().app_script(image_id, env_bytes, body, params, **kwargs)
        world = World(self.tmp)
        world.stage_kinds[bg.OLD_IMAGE] = old_kinds  # the pair the undo puts back: its worker's kinds, read
        return world, bg

    def left_out(self):
        from studio import models
        encounter = self.encounter('left')
        models.Encounter.objects.filter(pk=encounter.pk).update(state='left_out',
                                                                user_values={'insurance': 'medicare', 'batch': BATCH})

    def fail_at_s3(self, old_kinds):
        world, bg = self.world(old_kinds)
        self.left_out()
        world.fail[('https', world.idle)] = install.InstallError('synthetic: the site did not serve it')
        details, error = bg.run_app(world)
        self.assertIsInstance(error, install.InstallError)
        return world, bg, str(error)

    def test_r10s_1_an_undo_to_a_pair_with_the_bulk_upload_starts_its_worker(self):
        world, bg, message = self.fail_at_s3(BULK_KINDS)
        self.assertEqual(world.names()[bg.WORKER][2], True, f'the restored worker is held: {message}')
        self.assertNotIn('It is held', message)

    def test_an_undo_to_a_pair_without_it_still_holds_its_worker(self):
        world, bg, message = self.fail_at_s3(NO_BULK_KINDS)
        self.assertEqual(world.names()[bg.WORKER][2], False)
        self.assertIn('bulk_left_out 1', message)


class RollbackReadsTheParkedPairTests(DatabaseTest):
    """rollback-app's standard arm over this revision's stopped pair: the parked pair is the one that runs next."""

    def setUp(self):
        super().setUp()
        import os
        import tempfile
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        os.chmod(holder.name, 0o700)
        self.tmp = Path(holder.name)

    def rollback(self, parked_kinds):
        from types import SimpleNamespace
        from studio import models
        encounter = self.encounter('left')
        models.Encounter.objects.filter(pk=encounter.pk).update(state='left_out',
                                                                user_values={'insurance': 'medicare', 'batch': BATCH})
        this, parked = 'sha256:' + 'c' * 64, 'sha256:' + 'd' * 64
        revision = 'a' * 40

        def container(role, cid, image, running):
            return {'Id': cid, 'Image': image, 'Created': '2026-11-01T12:00:00.000000Z', 'State': {'Running': running},
                    'Config': {'Labels': {install.LABEL: '1', install.ROLE_LABEL: role, install.REVISION_LABEL: revision}}}
        web, worker = install.SERVICES['web'], install.SERVICES['worker']
        live = {web: container('web', 'new-web', this, False), worker: container('worker', 'new-worker', this, False),
                web + '-previous': container('web', 'old-web', parked, False),
                worker + '-previous': container('worker', 'old-worker', parked, False)}

        def script(image_id, env_bytes, body, params, **kwargs):
            if body == install.UNRUNNABLE_STAGES:  # the parked pair's own kinds
                return {'known': parked_kinds, 'icd10_rounds': True, 'stuck': 0, 'kinds': []}
            if body == install.UNDO_HAZARDS_READ:
                return run_in_image(body, params)
            raise AssertionError('past the hazards read: this test measures the refusal alone')
        with mock.patch.multiple(install, inspect=mock.Mock(side_effect=lambda kind, name: live.get(name)),
                                 docker=mock.Mock(side_effect=AssertionError('nothing is stopped in this test')),
                                 read_protected_env=mock.Mock(return_value=b''), require_db=mock.Mock(),
                                 app_script=script):
            try:
                install.phase_rollback_app(install.Context(SimpleNamespace(phase='rollback-app', revision=revision), self.tmp))
            except install.InstallError as error:
                return str(error)
            except AssertionError as passed:  # it went past the hazards read
                return f'past: {passed}'
        return 'done'

    def test_r10s_1_rollback_app_to_a_parked_pair_with_the_bulk_upload_is_not_refused_for_its_states(self):
        said = self.rollback(BULK_KINDS)
        self.assertNotIn('bulk_left_out', said, said)

    def test_rollback_app_to_a_parked_pair_without_it_is_refused(self):
        said = self.rollback(NO_BULK_KINDS)
        self.assertIn('bulk_left_out 1', said)
        self.assertIn('Clear them on this revision', said)


if __name__ == '__main__':
    unittest.main()
