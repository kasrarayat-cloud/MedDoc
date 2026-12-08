"""Release 3, lane U, phase U1: the customer API's new shapes (FEATURES-SPEC R3-15; rulings D-X-64, D-X-66, D-X-74),
built against the other lanes' contracts with test doubles - lane F's features.for_workspace, lane C's diagnosis rows and
diagnosis_reference, lane A's found answers and their actions, lane R's check on reading - so they run on lane U's own
branch before those lanes merge. Phase U2 adds the same cases over the merged models (laneU AFTER-HOLD.md).

What is held here: every new key is present, [] or null where it does not apply, and nothing of either feature shows
with ICD-10 off, the answer step off, or outside the features' scope (F1); letters A to L by list order, none from the
13th, never the claim's; pointers kept as written, the second check's only where they differ; the official-list note as
stored, or checked again on reading in ONE statement for the diagnoses and the CPT lines together, the stored row never
rewritten, a database error leaving the stored state shown; no status or code ever changed by the note (D358, D-F-4);
a found answer never used by default, its passages the document's words and its reading labelled apart, a conflict
offered as options only with at least two located passages that all fit (D-X-66); the activity's seven sentences
(D-X-74 (d)); the corrected date's who and when from its audit row, never shown with ICD-10 off; the phase 'answering'.
The lead's decisions-4: lane C's stored shapes (SHAPES) are read as lane C's real writer stores them - LaneCWriterTests
codes a round through the shipped job path, so these tests need lanes F's, R's and C's heads and error until they are
merged -; a round stopped with a found answer CPT Studio withdrew is shown as a failed round, its sentence, release 2's
Retry and no Resume (A-Q3). The lead's decisions-6 U-FIX (decisions-5 L-12/A-15): an agent opening a round carrying a
found answer CPT Studio withdrew is offered no approval, over lane A's real rows and rule (WithdrawnRoundActionTests,
which need lane A's head). Synthetic data only.
"""
import io
import json
import tempfile
import uuid
from datetime import date, datetime, timedelta, timezone as dt_timezone
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from django.db import DatabaseError, connection, transaction
from django.test import Client, SimpleTestCase, TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from pypdf import PdfReader

from studio import customer, decisions, exports, jobs, models, operator, record_bundle, state
from studio.fable import client as fable_client
from studio.fable import result as fable_result
from tests.support import coding as f
from tests.support import rounds as r
from tests.support import found_answers as fa
from tests.support.found_answers import Action, FoundAnswersMixin, act
from tests.test_read_audit import member_client

Round = models.CodingRound
T0 = datetime(2026, 11, 20, 8, 0, tzinfo=dt_timezone.utc)
# the CPT line fact (D-X-74 (b) as the lead's D-X-101 amends it), written out so a changed constant fails here
Z1211_FACT = 'Z1211 also reads as ICD-10-CM Z12.11; if it was meant as a diagnosis, it belongs with the diagnoses.'
K210_FACT = 'K210 also reads as ICD-10-CM K21.0; if it was meant as a diagnosis, it belongs with the diagnoses.'


def features(icd10='off', auto_answer='off'):
    """A double of lane F's studio.features: (icd10, auto_answer) for any workspace."""
    return SimpleNamespace(for_workspace=lambda workspace: (icd10, auto_answer))


def round_icd10_double(round_):
    """A double of lane C's jobs.round_icd10 (D-X-54), for a tree without it: the round's context 'icd10' when it is
    'on' or 'checker', None otherwise (a round coded with ICD-10 off keeps release 2's context, with no such key)."""
    context = round_.context if isinstance(round_.context, dict) else {}
    mode = context.get('icd10')
    return mode if mode in ('on', 'checker') else None


# lane C's own reader once it is merged, so these tests hold the real one; the double before that
ROUND_ICD10 = getattr(jobs, 'round_icd10', None) or round_icd10_double


def round_modes():
    """The patch that gives customer the round's ICD-10 mode reader (lane C's, or its double)."""
    return mock.patch.object(jobs, 'round_icd10', ROUND_ICD10, create=True)


def lists(answer=None, raises=None):
    """A double of lane R's studio.reference.icd10cm: check_codes records each call and answers ``answer`` (a dict)."""
    check = mock.Mock(side_effect=raises, return_value=answer if answer is not None else {})
    return SimpleNamespace(check_codes=check)


def reference(state, text='', title=None):
    return {'state': state, 'text': text, **({'title': title} if title else {})}


def dx(line, code, status='ready', *, ref=None, listed_by='reader', **extra):
    """One stored diagnosis row in lane C's shape (R3-7, R3-8): the reader's D lines, the second check's E lines."""
    row = {'line': line, 'code': code, 'status': status, 'reason': 'Stated by the provider.', 'evidence': [],
           'question': None, 'listed_by': listed_by,
           'second_check': None if listed_by == 'checker' else {'agrees': True, 'verdict': 'agree', 'reason': 'Agreed.'},
           'reference': ref if ref is not None else reference('valid', 'Valid for submission in ICD-10-CM FY2027 '
                                                                       '(date of service 2026-10-03).', 'A title')}
    row.update(extra)
    return row


def cpt(line, code, status='ready', *, pointers=None, check_pointers=None, listed_by='reader'):
    """One stored code row (tests.support.rounds.row) with lane C's pointers (fable.result.combine): an L row's
    diagnosis_pointers (the reader's) and its second check's diagnosis_pointers (the checker's
    correct_diagnosis_pointers as written); an M row's own diagnosis_pointers. Lane C's stored shapes (the lead's
    decisions-4 SHAPES), held to lane C's real writer by LaneCWriterTests."""
    row = r.row(code, status, line=line, listed_by=listed_by)
    if pointers is not None:
        row['diagnosis_pointers'] = pointers
    if check_pointers is not None and row['second_check'] is not None:
        row['second_check']['diagnosis_pointers'] = check_pointers
    return row


def fact(code, dotted, state):
    """One entry of lane C's diagnosis_reference['cpt_lines'] (decisions-4 SHAPES): the code as written, its dotted
    reading, and the state of the fact its lookup gave (lane R's)."""
    return {'code': code, 'dotted': dotted, 'state': state}


def coded(codes=(), diagnoses=None, *, cpt_lines=None, context=None, citations=None, state=Round.DONE, icd10='on'):
    """A round double with what customer.coded_round reads: by default coded with ICD-10 on (its context's 'icd10',
    lane C's D-X-54 key); ``icd10=None`` for a round coded with it off (release 2's context)."""
    base = {'service_date': '2026-10-03', **({'icd10': icd10} if icd10 else {})}
    return SimpleNamespace(pk=uuid.uuid4(), state=state, codes=list(codes), diagnoses=diagnoses,
                           diagnosis_reference={'cpt_lines': cpt_lines} if cpt_lines is not None else None,
                           citations=citations or {}, context={**base, **(context or {})}, questions=[],
                           reader_result={}, checker_result={})


class PhaseTests(SimpleTestCase):
    def test_a_round_with_its_second_check_stored_and_not_done_is_answering(self):
        for state_ in (Round.QUEUED, Round.RUNNING):
            with self.subTest(state=state_):
                round_ = SimpleNamespace(state=state_, reader_result={}, checker_result={})
                self.assertEqual(customer.phase(round_), customer.ANSWERING)
        self.assertIn(customer.ANSWERING, customer.BUSY_PHASES)
        # release 2's phases stand: the checker's answer is stored only with DONE by a release-2 worker
        self.assertEqual(customer.phase(SimpleNamespace(state=Round.RUNNING, reader_result={}, checker_result=None)),
                         customer.CHECKING)
        self.assertEqual(customer.phase(SimpleNamespace(state=Round.DONE, reader_result={}, checker_result={})),
                         customer.DONE)


class FeatureGateTests(SimpleTestCase):
    def test_without_lane_fs_module_both_features_are_off(self):
        with mock.patch.object(customer, '_features', None):
            self.assertEqual(customer.feature_modes(object()), ('off', 'off'))

    def test_the_features_are_read_through_lane_fs_scope_only(self):
        with mock.patch.object(customer, '_features', features('checker', 'auto')):
            self.assertEqual(customer.feature_modes(object()), ('checker', 'auto'))
        self.assertEqual(customer.ICD10_ON, ('on', 'checker'))

    def test_a_round_coded_with_icd10_off_shows_nothing_of_the_diagnoses(self):
        # U-Q1: the round's own mode decides what is shown - the page's rows take no live setting at all (the page's
        # cases with the setting on and off are EncounterTests'); a round coded with ICD-10 off is release 2's, and
        # nothing is checked
        round_ = coded([cpt('L1', '45385', pointers=['D1'])], [dx('D1', 'K63.5', ref=reference('not_checked'))],
                       cpt_lines={'L1': fact('45385', '453.85', 'not_checked')}, icd10=None)
        double = lists({'K63.5': reference('valid', 'Valid.')})
        with round_modes(), mock.patch.object(customer, '_icd10cm', double):
            codes, diagnoses = customer.coded_rows(round_, {}, True)
        self.assertEqual(diagnoses, [])
        self.assertEqual([(c['diagnoses'], c['second_check_diagnoses'], c['reference']) for c in codes],
                         [([], None, None)])
        double.check_codes.assert_not_called()

    def test_a_round_coded_with_icd10_on_is_shown_and_decided_by_its_own_mode(self):
        # U-Q1 as decisions-3 revised it (D-X-54): shown by the round's own mode, with its pointers, its facts and its
        # decisions, and decided by it - a reviewer has the controls, a viewer none, and nothing else differs
        decided = SimpleNamespace(pk=uuid.uuid4(), action='approve', reviewer=SimpleNamespace(label=lambda: 'Reviewer'),
                                  created_at=T0, note='')
        for mode in ('on', 'checker'):
            round_ = coded([cpt('L1', 'Z1211', pointers=['D1', 'D2'])], [dx('D1', 'K63.5'), dx('D2', 'Z12.11')],
                           cpt_lines={'L1': fact('Z1211', 'Z12.11', 'valid')}, icd10=mode)
            with self.subTest(mode=mode), round_modes(), mock.patch.object(customer, '_icd10cm', lists()):
                codes, reviewer = customer.coded_rows(round_, {'D1': decided}, True)
                _codes, viewer = customer.coded_rows(round_, {'D1': decided}, False)
                self.assertEqual([item['code'] for item in reviewer], ['K63.5', 'Z12.11'])
                self.assertEqual([item['allowed_actions'] for item in reviewer], [['revoke'], ['approve', 'reject']])
                self.assertEqual([item['allowed_actions'] for item in viewer], [[], []])
                self.assertEqual(viewer[0]['decision']['action'], 'approve', 'a decision made is shown to everyone')
                self.assertEqual([p['letter'] for p in codes[0]['diagnoses']], ['A', 'B'])
                self.assertEqual(codes[0]['reference'], {'text': Z1211_FACT})
                self.assertEqual([{**item, 'allowed_actions': []} for item in reviewer], viewer,
                                 'only the controls differ')

    def test_without_lane_cs_reader_no_round_shows_diagnoses(self):
        round_ = coded([cpt('L1', '45385')], [dx('D1', 'K63.5')])
        with mock.patch.object(jobs, 'round_icd10', None, create=True):
            self.assertEqual(customer.coded_rows(round_, {}, True)[1], [])
        self.assertIsNone(customer.round_icd10_mode(None))

    def test_before_a_done_round_the_keys_are_empty(self):
        round_ = coded([cpt('L1', '45385')], [dx('D1', 'K63.5')], state=Round.RUNNING)
        with round_modes():
            self.assertEqual(customer.coded_rows(round_, {}, True), ([], []))


class DiagnosisTests(SimpleTestCase):
    def rows(self, round_, current=None, can_review=True, answer=None, raises=None):
        double = lists(answer, raises)
        with round_modes(), mock.patch.object(customer, '_icd10cm', double):
            codes, diagnoses = customer.coded_rows(round_, current or {}, can_review)
        return codes, diagnoses, double.check_codes

    def test_letters_label_the_list_in_its_order_and_none_from_the_thirteenth(self):
        stored = [dx(f'D{n}', f'K{n:02d}.0') for n in range(1, 14)] + [dx('E1', 'Z12.11', listed_by='checker')]
        _codes, diagnoses, _check = self.rows(coded([], stored))
        self.assertEqual([item['letter'] for item in diagnoses], list('ABCDEFGHIJKL') + [None, None])
        self.assertEqual([item['line'] for item in diagnoses][-2:], ['D13', 'E1'])

    def test_pointers_are_kept_as_written_and_the_second_checks_shown_only_where_they_differ(self):
        stored = [dx('D1', 'K63.5'), dx('D2', 'Z12.11'), dx('E1', 'K21.00', listed_by='checker')]
        codes, _diagnoses, _check = self.rows(coded([
            cpt('L1', '45385', pointers=['D2', 'D1'], check_pointers=['D2', 'D1']),  # the same: none beside
            cpt('L2', '45380', pointers=['D1', 'D9'], check_pointers=['E1']),  # differs; D9 names no diagnosis
            cpt('L3', '43239'),  # no pointers given
            cpt('M1', '45378', listed_by='checker', pointers=['E1'])], stored))
        self.assertEqual(codes[0]['diagnoses'], [{'letter': 'B', 'line': 'D2', 'code': 'Z12.11'},
                                                 {'letter': 'A', 'line': 'D1', 'code': 'K63.5'}])
        self.assertIsNone(codes[0]['second_check_diagnoses'])
        self.assertEqual(codes[1]['diagnoses'], [{'letter': 'A', 'line': 'D1', 'code': 'K63.5'},
                                                 {'letter': None, 'line': 'D9', 'code': None}])
        self.assertEqual(codes[1]['second_check_diagnoses'], [{'letter': 'C', 'line': 'E1', 'code': 'K21.00'}])
        self.assertEqual((codes[2]['diagnoses'], codes[2]['second_check_diagnoses']), ([], None))
        self.assertEqual((codes[3]['diagnoses'], codes[3]['second_check_diagnoses']),
                         ([{'letter': 'C', 'line': 'E1', 'code': 'K21.00'}], None))
        self.assertEqual(len(codes[1]['diagnoses']), 2, 'nothing is capped or dropped')

    def test_a_pointer_is_read_as_lane_c_reads_it_and_a_single_value_is_one_pointer(self):
        # refutation round 1, contract-0 and truth-2: lane C's one reading of a pointer (fable.result.resolve_pointers:
        # white space and letter case aside; a single value read as a list of one), the console's too
        # (dangling_pointers) - the page looked a pointer up by its exact text, and dropped a single value
        stored = [dx('D1', 'K63.5'), dx('D2', 'Z12.11'), dx('E1', 'K21.00', listed_by='checker')]
        round_ = coded([cpt('L1', '45385', pointers=['d1', 'D2 ', ' e1'], check_pointers=['D1', 'D2', 'E1']),
                        cpt('L2', '45380', pointers='D1', check_pointers='d2'),
                        cpt('L3', '45378', pointers=['x9', 'D1'], check_pointers=['X9 ', 'd1'])], stored)
        codes, _diagnoses, _check = self.rows(round_)
        a, b, c = ({'letter': 'A', 'line': 'D1', 'code': 'K63.5'}, {'letter': 'B', 'line': 'D2', 'code': 'Z12.11'},
                   {'letter': 'C', 'line': 'E1', 'code': 'K21.00'})
        self.assertEqual((codes[0]['diagnoses'], codes[0]['second_check_diagnoses']), ([a, b, c], None),
                         'named as written another way: the same diagnoses, so no second check beside them')
        self.assertEqual((codes[1]['diagnoses'], codes[1]['second_check_diagnoses']), ([a], [b]), 'one each, and they differ')
        self.assertEqual((codes[2]['diagnoses'], codes[2]['second_check_diagnoses']),
                         ([{'letter': None, 'line': 'x9', 'code': None}, a], None), 'the same pointer naming none, kept as written')
        # the reader's pointers that name no diagnosis are the console's, no more and no fewer
        console = [(item['item'], item['pointer']) for item in fable_result.dangling_pointers(round_.codes, stored)
                   if item['whose'] != 'second check']
        self.assertEqual([(code['line'], pointer['line']) for code in codes for pointer in code['diagnoses']
                          if pointer['code'] is None], console)

    def test_a_diagnosis_review_no_line_holds_says_how_it_reaches_each_line(self):
        # refutation round 1, truth-0: D-X-52 sends every D and E line to review for each diagnosis review no D line holds;
        # lane C counts them on each D line (second_check['unplaced']). Each D line says how: named by its line or its code
        # but not both (release 2's words), reached by one naming another diagnosis line (release 2's words, joined), or
        # by one naming none of them - never "names none of these lines" of a review that names one
        stored = [dx('D1', 'K21.0'), dx('D2', 'K63.5'), dx('D3', 'Z12.11'), dx('E1', 'K57.30', listed_by='checker')]
        for row in stored[:3]:
            row['second_check'] = {'agrees': None, 'verdict': None, 'reason': None, 'reviews': 0, 'unplaced': 1}
        reviews = {'its line, another code': {'line': 'D1', 'code': 'K21.00', 'reason': 'R.'},
                   'another line': {'line': 'd2', 'code': 'K21.00', 'reason': 'R.'},
                   'its code, no line': {'line': 'D7', 'code': 'K210', 'reason': 'R.'},
                   'no line, no code': {'line': 'D7', 'code': 'Z99.99', 'reason': 'R.'},
                   'the second check\'s line': {'line': 'E1', 'code': 'K57.31', 'reason': 'R.'},
                   # refutation round 2, repairs-3: another line's code reaches that line, as its label does (release 2's
                   # placement counts a code as a line) - "names none of these lines" is never said of it
                   'another line\'s code, no line': {'line': 'D7', 'code': 'K635', 'reason': 'R.'},
                   'the second check\'s code, no line': {'line': 'D9', 'code': 'K57.30', 'reason': 'R.'},
                   'another line\'s code, no line at all': {'code': 'Z12.11', 'reason': 'R.'}}
        expected = {'its line, another code': customer.UNMATCHED_CHECK, 'another line': customer.REACHED_CHECK,
                    'its code, no line': customer.UNMATCHED_CHECK, 'no line, no code': customer.UNPLACED_CHECK,
                    'the second check\'s line': customer.REACHED_CHECK,
                    'another line\'s code, no line': customer.REACHED_CHECK,
                    'the second check\'s code, no line': customer.REACHED_CHECK,
                    'another line\'s code, no line at all': customer.REACHED_CHECK}
        for name, review in reviews.items():
            with self.subTest(review=name):
                round_ = coded([], [dict(row) for row in stored])
                round_.checker_result = {'diagnosis_reviews': [review]}
                _codes, diagnoses, _check = self.rows(round_)
                self.assertEqual(diagnoses[0]['second_check'], {'agrees': None, 'reason': expected[name]})
        self.assertEqual(customer.REACHED_CHECK, 'The second check made a comment that could not be tied to one line, '
                                                 'so this code needs your review.', "release 2's own words")
        # beside a line's own verdict, each sentence follows it
        round_ = coded([], [dict(row) for row in stored])
        round_.diagnoses[0] = {**stored[0], 'second_check': {'agrees': True, 'verdict': 'agree', 'reason': 'Agreed.',
                                                             'reviews': 1, 'unplaced': 3}}
        round_.checker_result = {'diagnosis_reviews': [reviews['another line'], reviews['its code, no line'],
                                                       reviews['no line, no code']]}
        _codes, diagnoses, _check = self.rows(round_)
        self.assertEqual(diagnoses[0]['second_check']['reason'], ' '.join(
            ['Agreed.', customer.ALSO_UNMATCHED, customer.REACHED_CHECK, customer.ALSO_UNPLACED]))
        # a row whose stored count is not the reviews read now keeps lane C's count, read as before
        round_.diagnoses[0]['second_check']['unplaced'] = 5
        _codes, diagnoses, _check = self.rows(round_)
        self.assertEqual(diagnoses[0]['second_check']['reason'], 'Agreed. ' + customer.ALSO_UNPLACED)

    def test_a_stored_note_is_shown_as_stored_and_nothing_is_checked_again(self):
        stored = [dx('D1', 'K21.0', ref=reference('header', 'A category in FY2027, not valid for submission. Valid codes '
                                                              'under it: K21.00, K21.01.', 'Reflux with esophagitis'))]
        _codes, diagnoses, check = self.rows(coded([], stored))
        self.assertEqual(diagnoses[0]['reference'], {'state': 'header', 'checked_on_read': False, 'text': (
            'A category in FY2027, not valid for submission. Valid codes under it: K21.00, K21.01.')})
        self.assertEqual(diagnoses[0]['title'], 'Reflux with esophagitis')
        check.assert_not_called()

    def test_a_stored_note_stays_as_stored_when_its_code_is_checked_again_for_another_row(self):
        # the check on reading answers for a code another row needs (stored not_checked); a row whose stored state is
        # readable and final keeps its stored note - only a state among RECHECK_STATES takes the fresh fact (test wave
        # 1: the mutant U-16, the stored state's condition removed, survived the test above, whose lookup never runs)
        stored = [dx('D1', 'K21.00'), dx('D2', 'K21.00', ref=reference('not_checked'))]
        answer = {'K21.00': reference('header', 'A category in FY2027, not valid for submission.', 'Title')}
        _codes, diagnoses, check = self.rows(coded([], stored), answer=answer)
        self.assertEqual(check.call_count, 1)
        self.assertEqual(diagnoses[0]['reference'], {'state': 'valid', 'checked_on_read': False, 'text': (
            'Valid for submission in ICD-10-CM FY2027 (date of service 2026-10-03).')})
        self.assertEqual((diagnoses[1]['reference']['state'], diagnoses[1]['reference']['checked_on_read']),
                         ('header', True))

    def test_stored_states_are_checked_again_on_reading_in_one_statement_for_diagnoses_and_cpt_lines(self):
        stored = [dx('D1', 'K74.0A', ref=reference('not_installed')), dx('D2', 'Z86.17', ref=reference('not_checked')),
                  dx('D3', 'K63.5', ref=reference('no_release_for_date', 'No installed ICD-10-CM release covers '
                                                                         '2027-10-02.')),
                  dx('D4', 'K21.00'), dx('D5', 'Z87.890', ref={'garbled': True})]
        answer = {code: reference('valid', f'Valid for submission in ICD-10-CM FY2027 ({code}).', 'Title')
                  for code in ('K74.0A', 'Z86.17', 'K63.5', 'Z87.890', 'Z1211')}
        codes, diagnoses, check = self.rows(coded(
            [cpt('L1', 'Z1211')], stored, context={'service_date': '2026-10-01', 'service_date_corrected': '2026-10-03'},
            cpt_lines={'L1': fact('Z1211', 'Z12.11', 'not_installed')}), answer=answer)
        self.assertEqual(check.call_count, 1, 'one statement for every stored state checked again')
        (codes_checked, service_date), _kwargs = check.call_args
        self.assertEqual(sorted(codes_checked), ['K63.5', 'K74.0A', 'Z1211', 'Z86.17', 'Z87.890'])
        self.assertEqual(service_date, date(2026, 10, 3), 'the corrected date of the round, never the typed one')
        for item in diagnoses[:3] + diagnoses[4:]:
            with self.subTest(line=item['line']):
                self.assertIs(item['reference']['checked_on_read'], True)
                self.assertTrue(item['reference']['text'].endswith(' Checked when this page was opened.'))
                self.assertEqual(item['reference']['state'], 'valid')
        self.assertIs(diagnoses[3]['reference']['checked_on_read'], False)  # D4 was stored valid: as stored
        self.assertEqual(codes[0]['reference'], {'text': Z1211_FACT})
        self.assertEqual(stored[0]['reference'], reference('not_installed'), 'the stored row is never rewritten')

    def test_a_database_error_on_reading_leaves_each_stored_state_shown(self):
        stored = [dx('D1', 'K74.0A', ref=reference('not_checked'))]
        codes, diagnoses, check = self.rows(coded(
            [cpt('L1', 'Z1211')], stored, cpt_lines={'L1': fact('Z1211', 'Z12.11', 'not_checked')}),
            raises=DatabaseError('the lists cannot be read'))
        self.assertEqual(check.call_count, 1)
        self.assertEqual(diagnoses[0]['reference'], {'state': 'not_checked', 'text': customer.NOT_CHECKED_TEXT,
                                                     'checked_on_read': False})
        self.assertIsNone(codes[0]['reference'], 'a fact that could not be told is not claimed')

    def test_without_lane_rs_module_the_stored_states_are_shown(self):
        round_ = coded([], [dx('D1', 'K74.0A', ref=reference('not_installed'))])
        with round_modes(), mock.patch.object(customer, '_icd10cm', None):
            _codes, diagnoses = customer.coded_rows(round_, {}, True)
        self.assertEqual(diagnoses[0]['reference'], {'state': 'not_installed', 'text': customer.NOT_INSTALLED_TEXT,
                                                     'checked_on_read': False})

    def test_the_cpt_line_fact_only_for_a_code_in_an_installed_release(self):
        facts = {'L1': fact('Z1211', 'Z12.11', 'valid'), 'L2': fact('K210', 'K21.0', 'header'),
                 'L3': fact('G0105', 'G01.05', 'not_icd10cm'), 'L4': fact('K5730', 'K57.30', 'not_checked')}
        codes, _diagnoses, _check = self.rows(coded(
            [cpt('L1', 'Z1211'), cpt('L2', 'K210'), cpt('L3', 'G0105'), cpt('L4', 'K5730'), cpt('L5', '45385')], [],
            cpt_lines=facts), answer={'K5730': reference('not_icd10cm', 'Not a code.')})
        self.assertEqual([c['reference'] for c in codes], [
            {'text': Z1211_FACT},
            {'text': K210_FACT}, None, None, None])
        self.assertEqual([c['status'] for c in codes], ['ready'] * 5, 'its status unchanged (D-F-41)')

    def test_the_note_never_changes_a_status_a_code_or_an_action(self):
        # D358, D-F-4: whatever the official list says, the row shows what the coding review returned
        states = ['valid', 'header', 'not_in_release', 'not_icd10cm', 'not_a_shape', 'date_unknown']
        stored = [dx(f'D{n + 1}', f'K{n:02d}.9', status=status, ref=reference(state, 'A note.'))
                  for n, (state, status) in enumerate(zip(states, ['ready', 'needs_review', 'ready', 'needs_review',
                                                                    'ready', 'not_supported']))]
        _codes, diagnoses, _check = self.rows(coded([], stored))
        self.assertEqual([(item['code'], item['status']) for item in diagnoses],
                         [(row['code'], row['status']) for row in stored])
        self.assertEqual([item['allowed_actions'] for item in diagnoses],
                         [['approve', 'reject']] * 5 + [[]])

    def test_a_diagnosis_no_decision_can_hold_offers_no_action(self):
        _codes, diagnoses, _check = self.rows(coded([], [dx('D1', 'K63.5 (polyp)'), dx('D2', 'Z86.0100 ')]))
        self.assertEqual([item['allowed_actions'] for item in diagnoses], [[], []])
        self.assertEqual([item['code'] for item in diagnoses], ['K63.5 (polyp)', 'Z86.0100 '], 'shown as written')

    def test_a_diagnosis_is_decided_by_its_line_and_carries_its_quotes(self):
        decided = SimpleNamespace(pk=uuid.uuid4(), action='approve', reviewer=SimpleNamespace(label=lambda: 'Reviewer'),
                                  created_at=T0, note='')
        round_ = coded([], [dx('D1', 'K63.5'), dx('D2', 'Z12.11')],
                       citations={'D1': [{'text': 'A 9 mm polyp was removed.', 'page': 2}]})
        _codes, diagnoses, _check = self.rows(round_, current={'D1': decided})
        self.assertEqual(diagnoses[0]['decision']['action'], 'approve')
        self.assertEqual(diagnoses[0]['allowed_actions'], ['revoke'])
        self.assertEqual(diagnoses[0]['quotes'], [{'text': 'A 9 mm polyp was removed.', 'page': 2}])
        self.assertIsNone(diagnoses[1]['decision'])
        _codes, viewer, _check = self.rows(round_, current={'D1': decided}, can_review=False)
        self.assertEqual([item['allowed_actions'] for item in viewer], [[], []])

    def test_the_rounds_date_of_service_is_the_corrected_one_when_there_is_one(self):
        read = lambda context: customer.round_service_date(SimpleNamespace(context=context))
        self.assertEqual(read({'service_date': '2026-09-30'}), date(2026, 9, 30))
        self.assertEqual(read({'service_date': '2026-09-30', 'service_date_corrected': '2026-10-01'}), date(2026, 10, 1))
        self.assertIsNone(read({'service_date': '2026-09-30', 'service_date_corrected': '2026-13-40'}),
                          'a corrected date that cannot be read is never replaced by the typed one')
        self.assertIsNone(read({'service_date': '20260930'}))
        self.assertIsNone(read({}))
        # lane C's reader takes the corrected date as a text or as {'date': ...}; the page and the reports read both
        self.assertEqual(read({'service_date': '2026-09-30', 'service_date_corrected': {'date': '2026-10-01'}}),
                         date(2026, 10, 1))
        self.assertEqual(customer.context_corrected_date({'service_date_corrected': {'date': '2026-10-01'}}),
                         '2026-10-01')
        for value in (None, '', '  ', {}, {'date': ''}, 20261001):
            with self.subTest(value=value):
                self.assertIsNone(customer.context_corrected_date({'service_date_corrected': value}))


def found_row(question_key='q1', outcome='answered', accepted=True, quotes=None, answer='The polyp was removed '
              'with a snare.', round_id=None):
    return SimpleNamespace(pk=uuid.uuid4(), round_id=round_id, question_key=question_key, question='How was it removed?',
                           outcome=outcome, accepted=accepted, answer=answer,
                           quotes=quotes if quotes is not None else [
                               {'text': 'The polyp was removed with a cold snare.', 'page': 2, 'start': 0, 'end': 9}])


def action(found, name, at, actor=None):
    return SimpleNamespace(found_answer_id=found.pk, action=name, created_at=at, actor=actor,
                           actor_id=actor.pk if actor is not None else None)


class FoundAnswerTests(SimpleTestCase):
    def test_an_accepted_answer_is_found_with_its_passages_and_its_reading_apart_and_nothing_used(self):
        row = found_row(answer='Claude read it as removed with a snare.')
        shown = customer.question_found(row, {})
        self.assertEqual(shown, {'id': str(row.pk), 'state': 'found',
                                 'reading': 'The system read it as removed with a snare.',  # display hygiene
                                 'quotes': [{'text': 'The polyp was removed with a cold snare.', 'page': 2}],
                                 'options': []})
        self.assertNotIn('use', shown)  # no default use (D-F-35)

    def test_what_is_not_shown(self):
        cases = {'unconfirmed': found_row(accepted=False), 'not_in_document': found_row(outcome='not_in_document'),
                 'an unknown outcome': found_row(outcome='maybe'), 'no passage': found_row(quotes=[]),
                 'a conflict with no located passage': found_row(outcome='conflicting', quotes=[])}
        for name, row in cases.items():
            with self.subTest(name):
                self.assertIsNone(customer.question_found(row, {}))
        acted = found_row()
        self.assertIsNone(customer.question_found(acted, {acted.pk: [action(acted, 'rejected', T0)]}))
        self.assertIsNone(customer.question_found(None, {}))

    def test_not_documented_is_not_found_with_no_passage_and_no_reading(self):
        row = found_row(outcome='not_documented', answer='Nothing says how.')
        self.assertEqual(customer.question_found(row, {}), {'id': str(row.pk), 'state': 'not_found', 'reading': None,
                                                             'quotes': [], 'options': []})

    def test_a_conflict_is_offered_as_options_only_with_two_located_passages_that_all_fit(self):
        two = [{'text': 'Colonoscopy with biopsy.', 'page': 1}, {'text': 'No biopsy was taken.', 'page': 2}]
        row = found_row(outcome='conflicting', quotes=two, answer='The title says a biopsy was taken.')
        shown = customer.question_found(row, {})
        self.assertEqual(shown['state'], 'conflicting')
        self.assertIsNone(shown['reading'], 'a conflict carries no reading that could lead to one side')
        self.assertEqual(shown['options'], [
            {'text': 'Colonoscopy with biopsy.', 'page': 1, 'choice': 'The document says: «Colonoscopy with biopsy.» (page 1)'},
            {'text': 'No biopsy was taken.', 'page': 2, 'choice': 'The document says: «No biopsy was taken.» (page 2)'}])
        one = customer.question_found(found_row(outcome='conflicting', quotes=two[:1]), {})
        self.assertEqual((one['options'], one['quotes']), ([], two[:1]), 'one passage is help, never an option')
        long = [two[0], {'text': 'x' * 1990, 'page': None}]
        too_long = customer.question_found(found_row(outcome='conflicting', quotes=long), {})
        self.assertEqual(too_long['options'], [], 'offering some passages and not others would be selective')
        self.assertEqual(len(too_long['quotes']), 2)

    def test_the_options_edge_is_the_answers_own_limit(self):
        head = len(customer.CHOSEN_TEXT_NO_PAGE.format(text=''))
        fits = {'text': 'y' * (models.CodingAnswer.MAX_CHARS - head), 'page': None}
        over = {'text': 'y' * (models.CodingAnswer.MAX_CHARS - head + 1), 'page': None}
        other = {'text': 'Another passage.', 'page': None}
        self.assertEqual(len(customer.found_options([fits, other])), 2)
        self.assertEqual(customer.found_options([over, other]), [])

    def test_a_passage_with_no_page_is_rendered_without_one(self):
        self.assertEqual(customer.chosen_text({'text': 'Two biopsies.', 'page': None}), 'The document says: «Two biopsies.»')
        self.assertEqual(customer.chosen_text({'text': 'Two biopsies.', 'page': 3}),
                         'The document says: «Two biopsies.» (page 3)')

    def test_each_question_carries_its_found_answer_and_none_with_the_answer_step_off(self):
        round_ = coded()
        round_.questions = [{'id': 'q1', 'text': 'How was the polyp removed?', 'lines': []},
                            {'id': 'q2', 'text': 'Was a biopsy taken?', 'lines': []}]
        mine = found_row('q1', round_id=round_.pk)
        other = found_row('q2', round_id=uuid.uuid4())  # another round's: never shown on this one
        record = customer.FoundRecord({mine.pk: mine, other.pk: other}, {})
        shown = customer.page_questions(round_, record, 'show', [])
        self.assertEqual([item['found'] and item['found']['id'] for item in shown], [str(mine.pk), None])
        self.assertEqual([item['found'] for item in customer.page_questions(round_, record, 'off', [])], [None, None])
        self.assertEqual(shown[0]['id'], decisions.question_id(round_, round_.questions[0]))

    def test_one_rule_says_what_the_practice_may_be_shown_whether_or_not_it_was_acted_on(self):
        # found_shown_state is question_found's rule without the acts, read by the reports and the records (R3-17)
        cases = {'found': (found_row(), 'found'), 'unconfirmed': (found_row(accepted=False), None),
                 'conflict': (found_row(outcome='conflicting'), 'conflicting'),
                 'conflict with no passage': (found_row(outcome='conflicting', quotes=[]), None),
                 'not documented': (found_row(outcome='not_documented', quotes=[]), 'not_found'),
                 'not in the document': (found_row(outcome='not_in_document'), None),
                 'an outcome the finder may not give': (found_row(outcome='maybe'), None)}
        for name, (row, expected) in cases.items():
            with self.subTest(name):
                self.assertEqual(customer.found_shown_state(row), expected)
                self.assertEqual(customer.found_reading(row) is not None, expected == 'found', 'a reading only when found')
        self.assertIsNone(customer.found_shown_state(None))

    def test_in_force_is_the_latest_act_a_use_as_of_a_moment(self):
        row = found_row()
        member = SimpleNamespace(pk=uuid.uuid4(), label=lambda: 'Reviewer')
        used = action(row, 'used', T0, member)
        gone = action(row, 'withdrawn', T0 + timedelta(hours=2))
        self.assertTrue(customer.found_in_force([used]))
        self.assertFalse(customer.found_in_force([used, gone]))
        self.assertTrue(customer.found_in_force([used, gone], until=T0 + timedelta(hours=1)), 'as of before the withdrawal')
        self.assertFalse(customer.found_in_force([used], until=T0 - timedelta(seconds=1)), 'not yet used then')
        self.assertTrue(customer.found_in_force([action(row, 'used_auto', T0)]))
        for name in ('rejected', 'changed'):
            self.assertFalse(customer.found_in_force([used, action(row, name, T0 + timedelta(minutes=1), member)]))
        self.assertFalse(customer.found_in_force([]))
        self.assertEqual(customer.act_by(used, {member.pk}), 'Reviewer')
        self.assertEqual(customer.act_by(used, set()), 'CPT Studio', 'anyone but a member reads as CPT Studio')
        self.assertEqual(customer.act_by(action(row, 'used_auto', T0), {member.pk}), 'CPT Studio')


class AnswerRowsTests(SimpleTestCase):
    member = SimpleNamespace(pk=uuid.uuid4(), label=lambda: 'Reviewer')

    def typed(self, text, at, chosen_from=None):
        return SimpleNamespace(pk=uuid.uuid4(), question='Was a biopsy taken?', answer=text, answered_at=at,
                               answered_by=self.member, chosen_from_id=chosen_from)

    def test_each_kind_of_answer_and_who_gave_it(self):
        used, auto, withdrawn, rejected, changed, untouched = (found_row(f'q{n}') for n in range(6))
        conflict = found_row('q9', outcome='conflicting', quotes=[{'text': 'Biopsy taken.', 'page': 1},
                                                                    {'text': 'No biopsy.', 'page': 2}])
        actions = {used.pk: [action(used, 'used', T0 + timedelta(minutes=1), self.member)],
                   auto.pk: [action(auto, 'used_auto', T0 + timedelta(minutes=2))],
                   withdrawn.pk: [action(withdrawn, 'used', T0 + timedelta(minutes=3), self.member),
                                  action(withdrawn, 'withdrawn', T0 + timedelta(days=2))],
                   rejected.pk: [action(rejected, 'rejected', T0, self.member)],
                   changed.pk: [action(changed, 'used', T0, self.member), action(changed, 'changed', T0, self.member)]}
        record = customer.FoundRecord({row.pk: row for row in (used, auto, withdrawn, rejected, changed, untouched,
                                                               conflict)}, actions)
        rows = [self.typed('Yes, from the cecum.', T0 - timedelta(minutes=5)),
                self.typed('The document says: «No biopsy.» (page 2)', T0 + timedelta(minutes=4), chosen_from=conflict.pk)]
        out = customer.answer_rows_json(rows, record, {self.member.pk}, running=False)
        self.assertEqual([item['kind'] for item in out], ['practice', 'found', 'found', 'found', 'chosen'])
        practice, by_member, automatic, gone, chosen = out
        self.assertEqual((practice['quotes'], practice['reading'], practice['can_change'], practice['withdrawn']),
                         ([], None, False, None))
        self.assertEqual((by_member['by'], by_member['answer'], by_member['id']), ('Reviewer', '', str(used.pk)))
        self.assertEqual(by_member['reading'], 'The polyp was removed with a snare.')
        self.assertEqual(by_member['quotes'], [{'text': 'The polyp was removed with a cold snare.', 'page': 2}])
        self.assertEqual(automatic['by'], 'CPT Studio', 'the automatic round has no actor (D-F-44)')
        self.assertEqual(gone['withdrawn'], '2026-11-22T08:00:00Z')
        self.assertEqual(gone['at'], '2026-11-20T08:03:00Z', 'a withdrawn answer keeps the time it was used')
        self.assertIs(gone['can_change'], True, 'a withdrawn answer keeps Change')
        self.assertEqual((chosen['quotes'], chosen['can_change']), ([{'text': 'No biopsy.', 'page': 2}], False))
        self.assertNotIn(str(rejected.pk), [item['id'] for item in out])
        self.assertNotIn(str(changed.pk), [item['id'] for item in out])
        self.assertNotIn(str(untouched.pk), [item['id'] for item in out], 'an answer nobody used is not an answer')
        busy = customer.answer_rows_json(rows, record, {self.member.pk}, running=True)
        self.assertEqual([item['can_change'] for item in busy], [False] * 5)

    def test_an_act_of_anyone_but_a_member_reads_as_cpt_studios(self):
        row = found_row()
        stranger = SimpleNamespace(pk=uuid.uuid4(), label=lambda: 'Operator Name')
        record = customer.FoundRecord({row.pk: row}, {row.pk: [action(row, 'used', T0, stranger)]})
        self.assertEqual(customer.answer_rows_json([], record, {self.member.pk}, False)[0]['by'], 'CPT Studio')


def event(name, data=None, actor=None, at=T0):
    return SimpleNamespace(event=name, data=data or {}, actor=actor, actor_id=actor.pk if actor else None,
                           created_at=at)


class ActivityTests(SimpleTestCase):
    member = SimpleNamespace(pk=uuid.uuid4(), label=lambda: 'Reviewer')

    def text(self, name, data=None, actor=None):
        return customer._activity_text(event(name, data, actor), {}, {self.member.pk})

    def test_the_seven_sentences(self):
        self.assertEqual(self.text('answers.searched', {'questions': 3, 'accepted': 2, 'rows': 3}),
                         'The coding review found answers to 2 of 3 questions in the document.')
        self.assertEqual(self.text('answers.searched', {'questions': 1, 'accepted': 0, 'rows': 1}),
                         'The coding review looked for the answers in the document and found none.')
        self.assertEqual(self.text('coding.round_queued', {'trigger': 'answers', 'automatic': True}),
                         'The coding review started again with the answers it found in the document.')
        self.assertEqual(self.text('answers.found_used', {'count': 2}, self.member),
                         'Reviewer used 2 answers found in the document.')
        self.assertEqual(self.text('answers.found_used', {'count': 1}, self.member),
                         'Reviewer used 1 answer found in the document.')
        self.assertEqual(self.text('answers.found_changed', {'found_answer': str(uuid.uuid4())}, self.member),
                         'Reviewer changed an answer found in the document.')
        self.assertEqual(self.text('answers.found_withdrawn', {'count': 3}),
                         'CPT Studio withdrew 3 answers found in the document.')
        self.assertEqual(self.text('encounter.service_date_corrected', {}, self.member),
                         'Reviewer corrected the date of service.')
        self.assertEqual(self.text('answers.found_rejected', {'count': 2}, self.member),
                         'Reviewer marked 2 answers found in the document as not right.')

    def test_no_sentence_claims_what_did_not_happen(self):
        self.assertEqual(self.text('answers.searched', {'questions': 0, 'accepted': 0, 'reason': 'busy'}), '')
        self.assertEqual(self.text('answers.searched', {'questions': 2, 'accepted': 3}), '')
        self.assertEqual(self.text('answers.found_used', {'count': 0}, self.member), '')
        self.assertEqual(self.text('coding.round_queued', {'trigger': 'answers'}, self.member), '')  # release 2's
        self.assertEqual(self.text('answers.found_withdrawn', {'count': 1}, self.member),
                         'CPT Studio withdrew 1 answer found in the document.', 'a withdrawal is always the operator\'s')

    def test_the_events_are_read_by_name(self):
        for name in customer.RELEASE_3_EVENTS:
            self.assertIn(name, customer.ACTIVITY_EVENTS)


class CorrectedDateTests(SimpleTestCase):
    member = SimpleNamespace(pk=uuid.uuid4(), label=lambda: 'Owner')

    def read(self, events):
        return customer.ActivityRead({}, {self.member.pk}, events)

    def test_who_and_when_are_the_audit_rows_never_the_date_in_it(self):
        enc = SimpleNamespace(user_values={'service_date': '2026-09-30', 'service_date_corrected': '2026-10-01'})
        events = [event('encounter.service_date_corrected', {}, self.member, T0),
                  event('encounter.service_date_corrected', {}, self.member, T0 + timedelta(hours=1))]
        self.assertEqual(customer.service_date_corrected_json(enc, self.read(events), True),
                         {'date': '2026-10-01', 'by': 'Owner', 'at': '2026-11-20T09:00:00Z'})
        self.assertIsNone(customer.service_date_corrected_json(enc, self.read(events), False), 'ICD-10 off: nothing reads it')
        self.assertEqual(customer.service_date_corrected_json(enc, self.read([]), True),
                         {'date': '2026-10-01', 'by': 'CPT Studio', 'at': None})
        for value in ('', '2026-10-1', None, {'date': '2026-10-01'}):
            with self.subTest(value=value):
                bad = SimpleNamespace(user_values={'service_date_corrected': value})
                self.assertIsNone(customer.service_date_corrected_json(bad, self.read(events), True))


def carries_withdrawn(rule):
    """The patch that puts ``rule`` in place of lane A's jobs.automatic_carries_withdrawn: made only on a tree without
    lane A's models (lane U's own), and on a tree with them patched as it is there - so a rule renamed fails these tests
    instead of being made for them."""
    return mock.patch.object(jobs, 'automatic_carries_withdrawn', rule,
                             create=getattr(models, 'FoundAnswerAction', None) is None)


class WithdrawnStopTests(SimpleTestCase):
    """The lead's decisions-4 A-Q3: a round stopped - cancelled - carrying a found answer CPT Studio withdrew is never
    resumed (lane A's jobs.automatic_carries_withdrawn, the rule jobs.resume refuses it by), so the page shows it as a
    failed round: its sentence, no Resume, and release 2's Retry exactly when decisions.retry_offered offers it. Lane
    A's rule is a double here (lane A's jobs is not on lane U's tree); it is given the withdrawn ids the page has
    already read, so it reads nothing."""

    def record(self, *acts):
        row = found_row()
        return row, customer.FoundRecord({row.pk: row}, {row.pk: [action(row, name, T0 + timedelta(minutes=n))
                                                                  for n, name in enumerate(acts)]})

    def rule(self, answer=True):
        return carries_withdrawn(mock.Mock(return_value=answer))

    def test_a_cancelled_round_carrying_a_withdrawn_answer_is_asked_of_lane_as_rule_with_the_ids_read(self):
        row, record = self.record('used', 'withdrawn')
        round_ = SimpleNamespace(state=Round.CANCELLED)
        with self.rule() as rule:
            self.assertIs(customer.withdrawn_stop(round_, record), True)
        rule.assert_called_once_with(round_, {str(row.pk)})
        with self.rule(False):
            self.assertIs(customer.withdrawn_stop(round_, record), False, "lane A's rule says it carries none")

    def test_no_other_round_is_and_nothing_is_asked_for_it(self):
        _row, withdrawn = self.record('used', 'withdrawn')
        _other, used = self.record('used')
        with self.rule() as rule:
            for state_ in (Round.QUEUED, Round.RUNNING, Round.DONE, Round.FAILED):
                with self.subTest(state=state_):
                    self.assertIs(customer.withdrawn_stop(SimpleNamespace(state=state_), withdrawn), False)
            self.assertIs(customer.withdrawn_stop(None, withdrawn), False)
            cancelled = SimpleNamespace(state=Round.CANCELLED)
            self.assertIs(customer.withdrawn_stop(cancelled, used), False, 'nothing of the encounter is withdrawn')
            self.assertIs(customer.withdrawn_stop(cancelled, customer.NO_FOUND), False, 'no found answer at all')
        rule.assert_not_called()

    def test_it_is_shown_as_a_failed_round_with_its_sentence_and_release_2s_retry_never_resume(self):
        # release 2's Retry exactly as decisions.retry_offered offers it, from what the page has read (retry_now; RetryNowTests
        # holds the two equal over real rows): no job running, and no send of the round awaiting an operator's reconcile -
        # retry_offered itself is never asked again, which read the withdrawn ids and the job a second time (refutation
        # round 1, contract-1: the page's statements)
        encounter = SimpleNamespace(stopped_at=None)
        round_ = SimpleNamespace(state=Round.CANCELLED, reader_result=None, checker_result=None, started_at=T0,
                                 finished_at=T0 + timedelta(minutes=1), error='', failure_kind='')
        for running, reconcile in ((False, False), (False, True), (True, False)):
            with self.subTest(running=running, awaiting_reconcile=reconcile), \
                    mock.patch.object(decisions, 'retry_offered') as offer, \
                    mock.patch.object(jobs, 'awaiting_reconcile', return_value=reconcile):
                shown = customer.progress_json(encounter, round_, True, T0, running=running, withdrawn=True)
                self.assertEqual((shown['phase'], shown['error'], shown['message']),
                                 ('failed', {'text': 'Stopped: an answer it used was withdrawn.'}, ''))
                self.assertEqual((shown['busy'], shown['can_stop'], shown['can_resume'], shown['can_retry']),
                                 (False, False, False, not running and not reconcile))
                offer.assert_not_called()
        with mock.patch.object(decisions, 'retry_offered') as offer, \
                mock.patch.object(jobs, 'awaiting_reconcile', return_value=False):
            viewer = customer.progress_json(encounter, round_, False, T0, running=False, withdrawn=True)
            self.assertEqual((viewer['can_resume'], viewer['can_retry']), (False, False), 'a viewer acts on nothing')
            # the control: the same round stopped otherwise is release 2's, with Resume, and never retried
            other = customer.progress_json(encounter, round_, True, T0, running=False)
            offer.assert_not_called()
        self.assertEqual((other['phase'], other['error'], other['message'], other['can_resume'], other['can_retry']),
                         ('stopped', None, customer.INTERRUPTED_MESSAGE, True, False))


class EncounterTests(r.CustomerCase, TestCase):
    """encounter_json and session_json over a real document, the features read through a double of lane F's module."""

    def membership(self, user=None):
        return models.Membership.objects.select_related('workspace', 'workspace__category').get(
            user=user or self.reviewer, workspace=self.ws)

    def test_every_new_key_is_present_and_empty_with_both_features_off(self):
        sc = r.scan_customer()
        enc = self.done()
        with mock.patch.object(customer, '_features', features('off', 'off')):
            payload = customer.encounter_json(enc, self.membership())
        self.assertEqual(sc.shape_problems(payload, sc.CONTRACT['encounter']), [])
        self.assertEqual((payload['diagnoses'], payload['service_date_corrected'], payload['can_correct_date']),
                         ([], None, False))
        self.assertTrue(payload['codes'] and payload['questions'])
        self.assertEqual({(c['diagnoses'] == [], c['second_check_diagnoses'], c['reference']) for c in payload['codes']},
                         {(True, None, None)})
        self.assertEqual({q['found'] for q in payload['questions']}, {None})
        self.assertIs(payload['round']['automatic'], False)

    def test_with_icd10_on_a_reviewer_may_correct_the_date_and_a_viewer_may_not(self):
        enc = self.done()
        with mock.patch.object(customer, '_features', features('on', 'off')):
            self.assertIs(customer.encounter_json(enc, self.membership())['can_correct_date'], True)
            self.assertIs(customer.encounter_json(enc, self.membership(self.viewer))['can_correct_date'], False)
        busy = self.started(title='Synthetic queued note')
        with mock.patch.object(customer, '_features', features('on', 'off')):
            self.assertIs(customer.encounter_json(busy, self.membership())['can_correct_date'], False, 'a job runs')

    def test_outside_the_features_scope_nothing_of_either_shows(self):
        # F1: lane F's scope answers ('off', 'off') for a neurosurgery or orthopedic workspace whatever the settings say;
        # the page's payload then carries the empty values, the corrected date stored or not
        enc = self.done()
        models.Encounter.objects.filter(pk=enc.pk).update(
            user_values={**enc.user_values, 'service_date_corrected': '2026-11-03'})
        enc.refresh_from_db()
        with mock.patch.object(customer, '_features', features('off', 'off')):
            payload = customer.encounter_json(enc, self.membership())
        self.assertEqual((payload['diagnoses'], payload['service_date_corrected'], payload['can_correct_date']),
                         ([], None, False))
        self.assertEqual(payload['context']['service_date'], enc.user_values['service_date'])

    def test_a_round_coded_with_icd10_on_keeps_its_corrected_date_once_the_setting_is_off(self):
        # U-Q1: what the round shown was coded with stays shown - its corrected date with who and when - and the live
        # setting off takes away only the date's correction (can_correct_date: what a send carries into a new round);
        # a round coded with ICD-10 off shows none
        enc = self.done()
        models.Encounter.objects.filter(pk=enc.pk).update(
            user_values={**enc.user_values, 'service_date_corrected': '2026-11-03'})
        round_ = Round.objects.filter(encounter=enc).order_by('-number').first()
        Round.objects.filter(pk=round_.pk).update(
            context={**round_.context, 'icd10': 'on', 'service_date_corrected': '2026-11-03'})
        enc.refresh_from_db()
        with round_modes(), mock.patch.object(customer, '_features', features('off', 'off')):
            payload = customer.encounter_json(enc, self.membership())
        self.assertEqual(payload['service_date_corrected']['date'], '2026-11-03')
        self.assertIs(payload['can_correct_date'], False)
        Round.objects.filter(pk=round_.pk).update(context={key: value for key, value in round_.context.items()
                                                           if key not in ('icd10', 'service_date_corrected')})
        with round_modes(), mock.patch.object(customer, '_features', features('off', 'off')):
            self.assertIsNone(customer.encounter_json(enc, self.membership())['service_date_corrected'])

    def test_a_round_coded_with_icd10_on_keeps_the_controls_to_decide_its_diagnoses_once_the_setting_is_off(self):
        # U-Q1 as decisions-3 revised it: a round's diagnoses are shown AND decided by the round's own ICD-10 mode, so a
        # document coded with ICD-10 on can always be finished; the live setting governs only new rounds - the date's
        # correction follows it, the diagnoses' controls never do. The stored rows come through diagnosis_rows:
        # CodingRound has no diagnoses column before lane C's merge (U2 repeats this over stored rows).
        enc = self.done()
        round_ = Round.objects.filter(encounter=enc).order_by('-number').first()
        Round.objects.filter(pk=round_.pk).update(context={**round_.context, 'icd10': 'on'})
        stored = [dx('D1', 'K63.5'), dx('D2', 'Z12.11')]
        seen = {}
        for live in ('off', 'on'):
            with self.subTest(live=live), round_modes(), \
                    mock.patch.object(customer, '_features', features(live, 'off')), \
                    mock.patch.object(customer, 'diagnosis_rows', return_value=stored), \
                    mock.patch.object(customer, '_icd10cm', lists()):
                seen[live] = customer.encounter_json(enc, self.membership())
                viewer = customer.encounter_json(enc, self.membership(self.viewer))
                self.assertEqual([item['line'] for item in seen[live]['diagnoses']], ['D1', 'D2'])
                self.assertEqual([item['allowed_actions'] for item in seen[live]['diagnoses']],
                                 [['approve', 'reject']] * 2, 'a reviewer may decide them')
                self.assertEqual([item['allowed_actions'] for item in viewer['diagnoses']], [[], []])
        self.assertEqual(seen['off']['diagnoses'], seen['on']['diagnoses'], 'the live setting changes nothing of them')
        self.assertEqual((seen['off']['can_correct_date'], seen['on']['can_correct_date']), (False, True),
                         'the date is corrected for a new round, so the live setting governs it')

    def test_a_round_stopped_with_a_withdrawn_found_answer_is_shown_as_a_failed_round(self):
        # the lead's decisions-4 A-Q3 over a real document: round 2 cancelled, a found answer of the encounter
        # withdrawn; lane A's rows and rule are doubles (lane A's real withdrawal: its WithdrawnRoundTests). Since
        # decisions-5's one name the double is the rule of every reader: the page asks it first - withdrawn_stop, with
        # the withdrawn ids it has already read, so it reads nothing - and Retry asks it after, of the same round
        # (decisions.retry_offered, through jobs.retryable), so Retry is offered. The document stays 'stopped'
        # ("Stopped"), the sentence's first word.
        enc = self.done()
        round_ = r.write_round(enc, state_=Round.CANCELLED)
        row = found_row()
        record = customer.FoundRecord({row.pk: row}, {row.pk: [action(row, 'used', T0),
                                                               action(row, 'withdrawn', T0 + timedelta(hours=1))]})
        rule = mock.Mock(return_value=True)
        with mock.patch.object(customer, 'found_records', return_value=record), carries_withdrawn(rule), \
                mock.patch.object(customer, '_features', features('off', 'off')):
            payload = customer.encounter_json(enc, self.membership())
            asked = [(call.args[0].pk, call.args[1:], call.kwargs) for call in rule.call_args_list]
            offered = decisions.retry_offered(enc, round_)  # Retry's own rule, over the same double
        sc = r.scan_customer()
        self.assertEqual(sc.shape_problems(payload, sc.CONTRACT['encounter']), [])
        # asked once, by the page, with the ids it read: Retry's answer comes from that answer (retry_now), never from
        # lane A's rule asked again without them (refutation round 1, contract-1: one statement more)
        self.assertEqual(asked, [(round_.pk, ({str(row.pk)},), {})], "the page's own question, with the ids it read")
        progress = payload['progress']
        self.assertEqual((payload['state'], progress['phase'], progress['error'], progress['message']),
                         ('stopped', 'failed', {'text': customer.WITHDRAWN_STOP_TEXT}, ''))
        self.assertIs(progress['can_resume'], False, 'never offered: jobs.resume refuses such a round')
        self.assertEqual((progress['can_retry'], offered), (True, True),
                         "release 2's Retry, exactly as its rule offers it")

    def test_the_session_carries_the_diagnosis_attestation(self):
        membership = self.membership()
        with mock.patch.object(decisions, 'diagnosis_acknowledgement_for', create=True,
                               new=lambda user: f'attestation of {user.actor_kind}'):
            self.assertEqual(customer.session_json(self.reviewer, membership)['diagnosis_acknowledgement'],
                             'attestation of human')
        sc = r.scan_customer()
        self.assertEqual(sc.shape_problems(customer.session_json(self.reviewer, membership), sc.CONTRACT['session']), [])


class WithdrawnRoundActionTests(FoundAnswersMixin, r.CustomerCase, TestCase):
    """The lead's decisions-6 U-FIX (decisions-5 L-12/A-15), over lane A's real rows and rule as its own tests write
    them (tests.support.found_answers): the page gives decisions.allowed_actions who opens it, the round it shows and
    the withdrawn found answers' ids it has already read, so an agent opening a round carrying a found answer CPT Studio
    withdrew is offered no approval - on a code line or a diagnosis - exactly where decisions.record refuses one (403
    WITHDRAWN_AGENT_REFUSED); reject, and the undo of his decision, stay his; a person is offered both. The detail and
    its poll read no statement more for it - the request's user is the one the sign-in read, and the rule is given the
    ids already read, never left to read them line by line -, so D-F-23's 22 and 19 hold on the worst case (found
    answers and their acts, a stored note checked again). record.json reads the member's user, once, only for a
    reviewer on such a document, and its latest round offers what the page does (record_bundle)."""

    def membership(self, user):
        return models.Membership.objects.select_related('workspace', 'workspace__category').get(user=user,
                                                                                                 workspace=self.ws)

    def offered(self, enc, user) -> dict:
        """{line: the actions offered} of the code lines and diagnoses the page shows ``user``, read through its GET."""
        response = self.client_for(user).get(f'/api/encounters/{enc.pk}')
        self.assertEqual(response.status_code, 200, response.content[:300])
        payload = response.json()
        return {item['line']: item['allowed_actions'] for item in payload['codes'] + payload['diagnoses']}

    def detail_and_poll(self, enc, user) -> tuple:
        """The statements of the page's GET as ``user`` opens it at the cpt door, then of its poll (the gates' reading,
        tests.test_api_customer)."""
        member = member_client(user)
        url = f'/api/encounters/{enc.pk}'
        with CaptureQueriesContext(connection) as detail:
            self.assertEqual(member.get(url).status_code, 200)
        with CaptureQueriesContext(connection) as poll:
            self.assertEqual(member.get(url, HTTP_X_CPT_POLL='1').status_code, 200)  # within the minute: no row
        return len(detail.captured_queries), len(poll.captured_queries)

    def unrequested(self, enc, user) -> int:
        """The statements of the payload for ``user``'s membership with no user given, as record.json reads it."""
        membership = self.membership(user)
        with CaptureQueriesContext(connection) as seen:
            customer.encounter_json(enc, membership)
        return len(seen.captured_queries)

    def test_an_agent_opening_a_round_carrying_a_withdrawn_found_answer_is_offered_no_approve(self):
        enc, first, row = self.searched()
        auto = self.automatic(enc, first, row)  # round 2, done: L1 45385 and L2 45380, ready; its context names row
        # coded with ICD-10 on, so its diagnoses are shown and decided by its own mode (U-Q1, decisions-3); D1's note
        # stored not_checked, so it is checked again on reading: the budget's worst case
        Round.objects.filter(pk=auto.pk).update(context={**auto.context, jobs.ICD10_KEY: 'on'},
                                                diagnoses=[dx('D1', 'K63.5', ref=reference('not_checked')),
                                                           dx('D2', 'Z12.11')])
        both = dict.fromkeys(('L1', 'L2', 'D1', 'D2'), ['approve', 'reject'])
        # the control: nothing withdrawn yet - the agent is offered what a person is
        self.assertEqual(self.offered(enc, self.agent), both)
        gates = self.detail_and_poll(enc, self.agent)
        self.assertLessEqual(gates[0], 22, 'D-F-23: a detail read at most 22 statements')
        self.assertLessEqual(gates[1], 19, 'D-F-23: a poll at most 19')
        unrequested = self.unrequested(enc, self.agent)
        act(row, Action.WITHDRAWN, actor=f.user('platform-operator'))  # CPT Studio withdraws what round 2 used
        self.assertEqual(self.offered(enc, self.agent), dict.fromkeys(both, ['reject']),
                         'no approval for an agent on a round carrying a withdrawn found answer')
        self.assertEqual(self.offered(enc, self.reviewer), both, 'a person approves')
        self.assertEqual(self.offered(enc, self.viewer), dict.fromkeys(both, []), 'a viewer acts on nothing')
        # the detail and its poll read what they read before, for him as for a person
        self.assertEqual((self.detail_and_poll(enc, self.agent), self.detail_and_poll(enc, self.reviewer)),
                         (gates, gates))
        # with no user given (record.json's reading), the member's user is read once, for a reviewer only
        self.assertEqual((self.unrequested(enc, self.agent), self.unrequested(enc, self.reviewer),
                          self.unrequested(enc, self.viewer)), (unrequested + 1, unrequested + 1, unrequested))
        # the list and record agree: the approval not offered is refused - a diagnosis's too, before its attestation
        # is read -; the rejection offered is recorded, and its undo is then offered
        for line, code in (('L2', '45380'), ('D1', 'K63.5')):
            refused = self.decide(enc, line, code, 'approve', user=self.agent, kind='agent')
            self.assertEqual((refused.status_code, refused.json()),
                             (403, {'error': decisions.WITHDRAWN_AGENT_REFUSED, 'details': {}}))
        self.assertEqual(self.decide(enc, 'L1', '45385', 'reject', user=self.agent, kind='agent').status_code, 201)
        self.assertEqual(self.offered(enc, self.agent), {**dict.fromkeys(both, ['reject']), 'L1': ['revoke']})
        # record.json, his download: its latest round offers him what the page does, row for row
        record = record_bundle.record_json(enc, self.membership(self.agent))
        latest = record['rounds'][-1]
        self.assertEqual((latest['number'], latest['codes'], latest['diagnoses']),
                         (auto.number, record['document']['codes'], record['document']['diagnoses']))
        self.assertEqual({item['line']: item['allowed_actions'] for item in latest['codes'] + latest['diagnoses']},
                         {**dict.fromkeys(both, ['reject']), 'L1': ['revoke']})


def specialty_round(enc, kind):
    """D572: ``enc`` with a round the specialty check failed with ``kind`` (a stop, or not coded)."""
    r.write_round(enc, state_=Round.FAILED, failure_kind=kind, error='Synthetic.')
    return enc


class RetryNowTests(FoundAnswersMixin, r.CustomerCase, TestCase):
    """Refutation round 1, contract-1 (spec 2.2, D-F-23, F13): the page's Retry (progress.can_retry) is
    decisions.retry_offered's answer in every state, from what the page has read (customer.retry_now) - so the lead's
    decisions-4 A-Q3 page, a round cancelled carrying a found answer CPT Studio withdrew, reads within 22 and 19
    statements, as do a round a member stopped carrying a found answer and a failed round carrying one (worst-case
    documents: pasted, lane A's real rows and its real withdrawal). Truth-5: the round says how many found answers it
    was coded with, a withdrawn one included."""

    def detail_and_poll(self, enc) -> tuple:
        """The statements of the page's GET as the reviewer opens it at the cpt door, then of its poll."""
        member = member_client(self.reviewer)
        url = f'/api/encounters/{enc.pk}'
        with CaptureQueriesContext(connection) as detail:
            self.assertEqual(member.get(url).status_code, 200)
        with CaptureQueriesContext(connection) as poll:
            self.assertEqual(member.get(url, HTTP_X_CPT_POLL='1').status_code, 200)  # within the minute: no row
        return len(detail.captured_queries), len(poll.captured_queries)

    def page(self, enc) -> dict:
        response = self.client_for(self.reviewer).get(f'/api/encounters/{enc.pk}')
        self.assertEqual(response.status_code, 200, response.content[:300])
        return response.json()

    def withdrawn_queue(self):
        """The A-Q3 page as the real paths reach it: round 1 done with its found answer, the automatic round 2 queued
        with its job, then CPT Studio's withdrawal (lane A's operator.set_answer_hold), which cancels round 2."""
        enc, first, row = self.searched()
        auto = self.automatic(enc, first, row, state_=Round.QUEUED)
        operator.set_answer_hold(user=f.user(), note='Synthetic: held.',  # an operator: no member of the practice
                                 withdraw_since=timezone.localdate())
        auto.refresh_from_db()
        self.assertEqual(auto.state, Round.CANCELLED)
        return enc

    def stopped_carrying(self):
        """A member's Stop of the automatic round 2, queued with its job, carrying a found answer nobody withdrew."""
        enc, first, row = self.searched()
        self.automatic(enc, first, row, state_=Round.QUEUED)
        self.assertEqual(self.client_for(self.reviewer).post(f'/api/encounters/{enc.pk}/stop').status_code, 200)
        self.assertEqual(state.latest_round(enc).state, Round.CANCELLED)
        return enc

    def failed_carrying(self, **failed):
        enc, first, row = self.searched()
        auto = self.automatic(enc, first, row, state_=Round.FAILED)
        if failed:
            Round.objects.filter(pk=auto.pk).update(**failed)
        return enc

    def test_retry_is_retry_offered_in_every_state(self):
        def queued_job(enc):
            jobs.enqueue(jobs.CODE, encounter=enc, revision=enc.current_revision, key=f'synthetic:{enc.pk}',
                         requested_by=self.reviewer)
            return enc
        cases = [('a cancelled round carrying a withdrawn found answer (A-Q3)', self.withdrawn_queue, True),
                 ('a round a member stopped, carrying a found answer', self.stopped_carrying, False),
                 ('a failed round carrying a found answer', self.failed_carrying, True),
                 ('a round failed at the spending ceiling', lambda: self.failed_carrying(failure_kind=jobs.CEILING),
                  False),
                 ('a failed round while a job of the document is queued', lambda: queued_job(self.failed_carrying()),
                  False),
                 ('a done round', lambda: self.searched()[0], False),
                 ('a queued round', self.started, False),
                 ('an earlier review', self.encounter, True),
                 # D572 (the build specification 9.2 (12)): a stop of the specialty check is retried - its Retry is
                 # "Code it" - and a document its practice chose not to code never is
                 ('a round the specialty check stopped', lambda: specialty_round(self.encounter(), state.SPECIALTY_STOP),
                  True),
                 ('a round not coded, by the practice\'s choice',
                  lambda: specialty_round(self.encounter(), state.SPECIALTY_NOT_CODED), False)]
        for name, made, expected in cases:
            with self.subTest(state=name):
                enc = made()
                shown = self.page(enc)['progress']['can_retry']
                self.assertEqual((shown, decisions.retry_offered(enc, state.latest_round(enc))), (expected, expected))
        # a send of the round awaiting an operator's reconcile: both wait for it
        for enc in (self.withdrawn_queue(), self.failed_carrying()):
            with self.subTest(state='awaiting a reconcile'), mock.patch.object(jobs, 'awaiting_reconcile', return_value=True):
                self.assertEqual((self.page(enc)['progress']['can_retry'],
                                  decisions.retry_offered(enc, state.latest_round(enc))), (False, False))

    def test_the_a_q3_page_a_stopped_round_and_a_failed_round_read_within_their_statement_gates(self):
        aq3 = self.withdrawn_queue()
        progress = self.page(aq3)['progress']
        self.assertEqual((progress['phase'], progress['error'], progress['can_retry'], progress['can_resume']),
                         ('failed', {'text': customer.WITHDRAWN_STOP_TEXT}, True, False))
        for name, enc in (('A-Q3', aq3), ('stopped, carrying a found answer', self.stopped_carrying()),
                          ('failed, carrying a found answer', self.failed_carrying())):
            with self.subTest(document=name):
                detail, poll = self.detail_and_poll(enc)
                self.assertLessEqual(detail, 22, 'D-F-23: a detail read at most 22 statements')
                self.assertLessEqual(poll, 19, 'D-F-23: a poll at most 19')

    def test_the_round_says_how_many_found_answers_it_was_coded_with_a_withdrawn_one_included(self):
        enc, first, row = self.searched()
        other = fa.found(first, 'q2')
        auto = self.automatic(enc, first, row, other)  # its context names both
        before = self.page(enc)['round']
        self.assertEqual((before['automatic'], before['found_used']), (True, 2))
        act(other, Action.WITHDRAWN, actor=f.user('platform-operator'))  # CPT Studio withdraws one: no round starts
        after = self.page(enc)
        self.assertEqual(after['round']['found_used'], 2, 'a withdrawal changes no round: the count is what it used')
        self.assertEqual(sorted(item['withdrawn'] is not None for item in after['answers'] if item['kind'] == 'found'),
                         [False, True])
        used = exports.snapshot(enc, auto, {}, exports.APPROVED, self.reviewer, timezone.now())['release_3']['used']
        self.assertEqual(len([entry for entry in used if entry['kind'] == 'found']), 2, "the approved report's count")
        self.assertEqual(customer.round_json(first)['found_used'], 0, 'a round coded with none')


class RecheckSavepointTests(TestCase):
    """R3-17: an export reads under the document's lock, inside a transaction, so its check on reading runs in a
    savepoint of its own - a failing statement there is rolled back to it and the export goes on (the stored state is
    shown); the detail read, in autocommit, takes none (2.2's budget)."""

    def failing_lists(self):
        def check_codes(codes, service_date):
            with connection.cursor() as cursor:  # a real failing statement: the transaction is aborted without a savepoint
                cursor.execute('SELECT * FROM studio_r3laneu_no_such_table')
        return SimpleNamespace(check_codes=check_codes)

    def test_a_failing_check_inside_a_transaction_leaves_it_usable(self):
        with mock.patch.object(customer, '_icd10cm', self.failing_lists()):
            self.assertIsNone(customer.recheck_codes(['K63.5'], date(2026, 10, 3), savepoint=True))
        self.assertGreaterEqual(models.Workspace.objects.count(), 0)  # the next statement runs: nothing was aborted

    def test_the_page_takes_no_savepoint(self):
        statements = []
        double = SimpleNamespace(check_codes=lambda codes, service_date: statements.append(list(codes)) or {})
        from django.test.utils import CaptureQueriesContext
        with mock.patch.object(customer, '_icd10cm', double), CaptureQueriesContext(connection) as seen:
            customer.recheck_codes(['K63.5', 'K63.5', 'Z12.11'], None)
        self.assertEqual(statements, [['K63.5', 'Z12.11']], 'each code once, in one call')
        self.assertEqual([q['sql'] for q in seen.captured_queries if 'SAVEPOINT' in q['sql']], [])
        with mock.patch.object(customer, '_icd10cm', double), CaptureQueriesContext(connection) as seen:
            customer.recheck_codes(['K63.5'], None, savepoint=True)
        self.assertTrue([q['sql'] for q in seen.captured_queries if 'SAVEPOINT' in q['sql']], 'the export takes one')


class LaneCWriterTests(TestCase):
    """The lead's decisions-4 SHAPES: lane U's readers of lane C's stored shapes - row_pointers, an L row's
    second_check['diagnosis_pointers'] (the checker's correct_diagnosis_pointers as written), and fact_state, a CPT
    line's diagnosis_reference['cpt_lines'][line] = {code, dotted, state} - fed lane C's real writer output: round 1 of
    a GI document coded with ICD-10 on through the shipped job path (studio.jobs: fable.result.combine's rows and the
    round's diagnosis_reference) with the fake coder answering lane C's own reader and checker (tests.support.rounds),
    over lane R's lists as the test database holds them (no release installed: every lookup could not tell), never a row
    written here. Only the page's check on reading is lane U's double of lane R's check_codes. Needs lanes F's, R's and
    C's heads: until the lead merges them these tests error - never skipped (the lead's merge order brings F, R and C
    before U)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._originals = tempfile.TemporaryDirectory()
        cls._override = override_settings(ORIGINALS_DIR=Path(cls._originals.name))
        cls._override.enable()

    @classmethod
    def tearDownClass(cls):
        cls._override.disable()
        cls._originals.cleanup()
        super().tearDownClass()

    def code(self, reader, checker):
        """Round 1 of a new GI document, coded with ICD-10 on through the shipped job path: the round as stored."""
        ws = f.workspace('GI practice', slug=f.GI)  # a specialty, in lane F's scope: an error here is the merge
        user = f.member(ws)
        enc = f.encounter(ws, user, service_date='2026-10-05', insurance='medicare')
        revision = f.upload(enc, user)
        fake = f.FakeCoder(reader=f.succeeded(r.dx_reader_message(reader)),
                           checker=f.succeeded(r.dx_checker_message(checker)))
        with override_settings(ICD10='on', AUTO_ANSWER='off', FEATURE_SPECIALTIES=('gastroenterology',)):
            round_ = jobs.start_round(enc, revision, Round.UPLOAD, user)
            with mock.patch.object(fable_client, 'coder', return_value=fake):
                jobs.run_job(jobs.claim_next())
        round_.refresh_from_db()
        self.assertEqual((round_.state, customer.round_icd10_mode(round_)), (Round.DONE, 'on'))
        return round_

    def test_an_l_lines_second_check_pointers_are_read_where_lane_c_stores_them(self):
        # lane C's pair: L1 45385 points to D1 and D2, its second check to D1, E1 and D2; L2 45380 points to D2, and its
        # second check gives no pointers
        round_ = self.code(r.READER_DX, r.CHECKER_DX)
        with mock.patch.object(customer, '_icd10cm', lists()):
            view = customer.coded_round(round_, {}, True)
        self.assertEqual([(item['line'], item['letter'], item['code']) for item in view.diagnoses],
                         [('D1', 'A', 'Z12.11'), ('D2', 'B', 'K63.5'), ('E1', 'C', 'K57.30')])
        first, second = view.codes
        self.assertEqual(first['diagnoses'], [{'letter': 'A', 'line': 'D1', 'code': 'Z12.11'},
                                              {'letter': 'B', 'line': 'D2', 'code': 'K63.5'}])
        self.assertEqual(first['second_check_diagnoses'], [{'letter': 'A', 'line': 'D1', 'code': 'Z12.11'},
                                                           {'letter': 'C', 'line': 'E1', 'code': 'K57.30'},
                                                           {'letter': 'B', 'line': 'D2', 'code': 'K63.5'}])
        self.assertEqual((second['diagnoses'], second['second_check_diagnoses']),
                         ([{'letter': 'B', 'line': 'D2', 'code': 'K63.5'}], None))

    def test_a_cpt_lines_stored_state_is_read_where_lane_c_stores_it_and_checked_again_on_reading(self):
        # D-X-74 (b): L2's Z1211 reads as Z12.11; with no release installed its lookup could not tell, so lane C lists
        # the line with that state, and the page checks it again on reading, in the one statement of the diagnoses
        reader = f.reader_result([f.code('45385'), f.code('Z1211')], diagnoses=[f.diagnosis('K63.5')])
        checker = f.checker_result([r.review('L1', '45385'), r.review('L2', 'Z1211')],
                                   diagnosis_reviews=[f.dx_review('D1', 'K63.5')])
        round_ = self.code(reader, checker)
        facts = customer.cpt_line_facts(round_)
        self.assertEqual(sorted(facts), ['L2'], '45385 reads as no ICD-10-CM code')
        self.assertIn(customer.fact_state(facts['L2']), customer.CPT_RECHECK_STATES, 'the state lane C stored is read')
        double = lists({code: reference('valid', f'Valid for submission ({code}).') for code in ('K63.5', 'Z1211')})
        with mock.patch.object(customer, '_icd10cm', double):
            view = customer.coded_round(round_, {}, True)
        self.assertEqual(double.check_codes.call_count, 1, 'one statement for the diagnoses and the CPT lines')
        (codes_checked, service_date), _kwargs = double.check_codes.call_args
        self.assertEqual((sorted(codes_checked), service_date), (['K63.5', 'Z1211'], date(2026, 10, 5)))
        self.assertEqual([item['reference'] for item in view.codes],
                         [None, {'text': Z1211_FACT}])
        self.assertEqual([item['status'] for item in view.codes], [row['status'] for row in round_.codes],
                         'its status unchanged (D-F-41)')



# the lead's D-X-101 (lane INT's refutation round 1, coding-0): HCPCS Level II codes have the dotless ICD-10-CM shape,
# so a CPT line whose code also reads as an installed ICD-10-CM code may be a correct, billable HCPCS line (J1100,
# dexamethasone 1 mg; C9290, liposomal bupivacaine) - the scope 'all' reaches the orthopedic and neurosurgery documents
# where they are routine. A synthetic release that holds J11.00 and C92.90 as valid, as the official FY2027 lists do
# (titles synthetic); J3301 reads as no code of it, the control.
HCPCS_SHAPED = (('J11.00', True), ('C92.90', True), ('M17.11', True))
# as release 3 installs: ICD-10 on, the answer step off, every category (the lead's D-X-90, D-X-92 and D-X-140)
EVERY = override_settings(ICD10='on', AUTO_ANSWER='off', FEATURE_SPECIALTIES=('all',))
NEVER_SAID = 'not a CPT or HCPCS'


def install_hcpcs_shaped_release():
    release = models.DiagnosisRelease.objects.create(
        version='FY2027', fiscal_year=2027, effective_start=date(2026, 10, 1), fiscal_year_end=date(2027, 9, 30),
        archive_url='https://ftp.cdc.gov/pub/synthetic-lane-int.zip', archive_name='synthetic-lane-int.zip',
        archive_size=1, archive_sha256='0' * 64, codes_member='codes.txt', codes_sha256='1' * 64,
        order_member='order.txt', order_sha256='2' * 64, valid_count=3, header_count=0,
        retrieved_at=datetime(2026, 11, 1, 12, 0, tzinfo=dt_timezone.utc), source_note='Synthetic, for lane INT tests.')
    models.DiagnosisCode.objects.bulk_create([
        models.DiagnosisCode(release=release, code=code, valid=valid, order_number=number,
                             short_title=f'Synthetic {code}', title=f'Synthetic title of {code}')
        for number, (code, valid) in enumerate(HCPCS_SHAPED, start=1)])


def flat(text: str) -> str:
    return ' '.join(text.split())


@EVERY
class HcpcsShapedLineTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._originals = tempfile.TemporaryDirectory()
        cls._override = override_settings(ORIGINALS_DIR=Path(cls._originals.name))
        cls._override.enable()

    @classmethod
    def tearDownClass(cls):
        cls._override.disable()
        cls._originals.cleanup()
        super().tearDownClass()

    def report(self, client, enc, kind, number) -> str:
        made = client.post(f'/api/encounters/{enc.pk}/reports', data=json.dumps({'kind': kind, 'fmt': 'pdf',
                                                                                  'round': number}),
                           content_type='application/json')
        self.assertIn(made.status_code, (200, 201), made.content[:300])
        got = client.get(made.json()['download_url'])
        self.assertEqual(got.status_code, 200)
        return flat(' '.join((page.extract_text() or '') for page in PdfReader(io.BytesIO(got.content)).pages))

    def test_a_hcpcs_line_that_also_reads_as_an_icd10cm_code_is_never_said_to_be_no_hcpcs_code(self):
        import zipfile

        install_hcpcs_shaped_release()
        ws = f.workspace('Synthetic orthopedic practice', slug=f.ORTHOPEDICS)
        user = f.member(ws)
        enc = f.encounter(ws, user, service_date='2026-10-05', insurance='medicare')
        revision = f.upload(enc, user)
        codes = ['27447', 'J1100', 'C9290', 'J3301']
        reader = f.reader_result([f.pointed(f.code(code), 'D1') for code in codes], questions=[],
                                 diagnoses=[f.diagnosis('M17.11')])
        checker = f.checker_result([r.review(f'L{n}', code) for n, code in enumerate(codes, start=1)],
                                   diagnosis_reviews=[f.dx_review('D1', 'M17.11')])
        fake = f.FakeCoder(reader=f.succeeded(r.dx_reader_message(reader)),
                           checker=f.succeeded(r.dx_checker_message(checker)))
        round_ = jobs.start_round(enc, revision, Round.UPLOAD, user)
        with mock.patch.object(fable_client, 'coder', return_value=fake):
            jobs.run_job(jobs.claim_next())
        round_.refresh_from_db()
        self.assertEqual((round_.state, round_.context.get('icd10')), (Round.DONE, 'on'))
        self.assertEqual(round_.diagnosis_reference['cpt_lines'],
                         {'L2': {'code': 'J1100', 'dotted': 'J11.00', 'state': 'valid'},
                          'L3': {'code': 'C9290', 'dotted': 'C92.90', 'state': 'valid'}})
        j1100 = 'J1100 also reads as ICD-10-CM J11.00; if it was meant as a diagnosis, it belongs with the diagnoses.'
        c9290 = 'C9290 also reads as ICD-10-CM C92.90; if it was meant as a diagnosis, it belongs with the diagnoses.'
        client = Client()
        client.force_login(user)
        page = client.get(f'/api/encounters/{enc.pk}')
        self.assertEqual(page.status_code, 200)
        self.assertEqual([(row['code'], row['status'], row['reference']) for row in page.json()['codes']],
                         [('27447', 'ready', None), ('J1100', 'ready', {'text': j1100}),
                          ('C9290', 'ready', {'text': c9290}), ('J3301', 'ready', None)])  # no status changed
        self.assertNotIn(NEVER_SAID, page.content.decode())
        draft = self.report(client, enc, 'draft', round_.number)
        for row in round_.codes:  # every line approved by a person, then the approved report
            done = client.post(f'/api/encounters/{enc.pk}/decisions', data=json.dumps(
                {'round': round_.number, 'line': row['line'], 'code': row['code'], 'action': 'approve',
                 'acknowledgement': decisions.ACKNOWLEDGEMENTS['human'], 'note': ''}), content_type='application/json')
            self.assertEqual(done.status_code, 201, done.content[:300])
        done = client.post(f'/api/encounters/{enc.pk}/decisions', data=json.dumps(
            {'round': round_.number, 'line': 'D1', 'code': 'M17.11', 'action': 'approve',
             'acknowledgement': decisions.DIAGNOSIS_ACKNOWLEDGEMENTS['human'], 'note': ''}),
            content_type='application/json')
        self.assertEqual(done.status_code, 201, done.content[:300])
        approved = self.report(client, enc, 'approved', round_.number)
        bundle = client.get(f'/api/encounters/{enc.pk}/bundle')
        self.assertEqual(bundle.status_code, 200, bundle.content[:300])
        with zipfile.ZipFile(io.BytesIO(bundle.content)) as archive:
            record = archive.read('record.json').decode('utf-8')
        for name, text in (('the draft', draft), ('the approved report', approved), ('record.json', record)):
            with self.subTest(name):
                self.assertIn(j1100, text)
                self.assertIn(c9290, text)
                self.assertNotIn(NEVER_SAID, text)


GI_ON = override_settings(ICD10='on', AUTO_ANSWER='off', FEATURE_SPECIALTIES=('gastroenterology',))


@GI_ON
class MemberViewTests(TestCase):
    """Refutation round 1 (truth-0, contract-0, truth-2, truth-1, contract-2): what a member of a GI practice with ICD-10
    on sees through the API - the page (GET), both PDF reports, the draft's snapshot and record.json - of a document
    coded through the shipped job path (lane C's real writer, the fake coder answering its reader and checker; lane R's
    lists as the test database holds them: none installed). Needs lanes F's, R's, C's and A's heads (merged)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._originals = tempfile.TemporaryDirectory()
        cls._override = override_settings(ORIGINALS_DIR=Path(cls._originals.name))
        cls._override.enable()

    @classmethod
    def tearDownClass(cls):
        cls._override.disable()
        cls._originals.cleanup()
        super().tearDownClass()

    def document(self):
        """A new GI document (an uploaded PDF) of a practice of its own, and its reviewer: no coding round yet."""
        ws = f.workspace('GI practice', slug=f.GI)
        user = f.member(ws)
        enc = f.encounter(ws, user, service_date='2026-10-05', insurance='medicare')
        f.upload(enc, user)
        return enc, user

    def coded(self, reader, checker):
        """Round 1 of a new GI document coded through the shipped job path: (the document, its reviewer, the round)."""
        enc, user = self.document()
        fake = f.FakeCoder(reader=f.succeeded(r.dx_reader_message(reader)),
                           checker=f.succeeded(r.dx_checker_message(checker)))
        round_ = jobs.start_round(enc, enc.current_revision, Round.UPLOAD, user)
        with mock.patch.object(fable_client, 'coder', return_value=fake):
            jobs.run_job(jobs.claim_next())
        round_.refresh_from_db()
        enc.refresh_from_db()
        self.assertEqual((round_.state, customer.round_icd10_mode(round_)), (Round.DONE, 'on'))
        return enc, user, round_

    def client_of(self, user):
        client = Client()
        client.force_login(user)
        return client

    def page(self, enc, user):
        response = self.client_of(user).get(f'/api/encounters/{enc.pk}')
        self.assertEqual(response.status_code, 200, response.content[:300])
        return response.json()

    def post(self, enc, user, action, body):
        return self.client_of(user).post(f'/api/encounters/{enc.pk}/{action}', data=json.dumps(body),
                                         content_type='application/json')

    def approve(self, enc, user, line, code):
        """An approval as the page sends it: a diagnosis's with the diagnosis attestation, a code's with its own."""
        ack = decisions.diagnosis_acknowledgement_for(user) if line[0] in 'DE' else r.ACKNOWLEDGEMENTS['human']
        made = self.post(enc, user, 'decisions', {'round': state.latest_round(enc).number, 'line': line, 'code': code,
                                                  'action': 'approve', 'note': '', 'acknowledgement': ack})
        self.assertEqual(made.status_code, 201, made.content[:300])

    def report(self, enc, user, kind):
        """The PDF report of ``kind`` made through the API and downloaded: its text, white space squeezed."""
        made = self.post(enc, user, 'reports', {'kind': kind, 'fmt': 'pdf', 'round': state.latest_round(enc).number})
        self.assertEqual(made.status_code, 201, made.content[:300])
        data = self.client_of(user).get(made.json()['download_url']).content
        return ' '.join(' '.join(page.extract_text() or '' for page in PdfReader(io.BytesIO(data)).pages).split())

    def record(self, enc, user):
        membership = models.Membership.objects.select_related('workspace', 'workspace__category').get(
            user=user, workspace=enc.workspace)
        return record_bundle.record_json(enc, membership)

    def test_a_pointer_in_another_letter_case_or_with_white_space_names_its_diagnosis_everywhere(self):
        # contract-0 and truth-2: the reader writes L1's pointers 'd1' and 'D2 ' (lane C keeps them as written and its one
        # reading resolves both), the second check D1 and D2 - the same diagnoses
        reader = f.reader_result([f.pointed(f.code('45385'), 'd1', 'D2 ')],
                                 diagnoses=[f.diagnosis('K63.5'), f.diagnosis('Z12.11')])
        checker = f.checker_result([{**r.review('L1', '45385'), 'correct_diagnosis_pointers': ['D1', 'D2']}],
                                   diagnosis_reviews=[f.dx_review('D1', 'K63.5'), f.dx_review('D2', 'Z12.11')])
        enc, user, round_ = self.coded(reader, checker)
        self.assertEqual(round_.codes[0]['diagnosis_pointers'], ['d1', 'D2 '], 'lane C keeps them as written')
        self.assertEqual(fable_result.dangling_pointers(round_.codes, round_.diagnoses), [], "the console's reading")
        named = [{'letter': 'A', 'line': 'D1', 'code': 'K63.5'}, {'letter': 'B', 'line': 'D2', 'code': 'Z12.11'}]
        page = self.page(enc, user)
        self.assertEqual((page['codes'][0]['diagnoses'], page['codes'][0]['second_check_diagnoses']), (named, None))
        for line, code in (('L1', '45385'), ('D1', 'K63.5'), ('D2', 'Z12.11')):
            self.approve(enc, user, line, code)
        for kind in ('draft', 'approved'):
            with self.subTest(report=kind):
                text = self.report(enc, user, kind)
                self.assertIn('Diagnoses: A K63.5 · B Z12.11', text)
                self.assertNotIn('names no diagnosis', text)
                self.assertNotIn('Second check suggests', text)
                self.assertNotIn('not approved', text)
        record = self.record(enc, user)
        self.assertEqual([(code['diagnoses'], code['second_check_diagnoses']) for code in record['rounds'][-1]['codes']],
                         [(named, None)])
        self.assertEqual(record['document']['codes'][0]['diagnoses'], named)

    def test_a_single_pointer_is_one_and_the_second_check_differs_only_by_what_it_names(self):
        # truth-2's second shape: a pointer written as one value (lane C reads it as a list of one) was dropped
        reader = f.reader_result([f.pointed(f.code('45385'), 'd1'), {**f.code('45380'), 'diagnosis_pointers': 'D1'}],
                                 diagnoses=[f.diagnosis('K63.5'), f.diagnosis('Z12.11')])
        checker = f.checker_result([{**r.review('L1', '45385'), 'correct_diagnosis_pointers': ['D1']},
                                    {**r.review('L2', '45380'), 'correct_diagnosis_pointers': 'D2'}],
                                   diagnosis_reviews=[f.dx_review('D1', 'K63.5'), f.dx_review('D2', 'Z12.11')])
        enc, user, round_ = self.coded(reader, checker)
        a, b = {'letter': 'A', 'line': 'D1', 'code': 'K63.5'}, {'letter': 'B', 'line': 'D2', 'code': 'Z12.11'}
        page = self.page(enc, user)
        self.assertEqual([(code['diagnoses'], code['second_check_diagnoses']) for code in page['codes']],
                         [([a], None), ([a], [b])])
        self.assertIn('Diagnoses: A K63.5 Second check suggests: B Z12.11', self.report(enc, user, 'draft'))

    def test_a_diagnosis_review_no_line_holds_is_a_note_everywhere_and_each_line_says_how_it_was_reached(self):
        # truth-0: three diagnosis reviews lane C cannot place - D1's label with another code, D2's label with D3's code
        # (a label swap), and a line no diagnosis has. Each reason is a note on the page, in the draft report and in
        # record.json; each D line says how they reach it, never that a review naming it names none of the lines
        reader = f.reader_result([f.code('45385')], diagnoses=[f.diagnosis('K21.0'), f.diagnosis('K63.5'),
                                                              f.diagnosis('Z12.11')])
        reviews = [f.dx_review('D1', 'K21.00', 'disagree', reason='DX-ALPHA: the report states esophagitis.'),
                   f.dx_review('D2', 'Z12.11', 'agree', reason='DX-BRAVO: a screening colonoscopy.'),
                   f.dx_review('D7', 'K57.30', 'agree', reason='DX-DELTA: diverticulosis is stated.')]
        enc, user, round_ = self.coded(reader, f.checker_result([r.review('L1', '45385')], diagnosis_reviews=reviews))
        self.assertEqual([row['second_check']['unplaced'] for row in round_.diagnoses], [3, 3, 3], 'lane C: unplaced')
        notes = [f"{customer.UNPLACED_NOTE}: {review['reason']}" for review in reviews]
        page = self.page(enc, user)
        self.assertEqual(page['notes'][-3:], notes)
        # D1 is named by DX-ALPHA, D2 by DX-BRAVO, D3's code by DX-BRAVO: each named by its line or its code, not both
        self.assertEqual({item['line']: item['second_check'] for item in page['diagnoses']},
                         dict.fromkeys(['D1', 'D2', 'D3'], {'agrees': None, 'reason': customer.UNMATCHED_CHECK}))
        snap = exports.snapshot(enc, round_, state.current_decisions(round_), exports.DRAFT, user, timezone.now())
        self.assertEqual(snap['notes'][-3:], notes)
        text = self.report(enc, user, 'draft')
        for review in reviews:
            self.assertIn(review['reason'], text)
        record = self.record(enc, user)
        self.assertEqual((record['document']['notes'][-3:], record['rounds'][-1]['notes'][-3:]), (notes, notes))
        # one review naming D1 with another code: D2 is reached by it; one naming no line reaches both as none of them
        for written, sentences in ((f.dx_review('D1', 'K21.00', 'disagree', reason='DX-ECHO.'),
                                    [customer.UNMATCHED_CHECK, customer.REACHED_CHECK]),
                                   (f.dx_review('D7', 'K57.30', reason='DX-FOXTROT.'),
                                    [customer.UNPLACED_CHECK, customer.UNPLACED_CHECK]),
                                   # refutation round 2, repairs-3: D2's code under a line no diagnosis has reaches D2
                                   # by its code, so D1 is reached by a review naming another line - never "none"
                                   (f.dx_review('D9', 'K63.5', 'disagree', reason='DX-GOLF: the polyp is K63.5.'),
                                    [customer.REACHED_CHECK, customer.UNMATCHED_CHECK])):
            with self.subTest(review=written['reason']):
                reader = f.reader_result([f.code('45385')], diagnoses=[f.diagnosis('K21.0'), f.diagnosis('K63.5')])
                enc, user, _round = self.coded(reader, f.checker_result([r.review('L1', '45385')],
                                                                         diagnosis_reviews=[written]))
                page = self.page(enc, user)
                self.assertEqual([item['second_check']['reason'] for item in page['diagnoses']], sentences)
                self.assertEqual(page['notes'][-1], f"{customer.UNPLACED_NOTE}: {written['reason']}")

    def test_an_earlier_review_offers_no_correction_of_the_date_which_its_endpoint_refuses_there(self):
        # truth-1 and contract-2: the correction goes into the next round, which codes the latest round's revision
        # (D-X-64); a document with no coding round has none, and lane A's endpoint refuses it (409 "has changed")
        enc, user = self.document()  # a revision and no coding round: a record of the earlier system
        page = self.page(enc, user)
        self.assertEqual((page['state'], page['round'], page['can_correct_date']), ('earlier', None, False))
        sent = self.post(enc, user, 'answers', {'answers': [], 'service_date': '2026-10-01'})
        self.assertEqual((sent.status_code, sent.json()['error']), (409, decisions.ROUND_CHANGED), 'why it is not offered')
        # the control: a document of a practice like it with a coding round offers the correction, and takes it
        coded, member = self.document()
        r.write_round(coded, codes=[r.row('45385', 'ready')])
        self.assertIs(self.page(coded, member)['can_correct_date'], True)
        taken = self.post(coded, member, 'answers', {'answers': [], 'service_date': '2026-10-01'})
        self.assertEqual(taken.status_code, 201, taken.content[:300])


def release_3_payload():
    """A detail payload's release-3 fields, each holding the shape the contract gives it (R3-15), with the document's own
    words in its passages - what ops/scan_customer.py reads on the deployed site."""
    passage = {'text': 'The polyp was removed with a cold snare.', 'page': 2}
    return {
        'codes': [{'line': 'L1', 'code': '45385', 'quotes': [{'text': 'A cold snare was used.', 'page': 2}],
                   'diagnoses': [{'letter': 'A', 'line': 'D1', 'code': 'K63.5'}],
                   'second_check_diagnoses': [{'letter': 'B', 'line': 'D2', 'code': 'Z12.11'}],
                   'reference': {'text': Z1211_FACT}}],
        'diagnoses': [{'line': 'D1', 'letter': 'A', 'code': 'K63.5', 'title': 'Polyp of colon', 'status': 'ready',
                       'status_label': 'Ready for approval', 'reason': 'Stated in the impression.',
                       'second_check': {'agrees': True, 'reason': 'Agreed.'}, 'question': None,
                       'quotes': [{'text': 'A 9 mm polyp was seen in the sigmoid colon.', 'page': 1}],
                       'reference': {'state': 'valid', 'text': 'Valid for submission in ICD-10-CM FY2027 (date of '
                                                              'service 2026-10-03).', 'checked_on_read': False},
                       'decision': None, 'allowed_actions': ['approve', 'reject']}],
        'questions': [{'id': str(uuid.uuid4()), 'text': 'Was a biopsy taken?', 'codes': [], 'lines': [],
                       'found': {'id': str(uuid.uuid4()), 'state': 'conflicting', 'reading': None,
                                 'quotes': [{'text': 'Biopsy taken.', 'page': 1}, {'text': 'No biopsy.', 'page': 2}],
                                 'options': [{'text': 'Biopsy taken.', 'page': 1,
                                              'choice': 'The document says: «Biopsy taken.» (page 1)'},
                                             {'text': 'No biopsy.', 'page': 2,
                                              'choice': 'The document says: «No biopsy.» (page 2)'}]}}],
        'answers': [{'question': 'How was the polyp removed?', 'answer': '', 'by': 'Reviewer', 'at': '2026-11-20T08:00:00Z',
                     'kind': 'found', 'id': str(uuid.uuid4()), 'quotes': [passage],
                     'reading': 'Removed with a cold snare.', 'withdrawn': None, 'can_change': True}],
        'service_date_corrected': {'date': '2026-10-03', 'by': 'Owner', 'at': '2026-11-20T08:00:00Z'},
    }


def planted(payload, path, value):
    """A copy of ``payload`` with ``value`` at ``path`` (keys and list indexes)."""
    out = json_copy(payload)
    node = out
    for step in path[:-1]:
        node = node[step]
    node[path[-1]] = value
    return out


def json_copy(value):
    import json
    return json.loads(json.dumps(value))


def where(path) -> str:
    return '$' + ''.join(f'[{step}]' if isinstance(step, int) else f'.{step}' for step in path)


class DenylistTests(SimpleTestCase):
    """R3-15, R3-17: the customer scanner over every new field - a forbidden word planted in any of them is found where it
    was planted, the document's own words in the new passages are set aside as a quotation is, a passage chosen between
    passages is set aside inside its fixed rendering, and the coding review's reading is never set aside."""

    FIELDS = [('codes', 0, 'diagnoses', 0, 'code'), ('codes', 0, 'second_check_diagnoses', 0, 'line'),
              ('codes', 0, 'reference', 'text'), ('diagnoses', 0, 'code'), ('diagnoses', 0, 'title'),
              ('diagnoses', 0, 'status_label'), ('diagnoses', 0, 'reason'), ('diagnoses', 0, 'second_check', 'reason'),
              ('diagnoses', 0, 'question'), ('diagnoses', 0, 'reference', 'text'), ('questions', 0, 'found', 'reading'),
              ('questions', 0, 'found', 'options', 1, 'choice'), ('answers', 0, 'reading'), ('answers', 0, 'by'),
              ('answers', 0, 'question'), ('service_date_corrected', 'by')]

    def test_a_forbidden_word_in_any_new_field_is_found_where_it_was_planted(self):
        sc = r.scan_customer()
        base = release_3_payload()
        ctx = sc.scan_context(sc.quotations(base))
        self.assertEqual(sc.scan_json(base, ctx), [], 'the payload as served is clean')
        for path in self.FIELDS:
            with self.subTest(path=where(path)):
                hits = sc.scan_json(planted(base, path, 'Read by claude-opus-5 (request id req_0123456789)'), ctx)
                self.assertIn(where(path), {hit['where'] for hit in hits})
                self.assertTrue({'model_id', 'request_id', 'vendor_id'} <= {hit['id'] for hit in hits})

    def test_the_new_passages_are_the_documents_words_and_set_aside(self):
        sc = r.scan_customer()
        vendor = 'Dr. Claude Example removed the polyp.'
        for path in (('diagnoses', 0, 'quotes', 0, 'text'), ('questions', 0, 'found', 'quotes', 0, 'text'),
                     ('questions', 0, 'found', 'options', 0, 'text'), ('answers', 0, 'quotes', 0, 'text')):
            with self.subTest(path=where(path)):
                payload = planted(release_3_payload(), path, vendor)
                self.assertIn(vendor, sc.quotations(payload).split('\n'))
                self.assertEqual(sc.scan_json(payload, sc.scan_context(sc.quotations(payload))), [])
                bare = sc.scan_json(payload, sc.scan_context())
                self.assertEqual({hit['where'] for hit in bare}, {where(path)}, 'the control: found with nothing set aside')

    def test_a_reading_is_scanned_whole_even_when_a_passage_holds_its_words(self):
        sc = r.scan_customer()
        vendor = 'Dr. Claude Example removed the polyp.'
        payload = planted(release_3_payload(), ('answers', 0, 'quotes', 0, 'text'), vendor)
        payload = planted(payload, ('answers', 0, 'reading'), vendor)
        hits = sc.scan_json(payload, sc.scan_context(sc.quotations(payload)))
        self.assertEqual({hit['where'] for hit in hits}, {'$.answers[0].reading'})
        self.assertTrue(sc.NEVER_QUOTED.search('$.questions[3].found.reading'))
        self.assertIsNone(sc.NEVER_QUOTED.search('$.questions[3].found.quotes[0].text'))

    def test_a_model_written_pointer_or_code_is_scanned_whole_even_when_a_passage_holds_its_words(self):
        # refutation round 1, contract-6 (release 2's SEC-S4 shape on release 3's new fields): a pointer's line and code,
        # a diagnosis's code and a question's codes are served as the coding review wrote them, never as the document's
        # words, so a passage holding the same word sets none of them aside - as a modifier and a reading already are
        sc = r.scan_customer()
        cited = planted(release_3_payload(), ('diagnoses', 0, 'quotes', 0, 'text'), 'Dr. Claude Example removed the polyp.')
        for path, value in ((('codes', 0, 'diagnoses', 0, 'line'), 'Claude'), (('codes', 0, 'diagnoses', 0, 'code'), 'Claude'),
                            (('codes', 0, 'second_check_diagnoses', 0, 'line'), 'Claude'),
                            (('codes', 0, 'second_check_diagnoses', 0, 'code'), 'Claude'),
                            (('diagnoses', 0, 'code'), 'Claude'), (('questions', 0, 'codes'), ['Claude'])):
            target = where(path) + ('[0]' if isinstance(value, list) else '')
            with self.subTest(path=target):
                payload = planted(cited, path, value)
                self.assertEqual({hit['where'] for hit in sc.scan_json(payload, sc.scan_context(sc.quotations(payload)))},
                                 {target})
                self.assertTrue(sc.NEVER_QUOTED.search(target))
        for passage in ('$.codes[0].quotes[0].text', '$.diagnoses[0].quotes[0].text', '$.questions[0].found.quotes[0].text',
                        '$.questions[0].found.options[0].text', '$.questions[0].found.options[0].choice',
                        '$.answers[0].quotes[0].text', '$.answers[0].answer'):
            self.assertIsNone(sc.NEVER_QUOTED.search(passage), f'{passage}: a passage stays set aside')

    def test_a_chosen_passage_is_set_aside_inside_its_rendering_and_nowhere_else(self):
        sc = r.scan_customer()
        vendor = 'Dr. Claude Example took no biopsy.'
        payload = planted(release_3_payload(), ('questions', 0, 'found', 'options', 1, 'text'), vendor)
        choice = ('questions', 0, 'found', 'options', 1, 'choice')
        clean = planted(payload, choice, f'The document says: «{vendor}» (page 2)')
        self.assertEqual(sc.scan_json(clean, sc.scan_context(sc.quotations(clean))), [])
        answered = planted(clean, ('answers', 0, 'answer'), f'The document says: «{vendor}»')  # a text has no page
        self.assertEqual(sc.scan_json(answered, sc.scan_context(sc.quotations(answered))), [])
        foreign = planted(payload, choice, 'The document says: «Claude chose this.» (page 2)')  # not the document's
        self.assertEqual({hit['where'] for hit in sc.scan_json(foreign, sc.scan_context(sc.quotations(foreign)))},
                         {where(choice)})
        around = planted(clean, choice, f'The document says: «{vendor}» (page 2) by claude-opus-5')  # not the rendering
        self.assertIn(where(choice), {hit['where'] for hit in sc.scan_json(around, sc.scan_context(sc.quotations(around)))})


# --- the preview's answers POST beside the server's (refutation round 3, U-r2-repairs-5) ---------------------------------

ANSWERS_SENDS = Path(__file__).resolve().parent / 'fixtures' / 'customer' / 'answers-sends.json'


def answers_send_body(value, names):
    """A body of tests/fixtures/customer/answers-sends.json made for one document: each value that is exactly one of
    ``names`` replaced by what it means there, {"$repeat": [text, n]} the text n times, {"$many": [value, n]} a list of n
    copies (the reading tests/frontend/app.test.cjs gives the same table)."""
    if isinstance(value, str):
        return names.get(value, value)
    if isinstance(value, list):
        return [answers_send_body(item, names) for item in value]
    if isinstance(value, dict):
        if set(value) == {'$repeat'}:
            text, times = value['$repeat']
            return text * times
        if set(value) == {'$many'}:
            item, times = value['$many']
            return [answers_send_body(item, names) for _ in range(times)]
        return {key: answers_send_body(item, names) for key, item in value.items()}
    return value


@override_settings(ICD10='on', AUTO_ANSWER='show', FEATURE_SPECIALTIES=('gastroenterology',))
class PreviewAnswersParityTests(r.CustomerCase, TestCase):
    """Refutation round 3 (U-r2-repairs-5): the preview's answers POST (ops/dev_preview_server.cjs answersAnswer) refused
    some malformed sends otherwise than the server - another order, other words, a 201 for what the server refuses. One
    table, tests/fixtures/customer/answers-sends.json, now holds each body and the server's answer, and two tests read
    it: this one sends every body to the real endpoint (studio.api.answers, studio.decisions) - each in a savepoint rolled
    back, so every case meets its document as built - and tests/frontend/app.test.cjs feeds the same bodies to the
    preview ("the preview refuses each malformed answers POST as the server does"). The table is the server's own answer,
    so the preview cannot drift from the server unseen. A 201's found_used - how many answers found in the document the
    round it starts is coded with - is the table's only where the server's rounds name the found answers in force (lane
    A's phase A2, jobs.FOUND_KEY); a tree without it codes every round with none, and answers 0. Real rows: a GI practice,
    ICD-10 on, the answer step showing."""

    def documents(self):
        """{name: (the encounter, the table's names for it)} for the table's three documents, of one reviewer."""
        ws = f.workspace('Practice answers parity', slug=f.GI)
        self.user = f.member(ws)

        def searched():
            enc = f.encounter(ws, self.user, service_date='2026-11-02', insurance='medicare')
            f.paste(enc, self.user)
            round_ = r.write_round(enc, codes=fa.CODES, questions=fa.QUESTIONS)
            return enc, round_, fa.found(round_)

        def in_force(state_):
            enc, _round, row = searched()
            act(row, Action.USED, actor=self.user)
            later = r.write_round(enc, state_=state_, codes=[r.row('45385', 'ready')] if state_ == models.CodingRound.DONE
                                  else (), trigger=models.CodingRound.ANSWERS)
            models.CodingRound.objects.filter(pk=later.pk).update(context={**later.context, 'found': [fa.entry(row)]})
            if state_ == models.CodingRound.QUEUED:
                jobs.enqueue(jobs.CODE, encounter=enc, revision=later.revision, key=f'{jobs.CODE}:{later.pk}',
                             requested_by=self.user)
            ident = str(row.pk)
            return enc, {'$IN_FORCE': ident, '$IN_FORCE_UPPER': ident.upper(), '$IN_FORCE_BRACED': f'{{{ident}}}'}

        enc, round_, row = searched()
        offered = str(row.pk)
        return {'asking': (enc, {'$Q_OFFERED': fa.qid(round_, 'q1'), '$Q_OTHER': fa.qid(round_, 'q2'),
                                 '$OFFERED': offered, '$OFFERED_UPPER': offered.upper()}),
                'earlier': in_force(models.CodingRound.DONE), 'running': in_force(models.CodingRound.QUEUED)}

    def test_every_send_of_the_table_is_answered_as_the_table_says(self):
        table = json.loads(ANSWERS_SENDS.read_text(encoding='utf-8'))
        documents = self.documents()
        client = self.client_for(self.user)
        self.assertGreaterEqual(len(table['cases']), 60)
        for case in table['cases']:
            with self.subTest(case=case['name']):
                enc, names = documents[case['document']]
                body = answers_send_body(case['body'], names)
                self.assertNotIn('$', json.dumps(body), 'every name of the table is made')
                with transaction.atomic():
                    response = client.post(f'/api/encounters/{enc.pk}/answers', data=json.dumps(body),
                                           content_type='application/json')
                    transaction.set_rollback(True)
                answered = response.json()
                status, *error = case['answer']
                if status == 201:
                    used = case['found_used'] if hasattr(jobs, 'FOUND_KEY') else 0
                    # read so that a refusal where the table says 201 fails here by assertion, never by a KeyError
                    round_ = answered.get('round') if isinstance(answered.get('round'), dict) else {}
                    self.assertEqual((response.status_code, round_.get('trigger'), round_.get('automatic'),
                                      round_.get('found_used')), (201, 'answers', False, used), response.content[:300])
                elif status == 404:
                    self.assertEqual((response.status_code, answered), (404, {'error': error[0]}))
                else:
                    self.assertEqual((response.status_code, answered), (status, {'error': error[0], 'details': {}}))


class OneDisputeOneHoldPageTests(TestCase):
    """Release 3.2, fix 6 (D-R32-6) through the shipped job path and on the page: a code line released by one dispute,
    one hold reads "Ready for approval", its second check shows the disagreement (agrees False) and its reason, approve
    and reject are offered, and the encounter stays needs_review while the diagnosis the check disputes is undecided.
    The official lists are synthetic stand-ins at the seams studio.jobs names (every code valid)."""

    READER = f.reader_result([f.pointed(f.code('45385'), 'D1', 'D2')],
                             diagnoses=[f.diagnosis('K63.5'), f.diagnosis('K57.30')])
    CHECKER = f.checker_result(
        [{**r.review('L1', '45385', 'disagree', reason='Diverticulosis is not stated.'),
          'correct_diagnosis_pointers': ['D1']}],
        diagnosis_reviews=[f.dx_review('D1', 'K63.5'),
                           f.dx_review('D2', 'K57.30', 'disagree', reason='No diverticula are described.')])

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._originals = tempfile.TemporaryDirectory()
        cls._override = override_settings(ORIGINALS_DIR=Path(cls._originals.name))
        cls._override.enable()

    @classmethod
    def tearDownClass(cls):
        cls._override.disable()
        cls._originals.cleanup()
        super().tearDownClass()

    def setUp(self):
        valid = mock.patch.object(jobs, '_icd10_check', side_effect=lambda codes, day: {
            code: r.synthetic_fact(code, date=day.isoformat() if day else None) for code in codes})
        installed = mock.patch.object(jobs, '_icd10_installed', return_value=True)
        for patcher in (valid, installed):
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_a_released_line_reads_ready_with_its_disagreeing_check_and_the_encounter_waits_for_the_diagnosis(self):
        ws = f.workspace('GI practice', slug=f.GI)
        user = f.member(ws)
        enc = f.encounter(ws, user, service_date='2026-10-05', insurance='medicare')
        revision = f.upload(enc, user)
        fake = f.FakeCoder(reader=f.succeeded(r.dx_reader_message(self.READER)),
                           checker=f.succeeded(r.dx_checker_message(self.CHECKER)))
        with override_settings(ICD10='on', AUTO_ANSWER='off', FEATURE_SPECIALTIES=('gastroenterology',)):
            round_ = jobs.start_round(enc, revision, Round.UPLOAD, user)
            with mock.patch.object(fable_client, 'coder', return_value=fake):
                jobs.run_job(jobs.claim_next())
        round_.refresh_from_db()
        enc.refresh_from_db()
        self.assertEqual([(row['line'], row['status']) for row in round_.codes + round_.diagnoses],
                         [('L1', 'ready'), ('D1', 'ready'), ('D2', 'needs_review')])
        self.assertEqual(enc.state, state.NEEDS_REVIEW)  # the disputed diagnosis waits for a person
        membership = models.Membership.objects.get(user=user, workspace=ws)
        with mock.patch.object(customer, '_icd10cm', lists()):
            page = customer.encounter_json(enc, membership)
        (line,) = page['codes']
        self.assertEqual((line['status'], line['status_label']), ('ready', 'Ready for approval'))
        self.assertEqual(line['second_check'], {'agrees': False, 'reason': 'Diverticulosis is not stated.'})
        self.assertEqual(line['allowed_actions'], [decisions.APPROVE, decisions.REJECT])
        self.assertEqual([(item['letter'], item['line']) for item in line['second_check_diagnoses']], [('A', 'D1')])
        decisions.record(enc, user, membership, round_number=round_.number, line='L1', code='45385',
                         action=decisions.APPROVE, acknowledgement=decisions.acknowledgement_for(user))
        enc.refresh_from_db()
        self.assertEqual(enc.state, state.NEEDS_REVIEW)  # still: D2 is undecided
