"""Release 3 as ops/install.py installed it - ICD10 'on', AUTO_ANSWER 'off', FEATURE_SPECIALTIES ('all',) (the lead's
D-X-90, D-X-92 and D-X-140 (3); release 3.2 installs ICD10 'checker', D-R32-7, which only studio/jobs.py tells from
'on' - the checker told the official lists' facts - and the surfaces held here read the two alike: the merged fix's
refutation round 1, F-r1-3-0) - and what the doctor-facing surfaces say of the answers (INT-PREP's refutation of
2ba08eb7e, finding 2, medium).

The defect: with the answer step off no answer is ever found in the document or chosen between passages, yet the
approved report's "Answers this coding review used" was headed "Found in the document, typed or chosen" and closed with
"An answer given by the practice outside the document, or a choice between passages that say different things, is not
part of the medical record. ..." - on every approved report of a round coded with ICD-10 after a typed answer, the
default path at this install - and the document's bundle and the practice export carry that report as it was stored.

Held here, each surface through the real job path, the API and the PDF (tests.support.coding's fake coder; nothing is
sent):
- with the answer step off for the workspace, no surface names a kind of answer the step makes: the approved PDF lists
  the doctor's answer as typed by the practice and closes with the same sentence without the choice; the document's
  bundle (its report, record.json) and the practice export (every stored report, record.json, its tables) carry that
  report; the page and the draft said none of it at 2ba08eb7e already, and are pinned so they keep saying none - in a
  gastroenterology, a neurosurgery and an orthopedic-surgery practice;
- with the step on ('show' or 'auto') the approved report says what 2ba08eb7e's said, word for word; and with the step
  off, a report that lists an answer found in the document (one used while the step was on) still says it, because it
  prints one;
- the step is read as the coding job reads it (studio.features.for_workspace, through customer.answer_step), so a
  practice a scope of slugs leaves out reads it off; with both features off the report stays release 2's
  (tests/test_physician_report_r3.py's parity tests);
- D-X-84: what the approved report says of its answers follows the step when every answer it lists was typed, so its
  export.created row records which way ('offers': True made with the step on, False with it off) and a switch lists it
  earlier and makes it again - and a switch back makes the first copy current again; a report whose words the step does
  not decide records none and stands.
Synthetic data only."""
import io
import json
import tempfile
import zipfile
from contextlib import contextmanager
from pathlib import Path
from unittest import mock

from django.test import TestCase, override_settings
from pypdf import PdfReader

from studio import customer, decisions, jobs, models, record_bundle, state
from studio.fable import client as fable_client
from tests.support import coding as f
from tests.support import found_answers as fa
from tests.support import rounds as r

Round = models.CodingRound
# ops/install.py's three that decide what a report says, as release 3 installed them (ANSWER_EFFORT is inert here;
# release 3.2 installs ICD10 'checker', which these surfaces read as 'on')
INSTALLED = {'ICD10': 'on', 'AUTO_ANSWER': 'off', 'FEATURE_SPECIALTIES': ('all',)}
TYPED = 'No biopsy was taken.'  # the doctor's answer to READER_DX's one question
# round 2, coded after the answer: no question left; L1 ready, L2 not supported, one diagnosis (D1), agreed
READER_2 = f.reader_result(
    [f.pointed(f.code('45385', 'ready', reason='A 6 mm sigmoid polyp was removed by cold snare.'), 'D1'),
     f.pointed(f.code('45380', 'not_supported', reason='No biopsy was taken.'), 'D1')],
    questions=[], diagnoses=[f.diagnosis('K63.5', 'ready', reason='A polyp of the colon is stated.')])
CHECKER_2 = f.checker_result(
    [r.review('L1', '45385', 'agree', reason='The snare removal is documented.'),
     r.review('L2', '45380', 'agree', status='not_supported')],
    diagnosis_reviews=[f.dx_review('D1', 'K63.5', 'agree')])
# the search with the step on, finding nothing - as every gate document's search did (found_accepted 0, D-X-140 (3))
NOTHING_FOUND = r.finder_message([r.found('q1', 'not_documented', answer='', value='')])

# What the approved report says of the answers it lists: with the step off and every answer typed ...
TYPED_NOTE = 'Typed by the practice'
TYPED_CLOSING = ('An answer given by the practice outside the document is not part of the medical record. Where a code '
                 'depends on one, add it to the record (an addendum).')
# ... and otherwise what 2ba08eb7e's said (studio/physician_report.py: its side note and ADDENDUM)
STEP_NOTE = 'Found in the document, typed or chosen'
STEP_CLOSING = ('An answer given by the practice outside the document, or a choice between passages that say different '
                'things, is not part of the medical record. Where a code depends on one, add it to the record (an '
                'addendum).')
# Every wording of a kind of answer the step makes, as any surface words it - the reports (physician_report), the page
# (customer, app.js: the found and chosen labels, the progress step), the activity's sentences, the console's names -
# read case-blind: none may be printed where the step is off and no such answer exists.
STEP_WORDS = ('found in the document', 'typed or chosen', 'between passages', 'document search', 'looking for answers',
              'looked for the answers', 'the coding review read this as', 'not found in the document', 'found answer',
              'chosen reading')


def text_of(data: bytes) -> str:
    """A PDF's text, every page, white space squeezed (as tests/test_physician_report_r3.py reads it)."""
    return ' '.join(' '.join(page.extract_text() or '' for page in PdfReader(io.BytesIO(data)).pages).split())


def step_words(text: str) -> list:
    """The wordings of the step's kinds ``text`` holds, case-blind."""
    folded = text.casefold()
    return [words for words in STEP_WORDS if words in folded]


def recorded_state(export_id):
    """The state the export.created row of export ``export_id`` carries (D-X-84)."""
    return models.AuditEvent.objects.get(event=customer.EXPORT_MADE, data__export=str(export_id)).data.get(
        customer.MADE_FROM)


def installed(**changes):
    return override_settings(**{**INSTALLED, **changes})


class Walk(r.CustomerCase):
    """A document of a new practice, coded as release 3 installs it, whose first round asks one question the doctor
    answers in his own words."""

    def walk(self, slug=f.GI, *, step_on=False):
        """Round 1 of an uploaded document of a new ``slug`` practice coded through the shipped job path (READER_DX and
        CHECKER_DX, one question; with ``step_on`` the search is asked too and finds nothing), the reviewer's typed
        answer through the answers endpoint, round 2 coded the same way (READER_2, CHECKER_2: nothing to search), and L1
        and D1 approved through the decisions endpoint: (the document, its practice, the reviewer's client). Round 1's
        page, as the reviewer read it before answering, is kept as ``first_page``."""
        ws = f.workspace(f'Synthetic {slug} practice', slug=slug)
        user = f.member(ws)
        client = self.client_for(user)
        enc = f.encounter(ws, user, service_date='2026-11-02', insurance='medicare')
        jobs.start_round(enc, f.upload(enc, user), Round.UPLOAD, user)
        first = f.FakeCoder(reader=f.succeeded(r.dx_reader_message(r.READER_DX)),
                            checker=f.succeeded(r.dx_checker_message(r.CHECKER_DX)),
                            answer_finder=f.succeeded(NOTHING_FOUND) if step_on else None)
        with mock.patch.object(fable_client, 'coder', return_value=first):
            jobs.run_job(jobs.claim_next())
        self.assertEqual(first.roles(), ['reader', 'checker', 'answer_finder'] if step_on else ['reader', 'checker'])
        self.first_page = client.get(f'/api/encounters/{enc.pk}').json()
        question = self.first_page['questions'][0]
        sent = client.post(f'/api/encounters/{enc.pk}/answers', content_type='application/json',
                           data=json.dumps({'answers': [{'question_id': question['id'], 'text': TYPED}]}))
        self.assertEqual(sent.status_code, 201, sent.content[:300])
        second = f.FakeCoder(reader=f.succeeded(r.dx_reader_message(READER_2)),
                             checker=f.succeeded(r.dx_checker_message(CHECKER_2)))
        with mock.patch.object(fable_client, 'coder', return_value=second):
            jobs.run_job(jobs.claim_next())
        round_ = state.latest_round(enc)
        self.assertEqual((round_.number, round_.state, second.roles()), (2, Round.DONE, ['reader', 'checker']))
        for line, code, acknowledgement in (('L1', '45385', decisions.ACKNOWLEDGEMENTS['human']),
                                            ('D1', 'K63.5', decisions.DIAGNOSIS_ACKNOWLEDGEMENTS['human'])):
            done = client.post(f'/api/encounters/{enc.pk}/decisions', content_type='application/json', data=json.dumps(
                {'round': 2, 'line': line, 'code': code, 'action': 'approve', 'acknowledgement': acknowledgement,
                 'note': ''}))
            self.assertEqual(done.status_code, 201, done.content[:300])
        return enc, ws, client

    @staticmethod
    def report(client, enc, kind):
        """(status, the export as answered, its PDF's bytes) of a request for the ``kind`` report of the round shown."""
        response = client.post(f'/api/encounters/{enc.pk}/reports', content_type='application/json', data=json.dumps(
            {'kind': kind, 'fmt': 'pdf', 'round': state.latest_round(enc).number}))
        answered = response.json()
        return response.status_code, answered, client.get(answered['download_url']).content

    @staticmethod
    def listed(client, enc, kind='approved') -> list:
        """[(id, current)] of the document's ``kind`` reports as its page lists them, newest first."""
        return [(item['id'], item['current']) for item in client.get(f'/api/encounters/{enc.pk}').json()['reports']
                if item['kind'] == kind]

    def assert_typed_words(self, text):
        """``text``, an approved report's, lists the doctor's typed answer in the practice's words alone."""
        self.assertIn(f'ANSWERS THIS CODING REVIEW USED {TYPED_NOTE}', text)
        self.assertIn(f'Answer: {TYPED}', text)
        self.assertIn(TYPED_CLOSING, text)
        self.assertEqual(step_words(text), [], 'no kind of answer the answer step makes')

    def assert_step_words(self, text, closing=True):
        """``text``, an approved report's, says what 2ba08eb7e's said of its answers - the closing sentence where it
        lists an answer typed or chosen."""
        self.assertIn(f'ANSWERS THIS CODING REVIEW USED {STEP_NOTE}', text)
        self.assertEqual(STEP_CLOSING in text, closing)
        self.assertNotIn(TYPED_NOTE, text)
        self.assertNotIn(TYPED_CLOSING, text)


# --- every doctor-facing surface, as installed ------------------------------------------------------------------------

class InstalledSurfacesTests(Walk, TestCase):
    """Release 3 as installed: the document's every surface names no kind of answer the answer step makes."""

    def test_the_approved_pdf_lists_the_answer_typed_by_the_practice_alone(self):
        for slug in (f.GI, f.NEUROSURGERY, f.ORTHOPEDICS):
            with self.subTest(practice=slug), installed():
                enc, _ws, client = self.walk(slug)
                status, made, data = self.report(client, enc, 'approved')
                self.assertEqual(status, 201)
                text = text_of(data)
                self.assertIn('cpt-studio-customer-export@4', text)  # release 3's report: its diagnosis is listed
                self.assert_typed_words(text)
                self.assertIs(recorded_state(made['id'])['offers'], False, 'its words followed the step: off')
                # the new words pass the customer scan, the document's own words set aside
                scan = r.scan_customer()
                page = client.get(f'/api/encounters/{enc.pk}').json()
                self.assertEqual(scan.scan_pdf(scan.read_pdf(data), scan.scan_context(scan.quotations(page)),
                                               'approved.pdf'), [])

    def test_the_documents_bundle_carries_that_report_and_record_json_names_none(self):
        with installed():
            enc, _ws, client = self.walk()
            self.assertEqual(self.report(client, enc, 'draft')[0], 201)
            self.assertEqual(self.report(client, enc, 'approved')[0], 201)  # the latest report: the bundle's
            answer = client.get(f'/api/encounters/{enc.pk}/bundle')
            self.assertEqual(answer.status_code, 200)
            with zipfile.ZipFile(io.BytesIO(answer.content)) as archive:
                files = {name: archive.read(name) for name in archive.namelist()}
        reports = [name for name in files if name.startswith('reports/')]
        self.assertEqual(len(reports), 1)
        self.assertIn('-approved-', reports[0])
        self.assert_typed_words(text_of(files[reports[0]]))
        record = files['record.json'].decode('utf-8')
        self.assertEqual(step_words(record), [])
        rounds = json.loads(record)['rounds']
        self.assertEqual([[answer['kind'] for answer in item['answers']] for item in rounds], [['practice'], []])
        self.assertEqual([item['found_answers'] for item in rounds], [[], []])

    def test_the_practice_export_carries_that_report_and_names_none(self):
        with installed():
            enc, ws, client = self.walk()
            self.assertEqual(self.report(client, enc, 'draft')[0], 201)
            self.assertEqual(self.report(client, enc, 'approved')[0], 201)
            with tempfile.TemporaryDirectory() as scratch:
                folder = Path(scratch) / 'export'
                summary = record_bundle.export_practice(ws, folder)
                files = {str(path.relative_to(folder)): path.read_bytes() for path in folder.rglob('*')
                         if path.is_file()}
        self.assertEqual((summary['documents'], summary['reports'], summary['found_answers']), (1, 2, 0))
        reports = sorted(name for name in files if '/reports/' in name)
        self.assertEqual(len(reports), 2)
        for name in reports:
            with self.subTest(report=name):
                text = text_of(files[name])
                if '-approved-' in name:
                    self.assert_typed_words(text)
                self.assertEqual(step_words(text), [])
        for name, data in files.items():
            if not name.endswith('.pdf'):  # the original (a synthetic PDF's bytes), record.json, the tables, manifests
                with self.subTest(file=name):
                    self.assertEqual(step_words(data.decode('utf-8', 'replace')), [])

    def test_the_page_and_the_draft_name_none_as_at_2ba08eb7e(self):
        # these surfaces were right at 2ba08eb7e already (the refutation's probe: the page JSON, the draft and
        # record.json held none of these words): pinned, so the step's words never reach them
        with installed():
            enc, _ws, client = self.walk()
            status, _made, data = self.report(client, enc, 'draft')
            self.assertEqual(status, 201)
            self.assertEqual(step_words(text_of(data)), [])
            page = client.get(f'/api/encounters/{enc.pk}').json()
        for name, shown in (('round 1, before the answer', self.first_page), ('round 2', page)):
            with self.subTest(page=name):
                self.assertEqual(step_words(json.dumps(shown, ensure_ascii=False)), [])
        # what the page script would label as the step's: a question's found answer, an answer of the found or chosen
        # kind, the search's progress step, a count of the answers found a round was coded with
        self.assertEqual([question['found'] for question in self.first_page['questions']], [None])
        self.assertEqual([answer['kind'] for answer in page['answers']], ['practice'])
        self.assertEqual((page['progress']['phase'], page['round']['found_used'], page['round']['automatic']),
                         ('done', 0, False))


# --- the answer step on, and a found answer listed with it off --------------------------------------------------------

class StepWordsTests(fa.FoundAnswersMixin, Walk, TestCase):
    """Where the answer step can make an answer - on for the workspace, or one it made listed - the approved report says
    what 2ba08eb7e's said."""

    def test_with_the_step_on_the_approved_report_says_what_it_said(self):
        for auto_answer in ('show', 'auto'):
            with self.subTest(auto_answer=auto_answer), installed(AUTO_ANSWER=auto_answer):
                enc, _ws, client = self.walk(step_on=True)
                status, _made, data = self.report(client, enc, 'approved')
                self.assertEqual(status, 201)
                self.assert_step_words(text_of(data))

    def test_with_the_step_off_a_report_listing_a_found_answer_still_names_it(self):
        # used while the step was on (FoundAnswersMixin: round 1 searched, its found answer accepted; round 2 coded with
        # it after the reviewer's Use); the step off now changes nothing the report says - it prints the found answer
        with installed(AUTO_ANSWER='show'):
            enc, _first, row = self.searched()
            self.members_round(enc, row)
            self.assertEqual(self.decide(enc, 'L1', '45385', 'approve').status_code, 201)
        with installed():
            status, made, data = self.report(self.client, enc, 'approved')
            self.assertEqual(status, 201)
            text = text_of(data)
            self.assert_step_words(text, closing=False)  # it lists no typed or chosen answer
            self.assertIn(f'Found in the document (page {fa.quote(fa.BIOPSY)["page"]})', text)
            self.assertIsNone(recorded_state(made['id'])['offers'], 'the step decides nothing it says')
        with installed(AUTO_ANSWER='show'):
            self.assertEqual(self.listed(self.client, enc), [(made['id'], True)])
            self.assertEqual(self.report(self.client, enc, 'approved')[:2][0], 200, 'answered again: nothing changed')


# --- D-X-84: the approved report's state carries the step when its words follow it ------------------------------------

class ApprovedReportStateTests(fa.FoundAnswersMixin, Walk, TestCase):
    """A stored approved report is answered again only while what it says of its answers is what it would say now."""

    def test_one_made_with_the_step_on_is_listed_earlier_once_it_is_off_and_made_again_in_the_practices_words(self):
        with installed(AUTO_ANSWER='show'):
            enc, _ws, client = self.walk(step_on=True)
            status, first, data = self.report(client, enc, 'approved')
            self.assertEqual(status, 201)
            self.assert_step_words(text_of(data))
        with installed():
            self.assertEqual(self.listed(client, enc), [(first['id'], False)], 'it says what the page no longer can')
            status, fresh, data = self.report(client, enc, 'approved')
            self.assertEqual(status, 201)
            self.assertNotEqual(fresh['id'], first['id'])
            self.assert_typed_words(text_of(data))
            self.assertEqual((recorded_state(first['id'])['offers'], recorded_state(fresh['id'])['offers']),
                             (True, False))
            self.assertEqual(self.report(client, enc, 'approved')[:2][1]['id'], fresh['id'])

    def test_one_made_with_the_step_off_is_made_again_once_it_is_on_and_answered_again_once_it_is_off(self):
        with installed():
            enc, _ws, client = self.walk()
            status, first, data = self.report(client, enc, 'approved')
            self.assertEqual(status, 201)
            self.assertIs(recorded_state(first['id'])['offers'], False)
            self.assertEqual(self.listed(client, enc), [(first['id'], True)])
        with installed(AUTO_ANSWER='auto'):
            self.assertEqual(self.listed(client, enc), [(first['id'], False)])
            status, second, data = self.report(client, enc, 'approved')
            self.assertEqual(status, 201)
            self.assert_step_words(text_of(data))
            self.assertIs(recorded_state(second['id'])['offers'], True)
        with installed(AUTO_ANSWER='show'):  # 'show' or 'auto': the same words, so the same copy
            self.assertEqual(self.listed(client, enc), [(second['id'], True), (first['id'], False)])
            self.assertEqual(self.report(client, enc, 'approved')[:2][0], 200)
        with installed():  # off again: the first copy says what the report says now, and is answered
            self.assertEqual(self.listed(client, enc), [(second['id'], False), (first['id'], True)])
            status, again, _data = self.report(client, enc, 'approved')
            self.assertEqual((status, again['id']), (200, first['id']))
            self.assertIs(again['current'], True, 'the 200 says current, as the page lists it (refutation round 3)')
        self.assertEqual(models.ExportArtifact.objects.filter(encounter=enc, kind='approved').count(), 2)

    def test_a_scope_that_leaves_the_practice_out_reads_the_step_off_as_the_coding_job_does(self):
        with installed(AUTO_ANSWER='show'):
            enc, _ws, client = self.walk(f.NEUROSURGERY, step_on=True)
            status, first, _data = self.report(client, enc, 'approved')
            self.assertEqual(status, 201)
        with installed(AUTO_ANSWER='show', FEATURE_SPECIALTIES=(f.GI,)):  # the switch on; the practice outside
            self.assertEqual(self.listed(client, enc), [(first['id'], False)])
            status, fresh, data = self.report(client, enc, 'approved')
            self.assertEqual(status, 201)
            self.assert_typed_words(text_of(data))
            self.assertIs(recorded_state(fresh['id'])['offers'], False)

    def test_a_report_listing_no_answer_carries_no_step_and_stands(self):
        with installed(AUTO_ANSWER='show'):
            enc, _first, _row = self.searched()  # round 1, asked two questions; nothing answered before it
            self.assertEqual(self.decide(enc, 'L1', '45385', 'approve').status_code, 201)
            status, made, data = self.report(self.client, enc, 'approved')
            self.assertEqual(status, 201)
            self.assertNotIn('ANSWERS THIS CODING REVIEW USED', text_of(data))
            self.assertIsNone(recorded_state(made['id'])['offers'])
        with installed():
            self.assertEqual(self.listed(self.client, enc), [(made['id'], True)])
            self.assertEqual(self.report(self.client, enc, 'approved')[:2][1]['id'], made['id'])
