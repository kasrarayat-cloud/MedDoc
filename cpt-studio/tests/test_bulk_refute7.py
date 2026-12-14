"""The bulk upload's refutation 7 (the multi-lens workflow on e3b860265, repair 6's head: 0 HIGH, 8 MEDIUM, 13 LOW
confirmed, none refuted) and the lead's D626: the page becomes static between the person's acts, and on the server (C) a
batch's Stop is recorded for the batch itself and the going card tells each batch apart. The server's share is here,
with the server LOWs (R7-READS-3, -4, -7, R7-MONEY-4, -5), each test failing on e3b860265. The page's (A) and (B) have
their tests (findings and sweeps) in tests/frontend/bulk.test.cjs, and in real Chromium in
tests/test_bulk_layout_browser.py.

The date rule stays the owner's (D566, D567, D568): three Fable reads decide each date; code keeps only plumbing and
small mechanical guards. Synthetic notes drawn with reportlab; the reads answered by tests.support.bulk.DateCoder and
tests.support.coding.FakeCoder; nothing reaches the network."""
import uuid
from datetime import timedelta, timezone as dt_timezone

from django.test import override_settings
from django.utils import timezone

from studio import bulk, jobs, maintenance, models
from tests.support import bulk as b
from tests.support import coding as f
from tests.test_bulk_refute5 import NOT_FOUND, StopCase
from tests.test_bulk_refute6 import visit

Encounter = models.Encounter
# the sentences, written out (a tree without them fails on what it says, not on a missing name)
BATCH_STOPPED_SENTENCE = ('This batch was stopped, so this file was not uploaded. Choose the files again to upload them '
                          'as a new batch.')
NOTHING_RUNNING = 'Nothing of this batch was being read or coded, and it takes no more files.'
BATCH_ACCESS = 'This batch is in a practice where you are no longer a member, so it could not be stopped from here.'
# (restated for REFUTE-13's R13-PAGE-5: said of whoever does it)
STOPPED_PAGE = ('Reading the date of service of this note was stopped. A person who reviews in this practice has it '
                'read again, or gives its date, under Needs your date; coding starts once a date is given.')  # (the lead's D630: given on its own page)
CLOSED_PAGE = 'This practice is closed, so no coding can be started. Its documents can still be read.'


def refusal(response):
    body = response.json()
    return response.status_code, (body.get('details') or {}).get('bulk'), body.get('error')


# --- D626 (C): a batch's Stop recorded for the batch itself ----------------------------------------------------------------

@override_settings(BILLING='enforce')
class StopBeforeAnyFileTests(StopCase):
    """R7-READS-1 (MEDIUM): a Stop that came before the batch's first file was stored (a slow first file; any client's
    {batch, stop}) answered 'Nothing is running to stop.' and recorded nothing - the record lived on the batch's stored
    documents, and there were none - so the first file and every one after it were read, coded and charged."""

    def test_a_stop_before_the_batch_s_first_file_is_stored_refuses_every_file_after_it(self):
        self.pay(4000)
        batch = uuid.uuid4()
        answers = self.confirm([{'batch': str(batch), 'stop': True}]).json()['results']
        self.assertEqual([(answer['outcome'], answer.get('reason'), answer.get('error')) for answer in answers],
                         [('refused', 'nothing_to_stop', NOTHING_RUNNING)], 'R7-READS-3: the Stop is said to have done nothing')
        for n in range(2):  # the slow first file, and the next
            self.assertEqual(refusal(self.upload(visit(40 + n), batch=batch, name=f'late-{n}.pdf')),
                             (409, 'batch_stopped', BATCH_STOPPED_SENTENCE), 'a file of a batch stopped before it was taken')
        self.assertEqual(bulk.batch_documents(batch).count(), 0)
        self.assertEqual(self.upload(visit(42), batch=uuid.uuid4(), name='other.pdf').status_code, 201,
                         'a batch nobody stopped is refused')

    def test_the_stop_holds_in_each_practice_where_the_person_may_upload(self):
        models.Membership.objects.create(user=self.reviewer, workspace=self.other_ws, role=models.Membership.REVIEWER)
        batch = uuid.uuid4()
        self.confirm([{'batch': str(batch), 'stop': True}])
        self.assertEqual(refusal(self.upload(visit(43), batch=batch, workspace=self.other_ws.pk, name='b.pdf'))[:2],
                         (409, 'batch_stopped'), "a file of the stopped batch was taken in the person's other practice")

    def test_another_person_s_namesake_batch_takes_its_files(self):
        models.Membership.objects.create(user=self.reviewer, workspace=self.other_ws, role=models.Membership.REVIEWER)
        batch = uuid.uuid4()
        self.confirm([{'batch': str(batch), 'stop': True}])
        someone = f.member(self.other_ws)  # a reviewer of B alone, whose batch has the same id
        taken = self.upload(visit(44), batch=batch, workspace=self.other_ws.pk, name='theirs.pdf',
                            client=self.client_for(someone))
        self.assertEqual(taken.status_code, 201, "this person's Stop refused another person's file")

    def test_a_stop_from_a_person_who_reviews_nowhere_records_nothing(self):
        models.Membership.objects.filter(user=self.reviewer, workspace=self.ws).update(role=models.Membership.VIEWER)
        batch = uuid.uuid4()
        self.confirm([{'batch': str(batch), 'stop': True}])
        self.assertFalse(models.AuditEvent.objects.filter(event='bulk.batch_stopped').exists())


# --- D626 (C): the going card tells each batch apart -----------------------------------------------------------------------

class GoingToldApartTests(StopCase):
    """R7-MONEY-2 (MEDIUM): two batches of the person's from one day were drawn word for word alike ('Your batch of Dec 4,
    2026: 3 being read.') - the server sent their start to the second, but nothing else to tell them apart - and the
    Stop meant for one stopped the other."""

    def test_the_batch_going_is_named_by_its_start_and_its_files_never_their_titles_one_a_person(self):
        # (restated for the owner's D636: one batch at a time a person, so the going card holds one - the newest, should
        # more than one run - named by its start and its files)
        early, late = uuid.uuid4(), uuid.uuid4()
        first = [self.uploaded(visit(50 + n), batch=early, name=f'early-{n}.pdf') for n in range(3)]
        for n, doc in enumerate(first):  # earlier today, a second apart
            Encounter.objects.filter(pk=doc.pk).update(created_at=timezone.now() - timedelta(hours=2) + timedelta(seconds=n))
        second = [self.uploaded(visit(60 + n), batch=late, name=f'late-{n}.pdf') for n in range(4)]
        listed = self.client.get('/api/bulk').json()['going']
        self.assertEqual([item['batch'] for item in listed], [str(late)], 'the going card holds more than one batch')
        # how many files it holds - never their titles (REFUTE-8's R8-MONEY-1: another practice's titles were served
        # unrecorded) - and its start, to the minute
        self.assertEqual(listed[0].get('total'), 4, 'a going batch does not say how many files it holds')
        self.assertNotIn('names', listed[0])
        self.assertNotIn(Encounter.objects.get(pk=second[0].pk).title, str(listed))
        earlier = Encounter.objects.get(pk=first[0].pk).created_at.astimezone(dt_timezone.utc).isoformat()[:16]
        self.assertGreater(listed[0]['since'][:16], earlier, 'not the newest batch\'s start')


# --- the server's LOWs -------------------------------------------------------------------------------------------------------

class BatchAnswerWordsTests(StopCase):
    """R7-READS-4 (LOW): a batch out of reach was answered "... nothing of it was stopped. Its files go on there." -
    untrue where reading needs the uploader's access. R7-MONEY-4 (LOW): a file of the batch in a practice where the
    person's role no longer stops it was answered 'Your role in this practice ...' on a page of another practice."""

    def test_a_batch_in_a_practice_the_person_left_is_said_not_stoppable_from_here(self):
        models.Membership.objects.create(user=self.reviewer, workspace=self.other_ws, role=models.Membership.REVIEWER)
        batch = uuid.uuid4()
        self.uploaded(visit(70), batch=batch, workspace=self.other_ws.pk, name='b-70.pdf')
        models.Membership.objects.filter(user=self.reviewer, workspace=self.other_ws).update(active=False)
        answers = self.confirm([{'batch': str(batch), 'stop': True}]).json()['results']
        self.assertEqual([(answer.get('reason'), answer.get('error')) for answer in answers], [('batch_access', BATCH_ACCESS)])

    def test_a_file_where_the_person_s_role_no_longer_stops_it_names_that_practice(self):
        models.Membership.objects.create(user=self.reviewer, workspace=self.other_ws, role=models.Membership.REVIEWER)
        batch = uuid.uuid4()
        docs = [self.uploaded(visit(71 + n), batch=batch, workspace=self.other_ws.pk, name=f'b-{n}.pdf') for n in range(2)]
        models.Membership.objects.filter(user=self.reviewer, workspace=self.other_ws).update(
            role=models.Membership.VIEWER)
        answers = self.confirm([{'batch': str(batch), 'stop': True}]).json()['results']
        said = f'Your role in {self.other_ws.name} no longer lets you stop this file, so nothing more was done.'
        self.assertEqual(sorted((answer.get('id'), answer['outcome'], answer.get('error')) for answer in answers),
                         sorted((str(doc.pk), 'refused', said) for doc in docs))


class StoppedPageTests(StopCase):
    """R7-READS-7 (LOW): a batch file whose reading the person stopped (its own page's Stop) was said on its page to be
    one whose date 'could not be read from this note for certain' - nothing had read it."""

    def test_a_file_whose_reading_the_person_stopped_says_so_on_its_page(self):
        doc = self.uploaded(visit(80), batch=uuid.uuid4(), name='v-80.pdf')
        self.assertEqual(self.client.post(f'/api/encounters/{doc.pk}/stop').status_code, 200)
        page = self.client.get(f'/api/encounters/{doc.pk}').json()
        self.assertEqual((page['progress']['phase'], page['progress']['message']), ('earlier', STOPPED_PAGE))


class ClosedHeldTests(StopCase):
    """R7-MONEY-5 (LOW): a file held for a paused reading in a practice closed since is never read again (the release
    skips a closed practice), yet going named it with a Stop and its page said it would be read again once reading
    resumed."""

    def test_a_closed_practice_s_held_file_is_neither_going_nor_said_to_be_read_again(self):
        docs = self.held(1)
        models.Workspace.objects.filter(pk=self.ws.pk).update(closed_at=timezone.now())
        jobs.release_holds(user=self.reviewer, note='synthetic release')
        maintenance.bulk_sweep()
        self.assertEqual(self.read(docs[0]).state, bulk.NEEDS_DATE)
        going = self.client.get('/api/bulk').json()['going']
        self.assertEqual(going, [], 'a file no one will read again is offered as going')
        page = self.client.get(f'/api/encounters/{docs[0].pk}').json()
        self.assertEqual(page['progress']['message'], CLOSED_PAGE)
