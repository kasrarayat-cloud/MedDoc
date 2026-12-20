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
rounds only, written in the shape studio.jobs stores; nothing reaches the network."""
import csv
import io
import itertools
import json
import random
import string
import tempfile
import uuid
import zipfile
from pathlib import Path

from django.test import SimpleTestCase, TestCase, override_settings

from studio import audit, bulk, customer, decisions, models, record_bundle
from studio.reference import icd10cm
from tests import dictation_note_support as ns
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
