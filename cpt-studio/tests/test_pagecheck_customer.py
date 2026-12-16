"""Release 4.5's page warnings on the customer API (studio.customer; studio.pagecheck's readers): document.page_check
in every state - null for no check, not_checked with why, checked with no warning, partly checked - for a running round
as for a done one; each code's and diagnosis's page_note in every case of rule C4 (a cited line on hidden-text pages, an
uncited line on flagged pages, a quote naming no page or no page of the file, a line mixing a flagged and an unflagged
page, low resolution or sideways alone); the payload exactly the contract's (ops/verification/customer-contract.json);
the record bundle's rounds noted as the page notes them; and not one statement added to a detail or a poll. Synthetic
rounds only, written in the shape studio.jobs stores."""
import json

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from studio import customer, models, pagecheck, record_bundle
from tests.support import rounds as r

Round = models.CodingRound
SHA = 'd' * 64
CONTRACT = json.loads((r.ROOT / 'ops' / 'verification' / 'customer-contract.json').read_text(encoding='utf-8'))


def page(n, **facts):
    base = {'n': n, 'read': True, 'chars': 1500, 'hidden': 0, 'cover': 0.0, 'dpi': None, 'paints': 0,
            'turn': [1500, 0, 0, 0], 'rotate': 0, 'wide': False, 'widgets': 0}
    return {**base, **facts}


SCAN = {'chars': 0, 'cover': 1.0, 'dpi': 300.0, 'turn': [0, 0, 0, 0]}
OCR = {'chars': 1400, 'hidden': 1400, 'cover': 1.0, 'dpi': 300.0}


def stored(*pages_, total=None, **document):
    return pagecheck.record({'ok': True, 'pages': total if total is not None else len(pages_), 'fields': 0,
                             'xfa': False, 'late': False, 'page': list(pages_), **document}, SHA)


# page 1 typed, page 2 a picture, page 3 a scan with its hidden text, page 4 a low-resolution picture, page 5 sideways
FIVE = stored(page(1), page(2, **SCAN), page(3, **OCR), page(4, **{**SCAN, 'dpi': 90.0}),
              page(5, turn=[0, 1500, 0, 0]))


def evidence(*pages_):
    return [{'quote': f'A made-up passage {index}.', 'page': number} for index, number in enumerate(pages_)]


class PageCheckApiCase(r.CustomerCase, TestCase):
    def setUp(self):
        super().setUp()
        self.client = self.client_for(self.reviewer)
        self.sc = r.scan_customer()

    def written(self, page_facts, codes=(), *, citations=None, state_=Round.DONE, pdf=True, diagnoses=None):
        enc = self.encounter(pdf=pdf)
        round_ = r.write_round(enc, codes=codes, citations=citations, state_=state_, diagnoses=diagnoses,
                               diagnosis_reference={'service_date_used': None, 'lookups': [], 'cpt_lines': {}}
                               if diagnoses is not None else None)
        fields = {'page_facts': page_facts}
        if diagnoses is not None:
            fields['context'] = {**round_.context, 'icd10': 'on'}  # coded with ICD-10 on: its diagnoses shown
        Round.objects.filter(pk=round_.pk).update(**fields)
        return enc

    def detail(self, enc) -> dict:
        answer = self.client.get(f'/api/encounters/{enc.pk}')
        self.assertEqual(answer.status_code, 200)
        payload = answer.json()
        self.assertEqual(self.sc.shape_problems(payload, CONTRACT['encounter']), [])
        return payload

    def notes(self, enc) -> dict:
        return {code['line']: code['page_note'] for code in self.detail(enc)['codes']}


class DocumentPageCheckTests(PageCheckApiCase):
    def test_no_check_is_null_on_the_document_and_every_line(self):
        for name, enc in (('a paste', self.written(None, [r.row('45385', 'ready')], pdf=False)),
                          ('a round coded by release 4.4', self.written(None, [r.row('45385', 'ready')]))):
            with self.subTest(case=name):
                payload = self.detail(enc)
                self.assertIsNone(payload['document']['page_check'])
                self.assertEqual([code['page_note'] for code in payload['codes']], [None])

    def test_checked_with_no_warning_is_not_null(self):
        payload = self.detail(self.written(stored(page(1), page(2)), [r.row('45385', 'ready')]))
        self.assertEqual(payload['document']['page_check'],
                         {'state': 'checked', 'pages': 2, 'text': None, 'warnings': []})
        self.assertEqual(payload['codes'][0]['page_note'], None)

    def test_not_checked_and_partly_checked_say_so(self):
        failed = pagecheck.record({'ok': False, 'error': 'time'}, SHA)
        self.assertEqual(self.detail(self.written(failed, [r.row('45385', 'ready')]))['document']['page_check'], {
            'state': 'not_checked', 'pages': None, 'warnings': [],
            'text': 'The pages could not be checked for pictures or hidden text (the file could not be read in time). '
                    'Compare the quotes with the document before approving.'})
        partly = stored(*(page(n) for n in range(1, 200)), page(200, **SCAN), total=260)
        check = self.detail(self.written(partly, [r.row('45385', 'ready')]))['document']['page_check']
        self.assertEqual((check['state'], check['pages'], check['text']),
                         ('partly_checked', 260, 'Pages 201–260 were not checked.'))
        self.assertEqual([(item['kind'], item['pages']) for item in check['warnings']], [('picture', [200])])

    def test_the_warnings_are_the_servers_words_in_order(self):
        check = self.detail(self.written(FIVE, [r.row('45385', 'ready')]))['document']['page_check']
        self.assertEqual([(item['kind'], item['pages']) for item in check['warnings']],
                         [('picture', [2, 4]), ('hidden_text', [3]), ('low_resolution', [4]), ('sideways', [5])])
        self.assertEqual(check['warnings'][0]['text'], 'Pages 2 and 4 are pictures of pages. Quotes from them cannot be '
                                                       'checked against the file, so compare them with the pages '
                                                       'before approving.')
        self.assertEqual(check, pagecheck.page_check(FIVE))  # one reader: the API serves pagecheck's words as made

    def test_a_round_coded_before_page_checks_keeps_null_and_the_page_says_so_in_the_servers_words(self):
        # the page-warnings refutation (D976, MEDIUM): null drew exactly like "checked, nothing found"; the API keeps its
        # null (a round release 4.4 coded reads byte for byte as it did) and the document page says why, in the words
        # pagecheck holds - its own copy pinned to them here
        payload = self.detail(self.written(None, [r.row('45385', 'ready', evidence=evidence(2))]))
        self.assertIsNone(payload['document']['page_check'])
        self.assertIsNone(payload['codes'][0]['page_note'])
        app_js = (r.ROOT / 'studio' / 'static' / 'studio' / 'app.js').read_text(encoding='utf-8')
        self.assertIn(f"const CODED_BEFORE = '{pagecheck.CODED_BEFORE_WORDS}';", app_js)

    def test_a_running_round_shows_its_page_check_before_its_codes(self):
        enc = self.written(FIVE, [r.row('45385', 'ready')], state_=Round.RUNNING)
        payload = self.detail(enc)
        self.assertEqual(payload['codes'], [])
        self.assertEqual(payload['document']['page_check']['state'], 'checked')
        self.assertEqual(payload['document']['page_check']['warnings'][0]['kind'], 'picture')


class LineNoteTests(PageCheckApiCase):
    def test_every_case_of_the_line_note(self):
        codes = [r.row('45385', 'ready', evidence=evidence(2)),  # L1 uncited, a picture page
                 r.row('45380', 'ready', evidence=evidence(1)),  # L2 uncited, a typed page
                 r.row('45378', 'ready', evidence=evidence(2, 1)),  # L3 uncited, a picture page and a typed one
                 r.row('43239', 'ready', evidence=evidence(None)),  # L4 uncited, no page: the pages with no text
                 r.row('43251', 'ready', evidence=evidence(99)),  # L5 uncited, no page of this file
                 r.row('45390', 'ready', evidence=evidence(4)),  # L6 uncited, low resolution on a picture page
                 r.row('45391', 'ready', evidence=evidence(5)),  # L7 uncited, sideways alone
                 r.row('45392', 'ready', evidence=evidence(1)),  # L8 cited on page 3 (hidden text)
                 r.row('45393', 'ready', evidence=evidence(2)),  # L9 cited on page 1 (typed): checked
                 r.row('45394', 'ready', evidence=[])]  # L10 no quote
        citations = {'L8': [{'text': 'Cited words on the hidden layer.', 'page': 3, 'source': 'reader'}],
                     'L9': [{'text': 'Cited typed words.', 'page': 1, 'source': 'reader'}]}
        notes = self.notes(self.written(FIVE, codes, citations=citations))
        self.assertEqual(notes['L1'], {'kinds': ['picture'], 'pages': [2],
                                       'text': 'The quotes for this code come from page 2, a picture of a page, and '
                                               'were not checked against the file. Compare them with the page before '
                                               'approving.'})
        self.assertIsNone(notes['L2'])
        self.assertIsNone(notes['L3'])
        for line in ('L4', 'L5'):
            self.assertEqual((notes[line]['kinds'], notes[line]['pages']), (['picture'], [2, 4]), line)
            self.assertTrue(notes[line]['text'].startswith('Not every quote for this code names a page of this file'))
        self.assertEqual(notes['L6']['kinds'], ['picture'])
        self.assertIsNone(notes['L7'])
        self.assertEqual(notes['L8'], {'kinds': ['hidden_text'], 'pages': [3],
                                       'text': 'The quotes for this code were checked against hidden text on page 3, '
                                               'not against what the page shows. Compare them with the page before '
                                               'approving.'})
        self.assertIsNone(notes['L9'])
        self.assertIsNone(notes['L10'])

    def test_a_diagnosis_is_noted_as_a_code_is(self):
        diagnoses = [r.diagnosis_row('D1', 'K63.5', 'ready', evidence=evidence(2)),
                     r.diagnosis_row('D2', 'K57.30', 'ready', evidence=evidence(1))]
        payload = self.detail(self.written(FIVE, [r.row('45385', 'ready')], diagnoses=diagnoses))
        notes = {item['line']: item['page_note'] for item in payload['diagnoses']}
        self.assertEqual(notes['D1']['pages'], [2])
        self.assertTrue(notes['D1']['text'].startswith('The quotes for this diagnosis come from page 2'))
        self.assertIsNone(notes['D2'])

    def test_the_record_bundle_notes_each_round_as_the_page_does(self):
        enc = self.written(FIVE, [r.row('45385', 'ready', evidence=evidence(2))])
        record = record_bundle.record_json(enc, self.membership())
        self.assertEqual(record['rounds'][0]['codes'][0]['page_note'], self.notes(enc)['L1'])
        self.assertEqual(record['document']['document']['page_check'], pagecheck.page_check(FIVE))

    def membership(self):
        return models.Membership.objects.get(user=self.reviewer, workspace=self.ws)


class StatementTests(PageCheckApiCase):
    def test_a_detail_and_a_poll_read_no_statement_more_with_a_page_check(self):
        codes = [r.row('45385', 'ready', evidence=evidence(2)), r.row('45380', 'ready', evidence=evidence(1))]
        counts = []
        for facts in (None, FIVE):
            enc = self.written(facts, codes)
            url = f'/api/encounters/{enc.pk}'
            with CaptureQueriesContext(connection) as detail:
                self.assertEqual(self.client.get(url).status_code, 200)
            with CaptureQueriesContext(connection) as poll:
                self.assertEqual(self.client.get(url, HTTP_X_CPT_POLL='1').status_code, 200)
            counts.append((len(detail.captured_queries), len(poll.captured_queries)))
        self.assertEqual(counts[0], counts[1])
        self.assertLessEqual(counts[1][0], 22)
        self.assertLessEqual(counts[1][1], 19)

    def test_the_line_rule_is_one_helper(self):
        index = {'L1': [('words', 1)]}
        self.assertTrue(customer.cited({'line': 'L1'}, index))
        self.assertFalse(customer.cited({'line': 'L2'}, index))
        self.assertFalse(customer.cited({'line': None}, index))
        self.assertFalse(customer.cited({'line': 'L1'}, {'L1': []}))
        self.assertIsNone(customer.page_note({'line': 'L1', 'evidence': []}, index, None))
