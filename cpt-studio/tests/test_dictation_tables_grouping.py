"""THE GROUPING BY LABELS (lane B's B6b, stages 2 and 3: the lead's D828 (2), (3), (5)) on the made-up @4 table
fixture (tests/dictation_table_support.py) and hand-built two-leg dictations: the claim stays the position claim (anchors,
windows for the cells, OUTSIDE), and the left-out words are grouped from the FROZEN labels of one read and the trace -
P edges (a row prints a segment's word), G edges (a value the writer gave a row, printed nowhere, traced to its free
copies, its own segment first), union-find - into a clean row's question, ONE flagged question for any other component
(a merge, a row printing two segments, a value given from another segment), and a flagged question for a segment the
table does not print; words about no row stay one-by-one entries whose Put it back is their own sentence, never a table
cell; an opener's words their own; a Delete of a row decides only its own segment's words it printed (D823's principle,
by labels: B3's 'left leg.' asked by itself after the delete); Keep decides only its question's words, tied to the
question's whole content (D818 (A)); without a valid read, every left-out word one run at a time, no position stretch,
the tables say their rows were not checked. Pure: no database; made-up words only.
"""
from __future__ import annotations

from django.test import SimpleTestCase

from dictation import library
from dictation.note import checks
from tests import dictation_label_support as ls
from tests import dictation_table_support as tables
from tests.test_dictation_tables_reads import ROW_2_PRINTS, left_out_answer
from tests.dictation_table_support import AutomaticRowCheck  # D833 (B): (A) is tested with its gate on

cell, source, sentence = tables.cell, tables.source, tables.sentence


def questions(evaluation):
    return [item for item in evaluation.open if item['kind'] == 'question']


def runs(evaluation):
    return [item for item in evaluation.open if item['kind'] == 'run']


def entries(evaluation):
    return [item for item in evaluation.open if item['kind'] == 'entry']


def review_item(evaluation, item_id):
    return next(item for item in evaluation.review()['items'] if item['id'] == item_id)


def answer_op(evaluation, item_id, choice):
    item = review_item(evaluation, item_id)
    return next(each['op'] for each in item['choices'] if each['choice'].split(':')[0] == choice)


class Case(SimpleTestCase):
    maxDiff = None

    def setUp(self):
        library._loaded.clear()
        self.addCleanup(library._loaded.clear)


class AQuestionIsTheSegmentsLeftOutWordsTests(AutomaticRowCheck, Case):
    def test_a_clean_table_with_true_labels_asks_no_question_and_its_filler_is_an_entry_of_its_own_sentence(self):
        evaluation = ls.LabelledSession().evaluation()
        self.assertEqual(evaluation.label_mode, checks.LABELLED)
        self.assertEqual(questions(evaluation), [])
        self.assertEqual([(item['entry']) for item in entries(evaluation)], ['8:9'])
        um = evaluation.entry_by_key[(8, 9)]
        self.assertTrue(um.offers, 'the deep sentence after it')
        self.assertTrue(all(not evaluation._is_cell(offer) for offer in um.offers))
        sections = {section['key']: section for section in evaluation.review()['sections']}
        self.assertEqual(sections['superficial']['starts_unread'], '')

    def test_a_rows_left_out_words_are_its_unflagged_question_with_four_answers(self):
        evaluation = ls.LabelledSession(left_out_answer()).evaluation()
        (question,) = questions(evaluation)
        self.assertEqual((question['question'], question['rows'], question['segments'], question['positions'],
                          question['reasons'], question['not_checked']), ('row', ['i4'], [2], [37, 38], [], False))
        self.assertEqual([item['entry'] for item in entries(evaluation)], ['8:9'],
                         "the words are the question's: no one-by-one entry but the deep sentence's filler")
        item = review_item(evaluation, question['id'])
        self.assertEqual(item['label'], checks.QUESTION_LABELS['row'])
        self.assertIn("You dictated: 'Mid thigh five millimeters no reflux.'.", item['detail'])
        self.assertIn("Not in the note: 'no reflux.'", item['detail'])
        self.assertIn(f"prints: '{ROW_2_PRINTS}'.", item['detail'])
        self.assertEqual([choice['label'] for choice in item['choices']],
                         ['Keep the row as printed', 'Edit Vein and segment', 'Edit Diameter', 'Edit Reflux',
                          'Delete the row', 'Add a row'])
        self.assertNotIn('Marked', item['detail'])

    def test_keep_decides_exactly_the_words_it_asks_tied_to_its_whole_content(self):
        session = ls.LabelledSession(left_out_answer())
        evaluation = session.evaluation()
        (question,) = questions(evaluation)
        kept = session.do(answer_op(evaluation, question['id'], 'keep_printed'))
        self.assertEqual(questions(kept), [])
        self.assertNotIn('question', [item['kind'] for item in kept.open])
        self.assertNotIn('run', [item['kind'] for item in kept.open])
        stored = session.acts[-1][2]
        self.assertEqual((stored['op'], stored['choice'], stored['asked']), ('answer', 'keep_printed', [37, 38]))
        # an act on ANOTHER row never reopens it (D803 (3)'s locality)
        row_1 = next(line for line in kept.review()['lines'] if line['kind'] == 'row' and line['item'] == 'i3')
        again = session.do({'op': 'edit', 'sentence': row_1['cells'][1]['sentences'][0]['id'], 'text': 'seven millimeters'})
        self.assertEqual(questions(again), [], "another row's act reopens nothing")
        # an act on ITS row reopens it (its line changed)
        row_2 = next(line for line in again.review()['lines'] if line['kind'] == 'row' and line['item'] == 'i4')
        mine = session.do({'op': 'edit', 'sentence': row_2['cells'][1]['sentences'][0]['id'], 'text': 'six millimeters'})
        self.assertEqual([item['positions'] for item in questions(mine)], [[37, 38]])

    def test_a_stale_key_is_refused_and_nothing_is_appended(self):
        session = ls.LabelledSession(left_out_answer())
        evaluation = session.evaluation()
        (question,) = questions(evaluation)
        op = dict(answer_op(evaluation, question['id'], 'keep_printed'), key='0' * 32)
        self.assertEqual(session.refused(op), 'choice')
        self.assertEqual(session.refused(dict(op, question='question:row:i9|s9')), 'missing')
        self.assertEqual(session.refused(dict(answer_op(evaluation, question['id'], 'keep_printed'), choice='leave_out')),
                         'choice')


class AMergeIsOneFlaggedQuestionTests(AutomaticRowCheck, Case):
    def test_a_dropped_row_is_a_segment_the_table_does_not_print(self):
        raw = tables.table_answer()
        raw['tables']['superficial']['rows'] = raw['tables']['superficial']['rows'][:1]  # row 2 (S4) printed nowhere
        evaluation = ls.LabelledSession(raw).evaluation()
        (question,) = questions(evaluation)
        self.assertEqual((question['question'], question['rows'], question['segments'], question['positions']),
                         ('unprinted', [], [2], [33, 34, 35, 36, 37, 38]))
        self.assertIn('unprinted_segment', question['reasons'])
        item = review_item(evaluation, question['id'])
        self.assertEqual(item['label'], checks.QUESTION_LABELS['unprinted'])
        self.assertEqual([choice['label'] for choice in item['choices']],
                         ['Keep the table as printed', 'Add a row to Superficial veins', 'Add a row to Perforator veins'])
        self.assertIn(checks.FLAG_WORDS['unprinted_segment'], item['detail'])

    def test_a_row_printing_two_segments_is_one_flagged_question_asking_both_segments_left_out_words(self):
        raw = tables.table_answer()
        rows = raw['tables']['superficial']['rows']
        rows[0]['cells'] = [cell('vein', 'S3', 'Great saphenous vein at the junction'),
                            cell('diameter', 'S4', 'five millimeters'), cell('reflux', 'S4', 'no reflux.')]
        raw['tables']['superficial']['rows'] = rows[:1]
        evaluation = ls.LabelledSession(raw).evaluation()
        (question,) = questions(evaluation)
        self.assertEqual((question['question'], question['rows'], question['segments']), ('conflict', ['i3'], [1, 2]))
        self.assertIn('row_two_segments', question['reasons'])
        self.assertEqual(question['positions'], [26, 27, 28, 29, 30, 31, 32, 33, 34])
        self.assertTrue(any(mark.startswith('flag:') for mark in question['marks']))

    def test_the_merged_rows_delete_decides_only_its_own_segments_words_and_the_other_segment_is_asked_again(self):
        raw = tables.table_answer()
        rows = raw['tables']['superficial']['rows']
        rows[0]['cells'] = [cell('vein', 'S3', 'Great saphenous vein at the junction'),
                            cell('diameter', 'S4', 'five millimeters'), cell('reflux', 'S4', 'no reflux.')]
        raw['tables']['superficial']['rows'] = rows[:1]
        session = ls.LabelledSession(raw)
        after = session.do({'op': 'delete_item', 'item': 'i3'})
        decided = after.edit_decides[1]
        self.assertTrue(set(range(20, 26)) <= decided, 'its own segment\'s printed words')
        self.assertFalse(decided & {35, 36, 37, 38}, "another segment's printed words are never its delete's")
        # two segments no row prints now, each its own flagged question (the prototype's: one per dropped segment) -
        # segment 1's words the row never printed stay asked too, segment 2's words it printed are asked again
        self.assertEqual([(question['question'], question['segments'], question['positions'])
                          for question in questions(after)],
                         [('unprinted', [1], [26, 27, 28, 29, 30, 31, 32]),
                          ('unprinted', [2], [33, 34, 35, 36, 37, 38])])
        self.assertNotIn(26, decided)


class WordsAboutNoRowAreNeverARowsTests(AutomaticRowCheck, Case):
    BAKER = ('Venous duplex of the right leg for reflux.',
             'Um, the common femoral and femoral veins are compressible with no reflux.',
             'Great saphenous vein at the junction six millimeters with reflux of two seconds.',
             'Mid thigh five millimeters no reflux. There is a Baker cyst in the popliteal fossa.',
             'The small saphenous vein is not dilated.',
             'Perforator at the mid calf three millimeters with reflux.',
             'Reflux in the great saphenous vein.')
    # S4 39-47 the finding; S5 48-54; S6 55-63; S7 64-69
    SPANS = ((0, 19, 'neither'), (20, 32, 'segment-1'), (33, 38, 'segment-2'), (39, 54, 'neither'),
             (55, 63, 'segment-3'), (64, 69, 'neither'))

    def session(self, labels='true'):
        return ls.LabelledSession(tables.table_answer(), self.BAKER,
                                  labels=ls.true_ranges(self.BAKER, self.SPANS) if labels == 'true' else labels)

    def test_the_baker_cyst_is_never_in_a_rows_question_and_is_put_back_only_into_its_own_sentence(self):
        evaluation = self.session().evaluation()
        self.assertEqual(questions(evaluation), [])
        baker = next(entry for entry in evaluation.entries if entry.positions and entry.positions[0] == 39)
        # the sentence printing the nearest printed word before it is row 2's cell: never offered (D828 (3)); the one
        # after it, the superficial section's own sentence, may be the sentence it was dropped from
        self.assertEqual([evaluation._is_cell(offer) for offer in baker.offers], [False])
        self.assertEqual(evaluation.choices(baker), ['put_back', 'leave_out'])
        self.assertEqual(entries(evaluation), [{'id': 'entry:8:9', 'kind': 'entry', 'entry': '8:9', 'used': False},
                                               {'id': 'entry:39:48', 'kind': 'entry', 'entry': '39:48', 'used': False}])

    def test_without_a_read_the_same_words_are_one_run_and_the_tables_say_their_rows_were_not_checked(self):
        evaluation = self.session(labels=None).evaluation()
        self.assertEqual(evaluation.label_mode, checks.UNLABELLED)
        self.assertEqual(questions(evaluation), [])
        self.assertEqual(evaluation.stretches, {}, 'no position stretch is used')
        baker = next(entry for entry in evaluation.entries if entry.positions and entry.positions[0] == 39)
        self.assertEqual([evaluation._is_cell(offer) for offer in baker.offers], [False], 'never a cell, without labels')
        sections = {section['key']: section for section in evaluation.review()['sections']}
        self.assertEqual(sections['superficial']['starts_unread'], checks.LABELS_UNREAD_NOTE)
        self.assertEqual(sections['perforators']['starts_unread'], checks.LABELS_UNREAD_NOTE)
        self.assertNotIn('starts_unread', sections['deep'])


class TwoLegs:
    """A hand-built two-leg dictation (made-up words): S1 the study, S2 the right leg's two rows after its opener, S3 the
    left leg's two rows after its opener, S4 the impression; the writer prints each opener in the first cell of the row
    after it (BP-7)."""
    TEXTS = ('Venous duplex of both legs for reflux.',
             'right leg. great saphenous vein at the junction four millimeters reflux yes. small saphenous vein three '
             'millimeters reflux no.',
             'left leg. great saphenous vein at the junction five millimeters reflux no. small saphenous vein two '
             'millimeters reflux yes.',
             'Reflux as described.')
    # S1 0-6; S2: right(7) leg.(8) great(9)..yes.(18) small(19)..no.(25); S3: left(26) leg.(27) great(28)..no.(37)
    # small(38)..yes.(44); S4 45-47
    SPANS = ((0, 6, 'neither'), (7, 8, 'opener'), (9, 18, 'segment-1'), (19, 25, 'segment-2'), (26, 27, 'opener'),
             (28, 37, 'segment-3'), (38, 44, 'segment-4'), (45, 47, 'neither'))

    @staticmethod
    def raw():
        def row(segment, vein, diameter, reflux):
            return {'cells': [cell('vein', segment, vein), cell('diameter', segment, diameter),
                              cell('reflux', segment, reflux)]}
        return {'template_fit': {'fits': True, 'better_template': '', 'why': ''},
                'sections': [{'section': 'study', 'items': [{'sentences': [sentence('S1')]}]},
                             {'section': 'impression', 'items': [{'sentences': [sentence('S4')]}]}],
                'facts': [], 'set_aside': [],
                'tables': {'superficial': {'rows': [
                    row('S2', 'right leg. great saphenous vein at the junction', 'four millimeters', 'reflux yes.'),
                    row('S2', 'small saphenous vein', 'three millimeters', 'reflux no.'),
                    row('S3', 'left leg. great saphenous vein at the junction', 'five millimeters', 'reflux no.'),
                    row('S3', 'small saphenous vein', 'two millimeters', 'reflux yes.')]},
                    'perforators': {'rows': []}}}

    @classmethod
    def session(cls, labels='true'):
        return ls.LabelledSession(cls.raw(), cls.TEXTS,
                                  labels=ls.true_ranges(cls.TEXTS, cls.SPANS) if labels == 'true' else labels)


class TheOpenerIsNeverARowsTests(AutomaticRowCheck, Case):
    def test_b3_deleting_the_left_legs_first_row_asks_left_leg_by_itself(self):
        """D823's B3, fixed by labels: the Delete decides its own segment's printed words only; 'left leg.' is asked
        again by itself, offering the head of the rows it opens."""
        session = TwoLegs.session()
        before = session.evaluation()
        self.assertEqual([item['id'] for item in before.open if item['kind'] in ('question', 'run', 'entry')], [])
        left = next(line for line in before.review()['lines'] if line['kind'] == 'row' and 'left leg.' in line['text'])
        after = session.do({'op': 'delete_item', 'item': left['item']})
        self.assertNotIn(26, after.edit_decides[1])
        self.assertNotIn(27, after.edit_decides[1])
        self.assertEqual(after.edit_decides[1], set(range(28, 38)))
        (run,) = runs(after)
        self.assertEqual((run['klass'], run['positions']), ('opener', [26, 27]))
        item = review_item(after, run['id'])
        self.assertEqual(item['label'], checks.RUN_LABELS['opener'])
        head = next(line for line in after.review()['lines'] if line['kind'] == 'row' and line['text'].startswith(
            'Vein and segment: small saphenous vein; Diameter: two'))
        head_cell = head['cells'][0]['sentences'][0]['id']
        self.assertEqual(run['offers'][0], head_cell)
        self.assertEqual([choice['label'] for choice in item['choices']][-1], 'Leave it out')
        self.assertTrue(item['choices'][0]['label'].startswith('Put it back at the head of'))
        # put back at the head: the left leg's rows read as the left leg's again
        put = session.do(item['choices'][0]['op'])
        printed = [line['text'] for line in put.review()['lines'] if line['kind'] == 'row']
        self.assertIn('Vein and segment: left leg. small saphenous vein; Diameter: two millimeters; Reflux: reflux yes.',
                      printed)
        self.assertEqual(runs(put), [])
        # his own put back stands where he put it: the head cell is no "joined" item for the deleted row between
        self.assertNotIn('joined', [opened['kind'] for opened in put.open])

    def test_without_a_read_the_delete_decides_no_word(self):
        session = TwoLegs.session(labels=None)
        before = session.evaluation()
        left = next(line for line in before.review()['lines'] if line['kind'] == 'row' and 'left leg.' in line['text'])
        after = session.do({'op': 'delete_item', 'item': left['item']})
        self.assertEqual(after.edit_decides[1], set())
        (run,) = runs(after)
        self.assertEqual(run['positions'], list(range(26, 38)))
        self.assertFalse(after.can_sign())


class TheContentMarkIsShownWheneverItsContentStandsTests(AutomaticRowCheck, Case):
    """R5-ACTS-1 and R5-READS-4: a content judgement is drawn whenever the question's rows read and its words stand as
    judged - whatever Keeps were made between - and a Keep answers only the marks it showed."""

    def judged(self, session, says='yes'):
        evaluation = session.evaluation()
        (question,) = questions(evaluation)
        session.edits += 1
        session.acts.append(('edit', session.edits, {
            'op': 'line_check', 'state': 'checked', 'kind': '', 'context': evaluation.line_context, 'run': '',
            'job': None, 'lines': [], 'rows': [{'id': row['id'], 'text': row['text'], 'verdict': 'agrees', 'quote': '',
                                                'source': ''} for row in evaluation.table_rows],
            'parts': [{'id': question['id'], 'text': '\n'.join(next(each for each in evaluation.questions
                                                               if each['id'] == question['id'])['lines']),
                       'left_out': question['positions'], 'answer': says}]}))
        return session.evaluation()

    def test_r5_acts_1_a_yes_shown_again_when_his_typed_cell_is_taken_back(self):
        session = ls.LabelledSession(left_out_answer())
        marked = self.judged(session)
        (question,) = questions(marked)
        self.assertTrue(any(mark.startswith('content:') for mark in question['marks']))
        typed = session.do({'op': 'type_cell', 'item': 'i4', 'column': 'reflux', 'text': 'no reflux.'})
        (question,) = questions(typed)
        self.assertFalse(any(mark.startswith('content:') for mark in question['marks']), 'the row reads otherwise')
        kept = session.do(answer_op(typed, question['id'], 'keep_printed'))
        self.assertEqual(questions(kept), [])
        row_2 = next(line for line in kept.review()['lines'] if line['kind'] == 'row' and line['item'] == 'i4')
        typed_id = row_2['cells'][2]['sentences'][0]['id']
        back = session.do({'op': 'delete', 'sentence': typed_id})
        (question,) = questions(back)
        self.assertTrue(any(mark.startswith('content:') for mark in question['marks']),
                        'the row reads as judged again: the yes is shown, and the Keep made without it answers nothing')

    def test_a_keep_made_while_the_mark_showed_answers_the_same_judgement_given_again(self):
        session = ls.LabelledSession(left_out_answer())
        marked = self.judged(session)
        (question,) = questions(marked)
        kept = session.do(answer_op(marked, question['id'], 'keep_printed'))
        self.assertEqual(questions(kept), [])
        again = self.judged_again(session)
        self.assertEqual(questions(again), [], 'an unchanged judgement never reopens a Keep made after it')

    def test_a_yes_given_after_his_keep_opens_the_question_again(self):
        """Mutant mA5 survived without it: his Keep answers only the marks it showed - a judgement given after it (its
        content unchanged) opens the question again, the mark drawn; a Keep made while it shows answers it."""
        session = ls.LabelledSession(left_out_answer())
        before = session.evaluation()
        (question,) = questions(before)
        self.assertFalse(any(mark.startswith('content:') for mark in question['marks']))
        kept = session.do(answer_op(before, question['id'], 'keep_printed'))
        self.assertEqual(questions(kept), [])
        stored = next(each for each in kept.questions if each['id'] == question['id'])
        session.edits += 1
        session.acts.append(('edit', session.edits, {
            'op': 'line_check', 'state': 'checked', 'kind': '', 'context': kept.line_context, 'run': '', 'job': None,
            'lines': [], 'rows': [{'id': row['id'], 'text': row['text'], 'verdict': 'agrees', 'quote': '', 'source': ''}
                                  for row in kept.table_rows],
            'parts': [{'id': stored['id'], 'text': '\n'.join(stored['lines']), 'left_out': stored['asked'],
                       'answer': 'yes'}]}))
        marked = session.evaluation()
        (reopened,) = questions(marked)
        self.assertEqual(reopened['id'], question['id'])
        self.assertTrue(any(mark.startswith('content:') for mark in reopened['marks']), 'the yes is drawn')
        again = session.do(answer_op(marked, reopened['id'], 'keep_printed'))
        self.assertEqual(questions(again), [], 'his Keep made while the yes shows answers it')

    def judged_again(self, session):
        evaluation = session.evaluation()
        session.edits += 1
        first = next(op for _kind, _id, op in session.acts if isinstance(op, dict) and op.get('op') == 'line_check')
        session.acts.append(('edit', session.edits, dict(first, context=evaluation.line_context)))
        return session.evaluation()


class UncertainWordsAreTheirOwnAndTheirRowsNotCheckedTests(AutomaticRowCheck, Case):
    def test_a_left_out_word_labelled_unsure_is_its_own_entry_and_the_segments_beside_it_are_not_checked(self):
        words = ls.words_of(tables.TABLE_SEGMENTS)
        made = ls.ranges(((0, 19, 'neither'), (20, 32, 'segment-1'), (33, 36, 'segment-2'), (37, 38, 'unsure'),
                          (39, 45, 'neither'), (46, 54, 'segment-3'), (55, 60, 'neither')), words)
        evaluation = ls.LabelledSession(left_out_answer(), labels=made).evaluation()
        unsure = next(entry for entry in evaluation.entries if entry.positions[0] == 37)
        self.assertEqual(evaluation.choices(unsure)[-1], 'leave_out')
        self.assertTrue(all(not evaluation._is_cell(offer) for offer in unsure.offers))
        self.assertIn('entry:37:39', [item['id'] for item in evaluation.open])
        # the segments nearest it (row 2's before it, the perforator's after it): their rows must be confirmed - each a
        # question asking nothing but saying it was not checked (the prototype's rule: fail-safe, one press each)
        self.assertEqual([(q['rows'], q['positions'], q['not_checked']) for q in questions(evaluation)],
                         [(['i4'], [], True), (['i7'], [], True)])
        printed_unsure = ls.LabelledSession(labels=ls.ranges(
            ((0, 19, 'neither'), (20, 32, 'segment-1'), (33, 34, 'unsure'), (35, 38, 'segment-2'), (39, 45, 'neither'),
             (46, 54, 'segment-3'), (55, 60, 'neither')), words)).evaluation()
        self.assertTrue(printed_unsure.questions and all(q['not_checked'] for q in printed_unsure.questions
                                                         if 'i4' in q['rows']))


class ANeitherRunIsPutBackOnlyIntoItsOwnSentenceTests(AutomaticRowCheck, Case):
    """D828 (3): a remark the writer printed in a row's cell (a row printing words about no row: flagged), then that
    row deleted: the remark is asked again by itself, its Put it back never a table cell."""

    def test_the_remark_a_deleted_row_printed_is_asked_again_never_into_a_cell(self):
        texts = ('Venous duplex of the right leg for reflux.', 'The deep veins are normal.',
                 'Great saphenous vein at the junction six millimeters the patient was standing reflux yes.',
                 'Mid thigh five millimeters no reflux.', 'Reflux in the great saphenous vein.')
        # S1 0-7; S2 8-12; S3 13-26 (13-20 segment 1, 21-24 the remark, 25-26 segment 1); S4 27-32; S5 33-38
        spans = ((0, 12, 'neither'), (13, 20, 'segment-1'), (21, 24, 'neither'), (25, 26, 'segment-1'),
                 (27, 32, 'segment-2'), (33, 38, 'neither'))
        raw = tables.table_answer(sections=[{'section': 'study', 'items': [{'sentences': [sentence('S1')]}]},
                                            {'section': 'deep', 'items': [{'sentences': [sentence('S2')]}]},
                                            {'section': 'impression', 'items': [{'sentences': [sentence('S5')]}]}],
                                  facts=[], set_aside=[], tables={'superficial': {'rows': [
                                      {'cells': [cell('vein', 'S3', 'Great saphenous vein at the junction'),
                                                 cell('diameter', 'S3', 'six millimeters the patient was standing'),
                                                 cell('reflux', 'S3', 'reflux yes.')]},
                                      {'cells': [cell('vein', 'S4', 'Mid thigh'), cell('diameter', 'S4', 'five millimeters'),
                                                 cell('reflux', 'S4', 'no reflux.')]}]}, 'perforators': {'rows': []}})
        session = ls.LabelledSession(raw, texts, labels=ls.true_ranges(texts, spans))
        before = session.evaluation()
        (question,) = questions(before)
        self.assertIn('prints_neither', question['reasons'])
        row = next(line['item'] for line in before.review()['lines'] if line['kind'] == 'row'
                   and 'the patient was standing' in line['text'])
        after = session.do({'op': 'delete_item', 'item': row})
        self.assertEqual(after.edit_decides[1], set(range(13, 21)) | {25, 26})
        (run,) = runs(after)
        self.assertEqual((run['klass'], run['positions']), ('neither', [21, 22, 23, 24]))
        self.assertTrue(all(not after._is_cell(offer) for offer in run['offers']), run['offers'])


class ADecisionMadeBeforeTheReadStandsWhenSignReadsTheLabelsTests(AutomaticRowCheck, Case):
    """D828 (1), (5): a draft whose read failed asks every left-out word one run at a time; Sign makes the read once
    more, and when it reads, the entries split into the runs of one label. A decision he made on an entry before that
    read decides every run it splits into, exactly as he chose - the note stays readable (never 'replay')."""

    SPLIT = ((0, 19, 'neither'), (20, 32, 'segment-1'), (33, 37, 'segment-2'), (38, 38, 'neither'),
             (39, 45, 'neither'), (46, 54, 'segment-3'), (55, 60, 'neither'))

    def test_his_leave_out_of_an_entry_the_labels_split_decides_each_of_its_runs(self):
        session = ls.LabelledSession(left_out_answer(), labels=None)
        before = session.evaluation()
        self.assertEqual(before.label_mode, checks.UNLABELLED)
        self.assertIn((37, 39), before.entry_by_key)
        session.do({'op': 'decide', 'start': 37, 'end': 39, 'choice': 'leave_out'})
        session.labels = ls.ranges(self.SPLIT, ls.words_of(tables.TABLE_SEGMENTS))
        after = session.evaluation()  # Sign's read made: the draft now labelled
        self.assertEqual((after.readable, after.reason), (True, ''), 'the note stays readable')
        self.assertEqual(after.label_mode, checks.LABELLED)
        self.assertEqual([(key, after.entry_by_key[key].decision[1]) for key in ((37, 38), (38, 39))],
                         [((37, 38), 'leave_out'), ((38, 39), 'leave_out')])
        self.assertEqual([item['id'] for item in after.open if item['kind'] in ('entry', 'run')
                          and item.get('entry') in ('37:38', '38:39')], [])
        self.assertTrue(all(37 not in question['positions'] and 38 not in question['positions']
                            for question in questions(after)))


class AValueGivenOutsideIsTracedToItsOwnSegmentFirstTests(AutomaticRowCheck, Case):
    """D828 (2), the prototype's G edge (mutant mG3 survived without it): a value the writer gave a row that prints
    nowhere is traced to its free copies in the row's OWN segment first - only when none is there, to the others. Here
    the value ('reflux yes.', said before the row's name, outside its window) is said, unprinted, in the row's own
    segment and in the next row's: the row stays its own clean question, never joined to the next row's."""

    TEXTS = ('Venous duplex of the right leg for reflux.',
             'great saphenous vein at the junction six millimeters reflux yes.',
             'reflux yes. mid thigh five millimeters.',
             'below the knee four millimeters reflux yes.',
             'Reflux as described.')
    # S1 0-7; S2 great(8)..yes.(17); S3 reflux(18) yes.(19) mid(20)..millimeters.(23); S4 below(24)..yes.(30); S5 31-33
    SPANS = ((0, 7, 'neither'), (8, 17, 'segment-1'), (18, 23, 'segment-2'), (24, 30, 'segment-3'), (31, 33, 'neither'))

    @staticmethod
    def raw():
        return {'template_fit': {'fits': True, 'better_template': '', 'why': ''},
                'sections': [{'section': 'study', 'items': [{'sentences': [sentence('S1')]}]},
                             {'section': 'impression', 'items': [{'sentences': [sentence('S5')]}]}],
                'facts': [], 'set_aside': [],
                'tables': {'superficial': {'rows': [
                    {'cells': [cell('vein', 'S2', 'great saphenous vein at the junction'),
                               cell('diameter', 'S2', 'six millimeters'), cell('reflux', 'S2', 'reflux yes.')]},
                    {'cells': [cell('vein', 'S3', 'mid thigh'), cell('diameter', 'S3', 'five millimeters.'),
                               cell('reflux', 'S3', 'reflux yes.')]},
                    {'cells': [cell('vein', 'S4', 'below the knee'), cell('diameter', 'S4', 'four millimeters')]}]},
                    'perforators': {'rows': []}}}

    def test_the_rows_value_is_traced_to_its_own_segment_and_the_next_row_keeps_its_own_question(self):
        session = ls.LabelledSession(self.raw(), self.TEXTS, labels=ls.true_ranges(self.TEXTS, self.SPANS))
        evaluation = session.evaluation()
        rows = [item for item in evaluation.sections['superficial'] if item.row]
        reflux = next(s for s in rows[1].sentences if s.kind == checks.DICTATED and s.column == 'reflux')
        self.assertTrue(any(run is checks.OUTSIDE for run in reflux.sources), 'said before the name: outside its window')
        self.assertEqual([(q['rows'], q['segments'], q['positions'], q['reasons']) for q in questions(evaluation)],
                         [([rows[1].id], [2], [18, 19], []), ([rows[2].id], [3], [29, 30], [])])
