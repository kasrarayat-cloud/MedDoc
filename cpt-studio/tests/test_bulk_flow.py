"""The bulk upload (studio.bulk): each file an ordinary upload with every rule of the one-file upload, made with no
coding round and a date job; the worker's date stage (the strict labelled reader, else the AI read under the coding
path's send discipline, else a person); the person's dates and files left out; billing's hold from the upload and the
batch that stops where funds stop; the queue's fair claim; what the customer and the operator read. Synthetic PDFs drawn
with reportlab; the coder is a fake; nothing reaches the network."""
import json
import uuid
from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.test import TestCase, override_settings
from django.utils import timezone

from studio import audit, billing, bulk, customer, dates, jobs, maintenance, models, operator, spend, state
from studio.fable import client as fable_client
from tests.support import bulk as b
from tests.support import coding as f
from tests.support import rounds as r

Round, Job, Run = models.CodingRound, models.Job, models.ProviderRun
LABELLED = b.note('OPERATIVE REPORT (synthetic)', 'Patient DOB: 01/02/1960', 'DOS: 09/14/2026', 'Findings: synthetic.')
UNLABELLED = b.note('OPERATIVE REPORT (synthetic)', 'The procedure was performed on 09/15/2026.', 'Findings: synthetic.')
TWO_DATES = b.note('OPERATIVE REPORT (synthetic)', 'DOS: 09/14/2026', 'Procedure date: 09/15/2026')


class BulkCase(r.CustomerCase, TestCase):
    def setUp(self):
        super().setUp()
        self.batch = uuid.uuid4()
        self.client = self.client_for(self.reviewer)

    def upload(self, data=LABELLED, *, client=None, **kwargs):
        return b.upload(client or self.client, data, batch=kwargs.pop('batch', self.batch), **kwargs)

    def uploaded(self, data=LABELLED, **kwargs):
        response = self.upload(data, **kwargs)
        self.assertEqual(response.status_code, 201, response.content[:300])
        return models.Encounter.objects.get(pk=response.json()['id'])

    def run_date(self):
        job = jobs.claim_next()
        self.assertIsNotNone(job, 'no job was queued')
        self.assertEqual(job.kind, jobs.DATE)
        return jobs.run_job(job)

    def read(self, encounter):
        encounter.refresh_from_db()
        return encounter

    def date_read(self, encounter):
        return self.read(encounter).user_values.get(bulk.DATE_READ_KEY)

    def confirm(self, items, client=None):
        return (client or self.client).post('/api/bulk/dates', data=json.dumps({'items': items}),
                                            content_type='application/json')


# --- the upload: every rule of the one-file upload ---------------------------------------------------------------------

class UploadTests(BulkCase):
    def test_a_file_of_a_batch_is_an_upload_with_no_round_and_a_date_job(self):
        enc = self.uploaded(insurance='medicaid', name='visit-12.pdf')
        self.assertEqual((enc.state, enc.title), (bulk.READING, 'visit-12'))
        self.assertEqual(enc.user_values, {'insurance': 'medicaid', 'batch': str(self.batch)})
        self.assertFalse(Round.objects.filter(encounter=enc).exists())
        job = Job.objects.get(encounter=enc)
        self.assertEqual((job.kind, job.state, job.idempotency_key, job.requested_by_id),
                         (jobs.DATE, Job.QUEUED, f'date:{enc.pk}', self.reviewer.pk))
        source = models.SourceFile.objects.get(encounter=enc)
        self.assertEqual((source.media_type, source.size), ('application/pdf', len(LABELLED)))
        events = list(models.AuditEvent.objects.filter(encounter=enc).values_list('event', flat=True))
        self.assertEqual(events, ['encounter.created', bulk.QUEUED_EVENT])

    def test_the_same_rules_refuse_as_for_one_file(self):
        viewer = self.client_for(self.viewer)
        self.assertEqual(self.upload(client=viewer).status_code, 403)
        refused = self.upload(attested=False)
        self.assertEqual((refused.status_code, refused.json()['error']), (400, 'Confirm that the document is synthetic '
                                                                               'and contains no real patient information.'))
        with override_settings(MAX_UPLOAD_BYTES=1024):
            self.assertEqual(self.upload().status_code, 400)
        bad = self.upload(b'%PDF-1.7 synthetic', name='note.txt', media='text/plain')
        self.assertEqual(bad.status_code, 400)  # its name and its first bytes disagree, as for one file
        self.assertEqual(models.Encounter.objects.count(), 0)

    def test_a_batch_takes_pdf_files_only_and_no_date(self):
        word = self.upload(b'PK\x03\x04 synthetic word bytes', name='note.docx',
                           media='application/vnd.openxmlformats-officedocument.wordprocessingml.document')
        self.assertEqual((word.status_code, word.json()['error']), (400, bulk.REFUSED_TEXT))
        text = self.upload(b'DOS: 09/14/2026 synthetic text', name='note.txt', media='text/plain')
        self.assertEqual((text.status_code, text.json()['error']), (400, bulk.REFUSED_TEXT))
        pasted = self.client.post('/api/encounters', data={'text': 'DOS: 09/14/2026', 'batch': str(self.batch),
                                                           'synthetic_attestation': 'yes'})
        self.assertEqual((pasted.status_code, pasted.json()['error']), (400, bulk.REFUSED_TEXT))
        dated = self.upload(service_date='2026-09-14')
        self.assertEqual((dated.status_code, dated.json()['error']), (400, 'A file of a batch carries no date of '
                                                                           'service: it is read from the note.'))
        for value in ('batch-one', str(self.batch)[:35], '1' * 36):
            with self.subTest(batch=value):
                self.assertEqual(self.upload(batch=value).status_code, 400)
        self.assertEqual(models.Encounter.objects.count(), 0)

    def test_the_upload_limit_counts_each_file_and_stops_the_batch_at_its_bound(self):
        middle = timezone.now().replace(minute=5, second=0, microsecond=0)  # inside one fixed 10-minute window
        clock = mock.Mock(now=mock.Mock(return_value=middle))
        with override_settings(UPLOAD_LIMIT_PER_MEMBER=(3, 600)), mock.patch('studio.rate.timezone', clock):
            codes = [self.upload(b.note(f'DOS: 09/1{i}/2026')).status_code for i in range(5)]
            refused = self.upload(b.note('DOS: 09/19/2026'))
        self.assertEqual(codes, [201, 201, 201, 429, 429])
        self.assertEqual(refused.json()['error'], 'rate_limited')
        self.assertTrue(refused['Retry-After'].isdigit())
        self.assertEqual(models.Encounter.objects.count(), 3)  # nothing of a refused file was stored or queued

    def test_a_repeated_post_of_one_attempt_answers_its_own_document(self):
        key = uuid.uuid4()
        first = self.uploaded(key=key)
        again = self.upload(key=key)
        self.assertEqual((again.status_code, again.json()['id']), (201, str(first.pk)))
        self.assertEqual(Job.objects.filter(kind=jobs.DATE).count(), 1)

    def test_a_closed_practice_takes_no_file(self):
        models.Workspace.objects.filter(pk=self.ws.pk).update(closed_at=timezone.now())
        self.assertEqual(self.upload().status_code, 400)
        self.assertEqual(models.Encounter.objects.count(), 0)

    def test_billing_off_writes_nothing_of_billing(self):
        self.uploaded()
        self.assertEqual(models.BillableDocument.objects.count(), 0)
        self.assertEqual(models.BillingAccount.objects.count(), 0)


# --- the worker's date stage ---------------------------------------------------------------------------------------

class LabelTests(BulkCase):
    def test_one_labelled_date_settles_the_document_and_starts_round_1(self):
        enc = self.uploaded(LABELLED, insurance='commercial')
        coder = self.use(b.DateCoder())
        job = self.run_date()
        self.assertEqual((job.state, job.result), (Job.SUCCEEDED, {'date': 'settled', 'source': bulk.LABEL}))
        enc = self.read(enc)
        self.assertEqual(enc.user_values['service_date'], '2026-09-14')
        read = enc.user_values[bulk.DATE_READ_KEY]
        self.assertEqual((read['source'], read['quote'], read['label']), (bulk.LABEL, 'DOS: 09/14/2026', 'dos'))
        round_ = state.latest_round(enc)
        self.assertEqual((round_.number, round_.trigger, round_.state), (1, Round.UPLOAD, Round.QUEUED))
        self.assertEqual((round_.context['service_date'], round_.context['insurance']), ('2026-09-14', 'commercial'))
        self.assertEqual(enc.state, state.PROCESSING)
        code_job = Job.objects.get(encounter=enc, kind=jobs.CODE)
        self.assertEqual((code_job.state, code_job.requested_by_id), (Job.QUEUED, self.reviewer.pk))
        self.assertEqual((coder.sent, coder.counts), ([], []))  # the AI was never asked
        self.assertFalse(Run.objects.exists())
        event = models.AuditEvent.objects.get(encounter=enc, event=bulk.READ_EVENT)
        self.assertEqual(event.data, {'source': bulk.LABEL, 'run': None})  # ids and words, never the date
        self.assertNotIn('2026', json.dumps(list(models.AuditEvent.objects.filter(encounter=enc).values('data'))))

    def test_a_document_no_longer_reading_is_left_alone(self):
        enc = self.uploaded()
        models.Encounter.objects.filter(pk=enc.pk).update(state=bulk.NEEDS_DATE)
        self.assertEqual(self.run_date().result, {'date': 'not_reading'})
        self.assertFalse(Round.objects.filter(encounter=enc).exists())


class AiReadTests(BulkCase):
    def test_no_label_then_the_ai_read_believed_settles_it_and_is_recorded_as_a_paid_run(self):
        enc = self.uploaded(UNLABELLED)
        coder = self.use(b.DateCoder(b.answered({'date': '2026-09-15', 'quote': 'performed on 09/15/2026', 'page': 1},
                                                cite='The procedure was performed on 09/15/2026.')))
        job = self.run_date()
        self.assertEqual(job.result, {'date': 'settled', 'source': bulk.READ})
        enc = self.read(enc)
        self.assertEqual(enc.user_values['service_date'], '2026-09-15')
        run = Run.objects.get(encounter=enc)
        read = enc.user_values[bulk.DATE_READ_KEY]
        self.assertEqual((read['source'], read['quote'], read['page'], read['run']),
                         (bulk.READ, 'performed on 09/15/2026', 1, str(run.pk)))
        self.assertEqual((run.purpose, run.state, run.sent, run.provider, run.adapter_version, run.requested_model),
                         (bulk.DATE_READER, Run.SUCCEEDED, True, 'anthropic', dates.ADAPTER_VERSION, fable_client.MODEL))
        self.assertEqual((run.scope['worst_basis'], run.scope['input_tokens_counted'], run.requested_by_id),
                         ('count', 2_000, self.reviewer.pk))
        self.assertNotIn('data', str(run.request_body['messages'][0]['content'][0]['source']['data']))
        self.assertEqual(len(coder.sent), 1)
        events = list(models.AuditEvent.objects.filter(encounter=enc).values_list('event', flat=True))
        self.assertEqual(events, ['encounter.created', bulk.QUEUED_EVENT, 'provider.counting', 'provider.sending',
                                  'provider.finished', bulk.READ_EVENT, 'coding.round_queued'])
        self.assertEqual(state.latest_round(enc).context['service_date'], '2026-09-15')
        # counted on the console's Spending page, by day, practice and document
        spent = operator_spending()
        self.assertEqual((spent['total']['runs'], spent['documents'][0]['reference']), (1, str(enc.pk)[:8]))
        self.assertIn(run, list(spend.window_runs(None)))

    def test_an_answer_that_is_not_believed_waits_for_a_person_with_nothing_unchecked_offered(self):
        enc = self.uploaded(UNLABELLED)
        self.use(b.DateCoder(b.answered({'date': '2026-09-15', 'quote': 'Surgery done 09/15/2026'})))
        self.assertEqual(self.run_date().result, {'date': 'needs_person', 'reason': 'quote_not_found'})
        enc = self.read(enc)
        self.assertEqual(enc.state, bulk.NEEDS_DATE)
        self.assertNotIn('service_date', enc.user_values)
        read = enc.user_values[bulk.DATE_READ_KEY]
        self.assertEqual((read['source'], read['reason'], read['strict'], read['found']),
                         (None, 'quote_not_found', 'no_label', []))
        self.assertNotIn('suggested', read)  # a date whose quote was not found in the note is never offered
        self.assertFalse(Round.objects.filter(encounter=enc).exists())
        self.assertEqual(models.AuditEvent.objects.get(encounter=enc, event=bulk.NEEDED_EVENT).data,
                         {'reason': 'quote_not_found'})

    def test_the_two_reads_disagreeing_wait_for_a_person_with_both_shown(self):
        enc = self.uploaded(b.note('DOS: 09/14/2026', 'Procedure date: 09/15/2026', 'Seen again 09/16/2026.'))
        self.use(b.DateCoder(b.answered({'date': '2026-09-16', 'quote': 'Seen again 09/16/2026'},
                                        cite='Seen again 09/16/2026.')))
        self.assertEqual(self.run_date().result, {'date': 'needs_person', 'reason': 'disagrees'})
        read = self.date_read(enc)
        self.assertEqual(read['found'], [{'date': '2026-09-14', 'quote': 'DOS: 09/14/2026'},
                                         {'date': '2026-09-15', 'quote': 'Procedure date: 09/15/2026'}])
        self.assertEqual(read['suggested'], {'date': '2026-09-16', 'quote': 'Seen again 09/16/2026', 'page': 1})

    def test_several_labelled_dates_and_the_ai_naming_one_of_them_settle_it(self):
        enc = self.uploaded(TWO_DATES)
        self.use(b.DateCoder(b.answered({'date': '2026-09-15', 'quote': 'Procedure date: 09/15/2026'},
                                        cite='Procedure date: 09/15/2026')))
        self.assertEqual(self.run_date().result, {'date': 'settled', 'source': bulk.READ})
        self.assertEqual(self.read(enc).user_values['service_date'], '2026-09-15')

    def test_every_failed_or_refused_read_waits_for_a_person_and_nothing_is_sent_again(self):
        for name, coder, reason, sent in (
                ('declined', b.DateCoder(fable_client.message_outcome(b.answer_message({'date': None}, stop='refusal'),
                                                                      sent=True)), 'declined', 1),
                ('lost', b.DateCoder(ConnectionError('the connection was lost')), 'unknown', 1),
                ('no count', b.DateCoder(counted=None), 'busy', 0),
                ('disabled', None, 'unavailable', 0)):
            with self.subTest(name=name):
                enc = self.uploaded(UNLABELLED, batch=uuid.uuid4())
                patcher = mock.patch.object(fable_client, 'coder', return_value=coder)
                patcher.start()
                try:
                    self.assertEqual(self.run_date().result, {'date': 'needs_person', 'reason': reason})
                finally:
                    patcher.stop()
                self.assertEqual(self.read(enc).state, bulk.NEEDS_DATE)
                self.assertEqual(len(coder.sent) if coder else 0, sent)
        lost = Run.objects.get(state=Run.UNKNOWN)
        self.assertTrue(lost.sent)
        self.assertEqual(lost.purpose, bulk.DATE_READER)

    def test_a_read_already_sent_is_never_sent_again(self):
        enc = self.uploaded(UNLABELLED)
        Run.objects.create(encounter=enc, revision=enc.current_revision, provider='anthropic', adapter_version='x',
                           request_body={}, contexts=[], state=Run.UNKNOWN, sent=True, purpose=bulk.DATE_READER,
                           endpoint=fable_client.ENDPOINT)
        coder = self.use(b.DateCoder(b.answered({'date': '2026-09-15', 'quote': 'performed on 09/15/2026'})))
        self.assertEqual(self.run_date().result, {'date': 'needs_person', 'reason': 'sent_before'})
        self.assertEqual((coder.sent, coder.counts), ([], []))

    def test_a_standing_hold_sends_nothing(self):
        enc = self.uploaded(UNLABELLED)
        held = Run.objects.create(encounter=enc, revision=enc.current_revision, provider='anthropic', adapter_version='x',
                                  request_body={}, contexts=[], state=Run.FAILED, purpose=jobs.READER)
        models.InterpreterHold.objects.create(run=held, reason='auth', http_status=401)
        coder = self.use(b.DateCoder(b.answered({'date': '2026-09-15', 'quote': 'performed on 09/15/2026'})))
        self.assertEqual(self.run_date().result, {'date': 'needs_person', 'reason': 'hold'})
        self.assertEqual((coder.sent, coder.counts), ([], []))

    def test_an_account_refusal_sets_a_hold_as_the_coding_path_does(self):
        self.uploaded(UNLABELLED)
        refused = fable_client.Outcome(state='failed', sent=True, failure_kind=jobs.HOLD, http_status=401,
                                       error_type='authentication_error', hold='auth', error='refused (HTTP 401)')
        self.use(b.DateCoder(refused))
        self.assertEqual(self.run_date().result, {'date': 'needs_person', 'reason': 'hold'})
        self.assertTrue(jobs.standing_holds().exists())

    def test_the_ceiling_counts_the_worst_case_from_the_api_s_count(self):
        self.uploaded(UNLABELLED)
        coder = self.use(b.DateCoder(counted=10_000_000))
        self.assertEqual(self.run_date().result, {'date': 'needs_person', 'reason': 'ceiling'})
        self.assertEqual((len(coder.counts), coder.sent), (1, []))

    def test_a_stop_before_the_send_sends_nothing(self):
        enc = self.uploaded(UNLABELLED)
        coder = self.use(b.DateCoder(b.answered({'date': '2026-09-15', 'quote': 'performed on 09/15/2026'})))
        job = jobs.claim_next()
        models.Encounter.objects.filter(pk=enc.pk).update(stopped_at=timezone.now(), stopped_by=self.reviewer)
        self.assertEqual(jobs.run_job(job).result, {'date': 'needs_person', 'reason': 'stopped'})
        self.assertEqual(coder.sent, [])

    def test_no_free_provider_slot_queues_the_job_again_with_nothing_changed(self):
        enc = self.uploaded(UNLABELLED)
        self.use(b.DateCoder())
        with mock.patch.object(jobs, '_take_slot', side_effect=jobs.Requeue('every provider slot is in use')), \
                mock.patch.object(jobs.time, 'sleep'):
            job = self.run_date()
        self.assertEqual(job.state, Job.QUEUED)
        self.assertEqual(self.read(enc).state, bulk.READING)
        self.assertFalse(Run.objects.exists())

    def test_a_live_send_needs_the_synthetic_attestation_authority_and_a_reviewer(self):
        self.uploaded(UNLABELLED)
        coder = b.DateCoder(b.answered({'date': '2026-09-15', 'quote': 'performed on 09/15/2026'}))
        coder.mode = fable_client.LIVE
        self.use(coder)
        with override_settings(AUTHORIZATION_REF=''):
            self.assertEqual(self.run_date().result, {'date': 'needs_person', 'reason': 'unavailable'})
        self.assertEqual(coder.sent, [])

    def test_a_scanned_page_with_no_text_needs_the_api_s_own_citation(self):
        enc = self.uploaded(b.blank_pdf())
        self.use(b.DateCoder(b.answered({'date': '2026-09-15', 'quote': 'Date of service 09/15/2026'})))
        self.assertEqual(self.run_date().result, {'date': 'needs_person', 'reason': 'quote_not_found'})
        enc2 = self.uploaded(b.blank_pdf(), batch=uuid.uuid4())
        self.use(b.DateCoder(b.answered({'date': '2026-09-15', 'quote': 'Date of service 09/15/2026'},
                                        cite='Date of service 09/15/2026')))
        self.assertEqual(self.run_date().result, {'date': 'settled', 'source': bulk.READ})
        self.assertEqual(self.read(enc2).user_values['service_date'], '2026-09-15')
        self.assertEqual(self.read(enc).state, bulk.NEEDS_DATE)


def operator_spending():
    from studio import console
    return console.spending(range_='all')


# --- the person ------------------------------------------------------------------------------------------------------

class ConfirmTests(BulkCase):
    def waiting(self, data=UNLABELLED, **kwargs):
        enc = self.uploaded(data, batch=uuid.uuid4(), **kwargs)
        self.use(b.DateCoder(b.answered({'date': None, 'quote': None, 'page': None})))
        self.run_date()
        self.assertEqual(self.read(enc).state, bulk.NEEDS_DATE)
        return enc

    def test_a_person_s_date_settles_it_and_starts_round_1(self):
        enc = self.waiting(insurance='unknown')
        response = self.confirm([{'id': str(enc.pk), 'service_date': '2026-09-15'}])
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()['results'], [{'id': str(enc.pk), 'outcome': 'started'}])
        enc = self.read(enc)
        self.assertEqual((enc.user_values['service_date'], enc.state), ('2026-09-15', state.PROCESSING))
        read = enc.user_values[bulk.DATE_READ_KEY]
        self.assertEqual((read['source'], read['by']), (bulk.PERSON, str(self.reviewer.pk)))
        round_ = state.latest_round(enc)
        self.assertEqual((round_.number, round_.context['service_date'], round_.context['insurance']),
                         (1, '2026-09-15', 'unknown'))
        self.assertEqual(models.AuditEvent.objects.filter(encounter=enc, event=bulk.READ_EVENT,
                                                          actor=self.reviewer).count(), 1)

    def test_each_item_is_judged_on_its_own(self):
        first, second, third = self.waiting(), self.waiting(), self.waiting()
        later = (dates.today_utc() + timedelta(days=7)).isoformat()  # never a fixed date: the window moves with today
        other_enc = self.waiting()
        models.Encounter.objects.filter(pk=other_enc.pk).update(workspace=self.other_ws)
        settled = self.uploaded(LABELLED, batch=uuid.uuid4())
        results = self.confirm([
            {'id': str(first.pk), 'service_date': later},  # later than tomorrow
            {'id': str(second.pk), 'service_date': '1999-12-31'},
            {'id': str(third.pk), 'service_date': '2026-02-30'},
            {'id': str(other_enc.pk), 'service_date': '2026-09-15'},  # another practice's: as one not waiting
            {'id': str(settled.pk), 'service_date': '2026-09-15'},  # reading, not waiting for a person
        ]).json()['results']
        self.assertEqual([item['outcome'] for item in results], ['refused'] * 5)
        self.assertEqual([item['error'] for item in results],
                         [bulk.ERRORS['future'], bulk.ERRORS['early'], bulk.ERRORS['date'], bulk.ERRORS['not_waiting'],
                          bulk.ERRORS['not_waiting']])
        self.assertFalse(Round.objects.exists())

    def test_the_body_is_refused_for_its_shape_before_anything_is_read(self):
        enc = self.waiting()
        for body in ({}, {'items': []}, {'items': [{'id': 'x', 'service_date': '2026-09-15'}]},
                     {'items': [{'id': str(enc.pk)}]}, {'items': [{'id': str(enc.pk), 'leave_out': 'yes'}]},
                     {'items': [{'id': str(enc.pk), 'service_date': '2026-09-15', 'leave_out': True}]},
                     {'items': [{'id': str(enc.pk), 'service_date': '2026-09-15'}] * 2},
                     {'items': [{'id': str(uuid.uuid4()), 'leave_out': True}] * 1 +
                      [{'id': str(uuid.uuid4()), 'leave_out': True} for _ in range(bulk.CONFIRM_LIMIT)]}):
            with self.subTest(body=str(body)[:60]):
                response = self.client.post('/api/bulk/dates', data=json.dumps(body), content_type='application/json')
                self.assertEqual(response.status_code, 400)
        self.assertEqual(self.client_for(self.viewer).post(
            '/api/bulk/dates', data=json.dumps({'items': [{'id': str(enc.pk), 'leave_out': True}]}),
            content_type='application/json').status_code, 403)
        self.assertEqual(self.read(enc).state, bulk.NEEDS_DATE)

    def test_leaving_a_file_out_never_codes_it(self):
        enc = self.waiting()
        results = self.confirm([{'id': str(enc.pk), 'leave_out': True}]).json()['results']
        self.assertEqual(results, [{'id': str(enc.pk), 'outcome': 'left_out'}])
        enc = self.read(enc)
        self.assertEqual(enc.state, bulk.LEFT_OUT)
        self.assertEqual(models.AuditEvent.objects.filter(encounter=enc, event=bulk.LEFT_OUT_EVENT).count(), 1)
        again = self.confirm([{'id': str(enc.pk), 'service_date': '2026-09-15'}]).json()['results']
        self.assertEqual(again[0]['outcome'], 'refused')
        retry = self.client.post(f'/api/encounters/{enc.pk}/retry')
        self.assertEqual((retry.status_code, retry.json()['error']), (409, bulk.RETRY_REFUSED[bulk.LEFT_OUT]))
        self.assertFalse(Round.objects.filter(encounter=enc).exists())

    def test_review_again_never_codes_a_document_waiting_for_its_date(self):
        waiting = self.waiting()
        reading = self.uploaded(UNLABELLED)
        retry = self.client.post(f'/api/encounters/{reading.pk}/retry')
        self.assertEqual((retry.status_code, retry.json()['error']), (409, bulk.RETRY_REFUSED[bulk.READING]))
        retry = self.client.post(f'/api/encounters/{waiting.pk}/retry')
        self.assertEqual((retry.status_code, retry.json()['error']), (409, bulk.RETRY_REFUSED[bulk.NEEDS_DATE]))
        self.assertFalse(Round.objects.filter(encounter=waiting).exists())
        payload = self.client.get(f'/api/encounters/{waiting.pk}').json()
        self.assertFalse(payload['progress']['can_retry'])

    def test_a_closed_practice_s_waiting_document_is_not_started(self):
        enc = self.waiting()
        models.Workspace.objects.filter(pk=self.ws.pk).update(closed_at=timezone.now())
        results = self.confirm([{'id': str(enc.pk), 'service_date': '2026-09-15'}]).json()['results']
        self.assertEqual(results[0], {'id': str(enc.pk), 'outcome': 'refused', 'error': jobs.CLOSED_MESSAGE})


class SweepTests(BulkCase):
    def test_a_document_reading_with_no_date_job_left_waits_for_a_person(self):
        stopped = self.uploaded(UNLABELLED)
        jobs.stop_encounter(stopped, self.reviewer)  # a member's Stop cancels its queued date job
        expired = self.uploaded(UNLABELLED, batch=uuid.uuid4())
        Job.objects.filter(encounter=expired).update(deadline_at=timezone.now() - timedelta(minutes=1))
        self.assertEqual(jobs.claim_next(), Job.objects.get(encounter=expired))  # claimed and cancelled: expired
        running = self.uploaded(UNLABELLED, batch=uuid.uuid4())
        self.assertEqual(maintenance.bulk_sweep(), 2)
        self.assertEqual([self.read(enc).state for enc in (stopped, expired, running)],
                         [bulk.NEEDS_DATE, bulk.NEEDS_DATE, bulk.READING])
        self.assertEqual(self.date_read(stopped)['reason'], 'not_run')

    def test_the_tick_runs_the_sweep_and_a_failure_never_stops_it(self):
        with mock.patch.object(bulk, 'sweep', side_effect=RuntimeError('synthetic')) as sweep, \
                mock.patch.object(maintenance, 'run_due', return_value={}):
            maintenance.tick({})
        sweep.assert_called_once_with()


# --- billing: the hold from the upload, and the batch that stops where funds stop ------------------------------------

@override_settings(BILLING='enforce')
class BillingTests(BulkCase):
    def pay(self, cents):
        account = billing.account_for(self.ws, create=True)
        operator_user = f.user('synthetic-billing-operator')
        return billing.record_payment(account, amount_cents=cents, paid_by=billing.CHECK, reference='Check 1001',
                                      received_on=timezone.now().date(), requested_by='Dr Synthetic, by phone',
                                      by=operator_user, nonce=str(uuid.uuid4()))

    def figures(self):
        return billing.figures(billing.account_for(self.ws))

    def test_the_batch_admits_files_until_funds_stop_then_stops_and_stores_nothing_more(self):
        self.pay(4000)  # $40 paid: a credit limit of $40, so $80 is available - ten documents at $8
        answers = [self.upload(b.note(f'DOS: 09/{10 + i}/2026')) for i in range(12)]
        self.assertEqual([answer.status_code for answer in answers], [201] * 10 + [409, 409])
        refused = answers[10].json()
        self.assertEqual((refused['error'], refused['details']), (billing.UPLOAD_PAUSED_FUNDS_MEMBER,
                                                                 {'billing': billing.NO_FUNDS}))
        self.assertEqual(models.Encounter.objects.count(), 10)
        self.assertEqual(models.BillableDocument.objects.count(), 10)
        figures = self.figures()
        self.assertEqual((figures.held_cents, figures.available_cents, figures.paused), (8000, 0, billing.NO_FUNDS))

    def test_a_document_waiting_for_its_date_holds_its_price_until_it_is_left_out(self):
        self.pay(4000)
        enc = self.uploaded(UNLABELLED)
        self.assertEqual(self.figures().held_cents, 800)  # held from its upload, with no round yet
        self.use(b.DateCoder(b.answered({'date': None, 'quote': None, 'page': None})))
        self.run_date()
        self.assertEqual((self.read(enc).state, self.figures().held_cents), (bulk.NEEDS_DATE, 800))
        self.confirm([{'id': str(enc.pk), 'leave_out': True}])
        self.assertEqual(self.figures().held_cents, 0)
        self.assertFalse(models.LedgerEntry.objects.filter(encounter=enc).exists())  # never charged

    def test_the_hold_runs_on_into_round_1_and_the_charge_is_its_own(self):
        self.pay(4000)
        enc = self.uploaded(LABELLED)
        self.use(b.DateCoder())
        self.run_date()
        self.assertEqual((state.latest_round(enc).state, self.figures().held_cents), (Round.QUEUED, 800))

    def test_a_start_billing_refuses_waits_for_the_person_with_the_date_found(self):
        self.pay(4000)
        enc = self.uploaded(LABELLED)
        refusal = billing.Refused(billing.RESTART_PAUSED, code=billing.BILL_OVERDUE)
        with mock.patch.object(billing, 'restart_guard', side_effect=refusal):
            self.assertEqual(self.run_date().result, {'date': 'needs_person', 'reason': 'billing'})
        enc = self.read(enc)
        self.assertEqual(enc.state, bulk.NEEDS_DATE)
        self.assertEqual(enc.user_values[bulk.DATE_READ_KEY]['suggested'],
                         {'date': '2026-09-14', 'quote': 'DOS: 09/14/2026', 'page': None})
        self.assertFalse(Round.objects.filter(encounter=enc).exists())
        self.assertEqual(Job.objects.get(encounter=enc).state, Job.SUCCEEDED)  # its stage ended, waiting for a person

    def test_the_round_1_start_runs_inside_the_restart_guard(self):
        self.pay(4000)
        enc = self.uploaded(LABELLED)
        seen = []
        real = billing.restart_guard

        def recording(encounter):
            seen.append(str(encounter.pk))
            return real(encounter)
        with mock.patch.object(billing, 'restart_guard', side_effect=recording):
            self.use(b.DateCoder())
            self.run_date()
        self.assertEqual(seen, [str(enc.pk)])


# --- what the customer reads -------------------------------------------------------------------------------------------

class CustomerTests(BulkCase):
    def test_a_waiting_document_shows_its_own_state_sentence_and_blockers(self):
        enc = self.uploaded(UNLABELLED)
        reading = self.client.get(f'/api/encounters/{enc.pk}').json()
        self.assertEqual((reading['state'], reading['state_label']), (bulk.READING, bulk.LABELS[bulk.READING]))
        self.assertEqual((reading['progress']['phase'], reading['progress']['busy'], reading['progress']['message']),
                         ('queued', True, bulk.MESSAGES[bulk.READING]))
        self.assertEqual([reading['progress'][key] for key in ('can_stop', 'can_resume', 'can_retry')], [False] * 3)
        self.assertEqual(reading['readiness'], {'draft': False, 'approved': False,
                                                'blockers': [bulk.BLOCKERS[bulk.READING]]})
        self.use(b.DateCoder(b.answered({'date': None, 'quote': None, 'page': None})))
        self.run_date()
        waiting = self.client.get(f'/api/encounters/{enc.pk}').json()
        self.assertEqual((waiting['state'], waiting['progress']['phase'], waiting['progress']['busy']),
                         (bulk.NEEDS_DATE, 'earlier', False))
        rows = self.client.get('/api/encounters').json()['encounters']
        self.assertEqual([(row['state'], row['state_label']) for row in rows],
                         [(bulk.NEEDS_DATE, bulk.LABELS[bulk.NEEDS_DATE])])

    def test_the_list_of_bulk_documents_is_the_practice_s_own_and_recorded_before_it_is_served(self):
        waiting = self.uploaded(UNLABELLED)
        self.use(b.DateCoder(b.answered({'date': None, 'quote': None, 'page': None})))
        self.run_date()
        settled = self.uploaded(LABELLED)
        self.run_date()
        self.uploaded(LABELLED, client=self.client_for(self.outsider))  # another practice's batch, same id
        listing = self.client.get('/api/bulk')
        self.assertEqual(listing.status_code, 200)
        body = listing.json()
        self.assertEqual([row['id'] for row in body['documents']], [str(waiting.pk)])
        self.assertEqual((body['needs_date'], body['workspace']), (1, str(self.ws.pk)))
        row = body['documents'][0]
        self.assertEqual((row['state'], row['date']['reason'], row['date']['source']), (bulk.NEEDS_DATE, 'no_date', None))
        record = models.AccessRecord.objects.filter(view='member.list').latest('created_at')
        self.assertEqual((record.encounter_ids, record.filters), ([str(waiting.pk)], {'list': 'bulk'}))
        batch = self.client.get(f'/api/bulk?batch={self.batch}').json()
        self.assertEqual([row['id'] for row in batch['documents']], [str(waiting.pk), str(settled.pk)])
        self.assertEqual(batch['documents'][1]['state'], state.PROCESSING)
        self.assertEqual(batch['documents'][1]['date'], {'source': bulk.LABEL, 'quote': 'DOS: 09/14/2026', 'page': None,
                                                         'reason': None, 'found': [], 'suggested': None})
        for bad in ('?batch=x', f'?batch={self.batch}&batch={self.batch}'):
            with self.subTest(query=bad):
                self.assertEqual(self.client.get(f'/api/bulk{bad}').status_code, 400)

    def test_reading_the_list_moves_a_document_left_reading_to_wait_for_a_person(self):
        enc = self.uploaded(UNLABELLED)
        Job.objects.filter(encounter=enc).update(state=Job.CANCELLED)
        rows = self.client.get('/api/bulk').json()['documents']
        self.assertEqual([(row['id'], row['state']) for row in rows], [(str(enc.pk), bulk.NEEDS_DATE)])


class ContractTests(BulkCase):
    def test_the_bulk_states_and_their_labels_are_the_contract_file_s(self):
        contract = r.scan_customer().CONTRACT
        self.assertEqual(contract['vocabulary']['bulk_states'], bulk.LABELS)
        self.assertEqual(contract['types']['state']['enum'][-3:], list(bulk.STATES))
        self.assertEqual(list(customer.COUNT_STATES), list(contract['vocabulary']['states']))  # the counts keep nine

    def test_a_waiting_document_and_its_row_hold_to_the_contract(self):
        sc = r.scan_customer()
        enc = self.uploaded(UNLABELLED)
        payload = self.client.get(f'/api/encounters/{enc.pk}').json()
        self.assertEqual(sc.shape_problems(payload, sc.CONTRACT['encounter']), [])
        listing = self.client.get('/api/encounters').json()
        self.assertEqual(sc.shape_problems(listing, sc.CONTRACT['list']), [])
        session = self.client.get('/api/session').json()
        self.assertEqual(sc.shape_problems(session, sc.CONTRACT['session']), [])
        self.assertEqual(session['counts']['states']['earlier'], 1)  # counted among those with no round, as recorded


class OperatorTests(BulkCase):
    def test_the_console_names_the_date_read_and_the_waiting_state(self):
        enc = self.uploaded(UNLABELLED)
        self.use(b.DateCoder(b.answered({'date': None, 'quote': None, 'page': None})))
        self.run_date()
        view = operator.encounter_view(self.read(enc))
        self.assertEqual(view['state_label'], bulk.LABELS[bulk.NEEDS_DATE])
        self.assertEqual([item['role'] for item in view['date_runs']], ['Date of service read'])
        self.assertEqual(operator.RUN_LABELS[bulk.DATE_READER], 'Date of service read')

    def test_the_console_list_labels_a_waiting_document_from_its_state_alone(self):
        enc = self.uploaded(UNLABELLED)
        listed = models.Encounter.objects.defer('title', 'user_values').get(pk=enc.pk)  # as the list reads it
        with self.assertNumQueries(0):
            self.assertEqual(operator.no_round_label(listed), bulk.LABELS[bulk.READING])
        earlier = models.Encounter.objects.create(workspace=self.ws, title='Synthetic earlier review',
                                                  created_by=self.reviewer, user_values={})
        self.assertEqual(operator.no_round_label(earlier), 'Earlier review')


class RefutationTests(BulkCase):
    def test_r5_a_stop_asked_for_while_the_date_is_read_is_kept_and_nothing_is_coded(self):
        enc = self.uploaded(UNLABELLED)

        def stop_while_sending(request):  # a member's Stop lands while the read is in flight
            jobs.stop_encounter(models.Encounter.objects.get(pk=enc.pk), self.reviewer)
            return b.answered({'date': '2026-09-15', 'quote': 'performed on 09/15/2026'},
                              cite='The procedure was performed on 09/15/2026.')
        self.use(b.DateCoder(stop_while_sending))
        job = self.run_date()
        enc = self.read(enc)
        self.assertFalse(Round.objects.filter(encounter=enc).exists())  # was round 1 queued, the Stop lifted
        self.assertIsNotNone(enc.stopped_at)
        self.assertEqual((enc.state, job.result), (bulk.NEEDS_DATE, {'date': 'needs_person', 'reason': 'stopped'}))
        self.assertEqual(enc.user_values[bulk.DATE_READ_KEY]['suggested']['date'], '2026-09-15')  # offered, not used
        # the person's own date still starts it
        results = self.confirm([{'id': str(enc.pk), 'service_date': '2026-09-15'}]).json()['results']
        self.assertEqual(results, [{'id': str(enc.pk), 'outcome': 'started'}])
        self.assertEqual(state.latest_round(enc).number, 1)
