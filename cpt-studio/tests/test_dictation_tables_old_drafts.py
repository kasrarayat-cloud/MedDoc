"""A TABLE DRAFT IS READ ONLY UNDER THE CLAIM RULE ITS ACTS WERE MADE UNDER (lane B's B6d: the lead's D838 (C), after
round 6's GATE-R6-1 and R6-WORDS-3; D837 (2)). While a table note's rows are checked by eye, every act of the doctor's
records the claim rule it was made under (checks.TABLE_CLAIM, added by validate_op; a decision's data carries it through
checks.decision_data); a table draft holding an act of his recorded under another rule - none (0ead2e3df's anchored
rule, B6b's labels, B6c's first free copy), or this one read with the parked check on - is UNREADABLE ('replay'):
nothing is re-read under a rule it was not acted under, nothing prints or signs, and the page offers the server's own
sentence with Try again or Discard. The dictation loop's own records (a line check's result, a labels record) carry no
rule: they are no act of his, and a line check's result is current only for the note text it read. A note without a
table records nothing new: its acts are stored and read exactly as release 4.2's. Made-up words only; nothing is sent
anywhere."""
from __future__ import annotations

import copy
from unittest import mock

from django.test import SimpleTestCase

from dictation import models as dm
from dictation.note import checks, compose
from tests import dictation_label_support as label_support
from tests import dictation_note_support as note_support
from tests import dictation_table_support as tables
from tests.test_dictation_tables_grouping import TwoLegs
from tests.test_dictation_line_check_stage import LineCheckCase

# GATE-R6-1's own input (round 6's gate lens): row 1's reflux cell cites S3 'with reflux.' and S5 'two seconds.'; the
# superficial section's own sentence cites S5 'The junction reflux lasted'
LATE_TEXTS = (
    'Venous duplex of the right leg for reflux.',
    'Um, the common femoral and femoral veins are compressible with no reflux.',
    'Great saphenous vein at the junction six millimeters with reflux.',
    'Mid thigh five millimeters no reflux.',
    'The junction reflux lasted two seconds.',
    'Perforator at the mid calf three millimeters with reflux.',
    'Reflux in the great saphenous vein.',
)


def late_answer():
    raw = tables.table_answer()
    raw['sections'][2] = {'section': 'superficial',
                          'items': [{'sentences': [tables.sentence('S5', 'The junction reflux lasted')]}]}
    raw['facts'] = [tables.fact('legs', 'dictated', ('S1', 'right leg')), tables.fact('extent', 'not_dictated'),
                    tables.fact('reflux_position', 'not_dictated'), tables.fact('reflux_times', 'not_dictated'),
                    tables.fact('diameters', 'dictated', ('S3', 'six millimeters')),
                    tables.fact('clot_notified', 'not_dictated')]
    raw['tables']['superficial']['rows'][0]['cells'][2] = {
        'column': 'reflux', 'text': 'with reflux two seconds.',
        'sources': [tables.source('S3', 'with reflux.'), tables.source('S5', 'two seconds.')]}
    return raw


def reflux_cell(evaluation):
    return next(sentence for item in evaluation.sections['superficial'] if item.row for sentence in item.sentences
                if sentence.column == 'reflux')


class TheClaimRuleIsRecordedWithEveryActTests(SimpleTestCase):
    """validate_op records the claim rule with every act of his on a table note checked by eye - never on a note
    without a table (release 4.2's act, byte for byte), never with the parked check on, never from the page."""

    def test_every_act_of_his_on_a_table_note_records_the_claim_rule(self):
        session = tables.TableSession(late_answer(), LATE_TEXTS)
        evaluation = session.evaluation()
        cell = reflux_cell(evaluation)
        for op in ({'op': 'edit', 'sentence': cell.id, 'text': 'Typed.'}, {'op': 'delete', 'sentence': cell.id},
                   {'op': 'field', 'field': 'place_of_service', 'value': 'Synthetic place'},
                   {'op': 'add_row', 'section': 'superficial', 'cells': [{'column': 'vein', 'text': 'Typed vein'}]}):
            with self.subTest(op=op['op']):
                kind, stored = checks.validate_op(evaluation, op)
                self.assertEqual((kind, stored['claim']), ('edit', checks.TABLE_CLAIM))
        entry = next(entry for entry in evaluation.review()['not_in_note'] if entry['choices'])
        kind, stored = checks.validate_op(evaluation, {'op': 'decide', 'start': entry['start'], 'end': entry['end'],
                                                       'choice': 'leave_out'})
        self.assertEqual(kind, 'decision')
        self.assertEqual(checks.decision_data(evaluation, stored),
                         {'after_edit': evaluation.last_edit, 'claim': checks.TABLE_CLAIM})

    def test_a_note_without_a_table_stores_release_4_2s_act_exactly(self):
        session = note_support.Session(note_support.clean_answer(), note_support.CLEAN_TEXTS,
                                       template=note_support.COLONOSCOPY)
        evaluation = session.evaluation()
        sentence = evaluation.sections['procedure'][0].sentences[0]
        self.assertEqual(checks.validate_op(evaluation, {'op': 'delete', 'sentence': sentence.id}),
                         ('edit', {'op': 'delete', 'sentence': sentence.id}))
        self.assertFalse(evaluation.by_eye)

    def test_with_the_parked_check_on_no_rule_is_recorded(self):
        with mock.patch.object(checks, 'AUTOMATIC_ROW_CHECK', True):
            session = tables.TableSession(late_answer(), LATE_TEXTS)
            evaluation = session.evaluation()
            kind, stored = checks.validate_op(evaluation, {'op': 'delete', 'sentence': reflux_cell(evaluation).id})
        self.assertEqual(stored, {'op': 'delete', 'sentence': reflux_cell(evaluation).id})

    def test_the_page_cannot_send_a_rule(self):
        session = tables.TableSession(late_answer(), LATE_TEXTS)
        cell = reflux_cell(session.evaluation())
        self.assertEqual(session.refused({'op': 'delete', 'sentence': cell.id, 'claim': checks.TABLE_CLAIM}), 'shape')


class AnOldDraftReadsFailClosedTests(SimpleTestCase):
    """GATE-R6-1, R6-WORDS-3, D837 (2): a table draft holding an act of his recorded under another claim rule is
    unreadable ('replay') - nothing prints or signs, no act is taken; the loop's own records read as before."""

    def old(self, *acts):
        session = tables.TableSession(late_answer(), LATE_TEXTS)
        session.acts = list(acts)
        return session.evaluation()

    def test_gate_r6_1_an_edit_made_under_the_anchored_rule_is_not_replayed_under_this_one(self):
        with mock.patch.object(checks, 'AUTOMATIC_ROW_CHECK', True):  # 0ead2e3df's and B6b's claim: the anchored rule
            session = tables.TableSession(late_answer(), LATE_TEXTS)
            under_a = session.evaluation()
            self.assertEqual(under_a.sentence_text(reflux_cell(under_a)), 'with reflux.', "(A) left 'two seconds.' out")
            session.do({'op': 'edit', 'sentence': reflux_cell(under_a).id, 'text': 'with reflux'})
            self.assertTrue(session.evaluation().readable, 'its own rule reads it')
        evaluation = session.evaluation()
        self.assertEqual((evaluation.readable, evaluation.reason), (False, 'replay'))
        self.assertEqual(evaluation.review(), {'readable': False, 'reason': 'replay', 'refusal': checks.REFUSALS['unreadable'],
                                               'open_count': 1, 'can_sign': False})
        with self.assertRaises(checks.OpRefused) as refused:
            checks.validate_op(evaluation, {'op': 'field', 'field': 'place_of_service', 'value': 'Synthetic place'})
        self.assertEqual(refused.exception.code, 'unreadable')

    def test_r6_words_3_a_put_back_into_a_cell_made_under_the_labels_is_not_replayed(self):
        raw = copy.deepcopy(TwoLegs.raw())  # round 6's input: row 3's vein cell leaves the left leg's opener uncited
        raw['tables']['superficial']['rows'][2]['cells'][0] = {
            'column': 'vein', 'text': 'great saphenous vein at the junction',
            'sources': [tables.source('S3', 'great saphenous vein at the junction')]}
        with mock.patch.object(checks, 'AUTOMATIC_ROW_CHECK', True):  # B6b: true labels; (A) offers the head cell
            session = label_support.LabelledSession(raw, TwoLegs.TEXTS,
                                                    labels=label_support.true_ranges(TwoLegs.TEXTS, TwoLegs.SPANS))
            target = session.evaluation().entry_by_key[(26, 28)].offers[0]
            self.assertTrue(session.evaluation()._is_cell(target))
            session.do({'op': 'decide', 'start': 26, 'end': 28, 'choice': checks.PUT_BACK, 'sentence': target})
        shipped = checks.evaluate(session.template, session.answer, label_support.segments_of(TwoLegs.TEXTS),
                                  acts=session.acts, typed=session.typed, name_to_print=session.name,
                                  username=session.username, other_templates=session.others,
                                  practice_name=session.practice, labels=None)
        self.assertEqual((shipped.readable, shipped.reason), (False, 'replay'), 'never put back into a cell by eye')

    def test_an_act_made_under_b6cs_first_free_copy_is_not_replayed_either(self):
        cell = reflux_cell(tables.TableSession(late_answer(), LATE_TEXTS).evaluation())
        for act in (('edit', 1, {'op': 'delete', 'sentence': cell.id}),
                    ('edit', 1, {'op': 'field', 'field': 'place_of_service', 'value': 'Synthetic place'}),
                    ('decision', 1, 8, 9, 'leave_out', {'after_edit': 0})):  # the filler 'Um,' set aside
            with self.subTest(act=act):
                self.assertEqual(self.old(act).reason, 'replay')

    def test_the_parked_checks_own_acts_in_an_older_log_are_not_replayed(self):
        row = tables.TableSession(late_answer(), LATE_TEXTS).evaluation().table_rows[0]
        for op in ({'op': 'keep_printed', 'part': f"left_out:{row['id']}", 'text': row['text'], 'asked': [14],
                    'carried': [], 'marks': []},
                   {'op': 'keep_stretch', 'row': row['id'], 'text': row['text']},
                   {'op': 'keep_row', 'row': row['id'], 'text': row['text'], 'check': 1},
                   {'op': 'answer', 'question': 'run:14:15', 'choice': 'leave_out', 'key': '0' * 32, 'asked': [14]}):
            with self.subTest(op=op['op']):
                self.assertEqual(self.old(('edit', 1, op)).reason, 'replay')

    def test_an_act_recorded_under_this_rule_is_not_replayed_with_the_parked_check_on(self):
        session = tables.TableSession(late_answer(), LATE_TEXTS)
        session.do({'op': 'delete', 'sentence': reflux_cell(session.evaluation()).id})
        self.assertTrue(session.evaluation().readable)
        with mock.patch.object(checks, 'AUTOMATIC_ROW_CHECK', True):
            self.assertEqual(session.evaluation().reason, 'replay')

    def test_the_loops_own_records_carry_no_rule_and_read_as_before(self):
        plain = tables.TableSession(late_answer(), LATE_TEXTS).evaluation()
        for op in ({'op': 'labels', 'state': 'read', 'kind': '', 'run': '', 'request': '', 'document': ''},
                   {'op': 'line_check', 'state': 'checked', 'kind': '', 'context': plain.line_context, 'run': '',
                    'job': '', 'lines': []}):
            with self.subTest(op=op['op']):
                evaluation = self.old(('edit', 1, op))
                self.assertTrue(evaluation.readable, evaluation.reason)
                self.assertEqual(evaluation.text, plain.text)

    def test_his_acts_under_this_rule_replay_as_they_were_made(self):
        session = tables.TableSession(late_answer(), LATE_TEXTS)
        cell = reflux_cell(session.evaluation())
        after = session.do({'op': 'edit', 'sentence': cell.id, 'text': 'Typed reflux.'})
        self.assertTrue(after.readable)
        self.assertEqual(after.sentence_text(reflux_cell(after)), 'Typed reflux.')
        self.assertTrue(all(act[2]['claim'] == checks.TABLE_CLAIM for act in session.acts))


class AnOldDraftThroughTheRoutesTests(tables.RouteMixin, LineCheckCase):
    """Through lane N's routes: an old table draft (an act of his stored without the rule, as 0ead2e3df's, B6b's and
    B6c's note route stored it) is drawn unreadable with the server's own sentence; no act is taken, Sign is refused,
    and Write it again - the server's way out - writes it again."""

    def old_dictation(self):
        dictation, draft = tables.review_dictation(self.membership, late_answer(), LATE_TEXTS, template=self.template,
                                                   others=[note_support.COLONOSCOPY['id'], note_support.EGD['id']])
        cell = reflux_cell(compose.load(dictation).evaluation)
        dm.NoteEdit.objects.create(draft=draft, op={'op': 'edit', 'sentence': cell.id, 'text': 'with reflux'},
                                   created_by=self.user)
        return dictation

    def test_drawn_unreadable_no_act_taken_sign_refused_and_write_it_again_written(self):
        dictation = self.old_dictation()
        payload = self.payload(dictation)
        self.assertEqual((payload['readable'], payload['reason'], payload['refusal'], payload['can_sign']),
                         (False, 'replay', checks.REFUSALS['unreadable'], False))
        response = self.post(dictation, 'note', {'draft': payload['draft'], 'revision': payload['revision'],
                                                 'op': {'op': 'field', 'field': 'place_of_service', 'value': 'Place'}})
        self.assertEqual((response.status_code, self.refusal(response)), (409, 'unreadable'))
        self.assertEqual(self.post(dictation, 'sign', {'shown_sha256': '0' * 64}).status_code, 409)
        self.assertFalse(dm.NoteSignature.objects.filter(dictation=dictation).exists())
        self.lanes.enabled.append(self.template)  # the practice offers the table template (the faked library's list)
        again = self.post(dictation, 'write-again', {'template': self.template.id})
        self.assertEqual(again.status_code, 200, again.content)
        self.assertEqual(again.json()['state'], dm.Dictation.WRITING)

    def test_a_new_act_through_the_route_stores_the_rule_and_reads(self):
        dictation, draft = tables.review_dictation(self.membership, late_answer(), LATE_TEXTS, template=self.template,
                                                   others=[note_support.COLONOSCOPY['id'], note_support.EGD['id']])
        self.act(dictation, {'op': 'field', 'field': 'place_of_service', 'value': 'Synthetic place'})
        payload = self.payload(dictation)
        entry = next(entry for entry in payload['not_in_note'] if entry['choices'])
        self.act(dictation, {'op': 'decide', 'start': entry['start'], 'end': entry['end'], 'choice': 'leave_out'})
        self.assertEqual([op['claim'] for op in dm.NoteEdit.objects.filter(draft=draft).values_list('op', flat=True)],
                         [checks.TABLE_CLAIM])
        self.assertEqual([data['claim'] for data in dm.NoteDecision.objects.filter(draft=draft)
                          .values_list('data', flat=True)], [checks.TABLE_CLAIM])
        self.assertTrue(self.payload(dictation).get('readable', True))
