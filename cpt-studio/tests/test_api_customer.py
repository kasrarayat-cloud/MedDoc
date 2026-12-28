"""The customer API (BUILD-SPEC 6; client contract customer-2026-12-31): the contract's keys exactly (held to
ops/verification/customer-contract.json by the shipped reader, ops/scan_customer.py, and to the spec's own key lists),
the export pairs a request may name (exports.makes: a draft or approved PDF since the owner's direction of 2026-11-21, and
the approved report's Excel file, D437; one sentence refusing any other; the contract's fmt still lists csv and txt for
the exports stored before 2026-11-21),
tenancy (404 outside the membership), the reviewer gate, answers starting a new round with every answer so far, the
vendor-name scan over every customer JSON response, the in-page view's headers, a Word document's converted view, the
earlier review (an encounter with no round), the upload with its insurance, and the display hygiene. Synthetic data only;
nothing reaches the network."""
import hashlib
import json
import os
import subprocess
import sys
from unittest import mock

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.utils import timezone

from dictation import printzone
from studio import api, client_contract, customer, decisions, exports, jobs, models, pagecheck, state, storage
from studio.fable import document as fable_document
from tests.support import coding as f
from tests.support import rounds as r

Round = models.CodingRound
SESSION_KEYS = {'user', 'workspace', 'role', 'can_review', 'can_manage_team', 'acknowledgement', 'counts',
                'diagnosis_acknowledgement',  # release 3 (R3-15)
                'billing'}  # release 4 (lane S0): null while billing is off
ROW_KEYS = {'id', 'title', 'state', 'state_label', 'service_date', 'insurance', 'created_at', 'kind', 'opens_pdf'}
# release 2 (R2-19, R2-24): one page, its next cursor, the list's total, and the practice it was read in (I1-2)
LIST_KEYS = {'encounters', 'next', 'total', 'workspace'}
ENCOUNTER_KEYS = {'id', 'title', 'created_at', 'updated_at', 'state', 'state_label', 'permissions', 'document',
                  'context', 'progress', 'round', 'codes', 'questions', 'answers', 'notes', 'readiness', 'reports',
                  'activity',
                  'diagnoses', 'service_date_corrected', 'can_correct_date',  # release 3 (R3-15): always present
                  'date_read'}  # where the date of a batch's document (D630), or one read, came from; else null
# BUILD-SPEC 6's document keys, the two the fix pass added (view_media_type, converted), and release 2's
# view_conversion (integrated refutation rounds 1 and 2, viewer-0 and viewer-1: the stored conversion a Word document's
# view serves)
DOCUMENT_KEYS = {'name', 'media_type', 'size', 'kind', 'original_url', 'view_url', 'view_media_type', 'converted',
                 'view_conversion',
                 'page_check'}  # release 4.5: the page check of the round shown, null when it has none
PROGRESS_KEYS = {'phase', 'busy', 'started_at', 'finished_at', 'server_time', 'message', 'can_stop', 'can_resume',
                 'can_retry', 'error'}
CODE_KEYS = {'line', 'code', 'units', 'modifiers', 'status', 'status_label', 'reason', 'second_check', 'question',
             'quotes', 'decision', 'allowed_actions',
             'diagnoses', 'second_check_diagnoses', 'reference',  # release 3 (R3-15, D-X-74): always present
             'page_note',  # release 4.5: the line's note on its quotes' pages, null where none
             # the anesthesia build's S6: the line's anesthesia details, the second check's where they differ, CMS's
             # base units of its code - null on every line of any other round
             'anesthesia', 'second_check_anesthesia', 'base_units'}
QUESTION_KEYS = {'id', 'text', 'codes', 'lines', 'found'}
DOCX_BYTES = b'PK\x03\x04 synthetic word bytes, never opened by the tests'
CONVERTED = b'%PDF-1.7\n% the synthetic conversion of a Word file\n%%EOF\n'


class ApiCase(r.CustomerCase, TestCase):
    def setUp(self):
        super().setUp()
        self.sc = r.scan_customer()
        self.client = self.client_for(self.reviewer)

    def get_json(self, url, client=None, status=200):
        response = (client or self.client).get(url)
        self.assertEqual(response.status_code, status, response.content[:400])
        self.assertEqual(response['Cache-Control'], 'no-store')
        return response.json()

    def post_json(self, url, body=None, client=None):
        return (client or self.client).post(url, data=json.dumps(body or {}), content_type='application/json')

    def assert_contract(self, payload, schema):
        self.assertEqual(self.sc.shape_problems(payload, self.sc.CONTRACT[schema]), [])

    def assert_clean(self, response):
        """No hard hit of the shared denylist in a customer JSON response's body or headers."""
        hits = self.sc.scan_headers(dict(response.items()), self.sc.scan_context(), 'response')
        if response.get('Content-Type', '').startswith('application/json'):
            self.sc.scan_json(response.json(), self.sc.scan_context(), hits=hits)
        self.assertEqual([hit for hit in hits if hit['severity'] == 'hard'], [])


class ContractTests(ApiCase):
    def test_the_session_list_and_encounter_carry_exactly_the_contracts_keys(self):
        done = self.done()
        queued = self.started(title='Queued note', pdf=False)
        session = self.get_json('/api/session')
        self.assertEqual(set(session), SESSION_KEYS)
        self.assert_contract(session, 'session')
        self.assertEqual(session['acknowledgement'], decisions.ACKNOWLEDGEMENTS['human'])
        # release 4 (lane SV; CONTRACT J7): the counts add the documents by state, here one coded and asking, one queued
        self.assertEqual(session['counts'], {'documents': 2, 'queue': 1, 'states': {
            **dict.fromkeys(customer.COUNT_STATES, 0), 'awaiting_answer': 1, 'processing': 1}})
        listing = self.get_json('/api/encounters')
        self.assert_contract(listing, 'list')
        self.assertEqual(set(listing), LIST_KEYS)
        self.assertEqual((listing['next'], listing['total']), (None, 2))  # the whole list on its first page
        self.assertEqual([row['id'] for row in listing['encounters']], [str(queued.pk), str(done.pk)])
        self.assertEqual(set(listing['encounters'][0]), ROW_KEYS)
        self.assertEqual([row['opens_pdf'] for row in listing['encounters']], [False, True])  # a paste; a small PDF
        self.assertEqual((listing['encounters'][0]['kind'], listing['encounters'][1]['kind']), ('paste', 'upload'))
        self.assertEqual(listing['encounters'][1]['insurance'], 'medicare')
        for enc in (done, queued):
            payload = self.get_json(f'/api/encounters/{enc.pk}')
            self.assertEqual(set(payload), ENCOUNTER_KEYS)
            self.assertEqual(set(payload['document']), DOCUMENT_KEYS)
            self.assertEqual(set(payload['progress']), PROGRESS_KEYS)
            self.assert_contract(payload, 'encounter')
        payload = self.get_json(f'/api/encounters/{done.pk}')
        self.assertEqual(set(payload['codes'][0]), CODE_KEYS)
        self.assertEqual(set(payload['questions'][0]), QUESTION_KEYS)

    def test_the_pdf_and_the_approved_excel_file_are_made_and_each_export_is_listed_as_the_contract_has_it(self):
        """A request may name a draft or approved PDF (owner direction 2026-11-21: no more TXT or CSV) or the approved
        report's Excel file (D437; exports.makes); the contract's report fmt also lists csv and txt, the formats of
        exports stored before 2026-11-21 (listed and served as stored: tests/test_exports.py); each export the page
        lists holds to the contract, and any other pair - a draft spreadsheet, TXT and CSV included - is refused with
        one sentence."""
        report = self.sc.CONTRACT['types']['report']['keys']
        self.assertEqual(exports.FORMATS, ('pdf', 'xlsx'))
        self.assertEqual(exports.MADE, {'draft': ('pdf',), 'approved': ('pdf', 'xlsx')})
        self.assertEqual(set(report['fmt']['enum']), {'pdf', 'csv', 'txt', 'xlsx'})
        self.assertLessEqual(set(exports.FORMATS), set(report['fmt']['enum']))
        enc = self.done()
        self.assertEqual(self.decide(enc, 'L1', '45385', 'approve').status_code, 201)
        made = []
        for kind, fmt in (('draft', 'pdf'), ('approved', 'pdf'), ('approved', 'xlsx')):
            response = self.post_json(f'/api/encounters/{enc.pk}/reports', {'kind': kind, 'fmt': fmt, 'round': 1})
            self.assertEqual(response.status_code, 201, response.content)
            self.assert_clean(response)
            self.assertEqual(self.sc.shape_problems(response.json(), {'ref': 'report'}), [])
            made.append((response.json()['kind'], response.json()['fmt']))
        payload = self.get_json(f'/api/encounters/{enc.pk}')
        self.assert_contract(payload, 'encounter')
        self.assertEqual(sorted((item['kind'], item['fmt']) for item in payload['reports']), sorted(made))
        for fmt in ('txt', 'csv', 'docx', 'PDF', 'xlsx', None):
            with self.subTest(fmt=fmt):
                refused = self.post_json(f'/api/encounters/{enc.pk}/reports', {'kind': 'draft', 'fmt': fmt, 'round': 1})
                self.assertEqual((refused.status_code, refused.json()['error']),
                                 (400, 'Choose a draft or an approved PDF report, or the approved Excel file.'))
        self.assertEqual(models.ExportArtifact.objects.filter(encounter=enc).count(), 3)

    def test_a_done_round_reads_as_its_codes_questions_quotes_and_notes(self):
        enc = self.done()
        payload = self.get_json(f'/api/encounters/{enc.pk}')
        self.assertEqual((payload['state'], payload['state_label']), ('awaiting_answer', 'Questions for you'))
        self.assertEqual(payload['progress']['phase'], 'done')
        self.assertEqual(payload['round'], {'number': 1, 'trigger': 'upload',
                                            'finished_at': payload['progress']['finished_at'], 'automatic': False,
                                            'found_used': 0,
                                            'icd10': False, 'date_correction': False})  # release 4 (lane SV, J7)
        codes = {code['code']: code for code in payload['codes']}
        self.assertEqual([(code['line'], code['code']) for code in payload['codes']],
                         [('L1', '45385'), ('L2', '45380'), ('L3', '43239'), ('L4', '43251'), ('M1', '45378')])
        self.assertEqual({code: row['status'] for code, row in codes.items()},
                         {'45385': 'ready', '45380': 'needs_answer', '43239': 'needs_review', '43251': 'not_supported',
                          '45378': 'needs_review'})
        self.assertEqual(codes['45385']['status_label'], 'Ready for approval')
        self.assertEqual(codes['45385']['allowed_actions'], ['approve', 'reject'])
        self.assertEqual(codes['43239']['allowed_actions'], ['approve', 'reject'])
        self.assertEqual(codes['45380']['allowed_actions'], [])
        self.assertEqual(codes['43251']['allowed_actions'], [])
        self.assertEqual(codes['43239']['second_check'], {'agrees': False, 'reason': 'The biopsy site is not stated.'})
        self.assertEqual(codes['45378']['second_check'], {
            'agrees': None, 'reason': 'The second check found this code and listed it as ready for approval; it needs '
                                      'your review.'})
        self.assertEqual(codes['45380']['question'], 'Was a biopsy taken from a separate site?')
        # quotes are the API's citations (the reader's on page 1, then the checker's on page 2), each passage once
        self.assertEqual(codes['45385']['quotes'], [{'text': 'removed by cold snare', 'page': 1},
                                                    {'text': 'cold snare', 'page': 2}])
        self.assertEqual([q['text'] for q in payload['questions']],
                         ['Was a biopsy taken from a separate site?',
                          'Which site was biopsied during the upper endoscopy?'])
        round_ = state.latest_round(enc)
        self.assertEqual(payload['questions'][0]['id'], decisions.question_id(round_, round_.questions[0]))
        self.assertEqual((payload['questions'][0]['codes'], payload['questions'][0]['lines']), (['45380'], ['L2']))
        self.assertEqual((payload['questions'][1]['codes'], payload['questions'][1]['lines']), (['43239'], ['L3']))
        self.assertEqual(payload['notes'], ['The note is not signed.'])
        self.assertEqual(payload['readiness'], {'draft': True, 'approved': False,
                                                'blockers': ['No code has been approved.']})
        self.assertEqual(payload['document'], {
            'name': 'synthetic-note.pdf', 'media_type': 'application/pdf', 'size': len(f.PDF_BYTES), 'kind': 'upload',
            'original_url': f'/api/encounters/{enc.pk}/original',
            'view_url': f'/api/encounters/{enc.pk}/original?view=1', 'view_media_type': 'application/pdf',
            'converted': False, 'view_conversion': None,
            # release 4.5: the page check the coding stage made of the round's PDF - these test bytes open in no reader
            'page_check': {'state': 'not_checked', 'pages': None, 'warnings': [],
                           'text': 'CPT Studio could not look at these pages for scans or hidden text (the file could '
                                   'not be read). Compare the quotes with the document before approving.'}})
        self.assertEqual(payload['context'], {'service_date': '2026-11-02', 'insurance': 'medicare'})
        self.assertEqual([item['text'] for item in payload['activity']],
                         [f'Uploaded by {self.reviewer.label()}.', 'Coding review 1 finished with 2 questions.'])

    def test_a_code_with_no_citation_shows_its_evidence_quotes(self):
        enc = self.encounter()
        r.write_round(enc, codes=[r.row('45385', 'ready', evidence=[{'quote': 'snare', 'page': 3},
                                                                     {'quote': 'snare', 'page': 3}])],
                      citations={'L2': [{'text': 'elsewhere', 'page': 1, 'source': 'reader'}],
                                 '45385': [{'text': 'filed under a code, not a line', 'page': 1, 'source': 'reader'}]})
        payload = self.get_json(f'/api/encounters/{enc.pk}')
        self.assertEqual(payload['codes'][0]['quotes'], [{'text': 'snare', 'page': 3}])

    def test_processing_failed_and_stopped_rounds_have_no_codes_and_say_what_can_be_done(self):
        enc = self.started()
        payload = self.get_json(f'/api/encounters/{enc.pk}')
        self.assertEqual((payload['state'], payload['progress']['phase'], payload['progress']['busy']),
                         ('processing', 'queued', True))
        self.assertTrue(payload['progress']['can_stop'])
        self.assertEqual(payload['readiness']['blockers'], ['The coding review has not finished.'])
        round_ = state.latest_round(enc)
        Round.objects.filter(pk=round_.pk).update(state=Round.RUNNING, reader_result={'codes': []})
        self.assertEqual(self.get_json(f'/api/encounters/{enc.pk}')['progress']['phase'], 'checking')
        Round.objects.filter(pk=round_.pk).update(state=Round.RUNNING, reader_result=None)
        self.assertEqual(self.get_json(f'/api/encounters/{enc.pk}')['progress']['phase'], 'reading')
        self.assertEqual(self.post_json(f'/api/encounters/{enc.pk}/stop').status_code, 200)
        payload = self.get_json(f'/api/encounters/{enc.pk}')
        self.assertEqual((payload['state'], payload['progress']['phase']), ('stopped', 'stopped'))
        self.assertTrue(payload['progress']['can_resume'])
        self.assertEqual(payload['codes'], [])
        self.assert_contract(payload, 'encounter')
        self.assertEqual(self.post_json(f'/api/encounters/{enc.pk}/resume').status_code, 201)
        self.assertEqual(self.get_json(f'/api/encounters/{enc.pk}')['progress']['phase'], 'queued')
        failed = self.encounter(title='Failed note')
        r.write_round(failed, state_=Round.FAILED, failure_kind='busy', error=jobs.FAILURE_TEXT['busy'])
        payload = self.get_json(f'/api/encounters/{failed.pk}')
        self.assertEqual((payload['state'], payload['progress']['phase']), ('failed', 'failed'))
        self.assertEqual(payload['progress']['error'], {'text': 'The coding service is busy. Try again in a few minutes.'})
        self.assertTrue(payload['progress']['can_retry'])
        self.assertEqual(payload['readiness']['blockers'], ['The coding review could not finish.'])
        self.assert_contract(payload, 'encounter')

    def test_a_failure_at_the_spending_ceiling_is_not_offered_again(self):
        enc = self.encounter()
        r.write_round(enc, state_=Round.FAILED, failure_kind='ceiling', error=jobs.FAILURE_TEXT['ceiling'])
        self.assertFalse(self.get_json(f'/api/encounters/{enc.pk}')['progress']['can_retry'])
        response = self.post_json(f'/api/encounters/{enc.pk}/retry')
        self.assertEqual((response.status_code, response.json()['error']),
                         (409, 'This document reached its spending limit.'))

    def test_an_outdated_page_and_a_signed_out_caller_are_refused(self):
        for earlier in ('customer-2026-11-13', 'customer-2026-11-20', 'customer-2026-11-21'):
            response = self.client.get('/api/session', HTTP_X_CPT_STUDIO_CLIENT=earlier)
            self.assertEqual((response.status_code, response.json()), (409, client_contract.OUTDATED))
        self.assertEqual(Client().get('/api/session').status_code, 401)
        self.assertEqual(client_contract.VERSION, 'customer-2026-12-31')

    def test_the_session_names_the_practices_time_zone(self):  # DA-27
        def zone():
            return self.get_json('/api/session')['workspace']['time_zone']
        self.assertEqual(zone(), 'America/Los_Angeles')  # none chosen: the site's
        models.Workspace.objects.filter(pk=self.ws.pk).update(time_zone='America/New_York')
        with CaptureQueriesContext(connection) as seen:
            self.assertEqual(zone(), 'America/New_York')
        self.assertFalse([q['sql'] for q in seen.captured_queries if 'FROM "studio_workspace"' in q['sql']],
                         'read with the membership\'s own row, no statement more')


class TenancyAndRoleTests(ApiCase):
    def test_every_customer_url_of_another_workspace_answers_404(self):
        enc = self.done()
        export = self.post_json(f'/api/encounters/{enc.pk}/reports', {'kind': 'draft', 'fmt': 'pdf', 'round': 1}).json()
        outsider = self.client_for(self.outsider)
        for url in (f'/api/encounters/{enc.pk}', f'/api/encounters/{enc.pk}/original',
                    f'/api/encounters/{enc.pk}/original?view=1', export['download_url']):
            with self.subTest(url=url):
                self.assertEqual(outsider.get(url).status_code, 404)
        for action in ('answers', 'decisions', 'stop', 'resume', 'retry', 'reports'):
            with self.subTest(action=action):
                response = self.post_json(f'/api/encounters/{enc.pk}/{action}', {}, client=outsider)
                self.assertEqual(response.status_code, 404)
        self.assertNotIn(str(enc.pk), json.dumps(self.get_json('/api/encounters', client=outsider)))

    def test_every_change_needs_the_csrf_token(self):
        enc = self.done()
        strict = self.client_for(self.reviewer, enforce_csrf_checks=True)
        for action in ('answers', 'decisions', 'stop', 'resume', 'retry', 'reports'):
            with self.subTest(action=action):
                self.assertEqual(self.post_json(f'/api/encounters/{enc.pk}/{action}', {}, client=strict).status_code,
                                 403)
        self.assertEqual(strict.post('/api/encounters', {'text': f.NOTE, 'synthetic_attestation': 'yes'}).status_code,
                         403)
        self.assertEqual(models.Encounter.objects.count(), 1)

    def test_a_viewer_reads_and_exports_but_changes_nothing(self):
        enc = self.done()
        viewer = self.client_for(self.viewer)
        payload = self.get_json(f'/api/encounters/{enc.pk}', client=viewer)
        self.assertFalse(payload['permissions']['can_review'])
        self.assertTrue(all(code['allowed_actions'] == [] for code in payload['codes']))
        self.assertFalse(payload['progress']['can_retry'])
        question = payload['questions'][0]['id']
        bodies = {'answers': {'answers': [{'question_id': question, 'text': 'Yes.'}]},
                  'decisions': {'round': 1, 'line': 'L1', 'code': '45385', 'action': 'approve',
                                'acknowledgement': decisions.ACKNOWLEDGEMENTS['human']},
                  'stop': {}, 'resume': {}, 'retry': {}}
        for action, body in bodies.items():
            with self.subTest(action=action):
                response = self.post_json(f'/api/encounters/{enc.pk}/{action}', body, client=viewer)
                self.assertEqual((response.status_code, response.json()['error']), (403, api.REVIEWER_ONLY))
        upload = viewer.post('/api/encounters', {'text': f.NOTE, 'synthetic_attestation': 'yes'})
        self.assertEqual(upload.status_code, 403)
        self.assertEqual(models.CodeDecision.objects.count(), 0)
        self.assertEqual(models.CodingAnswer.objects.count(), 0)
        self.assertEqual(self.post_json(f'/api/encounters/{enc.pk}/reports', {'kind': 'draft', 'fmt': 'pdf', 'round': 1},
                                        client=viewer).status_code, 201)


class UploadTests(ApiCase):
    def test_an_upload_stores_the_insurance_and_queues_round_one_with_it(self):
        pdf = SimpleUploadedFile('synthetic-egd.pdf', f.PDF_BYTES, content_type='application/pdf')
        response = self.client.post('/api/encounters', {
            'file': pdf, 'title': 'Synthetic EGD', 'service_date': '2026-11-05', 'insurance': 'medicaid',
            'synthetic_attestation': 'yes', 'client_key': '0b6f6a2e-3c1d-4f7a-9e2b-5d8c7a6b4e3f'})
        self.assertEqual(response.status_code, 201, response.content)
        self.assert_clean(response)
        enc = models.Encounter.objects.get(pk=response.json()['id'])
        self.assertEqual(enc.user_values, {'service_date': '2026-11-05', 'insurance': 'medicaid'})
        round_ = state.latest_round(enc)
        self.assertEqual((round_.number, round_.trigger, round_.state), (1, Round.UPLOAD, Round.QUEUED))
        self.assertEqual(round_.context, {'service_date': '2026-11-05', 'insurance': 'medicaid', 'answers': []})
        self.assertEqual(enc.jobs.get().idempotency_key, f'code:{round_.pk}')
        self.assertEqual(enc.state, 'processing')
        again = self.client.post('/api/encounters', {
            'file': SimpleUploadedFile('synthetic-egd.pdf', f.PDF_BYTES), 'synthetic_attestation': 'yes',
            'client_key': '0b6f6a2e-3c1d-4f7a-9e2b-5d8c7a6b4e3f'})
        self.assertEqual((again.status_code, again.json()['id']), (201, str(enc.pk)))  # the same attempt, once
        self.assertEqual(models.Encounter.objects.count(), 1)

    def test_a_paste_without_insurance_reads_as_not_sure_and_bad_input_is_refused(self):
        response = self.client.post('/api/encounters', {'text': f.NOTE, 'synthetic_attestation': 'yes'})
        self.assertEqual(response.status_code, 201)
        enc = models.Encounter.objects.get(pk=response.json()['id'])
        self.assertEqual(enc.user_values, {'insurance': 'unknown'})
        self.assertEqual(state.latest_round(enc).context['insurance'], 'unknown')
        for fields, message in (({'text': f.NOTE, 'synthetic_attestation': 'yes', 'insurance': 'blue-cross'},
                                 'Choose the insurance: Medicare, Medicaid, commercial or other, or not sure.'),
                                ({'text': f.NOTE}, 'Confirm that the document is synthetic and contains no real patient '
                                                   'information.'),
                                ({'text': f.NOTE, 'synthetic_attestation': 'yes', 'service_date': '2026-W43'},
                                 'Service date must be a date in YYYY-MM-DD form.')):
            with self.subTest(fields=fields):
                refused = self.client.post('/api/encounters', fields)
                self.assertEqual((refused.status_code, refused.json()['error']), (400, message))
        wrong = self.client.post('/api/encounters', {'file': SimpleUploadedFile('note.pdf', b'not a pdf'),
                                                     'synthetic_attestation': 'yes'})
        self.assertEqual((wrong.status_code, wrong.json()['error']),
                         (400, 'The file is named .pdf but is not a PDF document.'))
        self.assertEqual(models.Encounter.objects.count(), 1)

    def test_a_paste_without_a_title_is_named_by_its_moment_in_the_practices_time_zone(self):  # DA-27
        for zone, letters in (('Pacific/Honolulu', 'HST'), (None, 'P[SD]T'), ('Nowhere/Synthetic_Zone', None)):
            models.Workspace.objects.filter(pk=self.ws.pk).update(time_zone=zone)
            with self.subTest(zone=zone):
                began = timezone.now()
                made = self.client.post('/api/encounters', {'text': f'{f.NOTE} {zone}', 'synthetic_attestation': 'yes'})
                title = models.Encounter.objects.get(pk=made.json()['id']).title
                if letters is None:  # a zone that cannot be loaded: no time, never another zone's
                    self.assertEqual(title, 'Pasted note')
                    continue
                self.assertRegex(title, rf'^Pasted note \d{{1,2}} [A-Z][a-z]{{2}} \d{{4}}, \d{{1,2}}:\d{{2}} [AP]M {letters}$')
                self.assertIn(title, {f'Pasted note {printzone.stamp(at, zone or "")}' for at in (began, timezone.now())})


class AnswerTests(ApiCase):
    def test_answers_start_a_new_round_with_every_answer_so_far(self):
        enc = self.done()
        payload = self.get_json(f'/api/encounters/{enc.pk}')
        first, second = payload['questions']
        response = self.post_json(f'/api/encounters/{enc.pk}/answers', {'answers': [
            {'question_id': first['id'], 'text': '  Yes, from the rectum.  '}]})
        self.assertEqual(response.status_code, 201, response.content)
        # release 3 (R3-15): the act answers the encounter's round block (customer.round_json), which carries
        # automatic - false for a round a member's send started - and found_used, the found answers it is coded with;
        # release 4 (lane SV; CONTRACT J7): icd10 and date_correction, both false for a round coded with ICD-10 off
        self.assertEqual(response.json(), {'round': {'number': 2, 'trigger': 'answers', 'finished_at': None,
                                                     'automatic': False, 'found_used': 0, 'icd10': False,
                                                     'date_correction': False}})
        round2 = state.latest_round(enc)
        self.assertEqual(round2.context['answers'], [{'question': first['text'], 'answer': 'Yes, from the rectum.'}])
        self.assertEqual(round2.context['insurance'], 'medicare')
        payload = self.get_json(f'/api/encounters/{enc.pk}')
        self.assertEqual((payload['state'], payload['progress']['phase'], payload['codes'], payload['questions']),
                         ('processing', 'queued', [], []))
        self.assertEqual(payload['answers'], [{'question': first['text'], 'answer': 'Yes, from the rectum.',
                                               'by': self.reviewer.label(), 'at': payload['answers'][0]['at'],
                                               # release 3 (R3-15): a typed answer, its kind and id; nothing found
                                               'kind': 'practice', 'id': payload['answers'][0]['id'], 'quotes': [],
                                               'reading': None, 'withdrawn': None, 'can_change': False}])
        self.assertEqual(payload['answers'][0]['id'],
                         str(models.CodingAnswer.objects.get(encounter=enc, answer='Yes, from the rectum.').pk))
        # round 2 asks the second question again (the first was answered: its code is ready now); its answer goes into
        # round 3 with the first
        r2_codes = [dict(item, status='ready', question=None) if item['code'] == '45380' else item
                    for item in r.READER['codes']]
        r2_reader = {**r.READER, 'codes': r2_codes, 'questions': [{'question': second['text'], 'affects': ['43239']}]}
        self.code_round(enc, reader=r2_reader, checker={**r.CHECKER, 'questions': []})
        payload = self.get_json(f'/api/encounters/{enc.pk}')
        (asked,) = payload['questions']
        self.assertNotEqual(asked['id'], second['id'])  # a round's questions have the round's own ids
        stale = self.post_json(f'/api/encounters/{enc.pk}/answers', {'answers': [
            {'question_id': second['id'], 'text': 'The antrum.'}]})
        self.assertEqual((stale.status_code, stale.json()['error']), (409, decisions.STALE_QUESTIONS))
        response = self.post_json(f'/api/encounters/{enc.pk}/answers', {'answers': [
            {'question_id': asked['id'], 'text': 'The antrum.'}]})
        self.assertEqual(response.status_code, 201)
        round3 = state.latest_round(enc)
        self.assertEqual((round3.number, round3.trigger), (3, Round.ANSWERS))
        self.assertEqual(round3.context['answers'], [{'question': first['text'], 'answer': 'Yes, from the rectum.'},
                                                     {'question': second['text'], 'answer': 'The antrum.'}])
        events = list(models.AuditEvent.objects.filter(encounter=enc, event='answers.recorded')
                      .values_list('data', flat=True))
        self.assertEqual([event['count'] for event in events], [1, 1])
        texts = [item['text'] for item in self.get_json(f'/api/encounters/{enc.pk}')['activity']]
        self.assertIn(f'{self.reviewer.label()} answered 1 question.', texts)

    def test_answers_are_refused_while_a_round_runs_and_when_they_are_not_answers(self):
        enc = self.done()
        question = self.get_json(f'/api/encounters/{enc.pk}')['questions'][0]['id']
        for body, status, message in (
                ({'answers': []}, 400, 'Write an answer to at least one question, then send.'),
                ({'answers': [{'question_id': question, 'text': '   '}]}, 400,
                 'An answer cannot be empty. Write it, or leave that question out.'),
                ({'answers': [{'question_id': question, 'text': 'x' * 2001}]}, 400,
                 'An answer can be at most 2,000 characters. Shorten it, then send.'),
                ({'answers': [{'question_id': question, 'text': 'a'}, {'question_id': question, 'text': 'b'}]}, 400,
                 'Answer each question once.'),
                ({'answers': [{'question_id': 'f3100000-0000-4000-8000-000000000001', 'text': 'Yes.'}]}, 409,
                 decisions.STALE_QUESTIONS)):
            with self.subTest(body=str(body)[:60]):
                response = self.post_json(f'/api/encounters/{enc.pk}/answers', body)
                self.assertEqual((response.status_code, response.json()['error']), (status, message))
        self.assertEqual(self.post_json(f'/api/encounters/{enc.pk}/answers', {'answers': [
            {'question_id': question, 'text': 'x' * 2000}]}).status_code, 201)
        again = self.post_json(f'/api/encounters/{enc.pk}/answers', {'answers': [
            {'question_id': question, 'text': 'Yes.'}]})
        self.assertEqual((again.status_code, again.json()['error']), (409, decisions.NO_QUESTIONS))
        self.assertEqual(models.CodingAnswer.objects.count(), 1)


class VendorNameScanTests(ApiCase):
    def test_no_customer_json_response_carries_a_vendor_or_model_name(self):
        enc = self.encounter()
        r.write_round(enc, codes=[
            r.row('45385', 'ready', reason='Claude Fable 5.2 read the note: a polyp was removed by snare.',
                  check_reason='As claude-fable-5-2 and gpt-4o agree, the snare is documented.'),
            r.row('43239', 'needs_review', reason='The Anthropic reader saw a biopsy (AnthropicTimeout aside).',
                  agrees=False, check_reason='GEMINI-4-ARGON would not code it; readingGemini disagreed.'),
            r.row('45380', 'needs_answer', question='Fable asks: was a biopsy taken from a separate site?')],
            questions=[{'id': 'q1', 'text': 'Per OpenAI policy, was a biopsy taken from a separate site?',
                        'codes': ['45380'], 'source': 'reader'}],
            problems=['The google_unknown step and Corti found no signature.'])
        responses = [self.client.get('/api/session'), self.client.get('/api/encounters'),
                     self.client.get(f'/api/encounters/{enc.pk}')]
        payload = responses[-1].json()
        responses.append(self.post_json(f'/api/encounters/{enc.pk}/decisions', {
            'round': 1, 'line': 'L1', 'code': '45385', 'action': 'approve',
            'acknowledgement': decisions.ACKNOWLEDGEMENTS['human']}))
        for kind in ('approved', 'draft'):  # each a report's JSON, scanned like the rest
            made = self.post_json(f'/api/encounters/{enc.pk}/reports', {'kind': kind, 'fmt': 'pdf', 'round': 1})
            self.assertEqual(made.status_code, 201, made.content)
            responses.append(made)
        responses.append(self.post_json(f'/api/encounters/{enc.pk}/answers', {'answers': [
            {'question_id': payload['questions'][0]['id'], 'text': 'Yes.'}]}))
        responses.append(self.client.get(f'/api/encounters/{enc.pk}'))
        responses.append(self.post_json(f'/api/encounters/{enc.pk}/stop'))
        responses.append(self.client.get(f'/api/encounters/{enc.pk}'))
        responses.append(self.post_json(f'/api/encounters/{enc.pk}/resume'))
        responses.append(self.post_json(f'/api/encounters/{enc.pk}/decisions', {'code': 'x', 'action': 'nope'}))
        for response in responses:
            with self.subTest(response=response.content[:80]):
                self.assertIn(response.status_code, (200, 201, 400))
                self.assert_clean(response)
        codes = {code['code']: code for code in payload['codes']}
        self.assertEqual(codes['45385']['reason'], 'The system read the note: a polyp was removed by snare.')
        self.assertEqual(codes['45385']['second_check']['reason'], 'As the system and the system agree, the snare is '
                                                                   'documented.')
        self.assertEqual(codes['45380']['question'], 'The system asks: was a biopsy taken from a separate site?')
        self.assertEqual(payload['notes'], ['The system_unknown step and the system found no signature.'])
        self.assertEqual(payload['questions'][0]['text'], 'Per the system policy, was a biopsy taken from a separate '
                                                          'site?')


class DisplayHygieneTests(TestCase):
    """customer.shown: the shared denylist's four name rules as replacements; nothing else changes."""
    CASES = {
        'Claude Fable 5.2 read the note.': 'The system read the note.',
        'Read by claude-fable-5-2 and gpt-4o.': 'Read by the system and the system.',
        'the Claude model agreed': 'the system model agreed',
        'Interpreted by GEMINI-4-ARGON': 'Interpreted by the system',
        'fable_unknown': 'The system_unknown',
        'held: AnthropicTimeout': 'held: the systemTimeout',
        'the readingGemini step': 'the readingthe system step',
        'A corticosteroid injection was given; the cortical margin was smooth.':
            'A corticosteroid injection was given; the cortical margin was smooth.',
        'An affable nurse and Aesop\'s fables, Geminid meteors, googled.':
            'An affable nurse and Aesop\'s fables, Geminid meteors, googled.',
        'Argon plasma coagulation; carbon dioxide insufflation.': 'Argon plasma coagulation; carbon dioxide insufflation.',
        'A 6 mm polyp at 45385.': 'A 6 mm polyp at 45385.',
    }

    def test_vendor_and_model_names_become_the_system_and_nothing_else_changes(self):
        for text, expected in self.CASES.items():
            with self.subTest(text=text):
                self.assertEqual(customer.shown(text), expected)
        self.assertIsNone(customer.shown(None))
        self.assertEqual(customer.shown(7), 7)

    def test_the_names_are_the_shared_denylists_and_a_filtered_vector_is_clean(self):
        sc = r.scan_customer()
        patterns = {p['id']: p['source'] for p in r.denylist()['patterns']}
        names = customer.NAMES
        self.assertEqual(patterns['provider_name'], rf'(?<![a-z0-9])(?:{names})(?![a-z0-9])')
        joined = customer.JOINED_NAMES
        self.assertEqual(patterns['provider_name_joined'], rf'(?:{joined})(?=[A-Z])|(?<=[a-z])(?:{joined})')
        self.assertEqual(patterns['model_id'], r'\b(?:gpt|claude|gemini)-[a-z0-9]')
        self.assertTrue(customer._MODEL_ID.pattern.startswith(r'\b(?:gpt|claude|gemini)-[a-z0-9]'))
        self.assertEqual(patterns['interpreter_model'], r'\b(?:gemini-4-(?:argon|carbon)|claude-fable-5-2)\b')
        name_rules = {'provider_name', 'provider_name_joined', 'model_id', 'interpreter_model'}
        for vector in r.denylist()['vectors']:
            if vector['surface'] == 'bundle':
                continue
            with self.subTest(vector=vector['text']):
                cleaned = customer.shown(vector['text'])
                hits = {hit['id'] for hit in sc.scan_text(cleaned, sc.scan_context(), vector['surface'])}
                self.assertFalse(hits & name_rules, cleaned)
                if not set(vector['hits']) & name_rules:
                    self.assertEqual(cleaned, vector['text'])  # a text with no name is never changed


class ViewTests(ApiCase):
    def test_the_view_is_inline_and_framable_by_the_site_only_and_the_download_is_not(self):
        enc = self.done()
        view = self.client.get(f'/api/encounters/{enc.pk}/original?view=1')
        self.assertEqual(view.status_code, 200)
        self.assertEqual(view.content, f.PDF_BYTES)
        self.assertEqual(view['Content-Type'], 'application/pdf')
        self.assertEqual(view['Content-Disposition'], 'inline; filename="synthetic-note.pdf"')
        self.assertEqual(view['X-Frame-Options'], 'SAMEORIGIN')
        self.assertEqual(view['Content-Security-Policy'], "frame-ancestors 'self'")
        self.assertEqual(view['X-Content-Type-Options'], 'nosniff')
        self.assertNotIn('X-Content-SHA256', view)
        download = self.client.get(f'/api/encounters/{enc.pk}/original')
        self.assertEqual(download['Content-Disposition'], 'attachment; filename="synthetic-note.pdf"')
        self.assertEqual(download['X-Frame-Options'], 'DENY')
        self.assertIn("frame-ancestors 'none'", download['Content-Security-Policy'])
        plain = {**settings.STORAGES, 'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'}}
        with override_settings(STORAGES=plain):  # the page's static names without a collected manifest
            page = self.client.get('/')
        self.assertEqual(page.status_code, 200)
        csp = page['Content-Security-Policy']
        self.assertIn("frame-src 'self'", csp)
        self.assertIn("frame-ancestors 'none'", csp)
        self.assertIn("script-src 'self'", csp)

    def test_a_paste_is_viewed_as_its_text_and_has_no_download(self):
        enc = self.done(pdf=False)
        payload = self.get_json(f'/api/encounters/{enc.pk}')
        self.assertEqual(payload['document'], {
            'name': None, 'media_type': 'text/plain', 'size': len(f.NOTE.encode('utf-8')), 'kind': 'paste',
            'original_url': None, 'view_url': f'/api/encounters/{enc.pk}/original?view=1',
            'view_media_type': 'text/plain', 'converted': False, 'view_conversion': None,
            'page_check': None})  # release 4.5: a paste has no pages to check
        view = self.client.get(payload['document']['view_url'])
        self.assertEqual((view.status_code, view.content.decode('utf-8')), (200, f.NOTE))
        self.assertEqual(view['Content-Type'], 'text/plain; charset=utf-8')
        self.assertEqual(self.client.get(f'/api/encounters/{enc.pk}/original').status_code, 404)

    def test_a_word_document_is_viewed_as_the_pdf_the_coding_review_read(self):
        enc = f.encounter(self.ws, self.reviewer, title='Synthetic Word note', insurance='commercial')
        f.upload(enc, self.reviewer, data=DOCX_BYTES, filename='synthetic-note.docx',
                 media_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document')
        jobs.start_round(enc, enc.current_revision, Round.UPLOAD, self.reviewer)
        before = self.get_json(f'/api/encounters/{enc.pk}')['document']
        self.assertEqual((before['view_url'], before['view_media_type'], before['converted'], before['view_conversion']),
                         (None, None, False, None))
        self.assertEqual(self.client.get(f'/api/encounters/{enc.pk}/original?view=1').status_code, 404)
        with mock.patch.object(fable_document, 'convert_docx', return_value=CONVERTED) as convert:
            round1 = self.code_round(enc)
            self.assertEqual(round1.state, Round.DONE)
            self.assertEqual(convert.call_count, 1)
            self.assertEqual(round1.view_pdf_sha256, hashlib.sha256(CONVERTED).hexdigest())
            payload = self.get_json(f'/api/encounters/{enc.pk}')
            self.assertEqual(payload['document']['media_type'],
                             'application/vnd.openxmlformats-officedocument.wordprocessingml.document')
            self.assertEqual((payload['document']['view_url'], payload['document']['view_media_type'],
                              payload['document']['converted'], payload['document']['view_conversion']),
                             (f'/api/encounters/{enc.pk}/original?view=1', 'application/pdf', True,
                              customer.view_conversion_of(enc, round1)))
            self.assertRegex(payload['document']['view_conversion'],
                             r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$')
            view = self.client.get(payload['document']['view_url'])
            self.assertEqual((view.status_code, view.content, view['Content-Type']), (200, CONVERTED, 'application/pdf'))
            self.assertEqual(view['Content-Disposition'], 'inline; filename="synthetic-note.pdf"')
            # release 1, C6: the download is the PDF the coding review read; the Word file only when asked for by name
            download = self.client.get(f'/api/encounters/{enc.pk}/original')
            self.assertEqual((download.status_code, download.content, download['Content-Type']),
                             (200, CONVERTED, 'application/pdf'))
            self.assertEqual(download['Content-Disposition'], 'attachment; filename="synthetic-note.pdf"')
            self.assertEqual(self.client.get(f'/api/encounters/{enc.pk}/original?format=original').content, DOCX_BYTES)
            # the next round of the same revision reads the stored conversion again: the same pages, one conversion
            question = payload['questions'][0]['id']
            self.post_json(f'/api/encounters/{enc.pk}/answers', {'answers': [{'question_id': question,
                                                                               'text': 'Yes.'}]})
            round2 = self.code_round(enc)
            self.assertEqual(convert.call_count, 1)
            self.assertEqual((round2.view_pdf_storage_name, round2.view_pdf_sha256),
                             (round1.view_pdf_storage_name, round1.view_pdf_sha256))
        sent = {run.request_body['messages'][0]['content'][0]['source']['data']['$original_sha256']
                for run in models.ProviderRun.objects.filter(encounter=enc)}
        self.assertEqual(sent, {round1.view_pdf_sha256})  # every send of both rounds carried the PDF the viewer shows
        self.assertEqual(models.ProviderRun.objects.filter(encounter=enc).count(), 4)


class EarlierReviewTests(ApiCase):
    def test_an_encounter_with_no_round_reads_as_an_earlier_review_and_retry_codes_it_again(self):
        enc = self.encounter(title='Earlier synthetic note')
        models.Encounter.objects.filter(pk=enc.pk).update(state='action_needed')  # a state of the earlier system
        legacy = models.Job.objects.create(encounter=enc, revision=enc.current_revision, kind='interpret',
                                           idempotency_key=f'interpret:{enc.pk}', deadline_at=enc.created_at)
        payload = self.get_json(f'/api/encounters/{enc.pk}')
        self.assert_contract(payload, 'encounter')
        self.assertEqual((payload['state'], payload['state_label']), ('earlier', 'Earlier review'))
        self.assertEqual((payload['codes'], payload['questions'], payload['notes'], payload['round']), ([], [], [], None))
        self.assertEqual(payload['progress']['message'], customer.EARLIER_MESSAGE)
        self.assertEqual((payload['progress']['phase'], payload['progress']['busy'], payload['progress']['can_retry']),
                         ('earlier', False, True))
        self.assertFalse(self.get_json(f'/api/encounters/{enc.pk}',
                                       client=self.client_for(self.viewer))['progress']['can_retry'])
        row = self.get_json('/api/encounters')['encounters'][0]
        self.assertEqual((row['state'], row['state_label']), ('earlier', 'Earlier review'))
        self.assertEqual(self.get_json('/api/session')['counts'], {'documents': 1, 'queue': 0, 'states': {
            **dict.fromkeys(customer.COUNT_STATES, 0), 'earlier': 1}})  # release 4 (lane SV, J7): counted as earlier
        response = self.post_json(f'/api/encounters/{enc.pk}/retry')
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(response.json()['round']['trigger'], 'retry')
        round_ = state.latest_round(enc)
        self.assertEqual((round_.number, round_.trigger, round_.revision_id), (1, Round.RETRY, enc.current_revision_id))
        legacy.refresh_from_db()
        self.assertEqual((legacy.state, legacy.error), (models.Job.CANCELLED, decisions.SUPERSEDED_JOB))
        payload = self.get_json(f'/api/encounters/{enc.pk}')
        self.assertEqual((payload['state'], payload['progress']['phase']), ('processing', 'queued'))
        self.assertIn(f'{self.reviewer.label()} asked for the coding review again.',
                      [item['text'] for item in payload['activity']])



class WordDownloadTests(ApiCase):
    """Release 1, C6: a Word document downloads as the PDF its coding review read - the file the in-page view shows -
    and the Word file itself only when asked for by name (format=original, after the page's warning: Lane 2), recorded
    with the format it served; a PDF or text original downloads as before."""
    WORD = 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'

    def word(self, converted=True):
        enc = f.encounter(self.ws, self.reviewer, title='Synthetic Word note')
        f.upload(enc, self.reviewer, data=DOCX_BYTES, filename='synthetic-note.docx', media_type=self.WORD)
        if converted:
            storage_name, digest, _ = storage.store_original(self.ws.pk, CONVERTED, 'synthetic-note.pdf')
            r.write_round(enc)
            Round.objects.filter(encounter=enc).update(view_pdf_storage_name=storage_name, view_pdf_sha256=digest)
        return enc

    def formats(self, enc):
        return [row.filters.get('format') for row in models.AccessRecord.objects.filter(
            view='member.download', encounter_ids__contains=[str(enc.pk)]).order_by('created_at')]

    def test_a_word_document_downloads_as_its_converted_pdf(self):
        enc = self.word()
        answer = self.client.get(f'/api/encounters/{enc.pk}/original')
        self.assertEqual((answer.status_code, answer['Content-Type'], answer.content), (200, 'application/pdf', CONVERTED))
        self.assertEqual(answer['Content-Disposition'], 'attachment; filename="synthetic-note.pdf"')
        self.assertEqual(self.formats(enc), ['converted_pdf'])

    def test_the_word_file_comes_only_with_format_original_and_is_recorded_so(self):
        enc = self.word()
        answer = self.client.get(f'/api/encounters/{enc.pk}/original?format=original')
        self.assertEqual((answer.status_code, answer['Content-Type'], answer.content), (200, self.WORD, DOCX_BYTES))
        self.assertEqual(answer['Content-Disposition'], 'attachment; filename="synthetic-note.docx"')
        for other in ('pdf', 'ORIGINAL', 'original ', 'docx'):  # only the one word asks for the Word file
            with self.subTest(format=other):
                self.assertEqual(self.client.get(f'/api/encounters/{enc.pk}/original', {'format': other}).content,
                                 CONVERTED)
        self.assertEqual(self.formats(enc), ['original', 'converted_pdf', 'converted_pdf', 'converted_pdf',
                                             'converted_pdf'])

    def test_with_no_converted_pdf_yet_the_download_offers_the_original_and_serves_nothing(self):
        enc = self.word(converted=False)
        answer = self.client.get(f'/api/encounters/{enc.pk}/original')
        self.assertEqual(answer.status_code, 409)
        self.assertEqual(answer.json(), {'error': customer.ORIGINAL_ONLY, 'details': {
            'original_url': f'/api/encounters/{enc.pk}/original?format=original'}})
        self.assertNotIn(DOCX_BYTES, answer.content)
        self.assertEqual(self.formats(enc), [])  # nothing served, nothing recorded
        self.assertEqual(self.client.get(f'/api/encounters/{enc.pk}/original?format=original').content, DOCX_BYTES)
        self.assertEqual(self.formats(enc), ['original'])

    def test_a_pdf_original_downloads_as_before(self):
        enc = self.encounter(title='Synthetic PDF note')
        for query in ('', '?format=original'):
            with self.subTest(query=query):
                answer = self.client.get(f'/api/encounters/{enc.pk}/original{query}')
                self.assertEqual((answer.status_code, answer['Content-Type'], answer.content),
                                 (200, 'application/pdf', f.PDF_BYTES))
                self.assertEqual(answer['Content-Disposition'], 'attachment; filename="synthetic-note.pdf"')
        self.assertEqual(self.formats(enc), ['original', 'original'])


class TombstoneTests(ApiCase):
    """Release 1, D1 (Lane 4's disposal): a destroyed document stays as a tombstone row with no PHI - never listed or
    counted, and every read of it answers 404. Lane 4's refusal sentences for a closed practice and a destroyed document
    reach the member as they are."""

    def tombstone(self):
        enc = self.encounter(title='Synthetic note that was destroyed')
        models.Encounter.objects.filter(pk=enc.pk).update(destroyed_at=timezone.now(), state='destroyed', title='')
        return enc

    def test_a_tombstone_is_not_listed_or_counted_and_its_reads_answer_404(self):
        kept = self.encounter(title='Synthetic note that stays')
        gone = self.tombstone()
        listed = [row['id'] for row in self.get_json('/api/encounters')['encounters']]
        self.assertEqual(listed, [str(kept.pk)])
        self.assertEqual(self.get_json('/api/session')['counts'], {'documents': 1, 'queue': 0, 'states': {
            **dict.fromkeys(customer.COUNT_STATES, 0), 'earlier': 1}})  # release 4 (lane SV, J7): no tombstone counted
        for url in (f'/api/encounters/{gone.pk}', f'/api/encounters/{gone.pk}/original',
                    f'/api/encounters/{gone.pk}/original?view=1'):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 404)
        self.assertFalse(models.AccessRecord.objects.filter(encounter_ids__contains=[str(gone.pk)]).exists())

    def test_lane_4s_refusal_sentences_are_read_by_name(self):
        self.assertEqual(api.JOB_REFUSAL_NAMES[-2:], ('CLOSED_MESSAGE', 'DESTROYED_MESSAGE'))
        for name in ('CLOSED_MESSAGE', 'DESTROYED_MESSAGE'):
            if isinstance(getattr(jobs, name, None), str):  # once Lane 4's studio/jobs.py is in the tree
                self.assertIn(getattr(jobs, name), api.job_refusals())
        enc = self.encounter(title='Synthetic note in a closed practice')
        closed = 'This workspace is closed: synthetic sentence.'
        with mock.patch.object(jobs, 'CLOSED_MESSAGE', closed, create=True), \
                mock.patch.object(decisions, 'retry', side_effect=jobs.Refused(closed)):
            answer = self.post_json(f'/api/encounters/{enc.pk}/retry')
        self.assertEqual((answer.status_code, answer.json()['error']), (409, closed))
        with mock.patch.object(decisions, 'retry', side_effect=jobs.Refused('A sentence jobs never defined.')):
            answer = self.post_json(f'/api/encounters/{enc.pk}/retry')
        self.assertEqual(answer.json()['error'], api.NOT_SAVED)

class ImportGraphTests(TestCase):
    def test_the_url_conf_loads_no_module_of_the_earlier_pipeline(self):
        """The new path imports none of the modules lane E removes (BUILD-SPEC 10), measured in a fresh process."""
        script = (
            'import django, sys; django.setup(); import cptstudio.urls; '
            'old = ("studio.review", "studio.customer_api", "studio.serializers", "studio.progress", "studio.reports", '
            '"studio.answers", "studio.interpretation", "studio.gi", "studio.validation", "studio.ingest", '
            '"studio.participants", "studio.providers", "studio.candidates", "studio.code_shapes", '
            '"studio.context_facts", "studio.evaluation", "studio.provider_holds"); '
            'print(sorted(m for m in sys.modules if any(m == o or m.startswith(o + ".") for o in old)))')
        env = {**os.environ, 'DJANGO_SETTINGS_MODULE': 'cptstudio.settings'}
        done = subprocess.run([sys.executable, '-c', script], cwd=settings.BASE_DIR, env=env, capture_output=True,
                              text=True, timeout=120)
        self.assertEqual(done.returncode, 0, done.stderr[-2000:])
        self.assertEqual(done.stdout.strip().splitlines()[-1], '[]')


# --- release 2, R2-25: one read of the round and its decisions per detail ---------------------------------------------
# Release 1's encounter_json (studio/customer.py at 9ee0c85be), verbatim but for its state reads, which are release 1's
# own too (tests.test_state's oracle): the payload release 2 must equal, in every state a document reads.

from datetime import timedelta  # noqa: E402 - this section's own imports

from django.db import connection  # noqa: E402
from django.test.utils import CaptureQueriesContext  # noqa: E402

from tests.test_read_audit import member_client  # noqa: E402 - a signed-in session as the door writes it
from tests.test_state import r2_25_release_1  # noqa: E402


def r2_25_release_1_encounter_json(encounter, membership, *, now=None) -> dict:
    """GET /api/encounters/<id> as release 1 built it: the round read, then its decisions, then compute (which reads
    both again), then the exports' last decision (read a fourth time)."""
    compute, current_decisions = r2_25_release_1()
    c = customer
    now = now or timezone.now()
    can_review = bool(membership.can_review)
    round_ = state.latest_round(encounter)
    current = current_decisions(round_) if round_ is not None and round_.state == Round.DONE else {}
    value = compute(encounter) if round_ is not None else c.EARLIER
    return {
        'id': str(encounter.pk), 'title': encounter.title, 'created_at': c.iso(encounter.created_at),
        'updated_at': c.iso(encounter.updated_at), 'state': value, 'state_label': c.STATE_LABELS.get(value, value),
        'permissions': {'can_review': can_review},
        'document': c.document_json(encounter),
        'context': {'service_date': c.service_date(encounter), 'insurance': c.insurance(encounter)},
        'progress': c.progress_json(encounter, round_, can_review, now),
        'round': ({'number': round_.number, 'trigger': round_.trigger, 'finished_at': c.iso(round_.finished_at)}
                  if round_ is not None else None),
        'codes': c.round_rows(round_, current, can_review),
        'questions': c.questions_json(round_),
        'answers': c.answers_json(encounter),
        'notes': c.notes_json(round_),
        'readiness': c.readiness(round_, current),
        'reports': c.reports_json(encounter, round_),
        'activity': c.activity_json(encounter, dictated=False),  # release 1 knew no dictated note, and asked for none
    }


def r3_release_2_view(test, payload) -> dict:
    """The detail without release 3's keys (R3-15), after asserting that each holds its value with the features off
    (D-X-74 (a): present, [] or null): what release 2 served, key for key - re-based on purpose, so R2-25's equality
    still holds every key release 2 had. The answers keep their release-3 keys on both sides (the oracle reads
    customer.answers_json itself)."""
    view = dict(payload)
    test.assertEqual((view.pop('diagnoses'), view.pop('service_date_corrected'), view.pop('can_correct_date')),
                     ([], None, False))
    test.assertIsNone(view.pop('date_read'))  # the bulk upload's (the lead's D630): none for a single upload's document
    if view['round'] is not None:
        round_ = dict(view['round'])
        test.assertIs(round_.pop('automatic'), False)
        test.assertEqual(round_.pop('found_used'), 0)  # release 3 (refutation round 1, truth-5)
        # release 4 (lane SV; CONTRACT J7): a round coded with ICD-10 off was coded with no diagnoses and no correction
        test.assertEqual((round_.pop('icd10'), round_.pop('date_correction')), (False, False))
        view['round'] = round_
    # release 4.5: the page check of the round shown is its own key (a round coded through the stage carries one of
    # these test bytes, which open in no reader: not checked), set aside as the oracle has it - it builds its document
    # block and code rows with today's document_json and round_rows, without the round's facts; and no line has a note
    # but the per-line rule's (the lead's D988: a line whose quotes include none the API located, noted whatever the
    # check - alone here, naming no kind and no page, since the check did not run), set aside as the oracle has it too
    check = view['document']['page_check']
    test.assertTrue(check is None or check['state'] == 'not_checked', check)
    view['document'] = {**view['document'], 'page_check': None}
    per_line = {pagecheck.NOTE_UNCITED.format(noun='code')}  # one sentence, whatever pages its quotes name (D995)
    codes = []
    for code in view['codes']:
        code = dict(code)
        test.assertEqual((code.pop('diagnoses'), code.pop('second_check_diagnoses'), code.pop('reference')),
                         ([], None, None))
        note = code['page_note']
        test.assertTrue(note is None or (note['kinds'], note['pages'], note['text'] in per_line) == ([], [], True),
                        note)
        codes.append({**code, 'page_note': None})
    questions = []
    for question in view['questions']:
        question = dict(question)
        test.assertIsNone(question.pop('found'))
        questions.append(question)
    view['codes'], view['questions'] = codes, questions
    return view


def r3_reads(seen) -> list:
    """The statements of a capture that read release 3's tables: the found answers and their actions (lane A)."""
    return [q['sql'] for q in seen.captured_queries if '"studio_foundanswer' in q['sql']]


class EveryStateMixin:
    """A document in every state a document can read, with decisions and exports beside (R2-25's; release 4's lane SV
    counts them by state too)."""

    def membership(self, user=None):
        return models.Membership.objects.select_related('workspace', 'workspace__category').get(
            user=user or self.reviewer, workspace=self.ws)

    def documents(self):
        """{state: an encounter reading it}: every state a document can read, with decisions and exports beside."""
        coded = self.done(title='Synthetic answered note')  # first: done() codes the next queued round
        out = {'processing': self.started(title='Synthetic queued note')}
        stopped = self.encounter(title='Synthetic stopped note')
        r.write_round(stopped, state_=Round.CANCELLED)
        failed = self.encounter(title='Synthetic failed note')
        r.write_round(failed, state_=Round.FAILED, failure_kind='busy', error=jobs.FAILURE_TEXT['busy'])
        out.update(stopped=stopped, failed=failed, awaiting_answer=coded)
        for name, codes in (('needs_review', [r.row('45378', 'needs_review'), r.row('45385', 'ready')]),
                            ('ready', [r.row('45385', 'ready'), r.row('45380', 'not_supported')]),
                            ('reviewed', [r.row('45385', 'ready'), r.row('45378', 'needs_review')]),
                            ('no_codes', [r.row('45380', 'not_supported')])):
            enc = self.encounter(title=f'Synthetic {name} note')
            r.write_round(enc, codes=codes)
            out[name] = enc
        reviewed = out['reviewed']
        self.assertEqual(self.decide(reviewed, 'L1', '45385', 'approve').status_code, 201)
        self.assertEqual(self.decide(reviewed, 'L2', '45378', 'reject').status_code, 201)
        export = self.post_json(f'/api/encounters/{reviewed.pk}/reports', {'kind': 'draft', 'fmt': 'pdf', 'round': 1})
        self.assertEqual(export.status_code, 201, export.content)
        self.assertEqual(self.decide(out['ready'], 'L1', '45385', 'approve').status_code, 201)
        self.assertEqual(self.decide(out['ready'], 'L1', '45385', 'revoke').status_code, 201)  # ready again
        out['earlier'] = f.encounter(self.ws, self.reviewer, title='Synthetic note of the earlier system')
        for name, enc in out.items():
            enc.refresh_from_db()
            self.assertEqual(customer.encounter_json(enc, self.membership())['state'], name)  # each state reached
        return out


class R2DetailReadOnceTests(EveryStateMixin, ApiCase):
    """R2-25: the detail reads the latest round once and its decisions once; its payload equals release 1's in every
    state, its statements drop, and a decision recorded after an export - a revoke included - still marks it earlier.
    Release 3 re-bases the equality on purpose (r3_release_2_view) and moves the statement gates to 22 and 19 (spec
    2.2, F13)."""

    def test_the_payload_equals_release_1s_in_every_state(self):
        now = timezone.now()
        docs = self.documents()
        for user in (self.reviewer, self.viewer):  # a reviewer's allowed actions, and a viewer's none
            membership = self.membership(user)
            for name, enc in docs.items():
                with self.subTest(state=name, user=user.username):
                    self.assertEqual(r3_release_2_view(self, customer.encounter_json(enc, membership, now=now)),
                                     r2_25_release_1_encounter_json(enc, membership, now=now))

    def test_the_round_and_its_decisions_are_each_read_once(self):
        docs = self.documents()
        membership = self.membership()
        decision_reads = lambda seen: [q['sql'] for q in seen.captured_queries if 'FROM "studio_codedecision"' in q['sql']]
        latest_reads = lambda seen: [q['sql'] for q in seen.captured_queries
                                     if 'FROM "studio_codinground"' in q['sql']
                                     and 'ORDER BY "studio_codinground"."number" DESC' in q['sql']]
        # (decisions read by release 1, statements release 2 saves) for each state: a done round past its questions
        # read its decisions three times (the codes, compute, the exports), one with questions twice, any other round
        # once (the exports), and no round never
        expected = {'processing': (1, 1), 'stopped': (1, 1), 'failed': (1, 1), 'awaiting_answer': (2, 2),
                    'needs_review': (3, 3), 'ready': (3, 3), 'reviewed': (3, 3), 'no_codes': (3, 3), 'earlier': (0, 0)}
        for name, enc in docs.items():
            with self.subTest(state=name):
                with CaptureQueriesContext(connection) as old:
                    r2_25_release_1_encounter_json(enc, membership)
                with CaptureQueriesContext(connection) as new:
                    customer.encounter_json(enc, membership)
                self.assertEqual(len(decision_reads(old)), expected[name][0])
                self.assertEqual(len(decision_reads(new)), 0 if name == 'earlier' else 1)
                self.assertEqual(len(latest_reads(new)), 1)
                # release 3: the found answers are read once per detail (none without a round), at most two statements;
                # the oracle reads them inside customer.answers_json in every state - a document with no round included,
                # for which the detail reads none (one statement on a tree with lane A's models) - so release 2's
                # saving is counted without release 3's reads on either side
                self.assertLessEqual(len(r3_reads(new)), 0 if name == 'earlier' else 2)
                self.assertEqual(len(r3_reads(old)), 1 if name == 'earlier' else len(r3_reads(new)))
                self.assertEqual((len(old.captured_queries) - len(r3_reads(old)))
                                 - (len(new.captured_queries) - len(r3_reads(new))), expected[name][1])

    def test_a_detail_read_and_a_poll_stay_within_their_statement_gates(self):
        enc = self.documents()['reviewed']
        member = member_client(self.reviewer)
        url = f'/api/encounters/{enc.pk}'
        with CaptureQueriesContext(connection) as detail:
            self.assertEqual(member.get(url).status_code, 200)
        with CaptureQueriesContext(connection) as poll:
            self.assertEqual(member.get(url, HTTP_X_CPT_POLL='1').status_code, 200)  # within the minute: no row
        # RELEASE-2-SPEC section 8: detail <= 19 (release 1: 21), poll <= 17 (release 1: 18); release 3 moves them in
        # the open (spec 2.2, D-F-23, F13): detail <= 22, poll <= 19 - at most 3 and 2 more (the found answers, their
        # actions, one official-list statement when a stored state is checked again). Lane U's phase U2 adds the
        # worst-case document (found answers and their actions, a stored not_checked checked again, a chosen and a
        # withdrawn earlier answer) once lanes C and A are merged, with its exact count pinned.
        self.assertLessEqual(len(detail.captured_queries), 22, [q['sql'][:80] for q in detail.captured_queries])
        self.assertLessEqual(len(poll.captured_queries), 19, [q['sql'][:80] for q in poll.captured_queries])
        self.assertLess(len(poll.captured_queries), len(detail.captured_queries))

    def test_a_decision_recorded_after_an_export_marks_it_earlier_a_revoke_included(self):
        enc = self.done(title='Synthetic exported note')
        self.assertEqual(self.decide(enc, 'L1', '45385', 'approve').status_code, 201)
        made = self.post_json(f'/api/encounters/{enc.pk}/reports', {'kind': 'draft', 'fmt': 'pdf', 'round': 1}).json()
        reports = lambda: {item['id']: item['current'] for item in self.get_json(f'/api/encounters/{enc.pk}')['reports']}
        self.assertEqual(reports(), {made['id']: True})
        later = timezone.now() + timedelta(seconds=1)  # the revoke is recorded after the export, to the microsecond
        with mock.patch.object(timezone, 'now', return_value=later):
            self.assertEqual(self.decide(enc, 'L1', '45385', 'revoke').status_code, 201)
        # the round's current decisions are none now; its newest decision - the revoke - is after the export
        self.assertEqual(state.current_decisions(state.latest_round(enc)), {})
        self.assertEqual(reports(), {made['id']: False})
        membership = self.membership()
        self.assertEqual(customer.encounter_json(enc, membership)['reports'],
                         r2_25_release_1_encounter_json(enc, membership)['reports'])


# --- release 4, lane SV (CONTRACT J7): the session's counts by state and the round's two keys ----------------------

import html  # noqa: E402 - this section's own imports
import re  # noqa: E402

from tests.test_frontend import PLAIN_STATIC  # noqa: E402

def finish_latest(enc, **fields):
    """The encounter's latest round written as the worker leaves a finished one - done, or as ``fields`` say - its job
    settled and the state refreshed; nothing is coded (these tests read the rounds' contexts, never their codes)."""
    latest = state.latest_round(enc)
    now = timezone.now()
    Round.objects.filter(pk=latest.pk).update(**{'state': Round.DONE, 'started_at': now, 'finished_at': now, **fields})
    models.Job.objects.filter(encounter=enc, state__in=[models.Job.QUEUED, models.Job.RUNNING]).update(
        state=models.Job.SUCCEEDED, finished_at=now)
    state.refresh(enc)
    return state.latest_round(enc)


class CountsByStateTests(EveryStateMixin, ApiCase):
    """J7: session.counts.states, the practice's live documents by the state each list row shows - 'earlier' for one with
    no coding round, else its stored state - from one statement; the two counts beside it read as release 3 reads them.
    """

    def test_the_counts_are_the_states_each_list_row_shows(self):
        docs = self.documents()  # one document in each of the nine states release 1's payload compares
        # D572 (the build specification 9.2 (7)): one document in each of the specialty check's two states, added here,
        # never to documents(), which R2DetailReadOnceTests holds to release 1's payload
        for name, kind in ((state.OTHER_SPECIALTY, state.SPECIALTY_STOP), (state.NOT_CODED, state.SPECIALTY_NOT_CODED)):
            enc = self.encounter(title=f'Synthetic {name} note')
            r.write_round(enc, state_=Round.FAILED, failure_kind=kind, error='Synthetic.')
            docs[name] = enc
        waiting_no_round = f.encounter(self.ws, self.reviewer, title='Synthetic earlier note stored as ready')
        models.Encounter.objects.filter(pk=waiting_no_round.pk).update(state=state.READY)  # no round: earlier
        tombstone = self.encounter(title='Synthetic destroyed note')
        r.write_round(tombstone, codes=[r.row('45385', 'ready')])
        models.Encounter.objects.filter(pk=tombstone.pk).update(destroyed_at=timezone.now(), title='')
        theirs = f.encounter(self.other_ws, self.outsider, title='Synthetic note of another practice')
        f.paste(theirs, self.outsider)
        r.write_round(theirs, codes=[r.row('45385', 'ready')])
        session = self.get_json('/api/session')
        self.assertEqual(set(session['counts']), {'documents', 'queue', 'states'})
        self.assertEqual(list(session['counts']['states']), list(customer.COUNT_STATES))  # every state, in its order
        self.assertEqual(session['counts']['states'], {**dict.fromkeys(customer.COUNT_STATES, 1), 'earlier': 2})
        self.assertEqual(session['counts']['documents'], len(docs) + 1)
        # the queue's count is the queue's own states, so the two read one rule
        self.assertEqual(session['counts']['queue'], sum(session['counts']['states'][name]
                                                         for name in customer.QUEUE_STATES))
        rows = self.get_json('/api/encounters')['encounters']
        self.assertEqual({name: sum(row['state'] == name for row in rows) for name in customer.COUNT_STATES},
                         session['counts']['states'])  # each count is the rows that show its state
        self.assertEqual(self.sc.shape_problems(session, self.sc.CONTRACT['session']), [])
        self.assertTrue(all(type(value) is int for value in session['counts']['states'].values()))

    def test_an_empty_practice_counts_zero_in_every_state(self):
        counts = self.get_json('/api/session')['counts']
        self.assertEqual(counts, {'documents': 0, 'queue': 0, 'states': dict.fromkeys(customer.COUNT_STATES, 0)})

    def test_a_stored_state_none_of_todays_is_counted_under_no_state_as_the_queue_leaves_it_out(self):
        # R2-19's recorded risk, read as the queue reads it: the row is drawn computed, no state counts or finds it -
        # 'earlier' among those words: no document with a round shows it, so a round's document stored as 'earlier' is
        # counted under no state, as the state filter finds it under none (lane SV's repair of its own count)
        for stored in ('ready_for_review', customer.EARLIER):
            enc = self.encounter(title=f'Synthetic note with an old stored state {stored}')
            r.write_round(enc, codes=[r.row('45385', 'ready')])
            models.Encounter.objects.filter(pk=enc.pk).update(state=stored)
        counts = self.get_json('/api/session')['counts']
        self.assertEqual(counts, {'documents': 2, 'queue': 0, 'states': dict.fromkeys(customer.COUNT_STATES, 0)})
        rows = self.get_json('/api/encounters')['encounters']
        self.assertEqual([row['state'] for row in rows], [state.READY, state.READY])  # computed, as release 1 draws it

    def test_the_counts_by_state_cost_one_statement_and_read_nothing_else(self):
        self.documents()
        membership = self.membership()
        with CaptureQueriesContext(connection) as counted:
            customer.session_json(self.reviewer, membership)
        with mock.patch.object(customer, 'state_counts', return_value={}), CaptureQueriesContext(connection) as bare:
            customer.session_json(self.reviewer, membership)
        added = [q['sql'] for q in counted.captured_queries if q['sql'] not in {b['sql'] for b in bare.captured_queries}]
        self.assertEqual(len(counted.captured_queries) - len(bare.captured_queries), 1)
        (sql,) = added
        self.assertIn('GROUP BY', sql)
        self.assertIn('"studio_codinground"', sql)  # the round probe, as the queue's count reads it
        self.assertNotIn('EXISTS', sql)

    @override_settings(STORAGES=PLAIN_STATIC)
    def test_the_shell_carries_the_same_counts(self):
        self.documents()
        member = member_client(self.reviewer)
        shell = member.get('/')
        self.assertEqual(shell.status_code, 200)
        found = re.search(r'<body [^>]*data-session-json="([^"]*)"', shell.content.decode())
        carried = json.loads(html.unescape(found.group(1)))
        self.assertEqual(carried['counts'], member.get('/api/session').json()['counts'])
        self.assertEqual(carried['counts']['states']['earlier'], 1)


ICD10_ON_GI = override_settings(ICD10='on', AUTO_ANSWER='off', FEATURE_SPECIALTIES=(f.GI,))


@ICD10_ON_GI
class RoundKeysTests(ApiCase):
    """J7: encounter.round.icd10 - the round was coded with ICD-10-CM on - and encounter.round.date_correction - a send
    that corrected the date of service started the round - in the detail and in each act's answer (customer.round_json).
    The practice is in release 3's feature scope (ICD-10 on), where a date may be corrected."""

    def setUp(self):
        super().setUp()
        category, _ = models.Category.objects.get_or_create(
            slug=f.GI, defaults={'name': 'Gastroenterology', 'profiles_version': 'synthetic@1'})
        models.Workspace.objects.filter(pk=self.ws.pk).update(category=category)

    def send(self, enc, body):
        return self.post_json(f'/api/encounters/{enc.pk}/answers', body)

    def round_shown(self, enc):
        return self.get_json(f'/api/encounters/{enc.pk}')['round']

    def coded(self, **kwargs):
        """A pasted document whose round 1 is done, coded with the settings in force, asking question q1."""
        from tests.support.found_answers import CODES, QUESTIONS
        enc = self.encounter(pdf=False, **kwargs)
        r.write_round(enc, codes=CODES, questions=QUESTIONS)
        return enc

    def keys(self, enc):
        shown = self.round_shown(enc)
        return shown['number'], shown['trigger'], shown['icd10'], shown['date_correction']

    def test_a_round_coded_with_icd10_on_says_so_and_one_coded_with_it_off_does_not(self):
        on = self.coded(title='Synthetic note coded with ICD-10 on')
        self.assertEqual(self.keys(on), (1, Round.UPLOAD, True, False))
        with override_settings(ICD10='off'):
            off = self.coded(title='Synthetic note coded with ICD-10 off')
        self.assertEqual(self.keys(off), (1, Round.UPLOAD, False, False))  # its own mode, never the live setting
        earlier = f.encounter(self.ws, self.reviewer, title='Synthetic note of the earlier system')
        self.assertIsNone(self.round_shown(earlier))  # no round: no block
        for enc in (on, off):
            self.assert_contract(self.get_json(f'/api/encounters/{enc.pk}'), 'encounter')

    def test_a_correction_starts_a_round_that_says_so_and_no_other_round_does(self):
        from tests.support.found_answers import CODES, QUESTIONS, qid
        enc = self.coded(title='Synthetic corrected note')
        corrected = self.send(enc, {'service_date': '2026-10-30'})
        self.assertEqual(corrected.status_code, 201, corrected.content)
        self.assertEqual(corrected.json()['round'], {'number': 2, 'trigger': 'answers', 'finished_at': None,
                                                     'automatic': False, 'found_used': 0, 'icd10': True,
                                                     'date_correction': True})
        self.assertEqual(self.keys(enc), (2, Round.ANSWERS, True, True))  # the detail, as the act answered
        # round 2 fails; Retry starts round 3 with the correction in force: a retry, not a correction
        finish_latest(enc, state=Round.FAILED, failure_kind='busy', error=jobs.FAILURE_TEXT['busy'])
        retried = self.post_json(f'/api/encounters/{enc.pk}/retry')
        self.assertEqual(retried.status_code, 201, retried.content)
        self.assertFalse(retried.json()['round']['date_correction'])
        self.assertEqual(self.keys(enc), (3, Round.RETRY, True, False))
        # round 3 finishes asking q1; an answer alone starts round 4 with the same date in force: not a correction
        third = finish_latest(enc, codes=CODES, questions=QUESTIONS)
        answered = self.send(enc, {'answers': [{'question_id': qid(third, 'q1'), 'text': 'Yes, from the cecum.'}]})
        self.assertEqual(answered.status_code, 201, answered.content)
        self.assertFalse(answered.json()['round']['date_correction'])
        self.assertEqual(self.keys(enc), (4, Round.ANSWERS, True, False))
        # a second correction, to another date, beside an answer: a correction again
        fourth = finish_latest(enc, codes=CODES, questions=QUESTIONS)
        both = self.send(enc, {'service_date': '2026-10-31',
                               'answers': [{'question_id': qid(fourth, 'q1'), 'text': 'From the cecum.'}]})
        self.assertEqual(both.status_code, 201, both.content)
        self.assertTrue(both.json()['round']['date_correction'])
        self.assertEqual(self.keys(enc), (5, Round.ANSWERS, True, True))
        # the same date sent again alone, once its round is coded with it: refused, as release 3 refuses it
        finish_latest(enc)
        again = self.send(enc, {'service_date': '2026-10-31'})
        self.assertEqual((again.status_code, again.json()['error']), (409, decisions.ROUND_CHANGED))
        # each round's key, as the detail would show it were it the latest, read again by round_json alone
        shown = {round_.number: customer.round_json(round_)['date_correction']
                 for round_ in Round.objects.filter(encounter=enc).order_by('number')}
        self.assertEqual(shown, {1: False, 2: True, 3: False, 4: False, 5: True})

    def test_when_the_round_before_was_coded_with_icd10_off_it_cannot_tell_and_says_false(self):
        with override_settings(ICD10='off'):
            enc = self.coded(title='Synthetic note coded before ICD-10 was on')
        corrected = self.send(enc, {'service_date': '2026-10-30'})
        self.assertEqual(corrected.status_code, 201, corrected.content)
        self.assertEqual(state.latest_round(enc).context.get(jobs.CORRECTED_DATE_KEY), '2026-10-30')
        self.assertEqual(corrected.json()['round']['date_correction'], False)
        self.assertEqual(self.keys(enc), (2, Round.ANSWERS, True, False))

    def test_only_an_answers_round_a_member_started_can_say_so(self):
        # rounds no send of the answers endpoint started, written with a corrected date the round before lacks: an
        # automatic round (the answer step's), a retry, an upload's round 1 - none says a correction started it
        enc = self.coded(title='Synthetic note of written rounds')
        first = state.latest_round(enc)
        context = {**first.context, jobs.CORRECTED_DATE_KEY: '2026-10-29'}
        self.assertNotIn(jobs.CORRECTED_DATE_KEY, first.context)
        for number, (trigger, automatic) in enumerate(((Round.ANSWERS, True), (Round.RETRY, False)), start=2):
            with self.subTest(trigger=trigger, automatic=automatic):
                made = Round.objects.create(encounter=enc, revision=first.revision, number=number, trigger=trigger,
                                            context=context, state=Round.DONE,
                                            automatic_from=first if automatic else None)
                self.assertFalse(customer.round_json(made)['date_correction'])
                Round.objects.filter(pk=made.pk).update(context=first.context)  # the next is compared to round 1's
                first = Round.objects.get(pk=made.pk)
        alone = self.encounter(pdf=False, title='Synthetic first round')
        made = Round.objects.create(encounter=alone, revision=alone.current_revision, number=1, trigger=Round.ANSWERS,
                                    context=context, state=Round.DONE)
        self.assertFalse(customer.round_json(made)['date_correction'])  # a round 1 has no round before it
        # the control: the same context on an answers round a member started, after round 1's, says so
        control = Round.objects.create(encounter=enc, revision=first.revision, number=4, trigger=Round.ANSWERS,
                                       context=context, state=Round.DONE)
        self.assertTrue(customer.round_json(control)['date_correction'])

    def test_the_detail_reads_no_statement_more_for_the_correction(self):
        from tests.support.found_answers import qid
        corrected = self.coded(title='Synthetic corrected note')
        self.assertEqual(self.send(corrected, {'service_date': '2026-10-30'}).status_code, 201)
        answered = self.coded(title='Synthetic answered note')
        self.assertEqual(self.send(answered, {'answers': [{'question_id': qid(state.latest_round(answered), 'q1'),
                                                           'text': 'Yes.'}]}).status_code, 201)
        membership = models.Membership.objects.select_related('workspace', 'workspace__category').get(
            user=self.reviewer, workspace=self.ws)
        counted = {}
        for name, enc in (('corrected', corrected), ('answered', answered)):
            with mock.patch.object(customer, 'round_marks', side_effect=AssertionError('read again')), \
                    CaptureQueriesContext(connection) as seen:
                payload = customer.encounter_json(enc, membership, user=self.reviewer)
            counted[name] = len(seen.captured_queries)
            self.assertEqual(payload['round']['date_correction'], name == 'corrected')
        self.assertEqual(counted['corrected'], counted['answered'])
