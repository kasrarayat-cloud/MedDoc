"""The model-words item (the owner's rule of 2026-12-19, the lead's D1148 and D1160 point 4: "ok i jsut dont want
customer or ppl knmwo whatagent we are use"): EVERY field the coding review writes passes the vendor-name filter
(customer.shown) before any customer surface shows it - the page and its API, record.json, the bundle and the practice
export (codes.csv, decisions.csv, diagnoses.csv, audit.csv, the manifest), the physician PDF and the Excel file, the
bulk upload's date card - while a quote CPT Studio verified to be the document's own text stays as written. Each path
below was served as written at 5d36d717 (release 4.7's head), and each test fails there:

- DQR-2: a code line's modifiers (customer._modifiers), each read as it reads in the list - "the system" mid-list, as
  the reports' one-list filter has printed it since refutation round 3 (R3-1-4), so the page and the PDF agree;
- DQR-3: a diagnosis's "code" of no ICD-10-CM shape (fable.result.diagnosis_code keeps it as written), and that code
  wherever it is repeated: a pointer naming its line, a question's codes, the official list's note ("Written as ...:
  not an ICD-10-CM code shape."), a decision on its line (the API's answer, the activity, record.json's decisions,
  decisions.csv, audit.csv);
- D1154's bulk item: the date card's quotes, a read's own words (read A's matched to the PDF's text with case folded,
  B's and the referee's possibly placed by the page they name alone - never VERIFIED in the owner's sense);
- the practice export's audit trail: a send's usage block, the provider's own words, which names the model that served a
  fallback message ({'type': 'fallback_message', 'model': ...});
- Dictation: what the writer says a fact's answer lacks (its `missing`), shown in the review's facts and on its flag,
  never printed in the note - while the doctor's own dictated words, and the note he signs, are never filtered.

A real CPT, HCPCS or ICD-10-CM code, and a real modifier, holds no name and is never changed. A page names a line by
the code it shows, so a decision posted with a filtered code is recorded on its line under the stored code (studio.api
reads it back: customer.stored_code), and an approval of such a line still stands in the approved report. Synthetic
rounds only, written in the shape studio.jobs stores; nothing reaches the network.

The repair after the item's one refutation (the lead's D1171), each test failing at 7942f726:

- L1: the practice export's audit trail leaves out, BY KEY, every AuditEvent key in which CPT Studio itself wrote an AI
  model's or vendor's id (record_bundle.VENDOR_ID_KEYS: every transcription's speech model id, and the old pipeline's
  participant names) - the stored rows keep them for the operators;
- L3: Dictation's cards that never print show the words a source whose labels fail QUOTED through the filter - his own
  dictated words, and the writer's text a sentence's Keep prints (N1), as written.

The repair after the repair's own refutation (the lead's D1212), each test failing at 45f7723a:

- LEAK-1: a sentence's card names the words its source QUOTED through the filter too - they are not the writer's text
  its Keep prints (sentence.writer_text, the card's detail: N1), which stays as written;
- LOSS-1 and HOLD-4: a diagnosis is held by its STORED row's decidability - customer.diagnosis_json serves 'decidable'
  only where the vendor-name filter rewrote its code - so every other diagnosis is served as before (its control, a
  round with no vendor name, holds at 45f7723a too).

The merge of release 4.8 into the cost release (D1217 (d)): the control count's provider.counting row writes
request_sha256 as the digest of the control request of the refused request's own model (studio.jobs.account_refusal,
the cost release's bench patch) - a digest, as every provider.counting row's request_sha256 is, never a name:
DIGEST_KEYS exempts that one key, and only while every value written there is a sha256 digest.

(The page's rule - K2 by status, and since D1212 by the stored code - is app.test.cjs's.) The speech engine is the
in-process fake; nothing is sent."""
import ast
import csv
import io
import itertools
import json
import random
import re
import string
import tempfile
import uuid
import zipfile
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import timezone

from dictation import worker
from dictation.speech import client as speech_client
from dictation.speech import elevenlabs, fake
from studio import audit, bulk, customer, decisions, models, record_bundle
from studio.reference import icd10cm
from tests import dictation_note_support as ns
from tests import dictation_speech_support as speech
from tests import dictation_support as ds
from tests import test_dictation_table_round16 as r16
from tests.support import rounds as r

Round, Encounter, Decision = models.CodingRound, models.Encounter, models.CodeDecision
# what no customer surface may carry: the denylist's names (studio.customer.NAMES), and a model family after them
NAMES = ('claude', 'gemini', 'openai', 'anthropic', 'fable', 'corti', 'astra', 'google', 'opus')
PASSAGE = 'Synthetic note. Dr. Claude Martin saw the patient. A 6 mm polyp was removed. Plan as above.'
DOCTOR = 'Dr. Claude Martin saw the patient.'  # the document's own words: a verified quote, shown as written


def not_a_shape(code):
    """The official list's fact of ``code`` - no ICD-10-CM shape - as studio.reference.icd10cm writes it (no statement
    runs for a code of no shape), its sentence repeating the code as written."""
    fact = icd10cm.check_codes([code], None)[code]
    assert fact['state'] == 'not_a_shape' and code in fact['text'], fact
    return fact


def code_rows():
    """L1: a modifier naming a model mid-list, another a vendor, and pointers to D1 (a vendor's name as its "code") and
    D3; its one quote the document's own words, verbatim. L2: a vendor's name as its FIRST modifier."""
    first = r.row('45385', 'needs_review', modifiers=['59', 'per Claude 3 Opus', 'Gemini'], line='L1',
                  evidence=[{'quote': DOCTOR, 'page': 1}])
    first['diagnosis_pointers'] = ['D1', 'D3']
    first['second_check']['diagnosis_pointers'] = ['D3', 'D1']  # differs: shown beside
    second = r.row('45380', 'ready', modifiers=['Claude', 'XS'], line='L2')
    return [first, second]


def diagnosis_rows():
    """D1: a vendor's name as its code (6 characters: a decision holds it); D2: a model's name (15: none does); D3: a
    real code."""
    return [r.diagnosis_row('D1', 'Gemini', 'needs_review', reference=not_a_shape('Gemini')),
            r.diagnosis_row('D2', 'Claude Opus 4.5', 'needs_review', reference=not_a_shape('Claude Opus 4.5')),
            r.diagnosis_row('D3', 'K63.5', 'ready')]


def leaks(text):
    """The vendor and model names ``text`` holds (case aside)."""
    folded = text.lower()
    return [name for name in NAMES if name in folded]


class ModelWordsCase(r.CustomerCase, TestCase):
    def setUp(self):
        super().setUp()
        self.client = self.client_for(self.reviewer)
        self.sc = r.scan_customer()
        self.membership = models.Membership.objects.get(user=self.reviewer, workspace=self.ws)

    def written(self, codes=None, diagnoses=None, *, questions=None):
        """A document coded with ICD-10 on: ``codes`` and ``diagnoses`` (code_rows and diagnosis_rows by default), the
        document's passage cited on page 1, and a question naming L1 and D1."""
        enc = self.encounter(pdf=True)
        questions = [{'id': 'q1', 'text': 'Which site was it?', 'codes': [], 'lines': ['L1', 'D1'],
                      'source': 'reader'}] if questions is None else questions
        round_ = r.write_round(enc, codes=code_rows() if codes is None else codes,
                               diagnoses=diagnosis_rows() if diagnoses is None else diagnoses, questions=questions,
                               citations={'_document': [{'text': PASSAGE, 'page': 1, 'source': 'reader'}]},
                               diagnosis_reference={'service_date_used': None, 'lookups': [], 'cpt_lines': {}})
        Round.objects.filter(pk=round_.pk).update(context={**round_.context, 'icd10': 'on'})
        return enc

    def detail(self, enc) -> dict:
        answer = self.client.get(f'/api/encounters/{enc.pk}')
        self.assertEqual(answer.status_code, 200)
        return answer.json()

    def scanned(self, payload, document=None):
        """The shipped scanner's hits on a customer payload (ops/scan_customer.py: its denylist; the document's own
        quotations - ``document``'s, an encounter payload, ``payload``'s own by default - set aside, a model-written
        field scanned whole)."""
        return self.sc.scan_json(payload, self.sc.scan_context(self.sc.quotations(document or payload)))

    def decide_dx(self, enc, line, code, action):
        """A diagnosis decision as the page sends it: the code it shows; an approval with the diagnosis attestation."""
        body = {'round': Round.objects.get(encounter=enc).number, 'line': line, 'code': code, 'action': action,
                'note': '', 'acknowledgement': decisions.DIAGNOSIS_ACKNOWLEDGEMENTS['human'] if action == 'approve'
                else ''}
        return self.client.post(f'/api/encounters/{enc.pk}/decisions', data=json.dumps(body),
                                content_type='application/json')

    def export(self):
        """The practice export (studio.record_bundle.export_practice): {file name: text} of its tables and manifest."""
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name) / 'export'
        record_bundle.export_practice(self.ws, root)
        return {name: (root / name).read_text(encoding='utf-8') for name in
                ('codes.csv', 'decisions.csv', 'diagnoses.csv', 'audit.csv', 'manifest.json')}


# --- DQR-2: a code line's modifiers --------------------------------------------------------------------------------------

@override_settings(EXPORT_LIMIT_PER_MEMBER=(10_000, 600), EXPORT_LIMIT_PER_WORKSPACE=(10_000, 3600))
class ModifierTests(ModelWordsCase):
    def test_every_surface_shows_a_modifier_through_the_filter_as_it_reads_in_the_list(self):
        enc = self.written()
        lines = {code['line']: code for code in self.detail(enc)['codes']}
        # mid-list "the system", as the reports' one-list filter prints it; at the head of the list "The system"
        self.assertEqual(lines['L1']['modifiers'], ['59', 'per the system', 'the system'])
        self.assertEqual(lines['L2']['modifiers'], ['The system', 'XS'])
        record = record_bundle.record_json(enc, self.membership)
        for block in (record['document']['codes'], record['rounds'][0]['codes']):
            with self.subTest(block='record.json'):
                self.assertEqual([code['modifiers'] for code in block],
                                 [['59', 'per the system', 'the system'], ['The system', 'XS']])
        codes = list(csv.DictReader(io.StringIO(self.export()['codes.csv'])))
        self.assertEqual([json.loads(row['modifiers']) for row in codes],
                         [['59', 'per the system', 'the system'], ['The system', 'XS']])
        # the PDF prints the list as the page shows it - its words as before this item: the same filter, read as a list
        text = self.report_text(enc, 'draft')
        self.assertIn('Modifiers: 59, per the system, the system', text)
        self.assertIn('Modifiers: The system, XS', text)

    def test_a_real_modifier_is_never_changed(self):
        modifiers = [''.join(pair) for pair in itertools.product(string.ascii_uppercase + string.digits, repeat=2)]
        self.assertEqual(customer._modifiers(modifiers), modifiers)
        self.assertEqual(customer._modifiers(['59', ' ', 'XS', 7]), None)  # a modifier of another shape: none, as before
        self.assertEqual(customer._modifiers(['59', ' ', 'XS']), ['59', 'XS'])  # a blank one is still never shown
        self.assertIsNone(customer._modifiers(None))


# --- DQR-3: a diagnosis's code of no ICD-10-CM shape, wherever it is repeated -------------------------------------------

@override_settings(EXPORT_LIMIT_PER_MEMBER=(10_000, 600), EXPORT_LIMIT_PER_WORKSPACE=(10_000, 3600))
class DiagnosisCodeTests(ModelWordsCase):
    def test_the_api_shows_the_code_its_pointers_its_question_and_its_note_through_the_filter(self):
        payload = self.detail(self.written())
        dx = {item['line']: item for item in payload['diagnoses']}
        self.assertEqual([dx[line]['code'] for line in ('D1', 'D2', 'D3')], ['The system', 'The system', 'K63.5'])
        self.assertEqual(dx['D1']['reference']['text'], 'Written as the system: not an ICD-10-CM code shape.')
        self.assertEqual(dx['D2']['reference']['text'], 'Written as the system: not an ICD-10-CM code shape.')
        lines = {code['line']: code for code in payload['codes']}
        self.assertEqual(lines['L1']['diagnoses'], [{'letter': 'A', 'line': 'D1', 'code': 'The system'},
                                                    {'letter': 'C', 'line': 'D3', 'code': 'K63.5'}])
        self.assertEqual(lines['L1']['second_check_diagnoses'], [{'letter': 'C', 'line': 'D3', 'code': 'K63.5'},
                                                                 {'letter': 'A', 'line': 'D1', 'code': 'The system'}])
        self.assertEqual(payload['questions'][0]['codes'], ['45385', 'The system'])
        # the document's own words stay as written (D1148), so the shipped scanner, which sets them aside, finds none
        self.assertEqual(lines['L1']['quotes'], [{'text': DOCTOR, 'page': 1}])
        self.assertEqual(self.scanned(payload), [])

    def test_a_note_checked_again_on_reading_passes_the_filter_too(self):
        # a lookup that failed when the round was coded (not_checked) is checked again when the page is read: the fact
        # found now repeats the code as written, and is shown through the filter as the stored one is
        stored = icd10cm.not_checked(['Gemini'])['Gemini']
        enc = self.written(diagnoses=[r.diagnosis_row('D1', 'Gemini', 'needs_review', reference=stored),
                                      r.diagnosis_row('D3', 'K63.5', 'ready')])
        (first, _third) = self.detail(enc)['diagnoses']
        self.assertEqual(first['reference'], {'state': 'not_a_shape', 'checked_on_read': True,
                                              'text': 'Written as the system: not an ICD-10-CM code shape. '
                                                      'Checked when this page was opened.'})

    def test_record_json_the_bundle_and_the_practice_export_show_it_as_the_page_does(self):
        enc = self.written()
        record = record_bundle.record_json(enc, self.membership)
        for name, block in (('document', record['document']), ('round', record['rounds'][0])):
            with self.subTest(block=name):
                self.assertEqual([item['code'] for item in block['diagnoses']], ['The system', 'The system', 'K63.5'])
                self.assertEqual(block['codes'][0]['diagnoses'][0]['code'], 'The system')
                self.assertEqual(block['questions'][0]['codes'], ['45385', 'The system'])
        self.assertEqual(self.scanned(record, record['document']), [])
        answer = self.client.get(f'/api/encounters/{enc.pk}/bundle')
        self.assertEqual(answer.status_code, 200)
        with zipfile.ZipFile(io.BytesIO(answer.content)) as bundle:
            self.assertEqual(json.loads(bundle.read('record.json'))['rounds'], json.loads(json.dumps(record['rounds'])))
        files = self.export()
        diagnoses = list(csv.DictReader(io.StringIO(files['diagnoses.csv'])))
        self.assertEqual([(row['code'], row['note']) for row in diagnoses[:2]],
                         [('The system', 'Written as the system: not an ICD-10-CM code shape.')] * 2)
        for name, text in files.items():
            with self.subTest(file=name):
                self.assertEqual(leaks(text), [])

    def test_the_pdf_prints_it_as_the_page_shows_it(self):
        text = self.report_text(self.written(), 'draft')
        self.assertIn('A The system', text)
        self.assertIn('Written as the system: not an ICD-10-CM code shape.', text)
        self.assertIn('Diagnoses: A The system · C K63.5', text)
        self.assertEqual(text.count('Claude'), 1)  # the document's own words, once (its quote, verbatim)
        self.assertIn(f'“{DOCTOR}”', text)
        for name in ('Gemini', 'Opus', 'OpenAI', 'Anthropic'):
            with self.subTest(name=name):
                self.assertNotIn(name, text)


# --- a decision on such a line: named by the code shown, recorded under the stored one ------------------------------

@override_settings(EXPORT_LIMIT_PER_MEMBER=(10_000, 600), EXPORT_LIMIT_PER_WORKSPACE=(10_000, 3600))
class DecisionTests(ModelWordsCase):
    def test_a_decision_posted_with_the_code_shown_is_recorded_on_its_line_under_the_stored_code(self):
        enc = self.written()
        answer = self.decide_dx(enc, 'D1', 'The system', 'reject')  # what the page shows, and so sends back
        self.assertEqual(answer.status_code, 201, answer.content)
        self.assertEqual((answer.json()['line'], answer.json()['code']), ('D1', 'The system'))
        stored = Decision.objects.get(encounter=enc)
        self.assertEqual((stored.line, stored.code, stored.action), ('D1', 'Gemini', Decision.REJECT))  # its row's own
        self.assertEqual(self.detail(enc)['diagnoses'][0]['decision']['action'], Decision.REJECT)

    def test_every_surface_names_a_decision_on_such_a_line_by_the_code_shown(self):
        enc = self.written()
        answer = self.decide_dx(enc, 'D1', 'Gemini', 'reject')  # a client that holds the stored code, as before
        self.assertEqual(answer.status_code, 201, answer.content)
        self.assertEqual((answer.json()['line'], answer.json()['code']), ('D1', 'The system'))
        payload = self.detail(enc)
        self.assertEqual(payload['diagnoses'][0]['decision']['action'], Decision.REJECT)
        self.assertIn(f'{self.reviewer.label()} rejected D1 The system.', [item['text'] for item in payload['activity']])
        self.assertEqual(self.scanned(payload), [])
        record = record_bundle.record_json(enc, self.membership)
        self.assertEqual([(item['line'], item['code']) for item in record['rounds'][0]['decisions']],
                         [('D1', 'The system')])
        files = self.export()
        self.assertEqual([row['code'] for row in csv.DictReader(io.StringIO(files['decisions.csv']))], ['The system'])
        trail = [json.loads(row['data']) for row in csv.DictReader(io.StringIO(files['audit.csv']))
                 if row['event'] == 'decision.recorded']
        self.assertEqual([item['code'] for item in trail], ['The system'])
        self.assertEqual(json.loads(files['manifest.json'])['decisions'][0]['code'], 'The system')
        for name, text in files.items():
            with self.subTest(file=name):
                self.assertEqual(leaks(text), [])

    def test_any_other_code_is_refused_as_before_and_a_real_code_answers_as_it_is(self):
        enc = self.written()
        self.assertEqual(self.decide_dx(enc, 'D1', 'Claude', 'reject').status_code, 409)  # shows as no line's code
        self.assertEqual(self.decide_dx(enc, 'D3', 'The system', 'reject').status_code, 409)  # D3's is K63.5
        self.assertEqual(self.decide_dx(enc, 'L1', 'The system', 'reject').status_code, 409)
        self.assertEqual(self.decide_dx(enc, 'D2', 'The system', 'reject').status_code, 409)  # no decision holds its code
        self.assertFalse(Decision.objects.filter(encounter=enc).exists())
        self.assertEqual(self.decide(enc, 'L1', '45385', 'reject').json()['code'], '45385')  # a real code: as it is
        self.assertEqual(customer.stored_code(enc, 1, 'D1', 'The system'), 'Gemini')
        self.assertIsNone(customer.stored_code(enc, 1, 'D1', 'Gemini'))  # the stored code itself: nothing to read back
        self.assertIsNone(customer.stored_code(enc, 2, 'D1', 'The system'))  # another round's
        self.assertIsNone(customer.stored_code(enc, 1, 'D9', 'The system'))  # no such line

    def test_an_approval_of_such_a_line_stands_in_the_approved_report_and_the_excel_file(self):
        enc = self.written()
        self.assertEqual(self.decide(enc, 'L1', '45385', 'approve').status_code, 201)
        self.assertEqual(self.decide_dx(enc, 'D1', 'The system', 'approve').status_code, 201)
        text = self.report_text(enc, 'approved')
        self.assertIn('1 code approved · 1 diagnosis approved', text)
        self.assertIn('A The system', text)
        self.assertIn(f'“{DOCTOR}”', text)  # L1's quote: the document's own words, verbatim
        self.assertEqual(leaks(text.replace(DOCTOR, '')), [])
        shown = self.client.get(f'/api/encounters/{enc.pk}').json()['round']['number']
        made = self.client.post(f'/api/encounters/{enc.pk}/reports', data=json.dumps(
            {'kind': 'approved', 'fmt': 'xlsx', 'round': shown}), content_type='application/json')
        self.assertEqual(made.status_code, 201, made.content)
        body = self.client.get(made.json()['download_url']).content
        with zipfile.ZipFile(io.BytesIO(body)) as book:
            sheets = ' '.join(book.read(name).decode('utf-8') for name in book.namelist() if name.endswith('.xml'))
        self.assertIn('The system', sheets)
        self.assertEqual(leaks(sheets), [])


# --- the repair after the repair's refutation (the lead's D1212 (b)): a diagnosis held by its STORED code -------------

@override_settings(EXPORT_LIMIT_PER_MEMBER=(10_000, 600), EXPORT_LIMIT_PER_WORKSPACE=(10_000, 3600))
class StoredCodeDecidableTests(ModelWordsCase):
    """MW-R-LOSS-1 and MW-R-HOLD-4 (the lead's D1212 (b)): the page holds a diagnosis - "This code cannot be approved
    here." - only where no decision can hold its STORED code (decisions.decidable_code, the fact the reports print by:
    studio.exports' 'decidable'). A code the vendor-name filter rewrote is not the code stored, so such a diagnosis
    carries 'decidable'; every other diagnosis is served exactly as before - the contract's listed keys alone - so a
    round with no vendor name is unchanged, and the page measures its code as release 3 drew it (app.test.cjs)."""

    def answer(self, enc, user):
        response = self.client_for(user).get(f'/api/encounters/{enc.pk}')
        self.assertEqual(response.status_code, 200)
        return response

    def test_decidable_is_served_where_the_filter_rewrote_the_code_and_nowhere_else(self):
        enc = self.written(questions=[], diagnoses=[
            r.diagnosis_row('D1', 'Claude', 'ready', reference=not_a_shape('Claude')),  # HOLD-4: 6 characters stored
            r.diagnosis_row('D2', 'Claude Opus 4.5', 'needs_review', reference=not_a_shape('Claude Opus 4.5')),  # 15
            r.diagnosis_row('D3', 'Gemini', 'needs_answer', question='Which site?', reference=not_a_shape('Gemini')),
            r.diagnosis_row('D4', 'M54.50 or M54.59', 'needs_answer', question='Which low back pain code applies?',
                            reference=not_a_shape('M54.50 or M54.59')),  # LOSS-1's: no name, served as stored
            r.diagnosis_row('D5', 'R10.9 / R19.7', 'not_supported', reference=not_a_shape('R10.9 / R19.7')),
            r.diagnosis_row('D6', 'K63.5', 'ready')])
        listed = set(self.sc.CONTRACT['types']['diagnosis']['keys'])
        for role, user, offered in (('reviewer', self.reviewer, ['approve', 'reject']), ('viewer', self.viewer, [])):
            with self.subTest(role=role):
                payload = self.answer(enc, user).json()
                self.assertEqual(self.sc.shape_problems(payload, self.sc.CONTRACT['encounter']), [])
                dx = {item['line']: item for item in payload['diagnoses']}
                self.assertEqual([dx[line]['code'] for line in sorted(dx)],
                                 ['The system'] * 3 + ['M54.50 or M54.59', 'R10.9 / R19.7', 'K63.5'])
                self.assertEqual({line: item['decidable'] for line, item in dx.items() if 'decidable' in item},
                                 {'D1': True, 'D2': False, 'D3': True})
                self.assertEqual({line: sorted(set(item) - listed) for line, item in dx.items()},
                                 {'D1': ['decidable'], 'D2': ['decidable'], 'D3': ['decidable'], 'D4': [], 'D5': [],
                                  'D6': []})
                # each decided on its stored code (HOLD-4's D1: offered to a reviewer, as before the filter)
                self.assertEqual({line: item['allowed_actions'] for line, item in dx.items()},
                                 {'D1': offered, 'D2': [], 'D3': [], 'D4': [], 'D5': [], 'D6': offered})

    def test_a_round_with_no_vendor_name_carries_no_new_key_on_any_surface(self):
        enc = self.written(questions=[], codes=[r.row('45385', 'ready', line='L1')], diagnoses=[
            r.diagnosis_row('D1', 'K63.5', 'ready'),
            r.diagnosis_row('D2', 'M54.50 or M54.59', 'needs_answer', question='Which low back pain code applies?',
                            reference=not_a_shape('M54.50 or M54.59')),
            r.diagnosis_row('D3', 'R10.9 / R19.7', 'not_supported', reference=not_a_shape('R10.9 / R19.7'))])
        listed = sorted(self.sc.CONTRACT['types']['diagnosis']['keys'])
        response = self.answer(enc, self.reviewer)
        self.assertNotIn(b'decidable', response.content)
        record = record_bundle.record_json(enc, self.membership)
        self.assertNotIn('decidable', json.dumps(record))
        for name, items in (('the API', response.json()['diagnoses']), ('record.json', record['document']['diagnoses']),
                            ("record.json's round", record['rounds'][0]['diagnoses'])):
            with self.subTest(surface=name):
                self.assertEqual([sorted(item) for item in items], [listed] * 3)


# --- D1154: the bulk upload's date card -----------------------------------------------------------------------------------

class DateCardTests(ModelWordsCase):
    def bulk_document(self, read, *, state_=bulk.NEEDS_DATE):
        enc = self.encounter(pdf=True)
        values = {**enc.user_values, bulk.BATCH_KEY: str(uuid.uuid4()), bulk.DATE_READ_KEY: read}
        Encounter.objects.filter(pk=enc.pk).update(state=state_, user_values=values)
        enc.refresh_from_db()
        return enc

    def test_a_waiting_cards_quotes_pass_the_filter(self):
        enc = self.bulk_document({
            'source': None, 'reason': 'unsure', 'at': '2026-12-20T05:00:00+00:00',
            'suggested': {'date': '2026-09-12', 'quote': 'Per OpenAI, seen 09/12/2026', 'page': 1, 'read': 'c',
                          'why': 'Fable read the header.'},
            'found': [{'date': '2026-07-11', 'quote': 'Seen by Claude on 07/11/2026', 'read': 'a'},
                      {'date': '2026-07-12', 'quote': 'Gemini 2.5 stamp 07/12/2026', 'read': 'b', 'event': 'a visit',
                       'this_encounter': False}]})
        card = self.detail(enc)['date_read']
        self.assertEqual(card['suggested']['quote'], 'Per the system, seen 09/12/2026')
        self.assertEqual(card['suggested']['why'], 'The system read the header.')  # as before this item
        self.assertEqual([item['quote'] for item in card['found']],
                         ['Seen by the system on 07/11/2026', 'The system stamp 07/12/2026'])
        rows = self.client.get(f'/api/bulk?batch={enc.user_values[bulk.BATCH_KEY]}').json()['documents']
        self.assertEqual([row['date'] for row in rows], [card])
        self.assertEqual(leaks(json.dumps(card)), [])
        record = record_bundle.record_json(enc, self.membership)
        self.assertEqual(record['document']['date_read'], card)

    def test_a_settled_dates_words_pass_the_filter(self):
        enc = self.bulk_document({'source': bulk.AGREED, 'reads': ['a', 'b'], 'quote': 'Anthropic noted 2026-09-12',
                                  'page': 1, 'at': '2026-12-20T05:00:00+00:00'}, state_=bulk.READING)
        r.write_round(enc, codes=[r.row('45385', 'ready')])  # settled: its round 1 coded
        card = self.detail(enc)['date_read']
        self.assertEqual((card['source'], card['quote'], card['page']), (bulk.AGREED, 'The system noted 2026-09-12', 1))

    def test_a_quote_changes_only_where_the_filter_finds_a_name(self):
        quote = 'Date of service: 09/12/2026 (organ of Corti exam)'  # "Corti" alone is a name to the filter: replaced
        plain = 'Seen in clinic 09/12/2026 - cortical exam, affable patient'  # no name: as written, byte for byte
        enc = self.bulk_document({'source': None, 'reason': 'unsure', 'at': '2026-12-20T05:00:00+00:00',
                                  'found': [{'date': '2026-09-12', 'quote': plain, 'read': 'a'},
                                            {'date': '2026-09-13', 'quote': quote, 'read': 'b'}]})
        card = self.detail(enc)['date_read']
        self.assertEqual([item['quote'] for item in card['found']],
                         [plain, 'Date of service: 09/12/2026 (organ of the system exam)'])


# --- a real code is never rewritten; the gap a modifier is read after comes back as it went in ---------------------------

class RealCodeTests(SimpleTestCase):
    def test_no_code_of_a_real_shape_is_changed(self):
        # every three-character ICD-10-CM category shape (a letter, two letters or digits), and a sample of every longer
        # shape with its dot - the third character then a dot, at most four more: no run of five letters, so no name
        alnum = string.ascii_uppercase + string.digits
        heads = [first + second + third for first in string.ascii_uppercase for second in alnum for third in alnum]
        for head in heads:
            self.assertEqual(customer.shown_code(head), head)
        rng = random.Random(1160)
        for _ in range(200_000):
            code = rng.choice(heads) + '.' + ''.join(rng.choice(alnum) for _ in range(rng.randint(1, 4)))
            self.assertEqual(customer.shown_code(code), code)
        # CPT, CPT category II and III, HCPCS Level II: five digits, four and F, T or U, a letter and four digits
        for code in ('45385', '0001F', '0042T', '0007U', 'G0121', 'Z1211', 'J3490', 'A0428'):
            self.assertEqual(customer.shown_code(code), code)
        # what the filter is for: a code field holding words, read as every text the coding review writes
        self.assertEqual(customer.shown_code('Claude Opus 4.5'), 'The system')
        self.assertEqual(customer.shown_code('K63.5 per Gemini'), 'K63.5 per the system')
        self.assertIsNone(customer.shown_code(None))

    def test_the_gap_a_modifier_is_read_after_comes_back_as_it_went_in(self):
        tokens = ['Claude', 'claude-3-5-sonnet', 'Gemini 2.5', 'OpenAI', 'Opus', ' ', ',', '.', 'the ', 'x', '59',
                  chr(0x200B), chr(0x2060), chr(0xAD), '\n', '-', 'Fable', 'Corti', 'Astra', 'GOOGLE']
        rng = random.Random(1154)
        for _ in range(20_000):
            item = ''.join(rng.choice(tokens) for _ in range(rng.randint(1, 5)))
            read = customer.shown(customer.MODIFIER_GAP + item)
            self.assertTrue(read.startswith(customer.MODIFIER_GAP), repr(item))
            if item.strip():
                self.assertEqual(customer._modifiers(['59', item]), ['59', read[len(customer.MODIFIER_GAP):]])


# --- the practice export's audit trail: a send's usage block, the provider's own words -----------------------------------

@override_settings(EXPORT_LIMIT_PER_MEMBER=(10_000, 600), EXPORT_LIMIT_PER_WORKSPACE=(10_000, 3600))
class AuditTrailUsageTests(ModelWordsCase):
    # a usage block as the API answers a message a fallback served (tests/test_coding_job.py's shape)
    USED = {'input_tokens': 10, 'output_tokens': 9, 'service_tier': 'standard',
            'iterations': [{'type': 'message', 'input_tokens': 5, 'output_tokens': 0},
                           {'type': 'fallback_message', 'model': 'claude-opus-4-8', 'input_tokens': 5,
                            'output_tokens': 9}]}

    def test_the_practice_export_reads_a_sends_usage_through_the_filter_and_the_row_keeps_it(self):
        enc = self.written()
        audit.record(self.ws, 'provider.finished', encounter=enc, run=str(uuid.uuid4()), state='succeeded',
                     http_status=200, usage=self.USED, latency_ms=12.5, purpose='reader', fallback=True)
        files = self.export()
        shown = {**self.USED, 'iterations': [self.USED['iterations'][0],
                                             {**self.USED['iterations'][1], 'model': 'The system'}]}
        trail = [json.loads(row['data']) for row in csv.DictReader(io.StringIO(files['audit.csv']))
                 if row['event'] == 'provider.finished']
        self.assertEqual([item['usage'] for item in trail], [shown])  # every count and key as recorded
        self.assertEqual([item['data']['usage'] for item in json.loads(files['manifest.json'])['audit_trail']
                          if item['event'] == 'provider.finished'], [shown])
        for name, text in files.items():
            with self.subTest(file=name):
                self.assertEqual(leaks(text), [])
        # the stored row keeps the usage as received, for the operators
        self.assertEqual(models.AuditEvent.objects.get(event='provider.finished').data['usage'], self.USED)


# --- Dictation: what the writer says a fact's answer lacks -----------------------------------------------------------------

class DictationMissingTests(SimpleTestCase):
    DICTATED = ('Screening ordered by Dr. Claude Martin.', 'A polyp in the sigmoid.')

    def review(self, missing):
        """A colonoscopy note whose finding's action the writer judged partly dictated, saying what it lacks."""
        raw = ns.answer({'indication': [[ns.sentence(ns.src('S1', self.DICTATED[0]))]],
                         'findings': [[ns.sentence(ns.src('S2', self.DICTATED[1]))]]},
                        facts=[ns.fact('lesion_action', 'partly', item=1, missing=missing)])
        return ns.Session(raw, list(self.DICTATED), template=ns.COLONOSCOPY).evaluation().review()

    def lacks(self, review) -> tuple:
        """(the facts list's `missing` of the finding's action, the details of its flags)."""
        (fact,) = [item for item in review['facts'] if item['fact'] == 'lesion_action']
        flags = [item['detail'] for item in review['items'] if item['kind'] == 'flag' and item['label'] in (
            fact['question'], fact['label'])]
        return fact['missing'], flags

    def test_what_the_writer_says_a_fact_lacks_passes_the_filter_on_the_list_and_on_its_flag(self):
        review = self.review('per Claude 3 Opus, the tool used')
        missing, flags = self.lacks(review)
        self.assertEqual(missing, 'per the system, the tool used')
        self.assertEqual(len(flags), 1)
        self.assertTrue(flags[0].endswith(' - per the system, the tool used'), flags[0])
        self.assertNotIn('Opus', json.dumps(review))
        # the doctor's own dictated words are his, never filtered: the review's transcript shows them as dictated
        self.assertEqual(' '.join(word['text'] for word in review['transcript'][0]['words']), self.DICTATED[0])

    def test_words_holding_no_name_are_shown_as_the_writer_wrote_them(self):
        plain = 'the tool used, and whether the polyp was retrieved (cortical? affable?)'
        missing, flags = self.lacks(self.review(plain))
        self.assertEqual(missing, plain)
        self.assertTrue(flags[0].endswith(' - ' + plain), flags[0])


# --- the repair (the lead's D1171): what CPT Studio itself writes into the trail, Dictation's cards that never print --

RUN, SHA = '6b0c2a52-3b8f-4f0f-9d61-0d6a1c0f6a11', '0' * 64
# every event a writer of the trail ever gave an AI model's or vendor's id, under the key it gave it (the writers read
# for the repair, release 1's predecessors' included: their rows stay in the trail), with its other keys as written
WRITTEN = {
    'dictation.speech_sending': {'run': RUN, 'dictation': RUN, 'audio_sha256': SHA, 'request_sha256': SHA,
                                 'duration_ms': 1000, 'engine': 'scribe_v2_medical'},
    'provider.sending': {'run': RUN, 'provider': 'corti', 'mode': 'live', 'request_sha256': SHA, 'run_identity': RUN},
    'provider.reused': {'run': RUN, 'reused_from': RUN, 'provider': 'fable', 'purpose': 'second_review'},
    'provider.finished': {'run': RUN, 'state': 'succeeded', 'http_status': 200, 'usage': {'input_tokens': 3},
                          'latency_ms': 9, 'purpose': 'independent', 'provider': 'astra'},
    'provider.reconciled': {'run': RUN, 'provider': 'astra'},
    'finding.confirmed': {'assessment': RUN, 'clarification': RUN, 'confirmation': RUN, 'candidate': 'c1',
                          'fact': 'site', 'effect': 'confirmed', 'located_by': ['fable', 'astra'], 'runs': [RUN],
                          'revision': 1},
    'pipeline.resumed': {'round': RUN, 'stage': 'fable_peer'},
    'update.retry': {'stage': 'astra', 'run': RUN},
}
IDS = ('scribe_v2_medical', 'corti', 'fable', 'astra')
ID_KEYS = ('engine', 'provider', 'located_by', 'stage')  # the keys holding them, read from the writers


def model_named(node) -> bool:
    """Whether an expression names a model: an identifier holding 'model' (a vendor's MODEL, a request's model, a
    requested_model), or the subscript 'model'."""
    for part in ast.walk(node):
        name = part.id if isinstance(part, ast.Name) else part.attr if isinstance(part, ast.Attribute) else \
            part.value if isinstance(part, ast.Constant) and isinstance(part.value, str) else ''
        if 'model' in name.lower():
            return True
    return False


def trail_writers():
    """{(event, key)} of every keyword an audit writer in studio/ and dictation/ gives a value naming a model (
    model_named): audit.record's, and dictation.jobs.mark_sending's (its event a keyword). Product code only: tests and
    migrations are not read, nor ever a credential-class file (its name decides, before anything is opened)."""
    root, found = Path(settings.BASE_DIR), set()
    for folder in ('studio', 'dictation'):
        for path in sorted((root / folder).rglob('*.py')):
            parts = path.relative_to(root).parts
            if 'tests' in parts or 'migrations' in parts or 'cred' in path.name.lower() or '.env' in path.name:
                continue
            for call in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
                if not isinstance(call, ast.Call) or not isinstance(call.func, (ast.Attribute, ast.Name)):
                    continue
                name = call.func.attr if isinstance(call.func, ast.Attribute) else call.func.id
                keywords = {kw.arg: kw.value for kw in call.keywords if kw.arg}
                if name == 'record' and isinstance(call.func, ast.Attribute) and \
                        isinstance(call.func.value, ast.Name) and call.func.value.id == 'audit' and len(call.args) > 1:
                    event = call.args[1]
                elif name == 'mark_sending' and 'event' in keywords:
                    event = keywords['event']
                else:
                    continue
                for key, value in keywords.items():
                    if key not in ('encounter', 'actor', 'event', 'sent') and model_named(value):
                        found.add((event.value if isinstance(event, ast.Constant) else ast.dump(event), key))
    return found


# The merge of release 4.8 into the cost release (D1217 (d)) found one writer by this scan that names no model: the
# control count's provider.counting row (studio.jobs.account_refusal) gives request_sha256 the control request's
# identity - the sha256 of its canonical bytes, the refused request's model among them since the cost release's bench
# patch (client.control_sha256(effort, model)) - as every provider.counting row gives its request's sha256, whose bytes
# hold their model too (request.sha256). A digest, never a name or an id: kept in the export as every request_sha256 is.
# Exempted by its event and key alone, and only while every value any writer gives it is a digest (is_digest; the test
# test_a_digest_key_holds_a_digest_wherever_it_is_written), so a model's name written there is still found.
DIGEST_KEYS = {('provider.counting', 'request_sha256')}


def is_digest(node) -> bool:
    """Whether an expression is a sha256 digest: an attribute named sha256 (a request's identity, request.sha256) or a
    call of a function whose name ends in sha256 (client.control_sha256)."""
    if isinstance(node, ast.Attribute):
        return node.attr == 'sha256'
    if isinstance(node, ast.Call):
        return (node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, 'id', '')).endswith(
            'sha256')
    return False


def digest_values():
    """[((event, key), the value's expression)] of every DIGEST_KEYS keyword an audit.record call in studio/ and
    dictation/ writes - trail_writers' walk, its files skipped by the same rule before anything is opened."""
    root, found = Path(settings.BASE_DIR), []
    for folder in ('studio', 'dictation'):
        for path in sorted((root / folder).rglob('*.py')):
            parts = path.relative_to(root).parts
            if 'tests' in parts or 'migrations' in parts or 'cred' in path.name.lower() or '.env' in path.name:
                continue
            for call in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
                if not (isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute)
                        and call.func.attr == 'record' and isinstance(call.func.value, ast.Name)
                        and call.func.value.id == 'audit'
                        and len(call.args) > 1 and isinstance(call.args[1], ast.Constant)):
                    continue
                found += [((call.args[1].value, kw.arg), kw.value) for kw in call.keywords
                          if (call.args[1].value, kw.arg) in DIGEST_KEYS]
    return found


@override_settings(DICTATION='on')
class AuditTrailVendorIdTests(TestCase):
    """L1 (the lead's D1171; the owner's rule D1148): the practice export's audit trail (audit.csv, the manifest's
    audit_trail) names no AI model or vendor CPT Studio itself wrote into an AuditEvent - every transcription's speech
    model id among them, written by dictation.worker for every practice that dictates. Left out BY KEY
    (record_bundle.VENDOR_ID_KEYS), never by the words a value holds; the stored rows keep them for the operators."""
    maxDiff = None

    def export(self, workspace) -> dict:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name) / 'export'
        record_bundle.export_practice(workspace, root)
        return {name: (root / name).read_text(encoding='utf-8') for name in ('audit.csv', 'manifest.json')}

    def trail(self, files, event) -> tuple:
        """(the data of every audit.csv row of ``event``, of every manifest audit_trail entry of it)."""
        return ([json.loads(row['data']) for row in csv.DictReader(io.StringIO(files['audit.csv']))
                 if row['event'] == event],
                [item['data'] for item in json.loads(files['manifest.json'])['audit_trail'] if item['event'] == event])

    def test_a_transcription_names_no_speech_model_in_the_practice_export_and_its_row_keeps_it(self):
        workspace = ds.practice()
        _, membership = ds.reviewer(workspace)
        with speech.memory_store() as store:
            speech.recorded(membership, [speech.pcm(16_000)], store=store)
            transport = fake.FakeTransport()
            with mock.patch.object(speech_client, 'engine', return_value=transport), \
                    mock.patch('dictation.sweeps.run', return_value={}):
                worker.tick(timezone.now(), engine=transport)
        self.assertEqual(len(transport.sent), 1, 'the in-process fake was sent the recording; nothing left the process')
        (stored,) = models.AuditEvent.objects.filter(workspace=workspace, event='dictation.speech_sending')
        self.assertEqual(stored.data['engine'], elevenlabs.MODEL, "the operators' row, as written")
        files = self.export(workspace)
        shown = {key: value for key, value in stored.data.items() if key != 'engine'}
        self.assertEqual(self.trail(files, 'dictation.speech_sending'), ([shown], [shown]))
        self.assertEqual(list(self.trail(files, 'dictation.speech_sending')[0][0]), list(shown), 'its order kept')
        for name, text in files.items():
            with self.subTest(file=name):
                self.assertNotIn(elevenlabs.MODEL, text)
                self.assertIsNone(re.search(r'scribe[_-]?v\d', text, re.IGNORECASE))  # ops/scan_dictation's pattern

    def test_every_key_cpt_studio_wrote_an_id_in_is_left_out_by_key_and_nothing_else(self):
        workspace = ds.practice()
        for event, data in WRITTEN.items():
            audit.record(workspace, event, **data)
            audit.record(workspace, event, run=RUN)  # a row of it without the key: as written
        # the same key under an event that writes no id there, and the practice's own words: kept as written
        audit.record(workspace, 'specialty.checked', round=RUN, outcome='ours', settled_by='agreed', mode='record',
                     practice=['gi'], found=[])
        audit.record(workspace, 'operator.workspace_created', name='Gemini Gastroenterology of Claude County',
                     category='gi', requested_by='ops')
        files = self.export(workspace)
        for event, data in WRITTEN.items():
            with self.subTest(event=event):
                shown = {key: value for key, value in data.items() if key not in ID_KEYS}
                self.assertEqual(self.trail(files, event), ([shown, {'run': RUN}], [shown, {'run': RUN}]))
                stored = list(models.AuditEvent.objects.filter(workspace=workspace, event=event).order_by(
                    'created_at', 'pk').values_list('data', flat=True))
                self.assertEqual(stored, [data, {'run': RUN}], "the operators' rows, as written")
        self.assertEqual(self.trail(files, 'specialty.checked')[0][0]['mode'], 'record')
        self.assertEqual(self.trail(files, 'operator.workspace_created')[0][0]['name'],
                         'Gemini Gastroenterology of Claude County')
        for name, text in files.items():
            with self.subTest(file=name):
                self.assertEqual([word for word in IDS if word in text], [])
        self.assertEqual(record_bundle.VENDOR_ID_KEYS, {event: tuple(key for key in data if key in ID_KEYS)
                                                        for event, data in WRITTEN.items()})

    def test_no_writer_of_the_trail_gives_a_model_a_key_the_export_keeps(self):
        """Read from the code, so a writer added later is held to it: every keyword an audit writer gives a value
        naming a model is one VENDOR_ID_KEYS leaves out for its event - and the one there is today is found."""
        found = trail_writers()
        self.assertIn(('dictation.speech_sending', 'engine'), found, 'the scan reads the writers')
        self.assertEqual({(event, key) for event, key in found if key not in record_bundle.VENDOR_ID_KEYS.get(
            event, ()) and (event, key) not in DIGEST_KEYS}, set())

    def test_a_digest_key_holds_a_digest_wherever_it_is_written(self):
        # DIGEST_KEYS is exempted only while every value written under it is a sha256 digest, so a model's name
        # written there is still found; and the key exempted is one the scan finds today (an exemption outliving its
        # writer fails here)
        values = digest_values()
        self.assertEqual(len(values), 3)  # studio.jobs: the control count's and every request's; studio.bulk: its own
        for (event, key), value in values:
            with self.subTest(event=event, key=key, value=ast.unparse(value)):
                self.assertTrue(is_digest(value))
        self.assertLessEqual(DIGEST_KEYS, trail_writers())


# --- L3: Dictation's cards that never print ---------------------------------------------------------------------------

def same(quoted, where):
    """A same-words reading (tests.test_dictation_table_round17's wording): his own words, quoted back."""
    return f"the writer's labels and its words name the same words, '{quoted}', but {where}"


OTHER_LINE = 'its labels point at them in another line of your dictation than the one it names'
LABELS_DISAGREE = "The writer's labels and its words disagree: "


class DictationReadingsTests(SimpleTestCase):
    """L3 (the lead's D1171): a source of a labelled answer whose labels fail is named on its card by its two readings -
    the dictated words its labels point at, and the words it QUOTED, the writer's claim no check verified. On the cards
    that never print - a fact's flag, a set-aside entry's card, the words a correction kept instead (an entry's
    kept_readings, an aside card's detail) - those quoted words pass the one filter (customer.shown), as the fact's
    'missing' does (P7); and on a sentence's card too (the lead's D1212, LEAK-1), whose Keep prints the writer's TEXT,
    another field than the words its source quoted. His dictated words, a same-words quote (his own words), the text a
    sentence's Keep prints - which its card's detail shows (N1) - and the note itself are never filtered."""
    maxDiff = None
    # a dictation in which the doctor names a person a vendor's name would match: his words, shown as he said them
    TEXTS = r16.GROUPED[:4] + ('Referred by Dr. Claude Martin.',) + r16.GROUPED[4:]

    def rows(self, texts):
        return [r16.junction(texts, [r16.cell('reflux', r16.src(texts, 'S4', '.5 seconds,'))]),
                r16.proximal(texts, [r16.cell('reflux', r16.src(texts, 'S4', '5 seconds.'))])]

    def test_a_fact_flag_shows_the_quoted_words_through_the_filter_and_his_own_words_as_said(self):
        t = self.TEXTS
        raw = r16.answer(t, self.rows(t))
        quoted = r16.src(t, 'S5', 'Dr. Claude Martin.', words='per Gemini 2.5')  # labels on his words, its own words
        # the same words, his, its labels in another line than the one it names: a same-words reading
        his = dict(r16.src(t, 'S5', 'Dr. Claude Martin.'), segment='S4')
        raw['facts'] = [dict(fact, status='dictated', missing='', sources=[quoted, his])
                        if fact['fact'] == 'reflux_times' else fact for fact in raw['facts']]
        written = r16.draft('model words flag', t, raw).evaluate()
        self.assertTrue(written.readable, written.reason)
        self.assertEqual(r16.flag(written, 'reflux_times'), ('fact_labels', LABELS_DISAGREE + '; '.join((
            r16.both('Dr. Claude Martin.', 'per the system'), same('Dr. Claude Martin.', OTHER_LINE)))))
        review = written.review()
        self.assertNotIn('Gemini', json.dumps(review))
        self.assertIn('Referred by Dr. Claude Martin.', ' '.join(
            ' '.join(word['text'] for word in segment['words']) for segment in review['transcript']))

    def test_a_set_aside_card_shows_the_quoted_words_through_the_filter(self):
        g = r16.GROUPED
        entry = dict(r16.src(g, 'S4', '.5 seconds,', words='Claude Opus 4.5 note'), why='repetition', kept_as=[])
        written = r16.draft('model words aside', g, r16.answer(g, self.rows(g), set_aside=[entry])).evaluate()
        self.assertTrue(written.readable, written.reason)
        (card,) = [item for item in written.review()['items'] if item['kind'] == 'aside']
        self.assertEqual(card['label'], 'Repetition, set aside by the writer: ' + r16.both(
            '.5 seconds,', 'The system note') + '. Nothing is set aside for it.')
        self.assertEqual([choice['label'] for choice in card['choices']], ['Keep the note as it prints'])
        self.assertNotIn('Opus', json.dumps(written.review()))
        self.assertNotIn('The system note', written.text, 'never printed in the note')

    def test_the_words_a_correction_kept_instead_are_named_through_the_filter(self):
        t = r16.REPEATED
        rows = [r16.junction(t, [r16.cell('reflux', r16.src(t, 'S4', '.5 seconds,', nth=2))]),
                r16.proximal(t, [r16.cell('reflux', r16.src(t, 'S4', '5 seconds.'))])]
        kept = r16.src(t, 'S4', '.5 seconds,', nth=2, words='Gemini 2.5 kept')
        # a valid entry whose kept copy's labels fail: its card's kept_readings
        valid = dict(r16.src(t, 'S4', 'junction .5 seconds,'), why='repetition', kept_as=[kept])
        written = r16.draft('model words kept', t, r16.answer(t, rows, set_aside=[valid])).evaluate()
        self.assertTrue(written.readable, written.reason)
        self.assertEqual([item['kept_readings'] for item in written.review()['open'] if item.get('kept_readings')],
                         ['The words it kept instead: ' + r16.both('.5 seconds,', 'The system kept') + '.'])
        # an entry whose own labels fail too: its aside card's detail names the copy the same way
        failed = dict(r16.src(t, 'S4', 'junction .5 seconds,', words='junction 5 seconds,'), why='repetition',
                      kept_as=[dict(kept, words='per Claude 3 Opus')])
        aside = r16.draft('model words aside kept', t, r16.answer(t, rows, set_aside=[failed])).evaluate()
        (card,) = [item for item in aside.review()['items'] if item['kind'] == 'aside']
        self.assertTrue(card['detail'].endswith(
            ' The words it kept instead: ' + r16.both('.5 seconds,', 'per the system') + '.'), card['detail'])
        for evaluation in (written, aside):
            self.assertEqual([name for name in ('Gemini', 'Claude', 'Opus') if name in json.dumps(
                evaluation.review())], [])

    def test_a_sentence_cards_detail_shows_what_its_keep_prints_and_its_label_the_quoted_words_filtered(self):
        """N1 stands for what prints: on a sentence's card the doctor may keep the writer's text as his own, which then
        prints in the note he signs - so the card's detail ("The writer wrote: ...") shows exactly that text, as
        written. The label names the words its source QUOTED, another field, which nothing he answers prints (the lead's
        D1212, LEAK-1): through the filter. Here the cell's text is its source's words (r16.cell writes it so), so the
        detail and his Keep show the name the label does not."""
        g = r16.GROUPED
        rows = [r16.junction(g, [r16.cell('reflux', r16.src(g, 'S4', '.5 seconds,'))]),
                r16.proximal(g, [r16.cell('reflux', r16.src(g, 'S4', '5 seconds.', words='per Claude 3 Opus'))])]
        made = r16.draft('model words sentence', g, r16.answer(g, rows))
        written = made.evaluate()
        (item,) = [item for item in written.review()['items'] if item['kind'] == 'not_found']
        self.assertEqual(item['label'], r16.card(r16.ROW2, r16.both('5 seconds.', 'per the system')))
        self.assertEqual(item['detail'], f'{r16.ROW2} - The writer wrote: per Claude 3 Opus')
        self.assertIn(r16.KEEP_OWN, [choice['label'] for choice in item['choices']])
        kept = made.evaluate(made.press([], {'op': 'keep_own', 'sentence': item['sentence']}, written))
        self.assertIn('Reflux: per Claude 3 Opus', kept.text, 'what the detail shows is what his Keep prints')

    def test_a_sentence_cards_quoted_words_pass_the_filter_when_its_text_is_other_words(self):
        """The lead's D1212, LEAK-1: Keep prints the cell's TEXT (sentence.writer_text), never the words its source
        quoted - here other words - so a name in those words reaches no surface: the label shows them through the
        filter (both readings; labels pointing at no word of his dictation), the detail and his Keep the text, and his
        own words a name would match, which its labels point at, as he said them."""
        t = self.TEXTS  # S5: 'Referred by Dr. Claude Martin.' - his words
        cases = ((r16.src(t, 'S4', '5 seconds.', words='5 seconds per Claude Sonnet 4.5'),
                  r16.both('5 seconds.', '5 seconds per the system'), 'Sonnet'),
                 (r16.src(t, 'S4', '5 seconds.', tags=['qq7'], words='Gemini 2.5 heard 5 seconds'),
                  r16.no_labels('The system heard 5 seconds'), 'Gemini'),
                 (r16.src(t, 'S5', 'Dr. Claude Martin.', words='5 seconds per Gemini 2.5'),
                  r16.both('Dr. Claude Martin.', '5 seconds per the system'), 'Gemini'))
        for source, reading, name in cases:
            with self.subTest(words=source['words']):
                cell = {'column': 'reflux', 'text': '5 seconds', 'sources': [source]}  # its text: other words
                rows = [r16.junction(t, [r16.cell('reflux', r16.src(t, 'S4', '.5 seconds,'))]), r16.proximal(t, [cell])]
                made = r16.draft('model words sentence text', t, r16.answer(t, rows))
                written = made.evaluate()
                self.assertTrue(written.readable, written.reason)
                (item,) = [item for item in written.review()['items'] if item['kind'] == 'not_found']
                self.assertEqual(item['label'], r16.card(r16.ROW2, reading))
                self.assertEqual(item['detail'], f'{r16.ROW2} - The writer wrote: 5 seconds')
                self.assertNotIn(name, json.dumps(written.review()))
                kept = made.evaluate(made.press([], {'op': 'keep_own', 'sentence': item['sentence']}, written))
                self.assertIn('Reflux: 5 seconds', kept.text)
                self.assertNotIn(name, kept.text)
