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

sys.path.insert(0, str(Path(__file__).resolve().parent))
import install  # noqa: E402
from test_install import guard_host, release_host  # noqa: E402
from test_install_harness2 import DatabaseTest, run_in_image  # noqa: E402

BATCH = '0b7f3a52-9c1e-4d2a-8f61-2a9e5d0c4b17'  # a synthetic batch's id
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


if __name__ == '__main__':
    unittest.main()
