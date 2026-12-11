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

Job, Round = models.Job, models.CodingRound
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


class BatchWorkLastTests(TestCase):
    """REFUTE-2's Q1 (a colleague's single upload claimed after ~95 minutes behind its own practice's confirmed batch of
    200): within one practice, a single upload's job - and any round a person asks for - is claimed before the
    practice's batch work (its date reads, its documents' first rounds), which keeps its own order, the oldest first;
    between practices the fewest-running rule still comes first (jobs._bulk_work, the claim's second key)."""

    def setUp(self):
        super().setUp()
        self.start = timezone.now() - timedelta(hours=1)
        self.ws = f.workspace('Practice A')
        self.user = f.member(self.ws)
        self.batch_doc = self.document(batch=True)
        self.single_doc = self.document(batch=False)

    def document(self, *, batch, ws=None):
        enc = f.encounter(ws or self.ws, self.user)
        if batch:
            enc.user_values = {'insurance': 'unknown', 'batch': str(uuid.uuid4())}  # jobs.BATCH_KEY
            enc.save(update_fields=['user_values'])
        f.paste(enc, self.user)
        return enc

    def job(self, enc, kind, offset):
        job = jobs.enqueue(kind, encounter=enc, revision=enc.current_revision, key=f'{kind}:{uuid.uuid4()}')
        Job.objects.filter(pk=job.pk).update(created_at=self.start + timedelta(seconds=offset))
        return job.pk

    def test_a_single_upload_is_claimed_before_its_practice_s_batch_work_which_keeps_its_order(self):
        batch = [self.job(self.batch_doc, jobs.DATE, 0), self.job(self.batch_doc, jobs.CODE, 1),
                 self.job(self.batch_doc, jobs.DATE, 2)]
        single = self.job(self.single_doc, jobs.CODE, 100)
        self.assertEqual([jobs.claim_next().pk for _ in range(4)], [single] + batch)

    def test_a_later_round_of_a_batch_s_document_is_a_person_s_request(self):
        date_job = self.job(self.batch_doc, jobs.DATE, 0)
        answered = self.document(batch=True)
        Round.objects.create(encounter=answered, revision=answered.current_revision, number=2, trigger=Round.ANSWERS,
                             context={})
        later = self.job(answered, jobs.CODE, 100)
        self.assertEqual([jobs.claim_next().pk for _ in range(2)], [later, date_job])

    def test_what_a_person_asks_from_a_document_s_card_is_a_person_s_request(self):
        """The lead's D652 (2) (REFUTE-11's R11-PAGE-1): the round 1 a person's date started from a batch document's own
        "Needs your date" card, and the reads they asked for again there, are that document's own work - claimed before
        the practice's batch work, as a later round or a Resume is."""
        date_job = self.job(self.batch_doc, jobs.DATE, 0)
        coded, again = self.document(batch=True), self.document(batch=True)
        for enc, act in ((coded, 'date'), (again, 'again')):
            models.Encounter.objects.filter(pk=enc.pk).update(user_values={
                **enc.user_values, 'card': {'act': act, 'by': str(self.user.pk), 'at': '2026-12-08T00:00:00+00:00'}})
        Round.objects.create(encounter=coded, revision=coded.current_revision, number=1, trigger=Round.UPLOAD, context={})
        started, read = self.job(coded, jobs.CODE, 100), self.job(again, jobs.DATE, 200)
        self.assertEqual([jobs.claim_next().pk for _ in range(3)], [started, read, date_job])

    def test_a_resume_of_a_batch_document_s_first_round_is_a_person_s_request(self):
        """My own attack on repair 2 (AT-1): a member's Resume of a batch document's round 1 (its round stopped or
        expired) is that member's request, never batch work waiting behind the practice's batch."""
        date_job = self.job(self.batch_doc, jobs.DATE, 0)
        stopped = self.document(batch=True)
        round_ = Round.objects.create(encounter=stopped, revision=stopped.current_revision, number=1,
                                      trigger=Round.UPLOAD, context={})
        resumed = jobs.enqueue(jobs.CODE, encounter=stopped, revision=stopped.current_revision,
                               key=f'{jobs.CODE}:{round_.pk}:resume:{uuid.uuid4()}')
        Job.objects.filter(pk=resumed.pk).update(created_at=self.start + timedelta(seconds=100))
        self.assertEqual([jobs.claim_next().pk for _ in range(2)], [resumed.pk, date_job])

    def test_between_practices_the_fewest_running_still_comes_first(self):
        other_ws = f.workspace('Practice B')
        other = self.document(batch=True, ws=other_ws)
        self.job(self.single_doc, jobs.CODE, 0)
        first = jobs.claim_next()  # practice A's single upload: A has one running now
        b_batch = self.job(other, jobs.CODE, 50)
        a_single = self.job(self.document(batch=False), jobs.CODE, 10)
        self.assertEqual((first.encounter_id, jobs.claim_next().pk, jobs.claim_next().pk),
                         (self.single_doc.pk, b_batch, a_single))
        self.assertEqual(jobs.BATCH_KEY, 'batch')
        from studio import bulk
        self.assertEqual(bulk.BATCH_KEY, jobs.BATCH_KEY)
