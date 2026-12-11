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


    def test_the_release_never_sends_again_a_read_the_api_answered(self):
        """Truth rule 2 kept on the release's own re-read: a read the API answered - declined, and paid - is read as it
        stands; only the read the hold refused, unanswered, is sent again (a person's Read again may send both)."""
        from studio.fable import client as fable_client
        enc = self.uploaded(LABELLED, batch=uuid.uuid4())
        declined = fable_client.message_outcome(b.answer_message({'date': None}, stop='refusal'), sent=True)
        self.use(b.DateCoder(declined, view=quota()))
        self.run_dates()
        self.assertEqual(self.settled_with(enc)[3], 'hold')
        coder = self.use(b.DateCoder(agreeing(), view=seeing(), referee=b.ruled(SEEN_ISO, f'DOS: {SEEN_US}')))
        self.release_and_tick()
        self.run_dates()
        self.assertNotIn('a', coder.reads, 'the release sent again a read the API had answered (and billed)')
        self.assertIn('b', coder.reads)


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


# --- R4-QUEUE-1: a same-revision undo stops no batch round its own worker codes ------------------------------------------

from datetime import timedelta  # noqa: E402

from tests.test_bulk_refute3 import ListCase, QueueCase  # noqa: E402

Round, Encounter = models.CodingRound, models.Encounter


class SameRevisionUndoTests(QueueCase):
    """R4-QUEUE-1 (MEDIUM): the switch-back close's Q3-SB1 rule closed every practice's queued batch rounds whenever the
    next worker codes - also when that worker is this revision's own (a same-revision act undone: D581's billing-on, a
    provider-mode switch, an access check run again), whose fair claim codes them: 3 of 3 closed, each to be resumed by
    hand, and a resumed round given a single upload's two hours (70 of 200 expired again in the lens's simulation)."""

    def queued_rounds(self, count):
        batch = str(uuid.uuid4())
        made = []
        for index in range(count):
            enc = self.bulk_doc('A', batch, index)
            job = self.job_of(enc, jobs.DATE)
            bulk.settle(Encounter.objects.select_related('workspace').get(pk=enc.pk), '2026-10-14',
                        {'source': 'agreed', 'reads': ['a', 'b']}, by=job.requested_by, job=job)
            moment = self.t0 + timedelta(seconds=index)
            Job.objects.filter(encounter=enc, kind=jobs.CODE).update(created_at=moment,
                                                                     deadline_at=moment + bulk.BULK_QUEUE_DEADLINE)
            made.append(enc)
        return made

    def test_an_undo_back_to_a_worker_that_reads_dates_closes_no_queued_batch_round(self):
        from tests.test_r3_switch_back import close
        made = self.queued_rounds(3)
        since = self.t0 + timedelta(seconds=200)  # the undone act's pair came after the rounds were queued
        answer = close(since, icd10_rounds_read=True, kinds=sorted([jobs.CODE, jobs.DATE]))
        self.assertEqual(answer['closed'], 0, f'an undo back to this revision\'s own worker closed {answer["closed"]} '
                                              f'queued batch rounds it would have coded')
        self.assertEqual(Job.objects.filter(encounter__in=made, kind=jobs.CODE, state=Job.QUEUED).count(), 3)
        # the same rounds before release 4's worker, whose claim takes the oldest first, are still closed (Q3-SB1)
        answer = close(since, icd10_rounds_read=True)
        self.assertEqual(answer['closed'], 3)


# --- R4-QUEUE-2 and R4-MONEY-1: the batch's Stop reaches every file it can still stop ------------------------------------

from django.test import override_settings  # noqa: E402

from studio import billing  # noqa: E402
from tests.test_bulk_flow import agreeing_coder  # noqa: E402
from tests.test_bulk_refute3 import MoneyCase  # noqa: E402

LABELLED_LINES = (f'DOS: {SEEN_US}', 'Findings: synthetic.')


class BatchStopTests(DatesCase):
    """R4-QUEUE-2 (MEDIUM): the batch's Stop reached only files whose date was still being read; a file whose date had
    settled had its round 1 queued, and the Stop of it answered 'not being read any more' - it was coded (and charged
    under enforce) on its own, one document page at a time the only way to stop it."""

    def test_the_batch_s_stop_stops_a_file_whose_coding_review_is_queued(self):
        batch = uuid.uuid4()
        made = [self.uploaded(b.note('OPERATIVE REPORT (synthetic)', f'Synthetic stop {index}', *LABELLED_LINES),
                              batch=batch) for index in range(3)]
        self.use(agreeing_coder())
        first = jobs.claim_next()
        self.assertEqual((first.kind, first.encounter_id), (jobs.DATE, made[0].pk))
        jobs.run_job(first)  # file 0's date settles: its round 1 queued, kept a day
        self.assertTrue(Job.objects.filter(encounter=made[0], kind=jobs.CODE, state=Job.QUEUED).exists())
        answers = self.confirm([{'id': str(enc.pk), 'stop': True} for enc in made]).json()['results']
        self.assertEqual([item['outcome'] for item in answers], ['stopped'] * 3, answers)
        claimed = []
        while (job := jobs.claim_next()) is not None:
            claimed.append((job.kind, job.encounter_id))
            Job.objects.filter(pk=job.pk).update(state=Job.SUCCEEDED)
        self.assertEqual(claimed, [], 'a file of the stopped batch was still read or coded on its own')
        page = self.client.get(f'/api/encounters/{made[0].pk}').json()
        self.assertTrue(page['progress']['can_resume'], 'its coding review reads stopped, and a Resume continues it')

    def test_what_has_nothing_to_stop_is_said_as_it_is(self):
        waiting = self.uploaded(b.note('OFFICE VISIT (synthetic)', 'Seen in clinic.'), batch=uuid.uuid4())
        self.use(b.DateCoder(b.answered({'date': None, 'quote': None, 'page': None}), view=b.unseen()))
        self.run_dates()
        answer = self.confirm([{'id': str(waiting.pk), 'stop': True}]).json()['results'][0]
        self.assertEqual(answer['outcome'], 'refused')
        # (the lead's D630: ended on its own page, by Don't code it)
        self.assertIn('Don\'t code it', answer['error'], 'told it was not being read any more, and not how to end it')
        self.assertEqual(answer['error'], bulk.ERRORS['waits_for_person'])


@override_settings(BILLING='enforce')
class HeldStopTests(MoneyCase, DatesCase):
    """R4-MONEY-1 (MEDIUM): a batch held for a paused reading could not be stopped - its pages said coding waited for
    the person, its Stop answered 'Nothing is running to stop.', the batch's Stop 'not being read any more' - and once
    the hold was released every file was read, settled, coded and charged with no one's act."""

    def held_batch(self, count=3):
        docs = self.make_batch(count)
        self.use(b.DateCoder(quota(), view=seeing()))
        self.run_dates()
        self.assertTrue(all(reason == 'hold' for _, reason in self.states(docs)), self.states(docs))
        return docs

    def test_a_held_file_s_page_says_it_is_read_and_coded_by_itself_and_offers_its_stop(self):
        self.pay(4000)
        docs = self.held_batch()
        page = self.client.get(f'/api/encounters/{docs[0].pk}').json()
        self.assertTrue(page['progress']['can_stop'], f'a held file could not be stopped: {page["progress"]}')
        self.assertEqual(page['progress']['message'], bulk.HELD_MESSAGE)
        self.assertEqual(page['readiness']['blockers'], [bulk.HELD_BLOCKER])
        self.assertEqual(self.client.post(f'/api/encounters/{docs[0].pk}/stop').status_code, 200)
        answers = self.confirm([{'id': str(doc.pk), 'stop': True} for doc in docs[1:]]).json()['results']
        self.assertEqual([item['outcome'] for item in answers], ['stopped', 'stopped'], answers)
        self.assertEqual([reason for _, reason in self.states(docs)], ['stopped'] * 3)
        self.use(agreeing_coder())
        self.release_and_tick()
        self.assertFalse(Job.objects.filter(encounter__in=docs, kind=jobs.DATE, state=Job.QUEUED).exists(),
                         'the release read a stopped file again')
        self.run_all()
        self.assertEqual(Round.objects.filter(encounter__in=docs).count(), 0, 'a stopped file was coded')
        self.assertEqual(models.LedgerEntry.objects.filter(encounter__in=docs, kind=billing.DOCUMENT_CHARGE).count(), 0)

    def test_a_held_file_not_stopped_is_read_and_coded_once_reading_resumes(self):
        docs = self.held_batch(1)
        self.release_and_tick()
        self.use(agreeing_coder())
        self.run_dates()
        self.assertEqual(self.settled_with(docs[0])[1:3], (SEEN_ISO, bulk.AGREED), 'said so on its page, and done')


# --- R4-ACCESS-1: a person's own waiting document is confirmed in its own practice -----------------------------------------

class OwnPracticeConfirmTests(ListCase):
    """R4-ACCESS-1 (LOW): the confirm looked for each document in the session's practice only: a reviewer of A and B,
    whose batch was started in B while A's access was off, could not confirm, leave out or read again their own waiting
    document once A was back - told it waited no more, untrue."""

    def test_the_batch_s_own_person_confirms_its_waiting_document_in_its_own_practice(self):
        person = self.reviewer
        models.Membership.objects.create(user=person, workspace=self.other_ws, role=models.Membership.REVIEWER)
        models.Membership.objects.filter(user=person, workspace=self.ws).update(active=False)  # the session: B
        doc = self.uploaded(b.note('B NOTE (synthetic)', 'Seen in clinic.'), batch=uuid.uuid4(),
                            workspace=self.other_ws.pk)
        self.use(b.DateCoder(b.answered({'date': None, 'quote': None, 'page': None}), view=b.unseen()))
        while (job := jobs.claim_next()) is not None:
            jobs.run_job(job)
        models.Membership.objects.filter(user=person, workspace=self.ws).update(active=True)  # A again: the session's
        self.assertEqual(self.client.get('/api/session').json()['workspace']['id'], str(self.ws.pk))
        answer = self.confirm([{'id': str(doc.pk), 'service_date': '2026-10-14'}]).json()['results'][0]
        self.assertEqual(answer['outcome'], 'started', f'told the document waited no more: {answer}')
        outsider = self.confirm([{'id': str(doc.pk), 'leave_out': True}], client=self.client_for(self.outsider))
        self.assertIn(outsider.status_code, (200, 403, 404))
        if outsider.status_code == 200:
            self.assertEqual(outsider.json()['results'][0]['error'], bulk.ERRORS['not_waiting'],
                             'a document of a practice the person is no member of is never told apart')
