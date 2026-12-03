"""The bulk upload's queue rule (studio.jobs.claim_next): one practice's batch of a hundred never keeps another
practice's documents waiting behind it. Release 4's claim took the oldest queued job of any practice (FIFO), so a
document uploaded one moment after a batch of 100 was claimed 101st - with live's measured throughput (120 documents in
56 minutes on 4 threads, the acc2 run of 2026-12-02: about 1.9 thread-minutes a document) about 47 minutes behind the
batch, and later than the queue's 120-minute deadline once two such batches meet. The claim now takes the oldest job of
the practice with the fewest jobs running; within one practice the order is still the oldest first. Synthetic rows only;
nothing runs a stage here."""
import uuid
from datetime import timedelta

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from studio import jobs, models
from tests.support import coding as f

Job = models.Job
BATCH = 100


class FairClaimTests(TestCase):
    def setUp(self):
        super().setUp()
        self.start = timezone.now() - timedelta(hours=1)
        self.practices = {}
        for name in ('Practice A', 'Practice B', 'Practice C'):
            ws = f.workspace(name)
            user = f.member(ws)
            enc = f.encounter(ws, user)
            f.paste(enc, user)
            self.practices[name] = enc

    def queue(self, name, count, offset):
        """``count`` code jobs of practice ``name``, made ``offset`` seconds and on after the start, one a second."""
        enc = self.practices[name]
        made = []
        for index in range(count):
            job = jobs.enqueue(jobs.CODE, encounter=enc, revision=enc.current_revision, key=f'code:{uuid.uuid4()}')
            Job.objects.filter(pk=job.pk).update(created_at=self.start + timedelta(seconds=offset + index))
            made.append(job.pk)
        return made

    def claims(self, count):
        """The practices of the next ``count`` claims, in order (each claimed job stays running, as a thread holds it)."""
        out = []
        for _ in range(count):
            job = jobs.claim_next()
            out.append(next(name for name, enc in self.practices.items() if enc.pk == job.encounter_id))
        return out

    def test_a_document_after_a_batch_of_a_hundred_is_claimed_second_not_after_the_batch(self):
        self.queue('Practice A', BATCH, 0)
        late = self.queue('Practice B', 1, BATCH)[0]
        order = self.claims(4)  # four threads (CONCURRENT_DOCUMENTS' default) take their first jobs
        self.assertEqual(order, ['Practice A', 'Practice B', 'Practice A', 'Practice A'])
        self.assertEqual(Job.objects.get(pk=late).state, Job.RUNNING)

    def test_measured_the_late_document_s_wait_on_four_threads(self):
        """The measurement itself: a worker of four threads (CONCURRENT_DOCUMENTS' default) at work on the batch - four
        jobs running, and each time one ends the freed thread claims the next - and the number of documents that end
        before the late document is claimed. Release 4's FIFO claim: 97 (all but the last three of the batch: about
        24 document-times on four threads, some 45 minutes at live's pace); this claim: 0 - it starts in the first wave.
        (One thread alone would claim it after the batch whatever the rule: the rule needs a practice's job running.)"""
        self.queue('Practice A', BATCH, 0)
        late = self.queue('Practice B', 1, BATCH)[0]
        running, ended = [], 0
        for _ in range(4):
            running.append(jobs.claim_next().pk)
        while late not in running:
            done = running.pop(0)  # the oldest running job ends; its thread claims the next
            Job.objects.filter(pk=done).update(state=Job.SUCCEEDED, finished_at=timezone.now())
            ended += 1
            running.append(jobs.claim_next().pk)
        self.assertEqual(ended, 0)  # release 4's FIFO claim: 97

    def test_two_batches_and_a_single_document_share_the_threads(self):
        self.queue('Practice A', 50, 0)
        self.queue('Practice C', 50, 50)
        self.queue('Practice B', 1, 100)
        order = self.claims(6)
        self.assertEqual(order[:3], ['Practice A', 'Practice C', 'Practice B'])
        self.assertEqual(sorted(order[3:]), ['Practice A', 'Practice A', 'Practice C'])

    def test_within_one_practice_the_oldest_comes_first(self):
        made = self.queue('Practice A', 5, 0)
        claimed = [jobs.claim_next().pk for _ in range(5)]
        self.assertEqual(claimed, made)

    def test_the_claim_locks_the_job_s_own_row_only(self):
        self.queue('Practice A', 2, 0)
        with CaptureQueriesContext(connection) as queries:
            jobs.claim_next()
        locking = [query['sql'] for query in queries.captured_queries if 'FOR UPDATE' in query['sql']]
        self.assertEqual(len(locking), 1)
        self.assertIn('FOR UPDATE OF "studio_job" SKIP LOCKED', locking[0])

    def test_a_date_job_and_a_code_job_are_claimed_by_the_same_rule(self):
        enc = self.practices['Practice B']
        date_job = jobs.enqueue(jobs.DATE, encounter=enc, revision=enc.current_revision, key=f'date:{enc.pk}')
        self.queue('Practice A', 3, 0)
        Job.objects.filter(pk=date_job.pk).update(created_at=self.start + timedelta(seconds=10))
        self.assertEqual(self.claims(2), ['Practice A', 'Practice B'])
        self.assertIn(jobs.DATE, jobs.STAGES)
