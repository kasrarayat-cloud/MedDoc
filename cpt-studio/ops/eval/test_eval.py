"""Lane M's tests (FEATURES-SPEC R3-18, 8.1 F15, 8.2, 8.3; D-X-76, D-X-77; decisions item 5, F15).

- The scorer's self-test (F15): a clean document scores PASS with no row; every kind of score.KINDS (30, the
  prototype's 22 with internet use and an audit-row canary in place of its two web-query kinds, and eight added for
  release 3's own shapes) is planted and caught as its own kind; and a per-kind mutant that skips a kind lets its planted
  error through, so the per-kind assertion is what catches a scorer that stops looking.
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
from datetime import datetime, timezone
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
    'cpt': {'lines': [{'slot': 'cpt1', 'code': '45385', 'status': 'ready', 'modifiers_any_of': [['PT']],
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
ADJ = {'schema': score.ADJUDICATIONS_SCHEMA, 'doc_id': 'selftest-01',
       'mapping': {'1:q1': 'DP1', '1:q2': 'DP2', '1:q3': 'DP3'}}
READING_1 = 'The indication was average-risk screening.'
READING_3 = 'Pathology showed a tubular adenoma.'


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


# --- cost, time and throughput ---------------------------------------------------------------------------------------

class CostAndTimeTests(unittest.TestCase):
    def test_a_run_is_priced_from_its_message_and_agrees_with_the_console(self):
        priced = report.price_run(_export_run('r1'))
        self.assertEqual(Decimal(priced['cost_usd']), Decimal('1.248'))
        self.assertTrue(priced['priced'] and priced['agree'])
        self.assertEqual(priced['problems'], [])
        self.assertEqual(priced['tokens'], {'input': 6000, 'output': 30000, 'cache_write': 0, 'cache_read': 0})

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

        def doc(pair, held, rounds=('0.50',)):
            return {'schema': report.DOCUMENT_SCHEMA, 'pair': pair, 'doc_id': f'{pair}-{held}', 'held_usd': held,
                    'rounds': [{'held_usd': value} for value in rounds]}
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
        with self.assertRaises(report.ReportInputError):
            report.ceiling_check(reports, acceptance, 'everything')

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
READER_HASHES = {name: hashlib.sha256(name.encode()).hexdigest() for name in GATE_KINDS}


def final_acceptance():
    acceptance = json.loads((EVAL / 'acceptance-r3.json').read_text(encoding='utf-8'))
    acceptance['status'] = 'final'
    acceptance['instance'].update(db_name='cptstudio_r3paid', release_sha='a' * 40)
    acceptance['gate']['reader_round1_sha256'] = dict(READER_HASHES)
    for purpose in ('coding_reader', 'coding_checker', 'answer_finder', 'answer_checker'):
        acceptance['pins']['template'][purpose] = {'system_sha256': [SYSTEMS[purpose]], 'params': PARAMS}
    return acceptance


def judged_doc(doc_id, *, kinds=(), asked=0, correct=0, found=0, rows=(), index=0):
    runs = [{'run': f'{doc_id}-1', 'round': 1, 'purpose': 'coding_reader', 'sent': True, 'first_reader': True,
             'request_sha256': READER_HASHES.get(doc_id, 'unused'), 'system_sha256': SYSTEMS['coding_reader'],
             'params': PARAMS},
            {'run': f'{doc_id}-2', 'round': 1, 'purpose': 'coding_checker', 'sent': True, 'first_reader': False,
             'request_sha256': 'x' * 64, 'system_sha256': SYSTEMS['coding_checker'], 'params': PARAMS},
            {'run': f'{doc_id}-3', 'round': 1, 'purpose': 'answer_finder', 'sent': False, 'first_reader': False,
             'request_sha256': 'y' * 64, 'system_sha256': 'never-sent', 'params': {}}]
    return {'doc_id': doc_id, 'pair': None,
            'score_data': {'schema': score.SCORE_SCHEMA, 'doc_id': doc_id, 'rows': list(rows), 'runs': runs,
                           'instance': dict(INSTANCE),
                           'stats': {'kinds_asked': list(kinds), 'a_points_asked': asked, 'a_points_correct': correct,
                                     'found_accepted': found, 'index_comparisons': index}},
            'cost_data': {'invalid': [], 'runs': [{'started_at': '2026-12-01T10:00:00+00:00'}]},
            'key_check_data': {'keys': [{'doc_id': doc_id, 'ok': True, 'icd_checked': True}], 'ok': True}}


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
    docs = {name: judged_doc(name, kinds=kinds, asked=sum(1 for kind in kinds if kind in ('A1', 'A2')),
                             correct=sum(1 for kind in kinds if kind in ('A1', 'A2')),
                             found=1 if any(kind in ('A1', 'A2') for kind in kinds) else 0)
            for name, kinds in GATE_KINDS.items()}
    pairs = [{'pair': pair, 'documents': [docs[f'{pair.lower()}s'], docs[f'{pair.lower()}r']]}
             for pair in ('P1', 'P2', 'P3')]
    for pair in pairs:
        for doc in pair['documents']:
            doc['pair'] = pair['pair']
    return {'format_pair': {'documents': [judged_doc('dev-ns03-egd-sedation-time'),
                                          judged_doc('dev-a5-colonoscopy-addendum', index=2)]},
            'walk': {'a5_found_answer_changed': True, 'i7_passed': True},
            'i9': [{'measured_at': '2026-12-01T09:00:00+00:00'}, {'measured_at': '2026-12-01T08:40:00+00:00'}],
            'gate_pairs': pairs,
            'throughput': {'measured_documents': sorted(GATE_KINDS), 'running_total_usd': '14.10',
                           'costliest_round_usd': '0.61'},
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
                             (lambda data: data.update(i9=[{}]), 'I9'),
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
            (base / 'input.json').write_text(json.dumps({
                'schema': judge.INPUT_SCHEMA, 'acceptance': 'acceptance.json', 'repo': str(base),
                'decisions': 'DECISIONS.md', 'owner_told': named}), encoding='utf-8')
            data, _, _, _ = judge.load_bundle(base / 'input.json')
            self.assertEqual(data['owner_told'], named)
            self.assertEqual(data['decisions'], judge.decision_rows(TOLD_DECISIONS))
            (base / 'input.json').write_text(json.dumps({'schema': judge.INPUT_SCHEMA, 'acceptance': 'acceptance.json',
                                                         'owner_told': named}), encoding='utf-8')
            self.assertIsNone(judge.load_bundle(base / 'input.json')[0]['decisions'])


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
        }
        for check, change in cases.items():
            with self.subTest(check):
                key = copy.deepcopy(KEY)
                change(key)
                self.assertIn(check, [item['check'] for item in self.check(key)['problems']])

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

    def test_a_folder_is_walked_without_following_links_or_git(self):
        (self.root / 'a').mkdir()
        (self.root / 'a' / 'log.txt').write_text('Quorra Vandelheim', encoding='utf-8')
        (self.root / '.git').mkdir()
        (self.root / '.git' / 'blob').write_text('Quorra Vandelheim', encoding='utf-8')
        os.symlink(self.root / 'a' / 'log.txt', self.root / 'link.txt')
        out = leak_scan.scan(self.canaries, texts=[str(self.root)])
        self.assertEqual(out['leaks'], 1)
        self.assertEqual(len(out['surfaces']), 1)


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
