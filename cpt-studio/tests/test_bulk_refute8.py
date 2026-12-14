"""The bulk upload's refutation 8 (the multi-lens workflow on 5ea62c208, repair 7's head: 0 HIGH, 6 MEDIUM, 10 LOW, 1
refuted) and the lead's D629 and D630. D630 redesigned the page agents-first: the page uploads, shows each file's progress
and offers Stop - the batch's, a file's - and nothing else; a date the readings could not settle is given on the
document's own page, in a "Needs your date" card, one document at a time, through the server's own confirm, read again
and Stop (POST /api/bulk/dates), the documents list showing just those ("Need your date"). The server's share is here,
each test failing on 5ea62c208: the practice's list of waiting documents served no more (its count instead), a waiting
document's date read served on its own page, the documents list's filter, the server's sentences naming the card - and
the server LOWs (R8-MONEY-1, R8-MONEY-2, R8-READS-4, R8-READS-6, R8-READS-7). The page's rules (10)-(13) have their tests
in tests/frontend/bulk.test.cjs and, in real Chromium, tests/test_bulk_layout_browser.py.

The date rule stays the owner's (D566, D567, D568): three Fable reads decide each date; code keeps only plumbing and
small mechanical guards. Synthetic notes drawn with reportlab; the reads answered by tests.support.bulk.DateCoder;
nothing reaches the network."""
import uuid
from unittest import mock

from django.test import override_settings
from django.utils import timezone

from studio import billing, bulk, jobs, models, read_audit
from tests.support import bulk as b
from tests.support import coding as f
from tests.test_bulk_flow import seeing
from tests.test_bulk_refute4 import quota
from tests.test_bulk_refute5 import StopCase

Encounter, Job = models.Encounter, models.Job
# the sentences, written out (a tree without them fails on what it says, not on a missing name)
NEEDS_DATE_PAGE = ('The date of service could not be read from this note for certain. A person who reviews in this '
                   'practice gives it on this page, under Needs your date; coding starts once they do.')
# (restated for REFUTE-13's R13-PAGE-5: said of whoever does it)
STOPPED_PAGE = ('Reading the date of service of this note was stopped. A person who reviews in this practice has it '
                'read again, or gives its date, under Needs your date; coding starts once a date is given.')
BATCH_PERSON = 'This batch is another person\'s, so nothing of it was stopped.'


def waiting_values(enc, **read):
    values = dict(enc.user_values)
    values[bulk.DATE_READ_KEY] = {'source': None, 'reason': 'unsure', 'at': timezone.now().isoformat(timespec='seconds'),
                                  'suggested': {'date': '2026-09-12', 'quote': 'Seen in clinic 09/12/2026', 'page': 1, 'read': 'c'},
                                  'found': [{'date': '2026-07-11', 'quote': 'Visit 07/11/2026', 'read': 'a'}], **read}
    return values


class CardCase(StopCase):
    def waiting(self, **read):
        """A document of a batch whose readings could not settle its date (its read set aside: no worker here)."""
        enc = self.uploaded(b.note('OFFICE VISIT (synthetic)', 'Seen.'), batch=uuid.uuid4())
        Job.objects.filter(encounter=enc).update(state=Job.CANCELLED)
        Encounter.objects.filter(pk=enc.pk).update(state=bulk.NEEDS_DATE, user_values=waiting_values(enc, **read))
        return self.read(enc)


# --- D630: the practice's waiting documents are no list of the bulk page's any more --------------------------------------

class NoListTests(CardCase):
    def test_the_bulk_page_s_read_serves_no_document_of_the_practice_but_how_many_wait_and_the_batches_going(self):
        waiting = [self.waiting() for _ in range(3)]
        answer = self.client.get('/api/bulk').json()
        self.assertEqual((answer['documents'], answer['needs_date']), ([], 3))
        self.assertNotIn('batches', answer, 'the batches a list of dates was picked by')
        record = models.AccessRecord.objects.filter(view=read_audit.MEMBER_LIST).order_by('-created_at').first()
        self.assertEqual((record.encounter_ids, record.count), ([], 0), 'the read records documents it never served')
        # a batch's own read still serves its documents, each with its date read (the page's progress)
        rows = self.client.get(f'/api/bulk?batch={waiting[0].user_values["batch"]}').json()['documents']
        self.assertEqual([(row['id'], row['date']['reason']) for row in rows], [(str(waiting[0].pk), 'unsure')])

    def test_the_documents_list_shows_just_the_documents_that_need_a_person_s_date(self):
        waiting = self.waiting()
        settled = self.uploaded(b.note('ANOTHER VISIT (synthetic)', 'Seen.'), batch=uuid.uuid4())  # being read
        listed = self.client.get('/api/encounters?list=documents&state=needs_date').json()
        self.assertEqual(([row['id'] for row in listed['encounters']], listed['total']), ([str(waiting.pk)], 1))
        self.assertNotIn(str(settled.pk), [row['id'] for row in listed['encounters']])
        self.assertEqual(self.client.get('/api/encounters?list=queue&state=needs_date').status_code, 400,
                         'the filter is the documents list\'s alone')


# --- D630: the document's own page carries what its card needs -----------------------------------------------------------

class DocumentPageTests(CardCase):
    def test_a_waiting_document_s_page_serves_why_it_waits_and_what_the_readings_offer(self):
        enc = self.waiting(reason='busy', not_made=['busy'])
        doc = self.client.get(f'/api/encounters/{enc.pk}').json()
        read = doc['date_read']
        self.assertEqual((read['reason'], read['again'], read['checking']), ('busy', True, False))
        self.assertEqual(read['suggested']['date'], '2026-09-12')
        self.assertEqual([item['date'] for item in read['found']], ['2026-07-11'])
        self.assertEqual(doc['progress']['message'], NEEDS_DATE_PAGE)
        self.assertNotIn('Dates to confirm', doc['progress']['message'])

    def test_a_settled_date_says_where_it_came_from_and_a_single_upload_has_no_date_read(self):
        enc = self.waiting()
        values = dict(enc.user_values)
        values['service_date'] = '2026-09-14'
        values[bulk.DATE_READ_KEY] = {'source': 'agreed', 'quote': 'DOS: 09/14/2026', 'reads': ['a', 'b'], 'at': 'x'}
        Encounter.objects.filter(pk=enc.pk).update(user_values=values)
        read = self.client.get(f'/api/encounters/{enc.pk}').json()['date_read']
        self.assertEqual((read['source'], read['quote'], read['reads']), ('agreed', 'DOS: 09/14/2026', ['a', 'b']))
        single = self.client.post('/api/encounters', data={'text': 'Synthetic note. Seen 09/14/2026.', 'title': 'Single',
                                                            'service_date': '2026-09-14', 'insurance': 'medicare',
                                                            'synthetic_attestation': 'yes'})
        self.assertEqual(single.status_code, 201, single.content[:200])
        self.assertIsNone(self.client.get(f'/api/encounters/{single.json()["id"]}').json()['date_read'])

    def test_the_card_s_acts_go_through_the_bulk_confirm_s_own_door_and_its_access(self):
        code, skip = self.waiting(), self.waiting()
        viewer = self.client_for(self.viewer)
        refused = self.confirm([{'id': str(code.pk), 'service_date': '2026-09-12'}], client=viewer)
        self.assertEqual(refused.status_code, 403, 'a viewer gave a date')
        self.assertEqual(self.confirm([{'id': str(code.pk), 'service_date': '2026-09-12'}]).json()['results'][0]['outcome'], 'started')
        self.assertEqual(self.confirm([{'id': str(skip.pk), 'leave_out': True}]).json()['results'][0]['outcome'], 'left_out')
        self.assertEqual((self.read(code).state, self.read(skip).state), ('processing', bulk.LEFT_OUT))

    def test_every_sentence_of_a_waiting_document_names_its_card_never_a_list_of_the_bulk_page(self):
        for words in (bulk.MESSAGES[bulk.NEEDS_DATE], bulk.HELD_MESSAGE, bulk.STOPPED_MESSAGE, bulk.RETRY_REFUSED[bulk.NEEDS_DATE],
                      bulk.ERRORS['not_again'], bulk.ERRORS['waits_for_person']):
            with self.subTest(words=words):
                self.assertNotIn('Dates to confirm', words)
                self.assertNotIn('Upload many', words)
                self.assertNotIn('leave it out', words.lower())
        self.assertEqual(bulk.STOPPED_MESSAGE, STOPPED_PAGE)
        self.assertIn('Needs your date', bulk.HELD_MESSAGE)


# --- the server LOWs ---------------------------------------------------------------------------------------------------

class GoingNamesTests(CardCase):
    def test_r8_money_1_a_batch_going_is_told_apart_by_its_start_and_its_count_never_its_files_titles(self):
        batch = uuid.uuid4()
        models.Membership.objects.create(user=self.reviewer, workspace=self.other_ws, role=models.Membership.REVIEWER)
        for n in range(3):
            self.uploaded(b.note(f'Doe-Jane-MRN-77{n} (synthetic)', 'Seen.'), batch=batch, workspace=self.other_ws.pk,
                          name=f'Doe-Jane-MRN-77{n}.pdf')
        going = self.client.get('/api/bulk').json()['going']
        self.assertEqual([(item['batch'], item['total'], item['reading']) for item in going], [(str(batch), 3, 3)])
        self.assertNotIn('names', going[0])
        self.assertNotIn('Doe-Jane', str(going))


class StoppedUnderBillingTests(CardCase):
    def test_r8_money_2_a_stop_asked_for_while_billing_refuses_the_start_is_said_stopped(self):
        enc = self.uploaded(b.note('OFFICE VISIT (synthetic)', 'Seen.'), batch=uuid.uuid4())
        job = Job.objects.filter(encounter=enc, kind=jobs.DATE).first()
        Encounter.objects.filter(pk=enc.pk).update(stopped_at=timezone.now(), stopped_by=self.reviewer)
        refusal = billing.Refused('Uploads are paused: a monthly bill is unpaid past its due date.', code='bill_overdue')
        with mock.patch.object(billing, 'restart_guard', side_effect=refusal):
            said = bulk._settle_or_wait(job, self.read(enc), '2026-09-15', {'source': bulk.AGREED, 'quote': 'DOS: 09/15/2026'},
                                        {'found': [], 'suggested': None})
        self.assertEqual(said.get('reason'), 'stopped', 'a file the person stopped is said to wait for billing')
        self.assertEqual(self.read(enc).user_values[bulk.DATE_READ_KEY]['reason'], 'stopped')


class ClosedHoldTests(CardCase):
    def test_r8_reads_4_a_closed_practice_s_held_file_waits_for_closed_never_for_a_reading_that_resumes(self):
        docs = self.held(1)
        models.Workspace.objects.filter(pk=self.ws.pk).update(closed_at=timezone.now())
        doc = self.client.get(f'/api/encounters/{docs[0].pk}').json()
        self.assertEqual((doc['date_read']['reason'], doc['date_read']['again']), ('closed', False))
        rows = self.client.get(f'/api/bulk?batch={docs[0].user_values["batch"]}').json()['documents']
        self.assertEqual(rows[0]['date']['reason'], 'closed')
        answer = self.confirm([{'id': str(docs[0].pk), 'read_again': True}]).json()['results'][0]
        self.assertEqual(answer['error'], jobs.CLOSED_MESSAGE, 'read again said paused where nothing reads it again')


class BatchStopTests(CardCase):
    def test_r8_reads_6_a_stop_of_another_person_s_batch_says_it_stopped_nothing_of_it(self):
        colleague = f.member(self.ws)
        batch = uuid.uuid4()
        self.uploaded(b.note('COLLEAGUE VISIT (synthetic)', 'Seen.'), batch=batch, client=self.client_for(colleague))
        answer = self.confirm([{'batch': str(batch), 'stop': True}]).json()['results']
        self.assertEqual([(item['outcome'], item.get('reason'), item.get('error')) for item in answer],
                         [('refused', 'batch_person', BATCH_PERSON)])
        self.assertEqual(Encounter.objects.get(user_values__batch=str(batch)).state, bulk.READING, 'the colleague\'s file was stopped')

    def test_r8_reads_7_a_stop_is_recorded_in_the_practice_of_its_batch_s_files_alone(self):
        models.Membership.objects.create(user=self.reviewer, workspace=self.other_ws, role=models.Membership.REVIEWER)
        batch = uuid.uuid4()
        self.uploaded(b.note('OFFICE VISIT (synthetic)', 'Seen.'), batch=batch)
        self.confirm([{'batch': str(batch), 'stop': True}])
        recorded = list(models.AuditEvent.objects.filter(event=bulk.STOP_EVENT, data__batch=str(batch)).values_list('workspace_id', flat=True))
        self.assertEqual(recorded, [self.ws.pk], 'the practice that holds none of the batch carries its Stop')
        # a batch with no file stored yet: recorded wherever the person may upload (its first file may come in any)
        early = uuid.uuid4()
        self.confirm([{'batch': str(early), 'stop': True}])
        self.assertEqual(sorted(models.AuditEvent.objects.filter(event=bulk.STOP_EVENT, data__batch=str(early)).values_list('workspace_id', flat=True)),
                         sorted([self.ws.pk, self.other_ws.pk]))


@override_settings(BILLING='enforce')
class HeldCardTests(CardCase):
    def test_a_held_file_s_card_takes_a_date_through_the_confirm_and_its_read_waits_no_more(self):
        self.pay(4000)
        docs = self.held(1)
        doc = self.client.get(f'/api/encounters/{docs[0].pk}').json()
        self.assertEqual((doc['date_read']['reason'], doc['date_read']['again'], doc['progress']['busy']), ('hold', False, True))
        answer = self.confirm([{'id': str(docs[0].pk), 'service_date': '2026-09-15'}]).json()['results'][0]
        self.assertEqual(answer['outcome'], 'started')
