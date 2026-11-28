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
Synthetic data only.
"""
import uuid
from datetime import date, datetime, timedelta, timezone as dt_timezone
from types import SimpleNamespace
from unittest import mock

from django.db import DatabaseError
from django.test import SimpleTestCase, TestCase

from studio import customer, decisions, models
from tests.support import rounds as r

Round = models.CodingRound
T0 = datetime(2026, 11, 20, 8, 0, tzinfo=dt_timezone.utc)


def features(icd10='off', auto_answer='off'):
    """A double of lane F's studio.features: (icd10, auto_answer) for any workspace."""
    return SimpleNamespace(for_workspace=lambda workspace: (icd10, auto_answer))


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
    """One stored code row (tests.support.rounds.row) with lane C's pointers: an L row's diagnosis_pointers (the
    reader's) and its second check's diagnosis_pointers (the checker's correct_diagnosis_pointers); an M row's own."""
    row = r.row(code, status, line=line, listed_by=listed_by)
    if pointers is not None:
        row['diagnosis_pointers'] = pointers
    if check_pointers is not None and row['second_check'] is not None:
        row['second_check']['diagnosis_pointers'] = check_pointers
    return row


def coded(codes=(), diagnoses=None, *, cpt_lines=None, context=None, citations=None, state=Round.DONE):
    """A round double with what customer.coded_rows reads."""
    return SimpleNamespace(pk=uuid.uuid4(), state=state, codes=list(codes), diagnoses=diagnoses,
                           diagnosis_reference={'cpt_lines': cpt_lines} if cpt_lines is not None else None,
                           citations=citations or {}, context=context or {'service_date': '2026-10-03'}, questions=[],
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

    def test_with_icd10_off_nothing_of_the_diagnoses_shows_and_nothing_is_checked(self):
        round_ = coded([cpt('L1', '45385', pointers=['D1'])], [dx('D1', 'K63.5', ref=reference('not_checked'))],
                       cpt_lines={'L1': {'code': '45385', 'dotted': '453.85', 'state': 'not_checked'}})
        double = lists({'K63.5': reference('valid', 'Valid.')})
        with mock.patch.object(customer, '_icd10cm', double):
            codes, diagnoses = customer.coded_rows(round_, {}, True, icd10_on=False)
        self.assertEqual(diagnoses, [])
        self.assertEqual([(c['diagnoses'], c['second_check_diagnoses'], c['reference']) for c in codes],
                         [([], None, None)])
        double.check_codes.assert_not_called()

    def test_before_a_done_round_the_keys_are_empty(self):
        round_ = coded([cpt('L1', '45385')], [dx('D1', 'K63.5')], state=Round.RUNNING)
        self.assertEqual(customer.coded_rows(round_, {}, True, icd10_on=True), ([], []))


class DiagnosisTests(SimpleTestCase):
    def rows(self, round_, current=None, can_review=True, answer=None, raises=None):
        double = lists(answer, raises)
        with mock.patch.object(customer, '_icd10cm', double):
            codes, diagnoses = customer.coded_rows(round_, current or {}, can_review, icd10_on=True)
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

    def test_a_stored_note_is_shown_as_stored_and_nothing_is_checked_again(self):
        stored = [dx('D1', 'K21.0', ref=reference('header', 'A category in FY2027, not valid for submission. Valid codes '
                                                              'under it: K21.00, K21.01.', 'Reflux with esophagitis'))]
        _codes, diagnoses, check = self.rows(coded([], stored))
        self.assertEqual(diagnoses[0]['reference'], {'state': 'header', 'checked_on_read': False, 'text': (
            'A category in FY2027, not valid for submission. Valid codes under it: K21.00, K21.01.')})
        self.assertEqual(diagnoses[0]['title'], 'Reflux with esophagitis')
        check.assert_not_called()

    def test_stored_states_are_checked_again_on_reading_in_one_statement_for_diagnoses_and_cpt_lines(self):
        stored = [dx('D1', 'K74.0A', ref=reference('not_installed')), dx('D2', 'Z86.17', ref=reference('not_checked')),
                  dx('D3', 'K63.5', ref=reference('no_release_for_date', 'No installed ICD-10-CM release covers '
                                                                         '2027-10-02.')),
                  dx('D4', 'K21.00'), dx('D5', 'Z87.890', ref={'garbled': True})]
        answer = {code: reference('valid', f'Valid for submission in ICD-10-CM FY2027 ({code}).', 'Title')
                  for code in ('K74.0A', 'Z86.17', 'K63.5', 'Z87.890', 'Z1211')}
        codes, diagnoses, check = self.rows(coded(
            [cpt('L1', 'Z1211')], stored, context={'service_date': '2026-10-01', 'service_date_corrected': '2026-10-03'},
            cpt_lines={'L1': {'code': 'Z1211', 'dotted': 'Z12.11', 'state': 'not_installed'}}), answer=answer)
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
        self.assertEqual(codes[0]['reference'], {'text': 'Z1211 is ICD-10-CM Z12.11, not a CPT or HCPCS code.'})
        self.assertEqual(stored[0]['reference'], reference('not_installed'), 'the stored row is never rewritten')

    def test_a_database_error_on_reading_leaves_each_stored_state_shown(self):
        stored = [dx('D1', 'K74.0A', ref=reference('not_checked'))]
        codes, diagnoses, check = self.rows(coded(
            [cpt('L1', 'Z1211')], stored, cpt_lines={'L1': {'code': 'Z1211', 'dotted': 'Z12.11', 'state': 'not_checked'}}),
            raises=DatabaseError('the lists cannot be read'))
        self.assertEqual(check.call_count, 1)
        self.assertEqual(diagnoses[0]['reference'], {'state': 'not_checked', 'text': customer.NOT_CHECKED_TEXT,
                                                     'checked_on_read': False})
        self.assertIsNone(codes[0]['reference'], 'a fact that could not be told is not claimed')

    def test_without_lane_rs_module_the_stored_states_are_shown(self):
        round_ = coded([], [dx('D1', 'K74.0A', ref=reference('not_installed'))])
        with mock.patch.object(customer, '_icd10cm', None):
            _codes, diagnoses = customer.coded_rows(round_, {}, True, icd10_on=True)
        self.assertEqual(diagnoses[0]['reference'], {'state': 'not_installed', 'text': customer.NOT_INSTALLED_TEXT,
                                                     'checked_on_read': False})

    def test_the_cpt_line_fact_only_for_a_code_in_an_installed_release(self):
        facts = {'L1': {'code': 'Z1211', 'dotted': 'Z12.11', 'state': 'valid'},
                 'L2': {'code': 'K210', 'dotted': 'K21.0', 'state': 'header'},
                 'L3': {'code': 'G0105', 'dotted': 'G01.05', 'state': 'not_icd10cm'},
                 'L4': {'code': 'K5730', 'dotted': 'K57.30', 'state': 'not_checked'}}
        codes, _diagnoses, _check = self.rows(coded(
            [cpt('L1', 'Z1211'), cpt('L2', 'K210'), cpt('L3', 'G0105'), cpt('L4', 'K5730'), cpt('L5', '45385')], [],
            cpt_lines=facts), answer={'K5730': reference('not_icd10cm', 'Not a code.')})
        self.assertEqual([c['reference'] for c in codes], [
            {'text': 'Z1211 is ICD-10-CM Z12.11, not a CPT or HCPCS code.'},
            {'text': 'K210 is ICD-10-CM K21.0, not a CPT or HCPCS code.'}, None, None, None])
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

    def test_the_session_carries_the_diagnosis_attestation(self):
        membership = self.membership()
        with mock.patch.object(decisions, 'diagnosis_acknowledgement_for', create=True,
                               new=lambda user: f'attestation of {user.actor_kind}'):
            self.assertEqual(customer.session_json(self.reviewer, membership)['diagnosis_acknowledgement'],
                             'attestation of human')
        sc = r.scan_customer()
        self.assertEqual(sc.shape_problems(customer.session_json(self.reviewer, membership), sc.CONTRACT['session']), [])
