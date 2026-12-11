"""The bulk upload's refutation 6 (the multi-lens workflow on fdc035415, repair 5's head: 0 HIGH, 8 MEDIUM, 7 LOW
confirmed, none refuted) and the lead's D621: repair 6 simplifies the page's concurrency by five more principles. The
server's share is here - the ninth (a stopped batch is recorded and its later files refused at intake; "going" names the
person's batches in every practice where they may stop them, their Stop acting under stop_batch's access rule) - with
the server LOWs (R6-READS-1, -3, -4, R6-ACCESS-1, R6-MONEY-3), each test failing on fdc035415. The page's principles
have their tests (findings and sweeps) in tests/frontend/bulk.test.cjs.

The date rule stays the owner's (D566, D567, D568): three Fable reads decide each date; code keeps only plumbing and
small mechanical guards. Synthetic notes drawn with reportlab; the reads answered by tests.support.bulk.DateCoder and
tests.support.coding.FakeCoder; nothing reaches the network."""
import uuid

from django.test import override_settings

from studio import bulk, jobs, maintenance, models
from tests.support import bulk as b
from tests.support import coding as f
from tests.test_bulk_flow import SEEN_US, agreeing_coder
from tests.test_bulk_refute5 import NOT_FOUND, NOTHING_TO_STOP, StopCase

Encounter, Job = models.Encounter, models.Job
# the sentences, written out (a tree without them fails on what it says, not on a missing name)
BATCH_STOPPED_SENTENCE = ('This batch was stopped, so this file was not uploaded. Choose the files again to upload them '
                          'as a new batch.')
PAUSED_HELD = ('Reading dates is paused on this installation. They are read again by themselves once it resumes, one batch of '
               'a person\'s at a time.')  # repair 11: the release reads one batch of a person's at a time
PAUSED_AGAIN = ('Reading dates is paused on this installation, so this date was not read again. Press Read again once '
                'reading resumes, or enter the date.')
# repair 7: what becomes of the batch's files is not this Stop's to say (REFUTE-7's R7-READS-4)
BATCH_ACCESS = 'This batch is in a practice where you are no longer a member, so it could not be stopped from here.'
BATCH_NOTHING_RUNNING = 'Nothing of this batch was being read or coded, and it takes no more files.'  # (R7-READS-3)


def visit(n):
    return b.note('OFFICE VISIT (synthetic)', f'Patient: Synthetic {n}', f'DOS: {SEEN_US}', 'Plan.')


# --- the ninth principle: a stopped batch is recorded, its later files refused at intake ---------------------------------

@override_settings(BILLING='enforce')
class StoppedBatchTests(StopCase):
    """R6-MONEY-1 (MEDIUM): a batch's Stop stopped only the files stored so far; a file the same batch was still
    uploading (another tab) was accepted, read, coded and charged, and the tab that stopped it said nothing more."""

    def test_a_file_sent_after_its_batch_s_stop_is_refused_at_intake(self):
        self.pay(4000)
        batch = uuid.uuid4()
        first = self.uploaded(visit(1), batch=batch, name='visit-1.pdf')
        other_tab = self.client_for(self.reviewer)  # the same person's other tab: its own session
        answers = self.confirm([{'batch': str(batch), 'stop': True}], client=other_tab).json()['results']
        self.assertEqual([answer['outcome'] for answer in answers], ['stopped'])
        late = self.upload(visit(2), batch=batch, name='visit-2.pdf')  # the first tab's next file
        body = late.json()
        self.assertEqual((late.status_code, (body.get('details') or {}).get('bulk'), body.get('error')),
                         (409, 'batch_stopped', BATCH_STOPPED_SENTENCE), 'a file of the batch the person stopped was taken')
        self.assertEqual(bulk.batch_documents(batch).count(), 1)
        self.use(agreeing_coder())
        self.run_all()
        self.assertEqual(self.charges([first]), [0])

    def test_a_batch_stopped_with_nothing_left_running_still_takes_no_more_files(self):
        batch = uuid.uuid4()
        doc = self.uploaded(visit(3), batch=batch, name='visit-3.pdf')
        self.use(b.DateCoder(b.answered(NOT_FOUND), view=b.unseen()))
        self.run_dates()  # it waits for its date: nothing of the batch runs
        answers = self.confirm([{'batch': str(batch), 'stop': True}]).json()['results']
        self.assertEqual(self.upload(visit(4), batch=batch, name='visit-4.pdf').status_code, 409,
                         'a file of a batch stopped with nothing running was taken')
        self.assertEqual([(answer['outcome'], answer.get('reason')) for answer in answers], [('refused', 'nothing_to_stop')])
        self.assertEqual(self.read(doc).state, bulk.NEEDS_DATE, 'the Stop changed a document waiting for its date')
        control = uuid.uuid4()
        self.assertEqual(self.upload(visit(5), batch=control, name='visit-5.pdf').status_code, 201,
                         'a batch nobody stopped is refused')

    def test_a_stop_from_a_person_who_no_longer_reviews_records_nothing(self):
        batch = uuid.uuid4()
        self.uploaded(visit(6), batch=batch, name='visit-6.pdf')
        models.Membership.objects.filter(user=self.reviewer, workspace=self.ws).update(role=models.Membership.VIEWER)
        self.confirm([{'batch': str(batch), 'stop': True}])
        # repair 7: the record is the batch's own (an audit row: D626 (C)), no longer a stamp on its documents
        self.assertFalse(models.AuditEvent.objects.filter(event='bulk.batch_stopped').exists())


# --- the ninth principle: "going" in every practice where the person may stop -------------------------------------------

class OtherPracticeGoingTests(StopCase):
    """R6-MONEY-2 (MEDIUM): going read only the session's practice; once the session moved to another practice, a batch
    still read in the first had no Stop anywhere - after a reload, a new tab, a sign-in - and every file was read, coded
    and charged. The person's batches are named in every practice where they may stop them, each with its practice."""

    def test_a_batch_read_in_another_practice_of_the_person_is_named_and_stopped(self):
        for role in (models.Membership.REVIEWER, models.Membership.VIEWER):
            with self.subTest(role_in_the_session_practice=role):
                models.Membership.objects.filter(user=self.reviewer, workspace=self.ws).update(role=role)
                models.Membership.objects.get_or_create(user=self.reviewer, workspace=self.other_ws,
                                                        defaults={'role': models.Membership.REVIEWER})
                batch = uuid.uuid4()
                docs = [self.uploaded(visit(10 + n), batch=batch, workspace=self.other_ws.pk, name=f'b-{n}.pdf')
                        for n in range(2)]
                self.assertEqual(self.client.get('/api/session').json()['workspace']['id'], str(self.ws.pk))
                going = self.client.get('/api/bulk').json()['going']
                named = [item for item in going if item['batch'] == str(batch)]
                self.assertEqual([(item['files'], item['reading'], item['workspace'], item['practice']) for item in named],
                                 [(2, 2, str(self.other_ws.pk), self.other_ws.name)],
                                 f'a reloaded page is given no Stop for the batch read in the other practice: {going}')
                answers = self.confirm([{'batch': str(batch), 'stop': True}]).json()['results']
                self.assertEqual(sorted((answer['id'], answer['outcome']) for answer in answers),
                                 sorted((str(doc.pk), 'stopped') for doc in docs))
                models.Membership.objects.filter(user=self.reviewer, workspace=self.ws).update(
                    role=models.Membership.REVIEWER)

    def test_a_practice_where_the_person_only_views_names_none_of_their_batches(self):
        models.Membership.objects.create(user=self.reviewer, workspace=self.other_ws, role=models.Membership.REVIEWER)
        batch = uuid.uuid4()
        self.uploaded(visit(20), batch=batch, workspace=self.other_ws.pk, name='b-20.pdf')
        models.Membership.objects.filter(user=self.reviewer, workspace=self.other_ws).update(
            role=models.Membership.VIEWER)
        self.assertEqual([item for item in self.client.get('/api/bulk').json()['going'] if item['batch'] == str(batch)],
                         [], 'a batch the person may not stop is offered its Stop')


# --- the batch's Stop is the person's own batch's (R6-ACCESS-1) ---------------------------------------------------------

class NamesakeTests(StopCase):
    """R6-ACCESS-1 (LOW): stop_batch took every file under the batch id in any of the person's practices - another
    person's namesake batch in practice B was stopped with the person's own, and shared the cut of a batch's files."""

    def test_the_batch_s_stop_reaches_the_person_s_own_files_alone(self):
        models.Membership.objects.create(user=self.reviewer, workspace=self.other_ws, role=models.Membership.REVIEWER)
        batch = uuid.uuid4()
        mine = self.uploaded(visit(30), batch=batch, name='mine.pdf')
        someone = f.member(self.other_ws)  # a reviewer of B alone
        theirs = self.uploaded(visit(31), batch=batch, workspace=self.other_ws.pk, name='theirs.pdf',
                               client=self.client_for(someone))
        answers = self.confirm([{'batch': str(batch), 'stop': True}]).json()['results']
        self.assertEqual([(answer.get('id'), answer['outcome']) for answer in answers], [(str(mine.pk), 'stopped')])
        self.assertEqual((self.read(theirs).state, self.read(theirs).stopped_at), (bulk.READING, None),
                         "another person's document was stopped by this person's batch Stop")


# --- the server's LOWs ---------------------------------------------------------------------------------------------------

class PausedSentenceTests(StopCase):
    """R6-READS-1, R6-MONEY-3 (LOW): Read again while a hold stands was refused with "They are read again by themselves
    once it resumes." for a document the release never reads (stopped, busy): nothing ever read it."""

    def test_read_again_while_a_hold_stands_promises_no_read_the_release_will_not_make(self):
        docs = self.held(2)
        self.confirm([{'batch': docs[0].user_values['batch'], 'stop': True}])  # both wait 'stopped' now
        answers = self.confirm([{'id': str(doc.pk), 'read_again': True} for doc in docs]).json()['results']
        self.assertEqual({(answer['outcome'], answer.get('error')) for answer in answers}, {('refused', PAUSED_AGAIN)})
        jobs.release_holds(user=self.reviewer, note='synthetic: the spend limit was raised')
        maintenance.bulk_sweep()
        self.assertEqual([self.read(doc).state for doc in docs], [bulk.NEEDS_DATE] * 2)
        self.assertFalse(Job.objects.filter(encounter__in=docs, state=Job.QUEUED).exists(),
                         'the sentence was true after all: something read them')

    def test_a_held_document_is_still_told_it_is_read_again_by_itself(self):
        doc = self.held(1)[0]
        answer = self.confirm([{'id': str(doc.pk), 'read_again': True}]).json()['results'][0]
        self.assertEqual((answer['outcome'], answer.get('error')), ('refused', PAUSED_HELD))


class AgentStopTests(StopCase):
    """R6-READS-4 (LOW): an automated account's {batch, stop} and {id, stop} were refused 403 with a sentence about
    dates, while the document's own Stop stopped the same file; going drew it a Stop that could never succeed."""

    def test_an_automated_account_s_stops_are_taken_its_dates_are_not(self):
        agent = self.client_for(self.agent)
        batch = uuid.uuid4()
        docs = [self.uploaded(visit(40 + n), batch=batch, name=f'a-{n}.pdf', client=agent) for n in range(2)]
        answer = self.confirm([{'batch': str(batch), 'stop': True}], client=agent)
        self.assertEqual((answer.status_code, [result['outcome'] for result in answer.json().get('results', [])]),
                         (200, ['stopped', 'stopped']), answer.content[:300])
        dated = self.confirm([{'id': str(docs[0].pk), 'service_date': '2026-09-15'}], client=agent)
        self.assertEqual((dated.status_code, dated.json()['error']), (403, bulk.PERSON_CONFIRMS_TEXT))


class BatchAnswerTests(StopCase):
    """R6-READS-3 (LOW): a batch's own answer was a sentence alone - the page could not tell "nothing is running" from
    "out of reach", and said "1 stopped. Nothing is running to stop." of two batches; and its access sentence said "this
    practice" on a page whose practice is another."""

    def test_a_batch_s_own_answer_names_its_reason(self):
        models.Membership.objects.create(user=self.reviewer, workspace=self.other_ws, role=models.Membership.REVIEWER)
        batch = uuid.uuid4()
        self.uploaded(visit(50), batch=batch, workspace=self.other_ws.pk, name='b-50.pdf')
        models.Membership.objects.filter(user=self.reviewer, workspace=self.other_ws).update(active=False)
        answers = self.confirm([{'batch': str(batch), 'stop': True}]).json()['results']
        self.assertEqual(answers, [{'batch': str(batch), 'outcome': 'refused', 'reason': 'batch_access',
                                    'error': BATCH_ACCESS}])
        unknown = str(uuid.uuid4())
        self.assertEqual(self.confirm([{'batch': unknown, 'stop': True}]).json()['results'],
                         [{'batch': unknown, 'outcome': 'refused', 'reason': 'nothing_to_stop',
                           'error': BATCH_NOTHING_RUNNING}])  # repair 7: recorded, it takes no more files
