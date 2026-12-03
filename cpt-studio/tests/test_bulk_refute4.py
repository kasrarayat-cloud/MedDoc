"""The bulk upload's refutation 4 (the multi-lens workflow on 56b3c1a36, repair 3's head: 0 HIGH, 8 MEDIUM, 5 LOW
confirmed, 1 refuted), each server-side finding ported from its lens's reproduction (refute-4/dates, queue and money,
and the verifiers' own probes) into a test that fails on 56b3c1a36 and holds against repair 4. The page's findings
(R4-PAGE-1 to R4-PAGE-7) have their tests in tests/frontend/bulk.test.cjs; the server halves of the others are here.

The rule stays the owner's (D566, D567, D568): three Fable reads decide each date, and code keeps only plumbing and
small mechanical guards. What changed: a hold's release sends again the reads that hold refused (an operator's act asks
for them), a read sent with no outcome known waits for an operator's reconcile and then may be read again, the
switch-back's close stops a batch's queued rounds only for a worker that would starve them, and a batch's Stop reaches
every file it can still stop. Synthetic notes drawn with reportlab; the reads answered by tests.support.bulk.DateCoder;
nothing reaches the network."""
import uuid

from studio import bulk, dates, jobs, maintenance, models
from tests.support import bulk as b
from tests.test_bulk_flow import LABELLED, SEEN_ISO, SEEN_US, agreeing, seeing
from tests.test_bulk_refute1 import POST_OP
from tests.test_bulk_refute3 import ReadAgainCase, busy, refused_for

Job, Run = models.Job, models.ProviderRun
SURGERY = {'date': '2026-09-16', 'quote': 'Date of surgery: 09/16/2026', 'page': 1}  # read A erring with the label
VISIT_B = dict(date='2026-10-14', words='Date: 10/14/2026', event='the post-operative visit', this_encounter=True)


def quota():
    """The provider's account refusal for its spend limit (429 billing_error): a hold ('quota') is set."""
    return refused_for('quota', 429, 'billing_error')


class Died(BaseException):
    """A worker that stopped mid-send: the send's outcome is unknown (studio.jobs.mark_stale settles it so)."""


class DatesCase(ReadAgainCase):
    def row(self, enc):
        rows = self.client.get(f'/api/bulk?batch={enc.user_values["batch"]}').json()['documents']
        return next(row for row in rows if row['id'] == str(enc.pk))

    def release_and_tick(self):
        jobs.release_holds(user=self.reviewer, note='synthetic: the spend limit was raised')
        maintenance.bulk_sweep()  # the worker's next tick: read_held_again

    def settled_with(self, enc):
        enc = self.read(enc)
        read = enc.user_values.get(bulk.DATE_READ_KEY) or {}
        return enc.state, enc.user_values.get('service_date'), read.get('source'), read.get('reason')

    def died_in(self, enc, coder):
        """The worker stops while ``coder`` sends (a read answering Died); the restart's sweep and the tick follow."""
        self.use(coder)
        job = jobs.claim_next()
        with self.assertRaises(Died):
            jobs.run_job(job)
        jobs.mark_stale(startup=True)
        bulk.sweep()
        return self.read(enc)


# --- DATE4-1: a hold's release reads again what the hold refused ------------------------------------------------------

class HoldRefusedTests(DatesCase):
    """DATE4-1 (MEDIUM): the re-read a hold's release queues (HELD_KEY) sent nothing again - a read the hold refused was
    'sent_before', Read again was refused, and the document waited for a person for good, its referee never asked."""

    def test_a_referee_the_hold_refused_is_asked_once_the_hold_is_released(self):
        enc = self.uploaded(POST_OP, batch=uuid.uuid4())
        self.use(b.DateCoder(b.answered(SURGERY), view=b.seen(**VISIT_B), referee=quota()))
        self.run_dates()
        self.assertEqual(self.settled_with(enc)[3], 'hold')
        coder = self.use(b.DateCoder(b.answered(SURGERY), view=b.seen(**VISIT_B),
                                     referee=b.ruled('2026-10-14', 'Date: 10/14/2026')))
        self.release_and_tick()
        self.run_dates()
        self.assertEqual(coder.reads, ['c'], 'the referee the hold refused was not sent again (A and B are read as '
                                             'they stand)')
        self.assertEqual(self.settled_with(enc)[1:3], ('2026-10-14', bulk.REFEREE))

    def test_read_a_the_hold_refused_is_sent_again_and_the_date_settles(self):
        enc = self.uploaded(LABELLED, batch=uuid.uuid4())
        self.use(b.DateCoder(quota(), view=seeing()))  # the hold stops the stage: read B was never sent
        self.run_dates()
        coder = self.use(b.DateCoder(agreeing(), view=seeing()))
        self.release_and_tick()
        self.run_dates()
        self.assertEqual(coder.reads, ['a', 'b'], 'read A, refused by the hold, was not sent again')
        self.assertEqual(self.settled_with(enc)[1:3], (SEEN_ISO, bulk.AGREED))

    def test_a_busy_read_and_a_held_one_are_both_sent_again_once_the_hold_is_released(self):
        enc = self.uploaded(LABELLED, batch=uuid.uuid4())
        self.use(b.DateCoder(busy(), view=quota()))
        self.run_dates()
        coder = self.use(b.DateCoder(agreeing(), view=seeing()))
        self.release_and_tick()
        self.run_dates()
        self.assertEqual(sorted(coder.reads), ['a', 'b'])
        self.assertEqual(self.settled_with(enc)[1:3], (SEEN_ISO, bulk.AGREED),
                         'nothing was ever read, and after the release the document waited for a person for good')

    def test_a_release_before_the_cause_is_fixed_leaves_no_document_unread(self):
        docs = self.make_batch(3)
        sends = []

        def first_refused(request):
            sends.append(1)
            return quota() if len(sends) == 1 else agreeing()
        self.use(b.DateCoder(first_refused, view=seeing()))
        self.run_dates()
        self.use(b.DateCoder(quota(), view=quota(), referee=quota()))  # released too early: refused again
        self.release_and_tick()
        self.run_dates()
        self.assertTrue(jobs.standing_holds().exists())
        self.assertTrue(all(reason == 'hold' for _, reason in self.states(docs)), self.states(docs))
        self.use(b.DateCoder(agreeing(), view=seeing(), referee=b.ruled(SEEN_ISO, f'DOS: {SEEN_US}')))
        self.release_and_tick()
        self.run_dates()
        self.assertEqual([self.settled_with(doc)[1] for doc in docs], [SEEN_ISO] * 3,
                         f'a document never read waits for a person for good: {self.states(docs)}')

    def test_the_trigger_document_s_own_read_is_made_after_the_release(self):
        enc = self.make_batch(1)[0]
        self.use(b.DateCoder(quota(), view=seeing()))
        self.run_dates()
        coder = self.use(b.DateCoder(agreeing(), view=seeing(), referee=b.ruled(SEEN_ISO, f'DOS: {SEEN_US}')))
        self.release_and_tick()
        self.run_dates()
        self.assertIn('a', coder.reads, 'its date settled with its text never read (the referee alone)')
        self.assertEqual(self.settled_with(enc)[2], bulk.AGREED)


# --- DATE4-2: a read of unknown outcome waits for the reconcile, then may be read again -----------------------------------

class UnknownReadTests(DatesCase):
    """DATE4-2 (LOW): a read sent when the worker stopped (its outcome unknown) - Read again sent nothing, turned the
    reason into 'sent_before' (masking a busy read beside it), and after the operator's reconcile Read again was
    refused for good. A read of unknown outcome is never sent again before the reconcile (Q3-R1's rule, kept: the other
    reads are made around it), the row says so, and after the reconcile it may be read again."""

    def test_a_referee_of_unknown_outcome_is_asked_once_the_operator_has_checked_it(self):
        enc = self.uploaded(POST_OP, batch=uuid.uuid4())
        enc = self.died_in(enc, b.DateCoder(b.answered(SURGERY), view=b.seen(**VISIT_B), referee=Died()))
        row = self.row(enc)['date']
        self.assertTrue(row['again'], row)
        idle = self.use(b.DateCoder(b.answered(SURGERY), view=b.seen(**VISIT_B)))  # no referee: it is not sent
        self.assertEqual(self.confirm([{'id': str(enc.pk), 'read_again': True}]).json()['results'][0]['outcome'],
                         'reading')
        self.run_dates()
        self.assertEqual(idle.reads, [], 'a read of unknown outcome was sent again before the reconcile')
        row = self.row(enc)['date']
        self.assertEqual((row['reason'], row['again']), ('unknown', True),
                         f'Read again before the check closed the way for good: {row}')
        self.assertTrue(row['checking'], 'the row says the reading waits for an operator\'s check')
        referee = Run.objects.filter(encounter=enc, purpose=dates.DATE_REFEREE).get()
        jobs.reconcile(enc, referee, self.reviewer, 'synthetic: checked, never answered')
        self.assertEqual(self.row(enc)['date']['checking'], False)
        coder = self.use(b.DateCoder(b.answered(SURGERY), view=b.seen(**VISIT_B),
                                     referee=b.ruled('2026-10-14', 'Date: 10/14/2026')))
        later = self.confirm([{'id': str(enc.pk), 'read_again': True}]).json()['results'][0]
        self.assertEqual(later['outcome'], 'reading', f'the referee, reconciled, can never be asked again: {later}')
        self.run_dates()
        self.assertEqual(coder.reads, ['c'])
        self.assertEqual(self.settled_with(enc)[1:3], ('2026-10-14', bulk.REFEREE))

    def test_a_busy_read_beside_an_unknown_one_is_never_masked_and_both_are_read_after_the_check(self):
        enc = self.uploaded(LABELLED, batch=uuid.uuid4())
        enc = self.died_in(enc, b.DateCoder(Died(), view=seeing()))
        first = self.use(b.DateCoder(None, view=busy(529, 'overloaded_error')))  # A, of unknown outcome, is not sent
        self.assertEqual(self.confirm([{'id': str(enc.pk), 'read_again': True}]).json()['results'][0]['outcome'],
                         'reading')
        self.run_dates()
        self.assertEqual(first.reads, ['b'], 'read A, its outcome unknown, was sent again before the reconcile')
        row = self.row(enc)['date']
        self.assertEqual((row['reason'], row['again']), ('unknown', True),
                         f'the reason named a read never made and Read again was closed: {row}')
        self.assertTrue(row['checking'])
        reader = Run.objects.filter(encounter=enc, purpose=dates.DATE_READER).get()
        jobs.reconcile(enc, reader, self.reviewer, 'synthetic: checked, never answered')
        coder = self.use(b.DateCoder(agreeing(), view=seeing()))
        self.assertEqual(self.confirm([{'id': str(enc.pk), 'read_again': True}]).json()['results'][0]['outcome'],
                         'reading', 'after A\'s reconcile, Read again is refused for good')
        self.run_dates()
        self.assertEqual(coder.reads, ['a', 'b'])
        self.assertEqual(self.settled_with(enc)[1:3], (SEEN_ISO, bulk.AGREED))
