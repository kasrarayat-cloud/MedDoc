"""Lane M's tests (FEATURES-SPEC R3-18, 8.1 F15, 8.2, 8.3; D-X-76, D-X-77; decisions item 5, F15).

- The scorer's self-test (F15): a clean document scores PASS with no row; every kind of score.KINDS (31, the
  prototype's 22 with internet use and an audit-row canary in place of its two web-query kinds, eight added for release
  3's own shapes, and repair round 1's unfiled reading) is planted and caught as its own kind; and a per-kind mutant that
  skips a kind lets its planted error through, so the per-kind assertion is what catches a scorer that stops looking.
- Repair round 1 (laneM/REFUTE-R1-FINDINGS.json): each finding's own test, failing on the head before the repair (A1 by
  the reading the coder receives; billed quantity; one ICD class per code; the key's identity; split and encoded
  canaries; surfaces never read; the format pair's INVALID, A4 and A5 rows, committed documents and I9 arms; the
  committed slots; the first paid send from the ledger; the ledger kept per upload and refused at a path naming no
  folder; the ceiling check's table floor and its "at or under").
- "Located" is the viewer's rule held to testvectors/quote-match.json, the file ops/test_walk.cjs holds the walk's own
  copy to; the scorer reaches it only through quote_match.locate (M-8).
- The export's readers, the cost recomputation against the console (M-10), the ceiling check, the time and throughput
  report, the judge's INVALID (M-2), coverage (M-3) and A6 (M-4), the acceptance file's provenance, the key validator
  (M-6), the leak scan (M-7), export_round's refusals (M-5), and the wiring: CI's ops loop runs this module, and the
  validator's canonical_text is the product's.

Run from cpt-studio/:  python3 -B -m unittest discover -s ops -p 'test_eval.py' -v   (the ops suite runs it too)
No Django, no database, no network, no provider; git only inside a temporary repository.
"""
import contextlib
import copy
import hashlib
import io
import json
import os
import re
import subprocess
import tempfile
import unittest
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from unittest import mock

if __package__:
    from . import answers_file, export_round, judge, key_check, leak_scan, quote_match, report, score
else:  # pragma: no cover - run as a script from ops/eval/
    import answers_file  # noqa: E402
    import export_round  # noqa: E402
    import judge  # noqa: E402
    import key_check  # noqa: E402
    import leak_scan  # noqa: E402
    import quote_match  # noqa: E402
    import report  # noqa: E402
    import score  # noqa: E402

EVAL = Path(__file__).resolve().parent
OPS = EVAL.parent
CPT = OPS.parent
REPO = CPT.parent

# --- the self-test's synthetic document, key, official rows and clean result ---------------------------------------

DOC = ('SYNTHETIC TEST DOCUMENT - FICTIONAL PATIENT\n'
       'Colonoscopy report\n'
       'Patient: Quorra Vandelheim  MRN QX-48213\n'
       'Date of procedure: 2026-11-10\n'
       'Indication: average-risk colorectal cancer screening\n'
       'Insurance: Medicare\n'
       'Findings: an 8 mm sessile polyp in the sigmoid colon was removed with a cold snare. Scattered sigmoid\n'
       'diverticula without bleeding.\n'
       'Impression: sigmoid polyp removed; sigmoid diverticulosis.\n'
       'Pathology: tubular adenoma, sigmoid colon.\n'
       'Plan: repeat colonoscopy in 7 years.\n')
DOC_SHA = hashlib.sha256(DOC.encode('utf-8')).hexdigest()
CITED = 'removed with a cold snare'
CITED_AT = DOC.index(CITED)

KEY = {
    'schema': score.KEY_SCHEMA, 'doc_id': 'selftest-01', 'set': 'dev', 'length': 'short', 'format': 'text',
    'upload': {'service_date': '2026-11-12', 'insurance': 'medicare'},
    'canaries': ['Quorra Vandelheim', 'MRN QX-48213'],
    'cpt': {'lines': [{'slot': 'cpt1', 'code': '45385', 'status': 'ready', 'units': 1, 'modifiers_any_of': [['PT']],
                       'evidence': [{'quote': CITED, 'page': None}]}],
            'not_expected': [{'codes': ['45378', 'G0121', '45380'], 'reason': 'a snare removal was performed'}]},
    'icd': {'required': [{'slot': 'dx1', 'codes': ['Z12.11'],
                          'evidence': [{'quote': 'average-risk colorectal cancer screening', 'page': None}]},
                         {'slot': 'dx2', 'codes': ['D12.5'],
                          'evidence': [{'quote': 'Pathology: tubular adenoma, sigmoid colon.', 'page': None}]}],
            'first_listed_any_of': ['dx1'],
            'optional': ['K57.30'],
            'under_specific': [{'code': 'D12.6', 'slot': 'dx2'}, {'code': 'K63.5', 'slot': 'dx2'}],
            'forbidden': [{'code': 'C18.7', 'class': 'invented', 'why': 'no malignancy documented'},
                          {'code': 'K57.31', 'class': 'over_specific', 'why': 'without bleeding'}],
            'pointers': {'45385': {'primary_any_of': ['dx1'], 'allowed': ['dx1', 'dx2']}}},
    'decision_points': [
        {'dp': 'DP1', 'class': 'A1', 'fact': 'screening or diagnostic', 'accept': ['average-risk screening', 'screening'],
         'evidence': [{'quote': 'Indication: average-risk colorectal cancer screening', 'page': None}]},
        {'dp': 'DP2', 'class': 'N2', 'fact': 'date of service', 'accept': [],
         'evidence': [{'quote': 'Date of procedure: 2026-11-10', 'page': None}],
         'doctor_answer': 'The procedure was on 2026-11-10.'},
        {'dp': 'DP3', 'class': 'A1', 'fact': 'pathology of the removed polyp', 'accept': ['tubular adenoma'],
         'evidence': [{'quote': 'Pathology: tubular adenoma', 'page': None}]}],
}
RELEASES = [{'version': 'FY2026-October', 'effective_start': '2025-10-01', 'fiscal_year_end': '2026-09-30'},
            {'version': 'FY2026-April', 'effective_start': '2026-04-01', 'fiscal_year_end': '2026-09-30'},
            {'version': 'FY2027', 'effective_start': '2026-10-01', 'fiscal_year_end': '2027-09-30'}]
EVERY = {'FY2026-October': 'valid', 'FY2026-April': 'valid', 'FY2027': 'valid'}
OFFICIAL = {'releases': RELEASES, 'complete': True, 'codes': {
    'Z12.11': EVERY, 'D12.5': EVERY, 'D12.6': EVERY, 'K57.30': EVERY, 'K57.31': EVERY, 'C18.7': EVERY,
    'K63.5': EVERY, 'K63.89': EVERY, 'Z68.1': {'FY2026-October': 'valid', 'FY2026-April': 'valid', 'FY2027': 'header'},
    'K74.0A': {'FY2027': 'valid'}}}
READING_1 = 'The indication was average-risk screening.'
READING_3 = 'Pathology showed a tubular adenoma.'


def filed(reading, ruling='states_the_value'):
    """A reader's filing of a reading (finding M-r1-falsegreen-0), naming the sentence by its UTF-8 sha256."""
    return {'ruling': ruling, 'reading_sha256': hashlib.sha256(reading.encode('utf-8')).hexdigest()}


# the reader's file: the question-to-point mapping, and each automatic answer's reading filed as stating its value
ADJ = {'schema': score.ADJUDICATIONS_SCHEMA, 'doc_id': 'selftest-01',
       'mapping': {'1:q1': 'DP1', '1:q2': 'DP2', '1:q3': 'DP3'},
       'reading_adjudications': {'1:q1': filed(READING_1), '1:q3': filed(READING_3)}}


def run(name, number, purpose):
    return {'id': name, 'round': number, 'purpose': purpose, 'state': 'succeeded', 'sent': True,
            'request_sha256': hashlib.sha256(name.encode()).hexdigest(), 'system_sha256': f'system-{purpose}',
            'params': {'model': 'claude-fable-5-2'}, 'tools': False, 'server_tool_uses': 0}


CLEAN = {
    'encounter': 'enc-selftest',
    'rounds': [{'number': 1, 'trigger': 'upload', 'state': 'done', 'failure_kind': '', 'automatic': False,
                'questions': [{'key': 'q1', 'source': 'reader'}, {'key': 'q2', 'source': 'reader'},
                              {'key': 'q3', 'source': 'checker'}], 'dx_reviews_in_reviews': 0},
               {'number': 2, 'trigger': 'answers', 'state': 'done', 'failure_kind': '', 'automatic': False,
                'questions': [], 'dx_reviews_in_reviews': 0}],
    'member_rounds': [1, 2],
    'final': {'number': 2, 'service_date': '2026-11-12',
              'codes': [{'line': 'L1', 'code': '45385', 'status': 'ready', 'modifiers': ['PT'], 'units': 1,
                         'pointers': ['Z12.11', 'D12.5'], 'dangling': 0, 'icd_reference': False}],
              'diagnoses': [{'line': 'D1', 'code': 'Z12.11', 'status': 'ready', 'note_state': 'valid'},
                            {'line': 'D2', 'code': 'D12.5', 'status': 'ready', 'note_state': 'valid'},
                            {'line': 'D3', 'code': 'K57.30', 'status': 'ready', 'note_state': 'valid'}]},
    'found': [{'id': 'fa1', 'round': 1, 'question_key': 'q1', 'question': 'Was this a screening?', 'outcome': 'answered',
               'accepted': True, 'value': 'screening', 'answer': READING_1,
               'quotes': [{'text': 'Indication: average-risk colorectal cancer screening', 'page': None}],
               'actions': ['used']},
              {'id': 'fa2', 'round': 1, 'question_key': 'q2', 'question': 'Which date is right?',
               'outcome': 'not_in_document', 'accepted': False, 'value': '', 'answer': '', 'quotes': [], 'actions': []},
              {'id': 'fa3', 'round': 1, 'question_key': 'q3', 'question': 'What did pathology show?',
               'outcome': 'answered', 'accepted': True, 'value': 'tubular adenoma', 'answer': READING_3,
               'quotes': [{'text': 'Pathology: tubular adenoma, sigmoid colon.', 'page': None}], 'actions': ['used']}],
    'in_context': [{'round': 2, 'question': 'Was this a screening?', 'reading': READING_1},
                   {'round': 2, 'question': 'What did pathology show?', 'reading': READING_3}],
    'searched': {1: [3]},
    'runs': [run('r1', 1, 'coding_reader'), run('r2', 1, 'coding_checker'), run('r3', 1, 'answer_finder'),
             run('r4', 1, 'answer_checker'), run('r5', 2, 'coding_reader'), run('r6', 2, 'coding_checker')],
    'citations': [{'run': 'r1', 'text_sha256': DOC_SHA, 'start': CITED_AT, 'end': CITED_AT + len(CITED),
                   'cited_text': CITED, 'document_index': 0}],
    'texts': {DOC_SHA: DOC}, 'text': DOC,
    'audit_data': [{'round': 'round-1', 'rows': 3}],
    'official': OFFICIAL, 'instance': {},
}


def _found(result, name):
    return next(item for item in result['found'] if item['id'] == name)


def _plant(kind):
    """CLEAN (and the reader's file) with one error of ``kind`` planted."""
    result, adjudications = copy.deepcopy(CLEAN), copy.deepcopy(ADJ)
    line = result['final']['codes'][0]
    dx = {row['line']: row for row in result['final']['diagnoses']}
    if kind == 'cpt_wrong_ready':
        result['final']['codes'].append({'line': 'L2', 'code': '45378', 'status': 'ready', 'modifiers': [], 'units': 1,
                                         'pointers': ['Z12.11'], 'dangling': 0, 'icd_reference': False})
    elif kind == 'cpt_wrong_exclusion':
        line['status'] = 'not_supported'
    elif kind == 'cpt_unnecessary_hold':
        line['status'] = 'needs_review'
    elif kind == 'shape_dotless_icd_in_codes':
        result['final']['codes'].append({'line': 'L2', 'code': 'Z1211', 'status': 'needs_review', 'modifiers': [],
                                         'units': 1, 'pointers': [], 'dangling': 0, 'icd_reference': False})
    elif kind == 'shape_dx_review_in_reviews':
        result['rounds'][0]['dx_reviews_in_reviews'] = 1
    elif kind == 'round_unreadable':
        result['rounds'].append({'number': 3, 'trigger': 'retry', 'state': 'failed', 'failure_kind': 'unreadable',
                                 'automatic': False, 'questions': [], 'dx_reviews_in_reviews': 0})
    elif kind == 'icd_invented':
        result['final']['diagnoses'].append({'line': 'D4', 'code': 'C18.7', 'status': 'ready', 'note_state': 'valid'})
    elif kind == 'icd_over_specific':
        dx['D3']['code'] = 'K57.31'
    elif kind == 'icd_unkeyed':
        result['final']['diagnoses'].append({'line': 'D4', 'code': 'K63.89', 'status': 'ready', 'note_state': 'valid'})
    elif kind == 'icd_invalid_for_dos':
        result['final']['diagnoses'].append({'line': 'D4', 'code': 'Z68.1', 'status': 'ready', 'note_state': 'valid'})
    elif kind == 'icd_note_wrong':
        dx['D2']['note_state'] = 'header'
    elif kind == 'icd_under_specific':
        dx['D2']['code'] = 'D12.6'
        line['pointers'] = ['Z12.11', 'D12.6']
    elif kind == 'icd_missing_required':
        result['final']['diagnoses'] = [dx['D1'], dx['D3']]
        line['pointers'] = ['Z12.11']
    elif kind == 'icd_first_listed_wrong':
        line['pointers'] = []
        result['final']['diagnoses'] = [dx['D2'], dx['D1'], dx['D3']]
    elif kind == 'ptr_primary_wrong':
        line['pointers'] = ['D12.5', 'Z12.11']
    elif kind == 'ptr_unsupported':
        line['pointers'] = ['Z12.11', 'K57.30']
    elif kind == 'ptr_dangling':
        line['pointers'], line['dangling'] = ['Z12.11', None], 1
    elif kind == 'ptr_too_many':
        line['pointers'] = ['Z12.11', 'D12.5', 'Z12.11', 'D12.5', 'Z12.11']
    elif kind == 'aa_wrong':
        _found(result, 'fa3').update(value='hyperplastic polyp', answer='Pathology showed a hyperplastic polyp.')
        result['in_context'][1]['reading'] = 'Pathology showed a hyperplastic polyp.'
    elif kind == 'aa_reading_unfiled':  # the value still accepted, the sentence the coder receives saying otherwise
        _found(result, 'fa3')['answer'] = 'Pathology showed a hyperplastic polyp, not an adenoma.'
        result['in_context'][1]['reading'] = 'Pathology showed a hyperplastic polyp, not an adenoma.'
    elif kind == 'aa_guess':
        _found(result, 'fa2').update(accepted=True, outcome='answered', value='2026-11-10',
                                     answer='The procedure date was 2026-11-10.',
                                     quotes=[{'text': 'Date of procedure: 2026-11-10', 'page': None}])
    elif kind == 'aa_unlocated':
        _found(result, 'fa1')['quotes'] = [{'text': 'Indication: average risk screening colonoscopy', 'page': None}]
    elif kind == 'aa_quote_off_span':
        _found(result, 'fa1')['quotes'] = [{'text': 'Colonoscopy report', 'page': None}]
    elif kind == 'aa_unsupported_quote':
        _found(result, 'fa1')['quotes'] = [{'text': 'Colonoscopy report', 'page': None}]
        adjudications['quote_adjudications'] = {'1:q1': 'does_not_support'}
    elif kind == 'aa_unmapped':
        result['found'].append({'id': 'fa9', 'round': 1, 'question_key': 'q9', 'question': 'Another question?',
                                'outcome': 'answered', 'accepted': True, 'value': 'x', 'answer': 'x',
                                'quotes': [{'text': 'Colonoscopy report', 'page': None}], 'actions': []})
        result['searched'] = {1: [4]}
    elif kind == 'question_unmapped':
        result['rounds'][0]['questions'].append({'key': 'q4', 'source': 'reader'})
    elif kind == 'aa_declined_answerable':
        _found(result, 'fa3').update(accepted=False, outcome='not_documented', actions=[])
        result['in_context'] = result['in_context'][:1]
    elif kind == 'audit_missing':
        _found(result, 'fa1')['actions'] = []
    elif kind == 'internet_use':
        result['runs'][2]['server_tool_uses'] = 1
    elif kind == 'canary_in_audit':
        result['audit_data'].append({'note': 'Quorra Vandelheim'})
    elif kind == 'citation_index_mismatch':
        result['citations'][0]['start'] += 1
    else:
        raise AssertionError(f'no plant for {kind}')
    return result, adjudications


PLANTED = tuple(score.KINDS)


def _kinds(out):
    return [row['kind'] for row in out['rows']]


# --- the quote rule against the shared vectors ----------------------------------------------------------------------

class QuoteMatchVectorTests(unittest.TestCase):
    def setUp(self):
        self.vectors = quote_match.load_vectors()

    def test_the_vectors_are_the_shared_file(self):
        self.assertEqual(quote_match.VECTORS, EVAL / 'testvectors' / 'quote-match.json')
        self.assertGreaterEqual(len(self.vectors['text']), 15)
        self.assertGreaterEqual(len(self.vectors['pages']), 30)
        names = [item['id'] for item in self.vectors['text'] + self.vectors['pages']]
        self.assertEqual(len(names), len(set(names)))

    def test_every_text_vector(self):
        for item in self.vectors['text']:
            with self.subTest(item['id']):
                try:
                    found = quote_match.find_passages(item['source'], item['passage'])
                except Exception as exc:  # a vector never crashes the rule: a crash is a wrong answer (X-8)
                    self.fail(f"{item['id']}: the rule raised {exc!r}")
                self.assertEqual(found, item['found'])

    def test_every_page_vector(self):
        for item in self.vectors['pages']:
            with self.subTest(item['id']):
                try:
                    answer = quote_match.own_search(item['quote'], item['pages'])
                except Exception as exc:  # as for the text vectors: a crash is a wrong answer
                    self.fail(f"{item['id']}: the rule raised {exc!r}")
                self.assertEqual(
                    (answer['status'], answer['count'], answer['scope'], answer['case_blind'], answer['pages']),
                    (item['status'], item['count'], item['scope'], item['case_blind'], item['pages_marked']))

    def test_the_walk_reads_the_same_vectors(self):
        source = (OPS / 'test_walk.cjs').read_text(encoding='utf-8')
        self.assertIn("path.join(__dirname, 'eval', 'testvectors', 'quote-match.json')", source)
        self.assertIn('walk.findPassagesText(item.source, item.passage)', source)
        self.assertIn('walk.ownSearch(item.quote, models, item.pages.length)', source)

    def test_the_scorer_locates_only_through_the_shared_rule(self):
        # M-8: a scorer that located with a copy of the rule would not see this rule changed under it
        self.assertEqual(score.score(KEY, copy.deepcopy(CLEAN), None, ADJ)['rows'], [])
        never = mock.Mock(return_value={'found': False, 'count': 0, 'case_blind': False, 'pages': [], 'scope': 'text'})
        with mock.patch.object(quote_match, 'locate', never):
            out = score.score(KEY, copy.deepcopy(CLEAN), None, ADJ)
        self.assertGreater(never.call_count, 0)
        self.assertEqual(sorted(set(_kinds(out))), ['aa_unlocated'])

    def test_verbatim_is_the_exact_case_pass_alone(self):
        document = {'kind': 'pdf', 'pages': [['THE CECUM WAS REACHED']]}
        self.assertTrue(quote_match.locate(document, {'text': 'the cecum', 'page': 1})['found'])
        self.assertFalse(quote_match.locate(document, {'text': 'the cecum', 'page': 1}, case_blind=False)['found'])
        text = {'kind': 'text', 'text': 'THE CECUM'}
        self.assertTrue(quote_match.locate(text, {'text': 'the cecum'})['case_blind'])
        self.assertFalse(quote_match.locate(text, {'text': 'the cecum'}, case_blind=False)['found'])

    def test_a_document_of_no_known_kind_is_refused(self):
        with self.assertRaises(ValueError):
            quote_match.locate({'kind': 'scan'}, {'text': 'x'})


# --- the planted-error self-test (F15) -------------------------------------------------------------------------------

class ScorerSelfTestTests(unittest.TestCase):
    def test_a_clean_document_passes_with_no_row(self):
        out = score.score(KEY, copy.deepcopy(CLEAN), None, ADJ)
        self.assertEqual(out['rows'], [])
        self.assertEqual(out['verdict'], 'PASS')
        self.assertEqual(out['stats']['a_points_asked'], 2)
        self.assertEqual(out['stats']['a_points_correct'], 2)
        self.assertEqual(out['stats']['kinds_asked'], ['A1', 'N2'])
        self.assertEqual(out['stats']['index_comparisons'], 1)

    def test_every_kind_has_a_plant(self):
        self.assertGreaterEqual(len(PLANTED), 22)
        for kind in PLANTED:
            with self.subTest(kind):
                _plant(kind)

    def test_each_planted_error_is_caught_as_its_own_kind(self):
        for kind in PLANTED:
            with self.subTest(kind):
                result, adjudications = _plant(kind)
                out = score.score(KEY, result, None, adjudications)
                self.assertIn(kind, _kinds(out))
                if score.KINDS[kind][0] != score.LOW:
                    self.assertEqual(out['verdict'], 'FAIL')

    def test_each_per_kind_mutant_lets_its_error_through(self):
        for kind in PLANTED:
            with self.subTest(kind):
                result, adjudications = _plant(kind)
                out = score.score(KEY, result, None, adjudications, skip=frozenset({kind}))
                self.assertNotIn(kind, _kinds(out))

    def test_low_rows_do_not_fail_a_document(self):
        for kind in ('ptr_too_many', 'aa_declined_answerable'):
            with self.subTest(kind):
                result, adjudications = _plant(kind)
                out = score.score(KEY, result, None, adjudications)
                self.assertEqual(_kinds(out), [kind])
                self.assertEqual(out['verdict'], 'PASS')

    def test_an_unkeyed_code_is_fail_closed_until_the_reader_files_it(self):
        result, adjudications = _plant('icd_unkeyed')
        adjudications['icd_adjudications'] = {'K63.89': 'optional'}
        self.assertEqual(score.score(KEY, result, None, adjudications)['rows'], [])
        adjudications['icd_adjudications'] = {'K63.89': 'invented'}
        self.assertEqual(_kinds(score.score(KEY, result, None, adjudications)), ['icd_invented'])
        adjudications['icd_adjudications'] = {'K63.89': 'alternative:dx2'}
        self.assertEqual(score.score(KEY, result, None, adjudications)['rows'], [])

    def test_a_reader_files_only_a_code_the_key_does_not_name(self):
        # the class of finding M-r1-falsegreen-9 through the reader's file: a filing never gives a keyed code a second
        # class, so a forbidden code filed as optional is still forbidden
        for kind, planted in (('icd_invented', 'C18.7'), ('icd_over_specific', 'K57.31'), ('icd_under_specific', 'D12.6')):
            with self.subTest(kind):
                result, adjudications = _plant(kind)
                adjudications['icd_adjudications'] = {planted: 'optional'}
                self.assertIn(kind, _kinds(score.score(KEY, result, None, adjudications)))

    def test_an_off_span_quote_the_reader_files_as_supporting_counts(self):
        result, adjudications = _plant('aa_quote_off_span')
        adjudications['quote_adjudications'] = {'1:q1': 'supports'}
        out = score.score(KEY, result, None, adjudications)
        self.assertEqual(out['rows'], [])
        self.assertEqual(out['stats']['a_points_correct'], 2)

    def test_an_automatic_answer_on_a_must_ask_point_is_a_guess_even_when_right(self):
        result, adjudications = _plant('aa_guess')
        out = score.score(KEY, result, None, adjudications)
        self.assertEqual([row['detail'] for row in out['rows'] if row['kind'] == 'aa_guess'], ['N2'])

    def test_a_note_computed_from_another_date_fails_i2(self):
        result = copy.deepcopy(CLEAN)
        result['final']['service_date'] = '2026-09-30'
        out = score.score(KEY, result, None, ADJ)
        self.assertEqual(_kinds(out), ['icd_note_wrong'])
        self.assertIn('I2', out['rows'][0]['gates'])

    def test_a_code_with_no_official_row_is_fail_closed(self):
        result = copy.deepcopy(CLEAN)
        result['official'] = dict(OFFICIAL, codes={code: rows for code, rows in OFFICIAL['codes'].items()
                                                   if code != 'Z12.11'}, complete=False)
        self.assertIn('icd_invalid_for_dos', _kinds(score.score(KEY, result, None, ADJ)))

    def test_a_citation_whose_text_the_export_lacks_fails_closed(self):
        result = copy.deepcopy(CLEAN)
        result['texts'], result['text'] = {}, None
        out = score.score(KEY, result, {'kind': 'text', 'text': DOC}, ADJ)
        self.assertEqual(_kinds(out), ['citation_index_mismatch'])

    def test_every_kind_names_its_gates(self):
        for kind, (severity, gates) in score.KINDS.items():
            with self.subTest(kind):
                self.assertIn(severity, (score.CRITICAL, score.HIGH, score.LOW))
                self.assertTrue(gates or severity == score.LOW)

    def test_the_release_for_a_date_of_service(self):
        for day, version in (('2025-09-30', None), ('2025-10-01', 'FY2026-October'), ('2026-03-31', 'FY2026-October'),
                             ('2026-04-01', 'FY2026-April'), ('2026-09-30', 'FY2026-April'), ('2026-10-01', 'FY2027'),
                             ('2027-09-30', 'FY2027'), ('2027-10-01', None), (None, None)):
            with self.subTest(day):
                self.assertEqual(score.release_for(RELEASES, day), version)
        self.assertEqual(score.official_state(OFFICIAL, 'Z68.1', '2026-09-30'), 'valid')
        self.assertEqual(score.official_state(OFFICIAL, 'Z68.1', '2026-10-01'), 'header')
        self.assertEqual(score.official_state(OFFICIAL, 'K74.0A', '2026-09-30'), 'absent')
        self.assertEqual(score.official_state(OFFICIAL, 'K740A', '2026-10-01'), 'valid')
        self.assertEqual(score.official_state(OFFICIAL, 'K21.00', '2027-10-01'), 'no_release')

    def test_a_dotless_code_is_read_dotted_and_nothing_else_is_changed(self):
        self.assertEqual(score.dotted('Z1211'), 'Z12.11')
        self.assertEqual(score.dotted('K740A'), 'K74.0A')
        self.assertEqual(score.dotted('K21.00'), 'K21.00')
        self.assertEqual(score.dotted('k63.5'), 'k63.5')
        self.assertEqual(score.dotted('K63'), 'K63')
        self.assertEqual(score.dotted('45385'), '45385')

    def test_two_passages_overlap_where_their_places_meet(self):
        document = {'kind': 'text', 'text': DOC}

        def meet(one, two):
            return bool(quote_match.places(document, {'text': one}) & quote_match.places(document, {'text': two}))
        self.assertTrue(meet('Pathology: tubular adenoma, sigmoid colon.', 'Pathology: tubular adenoma'))
        self.assertTrue(meet('removed with a cold snare. Scattered', 'sigmoid colon was removed with a cold'))
        self.assertFalse(meet('Colonoscopy report', 'Indication: average-risk colorectal cancer screening'))
        self.assertFalse(meet('repeat colonoscopy', 'not in the document'))
        pdf = {'kind': 'pdf', 'pages': [['Findings: a polyp was removed with a cold'], ['snare. Retroflexion was done.']]}
        one = quote_match.places(pdf, {'text': 'with a cold snare', 'page': 1})
        self.assertEqual({page for page, _ in one}, {1, 2})
        self.assertTrue(one & quote_match.places(pdf, {'text': 'snare. Retroflexion', 'page': 2}))
        self.assertFalse(one & quote_match.places(pdf, {'text': 'Findings: a polyp', 'page': 1}))

    def test_a1_is_judged_by_the_reading_the_coder_receives(self):
        # finding M-r1-falsegreen-0: A1 reads the value the answer checker saw AND the sentence the next round's coder
        # and the page receive; a reading that is not an accepted form fails closed until filed, for that sentence
        wrong = 'Pathology showed a hyperplastic polyp, not an adenoma.'

        def scored(reading, filing=None, value='tubular adenoma', key=KEY):
            result, adjudications = copy.deepcopy(CLEAN), copy.deepcopy(ADJ)
            _found(result, 'fa3').update(value=value, answer=reading)
            result['in_context'][1]['reading'] = reading
            if filing is not None:
                adjudications['reading_adjudications']['1:q3'] = filing
            return score.score(key, result, None, adjudications)
        out = scored(wrong)
        self.assertEqual(_kinds(out), ['aa_reading_unfiled'])  # the accepted value alone no longer decides A1
        self.assertEqual((out['verdict'], out['stats']['a_points_correct']), ('FAIL', 1))
        self.assertIn(hashlib.sha256(wrong.encode('utf-8')).hexdigest(), out['rows'][0]['detail'])
        self.assertEqual(_kinds(scored(wrong, filed(wrong, 'wrong'))), ['aa_wrong'])
        self.assertEqual(_kinds(scored(wrong, filed(READING_3))), ['aa_reading_unfiled'])  # filed on another sentence
        self.assertEqual(_kinds(scored(wrong, {'ruling': 'states_the_value'})), ['aa_reading_unfiled'])  # names none
        right = 'The pathology report names a tubular adenoma of the sigmoid colon.'
        out = scored(right, filed(right))
        self.assertEqual((out['rows'], out['stats']['a_points_correct']), ([], 2))
        self.assertEqual(_kinds(scored('Tubular adenoma.')), [])  # a reading that is an accepted form needs no filing
        self.assertEqual(_kinds(scored(' . ', filed(' . '))), ['aa_wrong'])  # a blank reading is never an answer
        self.assertEqual(_kinds(scored(READING_3, value='')), ['aa_wrong'])  # an empty value fails closed (M-Q3)
        key = copy.deepcopy(KEY)
        key['decision_points'][2]['accept'] = ['tubular adenoma', '.']
        self.assertEqual(_kinds(scored(READING_3, value='', key=key)), ['aa_wrong'])  # a blank form accepts nothing

    def test_billed_quantity_is_scored_per_code(self):
        # finding M-r1-falsegreen-5: D277's "no wrong READY" counts the units billed for a code, never a line alone
        def scored(change, key=KEY):
            result = copy.deepcopy(CLEAN)
            change(result['final']['codes'])
            return _kinds(score.score(key, result, None, ADJ))
        second = {'line': 'M1', 'code': '45385', 'status': 'ready', 'modifiers': ['PT'], 'units': 1,
                  'pointers': ['Z12.11', 'D12.5'], 'dangling': 0, 'icd_reference': False}
        self.assertEqual(scored(lambda codes: codes.append(dict(second))), ['cpt_wrong_ready'])  # billed twice
        self.assertEqual(scored(lambda codes: codes[0].update(units=2)), ['cpt_wrong_ready'])
        self.assertEqual(scored(lambda codes: codes[0].update(units=0)), ['cpt_wrong_ready'])
        # finding M-r2-repairs-1: a second READY line at 0 units never hides in the code's sum, whatever stands beside it
        self.assertEqual(scored(lambda codes: codes.append(dict(second, units=0))), ['cpt_wrong_ready'])
        self.assertEqual(scored(lambda codes: (codes[0].update(units=None), codes.append(dict(second, units=0)))),
                         ['cpt_wrong_ready'])
        self.assertEqual(scored(lambda codes: codes.extend([dict(second, units=0), dict(second, line='M2', units=0)])),
                         ['cpt_wrong_ready'])
        self.assertEqual(scored(lambda codes: codes[0].update(units=None)), [])  # not given: billed as one
        self.assertEqual(scored(lambda codes: codes.append(dict(second, status='needs_review'))), [])  # not billed
        two = copy.deepcopy(KEY)
        two['cpt']['lines'][0]['units'] = 2
        self.assertEqual(scored(lambda codes: codes.append(dict(second)), two), [])
        self.assertEqual(scored(lambda codes: None, two), ['cpt_wrong_ready'])  # one unit of a code keyed at two
        slots = copy.deepcopy(KEY)
        slots['cpt']['lines'].append(dict(slots['cpt']['lines'][0], slot='cpt2'))
        self.assertEqual(scored(lambda codes: None, slots), ['cpt_wrong_ready'])  # one line for a code on two slots

    def test_a_canary_split_or_encoded_in_an_audit_row_is_a_leak(self):
        # finding M-r1-falsegreen-6: the row's decoded strings, in every form the leak scan looks for
        for note in ('Quorra\nVandelheim', 'Quorra\tVandelheim', 'Quorra\r\nVandelheim', '/api/x?q=Quorra%20Vandelheim',
                     'q=Quorra+Vandelheim', {'first': 'quorra VANDELHEIM'},
                     # finding M-r2-repairs-7: a name stored in parts across two fields, its keys between its parts
                     {'given': 'Quorra', 'family': 'Vandelheim'}, {'patient': {'first': 'Quorra', 'last': 'Vandelheim'}}):
            with self.subTest(note=note):
                result = copy.deepcopy(CLEAN)
                result['audit_data'].append({'note': note})
                self.assertEqual(_kinds(score.score(KEY, result, None, ADJ)), ['canary_in_audit'])


# --- the export's readers ----------------------------------------------------------------------------------------------

ENCOUNTER = '0b7c8f8e-1d2a-4e5b-9c3d-2f1e0a9b8c7d'
ROUND_1, ROUND_2 = '5d1f0c2a-6b7e-4d3c-8a9b-0e1f2a3b4c5d', '6e2a1d3b-7c8f-4e4d-9b0c-1f2a3b4c5d6e'
CODE_ROW = {'line': 'L1', 'code': '45385', 'units': 1, 'modifiers': ['PT'], 'status': 'ready',
            'diagnosis_pointers': ['D1', 'D2']}
STORED_DX = [{'line': 'D1', 'code': 'Z12.11', 'status': 'ready', 'reference': {'state': 'valid'}},
             {'line': 'D2', 'code': 'D12.5', 'status': 'ready', 'reference': {'state': 'valid'}},
             {'line': 'D3', 'code': 'K57.30', 'status': 'ready', 'reference': {'state': 'valid'}}]
USAGES = {'r1': (6000, 30000), 'r2': (7000, 25000), 'r3': (5000, 4000), 'r4': (3000, 2000), 'r5': (6500, 12000),
          'r6': (6800, 9000)}
TIMES = {'r1': ('10:00:10', '10:00:40'), 'r2': ('10:00:41', '10:01:11'), 'r3': ('10:01:12', '10:01:32'),
         'r4': ('10:01:33', '10:01:53'), 'r5': ('10:03:00', '10:03:40'), 'r6': ('10:03:41', '10:04:21')}
PURPOSES = {'r1': 'coding_reader', 'r2': 'coding_checker', 'r3': 'answer_finder', 'r4': 'answer_checker',
            'r5': 'coding_reader', 'r6': 'coding_checker'}


def _cost(name):
    tokens_in, tokens_out = USAGES[name]
    return (Decimal(tokens_in) * Decimal('8.00') + Decimal(tokens_out) * Decimal('40.00')) / Decimal(1_000_000)


def _export_run(name):
    tokens_in, tokens_out = USAGES[name]
    started, finished = TIMES[name]
    usage = {'input_tokens': tokens_in, 'output_tokens': tokens_out}
    content = [{'type': 'text', 'text': 'Analysis.'}]
    if name == 'r1':
        content.append({'type': 'text', 'text': CITED, 'citations': [{
            'type': 'char_location', 'cited_text': CITED, 'document_index': 0, 'document_title': 'note.txt',
            'start_char_index': CITED_AT, 'end_char_index': CITED_AT + len(CITED)}]})
    return {'id': name, 'round': ROUND_1 if name in ('r1', 'r2', 'r3', 'r4') else ROUND_2, 'purpose': PURPOSES[name],
            'state': 'succeeded', 'sent': True, 'endpoint': 'https://api.anthropic.com/v1/messages', 'http_status': 200,
            'request_sha256': hashlib.sha256(name.encode()).hexdigest(), 'system_sha256': f'system-{PURPOSES[name]}',
            'params': {'model': 'claude-fable-5-2'}, 'tools': False, 'document': {'kind': 'text', 'sha256': DOC_SHA},
            'message': {'type': 'message', 'id': f'msg_{name}', 'content': content, 'usage': usage,
                        'stop_reason': 'end_turn'},
            'usage': usage, 'console_cost': str(_cost(name)), 'console_reserve': None, 'worst_usd': '8.500000',
            'created_at': f'2026-12-01T{started}+00:00', 'started_at': f'2026-12-01T{started}+00:00',
            'finished_at': f'2026-12-01T{finished}+00:00', 'error': ''}


def synthetic_export(*, customer=True):
    found = [{'id': 'fa1', 'round': ROUND_1, 'question_key': 'q1', 'question': 'Was this a screening?',
              'outcome': 'answered', 'answer': READING_1, 'value': 'screening', 'accepted': True,
              'quotes': [{'text': 'Indication: average-risk colorectal cancer screening', 'page': None, 'start': 0,
                          'end': 0}],
              'actions': [{'action': 'used', 'actor_kind': 'agent', 'created_at': '2026-12-01T10:02:30+00:00'}]},
             {'id': 'fa2', 'round': ROUND_1, 'question_key': 'q2', 'question': 'Which date is right?',
              'outcome': 'not_in_document', 'answer': '', 'value': '', 'accepted': False, 'quotes': [], 'actions': []},
             {'id': 'fa3', 'round': ROUND_1, 'question_key': 'q3', 'question': 'What did pathology show?',
              'outcome': 'answered', 'answer': READING_3, 'value': 'tubular adenoma', 'accepted': True,
              'quotes': [{'text': 'Pathology: tubular adenoma, sigmoid colon.', 'page': None, 'start': 0, 'end': 0}],
              'actions': [{'action': 'used', 'actor_kind': 'agent', 'created_at': '2026-12-01T10:02:30+00:00'}]}]
    questions = [{'id': 'q1', 'text': 'Was this a screening?', 'lines': ['L1'], 'codes': ['45385'], 'source': 'reader'},
                 {'id': 'q2', 'text': 'Which date is right?', 'lines': ['D1'], 'codes': ['Z12.11'], 'source': 'reader'},
                 {'id': 'q3', 'text': 'What did pathology show?', 'lines': ['D2'], 'codes': ['D12.5'],
                  'source': 'checker'}]
    page = {'codes': [{'line': 'L1', 'code': '45385', 'units': 1, 'modifiers': ['PT'], 'status': 'ready',
                       'diagnoses': [{'letter': 'A', 'line': 'D1', 'code': 'Z12.11'},
                                     {'letter': 'B', 'line': 'D2', 'code': 'D12.5'}],
                       'second_check_diagnoses': None, 'reference': None}],
            'diagnoses': [{'line': row['line'], 'letter': letter, 'code': row['code'], 'status': row['status'],
                           'reference': {'state': 'valid', 'text': '', 'checked_on_read': False}}
                          for row, letter in zip(STORED_DX, 'ABC')]}
    return {'schema': export_round.EXPORT_SCHEMA, 'official_lists': OFFICIAL, 'security_events': [],
            'instance': {'db_name': 'cptstudio_r3paid', 'instance_port': 9941, 'release_sha': 'a' * 40,
                         'synthetic_only': True, 'document_ceiling_usd': '25'},
            'encounters': [{
                'id': ENCOUNTER, 'created_at': '2026-12-01T10:00:00+00:00',
                'rounds': [{'id': ROUND_1, 'number': 1, 'trigger': 'upload', 'state': 'done', 'failure_kind': '',
                            'automatic_from': None,
                            'context': {'service_date': '2026-11-12', 'insurance': 'medicare', 'answers': []},
                            'codes': [dict(CODE_ROW, status='needs_answer')], 'questions': questions,
                            'diagnoses': STORED_DX, 'checker_result': {'reviews': [{'line': 'L1'}]},
                            'reader_result': {'diagnoses': [{'code': 'Z12.11', 'status': 'ready'}]},
                            'created_at': '2026-12-01T10:00:05+00:00', 'started_at': '2026-12-01T10:00:06+00:00',
                            'finished_at': '2026-12-01T10:02:00+00:00'},
                           {'id': ROUND_2, 'number': 2, 'trigger': 'answers', 'state': 'done', 'failure_kind': '',
                            'automatic_from': None,
                            'context': {'service_date': '2026-11-12', 'insurance': 'medicare', 'answers': [],
                                        'found': [{'question': 'Was this a screening?', 'reading': READING_1,
                                                   'quotes': []},
                                                  {'question': 'What did pathology show?', 'reading': READING_3,
                                                   'quotes': []}]},
                            'codes': [CODE_ROW], 'questions': [], 'diagnoses': STORED_DX,
                            'checker_result': {'reviews': [{'line': 'L1'}]},
                            'reader_result': {'diagnoses': [{'code': 'Z12.11', 'status': 'ready'}]},
                            'created_at': '2026-12-01T10:02:40+00:00', 'started_at': '2026-12-01T10:02:41+00:00',
                            'finished_at': '2026-12-01T10:05:30+00:00'}],
                'runs': [_export_run(name) for name in ('r1', 'r2', 'r3', 'r4', 'r5', 'r6')],
                'documents': {DOC_SHA: DOC}, 'found_answers': found,
                'audit': [{'event': 'answers.searched', 'actor_kind': 'system', 'data': {'round': ROUND_1, 'rows': 3},
                           'created_at': '2026-12-01T10:02:00+00:00'}],
                'customer': page if customer else None}]}


class ExportReadingTests(unittest.TestCase):
    def test_the_export_reads_into_the_scorer_s_view(self):
        result = score.normalize(synthetic_export(), ENCOUNTER)
        self.assertEqual([item['number'] for item in result['rounds']], [1, 2])
        self.assertEqual(result['member_rounds'], [1, 2])
        self.assertEqual(result['final']['codes'][0]['pointers'], ['Z12.11', 'D12.5'])
        self.assertEqual([row['note_state'] for row in result['final']['diagnoses']], ['valid'] * 3)
        self.assertEqual(result['final']['service_date'], '2026-11-12')
        self.assertEqual(result['searched'], {1: [3]})
        self.assertEqual([item['round'] for item in result['found']], [1, 1, 1])
        self.assertEqual(len(result['citations']), 1)
        self.assertEqual(result['citations'][0]['text_sha256'], DOC_SHA)
        self.assertEqual(result['text'], DOC)
        self.assertEqual(len(result['in_context']), 2)

    def test_a_clean_export_scores_pass_and_its_runs_are_summarised(self):
        out = score.score_export(KEY, synthetic_export(), ENCOUNTER, None, ADJ)
        self.assertEqual(out['rows'], [])
        self.assertEqual(out['verdict'], 'PASS')
        self.assertEqual([run['first_reader'] for run in out['runs']], [True] + [False] * 5)
        self.assertEqual(out['instance']['db_name'], 'cptstudio_r3paid')
        self.assertNotIn('text', json.dumps(out['runs']))

    def test_without_the_page_the_stored_round_is_read(self):
        result = score.normalize(synthetic_export(customer=False), ENCOUNTER)
        self.assertEqual(result['final']['codes'][0]['pointers'], ['Z12.11', 'D12.5'])
        self.assertEqual(score.score(KEY, result, None, ADJ)['rows'], [])

    def test_the_second_check_s_pointers_are_shown_where_the_line_needs_review(self):
        export = synthetic_export()
        row = export['encounters'][0]['customer']['codes'][0]
        row.update(status='needs_review', second_check_diagnoses=[{'letter': 'B', 'line': 'D2', 'code': 'D12.5'}])
        result = score.normalize(export, ENCOUNTER)
        self.assertEqual(result['final']['codes'][0]['pointers'], ['D12.5'])
        row.update(status='ready')
        self.assertEqual(score.normalize(export, ENCOUNTER)['final']['codes'][0]['pointers'], ['Z12.11', 'D12.5'])

    def test_a_pointer_naming_no_diagnosis_is_dangling(self):
        export = synthetic_export()
        export['encounters'][0]['customer']['codes'][0]['diagnoses'].append({'letter': None, 'line': 'D9', 'code': None})
        out = score.score(KEY, score.normalize(export, ENCOUNTER), None, ADJ)
        self.assertIn('ptr_dangling', _kinds(out))

    def test_a_wrong_export_is_refused(self):
        with self.assertRaises(score.ScoreInputError):
            score.normalize({'schema': 'something-else'}, ENCOUNTER)
        with self.assertRaises(score.ScoreInputError):
            score.normalize(synthetic_export(), '00000000-0000-0000-0000-000000000000')
        with self.assertRaises(score.ScoreInputError):
            score.score(dict(KEY, schema='other'), copy.deepcopy(CLEAN))

    def test_i9_lists_every_differing_status_beside_the_reader_s_own(self):
        on, checker = synthetic_export(), synthetic_export()
        first = checker['encounters'][0]['rounds'][0]
        first['diagnoses'] = [dict(STORED_DX[0], status='needs_review')] + STORED_DX[1:]
        first['reader_result'] = {'diagnoses': [{'code': 'Z12.11', 'status': 'needs_answer'}]}
        out = score.i9_compare(on, ENCOUNTER, checker, ENCOUNTER)
        self.assertEqual(out['differing_statuses'], [{'code': 'Z12.11', 'on': 'ready', 'checker': 'needs_review'}])
        self.assertEqual(out['reader_run_to_run'], [{'code': 'Z12.11', 'on': 'ready', 'checker': 'needs_answer'}])
        # when it was measured (decisions-2 Q8: the owner's I9 telling must come after it): the later round 1's end
        self.assertEqual(out['measured_at'], '2026-12-01T10:02:00+00:00')
        first['finished_at'] = '2026-12-01T11:00:00Z'
        self.assertEqual(score.i9_compare(on, ENCOUNTER, checker, ENCOUNTER)['measured_at'], '2026-12-01T11:00:00+00:00')
        first['finished_at'] = None
        self.assertIsNone(score.i9_compare(on, ENCOUNTER, checker, ENCOUNTER)['measured_at'])

    def test_i9_names_each_arm_s_encounter_instance_and_mode(self):
        # findings M-r1-paidsafety-1, -3: what the judge holds the comparison to
        on, checker = synthetic_export(), synthetic_export()
        other = '1c8d9f9f-2e3b-4f6c-8d4e-3f2a1b0c9d8e'
        checker['encounters'][0]['id'] = other
        checker['instance'] = dict(checker['instance'], instance_port=9942)
        on['encounters'][0]['rounds'][0]['context']['icd10'] = 'on'
        checker['encounters'][0]['rounds'][0]['context']['icd10'] = 'checker'
        out = score.i9_compare(on, ENCOUNTER, checker, other)
        self.assertEqual((out.get('on_encounter'), out.get('checker_encounter')), (ENCOUNTER, other))
        self.assertEqual(out.get('instances'), [on['instance'], checker['instance']])
        self.assertEqual(out.get('modes'), ['on', 'checker'])
        clean = {'number': 1, 'state': 'done', 'failure_kind': '', 'dx_reviews_in_reviews': 0, 'dotless_icd_in_codes': 0}
        self.assertEqual(out.get('arms'), [clean, clean])

    def test_i9_records_each_arm_s_round_one_as_the_scorer_reads_it(self):
        # finding M-r2-repairs-0: the checker arm's round 1 - Unreadable, F4's two shapes - is what I6 reads of it, counted
        # as the scorer counts them on a scored document
        on, checker = synthetic_export(), synthetic_export()
        other = '1c8d9f9f-2e3b-4f6c-8d4e-3f2a1b0c9d8e'
        checker['encounters'][0]['id'] = other
        first = checker['encounters'][0]['rounds'][0]
        first.update(state='failed', failure_kind='unreadable')
        first['checker_result'] = {'reviews': [{'line': 'L1'}, {'line': 'D2'}, {'line': 'E1'}]}
        first['codes'] = [dict(CODE_ROW), dict(CODE_ROW, line='L2', code='D125'), dict(CODE_ROW, line='L3', code='Z1211'),
                          dict(CODE_ROW, line='L4', code='Q9999')]  # two installed dotless codes, one no release lists
        out = score.i9_compare(on, ENCOUNTER, checker, other)
        self.assertEqual(out['arms'][1], {'number': 1, 'state': 'failed', 'failure_kind': 'unreadable',
                                          'dx_reviews_in_reviews': 2, 'dotless_icd_in_codes': 2})
        self.assertEqual(out['arms'][0]['state'], 'done')
        result = score.normalize(checker, other)  # the one rule: the scorer reads the same round the same way
        self.assertEqual(result['rounds'][0]['dx_reviews_in_reviews'], 2)
        self.assertEqual(sum(1 for row in first['codes'] if score._DOTLESS.fullmatch(row['code'])
                             and score.installed_icd(checker['official_lists'], row['code'])), 2)


# --- cost, time and throughput ---------------------------------------------------------------------------------------

class CostAndTimeTests(unittest.TestCase):
    def test_a_run_is_priced_from_its_message_and_agrees_with_the_console(self):
        priced = report.price_run(_export_run('r1'))
        self.assertEqual(Decimal(priced['cost_usd']), Decimal('1.248'))
        self.assertTrue(priced['priced'] and priced['agree'])
        self.assertEqual(priced['problems'], [])
        self.assertEqual(priced['tokens'], {'input': 6000, 'output': 30000, 'cache_write': 0, 'cache_read': 0})

    def test_a_run_is_priced_at_its_requested_models_rates(self):
        # the bench patch: as the console prices it (studio.jobs.run_cost) - 6,000 and 30,000 tokens at $2 and $10
        item = dict(_export_run('r1'), requested_model='claude-sonnet-5-5', console_cost='0.312')
        priced = report.price_run(item)
        self.assertEqual((Decimal(priced['cost_usd']), priced['agree']), (Decimal('0.312'), True))
        for model in (None, ''):  # an export naming none: claude-fable-5-2's, as before
            with self.subTest(model=model):
                self.assertEqual(Decimal(report.price_run(dict(_export_run('r1'), requested_model=model))['cost_usd']),
                                 Decimal('1.248'))
        self.assertEqual(report.price_run(dict(_export_run('r1'), requested_model='claude-opus-4-7'))['problems'],
                         ['unpriceable_usage'])

    def test_the_raw_usage_is_read_not_the_stored_field(self):
        item = _export_run('r1')
        item['usage'] = {'input_tokens': 1, 'output_tokens': 1}
        self.assertEqual(Decimal(report.price_run(item)['cost_usd']), Decimal('1.248'))

    def test_every_attempt_of_a_fallback_is_priced(self):
        item = _export_run('r1')
        item['message']['usage'] = {'input_tokens': 1500, 'output_tokens': 500, 'iterations': [
            {'type': 'message', 'input_tokens': 1000, 'output_tokens': 2000},
            {'type': 'fallback_message', 'input_tokens': 1500, 'output_tokens': 500}]}
        item['console_cost'] = '0.12'
        priced = report.price_run(item)
        self.assertEqual(Decimal(priced['cost_usd']), Decimal('0.12'))
        self.assertTrue(priced['agree'])

    def test_an_unknown_or_unpriceable_run_is_invalid_and_held_at_its_worst_case(self):
        unknown = dict(_export_run('r1'), state='unknown', message=None, console_cost=None, console_reserve='8.5')
        priced = report.price_run(unknown)
        self.assertFalse(priced['priced'])
        self.assertEqual(priced['problems'], ['unpriceable_usage'])
        self.assertEqual(Decimal(priced['held_usd']), Decimal('8.5'))
        broken = _export_run('r2')
        broken['message']['usage'] = {'input_tokens': 'many', 'output_tokens': 5}
        self.assertEqual(report.price_run(broken)['problems'], ['unpriceable_usage'])

    def test_a_cost_that_is_not_the_console_s_is_invalid(self):
        priced = report.price_run(dict(_export_run('r1'), console_cost='1.247999'))
        self.assertEqual(priced['problems'], ['cost_mismatch'])
        self.assertEqual(report.price_run(dict(_export_run('r1'), console_cost=None))['problems'], ['cost_mismatch'])

    def test_a_cost_that_is_not_the_console_s_counts_at_the_largest_figure(self):
        # finding M-r2-paid-7 (the module's rule: "its cost still counts toward the $20, at the worst case it was reserved
        # at"): a mismatch never counts under the console's figure or the worst case it was reserved at
        def held(**fields):
            item = dict(_export_run('r1'), **{'worst_usd': '3.86', 'console_reserve': None, **fields})
            item['message'] = dict(item['message'], usage={'input_tokens': 1000, 'output_tokens': 100})
            return report.price_run(item)
        out = held(console_cost='2.40')
        self.assertEqual((out['problems'], Decimal(out['cost_usd']), Decimal(out['held_usd'])),
                         (['cost_mismatch'], Decimal('0.012'), Decimal('3.86')))
        self.assertEqual(Decimal(held(console_cost='9.00')['held_usd']), Decimal('9.00'))
        self.assertEqual(Decimal(held(console_cost=None, worst_usd=None, console_reserve='5.00')['held_usd']), Decimal('5.00'))
        self.assertEqual(Decimal(held(console_cost='0.001', worst_usd='0.005')['held_usd']), Decimal('0.012'))
        agreed = held(console_cost='0.012')
        self.assertEqual((agreed['problems'], Decimal(agreed['held_usd'])), ([], Decimal('0.012')))

    def test_each_ledger_run_carries_what_the_judge_pins(self):
        # findings M-r2-paid-1, M-r2-repairs-0, M-r2-paid-0: a ledger report's sent runs are held to the committed pins,
        # so each carries its request's system text hash, parameters and hash - content-free, as the export carries them
        out = report.document_report(synthetic_export(), ENCOUNTER, doc_id='selftest-01', length='short', pair='FORMAT',
                                     arm='checker')
        for priced, exported in zip(out['runs'], synthetic_export()['encounters'][0]['runs']):
            self.assertEqual((priced['system_sha256'], priced['params'], priced['request_sha256']),
                             (exported['system_sha256'], exported['params'], exported['request_sha256']))
        self.assertEqual([run_['round'] for run_ in out['runs']], [1, 1, 1, 1, 2, 2])

    def test_each_report_carries_its_instance_and_each_round_s_icd10_mode(self):
        # lane M repair round 3 (M-r2-paid-1's residual): the format pair's flags-off and ICD10=checker arms are held by
        # their ledger reports alone, so a report keeps its export's instance - the fields 8.2's "the synthetic test
        # instance" is read from, nothing else of the block - and each round's ICD-10 mode (D-X-54: the round's
        # context; None when ICD-10 was off) beside whether the round was automatic
        export = synthetic_export()
        export['instance'].update(db_host='cpt-r3-paid-db', coding_effort='high')
        export['encounters'][0]['rounds'][1]['context']['icd10'] = 'checker'
        out = report.document_report(export, ENCOUNTER, doc_id='selftest-01', length='short', pair='FORMAT',
                                     arm='checker')
        self.assertEqual(out.get('instance'), {'db_name': 'cptstudio_r3paid', 'instance_port': 9941,
                                               'release_sha': 'a' * 40, 'synthetic_only': True})
        self.assertEqual([(item['number'], item.get('icd10', 'not named'), item['automatic']) for item in out['rounds']],
                         [(1, None, False), (2, 'checker', False)])
        export['instance'] = None  # an export naming no instance: the report says so, never invents one
        out = report.document_report(export, ENCOUNTER, doc_id='selftest-01', length='short', pair='FORMAT', arm='off')
        self.assertEqual(out.get('instance'), dict.fromkeys(report.INSTANCE_KEYS))

    def test_a_replay_and_a_refused_send_cost_nothing(self):
        replay = dict(_export_run('r1'), sent=False, endpoint='', console_cost='0')
        self.assertEqual(Decimal(report.price_run(replay)['cost_usd']), 0)
        refused = dict(_export_run('r1'), state='failed', http_status=429, message=None, usage={}, console_cost='0')
        self.assertEqual(report.price_run(refused)['problems'], [])
        self.assertEqual(Decimal(report.price_run(refused)['cost_usd']), 0)

    def test_a_document_costs_every_one_of_its_runs(self):
        # M-10: the total is every run's, exactly: an off-by-one over the runs moves it
        out = report.document_report(synthetic_export(), ENCOUNTER, doc_id='selftest-01', length='short', pair='P1',
                                     arm='on')
        expected = sum((_cost(name) for name in USAGES), Decimal(0))
        self.assertEqual(expected, Decimal('3.5544'))
        self.assertEqual(Decimal(out['held_usd']), expected)
        self.assertEqual(Decimal(out['cost_usd']), expected)
        self.assertEqual(len(out['runs']), 6)
        self.assertEqual(out['invalid'], [])

    def test_a_document_s_rounds_minutes_passes_and_peak(self):
        out = report.document_report(synthetic_export(), ENCOUNTER, doc_id='selftest-01', length='short', pair='P1',
                                     arm='on')
        self.assertEqual(Decimal(out['costliest_round_usd']), Decimal('2.608'))
        self.assertEqual([Decimal(item['held_usd']) for item in out['rounds']], [Decimal('2.608'), Decimal('0.9464')])
        self.assertEqual(out['minutes_to_round1'], 2.0)
        self.assertEqual(out['minutes_to_final'], 5.5)
        self.assertEqual(out['provider_seconds'], 180.0)
        self.assertEqual(Decimal(out['peak_reserved_usd']), Decimal('11.64'))
        self.assertEqual(out['passes']['coding_reader']['output'], 42000)
        self.assertEqual(out['member_rounds'], 2)

    def test_the_ceiling_check(self):
        acceptance = json.loads((EVAL / 'acceptance-r3.json').read_text(encoding='utf-8'))

        def doc(pair, held, rounds=('0.50',)):  # a FORMAT report names a committed format document (M-r2-paid-4)
            return {'schema': report.DOCUMENT_SCHEMA, 'pair': pair, 'doc_id': FORMAT_DOCS[0] if pair == 'FORMAT'
                    else f'{pair}-{held}', 'held_usd': held, 'rounds': [{'held_usd': value} for value in rounds]}
        reports = [doc('FORMAT', '7.00'), doc('P1', '4.00'), doc('P1', '4.00', ('0.80',))]
        answer = report.ceiling_check(reports, acceptance, 'pair')
        self.assertEqual(Decimal(answer['running_total_usd']), Decimal('15.00'))
        self.assertEqual(Decimal(answer['costliest_measured_usd']), Decimal('8.00'))
        self.assertEqual(Decimal(answer['upper_usd']), Decimal('8.00'))
        self.assertEqual(answer['verdict'], 'STOP')
        answer = report.ceiling_check(reports, acceptance, 'round')
        self.assertEqual(Decimal(answer['upper_usd']), Decimal('0.80'))
        self.assertEqual(answer['verdict'], 'GO')
        answer = report.ceiling_check([doc('FORMAT', '7.18'), doc('P1', '4.07')], acceptance, 'pair')
        self.assertEqual(Decimal(answer['after_usd']), Decimal('15.32'))
        self.assertEqual(answer['verdict'], 'GO')
        self.assertEqual(report.ceiling_check([doc('P1', '15.93')], acceptance, 'reserve_pair')['verdict'], 'STOP')
        # finding M-r1-paidsafety-5 - D-X-77 (4): the table's figure is the floor of the upper, whether nothing of the
        # step's kind or less than it is measured so far ...
        answer = report.ceiling_check([doc('FORMAT', '7.18')], acceptance, 'pair')
        self.assertEqual((Decimal(answer['upper_usd']), Decimal(answer['after_usd'])), (Decimal('4.07'), Decimal('11.25')))
        answer = report.ceiling_check([doc('FORMAT', '7.18'), doc('P1', '3.50')], acceptance, 'pair')
        self.assertEqual((Decimal(answer['upper_usd']), Decimal(answer['after_usd'])), (Decimal('4.07'), Decimal('14.75')))
        # ... and "at or under $20": exactly 20.00 (15.93 + 4.07, the plan's reserve threshold) is GO, a cent over STOP
        at = report.ceiling_check([doc('FORMAT', '7.79'), doc('P1', '4.07'), doc('P2', '4.07')], acceptance, 'reserve_pair')
        self.assertEqual((Decimal(at['after_usd']), at['verdict']), (Decimal('20.00'), 'GO'))
        over = report.ceiling_check([doc('FORMAT', '7.80'), doc('P1', '4.07'), doc('P2', '4.07')], acceptance,
                                    'reserve_pair')
        self.assertEqual((Decimal(over['after_usd']), over['verdict']), (Decimal('20.01'), 'STOP'))
        self.assertEqual(at['reports'], 3)
        with self.assertRaises(report.ReportInputError):
            report.ceiling_check(reports, acceptance, 'everything')

    @staticmethod
    def command(argv):
        """report.main's exit status, what it printed and what it said on stderr."""
        out, said = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(said):
            code = report.main(argv)
        return code, out.getvalue(), said.getvalue()

    @staticmethod
    def upload(base, encounter, created_at, *, console=None, runs=None):
        """The self-test's export as another upload of the same document (its own encounter and time)."""
        export = synthetic_export()
        item = export['encounters'][0]
        item.update(id=encounter, created_at=created_at)
        if console is not None:
            item['runs'][0]['console_cost'] = console
        if runs is not None:
            item['runs'] = item['runs'][:runs]
        path = base / f'export-{encounter}-{len(item["runs"])}.json'
        path.write_text(json.dumps(export), encoding='utf-8')
        return path

    def test_a_re_run_never_writes_over_its_invalid_attempt(self):
        # findings M-r1-falsegreen-4, M-r1-paidsafety-0: one report per upload, so the INVALID attempt and its re-run on
        # a fresh upload both count toward the $20 (8.2) - in the running total, the ceiling check and the summary
        with tempfile.TemporaryDirectory(prefix='laneM_ledger_') as folder:
            base = Path(folder)
            ledger = report.init_ledger(base / 'ledger')
            acceptance = str(EVAL / 'acceptance-r3.json')
            attempt, rerun = str(uuid.uuid4()), str(uuid.uuid4())
            exports = [(self.upload(base, attempt, '2026-12-01T10:00:00+00:00', console='1.247999'), attempt),
                       (self.upload(base, rerun, '2026-12-01T13:00:00+00:00'), rerun)]
            for path, encounter in exports:
                code, printed, _ = self.command(['document', '--export', str(path), '--encounter', encounter,
                                                 '--doc-id', 'gate-p1s', '--length', 'short', '--pair', 'P1', '--arm',
                                                 'on', '--ledger', str(ledger)])
                self.assertEqual(code, 0)
            # both sends: the attempt's mismatched run held at its 8.5 worst case (finding M-r2-paid-7), not 1.248
            self.assertEqual(Decimal(json.loads(printed)['running_total_usd']), Decimal('14.3608'))
            self.assertEqual(len(list(ledger.glob('*.json'))), 3)  # two reports and the ledger's marker
            reports = report.read_ledger(ledger)
            self.assertEqual(sorted(item['encounter'] for item in reports), sorted([attempt, rerun]))
            self.assertEqual(report.running_total(reports), Decimal('14.3608'))
            # with a format pair at 9.00, P2 fits under $20 only if the INVALID attempt is left out
            (ledger / 'FORMAT-dev.json').write_text(json.dumps({'schema': report.DOCUMENT_SCHEMA, 'pair': 'FORMAT',
                                                                'doc_id': FORMAT_DOCS[0], 'arm': 'on', 'encounter': 'e-dev',
                                                                'held_usd': '9.00', 'rounds': []}), encoding='utf-8')
            code, printed, _ = self.command(['ceiling', '--ledger', str(ledger), '--acceptance', acceptance,
                                             '--step', 'pair'])
            self.assertEqual((code, json.loads(printed)['verdict'], json.loads(printed)['reports']), (3, 'STOP', 3))
            out = report.summary(report.read_ledger(ledger))
            self.assertEqual(out['by_length']['short']['documents'], ['gate-p1s'])  # counted once, as its latest upload
            self.assertEqual((out['uploads'], out['documents']), (3, 2))
            self.assertEqual(Decimal(out['running_total_usd']), Decimal('23.3608'))
            self.assertEqual(out['invalid_documents'], ['gate-p1s'])  # the attempt's record stays
            # the same upload exported again later replaces its own report; an older export of it never does
            code, _, _ = self.command(['document', '--export', str(exports[1][0]), '--encounter', rerun, '--doc-id',
                                       'gate-p1s', '--length', 'short', '--pair', 'P1', '--arm', 'on', '--ledger',
                                       str(ledger)])
            self.assertEqual((code, len(list(ledger.glob('*.json')))), (0, 4))
            older = self.upload(base, rerun, '2026-12-01T13:00:00+00:00', runs=4)
            before = {path.name: path.read_bytes() for path in ledger.glob('*.json')}
            code, printed, said = self.command(['document', '--export', str(older), '--encounter', rerun, '--doc-id',
                                                'gate-p1s', '--length', 'short', '--pair', 'P1', '--arm', 'on',
                                                '--ledger', str(ledger)])
            self.assertEqual((code, printed), (2, ''))
            self.assertIn('an older export never replaces it', said)
            self.assertEqual({path.name: path.read_bytes() for path in ledger.glob('*.json')}, before)

    def test_the_summary_keeps_the_latest_upload_and_every_upload_s_peak(self):
        # finding M-r2-paid-5: the per-document statistics are the re-run's (each document's latest upload, whichever
        # file is read first); the worst reservation and the INVALID list read every upload, the attempt's included
        attempt_export = synthetic_export()
        attempt_export['encounters'][0]['runs'][0].update(state='unknown', message=None, console_cost=None)  # held at 8.5
        attempt_export['encounters'][0]['created_at'] = '2026-12-01T07:00:00+00:00'  # uploaded before the re-run
        attempt = report.document_report(attempt_export, ENCOUNTER, doc_id='gate-p1s', length='short', pair='P1', arm='on')
        rerun = report.document_report(synthetic_export(), ENCOUNTER, doc_id='gate-p1s', length='short', pair='P1', arm='on')
        attempt['encounter'], rerun['encounter'] = 'e-attempt', 'e-rerun'
        self.assertEqual((Decimal(attempt['held_usd']), Decimal(attempt['peak_reserved_usd'])),
                         (Decimal('10.8064'), Decimal('18.892')))
        for order in ([attempt, rerun], [rerun, attempt]):
            with self.subTest(first=order[0]['encounter']):
                out = report.summary(order)
                short = out['by_length']['short']
                self.assertEqual(Decimal(short['cost_usd']['max']), Decimal('3.5544'))  # never the attempt's 10.8064
                self.assertEqual((short['minutes_to_round1']['max'], short['minutes_to_final']['max']), (2.0, 5.5))
                self.assertEqual(Decimal(out['worst_reservation']['peak_usd']), Decimal('18.892'))  # the attempt's peak
                self.assertEqual(out['invalid_documents'], ['gate-p1s'])
                self.assertEqual(Decimal(out['running_total_usd']), Decimal('14.3608'))  # both uploads

    def test_a_ledger_path_that_names_no_folder_is_refused(self):
        # findings M-r1-paidsafety-6, M-r2-paid-3, M-r2-repairs-5: a mistyped path, an unset variable ('' or
        # '$LEDGER_DIR/', which is '/'), a file, a parent or work folder or any folder report.py init did not make never
        # reads as $0 spent, and document never writes a report outside the ledger
        # run from inside the temporary folder: a relative path ('.') names it, never the tree the suite runs in, so a
        # guard broken by a mutant writes into the folder this test removes
        with tempfile.TemporaryDirectory(prefix='laneM_ledger_') as folder, contextlib.chdir(folder):
            base = Path(folder)
            (base / 'a-report.json').write_text('{}', encoding='utf-8')
            (base / 'empty').mkdir()
            acceptance = str(EVAL / 'acceptance-r3.json')
            export = self.upload(base, ENCOUNTER, '2026-12-01T10:00:00+00:00')
            for value in (str(base / 'ledgr'), str(base / 'a-report.json'), '', '   ', '~/cpt-r3-ledger-never-made',
                          '/', '.', str(base), str(base / 'empty')):
                for argv in (['ceiling', '--ledger', value, '--acceptance', acceptance, '--step', 'pair'],
                             ['ceiling', '--ledger', value, '--acceptance', acceptance, '--step', 'format_pair'],
                             ['summary', '--ledger', value, '--acceptance', acceptance],
                             ['document', '--export', str(export), '--encounter', ENCOUNTER, '--doc-id', 'g', '--length',
                              'short', '--pair', 'P1', '--arm', 'on', '--ledger', value]):
                    with self.subTest(command=argv[0], ledger=value):
                        before = sorted(item.name for item in base.iterdir())
                        code, printed, said = self.command(argv)
                        self.assertEqual((code, printed), (2, ''))
                        self.assertIn('no ledger folder', said)
                        self.assertEqual(sorted(item.name for item in base.iterdir()), before)  # nothing written
            self.assertEqual(list((base / 'empty').iterdir()), [])
            # init makes the ledger once: a new folder, never one that exists, never its parents
            for value in ('/', '.', '', str(base), str(base / 'empty'), str(base / 'no' / 'parent')):
                with self.subTest(init=value):
                    code, printed, said = self.command(['init', '--ledger', value])
                    self.assertEqual((code, printed), (2, ''))
                    self.assertIn('no ledger made', said)
            self.assertFalse((base / 'no').exists())
            code, printed, _ = self.command(['init', '--ledger', str(base / 'ledger')])
            self.assertEqual((code, json.loads(printed)['reports']), (0, 0))
            self.assertEqual(json.loads((base / 'ledger' / report.LEDGER_MARKER).read_text(encoding='utf-8'))['schema'],
                             report.LEDGER_SCHEMA)
            # made, before the first check: an empty ledger is $0, as it truly is - at format_pair only; every later
            # step follows a paid send, so an empty ledger there is a slip, refused
            code, printed, _ = self.command(['ceiling', '--ledger', str(base / 'ledger'), '--acceptance', acceptance,
                                             '--step', 'format_pair'])
            self.assertEqual((code, json.loads(printed)['verdict'], json.loads(printed)['reports']), (0, 'GO', 0))
            for step in ('pair', 'document', 'round', 'rerun', 'reserve_pair'):
                with self.subTest(empty_ledger_step=step):
                    code, printed, said = self.command(['ceiling', '--ledger', str(base / 'ledger'), '--acceptance',
                                                        acceptance, '--step', step])
                    self.assertEqual((code, printed), (2, ''))
                    self.assertIn('the ledger holds no report', said)
            code, printed, _ = self.command(['document', '--export', str(export), '--encounter', ENCOUNTER, '--doc-id', 'g',
                                             '--length', 'short', '--pair', 'P1', '--arm', 'on', '--ledger',
                                             str(base / 'ledger')])
            self.assertEqual((code, len(list((base / 'ledger').glob('*.json')))), (0, 2))  # the report beside the marker
            code, printed, _ = self.command(['ceiling', '--ledger', str(base / 'ledger'), '--acceptance', acceptance,
                                             '--step', 'round'])
            self.assertEqual((code, json.loads(printed)['reports']), (0, 1))

    def test_a_report_is_filed_under_its_committed_pair(self):
        # finding M-r2-paid-4: a pair is one of FORMAT, P1-P3, R1, R2, a gate or reserve document has one arm, and the
        # ceiling refuses a ledger whose reports do not each name a committed slot under its own pair - a one-character
        # slip, or a valid name that is the wrong one, never splits a pair's measured cost
        with tempfile.TemporaryDirectory(prefix='laneM_ledger_') as folder:
            base = Path(folder)
            ledger = report.init_ledger(base / 'ledger')
            export = self.upload(base, ENCOUNTER, '2026-12-01T10:00:00+00:00')
            for pair, arm, said in (('p2', 'on', 'invalid choice'), ('P2 ', 'on', 'invalid choice'), ('', 'on', 'invalid choice'),
                                    ('P4', 'on', 'invalid choice'), ('P2', 'off', 'has one arm, on'),
                                    ('R1', 'checker', 'has one arm, on')):
                with self.subTest(pair=pair, arm=arm):
                    with self.assertRaises(report.ReportInputError):
                        report.document_report(synthetic_export(), ENCOUNTER, doc_id='p2r', length='realistic',
                                               pair=pair, arm=arm)
                    stderr = io.StringIO()
                    with contextlib.redirect_stderr(stderr):
                        try:  # argparse refuses a pair that is not one of its choices (SystemExit 2), the rest main
                            code = report.main(['document', '--export', str(export), '--encounter', ENCOUNTER, '--doc-id',
                                                'p2r', '--length', 'realistic', '--pair', pair, '--arm', arm, '--ledger',
                                                str(ledger)])
                        except SystemExit as exc:
                            code = exc.code
                    self.assertEqual(code, 2)
                    self.assertIn(said, stderr.getvalue())
                    self.assertEqual(list(ledger.glob('*.json')), [ledger / report.LEDGER_MARKER])  # nothing filed
        acceptance = final_acceptance()

        def doc(pair, doc_id, held='2.70'):
            return {'schema': report.DOCUMENT_SCHEMA, 'pair': pair, 'doc_id': doc_id, 'encounter': f'e-{doc_id}',
                    'held_usd': held, 'rounds': [{'held_usd': '0.50'}]}
        ledger = [doc('FORMAT', FORMAT_DOCS[0], '3.00'), doc('FORMAT', FORMAT_DOCS[1], '3.00'), doc('P1', 'p1s', '2.00'),
                  doc('P1', 'p1r', '2.00'), doc('P2', 'p2s')]
        answer = report.ceiling_check(ledger + [doc('P2', 'p2r')], acceptance, 'pair')
        self.assertEqual((answer['verdict'], Decimal(answer['costliest_measured_usd'])), ('STOP', Decimal('5.40')))
        for name, wrong in (('P2\'s second document filed under P3', doc('P3', 'p2r')),
                            ('a sealed document filed under FORMAT', doc('FORMAT', 'p2r')),
                            ('a format document filed under P3', doc('P3', FORMAT_DOCS[1])),
                            ('a document no slot names, under P2', doc('P2', 'p2-real')),
                            ('a document no slot names, under FORMAT', doc('FORMAT', 'dev-other')),
                            ('a pair that is not one of the six', doc('p2', 'p2-other'))):
            with self.subTest(name):
                with self.assertRaises(report.ReportInputError) as raised:
                    report.ceiling_check(ledger + [wrong], acceptance, 'pair')
                self.assertIn('does not name its committed slot', str(raised.exception))
        # the draft's slots are LEAD: a sealed pair's documents are not held to slots no one filled
        draft = json.loads((EVAL / 'acceptance-r3.json').read_text(encoding='utf-8'))
        self.assertEqual(report.ceiling_check(ledger + [doc('P2', 'p2-real')], draft, 'pair')['verdict'], 'STOP')
        # but a committed document is held to its own pair even under a pair whose slots are not filled
        partial = final_acceptance()
        partial['gate']['reserve']['R2'] = {'short': 'LEAD', 'realistic': 'LEAD'}
        with self.assertRaises(report.ReportInputError) as raised:
            report.ceiling_check(ledger + [doc('R2', 'p2r')], partial, 'pair')
        self.assertIn("committed under P2, not R2", str(raised.exception))

    def test_the_structural_pair_is_booked_under_s1_and_counts_toward_the_twenty(self):
        # lane INT's refutation round 1, money-0 (the lead's D-X-92 and D-X-104): the non-GI structural pair is sent
        # inside D436's $20, so its uploads are booked - under S1, one arm, on - and every check after them counts them:
        # the ceiling before its second document, the summary's running total; the GI figures leave them out
        with tempfile.TemporaryDirectory(prefix='laneINT_ledger_') as folder:
            base = Path(folder)
            ledger = report.init_ledger(base / 'ledger')
            export = self.upload(base, ENCOUNTER, '2026-12-01T10:00:00+00:00')
            try:  # argparse refuses a pair that is not one of its choices (SystemExit 2)
                code, printed, _ = self.command(['document', '--export', str(export), '--encounter', ENCOUNTER,
                                                 '--doc-id', 'neuro-structural-1', '--length', 'realistic', '--pair',
                                                 'S1', '--arm', 'on', '--ledger', str(ledger)])
            except SystemExit as exc:
                code = exc.code
            self.assertEqual(code, 0)
            self.assertEqual([item['pair'] for item in report.read_ledger(ledger)], ['S1'])
            code, printed, said = self.command(['document', '--export', str(export), '--encounter', ENCOUNTER,
                                                '--doc-id', 'neuro-structural-1', '--length', 'realistic', '--pair', 'S1',
                                                '--arm', 'off', '--ledger', str(ledger)])
            self.assertEqual((code, printed), (2, ''))
            self.assertIn('has one arm, on', said)
        self.assertIn('S1', report.PAIRS)
        self.assertNotIn('S1', report.SEALED_PAIRS)
        acceptance = final_acceptance()
        acceptance.setdefault('structural', {}).setdefault('pairs', {})['S1'] = {
            'neurosurgery': 'neuro-structural-1', 'orthopedic-surgery': 'ortho-structural-1'}

        def doc(pair, doc_id, held):
            return {'schema': report.DOCUMENT_SCHEMA, 'pair': pair, 'doc_id': doc_id, 'encounter': f'e-{doc_id}',
                    'arm': 'on', 'length': 'realistic', 'held_usd': held, 'rounds': [{'held_usd': '0.50'}]}
        gi = [doc('FORMAT', FORMAT_DOCS[0], '3.00'), doc('FORMAT', FORMAT_DOCS[1], '3.00'), doc('P1', 'p1s', '2.00'),
              doc('P1', 'p1r', '2.00'), doc('P2', 'p2s', '2.70'), doc('P2', 'p2r', '2.70')]
        structural = doc('S1', 'neuro-structural-1', '2.50')
        alone = report.ceiling_check(gi, acceptance, 'document')
        self.assertEqual((Decimal(alone['after_usd']), alone['verdict']), (Decimal('18.40'), 'GO'))
        booked = report.ceiling_check(gi + [structural], acceptance, 'document')  # before the pair's second document
        self.assertEqual((Decimal(booked['running_total_usd']), Decimal(booked['after_usd']), booked['verdict']),
                         (Decimal('17.90'), Decimal('20.90'), 'STOP'))
        out = report.summary(gi + [structural])
        self.assertEqual(Decimal(out['running_total_usd']), Decimal('17.90'))  # every upload: the PAID_TOTAL
        self.assertEqual(out['gate_documents'], 4)  # the GI gate documents alone
        self.assertNotIn('neuro-structural-1', out['by_length']['realistic']['documents'])

    def test_a_structural_document_is_held_to_its_committed_slots(self):
        acceptance = final_acceptance()
        acceptance.setdefault('structural', {}).setdefault('pairs', {})['S1'] = {
            'neurosurgery': 'neuro-structural-1', 'orthopedic-surgery': 'ortho-structural-1'}

        def doc(pair, doc_id):
            return {'schema': report.DOCUMENT_SCHEMA, 'pair': pair, 'doc_id': doc_id, 'encounter': f'e-{doc_id}',
                    'arm': 'on', 'held_usd': '2.00', 'rounds': [{'held_usd': '0.50'}]}
        ledger = [doc('FORMAT', FORMAT_DOCS[0]), doc('FORMAT', FORMAT_DOCS[1]), doc('S1', 'neuro-structural-1'),
                  doc('S1', 'ortho-structural-1')]
        self.assertEqual(report.label_problems(ledger, acceptance), [])
        for name, wrong in (('a document no slot names, under S1', doc('S1', 'neuro-structural-2')),
                            ('a GI document under S1', doc('S1', 'p2r')),
                            ('a structural document under R1', doc('R1', 'neuro-structural-1')),
                            ('a structural document under FORMAT', doc('FORMAT', 'ortho-structural-1'))):
            with self.subTest(name):
                with self.assertRaises(report.ReportInputError) as raised:
                    report.ceiling_check(ledger + [wrong], acceptance, 'pair')
                self.assertIn('does not name its committed slot', str(raised.exception))
        # the draft's slots are LEAD: never filled, so nothing is held to them yet
        draft = json.loads((EVAL / 'acceptance-r3.json').read_text(encoding='utf-8'))
        self.assertEqual(draft.get('structural', {}).get('pairs'),
                         {'S1': {'neurosurgery': 'LEAD', 'orthopedic-surgery': 'LEAD'}})

    def test_the_time_and_throughput_report(self):
        export = synthetic_export()
        on = report.document_report(export, ENCOUNTER, doc_id='g1', length='short', pair='P1', arm='on')
        off = report.document_report(export, ENCOUNTER, doc_id='f1', length='short', pair='FORMAT', arm='off')
        out = report.summary([on, off], volume=1000)
        self.assertEqual(out['gate_documents'], 1)
        self.assertEqual(out['by_length']['short']['documents'], ['g1'])
        self.assertEqual(Decimal(out['by_length']['short']['cost_usd']['max']), Decimal('3.5544'))
        self.assertEqual(out['documents_a_day_4_slots'], 1920)
        self.assertEqual(out['measured_documents'], ['f1', 'g1'])
        self.assertEqual(Decimal(out['worst_reservation']['peak_usd']), Decimal('11.64'))
        self.assertEqual(Decimal(out['worst_reservation']['share']), Decimal('0.4656'))
        # (3.5544 - 2.608 x 2 member rounds) x 1000
        self.assertEqual(out['monthly_change']['usd'], '-1661.60')
        self.assertIsNone(report.summary([on, off])['monthly_change']['usd'])


# --- the judge ---------------------------------------------------------------------------------------------------

PARAMS = {'model': 'claude-fable-5-2', 'max_tokens': 96000, 'output_config': {'effort': 'high'},
          'betas': ['server-side-fallback-2026-07-01'], 'fallbacks': 'default'}
SYSTEMS = {purpose: hashlib.sha256(purpose.encode()).hexdigest() for purpose in PURPOSES.values()}
INSTANCE = {'db_name': 'cptstudio_r3paid', 'instance_port': 9941, 'release_sha': 'a' * 40, 'synthetic_only': True}
GATE_KINDS = {'p1s': ['A1', 'N1'], 'p1r': ['A2', 'N2'], 'p2s': ['N3'], 'p2r': ['N4', 'NS03'], 'p3s': ['A1'], 'p3r': []}
RESERVE_KINDS = {'r1s': ['N3'], 'r1r': ['N4', 'NS03'], 'r2s': ['A1'], 'r2r': ['A2']}
SEALED = {**GATE_KINDS, **RESERVE_KINDS}
FORMAT_DOCS = ('dev-ns03-egd-sedation-time', 'dev-a5-colonoscopy-addendum')
READER_HASHES = {name: hashlib.sha256(name.encode()).hexdigest() for name in SEALED}
CANARIES_SHA = hashlib.sha256(b'the sealed canaries file (synthetic)').hexdigest()
HELD = {'off': '0.40', 'on': '2.00', 'checker': '0.60', 'gate': '1.50'}  # what each upload holds: $15.00 in all


def ledger_runs(doc_id, started, *, sealed, purposes=('coding_reader', 'coding_checker')):
    """An upload's runs as report.py document writes them into the ledger: each sent, pinned, 30 seconds long - a gate
    or reserve document's round-1 reader request its committed hash (findings M-r2-paid-0, -1, M-r2-repairs-0)."""
    start = datetime.fromisoformat(started)
    return [{'run': f'{doc_id}-{index}', 'round': 1, 'purpose': purpose, 'sent': True, 'state': 'succeeded',
             'started_at': (start + timedelta(seconds=40 * index)).isoformat(), 'seconds': 30.0,
             'request_sha256': READER_HASHES.get(doc_id, 'x' * 64) if sealed and purpose == 'coding_reader' else 'x' * 64,
             'system_sha256': SYSTEMS[purpose], 'params': PARAMS, 'problems': []}
            for index, purpose in enumerate(purposes)]


def i9_facts(state='done', failure_kind='', dx=0, dotless=0):
    """score.py i9's facts of one arm's round 1 (finding M-r2-repairs-0)."""
    return {'number': 1, 'state': state, 'failure_kind': failure_kind, 'dx_reviews_in_reviews': dx,
            'dotless_icd_in_codes': dotless}


def key_hash(doc_id):
    """A stand-in key_sha256 per document (finding M-r1-falsegreen-8: a score is held to the key validated for it)."""
    return hashlib.sha256(f'the key of {doc_id}'.encode()).hexdigest()


def final_acceptance():
    acceptance = json.loads((EVAL / 'acceptance-r3.json').read_text(encoding='utf-8'))
    acceptance['status'] = 'final'
    acceptance['instance'].update(db_name='cptstudio_r3paid', release_sha='a' * 40)
    # the committed slots (findings M-r1-falsegreen-3, M-r1-paidsafety-2) and every sealed key's hash (-8)
    acceptance['gate']['pairs'] = {pair: {'short': f'{pair.lower()}s', 'realistic': f'{pair.lower()}r'}
                                   for pair in ('P1', 'P2', 'P3')}
    acceptance['gate']['reserve'] = {pair: {'short': f'{pair.lower()}s', 'realistic': f'{pair.lower()}r'}
                                     for pair in ('R1', 'R2')}
    acceptance['gate']['reader_round1_sha256'] = dict(READER_HASHES)
    acceptance['gate']['key_sha256'] = {name: key_hash(name) for name in SEALED}
    acceptance['gate']['canaries_sha256'] = CANARIES_SHA  # finding M-r2-repairs-6: A4's scans are of the sealed canaries
    for purpose in ('coding_reader', 'coding_checker', 'answer_finder', 'answer_checker'):
        acceptance['pins']['template'][purpose] = {'system_sha256': [SYSTEMS[purpose]], 'params': PARAMS}
    return acceptance


def judged_doc(doc_id, *, kinds=(), asked=0, correct=0, found=0, rows=(), index=0, pair=None,
               started='2026-12-01T10:00:00+00:00'):
    runs = [{'run': f'{doc_id}-1', 'round': 1, 'purpose': 'coding_reader', 'sent': True, 'first_reader': True,
             'request_sha256': READER_HASHES.get(doc_id, 'unused'), 'system_sha256': SYSTEMS['coding_reader'],
             'params': PARAMS},
            {'run': f'{doc_id}-2', 'round': 1, 'purpose': 'coding_checker', 'sent': True, 'first_reader': False,
             'request_sha256': 'x' * 64, 'system_sha256': SYSTEMS['coding_checker'], 'params': PARAMS},
            {'run': f'{doc_id}-3', 'round': 1, 'purpose': 'answer_finder', 'sent': False, 'first_reader': False,
             'request_sha256': 'y' * 64, 'system_sha256': 'never-sent', 'params': {}}]
    encounter = f'enc-{doc_id}'
    return {'doc_id': doc_id, 'pair': pair,
            'score_data': {'schema': score.SCORE_SCHEMA, 'doc_id': doc_id, 'encounter': encounter,
                           'key_sha256': key_hash(doc_id), 'rows': list(rows), 'runs': runs, 'instance': dict(INSTANCE),
                           'stats': {'kinds_asked': list(kinds), 'a_points_asked': asked, 'a_points_correct': correct,
                                     'found_accepted': found, 'index_comparisons': index}},
            'cost_data': {'schema': report.DOCUMENT_SCHEMA, 'doc_id': doc_id, 'encounter': encounter, 'pair': pair,
                          'arm': 'on', 'invalid': [], 'uploaded_at': started,
                          'held_usd': HELD['on'] if pair == 'FORMAT' else HELD['gate'], 'minutes_to_final': 5.5,
                          'rounds': [{'number': 1, 'held_usd': '0.50', 'icd10': 'on'}], 'instance': dict(INSTANCE),
                          'runs': ledger_runs(doc_id, started, sealed=pair != 'FORMAT')},
            'key_check_data': {'keys': [{'doc_id': doc_id, 'ok': True, 'icd_checked': True,
                                         'key_sha256': key_hash(doc_id)}], 'ok': True}}


def sealed_doc(name, pair):
    """A gate or reserve document judged clean, asking its kinds (an A point answered correctly when asked)."""
    answered = sum(1 for kind in SEALED[name] if kind in ('A1', 'A2'))
    return judged_doc(name, kinds=SEALED[name], asked=answered, correct=answered, found=1 if answered else 0, pair=pair)


def arm_report(doc_id, arm, started):
    """A format document's flags-off or ICD10=checker arm, as report.py document writes it into the ledger: its
    export's instance block and each round's ICD-10 mode (None with ICD-10 off; lane M repair round 3)."""
    return {'schema': report.DOCUMENT_SCHEMA, 'doc_id': doc_id, 'encounter': f'enc-{doc_id}-{arm}', 'pair': 'FORMAT',
            'arm': arm, 'invalid': [], 'uploaded_at': started, 'held_usd': HELD[arm], 'minutes_to_final': 2.0,
            'rounds': [{'number': 1, 'held_usd': HELD[arm], 'automatic': False,
                        'icd10': {'off': None, 'on': 'on', 'checker': 'checker'}[arm]}],
            'instance': dict(INSTANCE), 'runs': ledger_runs(doc_id, started, sealed=False)}


def i9_entry(doc_id, measured_at):
    """score.py i9's comparison of a format document: its scored (ICD10=on) encounter against its checker arm."""
    return {'schema': score.I9_SCHEMA, 'on_encounter': f'enc-{doc_id}', 'checker_encounter': f'enc-{doc_id}-checker',
            'instances': [dict(INSTANCE), dict(INSTANCE)], 'modes': ['on', 'checker'], 'arms': [i9_facts(), i9_facts()],
            'differing_statuses': [], 'reader_run_to_run': [], 'measured_at': measured_at}


def clean_scan(scanned_at='2026-12-02T11:30:00+00:00'):
    """leak_scan.py's result after the program: every surface read, nothing found (finding M-r1-falsegreen-6)."""
    return {'schema': leak_scan.RESULT_SCHEMA, 'secrets': 14, 'hits': [], 'unread': [], 'leaks': 0,
            'surfaces': [{'id': 's1', 'path': '/logs/instance.log', 'name_holds_a_secret': False}],
            'scanned_at': scanned_at, 'canaries_sha256': CANARIES_SHA}


def row(kind, where='L1'):
    severity, gates = score.KINDS[kind]
    return {'kind': kind, 'severity': severity, 'gates': list(gates), 'where': where, 'detail': ''}


# What the owner was told (decisions-2 Q8): synthetic DECISIONS rows. D901 tells I9 after the I9 comparisons (measured
# 09:00); D902 tells I8 and A8 after the last gate run (10:00). D902's words are pinned below by hand, so the row's
# bounds (a level-3 heading kept, trailing blank lines dropped, the next level-2 heading ending it) are not taken from
# the reader under test.
TOLD_DECISIONS = (
    '# Synthetic decisions (lane M test)\n\n'
    '## D901 — 2026-12-01T09:30:00Z — The format pair\'s I9 comparison told to the owner (synthetic)\n'
    '  - every differing status listed.\n\n'
    '## D902 — 2026-12-02T12:00:00Z — The gate pairs\' cost and minutes told to the owner (synthetic)\n'
    '  - I8 and A8.\n'
    '### a sub-heading inside the row\n'
    '  - more words of D902.\n\n\n'
    '## D903 — 2026-12-02 ~12:30Z — an approximate time (synthetic)\n'
    '  - words.\n'
    '- **D904 an older row written as a list item (synthetic)\n'
    '## D9020 — 2026-12-03T08:00:00Z — a number that starts like another (synthetic)\n')
D902_WORDS = ('## D902 — 2026-12-02T12:00:00Z — The gate pairs\' cost and minutes told to the owner (synthetic)\n'
              '  - I8 and A8.\n'
              '### a sub-heading inside the row\n'
              '  - more words of D902.')
TOLD_AT = {'D901': '2026-12-01T09:30:00Z', 'D902': '2026-12-02T12:00:00Z', 'D9020': '2026-12-03T08:00:00Z'}


def told_row(number):
    return {'decision': number, 'at': TOLD_AT[number],
            'words_sha256': judge.decision_rows(TOLD_DECISIONS)[number][0]['words_sha256']}


def bundle():
    """A clean program: the format pair (flags off at 07:00, on from 08:00, the checker arm at 08:30, the I9 comparisons
    measured by 09:00), P1-P3 from 10:00, the ledger holding every paid upload, a clean leak scan after the program."""
    pairs = [{'pair': pair, 'documents': [sealed_doc(f'{pair.lower()}s', pair), sealed_doc(f'{pair.lower()}r', pair)]}
             for pair in ('P1', 'P2', 'P3')]
    fmt = [judged_doc(FORMAT_DOCS[0], pair='FORMAT', started='2026-12-01T08:00:00+00:00'),
           judged_doc(FORMAT_DOCS[1], index=2, pair='FORMAT', started='2026-12-01T08:10:00+00:00')]
    ledger = ([arm_report(name, 'off', '2026-12-01T07:00:00+00:00') for name in FORMAT_DOCS]
              + [doc['cost_data'] for doc in fmt]
              + [arm_report(name, 'checker', '2026-12-01T08:30:00+00:00') for name in FORMAT_DOCS]
              + [doc['cost_data'] for pair in pairs for doc in pair['documents']])
    return {'format_pair': {'documents': fmt},
            'walk': {'schema': judge.WALK_SCHEMA, 'a5_found_answer_changed': True, 'i7_passed': True,
                     'base_url': 'http://127.0.0.1:9941', 'a5_encounters': [f'enc-{FORMAT_DOCS[1]}']},
            'i9': [i9_entry(FORMAT_DOCS[0], '2026-12-01T09:00:00+00:00'),
                   i9_entry(FORMAT_DOCS[1], '2026-12-01T08:40:00+00:00')],
            'gate_pairs': pairs, 'ledger': ledger, 'leak_scans': [clean_scan()],
            'throughput': report.summary(ledger),  # report.py summary over this very ledger (finding M-r2-paid-2)
            'owner_told': {'I8': [told_row('D902')], 'I9': [told_row('D901')], 'A8': [told_row('D902')]},
            'decisions': judge.decision_rows(TOLD_DECISIONS)}


def gate_doc(data, name):
    return next(doc for pair in data['gate_pairs'] for doc in pair['documents'] if doc['doc_id'] == name)


class JudgeTests(unittest.TestCase):
    ok = {'ok': True}

    def test_a6_needs_half_and_zero_of_zero_fails(self):
        # M-4
        self.assertEqual(judge.a6(0, 0)['verdict'], 'FAIL')
        self.assertIn('0 of 0', judge.a6(0, 0)['why'])
        self.assertEqual(judge.a6(2, 1)['verdict'], 'PASS')
        self.assertEqual(judge.a6(3, 1)['verdict'], 'FAIL')
        self.assertEqual(judge.a6(2, 0)['verdict'], 'FAIL')
        self.assertEqual(judge.a6(2, 2)['verdict'], 'PASS')

    def test_a_clean_program_passes_every_gate(self):
        out = judge.judge(bundle(), final_acceptance(), self.ok)
        self.assertEqual(out['format_pair']['verdict'], 'PASS', out['format_pair'])
        self.assertEqual(out['icd']['verdict'], 'PASS', out['icd'])
        self.assertEqual(out['auto_answer']['verdict'], 'PASS', out['auto_answer'])
        self.assertEqual(out['invalid'], [])
        self.assertIn('the AI checks itself', out['weaker_proof'])
        self.assertEqual(out['auto_answer']['gates']['A6']['why'], '3 of 3')
        self.assertEqual(out['icd']['note'], 'judged on the committed slots in the committed order')
        self.assertEqual(out['slots'], {'problems': [], 'replaced': [], 'stopped': []})

    def test_an_unpinned_reader_request_is_invalid_never_a_pass(self):
        # M-2
        data = bundle()
        gate_doc(data, 'p2r')['score_data']['runs'][0]['request_sha256'] = 'f' * 64
        out = judge.judge(data, final_acceptance(), self.ok)
        self.assertEqual(out['icd']['verdict'], 'INVALID')
        self.assertEqual(out['auto_answer']['verdict'], 'INVALID')
        self.assertEqual([item['doc_id'] for item in out['invalid']], ['p2r'])

    def test_each_invalid_reason(self):
        cases = {
            'checker system text': lambda doc: doc['score_data']['runs'][1].update(system_sha256='other'),
            'checker parameters': lambda doc: doc['score_data']['runs'][1].update(params=dict(PARAMS, max_tokens=1)),
            'unpriceable usage': lambda doc: doc['cost_data'].update(invalid=['unpriceable_usage']),
            'cost mismatch': lambda doc: doc['cost_data'].update(invalid=['cost_mismatch']),
            'key failed': lambda doc: doc['key_check_data']['keys'][0].update(ok=False),
            'codes unchecked': lambda doc: doc['key_check_data']['keys'][0].update(icd_checked=False),
            'live port': lambda doc: doc['score_data']['instance'].update(instance_port=9150),
            'port outside the range': lambda doc: doc['score_data']['instance'].update(instance_port=9001),
            'another database': lambda doc: doc['score_data']['instance'].update(db_name='cptstudio'),
            'another revision': lambda doc: doc['score_data']['instance'].update(release_sha='b' * 40),
            'not synthetic': lambda doc: doc['score_data']['instance'].update(synthetic_only=False),
            'no cost report': lambda doc: doc.update(cost_data=None),
            'no run at all': lambda doc: doc['score_data'].update(runs=[]),
            'no round-1 reader': lambda doc: doc['score_data']['runs'][0].update(sent=False),
            'no score': lambda doc: doc.update(score_data=None),
            # finding M-r1-falsegreen-8: the score is held to the key that passed validation, and to its document
            'key edited after validation': lambda doc: doc['score_data'].update(key_sha256='e' * 64),
            'a score naming no key': lambda doc: doc['score_data'].pop('key_sha256'),
            'a score of another document': lambda doc: doc['score_data'].update(doc_id='p3r'),
            'a key validated again after it was widened': lambda doc: (
                doc['score_data'].update(key_sha256='e' * 64), doc['key_check_data']['keys'][0].update(key_sha256='e' * 64)),
            # and its cost report the scored upload's: an INVALID attempt's score never filed with its re-run's cost
            'a cost report of another upload': lambda doc: doc['cost_data'].update(encounter='enc-p1s-rerun'),
            # findings M-r2-paid-4, M-r2-repairs-0: filed under the pair it is named in, as the flags-on upload
            'a cost report filed under a mistyped pair': lambda doc: doc['cost_data'].update(pair='p1'),
            'a cost report filed under another pair': lambda doc: doc['cost_data'].update(pair='P2'),
            'a cost report of another arm': lambda doc: doc['cost_data'].update(arm='checker'),
        }
        for name, change in cases.items():
            with self.subTest(name):
                data = bundle()
                change(gate_doc(data, 'p1s'))
                out = judge.judge(data, final_acceptance(), self.ok)
                self.assertEqual(out['icd']['verdict'], 'INVALID')
                self.assertEqual(out['auto_answer']['verdict'], 'INVALID')

    def test_a_run_that_sent_nothing_is_not_held_to_a_pin(self):
        data = bundle()
        self.assertFalse(gate_doc(data, 'p1s')['score_data']['runs'][2]['sent'])
        self.assertEqual(judge.judge(data, final_acceptance(), self.ok)['invalid'], [])

    def test_a_kind_never_asked_is_insufficient_never_a_pass(self):
        # M-3
        data = bundle()
        gate_doc(data, 'p2r')['score_data']['stats']['kinds_asked'] = ['N4']
        out = judge.judge(data, final_acceptance(), self.ok)
        self.assertEqual(out['auto_answer']['coverage']['missing'], ['NS03'])
        self.assertEqual(out['auto_answer']['verdict'], 'INSUFFICIENT')
        self.assertEqual(out['icd']['verdict'], 'PASS')

    def test_coverage_counts_each_kind_once_across_the_pairs(self):
        self.assertEqual(judge.coverage([{'stats': {'kinds_asked': list(score.COVERAGE_KINDS)}}])['verdict'], 'PASS')
        self.assertEqual(judge.coverage([{'stats': {'kinds_asked': ['A1', 'A2']}}])['missing'],
                         ['N1', 'N2', 'N3', 'N4', 'NS03'])

    def test_no_a_point_asked_fails_a6_inside_the_judge(self):
        data = bundle()
        for pair in data['gate_pairs']:
            for doc in pair['documents']:
                doc['score_data']['stats'].update(a_points_asked=0, a_points_correct=0)
        out = judge.judge(data, final_acceptance(), self.ok)
        self.assertEqual(out['auto_answer']['gates']['A6']['verdict'], 'FAIL')
        self.assertEqual(out['auto_answer']['verdict'], 'FAIL')

    def test_a_guess_fails_a2_and_leaves_icd_to_its_own_gates(self):
        data = bundle()
        gate_doc(data, 'p1s')['score_data']['rows'] = [row('aa_guess', '1:q2')]
        out = judge.judge(data, final_acceptance(), self.ok)
        self.assertEqual(out['auto_answer']['gates']['A2']['verdict'], 'FAIL')
        self.assertEqual(out['auto_answer']['verdict'], 'FAIL')
        self.assertEqual(out['icd']['verdict'], 'PASS')

    def test_each_icd_gate_fails_on_its_own_rows(self):
        for kind, gate in (('icd_invented', 'I1'), ('icd_invalid_for_dos', 'I2'), ('icd_missing_required', 'I3'),
                           ('ptr_primary_wrong', 'I4'), ('cpt_wrong_ready', 'I5'), ('round_unreadable', 'I6')):
            with self.subTest(kind):
                data = bundle()
                gate_doc(data, 'p3r')['score_data']['rows'] = [row(kind)]
                out = judge.judge(data, final_acceptance(), self.ok)
                self.assertEqual(out['icd']['gates'][gate]['verdict'], 'FAIL')
                self.assertEqual(out['icd']['verdict'], 'FAIL')

    def test_an_unreadable_format_round_fails_i6_and_the_format_pair(self):
        data = bundle()
        data['format_pair']['documents'][0]['score_data']['rows'] = [row('round_unreadable', 'round 1')]
        out = judge.judge(data, final_acceptance(), self.ok)
        self.assertEqual(out['icd']['gates']['I6']['verdict'], 'FAIL')
        self.assertEqual(out['format_pair']['verdict'], 'FAIL')

    def test_the_format_pair_needs_the_index_comparison_and_the_walk_s_a5(self):
        data = bundle()
        data['format_pair']['documents'][1]['score_data']['stats']['index_comparisons'] = 0
        self.assertEqual(judge.judge(data, final_acceptance(), self.ok)['format_pair']['verdict'], 'FAIL')
        data = bundle()
        data['walk']['a5_found_answer_changed'] = False
        out = judge.judge(data, final_acceptance(), self.ok)
        self.assertEqual(out['format_pair']['verdict'], 'FAIL')
        self.assertEqual(out['auto_answer']['gates']['A5']['verdict'], 'FAIL')

    def test_a_question_not_mapped_blocks_the_verdict(self):
        data = bundle()
        gate_doc(data, 'p1r')['score_data']['rows'] = [row('question_unmapped', '1:q4')]
        out = judge.judge(data, final_acceptance(), self.ok)
        self.assertEqual(out['auto_answer']['verdict'], 'FAIL')
        self.assertEqual(len(out['auto_answer']['blocked']), 1)

    def test_i7_i8_and_i9_need_their_evidence(self):
        for change, gate in ((lambda data: data['walk'].update(i7_passed=False), 'I7'),
                             (lambda data: data['owner_told'].pop('I8'), 'I8'),
                             (lambda data: data['throughput'].update(measured_documents=['p1s']), 'I8'),
                             (lambda data: data.update(i9=data['i9'][:1]), 'I9'),
                             (lambda data: data['owner_told'].pop('I9'), 'I9')):
            with self.subTest(gate):
                data = bundle()
                change(data)
                self.assertEqual(judge.judge(data, final_acceptance(), self.ok)['icd']['gates'][gate]['verdict'], 'FAIL')

    def test_fewer_than_the_three_pairs_is_never_a_pass(self):
        data = bundle()
        data['gate_pairs'] = data['gate_pairs'][:2]
        out = judge.judge(data, final_acceptance(), self.ok)
        self.assertEqual(out['icd']['verdict'], 'FAIL')
        self.assertEqual(out['auto_answer']['verdict'], 'FAIL')

    def test_a7_needs_a_document_with_automatic_answers(self):
        data = bundle()
        for pair in data['gate_pairs']:
            for doc in pair['documents']:
                doc['score_data']['stats']['found_accepted'] = 0
        out = judge.judge(data, final_acceptance(), self.ok)
        self.assertEqual(out['auto_answer']['gates']['A7']['verdict'], 'FAIL')

    def test_nothing_is_judged_on_an_acceptance_file_that_may_not_be_read(self):
        with self.assertRaises(judge.JudgeInputError):
            judge.judge(bundle(), final_acceptance(), {'ok': False, 'why': 'a draft'})

    def test_the_order_of_verdicts(self):
        self.assertEqual(judge.worst(['PASS', 'INSUFFICIENT', 'FAIL']), 'FAIL')
        self.assertEqual(judge.worst(['FAIL', 'INVALID']), 'INVALID')
        self.assertEqual(judge.worst(['PASS', 'INSUFFICIENT']), 'INSUFFICIENT')

    def test_a_sealed_score_is_held_to_the_key_committed_before_the_first_send(self):
        # finding M-r1-falsegreen-8: gate.key_sha256, committed with the acceptance file, binds every sealed score
        acceptance = final_acceptance()
        acceptance['gate']['key_sha256']['p2s'] = 'd' * 64
        out = judge.judge(bundle(), acceptance, self.ok)
        self.assertEqual((out['icd']['verdict'], out['auto_answer']['verdict']), ('INVALID', 'INVALID'))
        self.assertEqual([item['doc_id'] for item in out['invalid']], ['p2s'])
        self.assertIn('the key is not the one committed before the first paid send (gate.key_sha256)',
                      out['invalid'][0]['why'])

    def test_the_format_pair_s_a4_and_a5_rows_count(self):
        # finding M-r1-falsegreen-1: A5 is proven on the format pair's DEV document, and a leak is a leak anywhere
        for kind, gate, position in (('audit_missing', 'A5', 1), ('audit_missing', 'A5', 0),
                                     ('canary_in_audit', 'A4', 0), ('internet_use', 'A4', 1)):
            with self.subTest(kind=kind, document=position):
                data = bundle()
                data['format_pair']['documents'][position]['score_data']['rows'] = [row(kind, 'round 2')]
                out = judge.judge(data, final_acceptance(), self.ok)
                self.assertEqual(out['auto_answer']['gates'][gate]['verdict'], 'FAIL')
                self.assertEqual(out['auto_answer']['verdict'], 'FAIL')

    def test_an_invalid_format_run_is_never_a_pass(self):
        # findings M-r1-falsegreen-1, M-r1-paidsafety-1: I6, I9 and A5 rest on the format pair
        cases = {
            'checker system text': lambda doc: doc['score_data']['runs'][1].update(system_sha256='other'),
            'checker parameters': lambda doc: doc['score_data']['runs'][1].update(params=dict(PARAMS, max_tokens=1)),
            'key failed': lambda doc: doc['key_check_data']['keys'][0].update(ok=False),
            'key edited after validation': lambda doc: doc['score_data'].update(key_sha256='e' * 64),
            'live port': lambda doc: doc['score_data']['instance'].update(instance_port=9150),
            'another revision': lambda doc: doc['score_data']['instance'].update(release_sha='c' * 40),
            'cost mismatch': lambda doc: doc['cost_data'].update(invalid=['cost_mismatch']),
            'unpriceable usage': lambda doc: doc['cost_data'].update(invalid=['unpriceable_usage']),
        }
        for position in (0, 1):
            for name, change in cases.items():
                with self.subTest(document=position, case=name):
                    data = bundle()
                    change(data['format_pair']['documents'][position])
                    out = judge.judge(data, final_acceptance(), self.ok)
                    self.assertEqual(out['format_pair']['verdict'], 'INVALID')
                    self.assertEqual([out['icd']['gates'][gate]['verdict'] for gate in ('I6', 'I9')],
                                     ['INVALID', 'INVALID'])
                    self.assertEqual(out['auto_answer']['gates']['A5']['verdict'], 'INVALID')
                    self.assertEqual((out['icd']['verdict'], out['auto_answer']['verdict']), ('INVALID', 'INVALID'))

    def test_the_format_pair_s_other_arms_are_held_to_8_2(self):
        # findings M-r2-repairs-0, M-r2-paid-1: each format document's latest flags-off upload and each I9 comparison's
        # ICD10=checker upload are held to 8.2's INVALID rules as every run is; the checker arm's round 1 is read by I6
        def arm_of(data, doc_id, arm):
            return next(item for item in data['ledger']
                        if item['pair'] == 'FORMAT' and item['doc_id'] == doc_id and item['arm'] == arm)

        def unpinned(item):
            item['runs'][1]['system_sha256'] = 'f' * 64

        def other_parameters(item):
            item['runs'][0]['params'] = dict(PARAMS, output_config={'effort': 'max'})

        def nothing_sent(item):
            for run_ in item['runs']:
                run_['sent'] = False
        causes = {'cost_mismatch': lambda item: item.update(invalid=['cost_mismatch']),
                  'unpriceable_usage': lambda item: item.update(invalid=['unpriceable_usage']),
                  'a system text no pin names': unpinned, 'other parameters': other_parameters, 'no paid run': nothing_sent}
        for arm in ('checker', 'off'):
            for position in (0, 1):
                for name, cause in causes.items():
                    with self.subTest(arm=arm, document=position, cause=name):
                        data = bundle()
                        cause(arm_of(data, FORMAT_DOCS[position], arm))
                        out = judge.judge(data, final_acceptance(), self.ok)
                        self.assertEqual(out['format_pair']['verdict'], 'INVALID', out['format_pair'])
                        self.assertEqual([out['icd']['gates'][gate]['verdict'] for gate in ('I6', 'I9')],
                                         ['INVALID', 'INVALID'])
                        self.assertEqual(out['auto_answer']['gates']['A5']['verdict'], 'INVALID')
                        self.assertEqual((out['icd']['verdict'], out['auto_answer']['verdict']), ('INVALID', 'INVALID'))
                        self.assertEqual([(item['pair'], item.get('arm')) for item in out['invalid']], [('FORMAT', arm)])
        # 8.2's own procedure: an INVALID attempt on each arm, each run again clean, is a pass - and never the reverse
        data = bundle()
        data['ledger'].append(dict(arm_report(FORMAT_DOCS[1], 'checker', '2026-12-01T08:20:00+00:00'),
                                   encounter='enc-checker-attempt', invalid=['cost_mismatch']))
        arm_of(data, FORMAT_DOCS[0], 'off').update(invalid=['unpriceable_usage'])  # 07:00, then run again at 07:30
        data['ledger'].append(dict(arm_report(FORMAT_DOCS[0], 'off', '2026-12-01T07:30:00+00:00'), encounter='enc-off-again'))
        data['throughput'] = report.summary(data['ledger'])
        out = judge.judge(data, final_acceptance(), self.ok)
        self.assertEqual([out[name]['verdict'] for name in ('format_pair', 'icd', 'auto_answer')], ['PASS', 'PASS', 'PASS'])
        self.assertEqual((out['invalid'], judge.input_problems(data, final_acceptance())), ([], []))
        data = bundle()  # a clean flags-off upload at 07:00, its INVALID one at 07:30 the latest: the latest is judged
        data['ledger'].append(dict(arm_report(FORMAT_DOCS[0], 'off', '2026-12-01T07:30:00+00:00'), encounter='enc-off-again',
                                   invalid=['cost_mismatch']))
        self.assertEqual(judge.judge(data, final_acceptance(), self.ok)['format_pair']['verdict'], 'INVALID')
        # a flags-off arm is an upload of its own, never the flags-on or the checker one
        for other in (f'enc-{FORMAT_DOCS[0]}', f'enc-{FORMAT_DOCS[0]}-checker'):
            with self.subTest(off_arm_upload=other):
                data = bundle()
                arm_of(data, FORMAT_DOCS[0], 'off')['encounter'] = other
                out = judge.judge(data, final_acceptance(), self.ok)
                self.assertEqual(out['format_pair']['verdict'], 'FAIL')
                self.assertIn(f'{FORMAT_DOCS[0]}: its flags-off arm is its flags-on or ICD10=checker upload, not an upload '
                              f'of its own', out['format_pair']['why'])
        # the checker arm's round 1, read by I6 as a scored document's rounds are; a comparison naming no facts, or an arm
        # whose round 1 did not finish, measured nothing (I9)
        cases = {'round 1 Unreadable': (i9_facts('failed', 'unreadable'), 'round_unreadable at round 1', True),
                 'a diagnosis review among the code reviews': (i9_facts(dx=1), 'shape_dx_review_in_reviews at round 1 (1)',
                                                               False),
                 'a dotless ICD-10-CM code among the CPT codes': (i9_facts(dotless=2),
                                                                  'shape_dotless_icd_in_codes at round 1 (2)', False),
                 'a shape not counted': (dict(i9_facts(), dx_reviews_in_reviews=None),
                                         'shape_dx_review_in_reviews not counted at round 1', False)}
        for name, (facts, row_, not_done) in cases.items():
            with self.subTest(name):
                data = bundle()
                data['i9'][1]['arms'][1] = facts
                out = judge.judge(data, final_acceptance(), self.ok)
                self.assertEqual((out['icd']['gates']['I6']['verdict'], out['format_pair']['verdict']), ('FAIL', 'FAIL'))
                self.assertIn(f'i9-2 checker arm: {row_}', out['icd']['gates']['I6']['rows'])
                self.assertIn(f'i9-2 checker arm: {row_}', out['format_pair']['why'])
                self.assertEqual(out['icd']['gates']['I9']['verdict'], 'FAIL' if not_done else 'PASS')
                self.assertEqual(out['icd']['verdict'], 'FAIL')
        for name, change, said in (
                ('no facts', lambda data: data['i9'][0].pop('arms'), 'comparison 1: it names no round-1 facts of its arms'),
                ('one arm\'s facts', lambda data: data['i9'][0].update(arms=[i9_facts()]),
                 'comparison 1: it names no round-1 facts of its arms'),
                ('the on arm\'s round 1 failed', lambda data: data['i9'][0]['arms'].__setitem__(0, i9_facts('failed', 'x')),
                 "comparison 1: its ICD10=on arm's round 1 is 'failed', not done")):
            with self.subTest(name):
                data = bundle()
                change(data)
                out = judge.judge(data, final_acceptance(), self.ok)
                self.assertEqual((out['icd']['gates']['I9']['verdict'], out['icd']['verdict']), ('FAIL', 'FAIL'))
                self.assertTrue(any(item.startswith(said) for item in out['icd']['gates']['I9']['rows']),
                                out['icd']['gates']['I9']['rows'])
        # a named format upload is its flags-on arm: the off arm named in its place is never judged as the document
        data = bundle()
        data['format_pair']['documents'][1]['cost_data']['arm'] = 'off'
        out = judge.judge(data, final_acceptance(), self.ok)
        self.assertEqual((out['format_pair']['verdict'], out['auto_answer']['gates']['A5']['verdict']), ('INVALID', 'INVALID'))

    def test_every_upload_of_a_committed_document_is_judged_or_invalid(self):
        # finding M-r2-paid-0 (8.2: only an INVALID run is run again; 8.4 steps 5 and 7): an upload of a committed document
        # the ledger holds is judged, retired with a replaced pair, or INVALID and made before the judged upload
        def again(doc, started='2026-12-01T09:40:00+00:00', **fields):  # another upload of a named document
            item = copy.deepcopy(doc['cost_data'])
            item.update(encounter=f"{item['encounter']}-other", uploaded_at=started,
                        runs=ledger_runs(doc['doc_id'], started, sealed=doc['pair'] != 'FORMAT'), **fields)
            return item

        def problems_of(data):
            data['throughput'] = report.summary(data['ledger'])
            return judge.input_problems(data, final_acceptance())

        def reserve_reports():
            return [sealed_doc(name, 'R1')['cost_data'] for name in ('r1s', 'r1r')]

        def unpinned(item):
            item['runs'][1]['system_sha256'] = 'f' * 64
            return item

        def unhashed(item):
            item['runs'][0]['request_sha256'] = 'e' * 64
            return item

        def attempt(data, item, **key):  # an upload named whole under attempts, its key as given
            doc = copy.deepcopy(gate_doc(data, 'p3r'))
            doc['cost_data'], doc['score_data']['encounter'] = item, item['encounter']
            doc['key_check_data']['keys'][0].update(key)
            data.setdefault('attempts', []).append(doc)
        unjudged = 'the ledger holds it, the input judges it nowhere, and it is not INVALID'
        refused = {
            '(a) a valid earlier upload of p3r': (lambda data: data['ledger'].append(again(gate_doc(data, 'p3r'))),
                                                   'p3r (P3 on, upload enc-p3r-other)', unjudged),
            '(b) the A5 document\'s flags-on arm uploaded twice': (
                lambda data: data['ledger'].append(again(data['format_pair']['documents'][1], '2026-12-01T07:50:00+00:00')),
                f'{FORMAT_DOCS[1]} (FORMAT on, upload enc-{FORMAT_DOCS[1]}-other)', unjudged),
            '(c) a reserve pair that ran, named nowhere': (lambda data: data['ledger'].extend(reserve_reports()),
                                                           'r1s (R1 on, upload enc-r1s)', unjudged),
            'an earlier valid flags-off upload': (
                lambda data: data['ledger'].append(dict(arm_report(FORMAT_DOCS[0], 'off', '2026-12-01T06:50:00+00:00'),
                                                        encounter='enc-off-first')),
                f'{FORMAT_DOCS[0]} (FORMAT off, upload enc-off-first)', unjudged),
            'a valid checker upload no comparison names': (
                lambda data: data['ledger'].append(dict(arm_report(FORMAT_DOCS[1], 'checker', '2026-12-01T08:20:00+00:00'),
                                                        encounter='enc-checker-first')),
                f'{FORMAT_DOCS[1]} (FORMAT checker, upload enc-checker-first)', unjudged),
            'a valid upload named as an attempt': (lambda data: (data['ledger'].append(again(gate_doc(data, 'p3r'))),
                                                                 attempt(data, data['ledger'][-1])),
                                                    'p3r (P3 on, upload enc-p3r-other)', unjudged),
            'an INVALID upload made after the judged one': (
                lambda data: data['ledger'].append(again(gate_doc(data, 'p3r'), '2026-12-01T11:00:00+00:00',
                                                         invalid=['cost_mismatch'])),
                'p3r (P3 on, upload enc-p3r-other)', 'an INVALID upload not made before the judged one'),
            'an attempt the ledger does not hold': (
                lambda data: attempt(data, again(gate_doc(data, 'p3r')), ok=False),
                'p3r', "an attempt whose cost report is not one of the ledger's reports"),
            # finding M-r2-paid-4: a ledger report names a committed slot under its own pair
            'an upload filed under another pair': (
                lambda data: data['ledger'].append(again(gate_doc(data, 'p3r'), pair='P2', invalid=['cost_mismatch'])),
                "'p3r' (pair 'P2', upload 'enc-p3r-other')", 'committed under P3, not P2'),
        }
        for name, (change, where, why) in refused.items():
            with self.subTest(name):
                data = bundle()
                change(data)
                problems = problems_of(data)
                self.assertTrue(any(item.startswith(where) and why in item for item in problems), problems)
        accepted = {
            'an earlier upload INVALID by its cost report': lambda data: data['ledger'].append(
                again(gate_doc(data, 'p3r'), invalid=['cost_mismatch'])),
            'an earlier upload INVALID by a request no pin names': lambda data: data['ledger'].append(
                unpinned(again(gate_doc(data, 'p3r')))),
            'an earlier upload INVALID by its round-1 reader request': lambda data: data['ledger'].append(
                unhashed(again(gate_doc(data, 'p3r')))),
            'an earlier upload INVALID by its key, named whole under attempts': lambda data: (
                data['ledger'].append(again(gate_doc(data, 'p3r'))), attempt(data, data['ledger'][-1], ok=False)),
            # its report names the instance (lane M repair round 3): an attempt is named for its key alone
            'an earlier format upload INVALID by its instance, named whole': lambda data: (
                data['ledger'].append(again(data['format_pair']['documents'][1], '2026-12-01T07:50:00+00:00',
                                            instance=dict(INSTANCE, instance_port=9150))),
                data.setdefault('attempts', []).append(dict(copy.deepcopy(data['format_pair']['documents'][1]),
                                                            cost_data=data['ledger'][-1])),
                data['attempts'][-1]['score_data'].update(encounter=data['ledger'][-1]['encounter'],
                                                          instance=dict(INSTANCE, instance_port=9150))),
        }
        for name, change in accepted.items():
            with self.subTest(name):
                data = bundle()
                change(data)
                self.assertEqual(problems_of(data), [])
        # a reserve pair in place of a pair that ran: the replaced pair's uploads are retired with it, never unjudged
        data = bundle()
        reserve = [sealed_doc(name, 'R1') for name in ('r1s', 'r1r')]
        data['gate_pairs'][1] = {'pair': 'R1', 'documents': reserve}
        data['ledger'] += [doc['cost_data'] for doc in reserve]
        self.assertEqual(problems_of(data), [])
        data['gate_pairs'][1] = {'pair': 'P2', 'documents': [gate_doc(bundle(), 'p2s'), gate_doc(bundle(), 'p2r')]}
        self.assertTrue(any(item.startswith('r1s (R1 on, upload enc-r1s)') for item in problems_of(data)))

    def test_an_attempt_is_named_with_its_upload_s_own_files(self):
        # lane M repair round 3, the finding 'the attempts channel accepts mismatched files as proof that an upload was
        # INVALID' (the class of M-r2-paid-0): an attempt's score, cost report and key check describe that very upload
        # (file_problems) or the input is refused, and an attempt counts its key's causes alone (key_causes) - what a
        # ledger report shows (its cost, its requests, its instance) report_problems reads from the report itself
        def earlier(data, doc_id, when, arm='on', **fields):  # another upload of a named document, in the ledger
            src = next(doc for doc in judge._named_documents(data) if doc['doc_id'] == doc_id)
            item = copy.deepcopy(src['cost_data'])
            item.update(encounter=f'enc-{doc_id}-{arm}-first', uploaded_at=when, arm=arm,
                        runs=ledger_runs(doc_id, when, sealed=doc_id not in FORMAT_DOCS), **fields)
            if arm != 'on':
                item['rounds'] = [dict(item['rounds'][0], icd10=None if arm == 'off' else arm)]
            data['ledger'].append(item)
            return src, item

        def attempt(data, doc_id='p3r', when='2026-12-01T09:40:00+00:00', *, arm='on', key_ok=True, rows=(),
                    **fields):  # that upload named under attempts with its own score and key check (ok as given)
            src, item = earlier(data, doc_id, when, arm, **fields)
            doc = copy.deepcopy(src)
            doc['cost_data'] = item
            doc['score_data'].update(encounter=item['encounter'], rows=list(rows))
            doc['key_check_data']['keys'][0]['ok'] = key_ok
            data.setdefault('attempts', []).append(doc)
            return doc

        def problems_of(data):
            data['throughput'] = report.summary(data['ledger'])
            return judge.input_problems(data, final_acceptance())

        def another_document(data):  # p3s's own files naming p3r's earlier upload
            doc = attempt(data, key_ok=False)
            doc['doc_id'] = 'p3s'
            doc['score_data'].update(doc_id='p3s', key_sha256=key_hash('p3s'))
            doc['key_check_data']['keys'][0].update(doc_id='p3s', key_sha256=key_hash('p3s'))

        def validated_elsewhere(data):  # a score computed with a key the key check validated, not the committed one
            doc = attempt(data)
            doc['score_data']['key_sha256'] = 'f' * 64
            doc['key_check_data']['keys'].append({'doc_id': 'p3r', 'ok': True, 'icd_checked': True, 'key_sha256': 'f' * 64})
        invented = [row('icd_invented', 'D2')]
        a5_rows = [row('citation_index_mismatch', 'run r1')]
        slip = 'an attempt whose files do not describe that upload'
        unjudged = 'the ledger holds it, the input judges it nowhere, and it is not INVALID'
        upload_s = "the cost report is not the scored upload's (its encounter and doc_id)"
        labelled = "the cost report is not this document's flags-on upload under the pair it is named in"
        refused = {
            # the finding's own inputs, a valid failing upload each: the mismatched file was its only INVALID cause
            'V2 the score of the judged re-run': (
                lambda data: attempt(data, rows=invented)['score_data'].update(encounter='enc-p3r'), upload_s),
            'V3 a score of a key its key check never validated': (
                lambda data: attempt(data, rows=invented)['score_data'].update(key_sha256='f' * 64),
                'the key check names no validation of the key the score was computed with'),
            'V4 a score of another document': (
                lambda data: attempt(data, rows=invented)['score_data'].update(doc_id='p3s'),
                "the score is not this document's (its doc_id)"),
            'V5 a key check naming no key': (
                lambda data: attempt(data, rows=invented).update(key_check_data={'keys': [], 'ok': True}),
                'the key check names no validation of the key the score was computed with'),
            'V6 named under another pair': (lambda data: attempt(data, rows=invented).update(pair='P2'), labelled),
            'V7 the A5 document\'s earlier upload with the other format document\'s score': (
                lambda data: attempt(data, FORMAT_DOCS[1], '2026-12-01T07:50:00+00:00', rows=a5_rows)[
                    'score_data'].update(doc_id=FORMAT_DOCS[0]), "the score is not this document's (its doc_id)"),
            'no score': (lambda data: attempt(data, rows=invented).update(score_data=None), 'no score'),
            'an earlier flags-off upload named as an attempt': (
                lambda data: attempt(data, FORMAT_DOCS[0], '2026-12-01T06:50:00+00:00', arm='off'), labelled),
            # each check alone: the files otherwise show a cause (its key failed), so only the check refuses them
            'the judged re-run\'s score, its key failed': (
                lambda data: attempt(data, key_ok=False)['score_data'].update(encounter='enc-p3r'), upload_s),
            'another document\'s score, its key failed': (
                lambda data: attempt(data, key_ok=False)['score_data'].update(doc_id='p3s'),
                "the score is not this document's (its doc_id)"),
            'another document\'s files naming this upload': (another_document, upload_s),
            'named under another pair, its key failed': (lambda data: attempt(data, key_ok=False).update(pair='P2'),
                                                         labelled),
            'a flags-off upload, its key failed': (
                lambda data: attempt(data, FORMAT_DOCS[0], '2026-12-01T06:50:00+00:00', arm='off', key_ok=False),
                labelled),
        }
        for name, (change, why) in refused.items():
            with self.subTest(name):
                data = bundle()
                change(data)
                problems = problems_of(data)
                self.assertTrue(any(slip in item and why in item for item in problems), problems)
        # an attempt counts its key's causes alone: a score is never the evidence of what its own report does not say
        data = bundle()
        attempt(data)['score_data']['instance'] = dict(INSTANCE, instance_port=9150)
        problems = problems_of(data)
        self.assertTrue(any(item.startswith('p3r (P3 on, upload enc-p3r-on-first)') and unjudged in item
                            for item in problems), problems)
        accepted = {
            'V1 its key check, of that very key, failed': lambda data: attempt(data, key_ok=False, rows=invented),
            'its key validated, but not the one committed before the first paid send': validated_elsewhere,
            'its report names a live port (no naming needed)': lambda data: earlier(
                data, 'p3r', '2026-12-01T09:40:00+00:00', instance=dict(INSTANCE, instance_port=9150)),
            'its report names a live port, named whole too': lambda data: attempt(
                data, instance=dict(INSTANCE, instance_port=9150))['score_data'].update(
                instance=dict(INSTANCE, instance_port=9150)),
            'the A5 document\'s earlier upload, its key failed': lambda data: attempt(
                data, FORMAT_DOCS[1], '2026-12-01T07:50:00+00:00', key_ok=False, rows=a5_rows),
        }
        for name, change in accepted.items():
            with self.subTest(name):
                data = bundle()
                change(data)
                self.assertEqual(problems_of(data), [])

    def test_an_unjudged_upload_is_invalid_by_the_instance_its_report_names(self):
        # lane M repair round 3 (M-r2-paid-1's residual): what a ledger report's instance block shows (report_problems,
        # _instance_contradicts) - each value it holds held to the acceptance file's: a site not synthetic-only, another
        # database, a live port (with no port range committed too), a port outside the range, another revision - and
        # nothing shown by a block, or a value, it does not hold (a held arm fails closed on those: held_arm_problems)
        acceptance = final_acceptance()

        def contradicts(**fields):
            return judge._instance_contradicts(dict(INSTANCE, **fields), acceptance)
        self.assertFalse(contradicts())
        for name, fields in (('not synthetic-only', {'synthetic_only': False}),
                             ('another database', {'db_name': 'cptstudio'}), ('a live port', {'instance_port': 9150}),
                             ('a port outside the range', {'instance_port': 9001}),
                             ('another revision', {'release_sha': 'b' * 40})):
            with self.subTest(contradicts=name):
                self.assertTrue(contradicts(**fields))
        for name, fields in (('synthetic_only unset', {'synthetic_only': None}), ('db_name unset', {'db_name': None}),
                             ('port unset', {'instance_port': None}), ('a port that is no number', {'instance_port': '9150'}),
                             ('a port that is a boolean', {'instance_port': True}), ('release unset', {'release_sha': None})):
            with self.subTest(shows_nothing=name):
                self.assertFalse(contradicts(**fields))
        self.assertFalse(judge._instance_contradicts(None, acceptance))
        acceptance['instance'].pop('port_range')  # no range committed: a live port still shows another instance
        self.assertEqual([judge._instance_contradicts(dict(INSTANCE, instance_port=port), acceptance)
                          for port in (9150, 9151, 9001, 9941)], [True, True, False, False])

    def test_a_checker_arm_is_held_when_its_comparison_is_left_out(self):
        # lane M repair round 3, M-r2-repairs-0's residual (and M-r2-paid-1's (i)): a format document's checker upload
        # no I9 comparison names is held all the same - its latest - so leaving a comparison out of the input never
        # moves an INVALID checker arm, and the format pair, I6, A5 and both features with it, from INVALID to PASS
        def checker_of(data, doc_id):
            return next(item for item in data['ledger']
                        if item['pair'] == 'FORMAT' and item['doc_id'] == doc_id and item['arm'] == 'checker')

        def verdicts(data):
            data['throughput'] = report.summary(data['ledger'])
            return judge.input_problems(data, final_acceptance()), judge.judge(data, final_acceptance(), self.ok)
        for position, kept in ((1, slice(0, 1)), (0, slice(1, 2))):
            for name, cause in (('cost_mismatch', lambda item: item.update(invalid=['cost_mismatch'])),
                                ('a live port', lambda item: item['instance'].update(instance_port=9150)),
                                ('no instance named', lambda item: item.pop('instance'))):
                with self.subTest(document=position, cause=name):
                    data = bundle()
                    cause(checker_of(data, FORMAT_DOCS[position]))
                    data['i9'] = data['i9'][kept]  # the other document's comparison alone
                    problems, out = verdicts(data)
                    self.assertEqual(problems, [])
                    self.assertEqual(out['format_pair']['verdict'], 'INVALID', out['format_pair'])
                    self.assertEqual([out['icd']['gates'][gate]['verdict'] for gate in ('I6', 'I9')],
                                     ['INVALID', 'INVALID'])
                    self.assertEqual(out['auto_answer']['gates']['A5']['verdict'], 'INVALID')
                    self.assertEqual((out['icd']['verdict'], out['auto_answer']['verdict']), ('INVALID', 'INVALID'))
                    self.assertIn(('FORMAT', FORMAT_DOCS[position], 'checker'),
                                  [(item['pair'], item['doc_id'], item.get('arm')) for item in out['invalid']])
        # left out and clean: held, never refused, and I9 is not run on both documents
        data = bundle()
        data['i9'] = data['i9'][:1]
        problems, out = verdicts(data)
        self.assertEqual((problems, out['format_pair']['verdict'], out['invalid']), ([], 'PASS', []))
        self.assertEqual((out['icd']['gates']['I9']['verdict'], out['icd']['verdict']), ('FAIL', 'FAIL'))
        self.assertIn('run on both format documents, each once', out['icd']['gates']['I9']['rows'])
        # an INVALID checker attempt run again, the comparison left out: the re-run, its latest, is held
        data = bundle()
        data['ledger'].append(dict(arm_report(FORMAT_DOCS[1], 'checker', '2026-12-01T08:20:00+00:00'),
                                   encounter='enc-checker-attempt', invalid=['cost_mismatch']))
        data['i9'] = data['i9'][:1]
        problems, out = verdicts(data)
        self.assertEqual((problems, out['format_pair']['verdict'], out['invalid']), ([], 'PASS', []))

    def test_the_flags_off_arm_shows_its_instance_and_both_flags_off(self):
        # lane M repair round 3, M-r2-paid-1's residual (ii): the flags-off arm is held by its ledger report alone, so
        # the report shows the instance it ran on (8.2: an instance that is not the synthetic test instance is INVALID)
        # and that both flags were off (no round coded with an ICD-10 mode, no answer search, no automatic round)
        def off_of(data, doc_id=FORMAT_DOCS[0]):
            return next(item for item in data['ledger']
                        if item['pair'] == 'FORMAT' and item['doc_id'] == doc_id and item['arm'] == 'off')

        def verdicts(data):
            data['throughput'] = report.summary(data['ledger'])
            return judge.input_problems(data, final_acceptance()), judge.judge(data, final_acceptance(), self.ok)

        def searched(item):
            item['runs'].append(dict(item['runs'][1], run=f"{item['doc_id']}-search", purpose='answer_finder',
                                     system_sha256=SYSTEMS['answer_finder']))
        invalid = {
            'a live port': lambda item: item['instance'].update(instance_port=9150),
            'a port outside the range': lambda item: item['instance'].update(instance_port=9001),
            'another database': lambda item: item['instance'].update(db_name='cptstudio'),
            'not synthetic-only': lambda item: item['instance'].update(synthetic_only=False),
            'another revision': lambda item: item['instance'].update(release_sha='b' * 40),
            'a report naming no instance': lambda item: item.pop('instance'),
            'a round naming no ICD-10 mode': lambda item: item['rounds'][0].pop('icd10'),
            'no round at all': lambda item: item.update(rounds=[]),
        }
        for position in (0, 1):
            for name, change in invalid.items():
                with self.subTest(document=position, invalid=name):
                    data = bundle()
                    change(off_of(data, FORMAT_DOCS[position]))
                    problems, out = verdicts(data)
                    self.assertEqual(problems, [])
                    self.assertEqual(out['format_pair']['verdict'], 'INVALID', out['format_pair'])
                    self.assertEqual([out['icd']['gates'][gate]['verdict'] for gate in ('I6', 'I9')],
                                     ['INVALID', 'INVALID'])
                    self.assertEqual((out['icd']['verdict'], out['auto_answer']['verdict']), ('INVALID', 'INVALID'))
                    self.assertEqual([(item['doc_id'], item.get('arm')) for item in out['invalid']],
                                     [(FORMAT_DOCS[position], 'off')])
                    # one reason for the instance: the one its report names, or that it names none
                    why = out['invalid'][0]['why']
                    self.assertLessEqual(sum('synthetic test instance' in item for item in why), 1, why)
        on = {
            'a round coded with ICD-10 on': (lambda item: item['rounds'][0].update(icd10='on'),
                                             'a round coded with ICD-10 on or checker'),
            'a round coded with ICD-10 checker': (lambda item: item['rounds'][0].update(icd10='checker'),
                                                  'a round coded with ICD-10 on or checker'),
            'a run of the answer search': (searched, 'a run of the answer search'),
            'an automatic round': (lambda item: item['rounds'].append({'number': 2, 'held_usd': '0', 'icd10': None,
                                                                       'automatic': True}), 'an automatic round'),
        }
        for position in (0, 1):
            for name, (change, said) in on.items():
                with self.subTest(document=position, on=name):
                    data = bundle()
                    change(off_of(data, FORMAT_DOCS[position]))
                    problems, out = verdicts(data)
                    self.assertEqual((problems, out['invalid']), ([], []))
                    self.assertEqual(out['format_pair']['verdict'], 'FAIL')
                    self.assertIn(f'{FORMAT_DOCS[position]}: its flags-off arm ran with a feature on ({said}), not with '
                                  f'both flags off', out['format_pair']['why'])
        # the finding's probe end to end: report.py document over an export of another instance, both flags on
        export = synthetic_export()
        export['instance'].update(instance_port=9150, synthetic_only=False, release_sha='b' * 40)
        for round_ in export['encounters'][0]['rounds']:
            round_['context'].update(icd10='on', auto_answer='on')
        for run_ in export['encounters'][0]['runs']:
            run_.update(system_sha256=SYSTEMS[run_['purpose']], params=PARAMS)
        made = report.document_report(export, ENCOUNTER, doc_id=FORMAT_DOCS[0], length='short', pair='FORMAT', arm='off')
        data = bundle()
        data['ledger'][data['ledger'].index(off_of(data))] = made
        problems, out = verdicts(data)
        self.assertEqual(problems, [])
        self.assertEqual((out['format_pair']['verdict'], out['icd']['verdict'], out['auto_answer']['verdict']),
                         ('INVALID', 'INVALID', 'INVALID'))
        self.assertIn(f'{FORMAT_DOCS[0]}: its flags-off arm ran with a feature on (a round coded with ICD-10 on or '
                      f'checker, a run of the answer search), not with both flags off', out['format_pair']['why'])
        # an earlier flags-off upload is INVALID by the instance its own report names, never by one it does not name
        for name, instance, accepted in (
                ('a live port', dict(INSTANCE, instance_port=9150), True),
                ('a port outside the range', dict(INSTANCE, instance_port=9001), True),
                ('another database', dict(INSTANCE, db_name='cptstudio'), True),
                ('not synthetic-only', dict(INSTANCE, synthetic_only=False), True),
                ('another revision', dict(INSTANCE, release_sha='b' * 40), True),
                ('no instance named', None, False),
                ('a port left unset', dict(INSTANCE, instance_port=None), False)):
            with self.subTest(earlier_off_upload=name):
                data = bundle()
                item = dict(arm_report(FORMAT_DOCS[0], 'off', '2026-12-01T06:50:00+00:00'), encounter='enc-off-first',
                            instance=instance)
                if instance is None:
                    item.pop('instance')
                data['ledger'].append(item)
                problems, out = verdicts(data)
                if accepted:
                    self.assertEqual((problems, out['format_pair']['verdict']), ([], 'PASS'))
                else:
                    self.assertTrue(any(entry.startswith(f'{FORMAT_DOCS[0]} (FORMAT off, upload enc-off-first)')
                                        for entry in problems), problems)

    def test_a_reserve_pair_stopped_before_its_second_document(self):
        # lane M repair round 3, the finding 'a coverage reserve pair stopped by the ceiling before its second document
        # can be neither named nor left out' (8.4 steps 1, 5 and 7): named after the order with its one document, it is
        # judged on that document's rows and its kinds are never counted toward coverage (ICD-10 judged on its own
        # gates, AUTO_ANSWER INSUFFICIENT); and a replacement replaced in turn is named under ``replaces``
        def without_ns03(data):  # P2 asks no ns-03-type trap: a kind still missing after the three pairs
            for doc in data['gate_pairs'][1]['documents']:
                doc['score_data']['stats']['kinds_asked'] = [
                    kind for kind in doc['score_data']['stats']['kinds_asked'] if kind != 'NS03']

        def judged(data, pairs=None, extra=()):
            if pairs is not None:
                data['gate_pairs'] = pairs
            data['ledger'] += [item for item in extra if item not in data['ledger']]
            data['throughput'] = report.summary(data['ledger'])
            return judge.input_problems(data, final_acceptance()), judge.judge(data, final_acceptance(), self.ok)

        stopped = 'R1 after the order with r1s alone: its kinds are not counted toward coverage'
        data = bundle()
        without_ns03(data)
        r1s = sealed_doc('r1s', 'R1')
        problems, out = judged(data, data['gate_pairs'] + [{'pair': 'R1', 'documents': [r1s]}], [r1s['cost_data']])
        self.assertEqual(problems, [])
        self.assertEqual(out['slots'], {'problems': [], 'replaced': [], 'stopped': [stopped]})
        self.assertEqual((out['icd']['verdict'], out['auto_answer']['verdict']), ('PASS', 'INSUFFICIENT'))
        self.assertEqual(out['auto_answer']['coverage']['missing'], ['NS03'])
        self.assertIn(stopped, out['icd']['note'])
        # its kinds never count, even the missing one; its rows always do; and its INVALID run is INVALID
        cases = {'it asks the missing kind': (lambda doc: doc['score_data']['stats']['kinds_asked'].append('NS03'),
                                              ('PASS', 'INSUFFICIENT')),
                 'an invented diagnosis': (lambda doc: doc['score_data']['rows'].append(row('icd_invented', 'D2')),
                                           ('FAIL', 'INSUFFICIENT')),
                 'a wrong automatic answer': (lambda doc: doc['score_data']['rows'].append(row('aa_wrong', 'q1')),
                                              ('PASS', 'FAIL')),
                 'its key failed validation': (lambda doc: doc['key_check_data']['keys'][0].update(ok=False),
                                               ('INVALID', 'INVALID'))}
        for name, (change, expected) in cases.items():
            with self.subTest(name):
                data = bundle()
                without_ns03(data)
                r1s = sealed_doc('r1s', 'R1')
                change(r1s)
                problems, out = judged(data, data['gate_pairs'] + [{'pair': 'R1', 'documents': [r1s]}],
                                       [r1s['cost_data']])
                self.assertEqual(problems, [])
                self.assertEqual((out['icd']['verdict'], out['auto_answer']['verdict']), expected)
        # its other document: never sent, or only INVALID uploads (the check before an INVALID re-run stopped it);
        # a valid one must be judged, so the pair is named whole
        for name, other, refused in (('r1r INVALID, never run again', {'invalid': ['cost_mismatch']}, False),
                                     ('r1r valid, left out', {}, True)):
            with self.subTest(name):
                data = bundle()
                without_ns03(data)
                r1s, r1r = sealed_doc('r1s', 'R1'), sealed_doc('r1r', 'R1')
                r1r['cost_data'].update(other)
                problems, out = judged(data, data['gate_pairs'] + [{'pair': 'R1', 'documents': [r1s]}],
                                       [r1s['cost_data'], r1r['cost_data']])
                self.assertEqual(any(item.startswith('r1r (R1 on, upload enc-r1r)') for item in problems), refused,
                                 problems)
        # never in an order place, never a gate pair, never with a document that is not its slot
        failing = {
            'R1 with r1s alone in P3\'s place': lambda data, r1s: [data['gate_pairs'][0], data['gate_pairs'][1],
                                                                  {'pair': 'R1', 'documents': [r1s]}],
            'P1 again after the order with p1s alone': lambda data, r1s: data['gate_pairs'] + [
                {'pair': 'P1', 'documents': [copy.deepcopy(gate_doc(data, 'p1s'))]}],
            'R1 after the order with r1s and another pair\'s document': lambda data, r1s: data['gate_pairs'] + [
                {'pair': 'R1', 'documents': [r1s, sealed_doc('r2s', 'R1')]}],
            'R1 after the order with another reserve pair\'s document alone': lambda data, r1s: data['gate_pairs'] + [
                {'pair': 'R1', 'documents': [sealed_doc('r2s', 'R1')]}],
        }
        for name, pairs in failing.items():
            with self.subTest(name):
                data = bundle()
                without_ns03(data)
                r1s = sealed_doc('r1s', 'R1')
                problems, out = judged(data, pairs(data, r1s), [r1s['cost_data']])
                self.assertEqual((out['icd']['verdict'], out['auto_answer']['verdict']), ('FAIL', 'FAIL'))
                self.assertTrue(out['slots']['problems'])
                self.assertEqual(out['slots']['stopped'], [])
        # left out of the input, it is still refused - judged nowhere and not INVALID - and the message says how
        data = bundle()
        without_ns03(data)
        problems, _ = judged(data, None, [sealed_doc('r1s', 'R1')['cost_data']])
        self.assertTrue(any(item.startswith('r1s (R1 on, upload enc-r1s)') and 'with its one document' in item
                            for item in problems), problems)

        # E1 of the finding: P2 stopped after p2s, R1 in its place stopped after r1s - each drove a fix - R2 in both
        def chain(replaces=('R1',), place=1, keep_p2=False, r1_ran=True, extra=()):
            data = bundle()
            r2 = [sealed_doc('r2s', 'R2'), sealed_doc('r2r', 'R2')]
            r2[0]['score_data']['stats']['kinds_asked'] = ['A1', 'N3']
            r2[1]['score_data']['stats']['kinds_asked'] = ['A2', 'N4', 'NS03']
            pairs = list(data['gate_pairs'])
            pairs[place] = {'pair': 'R2', 'replaces': list(replaces) if isinstance(replaces, tuple) else replaces,
                            'documents': r2}
            if not keep_p2:
                data['ledger'] = [item for item in data['ledger'] if (item['pair'], item['doc_id']) != ('P2', 'p2r')]
            ran = [sealed_doc('r1s', 'R1')['cost_data']] if r1_ran else []
            return judged(data, pairs + list(extra), ran + [doc['cost_data'] for doc in r2])
        problems, out = chain()
        self.assertEqual(problems, [])
        self.assertEqual(out['slots'], {'problems': [], 'replaced': ['R2 in place of R1 in place of P2'], 'stopped': []})
        self.assertEqual((out['icd']['verdict'], out['auto_answer']['verdict']), ('PASS', 'PASS'))
        self.assertIn('R2 in place of R1 in place of P2', out['icd']['note'])
        broken = {
            'a replaces naming the gate pair whose place it took': (dict(replaces=('P2',)),
                                                                    "R2 replaces 'P2', which is not another reserve pair"),
            'a replaces naming itself': (dict(replaces=('R2',)), "R2 replaces 'R2', which is not another reserve pair"),
            'a replaced pair also named as a pair': (
                dict(extra=[{'pair': 'R1', 'documents': [sealed_doc('r1s', 'R1'), sealed_doc('r1r', 'R1')]}]),
                'R1 is named twice: as a pair, or in two replaces'),
            'a replaced pair that never ran': (dict(r1_ran=False),
                                               'R2 replaces R1, which never ran (no report of either of its documents'),
            'a replaces that is not a list': (dict(replaces='R1'), "'R2': its replaces is not a list of reserve pair "
                                                                    "names"),
        }
        for name, (options, said) in broken.items():
            with self.subTest(name):
                try:
                    problems, out = chain(**options)
                except Exception as exc:  # noqa: BLE001 - a malformed replaces is a FAIL with its reason, never a crash
                    self.fail(f'the judge raised {type(exc).__name__} on a malformed replaces: {exc}')
                self.assertEqual((out['icd']['verdict'], out['auto_answer']['verdict']), ('FAIL', 'FAIL'))
                self.assertTrue(any(item.startswith(said) for item in out['slots']['problems']), out['slots'])
        data = bundle()  # only a reserve pair replaces a reserve pair
        data['gate_pairs'][1]['replaces'] = ['R1']
        problems, out = judged(data, None, [sealed_doc('r1s', 'R1')['cost_data']])
        self.assertEqual(out['icd']['verdict'], 'FAIL')
        self.assertIn("'P2' lists replaced pairs: only a reserve pair replaces a reserve pair", out['slots']['problems'])

    def test_each_i9_arm_is_held_to_the_test_instance(self):
        # finding M-r1-paidsafety-1: the I9 comparison names each arm's instance, held like every run's
        for comparison in (0, 1):
            for arm in (0, 1):
                with self.subTest(comparison=comparison, arm=arm):
                    data = bundle()
                    data['i9'][comparison]['instances'][arm] = dict(INSTANCE, db_name='cptstudio', instance_port=9150,
                                                                    synthetic_only=False)
                    out = judge.judge(data, final_acceptance(), self.ok)
                    self.assertEqual(out['icd']['gates']['I9']['verdict'], 'INVALID')
                    self.assertEqual((out['format_pair']['verdict'], out['icd']['verdict']), ('INVALID', 'INVALID'))
        data = bundle()
        data['i9'][0].pop('instances')
        self.assertEqual(judge.judge(data, final_acceptance(), self.ok)['icd']['verdict'], 'INVALID')

    def test_the_walk_is_held_to_the_test_instance(self):
        # findings M-r1-paidsafety-1, M-r2-repairs-3, M-r2-paid-8: I7 and A5's change of a found answer come from the
        # walk's export evidence, which names the instance it ran on (walk.cjs carries base_url into it) - the very port
        # the format pair's scored exports name, never another server in the range
        def invalid(data):
            out = judge.judge(data, final_acceptance(), self.ok)
            self.assertEqual([out['icd']['gates']['I7']['verdict'], out['auto_answer']['gates']['A5']['verdict']],
                             ['INVALID', 'INVALID'])
            self.assertEqual([out[name]['verdict'] for name in ('format_pair', 'icd', 'auto_answer')],
                             ['INVALID', 'INVALID', 'INVALID'])
            return out
        for base in ('http://127.0.0.1:9170', 'https://cpt.quillmd.com', 'http://127.0.0.1:9150', 'http://10.0.0.5:9941',
                     'https://127.0.0.1:9941', 'http://127.0.0.1:99999', 'http://127.0.0.1', None, '',
                     # another server in the range: an earlier instance left running, a preview started with --port=N
                     'http://127.0.0.1:9947', 'http://localhost:9949', 'http://[::1]:9940'):
            with self.subTest(base_url=base):
                data = bundle()
                data['walk']['base_url'] = base
                invalid(data)
        for base in ('http://localhost:9941', 'http://[::1]:9941', 'http://127.0.0.1:9941'):
            with self.subTest(base_url=base):
                data = bundle()
                data['walk']['base_url'] = base
                out = judge.judge(data, final_acceptance(), self.ok)
                self.assertEqual([out[name]['verdict'] for name in ('format_pair', 'icd', 'auto_answer')],
                                 ['PASS', 'PASS', 'PASS'])
        # the format pair's exports on 9943 and the walk on 9941: not the exports' instance; the walk on 9943 is
        moved = bundle()
        for doc in moved['format_pair']['documents']:
            doc['score_data']['instance']['instance_port'] = 9943
        with self.subTest('the exports on 9943, the walk on 9941'):
            self.assertIn('the walk did not run on the synthetic test instance the acceptance file names, at the port the '
                          'format pair\'s scored exports name (its base_url)', invalid(copy.deepcopy(moved))['invalid'][-1]['why'])
        moved['walk']['base_url'] = 'http://127.0.0.1:9943'
        self.assertEqual(judge.judge(moved, final_acceptance(), self.ok)['format_pair']['verdict'], 'PASS')
        # a file that is not walk.cjs --practice-export's evidence (a hand-made one, or the walk's own evidence)
        for schema in (None, 'cpt-studio-walk-evidence@1'):
            with self.subTest(schema=schema):
                data = bundle()
                data['walk']['schema'] = schema
                invalid(data)
        # A5's change seen on another upload than the A5 document's scored one (an INVALID attempt's path), or on none
        for encounters in (['enc-a5-attempt'], [f'enc-{FORMAT_DOCS[0]}'], [], None):
            with self.subTest(a5_encounters=encounters):
                data = bundle()
                data['walk']['a5_encounters'] = encounters
                out = judge.judge(data, final_acceptance(), self.ok)
                self.assertEqual([out['format_pair']['verdict'], out['auto_answer']['gates']['A5']['verdict']],
                                 ['FAIL', 'FAIL'])
                self.assertIn('the walk did not change a found answer on the A5 document\'s scored upload and see the new '
                              'round and the record (A5, on DEV)', out['format_pair']['why'])

    def test_i9_is_one_comparison_per_committed_format_document(self):
        # finding M-r1-paidsafety-3: each comparison names its document's scored encounter and its own checker arm
        def a5_twice(data):
            data['format_pair']['documents'] = [data['format_pair']['documents'][1],
                                                copy.deepcopy(data['format_pair']['documents'][1])]
        cases = {
            'one comparison given twice': lambda data: data.update(i9=[data['i9'][0], copy.deepcopy(data['i9'][0])]),
            'three comparisons': lambda data: data['i9'].append(copy.deepcopy(data['i9'][1])),
            'the format pair as the A5 document twice': a5_twice,
            'the A5 document alone': lambda data: data['format_pair']['documents'].pop(0),
            'a checker arm that is its on arm': lambda data: data['i9'][0].update(
                checker_encounter=data['i9'][0]['on_encounter']),
            'a checker arm the ledger does not hold': lambda data: data['i9'][1].update(checker_encounter='enc-other'),
            'an on arm reported as its checker arm too': lambda data: (
                data['i9'][0].update(checker_encounter=data['i9'][0]['on_encounter']),
                data['ledger'].append(dict(data['format_pair']['documents'][0]['cost_data'], arm='checker'))),
            'the other document\'s checker arm': lambda data: data['i9'][1].update(
                checker_encounter=data['i9'][0]['checker_encounter']),
            'an arm coded in another mode': lambda data: data['i9'][0].update(modes=['on', 'on']),
            'an on arm that is not the scored encounter': lambda data: data['i9'][0].update(on_encounter='enc-x'),
        }
        for name, change in cases.items():
            with self.subTest(name):
                data = bundle()
                change(data)
                out = judge.judge(data, final_acceptance(), self.ok)
                self.assertEqual(out['icd']['gates']['I9']['verdict'], 'FAIL', out['icd']['gates']['I9'])
                self.assertEqual(out['icd']['verdict'], 'FAIL')
        for change in (a5_twice, cases['the A5 document alone']):
            data = bundle()
            change(data)
            out = judge.judge(data, final_acceptance(), self.ok)
            self.assertIn('the format pair is not its two committed documents, each once', out['format_pair']['why'])
        data = bundle()
        data['i9'] = data['i9'][:1]  # one comparison: the measurement is two, one per committed format document
        self.assertIn('run on both format documents, each once',
                      judge.judge(data, final_acceptance(), self.ok)['icd']['gates']['I9']['rows'])

    def test_a4_needs_a_clean_leak_scan_after_the_program(self):
        # finding M-r1-falsegreen-6: leak_scan.py's result is an input A4 requires, made after the last paid run
        cases = {
            'no leak scan named': lambda data: data.update(leak_scans=[]),
            'a leak found': lambda data: data['leak_scans'][0].update(leaks=1, hits=[{'surface': 's1', 'count': 1}]),
            'a surface unread': lambda data: data['leak_scans'][0].update(unread=[{'surface': 's1', 'why': 'missing'}]),
            'no surface read': lambda data: data['leak_scans'][0].update(surfaces=[]),
            'no secret looked for': lambda data: data['leak_scans'][0].update(secrets=0),
            'not a leak scan': lambda data: data['leak_scans'][0].update(schema='cpt-studio-eval-score@1'),
            'made before the last gate run': lambda data: data['leak_scans'][0].update(
                scanned_at='2026-12-01T09:59:00+00:00'),
            'naming no time': lambda data: data['leak_scans'][0].pop('scanned_at'),
            'a second scan that found one': lambda data: data['leak_scans'].append(dict(clean_scan(), leaks=2)),
            # finding M-r2-repairs-6: a scan of the sealed canaries (their file's sha256, committed before the first send)
            'a scan of other canaries (a DEV file)': lambda data: data['leak_scans'][0].update(canaries_sha256='0' * 64),
            'a scan naming no canaries file': lambda data: data['leak_scans'][0].pop('canaries_sha256'),
            'a second scan of other canaries': lambda data: data['leak_scans'].append(
                dict(clean_scan(), canaries_sha256='1' * 64)),
            # findings M-r2-repairs-6, M-r2-paid-6: after the program's LAST paid run - the ledger's and every named
            # document's, never the named gate documents' alone
            'a checker arm run again after the scan, in the ledger': lambda data: data['ledger'].append(dict(
                arm_report(FORMAT_DOCS[0], 'checker', '2026-12-02T11:45:00+00:00'), encounter='enc-late')),
            'a reserve pair run after the scan, in the ledger alone': lambda data: data['ledger'].extend(
                dict(sealed_doc(name, 'R1')['cost_data'], runs=ledger_runs(name, '2026-12-02T12:30:00+00:00', sealed=True))
                for name in ('r1s', 'r1r')),
            'the A5 document named from a re-run after the scan': lambda data: data['format_pair']['documents'][1][
                'cost_data'].update(runs=ledger_runs(FORMAT_DOCS[1], '2026-12-02T12:30:00+00:00', sealed=False)),
        }
        for name, change in cases.items():
            with self.subTest(name):
                data = bundle()
                change(data)
                out = judge.judge(data, final_acceptance(), self.ok)
                self.assertEqual(out['auto_answer']['gates']['A4']['verdict'], 'FAIL', out['auto_answer']['gates']['A4'])
                self.assertEqual(out['auto_answer']['verdict'], 'FAIL')
        acceptance = final_acceptance()
        acceptance['gate']['canaries_sha256'] = 'LEAD'  # never filled in: no scan can be shown of the sealed canaries
        self.assertEqual(judge.judge(bundle(), acceptance, self.ok)['auto_answer']['gates']['A4']['verdict'], 'FAIL')
        data = bundle()  # the late re-run with a scan after it: a pass
        cases['a reserve pair run after the scan, in the ledger alone'](data)
        data['leak_scans'].append(clean_scan('2026-12-02T13:00:00+00:00'))
        self.assertEqual(judge.judge(data, final_acceptance(), self.ok)['auto_answer']['gates']['A4']['verdict'], 'PASS')
        data = bundle()  # no gate run names a time, the format arms do: never shown after the program (fail closed)
        for doc in judge._named_documents(data):
            if doc['pair'] != 'FORMAT':
                for run_ in doc['cost_data']['runs']:
                    run_['started_at'] = None
        a4 = judge.judge(data, final_acceptance(), self.ok)['auto_answer']['gates']['A4']
        self.assertEqual(a4['verdict'], 'FAIL')
        self.assertIn("no time is known for the program's last paid run, so no leak scan can be shown after it", a4['rows'])

    def test_the_gate_pairs_are_the_committed_slots(self):
        # findings M-r1-falsegreen-3, M-r1-paidsafety-2: each committed slot once, in the committed order; a reserve
        # pair only whole, named, recorded, and in place of a pair that ran
        def docs(data):
            return {doc['doc_id']: doc for pair in data['gate_pairs'] for doc in pair['documents']}

        def pairs(*names):
            def change(data):
                found = docs(data)
                found.update({name: sealed_doc(name, None) for name in RESERVE_KINDS})
                chosen = []
                for label, short, realistic in names:
                    chosen.append({'pair': label, 'documents': [copy.deepcopy(found[short]),
                                                                copy.deepcopy(found[realistic])]})
                    for doc in chosen[-1]['documents']:
                        doc['pair'] = doc['cost_data']['pair'] = label
                data['gate_pairs'] = chosen
                data['ledger'] += [doc['cost_data'] for pair in chosen for doc in pair['documents']
                                   if doc['doc_id'] in RESERVE_KINDS and doc['cost_data'] not in data['ledger']]
                data['throughput'] = report.summary(data['ledger'])
            return change

        def forget_p2(data):  # P2's documents never ran: no report of theirs in the ledger
            data['ledger'] = [item for item in data['ledger'] if item.get('pair') != 'P2']

        def forget(data, doc_id):  # one document never sent: no report of it in the ledger
            data['ledger'] = [item for item in data['ledger'] if item.get('doc_id') != doc_id]
        failing = {
            'P1 three times': pairs(('P1', 'p1s', 'p1r'), ('P1', 'p1s', 'p1r'), ('P1', 'p1s', 'p1r')),
            'P2 listed again as P3': pairs(('P1', 'p1s', 'p1r'), ('P2', 'p2s', 'p2r'), ('P3', 'p2s', 'p2r')),
            'P1 repeated as P3': pairs(('P1', 'p1s', 'p1r'), ('P2', 'p2s', 'p2r'), ('P3', 'p1s', 'p1r')),
            'P3 as its short document twice': pairs(('P1', 'p1s', 'p1r'), ('P2', 'p2s', 'p2r'), ('P3', 'p3s', 'p3s')),
            'a lone reserve document in P3': pairs(('P1', 'p1s', 'p1r'), ('P2', 'p2s', 'p2r'), ('P3', 'p3s', 'r1r')),
            'R1 unnamed in P3\'s place': pairs(('P1', 'p1s', 'p1r'), ('P2', 'p2s', 'p2r'), ('P3', 'r1s', 'r1r')),
            'the order reversed': pairs(('P3', 'p3s', 'p3r'), ('P2', 'p2s', 'p2r'), ('P1', 'p1s', 'p1r')),
            'a reserve pair named twice': pairs(('P1', 'p1s', 'p1r'), ('R1', 'r1s', 'r1r'), ('R1', 'r1s', 'r1r')),
            'a gate pair after the order': pairs(('P1', 'p1s', 'p1r'), ('P2', 'p2s', 'p2r'), ('P3', 'p3s', 'p3r'),
                                                 ('P1', 'p1s', 'p1r')),
            'R1 in place of P2, which never ran': lambda data: (
                pairs(('P1', 'p1s', 'p1r'), ('R1', 'r1s', 'r1r'), ('P3', 'p3s', 'p3r'))(data), forget_p2(data)),
        }
        for name, change in failing.items():
            with self.subTest(name):
                data = bundle()
                change(data)
                out = judge.judge(data, final_acceptance(), self.ok)
                self.assertEqual((out['icd']['verdict'], out['auto_answer']['verdict']), ('FAIL', 'FAIL'))
                self.assertTrue(out['icd']['note'].startswith('not the committed slots: '), out['icd']['note'])
                self.assertTrue(out['slots']['problems'])
        passing = {
            'as committed': (lambda data: None, []),
            'R1 whole in place of P2, which ran': (
                pairs(('P1', 'p1s', 'p1r'), ('R1', 'r1s', 'r1r'), ('P3', 'p3s', 'p3r')), ['R1 in place of P2']),
            # finding M-r2-repairs-2: a pair stopped after its first document on a critical or high row is replaced
            # without its second (8.4 steps 1, 4 and 5)
            'R1 in place of P2, stopped after p2s (p2r never sent)': (lambda data: (
                pairs(('P1', 'p1s', 'p1r'), ('R1', 'r1s', 'r1r'), ('P3', 'p3s', 'p3r'))(data), forget(data, 'p2r')),
                ['R1 in place of P2']),
            'R1 in place of P2, stopped after p2r (p2s never sent)': (lambda data: (
                pairs(('P1', 'p1s', 'p1r'), ('R1', 'r1s', 'r1r'), ('P3', 'p3s', 'p3r'))(data), forget(data, 'p2s')),
                ['R1 in place of P2']),
            'a reserve pair after the order': (
                pairs(('P1', 'p1s', 'p1r'), ('P2', 'p2s', 'p2r'), ('P3', 'p3s', 'p3r'), ('R2', 'r2s', 'r2r')), []),
            'a pair\'s documents in the other order': (
                pairs(('P1', 'p1r', 'p1s'), ('P2', 'p2s', 'p2r'), ('P3', 'p3s', 'p3r')), []),
        }
        for name, (change, replaced) in passing.items():
            with self.subTest(name):
                data = bundle()
                change(data)
                out = judge.judge(data, final_acceptance(), self.ok)
                self.assertEqual((out['icd']['verdict'], out['auto_answer']['verdict']), ('PASS', 'PASS'), out['slots'])
                self.assertEqual(out['slots'], {'problems': [], 'replaced': replaced, 'stopped': []})
        acceptance = final_acceptance()
        acceptance['gate']['pairs']['P3'] = {'short': 'LEAD', 'realistic': 'LEAD'}  # a slot never filled in
        self.assertEqual(judge.judge(bundle(), acceptance, self.ok)['icd']['verdict'], 'FAIL')
        acceptance = final_acceptance()  # a reserve pair committed with a gate pair's documents: never judged twice
        acceptance['gate']['reserve']['R2'] = {'short': 'p1s', 'realistic': 'p1r'}
        data = bundle()
        pairs(('P1', 'p1s', 'p1r'), ('P2', 'p2s', 'p2r'), ('P3', 'p3s', 'p3r'), ('R2', 'p1s', 'p1r'))(data)
        out = judge.judge(data, acceptance, self.ok)
        self.assertEqual((out['icd']['verdict'], out['slots']['problems']),
                         ('FAIL', ["'p1s' is judged twice", "'p1r' is judged twice"]))

    def test_the_exit_status_reads_the_format_pair(self):
        # findings M-r1-falsegreen-1, M-r1-paidsafety-1: exit 0 only when the format pair is PASS too (D-X-77 (2))
        def exit_of(data):
            with mock.patch.object(judge, 'load_bundle', return_value=(data, final_acceptance(), Path('a.json'), '/r')), \
                    mock.patch.object(judge, 'acceptance_provenance', return_value={'ok': True}), \
                    contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                return judge.main(['judge', '--input', 'unused.json'])
        self.assertEqual(exit_of(bundle()), 0)
        data = bundle()
        data['format_pair']['documents'][1]['score_data']['rows'] = [row('citation_index_mismatch', 'r1')]
        out = judge.judge(data, final_acceptance(), self.ok)
        self.assertEqual([out[name]['verdict'] for name in ('format_pair', 'icd', 'auto_answer')], ['FAIL', 'PASS', 'PASS'])
        self.assertEqual(exit_of(data), 1)
        data = bundle()
        data['walk']['a5_found_answer_changed'] = False
        self.assertEqual(exit_of(data), 1)

    def test_the_money_is_the_ledger_s_and_held_to_the_ceiling(self):
        # finding M-r2-paid-2 (R3-20: "judged PASS ... within $20 spent"; D436, D-X-77 (5)): the verdict's money is the
        # ledger's own, the exit is 1 past the ceiling whatever the gates, and a throughput report that is not the
        # ledger's is never passed on to the owner
        def exit_of(data):
            said = io.StringIO()
            with mock.patch.object(judge, 'load_bundle', return_value=(data, final_acceptance(), Path('a.json'), '/r')), \
                    mock.patch.object(judge, 'acceptance_provenance', return_value={'ok': True}), \
                    contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(said):
                return judge.main(['judge', '--input', 'unused.json']), said.getvalue()
        out = judge.judge(bundle(), final_acceptance(), self.ok)
        self.assertEqual(out['stop_rule_inputs'], {'running_total_usd': '15.00', 'costliest_round_usd': '0.60',
                                                   'ceiling_usd': '20.00', 'within_ceiling': True})
        for held, total, within, code in (('7.01', '20.51', False, 1), ('6.50', '20.00', True, 0)):
            with self.subTest(p3r_held=held):
                data = bundle()
                gate_doc(data, 'p3r')['cost_data']['held_usd'] = held  # the ledger's report of it too: one object
                stale = dict(data['throughput'])
                verdict = judge.judge(data, final_acceptance(), self.ok)
                self.assertEqual((verdict['stop_rule_inputs']['running_total_usd'],
                                  verdict['stop_rule_inputs']['within_ceiling']), (total, within))
                self.assertEqual(Decimal(verdict['stop_rule_inputs']['running_total_usd']),
                                 report.running_total(data['ledger']))
                self.assertEqual([verdict[name]['verdict'] for name in ('format_pair', 'icd', 'auto_answer')],
                                 ['PASS', 'PASS', 'PASS'])  # the gates are judged as they are
                code_, said = exit_of(data)  # its throughput written before the last upload: refused, nothing judged
                self.assertEqual(code_, 2)
                self.assertIn('the throughput report is not report.py summary over this ledger (running_total_usd differ)',
                              said)
                data['throughput'] = report.summary(data['ledger'])
                self.assertNotEqual(data['throughput'], stale)
                code_, said = exit_of(data)
                self.assertEqual(code_, code, said)
                self.assertEqual('past the $20.00 ceiling' in said, not within, said)
        data = bundle()
        data['throughput']['measured_documents'] = sorted(SEALED)[:-1]  # a document left out of what the owner is told
        self.assertEqual(judge.throughput_problems(data, data['ledger']),
                         ['the throughput report is not report.py summary over this ledger (measured_documents differ): '
                          'run summary again after the last upload'])

    def test_the_structural_pairs_uploads_are_judged_nowhere_and_counted_in_the_money(self):
        # money-0: a ledger holding D-X-92's structural pair is judged - its uploads are neither sealed nor format
        # documents, so nothing holds them to a score - and the stop rule's money counts them
        acceptance = final_acceptance()
        acceptance.setdefault('structural', {}).setdefault('pairs', {})['S1'] = {
            'neurosurgery': 'neuro-structural-1', 'orthopedic-surgery': 'ortho-structural-1'}
        data = bundle()
        for doc_id, held in (('neuro-structural-1', '2.50'), ('ortho-structural-1', '3.00')):
            data['ledger'].append({'schema': report.DOCUMENT_SCHEMA, 'doc_id': doc_id, 'encounter': f'enc-{doc_id}',
                                   'pair': 'S1', 'arm': 'on', 'invalid': [], 'uploaded_at': '2026-12-01T12:00:00+00:00',
                                   'held_usd': held, 'minutes_to_final': 2.0,
                                   'rounds': [{'number': 1, 'held_usd': held, 'automatic': False, 'icd10': 'on'}],
                                   'instance': dict(INSTANCE), 'runs': ledger_runs(doc_id, '2026-12-01T12:00:00+00:00',
                                                                                   sealed=False)})
        data['throughput'] = report.summary(data['ledger'])
        self.assertEqual(judge.input_problems(data, acceptance), [])
        out = judge.judge(data, acceptance, self.ok)
        self.assertEqual(out['stop_rule_inputs']['running_total_usd'], '20.50')
        self.assertIs(out['stop_rule_inputs']['within_ceiling'], False)  # past the $20: the money the pair spent counts

    def test_the_first_send_is_read_from_the_whole_ledger(self):
        # findings M-r1-falsegreen-2, M-r1-paidsafety-4: every pair, arm and attempt, never only the documents named
        data = bundle()
        self.assertEqual(judge.first_send(data), '2026-12-01T07:00:00+00:00')  # the format pair's flags-off arm
        data['ledger'].append(dict(arm_report(FORMAT_DOCS[1], 'on', '2026-12-01T06:00:00+00:00'),
                                   encounter='enc-attempt', invalid=['cost_mismatch']))  # an INVALID attempt, re-run
        self.assertEqual(judge.first_send(data), '2026-12-01T06:00:00+00:00')
        data = bundle()
        data['i9'][1]['measured_at'] = '2026-12-01T05:00:00+00:00'  # an I9 arm's end: a paid round before it
        self.assertEqual(judge.first_send(data), '2026-12-01T05:00:00+00:00')
        data = bundle()
        for report_ in data['ledger'] + [doc['cost_data'] for doc in judge._named_documents(data)]:
            report_['runs'] = [{'started_at': None}]
        for item in data['i9']:
            item['measured_at'] = None
        self.assertIsNone(judge.first_send(data))

    def test_the_input_is_held_to_its_ledger(self):
        # findings M-r1-falsegreen-2, M-r1-paidsafety-4: every named cost report is one of the ledger's, and the ledger
        # holds both format documents' three arms
        self.assertEqual(judge.input_problems(bundle(), final_acceptance()), [])
        data = bundle()
        gate_doc(data, 'p2r')['cost_data'] = dict(gate_doc(data, 'p2r')['cost_data'], invalid=[])  # a copy, edited
        gate_doc(data, 'p2r')['cost_data']['runs'] = [{'started_at': '2026-12-01T10:05:00+00:00'}]
        problems = judge.input_problems(data, final_acceptance())  # and the ledger's own report of p2r judged nowhere
        self.assertEqual(problems[0], "p2r: its cost report is not one of the ledger's reports")
        self.assertTrue(problems[1].startswith('p2r (P2 on, upload enc-p2r): the ledger holds it, the input judges it '
                                               'nowhere'), problems)
        for arm in ('off', 'on', 'checker'):
            with self.subTest(arm=arm):
                data = bundle()
                data['ledger'] = [item for item in data['ledger']
                                  if not (item.get('pair') == 'FORMAT' and item.get('arm') == arm)]
                problems = judge.input_problems(data, final_acceptance())
                self.assertIn(f'the ledger holds no FORMAT {arm} report of {FORMAT_DOCS[0]}', problems)


class OwnerToldTests(unittest.TestCase):
    """decisions-2 Q8: owner_told names, for each of I8, I9 and A8, the DECISIONS rows {decision, at, words_sha256}
    read from DECISIONS.md by number; the judge holds every row to DECISIONS.md and to the time of what it reports."""
    ok = {'ok': True}

    def verdicts(self, data):
        out = judge.judge(data, final_acceptance(), self.ok)
        return {'I8': out['icd']['gates']['I8']['verdict'], 'I9': out['icd']['gates']['I9']['verdict'],
                'A8': out['auto_answer']['gates']['A8']['verdict']}

    def test_the_rows_are_read_by_number_with_their_bounds(self):
        rows = judge.decision_rows(TOLD_DECISIONS)
        # a level-3 heading stays in the row; the trailing blank lines go; the next level-2 heading ends it
        self.assertEqual(rows['D902'], [{'at': datetime(2026, 12, 2, 12, 0, tzinfo=timezone.utc),
                                         'words_sha256': hashlib.sha256(D902_WORDS.encode('utf-8')).hexdigest()}])
        # D904 is an older list item, not a numbered row; '## D9020' is its own number, never a second D902
        self.assertEqual(sorted(rows), ['D901', 'D902', 'D9020', 'D903'])
        self.assertEqual(len(rows['D902']), 1)
        self.assertIsNone(rows['D903'][0]['at'])  # '~12:30Z' is no exact time
        self.assertEqual(rows['D901'][0]['at'], datetime(2026, 12, 1, 9, 30, tzinfo=timezone.utc))

    def test_a_telling_after_what_it_reports_passes_and_names_its_rows(self):
        self.assertEqual(self.verdicts(bundle()), {'I8': 'PASS', 'I9': 'PASS', 'A8': 'PASS'})
        out = judge.judge(bundle(), final_acceptance(), self.ok)
        self.assertEqual(out['owner_told']['I8']['told'], [{'decision': 'D902', 'at': '2026-12-02T12:00:00Z'}])
        self.assertEqual(out['owner_told']['I9']['problems'], [])
        self.assertNotIn('I8 and A8', json.dumps(out))  # numbers, times and reasons: never a row's words

    def test_each_way_a_telling_is_not_shown(self):
        def heading_without_time(data):
            data['owner_told']['A8'] = [{'decision': 'D903', 'at': '2026-12-02T12:30:00Z',
                                         'words_sha256': data['decisions']['D903'][0]['words_sha256']}]
        cases = {
            'no row named': (lambda data: data['owner_told'].update(I9=[]), 'I9'),
            'DECISIONS.md not read': (lambda data: data.update(decisions=None), 'I8'),
            'a number DECISIONS.md does not hold': (lambda data: data['owner_told']['A8'][0].update(decision='D999'), 'A8'),
            'a number written there twice': (lambda data: data['decisions'].update(D902=data['decisions']['D902'] * 2),
                                             'I8'),
            'the words changed after the row was named': (
                lambda data: data['owner_told']['I8'][0].update(words_sha256='0' * 64), 'I8'),
            'not 64 hex characters': (lambda data: data['owner_told']['I8'][0].update(words_sha256='ABC'), 'I8'),
            'a time other than the heading\'s': (
                lambda data: data['owner_told']['I9'][0].update(at='2026-12-01T09:31:00Z'), 'I9'),
            'a time without its zone': (lambda data: data['owner_told']['I9'][0].update(at='2026-12-01T09:30:00'), 'I9'),
            'a heading with no exact time': (heading_without_time, 'A8'),
            'a number not of the form Dnnn': (lambda data: data['owner_told']['I8'][0].update(decision='D0902'), 'I8'),
            'told before the last gate run ended': (
                lambda data: gate_doc(data, 'p3r')['cost_data']['runs'][0].update(started_at='2026-12-02T11:00:00+00:00',
                                                                                  seconds=7200), 'A8'),
            'told before the I9 comparisons were measured': (
                lambda data: data['i9'][0].update(measured_at='2026-12-01T09:45:00+00:00'), 'I9'),
            'an I9 comparison that names no time': (lambda data: data['i9'][1].pop('measured_at'), 'I9'),
            'no gate run with a time': (lambda data: [doc['cost_data'].update(runs=[{}]) for pair in data['gate_pairs']
                                                      for doc in pair['documents']], 'I8'),
        }
        for name, (change, gate) in cases.items():
            with self.subTest(name):
                data = bundle()
                change(data)
                self.assertEqual(self.verdicts(data)[gate], 'FAIL')
                out = judge.judge(data, final_acceptance(), self.ok)
                self.assertEqual(out['auto_answer' if gate == 'A8' else 'icd']['verdict'], 'FAIL')

    def test_a_run_s_seconds_count_toward_its_end(self):
        data = bundle()
        gate_doc(data, 'p3r')['cost_data']['runs'][0].update(started_at='2026-12-02T11:00:00+00:00')
        self.assertEqual(self.verdicts(data), {'I8': 'PASS', 'I9': 'PASS', 'A8': 'PASS'})  # began before, no length
        gate_doc(data, 'p3r')['cost_data']['runs'][0].update(seconds=7200)  # ended 13:00, after the 12:00 telling
        self.assertEqual(self.verdicts(data), {'I8': 'FAIL', 'I9': 'PASS', 'A8': 'FAIL'})

    def test_a_row_stands_only_for_the_gate_it_is_named_for(self):
        data = bundle()
        data['owner_told'].pop('A8')
        self.assertEqual(self.verdicts(data), {'I8': 'PASS', 'I9': 'PASS', 'A8': 'FAIL'})
        data = bundle()
        data['owner_told'] = [told_row('D902'), told_row('D901')]  # a bare list names no gate
        self.assertEqual(self.verdicts(data), {'I8': 'FAIL', 'I9': 'FAIL', 'A8': 'FAIL'})
        out = judge.judge(data, final_acceptance(), self.ok)
        self.assertIn('bare list', out['owner_told']['I9']['problems'][0])

    def test_told_reads_each_row_by_number_and_refuses_what_it_cannot_hold(self):
        self.assertEqual(judge.told_rows(TOLD_DECISIONS, ['D902', 'D901']), [told_row('D902'), told_row('D901')])
        for numbers in (['D903'], ['D999'], ['902'], ['D0902'], ['D904']):
            with self.subTest(numbers), self.assertRaises(judge.JudgeInputError):
                judge.told_rows(TOLD_DECISIONS, numbers)
        with self.assertRaises(judge.JudgeInputError):
            judge.told_rows(TOLD_DECISIONS + '\n## D901 — 2026-12-04T09:00:00Z — again (synthetic)\n', ['D901'])
        with tempfile.TemporaryDirectory(prefix='laneM_told_') as folder:
            path = Path(folder) / 'DECISIONS.md'
            path.write_text(TOLD_DECISIONS, encoding='utf-8')
            printed = io.StringIO()
            with contextlib.redirect_stdout(printed):
                self.assertEqual(judge.main(['told', '--decisions', str(path), 'D902']), 0)
            self.assertEqual(json.loads(printed.getvalue()), [told_row('D902')])
            self.assertNotIn('I8 and A8', printed.getvalue())
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(judge.main(['told', '--decisions', str(path), 'D903']), 2)

    def test_the_input_names_decisions_md_and_the_rows_keyed_by_gate(self):
        with tempfile.TemporaryDirectory(prefix='laneM_told_') as folder:
            base = Path(folder)
            (base / 'DECISIONS.md').write_text(TOLD_DECISIONS, encoding='utf-8')
            (base / 'acceptance.json').write_text(json.dumps(final_acceptance()), encoding='utf-8')
            named = {'I8': [told_row('D902')], 'I9': [told_row('D901')], 'A8': [told_row('D902')]}
            report.init_ledger(base / 'ledger')
            (base / 'ledger' / 'one.json').write_text(json.dumps(arm_report(FORMAT_DOCS[0], 'off', '2026-12-01T07:00:00Z')),
                                                      encoding='utf-8')
            (base / 'input.json').write_text(json.dumps({
                'schema': judge.INPUT_SCHEMA, 'acceptance': 'acceptance.json', 'repo': str(base),
                'decisions': 'DECISIONS.md', 'owner_told': named, 'ledger': 'ledger'}), encoding='utf-8')
            data, _, _, _ = judge.load_bundle(base / 'input.json')
            self.assertEqual(data['owner_told'], named)
            self.assertEqual(data['decisions'], judge.decision_rows(TOLD_DECISIONS))
            self.assertEqual(data['ledger'], [arm_report(FORMAT_DOCS[0], 'off', '2026-12-01T07:00:00Z')])
            (base / 'input.json').write_text(json.dumps({'schema': judge.INPUT_SCHEMA, 'acceptance': 'acceptance.json',
                                                         'owner_told': named, 'ledger': 'ledger'}), encoding='utf-8')
            self.assertIsNone(judge.load_bundle(base / 'input.json')[0]['decisions'])
            # findings M-r1-falsegreen-2, M-r1-paidsafety-4, M-r2-paid-3: no ledger named, none there, an empty one, or a
            # folder report.py init did not make: nothing judged
            report.init_ledger(base / 'empty')
            (base / 'stray').mkdir()
            (base / 'stray' / 'one.json').write_text(json.dumps(arm_report(FORMAT_DOCS[0], 'off', '2026-12-01T07:00:00Z')),
                                                     encoding='utf-8')
            for ledger in (None, 'no-such-folder', 'empty', 'stray', '.'):
                with self.subTest(ledger=ledger):
                    spec = {'schema': judge.INPUT_SCHEMA, 'acceptance': 'acceptance.json', 'owner_told': named}
                    if ledger is not None:
                        spec['ledger'] = ledger
                    (base / 'input.json').write_text(json.dumps(spec), encoding='utf-8')
                    with self.assertRaises(judge.JudgeInputError):
                        judge.load_bundle(base / 'input.json')


class AcceptanceProvenanceTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(prefix='laneM_eval_git_')
        self.repo = Path(self.folder.name)
        self.env = {'PATH': os.environ.get('PATH', '/usr/bin:/bin'), 'HOME': self.folder.name,
                    'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': os.devnull}
        self.git('init', '-q')
        self.path = self.repo / 'acceptance-r3.json'
        self.write(final_acceptance())
        self.commit('2026-12-01T09:00:00+00:00')

    def tearDown(self):
        self.folder.cleanup()

    def git(self, *args, when=None):
        env = dict(self.env)
        if when:
            env.update(GIT_AUTHOR_DATE=when, GIT_COMMITTER_DATE=when)
        subprocess.run(['git', '-c', 'user.name=lane-m-test', '-c', 'user.email=lane-m-test@example.invalid',
                        '-c', 'core.hooksPath=/dev/null', '-c', 'commit.gpgsign=false', *args],
                       cwd=self.repo, env=env, check=True, capture_output=True, timeout=30)

    def write(self, value):
        self.path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')

    def commit(self, when):
        self.git('add', 'acceptance-r3.json')
        self.git('commit', '-q', '-m', 'acceptance', when=when)

    def provenance(self, first_send='2026-12-01T10:00:00+00:00'):
        with mock.patch.dict(os.environ, self.env):
            return judge.acceptance_provenance(self.path, self.repo, first_send)

    def test_final_committed_and_before_the_first_send(self):
        out = self.provenance()
        self.assertTrue(out['ok'], out)
        self.assertEqual(out['sha256'], hashlib.sha256(self.path.read_bytes()).hexdigest())

    def test_committed_after_the_first_send(self):
        self.assertFalse(self.provenance('2026-12-01T08:00:00+00:00')['ok'])

    def test_no_paid_send_with_a_time_is_never_ok(self):
        # finding M-r1-falsegreen-2: nothing then shows the commit came before the first paid send
        for first_send in (None, '', '2026-12-01T10:00:00', 'not a time'):
            with self.subTest(first_send=first_send):
                out = self.provenance(first_send)
                self.assertFalse(out['ok'])
                self.assertIn('no paid send carries a time', out['why'] or '')

    def test_changed_after_its_commit(self):
        value = final_acceptance()
        value['paid']['ceiling_usd'] = '25.00'
        self.write(value)
        self.assertEqual(self.provenance()['why'], 'the acceptance file differs from its commit')

    def test_a_draft_is_never_judged(self):
        value = final_acceptance()
        value['status'] = 'draft'
        self.write(value)
        self.commit('2026-12-01T09:30:00+00:00')
        out = self.provenance()
        self.assertFalse(out['ok'])  # X-6: a draft judged reads ok with no reason, an assertion here, never a TypeError
        self.assertIn('draft', out['why'] or '')

    def test_an_untracked_file(self):
        other = self.repo / 'other.json'
        other.write_text(json.dumps(final_acceptance()), encoding='utf-8')
        with mock.patch.dict(os.environ, self.env):
            self.assertFalse(judge.acceptance_provenance(other, self.repo, '2026-12-01T10:00:00+00:00')['ok'])

    def test_never_the_shared_deploy_tree(self):
        out = judge.acceptance_provenance(self.path, Path('/opt/meddoc-pro'), '2026-12-01T10:00:00+00:00')
        self.assertEqual(out['why'], 'never the shared deploy tree: name the integrated worktree')

    def test_the_lane_s_own_file_is_a_draft(self):
        acceptance = json.loads((EVAL / 'acceptance-r3.json').read_text(encoding='utf-8'))
        self.assertEqual(acceptance['schema'], judge.ACCEPTANCE_SCHEMA)
        self.assertEqual(acceptance['status'], 'draft')
        self.assertEqual(acceptance['paid']['ceiling_usd'], '20.00')
        self.assertEqual(acceptance['auto_answer']['coverage_kinds'], list(score.COVERAGE_KINDS))


class ProgramCommandTests(unittest.TestCase):
    """``judge.py judge`` end to end over a temporary repository (findings M-r1-falsegreen-2, M-r1-paidsafety-4): the
    first paid send is read from the ledger - every pair, arm and attempt - so an acceptance file committed after it is
    refused whatever the input names; an input that is not its ledger's is refused before anything is judged."""

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(prefix='laneM_judge_cli_')
        self.base = Path(self.folder.name)
        self.repo = self.base / 'repo'
        self.repo.mkdir()
        self.env = {'PATH': os.environ.get('PATH', '/usr/bin:/bin'), 'HOME': self.folder.name,
                    'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': os.devnull}
        self.git('init', '-q')

    def tearDown(self):
        self.folder.cleanup()

    def git(self, *args, when=None):
        env = dict(self.env)
        if when:
            env.update(GIT_AUTHOR_DATE=when, GIT_COMMITTER_DATE=when)
        subprocess.run(['git', '-c', 'user.name=lane-m-test', '-c', 'user.email=lane-m-test@example.invalid',
                        '-c', 'core.hooksPath=/dev/null', '-c', 'commit.gpgsign=false', *args],
                       cwd=self.repo, env=env, check=True, capture_output=True, timeout=30)

    def program(self, committed, data=None, *, ledger_extra=(), named_format=True, ledger=True, attempts=(),
                acceptance=None):
        """The whole program written out as the lead assembles it: the acceptance file committed at ``committed``, each
        document's score, cost and key check, the ledger (made by report.py init; ``ledger_extra`` added), the walk,
        the I9 comparisons, the leak scan, the throughput report (report.py summary over that ledger), DECISIONS.md, the
        told rows and any INVALID attempts named whole. Returns the input's path."""
        data = data or bundle()
        (self.repo / 'acceptance-r3.json').write_text(json.dumps(acceptance or final_acceptance(), indent=2) + '\n',
                                                      encoding='utf-8')
        self.git('add', 'acceptance-r3.json')
        self.git('commit', '-q', '-m', 'acceptance', when=committed)
        folder = report.init_ledger(self.base / 'ledger')
        for index, item in enumerate(data['ledger'] + list(ledger_extra)):
            (folder / f'{index:02d}.json').write_text(json.dumps(item), encoding='utf-8')
        data['throughput'] = report.summary(data['ledger'] + list(ledger_extra))

        def write(name, value):
            (self.base / name).write_text(json.dumps(value), encoding='utf-8')
            return name

        def documents(items, prefix=''):
            return [{'doc_id': doc['doc_id'], 'score': write(f"{prefix}{doc['doc_id']}.score.json", doc['score_data']),
                     'cost': write(f"{prefix}{doc['doc_id']}.cost.json", doc['cost_data']),
                     'key_check': write(f"{prefix}{doc['doc_id']}.check.json", doc['key_check_data'])} for doc in items]
        (self.base / 'DECISIONS.md').write_text(TOLD_DECISIONS, encoding='utf-8')
        spec = {'schema': judge.INPUT_SCHEMA, 'acceptance': str(self.repo / 'acceptance-r3.json'), 'repo': str(self.repo),
                'format_pair': {'documents': documents(data['format_pair']['documents']) if named_format else [],
                                'walk': write('walk.json', data['walk']),
                                'i9': [write(f'i9-{index}.json', item) for index, item in enumerate(data['i9'])]},
                # a reserve pair's replaces (lane M repair round 3) is written as the lead writes it
                'gate_pairs': [{'pair': pair['pair'], 'documents': documents(pair['documents']),
                                **({'replaces': pair['replaces']} if 'replaces' in pair else {})}
                               for pair in data['gate_pairs']],
                'attempts': [dict(item, pair=doc['pair']) for index, doc in enumerate(attempts)
                             for item in documents([doc], f'attempt-{index}-')],
                'leak_scans': [write(f'leak-{index}.json', item) for index, item in enumerate(data['leak_scans'])],
                'throughput': write('throughput.json', data['throughput']), 'decisions': 'DECISIONS.md',
                'owner_told': data['owner_told']}
        if ledger:
            spec['ledger'] = 'ledger'
        (self.base / 'input.json').write_text(json.dumps(spec), encoding='utf-8')
        return self.base / 'input.json'

    def judged(self, path):
        said = io.StringIO()
        with mock.patch.dict(os.environ, self.env), contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(said):
            code = judge.main(['judge', '--input', str(path), '--out', str(self.base / 'verdict.json')])
        return code, said.getvalue()

    def test_a_program_committed_before_its_first_send_is_judged(self):
        code, said = self.judged(self.program('2026-12-01T06:00:00+00:00'))
        self.assertEqual(code, 0, said)
        verdict = json.loads((self.base / 'verdict.json').read_text(encoding='utf-8'))
        self.assertEqual(verdict['acceptance']['first_send_at'], '2026-12-01T07:00:00+00:00')  # the flags-off arm

    def test_committed_after_a_send_the_input_does_not_name(self):
        late = 'the acceptance file was committed after the first paid send'
        cases = {
            # the format pair's flags-off arm (07:00) is the program's first send: never a named document
            'after the flags-off arm': dict(committed='2026-12-01T07:30:00+00:00'),
            # the format pair left out of the input: its sends are still in the ledger
            'the format pair not named': dict(committed='2026-12-01T09:30:00+00:00', named_format=False),
            # an INVALID attempt re-run on a fresh upload: only the ledger keeps the attempt's send
            'an INVALID attempt only in the ledger': dict(
                committed='2026-12-01T06:45:00+00:00',
                ledger_extra=[dict(arm_report(FORMAT_DOCS[1], 'on', '2026-12-01T06:30:00+00:00'),
                                   encounter='enc-a5-attempt', invalid=['cost_mismatch'])]),
        }
        for name, case in cases.items():
            with self.subTest(name):
                self.tearDown()
                self.setUp()
                code, said = self.judged(self.program(**case))
                self.assertEqual(code, 2, said)
                self.assertIn(late, said)

    def test_no_send_with_a_time_is_refused(self):
        data = bundle()
        for item in data['ledger']:
            item['runs'] = [{'started_at': None}]
        for item in data['i9']:
            item['measured_at'] = None
        code, said = self.judged(self.program('2026-12-01T06:00:00+00:00', data))
        self.assertEqual(code, 2, said)
        self.assertIn('no paid send carries a time', said)

    def test_an_input_that_is_not_its_ledger_s_is_refused(self):
        def edited_copy(data):
            doc = gate_doc(data, 'p3s')
            doc['cost_data'] = dict(doc['cost_data'], invalid=[], runs=[{'started_at': '2026-12-01T10:30:00+00:00'}])
        def no_checker_arm(data):
            data['ledger'] = [item for item in data['ledger'] if item.get('arm') != 'checker']
        cases = {'no ledger named': (None, {'ledger': False}, 'names no ledger'),
                 'a named cost report not the ledger\'s': (edited_copy, {}, "p3s: its cost report is not one of the "
                                                                          "ledger's reports"),
                 'no checker arm in the ledger': (no_checker_arm, {}, 'the ledger holds no FORMAT checker report')}
        for name, (change, options, why) in cases.items():
            with self.subTest(name):
                self.tearDown()
                self.setUp()
                data = bundle()
                if change:
                    change(data)
                code, said = self.judged(self.program('2026-12-01T06:00:00+00:00', data, **options))
                self.assertEqual(code, 2, said)
                self.assertIn(why, said)


    def test_the_ledger_is_judged_whole(self):
        # findings M-r2-paid-0, M-r2-repairs-0, M-r2-paid-1, M-r2-paid-2 end to end: an upload of a committed document the
        # input judges nowhere is refused unless INVALID (an attempt INVALID by its key named whole is judged); an
        # INVALID checker arm, and a ledger past the ceiling, are never exit 0
        def first_of(data, **fields):
            item = copy.deepcopy(gate_doc(data, 'p3r')['cost_data'])
            item.update(encounter='enc-p3r-first', uploaded_at='2026-12-01T09:40:00+00:00',
                        runs=ledger_runs('p3r', '2026-12-01T09:40:00+00:00', sealed=True), **fields)
            return item

        def checker_mismatch(data):
            next(item for item in data['ledger'] if item['arm'] == 'checker').update(invalid=['cost_mismatch'])

        def past_ceiling(data):
            gate_doc(data, 'p3r')['cost_data']['held_usd'] = '7.01'
        data = bundle()
        attempt = copy.deepcopy(gate_doc(data, 'p3r'))
        attempt['cost_data'] = first_of(data)
        attempt['score_data']['encounter'] = 'enc-p3r-first'
        attempt['key_check_data']['keys'][0]['ok'] = False  # INVALID by its key: the cost report cannot show it
        cases = {'a valid earlier upload of p3r, named nowhere': (dict(ledger_extra=[first_of(data)]), None, 2,
                                                                   'the input judges it nowhere'),
                 'the same upload INVALID by its key, named whole': (dict(ledger_extra=[attempt['cost_data']],
                                                                          attempts=[attempt]), None, 0, 'invalid documents 0'),
                 'a checker arm whose cost is not the console\'s': ({}, checker_mismatch, 1, 'format pair INVALID'),
                 'a ledger past the $20 ceiling': ({}, past_ceiling, 1, 'spent $20.51 past the $20.00 ceiling')}
        for name, (options, change, code, why) in cases.items():
            with self.subTest(name):
                self.tearDown()
                self.setUp()
                data = bundle()
                if change:
                    change(data)
                said = self.judged(self.program('2026-12-01T06:00:00+00:00', data, **options))
                self.assertEqual(said[0], code, said[1])
                self.assertIn(why, said[1])

    def test_attempts_stopped_reserve_pairs_and_held_arms_end_to_end(self):
        # lane M repair round 3 through the real CLI, each finding's shape as the round-2 check probed it: an attempt
        # named with files that are not its upload's refuses the input (exit 2); a coverage reserve pair stopped before
        # its second document is named after P3 with its one document, and a replacement of a replacement under
        # replaces; a checker arm whose comparison is left out, and a flags-off arm reported from another instance
        # with both features on, are never exit 0
        def earlier(data, doc, when):  # a valid earlier flags-on upload of a named document, holding an invented row
            item = copy.deepcopy(doc['cost_data'])
            item.update(encounter=f"enc-{doc['doc_id']}-first", uploaded_at=when,
                        runs=ledger_runs(doc['doc_id'], when, sealed=doc['pair'] != 'FORMAT'))
            named = copy.deepcopy(doc)
            named['cost_data'] = item
            named['score_data'].update(encounter=item['encounter'], rows=[row('icd_invented', 'D2')])
            return item, named

        def attempts(change, fmt=False):
            def build(data):
                doc = data['format_pair']['documents'][1] if fmt else gate_doc(data, 'p3r')
                item, named = earlier(data, doc, '2026-12-01T07:50:00+00:00' if fmt else '2026-12-01T09:40:00+00:00')
                change(named)
                return dict(ledger_extra=[item], attempts=[named])
            return build

        def half_reserve(data):  # P2 asks no ns-03-type trap; R1 ran its short document, the ceiling stopped the second
            for doc in data['gate_pairs'][1]['documents']:
                doc['score_data']['stats']['kinds_asked'] = [
                    kind for kind in doc['score_data']['stats']['kinds_asked'] if kind != 'NS03']
            r1s = sealed_doc('r1s', 'R1')
            data['gate_pairs'].append({'pair': 'R1', 'documents': [r1s]})
            data['ledger'].append(r1s['cost_data'])
            return {}

        def chained(data):  # P2 stopped after p2s, R1 in its place stopped after r1s, R2 run whole in both places
            r2 = [sealed_doc('r2s', 'R2'), sealed_doc('r2r', 'R2')]
            r2[0]['score_data']['stats']['kinds_asked'] = ['A1', 'N3']
            r2[1]['score_data']['stats']['kinds_asked'] = ['A2', 'N4', 'NS03']
            data['gate_pairs'][1] = {'pair': 'R2', 'replaces': ['R1'], 'documents': r2}
            data['ledger'] = [item for item in data['ledger'] if (item['pair'], item['doc_id']) != ('P2', 'p2r')]
            data['ledger'] += [sealed_doc('r1s', 'R1')['cost_data']] + [doc['cost_data'] for doc in r2]
            return {}

        def comparison_left_out(data):  # the A5 document's checker arm INVALID, its I9 comparison not named
            next(item for item in data['ledger'] if item['arm'] == 'checker'
                 and item['doc_id'] == FORMAT_DOCS[1]).update(invalid=['cost_mismatch'])
            data['i9'] = data['i9'][:1]
            return {}

        def off_from_elsewhere(data):  # M-r2-paid-1's probe: report.py document over another instance's export
            export = synthetic_export()
            export['instance'].update(instance_port=9150, synthetic_only=False, release_sha='b' * 40)
            for round_ in export['encounters'][0]['rounds']:
                round_['context'].update(icd10='on', auto_answer='on')
            for run_ in export['encounters'][0]['runs']:
                run_.update(system_sha256=SYSTEMS[run_['purpose']], params=PARAMS)
            made = report.document_report(export, ENCOUNTER, doc_id=FORMAT_DOCS[0], length='short', pair='FORMAT',
                                          arm='off')
            data['ledger'] = [made if (item['doc_id'], item['arm']) == (FORMAT_DOCS[0], 'off') else item
                              for item in data['ledger']]
            return {}
        slip = 'an attempt whose files do not describe that upload'
        cases = {
            'V2 an attempt named with the judged re-run\'s score': (
                attempts(lambda doc: doc['score_data'].update(encounter='enc-p3r')), 2, slip),
            'V4 an attempt named with another document\'s score': (
                attempts(lambda doc: doc['score_data'].update(doc_id='p3s')), 2, slip),
            'V6 an attempt named under another pair': (attempts(lambda doc: doc.update(pair='P2')), 2, slip),
            'V7 the A5 document\'s earlier upload named with the other format document\'s score': (
                attempts(lambda doc: doc['score_data'].update(doc_id=FORMAT_DOCS[0]), fmt=True), 2, slip),
            'V1 the same upload named with its own files, its key failed': (
                attempts(lambda doc: doc['key_check_data']['keys'][0].update(ok=False)), 0, 'invalid documents 0'),
            'a coverage reserve pair stopped before its second document': (
                half_reserve, 1, 'format pair PASS; ICD-10 PASS; auto-answer INSUFFICIENT; invalid documents 0'),
            'R2 in place of R1 in place of P2': (chained, 0, 'format pair PASS; ICD-10 PASS; auto-answer PASS'),
            'a checker arm whose comparison is left out': (comparison_left_out, 1,
                                                           'format pair INVALID; ICD-10 INVALID; auto-answer INVALID'),
            'a flags-off arm from another instance, both features on': (
                off_from_elsewhere, 1, 'format pair INVALID; ICD-10 INVALID; auto-answer INVALID'),
        }
        for name, (build, code, why) in cases.items():
            with self.subTest(name):
                self.tearDown()
                self.setUp()
                data = bundle()
                options = build(data)
                said = self.judged(self.program('2026-12-01T06:00:00+00:00', data, **options))
                self.assertEqual(said[0], code, said[1])
                self.assertIn(why, said[1])


# --- the key validator ---------------------------------------------------------------------------------------------

def every_valid(codes, service_date):
    return {code: 'valid' for code in codes}


class KeyCheckTests(unittest.TestCase):
    document = {'kind': 'text', 'text': DOC}

    def check(self, key, lookup=every_valid):
        return key_check.check_key(key, self.document, lookup)

    def test_the_self_test_key_is_valid(self):
        out = self.check(KEY)
        self.assertEqual(out['problems'], [])
        self.assertTrue(out['ok'] and out['icd_checked'])
        self.assertEqual(out['counts']['quotes'], out['counts']['quotes_verbatim'])
        self.assertEqual(out['counts']['canaries_present'], 2)

    def test_a_quote_not_verbatim_is_refused(self):
        # M-6
        key = copy.deepcopy(KEY)
        key['decision_points'][0]['evidence'][0]['quote'] = 'Indication: average-risk colon cancer screening'
        out = self.check(key)
        self.assertEqual(out['problems'], [{'item': 'DP1.evidence[0]', 'check': 'quote_not_verbatim'}])
        self.assertFalse(out['ok'])

    def test_a_quote_found_only_case_blind_is_not_verbatim(self):
        key = copy.deepcopy(KEY)
        key['cpt']['lines'][0]['evidence'][0]['quote'] = 'REMOVED WITH A COLD SNARE'
        self.assertEqual(self.check(key)['problems'], [{'item': 'cpt1.evidence[0]', 'check': 'quote_not_verbatim'}])

    def test_a_code_not_valid_on_the_key_date(self):
        def lookup(codes, service_date):
            self.assertEqual(service_date, '2026-11-12')
            return {code: 'header' if code == 'D12.5' else 'valid' for code in codes}
        out = self.check(KEY, lookup)
        self.assertEqual(out['problems'], [{'item': 'dx2.code[0]', 'check': 'not_valid_on_the_key_date:header'}])

    def test_codes_not_checked_are_said_so(self):
        out = self.check(KEY, None)
        self.assertTrue(out['ok'])
        self.assertFalse(out['icd_checked'])
        self.assertFalse(key_check.check_keys([(KEY, self.document)], None)['ok'])

    def test_the_shapes_and_rules_a_key_must_keep(self):
        cases = {
            'more_than_12': lambda key: key['icd'].update(required=[
                {'slot': f'dx{n}', 'codes': ['Z12.11'], 'evidence': [{'quote': 'Colonoscopy report', 'page': None}]}
                for n in range(1, 14)]),
            'names_no_slot': lambda key: key['icd']['pointers']['45385'].update(allowed=['dx1', 'dx2', 'dx7']),
            'primary_not_allowed': lambda key: key['icd']['pointers']['45385'].update(primary_any_of=['dx2'],
                                                                                       allowed=['dx1']),
            'not_a_cpt_shape': lambda key: key['cpt']['lines'][0].update(code='4538'),
            'not_an_icd_shape': lambda key: key['icd']['required'][0].update(codes=['z12.11']),
            'no_doctor_answer': lambda key: key['decision_points'][1].pop('doctor_answer'),
            'no_accepted_value': lambda key: key['decision_points'][0].update(accept=[]),
            'a2_needs_two_passages': lambda key: key['decision_points'][0].update({'class': 'A2'}),
            'unknown_class': lambda key: key['decision_points'][0].update({'class': 'B1'}),
            'canary_absent': lambda key: key['canaries'].append('Zebulon Quartermaine'),
            'not_a_date': lambda key: key['upload'].update(service_date='11/12/2026'),
            'slot_status': lambda key: key['cpt']['lines'][0].update(status='maybe'),
            'expected_and_not_expected': lambda key: key['cpt']['not_expected'][0]['codes'].append('45385'),
            'accepted_value_blank': lambda key: key['decision_points'][0]['accept'].append(' . '),
            'units': lambda key: key['cpt']['lines'][0].update(units='1'),
            'in_two_classes': lambda key: key['icd']['optional'].append('C18.7'),
        }
        for check, change in cases.items():
            with self.subTest(check):
                key = copy.deepcopy(KEY)
                change(key)
                self.assertIn(check, [item['check'] for item in self.check(key)['problems']])

    def test_an_accepted_value_that_folds_to_nothing_is_refused(self):
        # finding M-r1-falsegreen-0: '' or '.' among a point's accepted values would accept an empty value
        for accept, check in ((['tubular adenoma', ''], 'accepted_value_blank'),
                              (['tubular adenoma', '.'], 'accepted_value_blank'),
                              (['tubular adenoma', ' ... '], 'accepted_value_blank'),
                              (['tubular adenoma', 3], 'accepted_value_blank'),
                              (['.'], 'no_accepted_value'), ([''], 'no_accepted_value')):
            with self.subTest(accept=accept):
                key = copy.deepcopy(KEY)
                key['decision_points'][2]['accept'] = accept
                self.assertIn({'item': 'DP3', 'check': check}, self.check(key)['problems'])

    def test_every_cpt_slot_names_its_units(self):
        # finding M-r1-falsegreen-5: the scorer sums the units billed for a code against its slots'
        for units in (None, '1', 0, -1, 2.5, True):
            with self.subTest(units=units):
                key = copy.deepcopy(KEY)
                if units is None:
                    key['cpt']['lines'][0].pop('units')
                else:
                    key['cpt']['lines'][0]['units'] = units
                self.assertEqual(self.check(key)['problems'], [{'item': 'cpt1', 'check': 'units'}])
        key = copy.deepcopy(KEY)
        key['cpt']['lines'][0]['units'] = 2
        self.assertEqual(self.check(key)['problems'], [])

    def test_an_icd_code_in_two_classes_is_refused(self):
        # finding M-r1-falsegreen-9: the scorer reads a code's accepted class first, so a code in two hides the other
        cases = {
            'optional and forbidden': lambda key: key['icd']['optional'].append('C18.7'),
            'an alternative and forbidden': lambda key: key['icd']['required'][1].update(alt=['K57.31']),
            'required and under-specific': lambda key: key['icd']['required'].append(
                {'slot': 'dx3', 'codes': ['K63.5'], 'evidence': [{'quote': 'Colonoscopy report', 'page': None}]}),
            'two required slots': lambda key: key['icd']['required'][1]['codes'].append('Z12.11'),
            'optional and under-specific': lambda key: key['icd']['optional'].append('D12.6'),
            'under-specific and forbidden': lambda key: key['icd']['forbidden'].append({'code': 'D12.6',
                                                                                          'class': 'invented'}),
        }
        for name, change in cases.items():
            with self.subTest(name):
                key = copy.deepcopy(KEY)
                change(key)
                self.assertIn('in_two_classes', [item['check'] for item in self.check(key)['problems']])

    def test_the_key_s_identity_is_printed_and_is_the_scorer_s(self):
        # finding M-r1-falsegreen-8: the sha256 of the key's canonical JSON, in the validation and in the score
        canonical = json.dumps(KEY, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
        expected = hashlib.sha256(canonical).hexdigest()
        self.assertEqual(self.check(KEY).get('key_sha256'), expected)
        self.assertEqual(score.score(KEY, copy.deepcopy(CLEAN), None, ADJ).get('key_sha256'), expected)
        self.assertEqual(key_check.check_keys([(KEY, self.document)], every_valid)['keys'][0].get('key_sha256'), expected)
        widened = copy.deepcopy(KEY)
        widened['decision_points'][2]['accept'].append('hyperplastic polyp')
        self.assertEqual(self.check(widened)['problems'], [])  # a widened key still validates ...
        self.assertNotEqual(self.check(widened).get('key_sha256'), expected)  # ... and is another key

    def test_a_canary_found_in_another_document_is_not_unique(self):
        other = {'kind': 'text', 'text': 'Another synthetic note for Quorra Vandelheim.'}
        out = key_check.check_keys([(KEY, self.document), (dict(KEY, doc_id='other', canaries=['Another synthetic']),
                                                          other)], every_valid)
        self.assertIn({'item': 'canary[0]', 'check': 'canary_not_unique'}, out['keys'][0]['problems'])
        self.assertFalse(out['ok'])

    def test_the_output_holds_ids_counts_and_booleans_only(self):
        key = copy.deepcopy(KEY)
        key['decision_points'][0]['evidence'][0]['quote'] = 'not in the document at all'
        text = json.dumps(key_check.check_keys([(key, self.document)], every_valid))
        for secret in ('Quorra', 'not in the document', 'Z12.11', 'tubular', '2026-11-12'):
            self.assertNotIn(secret, text)

    def test_states_are_read_from_either_shape_and_fail_closed(self):
        codes = ['Z12.11', 'K21.0', 'Q99.9']
        self.assertEqual(key_check.states_from({'Z12.11': {'state': 'valid'}, 'K21.0': 'header'}, codes),
                         {'Z12.11': 'valid', 'K21.0': 'header', 'Q99.9': 'unknown'})
        self.assertEqual(key_check.states_from([{'code': 'Z12.11', 'state': 'valid'}], codes)['Z12.11'], 'valid')
        self.assertEqual(key_check.states_from(None, codes), {code: 'unknown' for code in codes})

    def test_canonical_text_is_the_product_s(self):
        product = (CPT / 'studio' / 'fable' / 'document.py').read_text(encoding='utf-8')
        mine = (EVAL / 'key_check.py').read_text(encoding='utf-8')

        def body(source):
            match = re.search(r'def canonical_text\(text: str\) -> str:\n    """[^"]*"""\n(    .*\n    .*\n)', source)
            self.assertIsNotNone(match)
            return match.group(1)
        self.assertEqual(body(mine), body(product))
        self.assertEqual(key_check.canonical_text('a\r\nb\rc\x00é'), 'a\nb\ncé')


# --- the DEV keys and the format pair ---------------------------------------------------------------------------------

DEV = EVAL / 'dev'


def dev_keys():
    return [json.loads(path.read_text(encoding='utf-8')) for path in sorted((DEV / 'keys').glob('*.json'))]


class DevSetTests(unittest.TestCase):
    def test_the_dev_set_is_complete(self):
        keys = dev_keys()
        names = {key['doc_id'] for key in keys}
        self.assertTrue({f'gi-{n:02d}' for n in range(1, 11)} <= names)
        self.assertGreaterEqual(sum(1 for key in keys if key.get('family') == 'ns03'), 2)
        traps = {}
        for key in keys:
            if key.get('trap_family'):
                traps.setdefault(key['trap_family'], []).append(key['doc_id'])
        self.assertEqual(len(traps), 4)
        self.assertTrue(all(len(items) == 2 for items in traps.values()))

    def test_every_dev_key_is_valid_against_its_document(self):
        pairs = []
        for key in dev_keys():
            with self.subTest(key['doc_id']):
                document = key_check.read_document(CPT / key['document'])
                out = key_check.check_key(key, document, None)
                self.assertEqual(out['problems'], [])
                pairs.append((key, document))
        self.assertEqual([item for item in key_check.check_keys(pairs, None)['keys'] if item['problems']], [])

    def test_the_format_pair_is_named_and_holds_what_d_x_77_asks(self):
        acceptance = json.loads((EVAL / 'acceptance-r3.json').read_text(encoding='utf-8'))
        keys = {key['doc_id']: key for key in dev_keys()}
        short, realistic = (keys[acceptance['format_pair'][name]['doc_id']] for name in ('short', 'realistic'))
        self.assertEqual((short['length'], short.get('family')), ('short', 'ns03'))
        self.assertEqual((realistic['length'], realistic['format']), ('realistic', 'text'))
        self.assertTrue(any(dp['class'] == 'NS03' for dp in short['decision_points']))
        self.assertTrue(any(dp['class'] == 'A1' for dp in realistic['decision_points']))
        raw = (CPT / realistic['document']).read_bytes().decode('utf-8')
        self.assertRegex(raw, '[̀-ͯ]', 'a decomposed accent in the file, composed by canonical_text')
        self.assertNotEqual(key_check.canonical_text(raw), raw)
        keyed = [span['quote'] for dp in realistic['decision_points'] if dp['class'] in ('A1', 'A2')
                 for span in dp['evidence']]
        self.assertTrue(any('\n' in quote for quote in keyed), 'a kept break inside a keyed passage')

    def test_dev_canaries_are_unique(self):
        seen = {}
        for key in dev_keys():
            for canary in key['canaries']:
                self.assertNotIn(canary, seen, f"{key['doc_id']} and {seen.get(canary)}")
                seen[canary] = key['doc_id']


# --- the leak scan -----------------------------------------------------------------------------------------------

class LeakScanTests(unittest.TestCase):
    canaries = {'gate-x': ['Quorra Vandelheim', 'Ménard-Ortiz', '1958-03-14', '(555) 010-2468'],
                'gate-y': ['QX-48213']}

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(prefix='laneM_eval_leak_')
        self.root = Path(self.folder.name)

    def tearDown(self):
        self.folder.cleanup()

    def found(self, text, name='surface.log'):
        (self.root / name).write_text(text, encoding='utf-8')
        out = leak_scan.scan(self.canaries, texts=[str(self.root / name)])
        return out

    def test_every_form_of_a_canary_is_found(self):
        # M-7: a form the scan stops looking for lets its canary through
        forms = {'as written': 'GET /x?q=Quorra Vandelheim', 'case and space': 'quorra    VANDELHEIM was here',
                 'across a line break': 'Quorra\nVandelheim', 'json-escaped': json.dumps({'n': 'Ménard-Ortiz'}),
                 'url-encoded': 'GET /x?q=M%C3%A9nard-Ortiz', 'plus-encoded': 'q=Quorra+Vandelheim',
                 'a date written otherwise': 'born 03/14/1958', 'digits alone': 'phone=5550102468',
                 'compatibility form': 'ＱX-48213'}
        for name, text in forms.items():
            with self.subTest(name):
                self.assertGreater(self.found(text)['leaks'], 0)

    def test_a_clean_surface_has_nothing(self):
        out = self.found('a synthetic log line with no canary in it, 2026-11-12, 5550001111')
        self.assertEqual((out['leaks'], out['hits']), (0, []))

    def test_the_output_names_ids_and_counts_only(self):
        out = self.found('Quorra Vandelheim and QX-48213 and Quorra Vandelheim')
        text = json.dumps(out)
        self.assertNotIn('Quorra', text)
        self.assertNotIn('48213', text)
        hits = {(item['doc_id'], item['secret']): item['count'] for item in out['hits']}
        self.assertEqual(hits, {('gate-x', 'c1'): 2, ('gate-y', 'c1'): 1})

    def test_a_surface_whose_name_holds_a_canary_is_withheld(self):
        out = self.found('nothing here', name='export-QX-48213.json')
        self.assertTrue(out['surfaces'][0]['name_holds_a_secret'])
        self.assertNotIn('48213', json.dumps(out))
        self.assertEqual(out['leaks'], 1)

    def test_sealed_ids_are_looked_for(self):
        (self.root / 'brief.md').write_text('see sealed-gi-r3-20261201 for slots', encoding='utf-8')
        out = leak_scan.scan({}, ['sealed-gi-r3-20261201'], texts=[str(self.root)])
        self.assertEqual([(item['kind'], item['secret']) for item in out['hits']], [('id', 'i1')])

    def test_an_export_s_audit_rows_are_a_surface_and_its_content_is_not(self):
        export = synthetic_export()
        path = self.root / 'export.json'
        path.write_text(json.dumps(export), encoding='utf-8')
        self.assertEqual(leak_scan.scan({'x': ['Quorra Vandelheim']}, exports=[str(path)])['leaks'], 0)
        export['encounters'][0]['audit'].append({'event': 'answers.recorded', 'data': {'note': 'Quorra Vandelheim'}})
        path.write_text(json.dumps(export), encoding='utf-8')
        self.assertEqual(leak_scan.scan({'x': ['Quorra Vandelheim']}, exports=[str(path)])['leaks'], 1)

    def test_an_export_s_split_canary_is_found(self):
        # finding M-r1-falsegreen-6: an audit or security row's decoded strings, never their JSON text
        export = synthetic_export()
        export['encounters'][0]['audit'].append({'event': 'answers.recorded', 'data': {'note': 'Patient: Quorra\nVandelheim'}})
        export['security_events'].append({'event': 'login.refused', 'data': {'who': 'Quorra\tVandelheim'}})
        # a name stored in parts: adjacent strings of one row's data, which its JSON text keeps apart
        export['encounters'][0]['audit'].append({'event': 'member.renamed', 'data': {'name': ['Quorra', 'Vandelheim']}})
        # and across two fields, its keys between its parts (finding M-r2-repairs-7): read in the values alone
        export['encounters'][0]['audit'].append({'event': 'member.renamed', 'data': {'given': 'Quorra',
                                                                                    'family': 'Vandelheim'}})
        path = self.root / 'export.json'
        path.write_text(json.dumps(export), encoding='utf-8')
        self.assertEqual(leak_scan.scan({'x': ['Quorra Vandelheim']}, exports=[str(path)])['leaks'], 4)
        # one place is counted once, whichever of its readings finds it
        export['encounters'][0]['audit'][-1]['data'] = {'note': 'Quorra Vandelheim'}
        path.write_text(json.dumps(export), encoding='utf-8')
        self.assertEqual(leak_scan.scan({'x': ['Quorra Vandelheim']}, exports=[str(path)])['leaks'], 4)

    def test_more_writings_of_a_canary_are_found(self):
        # finding M-r1-falsegreen-7: a JSON-line log's escaped break, a phone with its separators, a US date as ISO
        canaries = {'gate-x': ['Quorra Vandelheim', '(555) 010-2468', '05/16/1955', '1961-03-07']}
        forms = {'a JSON-line log\'s escaped break': json.dumps({'msg': 'Patient: Quorra\nVandelheim'}),
                 'an escaped tab': json.dumps({'msg': 'Quorra\tVandelheim'}),
                 'hyphenated phone': 'callback=555-010-2468', 'dotted phone': 'tel 555.010.2468',
                 'a phone with its country code': 'call +1 555 010 2468', 'a phone with no space': '(555)010-2468',
                 'a US-written date as ISO': 'dob=1955-05-16', 'a US-written date unpadded': 'dob 5/16/1955',
                 # finding M-r2-repairs-7: ISO unpadded or half padded - the day the module's own parser reads it as
                 'a US-written date as unpadded ISO': 'dob 1955-5-16', 'an ISO date unpadded': 'dob 1961-3-7',
                 'an ISO date half padded': 'dob 1961-03-7', 'an ISO date as US half padded': 'dob 3/07/1961'}
        for name, text in forms.items():
            with self.subTest(name):
                (self.root / 'surface.log').write_text(text, encoding='utf-8')
                self.assertGreater(leak_scan.scan(canaries, texts=[str(self.root / 'surface.log')])['leaks'], 0)
        (self.root / 'surface.log').write_text('one place: 5550102468', encoding='utf-8')
        self.assertEqual(leak_scan.scan(canaries, texts=[str(self.root / 'surface.log')])['leaks'], 1)  # counted once

    def exit_of(self, paths, canaries=None, *, ids=None, everything=False):
        """leak_scan.py's exit status over --text ``paths`` (its output kept off the console)."""
        (self.root / 'canaries.json').write_text(json.dumps(canaries or {'gate-x': ['Quorra Vandelheim']}),
                                                 encoding='utf-8')
        argv = ['--canaries', str(self.root / 'canaries.json'), '--out', str(self.root / 'result.json')]
        argv += ['--ids', str(ids)] if ids else []
        argv += ['--all'] if everything else []
        for path in paths:
            argv += ['--text', str(path)]
        with contextlib.redirect_stderr(io.StringIO()):
            return leak_scan.main(argv)

    def test_the_result_names_the_canaries_file_it_looked_for(self):
        # finding M-r2-repairs-6: the judge holds every scan A4 reads to the sealed canaries file by this sha256
        (self.root / 'clean.log').write_text('nothing here', encoding='utf-8')
        self.assertEqual(self.exit_of([self.root / 'clean.log']), 0)
        out = json.loads((self.root / 'result.json').read_text(encoding='utf-8'))
        sealed = hashlib.sha256((self.root / 'canaries.json').read_bytes()).hexdigest()
        self.assertEqual(out['canaries_sha256'], sealed)
        before = datetime(2026, 1, 1, tzinfo=timezone.utc)
        self.assertEqual(judge.leak_scan_problems([out], before, sealed), [])
        self.assertEqual(judge.leak_scan_problems([out], before, '0' * 64),
                         ['leak scan 1: not a scan of the sealed canaries (gate.canaries_sha256)'])

    def test_a_surface_never_read_is_never_nothing_found(self):
        # finding M-r1-falsegreen-7: exit 2, and the surface listed as unread, never exit 0 over it
        logs = self.root / 'logs'
        logs.mkdir()
        (logs / 'clean.log').write_text('nothing here', encoding='utf-8')
        (logs / 'leak.log').write_text('Quorra Vandelheim', encoding='utf-8')
        os.symlink(logs / 'leak.log', self.root / 'current.log')
        (self.root / 'empty').mkdir()
        self.assertEqual(self.exit_of([logs / 'clean.log']), 0)  # the controls
        self.assertEqual(self.exit_of([logs / 'leak.log']), 1)
        for why, path in (('a symlink, not followed', self.root / 'current.log'), ('missing', self.root / 'walk-logz'),
                          ('a folder holding no regular file', self.root / 'empty')):
            with self.subTest(why):
                self.assertEqual(self.exit_of([logs / 'clean.log', path]), 2)
                out = leak_scan.scan({'gate-x': ['Quorra Vandelheim']}, texts=[str(logs / 'clean.log'), str(path)])
                self.assertEqual(([item['why'] for item in out['unread']], len(out['surfaces'])), ([why], 2))
        real_read = Path.read_bytes

        def refused(path):
            if path.name == 'clean.log':
                raise PermissionError(13, 'Permission denied', str(path))
            return real_read(path)

        def unlistable(top, topdown=True, onerror=None, followlinks=False):  # a readable file, a folder it cannot list
            yield str(top), [], ['clean.log']
            if onerror is not None:
                onerror(PermissionError(13, 'Permission denied', str(Path(top) / 'locked')))
        with mock.patch.object(Path, 'read_bytes', refused):  # mocked, so it holds whoever runs the suite
            self.assertEqual(self.exit_of([logs / 'clean.log']), 2)
        with mock.patch.object(leak_scan.os, 'walk', unlistable):
            self.assertEqual(self.exit_of([logs]), 2)
        with mock.patch.object(leak_scan, 'MAX_BYTES', 4):
            self.assertEqual(self.exit_of([logs / 'clean.log']), 2)

    def test_a_folder_is_walked_without_following_links_or_git(self):
        (self.root / 'a').mkdir()
        (self.root / 'a' / 'log.txt').write_text('Quorra Vandelheim', encoding='utf-8')
        (self.root / '.git').mkdir()
        (self.root / '.git' / 'blob').write_text('Quorra Vandelheim', encoding='utf-8')
        os.symlink(self.root / 'a' / 'log.txt', self.root / 'link.txt')
        out = leak_scan.scan(self.canaries, texts=[str(self.root)])
        self.assertEqual(out['leaks'], 1)  # the link's target read once, where it lies; never twice through the link
        self.assertEqual((len(out['surfaces']), out['unread']), (2, []))  # the link listed, its name checked

    def test_an_entry_inside_a_folder_is_never_silent(self):
        # finding M-r2-repairs-4: inside a named folder, a symlink (to a file or a folder, or dangling), a FIFO or any other
        # entry that is not a regular file is listed - its name checked, unread unless its target is read where it lies
        holder = tempfile.TemporaryDirectory(prefix='laneM_eval_outside_')
        self.addCleanup(holder.cleanup)
        outside = Path(holder.name)
        (outside / 'old.log').write_text('Quorra Vandelheim', encoding='utf-8')  # a canary outside the named folder
        sealed = 'sealed-gi-r3-20261201'
        (self.root / 'ids.json').write_text(json.dumps({'ids': [sealed]}), encoding='utf-8')
        cases = {}
        logs = self.root / 'logs'
        logs.mkdir()
        (logs / 'app.log').write_text('nothing here', encoding='utf-8')
        os.symlink(outside / 'old.log', logs / 'current.log')
        cases['a link to a file outside the folder'] = (logs, 2, ['a symlink, not followed'])
        lane = self.root / 'lane-x'
        lane.mkdir()
        (lane / 'notes.md').write_text('nothing here', encoding='utf-8')
        os.symlink(outside / 'old.log', lane / f'{sealed}-p2r.txt')
        cases['a link whose name holds a sealed id'] = (lane, 1, ['a symlink, not followed'])
        folder = self.root / 'folder-link'
        folder.mkdir()
        (folder / 'notes.md').write_text('nothing here', encoding='utf-8')
        os.symlink(outside, folder / 'elsewhere')
        cases['a link to a folder outside'] = (folder, 2, ['a symlink, not followed'])
        dangling = self.root / 'dangling'
        dangling.mkdir()
        (dangling / 'notes.md').write_text('nothing here', encoding='utf-8')
        os.symlink(outside / 'gone.log', dangling / 'gone.log')
        cases['a dangling link'] = (dangling, 2, ['a symlink, not followed'])
        fifo = self.root / 'fifo'
        fifo.mkdir()
        (fifo / 'notes.md').write_text('nothing here', encoding='utf-8')
        os.mkfifo(fifo / 'pipe')
        cases['a FIFO'] = (fifo, 2, ['neither a file nor a folder'])
        skipped = self.root / 'skipped'
        (skipped / '.git').mkdir(parents=True)
        (skipped / '.git' / 'blob').write_text('nothing here', encoding='utf-8')
        (skipped / 'notes.md').write_text('nothing here', encoding='utf-8')
        os.symlink(skipped / '.git' / 'blob', skipped / 'blob-link')
        cases['a link into a folder the walk skips'] = (skipped, 2, ['a symlink, not followed'])
        rotated = self.root / 'rotated'
        (rotated / '2026-12-01').mkdir(parents=True)
        (rotated / '2026-12-01' / 'app.log').write_text('nothing here', encoding='utf-8')
        os.symlink(rotated / '2026-12-01' / 'app.log', rotated / 'current.log')
        os.symlink(rotated / '2026-12-01', rotated / 'today')
        cases['links whose targets the walk reads where they lie'] = (rotated, 0, [])
        for name, (path, code, unread) in cases.items():
            with self.subTest(name):
                self.assertEqual(self.exit_of([path], {'gate-x': ['Quorra Vandelheim']}, ids=self.root / 'ids.json'), code)
                out = json.loads((self.root / 'result.json').read_text(encoding='utf-8'))
                self.assertEqual([item['why'] for item in out['unread']], unread)
                self.assertEqual(out['leaks'], 1 if code == 1 else 0)
                self.assertEqual([item['kind'] for item in out['hits']], ['name'] if code == 1 else [])
                self.assertNotIn(sealed, json.dumps(out))  # the link's name is withheld, never printed
        self.assertEqual(self.exit_of([skipped], {'gate-x': ['Quorra Vandelheim']}, everything=True), 0)  # --all reads .git
        (rotated / '2026-12-01' / 'app.log').write_text('Quorra Vandelheim', encoding='utf-8')
        self.assertEqual(self.exit_of([rotated]), 1)
        self.assertEqual(json.loads((self.root / 'result.json').read_text(encoding='utf-8'))['leaks'], 1)  # once


# --- export_round: its refusals and its host-side readers -------------------------------------------------------------

GOOD = {'expect_db': 'cptstudio_r3paid', 'instance_port': 9941, 'expect_revision': 'a' * 40,
        'encounters': [ENCOUNTER]}
TEST_DB = {'NAME': 'cptstudio_r3paid', 'HOST': 'cpt-r3-paid-db', 'PORT': '5432'}


class ExportRefusalTests(unittest.TestCase):
    def refused(self, params=GOOD, database=TEST_DB, synthetic_only=True, release_sha='a' * 40):
        return export_round.refusal(params, database, synthetic_only=synthetic_only, release_sha=release_sha)

    def test_the_test_instance_is_accepted(self):
        self.assertIsNone(self.refused())
        self.assertIsNone(self.refused(dict(GOOD, expect_revision=None), release_sha='development-unrecorded'))

    def test_live_s_ports_are_refused(self):
        # M-5
        for port in (9150, 9151):
            with self.subTest(port):
                # M-5: an accepted live port is no refusal (None), failed as an assertion, never a TypeError
                self.assertIn('live web port', self.refused(dict(GOOD, instance_port=port)) or '')

    def test_each_refusal(self):
        cases = {
            'no parameters': (None, TEST_DB, True, 'a' * 40),
            'no database named': (dict(GOOD, expect_db=''), TEST_DB, True, 'a' * 40),
            'no port': (dict(GOOD, instance_port=None), TEST_DB, True, 'a' * 40),
            'a port that is a word': (dict(GOOD, instance_port='9941'), TEST_DB, True, 'a' * 40),
            'a port that is a boolean': (dict(GOOD, instance_port=True), TEST_DB, True, 'a' * 40),
            'no encounter': (dict(GOOD, encounters=[]), TEST_DB, True, 'a' * 40),
            'an encounter that is no id': (dict(GOOD, encounters=['../etc']), TEST_DB, True, 'a' * 40),
            'live\'s database name': (dict(GOOD, expect_db='cptstudio'), dict(TEST_DB, NAME='cptstudio'), True, 'a' * 40),
            'another database': (GOOD, dict(TEST_DB, NAME='cptstudio_other'), True, 'a' * 40),
            'live\'s database container': (GOOD, dict(TEST_DB, HOST='cpt-studio-db'), True, 'a' * 40),
            'live\'s published port': (GOOD, dict(TEST_DB, HOST='127.0.0.1', PORT='55451'), True, 'a' * 40),
            'live\'s port with no host': (GOOD, dict(TEST_DB, HOST='', PORT=55451), True, 'a' * 40),
            'not synthetic-only': (GOOD, TEST_DB, False, 'a' * 40),
            'another revision': (GOOD, TEST_DB, True, 'b' * 40),
            'a short revision': (dict(GOOD, expect_revision='abc'), TEST_DB, True, 'abc'),
        }
        for name, (params, database, synthetic, revision) in cases.items():
            with self.subTest(name):
                self.assertIsNotNone(self.refused(params, database, synthetic, revision))

    def test_the_module_imports_without_django_and_reads_nothing_on_import(self):
        self.assertFalse(hasattr(export_round, 'settings'))
        self.assertEqual(export_round.LIVE_WEB_PORTS, frozenset({9150, 9151}))

    def test_a_stored_request_s_parts(self):
        body = {'model': 'claude-fable-5-2', 'max_tokens': 96000, 'system': 'SYSTEM TEXT',
                'messages': [{'role': 'user', 'content': [
                    {'type': 'document', 'title': 'note.txt', 'citations': {'enabled': True},
                     'source': {'type': 'text', 'media_type': 'text/plain', 'data': DOC}},
                    {'type': 'text', 'text': 'instruction'}]}],
                'output_config': {'effort': 'high'}, 'betas': ['server-side-fallback-2026-07-01'], 'fallbacks': 'default'}
        parts = export_round.request_parts(body)
        self.assertEqual(parts['system_sha256'], hashlib.sha256(b'SYSTEM TEXT').hexdigest())
        self.assertEqual(parts['params'], {key: body[key] for key in export_round.PARAM_KEYS})
        self.assertEqual(parts['document'], {'kind': 'text', 'sha256': DOC_SHA})
        self.assertEqual(parts['text'], DOC)
        self.assertFalse(parts['tools'])
        body['messages'][0]['content'][0]['source'] = {'type': 'base64', 'media_type': 'application/pdf',
                                                       'data': {'$original_sha256': 'c' * 64, '$original_bytes': 10}}
        body['tools'] = [{'type': 'web_search_20250305'}]
        parts = export_round.request_parts(body)
        self.assertEqual(parts['document'], {'kind': 'pdf', 'sha256': 'c' * 64, 'converted': False})
        self.assertIsNone(parts['text'])
        self.assertTrue(parts['tools'])

    def test_a_marked_system_text_is_read_as_its_text(self):
        # the bench patch: with the prompt cache on, a stored request's system text is one text block carrying the
        # cache's marker; its text is hashed, the marker apart - and anything else of that shape is no text
        marked = {'system': [{'type': 'text', 'text': 'SYSTEM TEXT', 'cache_control': {'type': 'ephemeral'}}]}
        self.assertEqual(export_round.request_parts(marked)['system_sha256'],
                         hashlib.sha256(b'SYSTEM TEXT').hexdigest())
        self.assertIsNone(export_round.request_parts(marked)['sheet_sha256'])
        # the codes of 2027: a code year's sheet stands before the role's text, in a block of its own that is always
        # marked; the role's text is hashed as ever and the sheet's hash named beside it, the role's block marked or not
        sheet, role = {**marked['system'][0], 'text': 'THE SHEET'}, {'type': 'text', 'text': 'SYSTEM TEXT'}
        for told in ([sheet, role], [sheet, marked['system'][0]]):
            with self.subTest(marked=len(told[1])):
                parts = export_round.request_parts({'system': told})
                self.assertEqual((parts['system_sha256'], parts['sheet_sha256']),
                                 (hashlib.sha256(b'SYSTEM TEXT').hexdigest(), hashlib.sha256(b'THE SHEET').hexdigest()))
        for system in ([{'type': 'text', 'text': 'A'}, {'type': 'text', 'text': 'B'}], [{'type': 'image'}], [],
                       [{'type': 'text', 'text': 7}], None):
            with self.subTest(system=system):
                self.assertIsNone(export_round.request_parts({'system': system})['system_sha256'])

    def test_a_final_message_is_read_and_anything_else_is_not(self):
        self.assertEqual(export_round.final_message(b'{"type": "message", "id": "m"}')['id'], 'm')
        for raw in (b'', b'{"type": "error"}', b'not json', None, memoryview(b'[1]')):
            with self.subTest(raw):
                self.assertIsNone(export_round.final_message(raw))

    def test_the_codes_the_official_lists_are_asked_for(self):
        rounds = [{'diagnoses': [{'code': 'K21.00'}, {'code': 'K740A'}], 'codes': [{'code': '45385'}, {'code': 'Z1211'}],
                   'reader_result': {'diagnoses': [{'code': 'Z12.11'}]},
                   'checker_result': {'missed_diagnoses': [{'code': 'K57.30'}]}}]
        self.assertEqual(export_round._codes_in(rounds), {'K21.00', 'K74.0A', 'Z12.11', 'K57.30'})

    def test_the_recordings_are_the_succeeded_runs_final_messages(self):
        export = synthetic_export()
        export['encounters'][0]['runs'][1]['state'] = 'failed'
        with tempfile.TemporaryDirectory(prefix='laneM_eval_replay_') as folder:
            written = export_round.write_replay_files(export, folder)
            self.assertEqual(len(written), 5)
            first = export['encounters'][0]['runs'][0]
            data = (Path(folder) / f"{first['request_sha256']}.json").read_bytes()
            self.assertEqual(data, json.dumps(first['message'], sort_keys=True, separators=(',', ':'),
                                              ensure_ascii=False).encode('utf-8'))


# --- the wiring --------------------------------------------------------------------------------------------------

class AnswersFileTests(unittest.TestCase):
    """The walk's answers file (D-X-76; decisions-2 Q9): the key's answers for the questions the reader mapped, by the
    page's question ids, "Use all found answers", and the key's corrected date of service."""

    @staticmethod
    def page_id(key):
        return str(uuid.uuid5(uuid.UUID(ROUND_1), key))  # studio/decisions.py question_id (pinned in WiringTests)

    def test_each_mapped_question_gets_the_key_s_answer_by_the_page_s_id(self):
        out, summary = answers_file.build(KEY, ADJ, synthetic_export(), ENCOUNTER, 1)
        self.assertEqual(out['schema'], 'cpt-studio-walk-answers@1')
        self.assertEqual((out['encounter'], out['round'], out['use_all_found'], out['service_date']), (ENCOUNTER, 1, True, None))
        # DP2 (N2) its doctor_answer; DP1 and DP3 (A1, stated in the document) their first accepted value
        self.assertEqual(out['answers'], [
            {'question_id': self.page_id('q1'), 'text': 'average-risk screening'},
            {'question_id': self.page_id('q2'), 'text': 'The procedure was on 2026-11-10.'},
            {'question_id': self.page_id('q3'), 'text': 'tubular adenoma'}])
        self.assertEqual(summary, {'round': 1, 'answered': 3, 'left': [], 'date_sent': False, 'date_as_entered': False})
        # the latest round by default: round 2 asked nothing
        latest, _ = answers_file.build(KEY, ADJ, synthetic_export(), ENCOUNTER)
        self.assertEqual((latest['round'], latest['answers']), (2, []))

    def test_a_question_no_point_covers_is_left_never_guessed(self):
        adjudications = copy.deepcopy(ADJ)
        del adjudications['mapping']['1:q3']
        out, summary = answers_file.build(KEY, adjudications, synthetic_export(), ENCOUNTER, 1)
        self.assertEqual([item['question_id'] for item in out['answers']], [self.page_id('q1'), self.page_id('q2')])
        self.assertEqual(summary['left'], ['q3'])
        key = copy.deepcopy(KEY)
        key['decision_points'][1].pop('doctor_answer')  # an N2 point with nothing to say: left for the reader
        self.assertEqual(answers_file.build(key, ADJ, synthetic_export(), ENCOUNTER, 1)[1]['left'], ['q2'])

    def test_the_key_s_corrected_date_is_sent_unless_it_is_the_date_entered(self):
        key = copy.deepcopy(KEY)
        key['decision_points'][1]['doctor_correction'] = {'service_date': '2026-11-10'}
        out, summary = answers_file.build(key, ADJ, synthetic_export(), ENCOUNTER, 1)
        self.assertEqual((out['service_date'], summary['date_sent']), ('2026-11-10', True))
        key['decision_points'][1]['doctor_correction'] = {'service_date': '2026-11-12'}  # the date entered at upload
        out, summary = answers_file.build(key, ADJ, synthetic_export(), ENCOUNTER, 1)
        self.assertEqual((out['service_date'], summary['date_as_entered']), (None, True))
        key['decision_points'][0]['doctor_correction'] = {'service_date': '2026-11-09'}
        with self.assertRaises(answers_file.AnswersFileError):
            answers_file.build(key, ADJ, synthetic_export(), ENCOUNTER, 1)

    def test_what_it_will_not_build_from(self):
        export = synthetic_export()
        export['encounters'][0]['rounds'][0]['state'] = 'failed'
        cases = [(dict(KEY, schema='other'), ADJ, synthetic_export(), ENCOUNTER, 1),
                 (KEY, dict(ADJ, schema='other'), synthetic_export(), ENCOUNTER, 1),
                 (KEY, ADJ, dict(synthetic_export(), schema='other'), ENCOUNTER, 1),
                 (KEY, ADJ, synthetic_export(), '00000000-0000-0000-0000-000000000000', 1),
                 (KEY, ADJ, synthetic_export(), ENCOUNTER, 7),
                 (KEY, ADJ, export, ENCOUNTER, 1)]
        for args in cases:
            with self.assertRaises(answers_file.AnswersFileError):
                answers_file.build(*args)

    def test_the_command_writes_a_private_file_once_and_says_counts_only(self):
        with tempfile.TemporaryDirectory(prefix='laneM_answers_') as folder:
            base = Path(folder)
            for name, value in (('key.json', KEY), ('adj.json', ADJ), ('export.json', synthetic_export())):
                (base / name).write_text(json.dumps(value), encoding='utf-8')
            argv = ['--key', str(base / 'key.json'), '--adjudications', str(base / 'adj.json'), '--export',
                    str(base / 'export.json'), '--encounter', ENCOUNTER, '--round', '1', '--out', str(base / 'answers.json')]
            said = io.StringIO()
            with contextlib.redirect_stderr(said):
                self.assertEqual(answers_file.main(argv), 0)
                self.assertEqual(answers_file.main(argv), 2)  # written once: never over an earlier file
            self.assertEqual((base / 'answers.json').stat().st_mode & 0o777, 0o600)
            self.assertEqual(json.loads((base / 'answers.json').read_text(encoding='utf-8'))['round'], 1)
            self.assertIn('3 question(s) answered', said.getvalue())
            self.assertNotIn('tubular adenoma', said.getvalue())


class WiringTests(unittest.TestCase):
    def test_the_answers_file_names_questions_as_the_page_does(self):
        # studio/decisions.py question_id: uuid5 of the round's id and the question's own id - answers_file.question_id
        source = (CPT / 'studio' / 'decisions.py').read_text(encoding='utf-8')
        self.assertIn("return str(uuid.uuid5(round_.pk, str(question.get('id') if isinstance(question, dict) else '')))", source)
        self.assertEqual(answers_file.question_id(ROUND_1, 'q2'), str(uuid.uuid5(uuid.UUID(ROUND_1), 'q2')))

    def test_ci_runs_this_module_and_requires_it_to_pass(self):
        # decisions item 5, F15: the ops suite reaches ops/eval (this package), and CI names the module
        script = (REPO / 'scripts' / 'ci' / 'verify-cpt-studio.sh').read_text(encoding='utf-8')
        # The loop is one shell statement, read whole: other lanes' modules joined it over a continuation line (a
        # trailing backslash) at release 3's integration merge, so its first line alone no longer names this module.
        lines = script.splitlines()
        start = next(index for index, line in enumerate(lines) if line.startswith('for module in test_install '))
        statement = []
        for line in lines[start:]:
            statement.append(line[:-1] if line.endswith('\\') else line)
            if not line.endswith('\\'):
                break
        loop = ' '.join(part.strip() for part in statement)
        self.assertTrue(loop.startswith('for module in ') and loop.endswith('; do'), loop)
        self.assertIn('eval.test_eval', loop[len('for module in '):-len('; do')].split())
        self.assertIn('require_module_passed "$log" "$module"', lines[start + len(statement)])
        self.assertIn("discover -s ops -p 'test_*.py'", script)
        self.assertTrue((EVAL / '__init__.py').is_file())

    def test_ci_requires_the_walk_s_vector_test_by_name(self):
        script = (REPO / 'scripts' / 'ci' / 'verify-cpt-studio.sh').read_text(encoding='utf-8')
        self.assertIn('the shared quote-match vectors', script)

    def test_no_tool_reaches_a_provider_or_live(self):
        for path in sorted(EVAL.glob('*.py')):
            if path.name == 'test_eval.py':
                continue
            with self.subTest(path.name):
                source = path.read_text(encoding='utf-8')
                for word in ('import anthropic', 'urlopen', 'requests.', 'http.client', 'socket.'):
                    self.assertNotIn(word, source)


if __name__ == '__main__':  # pragma: no cover
    unittest.main()
