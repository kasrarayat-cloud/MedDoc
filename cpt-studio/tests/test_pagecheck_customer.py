"""Release 4.5's page warnings on the customer API (studio.customer; studio.pagecheck's readers): document.page_check
in every state - null for no check, not_checked with why, checked with no warning, partly checked - for a running round
as for a done one; each code's and diagnosis's page_note in every case of rule C4 (a cited line on hidden-text pages, an
uncited line on flagged pages, a quote naming no page or no page of the file, a line mixing a flagged and an unflagged
page, low resolution or sideways alone) and of the per-line rule (the lead's D988: an uncited line - no citation at all
- is noted whatever the check, on a PDF with no warning, a round release 4.4 coded, a paste and a text upload alike; a
cited line, and a line with one citation among its quotes, is not); the payload exactly the contract's
(ops/verification/customer-contract.json); the record bundle's rounds noted as the page notes them; the per-line rule's
words the server's alone; and not one statement added to a detail or a poll. Synthetic rounds only, written in the shape
studio.jobs stores."""
import json

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from studio import customer, models, pagecheck, record_bundle
from tests.support import coding as f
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


def uncited(noun='code'):
    """The per-line rule's note on an uncited line, alone (the lead's D988): no kind, no page - what is known, and the
    document whatever pages its quotes name (the lead's D995). Release 4.7: every note carries reads, null where no
    second reading of the page images covers the line."""
    return {'kinds': [], 'pages': [],
            'text': f'The quotes for this {noun} were not matched to the file word for word. Compare them with the '
                    'document before approving.', 'reads': None}


def cite(line, page_=1):
    return {line: [{'text': f'Cited words of {line}.', 'page': page_, 'source': 'reader'}]}


class PageCheckApiCase(r.CustomerCase, TestCase):
    def setUp(self):
        super().setUp()
        self.client = self.client_for(self.reviewer)
        self.sc = r.scan_customer()

    def written(self, page_facts, codes=(), *, citations=None, state_=Round.DONE, pdf=True, diagnoses=None, enc=None):
        enc = enc or self.encounter(pdf=pdf)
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
    def test_no_check_is_null_on_the_document_and_on_every_cited_line(self):
        # the lead's D988: the check stays null, and a cited line's note too - an uncited line (L1: the coding review's
        # own quote) is noted by the per-line rule all the same, which needs no check
        rows = [r.row('45385', 'ready'), r.row('45380', 'ready')]
        for name, enc in (('a paste', self.written(None, rows, citations=cite('L2'), pdf=False)),
                          ('a round coded by release 4.4', self.written(None, rows, citations=cite('L2')))):
            with self.subTest(case=name):
                payload = self.detail(enc)
                self.assertIsNone(payload['document']['page_check'])
                self.assertEqual([code['page_note'] for code in payload['codes']], [uncited(), None])

    def test_checked_with_no_warning_is_not_null(self):
        payload = self.detail(self.written(stored(page(1), page(2)), [r.row('45385', 'ready'), r.row('45380', 'ready')],
                                           citations=cite('L2')))
        self.assertEqual(payload['document']['page_check'],
                         {'state': 'checked', 'pages': 2, 'text': None, 'warnings': []})
        # what each of the page rules' known gaps reads: the uncited line is noted all the same (D988), the cited not
        self.assertEqual([code['page_note'] for code in payload['codes']], [uncited(), None])

    def test_not_checked_and_partly_checked_say_so(self):
        failed = pagecheck.record({'ok': False, 'error': 'time'}, SHA)
        self.assertEqual(self.detail(self.written(failed, [r.row('45385', 'ready')]))['document']['page_check'], {
            'state': 'not_checked', 'pages': None, 'warnings': [],
            'text': 'CPT Studio could not look at these pages for scans or hidden text (the file took too long to '
                    'read). Compare the quotes with the document before approving.'})
        partly = stored(*(page(n) for n in range(1, 200)), page(200, **SCAN), total=260)
        check = self.detail(self.written(partly, [r.row('45385', 'ready')]))['document']['page_check']
        self.assertEqual((check['state'], check['pages'], check['text']),
                         ('partly_checked', 260, 'Pages 201–260 could not be looked at for scans or hidden text.'))
        self.assertEqual([(item['kind'], item['pages']) for item in check['warnings']], [('picture', [200])])

    def test_the_warnings_are_the_servers_words_in_order(self):
        check = self.detail(self.written(FIVE, [r.row('45385', 'ready')]))['document']['page_check']
        self.assertEqual([(item['kind'], item['pages']) for item in check['warnings']],
                         [('picture', [2, 4]), ('hidden_text', [3]), ('low_resolution', [4]), ('sideways', [5])])
        self.assertEqual(check['warnings'][0]['text'], 'Pages 2 and 4 are scans or photos of pages, so their words '
                                                       'cannot be searched. Quotes from them cannot be matched to '
                                                       'the file word for word: compare them with the pages before '
                                                       'approving.')
        self.assertEqual(check, pagecheck.page_check(FIVE))  # one reader: the API serves pagecheck's words as made

    def test_a_picture_page_with_some_text_says_so_as_a_possibility_in_the_api(self):
        # the re-attack's R46C-4: the API serves the panel's sentence as made - the sure words for a scan with no text,
        # the possibility for one with a small hidden layer
        facts = stored(page(1), page(2, **SCAN), page(3, **{**SCAN, 'chars': 30, 'hidden': 30}))
        check = self.detail(self.written(facts, [r.row('45385', 'ready')]))['document']['page_check']
        self.assertEqual(check['warnings'], [{'kind': 'picture', 'pages': [2, 3], 'text': (
            'Page 2 is a scan or photo of a page, so its words cannot be searched. Quotes from it cannot be matched to '
            'the file word for word: compare them with the page before approving. Page 3 is a scan or photo of a '
            'page. Some of its words may be searchable, but quotes from it may not be matched to the file word for '
            'word: compare them with the page before approving.')}])
        self.assertEqual(check, pagecheck.page_check(facts))

    def test_a_round_coded_before_page_checks_keeps_null_and_the_page_says_so_in_the_servers_words(self):
        # the page-warnings refutation (D976, MEDIUM): null drew exactly like "checked, nothing found"; the API keeps its
        # null (a round release 4.4 coded reads byte for byte as it did) and the document page says why, in the words
        # pagecheck holds - its own copy pinned to them here
        payload = self.detail(self.written(None, [r.row('45385', 'ready', evidence=evidence(2))]))
        self.assertIsNone(payload['document']['page_check'])
        self.assertEqual(payload['codes'][0]['page_note'], uncited())  # its uncited line noted all the same (D988)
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
                                       'text': 'The quotes for this code come from page 2, a scan or photo of a '
                                               'page, and were not matched to the file word for word. Compare '
                                               'them with the page before approving.',
                                       'reads': None})
        self.assertEqual(notes['L2'], uncited())  # a typed page: the per-line rule's note alone (D988)
        self.assertEqual(notes['L3'], uncited())  # a picture page and a typed one: likewise - the document (D995)
        for line in ('L4', 'L5'):
            self.assertEqual((notes[line]['kinds'], notes[line]['pages']), (['picture'], [2, 4]), line)
            self.assertTrue(notes[line]['text'].startswith('Not every quote for this code names a page of this file'))
        self.assertEqual(notes['L6']['kinds'], ['picture'])
        self.assertEqual(notes['L7'], uncited())  # sideways names no kind
        self.assertEqual(notes['L8'], {'kinds': ['hidden_text'], 'pages': [3],
                                       'text': 'The quotes for this code were matched to hidden text on page 3, not '
                                               'to what the page shows. Compare them with the page before '
                                               'approving.', 'reads': None})
        self.assertIsNone(notes['L9'])
        self.assertIsNone(notes['L10'])

    def test_a_diagnosis_is_noted_as_a_code_is(self):
        diagnoses = [r.diagnosis_row('D1', 'K63.5', 'ready', evidence=evidence(2)),
                     r.diagnosis_row('D2', 'K57.30', 'ready', evidence=evidence(1))]
        payload = self.detail(self.written(FIVE, [r.row('45385', 'ready')], diagnoses=diagnoses))
        notes = {item['line']: item['page_note'] for item in payload['diagnoses']}
        self.assertEqual(notes['D1']['pages'], [2])
        self.assertTrue(notes['D1']['text'].startswith('The quotes for this diagnosis come from page 2'))
        self.assertEqual(notes['D2'], uncited('diagnosis'))  # a typed page, uncited: the per-line rule (D988)

    def test_the_record_bundle_notes_each_round_as_the_page_does(self):
        enc = self.written(FIVE, [r.row('45385', 'ready', evidence=evidence(2))])
        record = record_bundle.record_json(enc, self.membership())
        self.assertEqual(record['rounds'][0]['codes'][0]['page_note'], self.notes(enc)['L1'])
        self.assertEqual(record['document']['document']['page_check'], pagecheck.page_check(FIVE))

    def membership(self):
        return models.Membership.objects.get(user=self.reviewer, workspace=self.ws)


class PerLineRuleTests(PageCheckApiCase):
    """The lead's D988: one precise, page-independent rule beside the page rules, whose known gaps read "checked, no
    warnings" - a line whose quotes include none the API located is noted, on every kind of document."""

    def text_upload(self):
        enc = f.encounter(self.ws, self.reviewer, service_date='2026-11-02', insurance='medicare',
                          title='Synthetic typed note')
        f.upload(enc, self.reviewer, data=b'Synthetic typed note, uploaded as a text file.\n',
                 filename='synthetic-note.txt', media_type='text/plain')
        return enc

    def test_an_uncited_line_is_noted_on_every_kind_of_document_and_a_cited_or_mixed_line_never(self):
        codes = [r.row('45385', 'ready', evidence=evidence(1)),  # L1 uncited: the coding review's own quote alone
                 r.row('45380', 'ready', evidence=evidence(1)),  # L2 cited
                 r.row('45378', 'ready', evidence=evidence(1, 2))]  # L3 mixed: one quote of two located (cited)
        diagnoses = [r.diagnosis_row('D1', 'K63.5', 'ready', evidence=evidence(1)),  # uncited
                     r.diagnosis_row('D2', 'K57.30', 'ready', evidence=evidence(1))]  # cited
        citations = {**cite('L2'), **cite('L3'), **cite('D2')}
        documents = {'a PDF checked with no warning (what each known gap reads)': (stored(page(1), page(2)), True),
                     'a PDF coded by release 4.4 (page_facts NULL)': (None, True),
                     'a paste': (None, False), 'a text upload': (None, 'text')}
        for name, (facts, pdf) in documents.items():
            with self.subTest(document=name):
                enc = self.written(facts, codes, citations=citations, diagnoses=diagnoses, pdf=pdf is True,
                                   enc=self.text_upload() if pdf == 'text' else None)
                payload = self.detail(enc)
                self.assertEqual({code['line']: code['page_note'] for code in payload['codes']},
                                 {'L1': uncited(), 'L2': None, 'L3': None})
                self.assertEqual({item['line']: item['page_note'] for item in payload['diagnoses']},
                                 {'D1': uncited('diagnosis'), 'D2': None})
                self.assertEqual(payload['document']['page_check'], pagecheck.page_check(facts))
                if pdf == 'text':
                    self.assertEqual(payload['document']['media_type'], 'text/plain')
                # the record bundle's document and its round, noted as the page notes them
                record = record_bundle.record_json(enc, self.membership())
                for rows in (record['document']['codes'], record['rounds'][-1]['codes']):
                    self.assertEqual([row['page_note'] for row in rows], [uncited(), None, None])
                for rows in (record['document']['diagnoses'], record['rounds'][-1]['diagnoses']):
                    self.assertEqual([row['page_note'] for row in rows], [uncited('diagnosis'), None])

    def test_the_per_line_rules_words_are_the_servers_alone(self):
        # "worded on the server once" (D988): the API serves pagecheck's sentence, and the page prints page_note's text
        # as given - it holds no copy of the words
        payload = self.detail(self.written(None, [r.row('45385', 'ready', evidence=evidence(1, 2))]))
        self.assertEqual(payload['codes'][0]['page_note']['text'], pagecheck.NOTE_UNCITED.format(noun='code'))
        app_js = (r.ROOT / 'studio' / 'static' / 'studio' / 'app.js').read_text(encoding='utf-8')
        for words in ('did not locate', 'matched to the file word for word'):  # 4.5's clause, and release 4.6's
            self.assertNotIn(words, app_js)
        self.assertIn('const note = text(record(code?.page_note).text);', app_js)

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
