"""Round 5's findings that are no grouping (lane B's B6b: the lead's D825, D828 (7)), each on its own input, rebuilt
from refute-r5/ROUND5-RESULT.json - R5-ACTS-1 and R5-READS-4 (a content judgement shown whenever the row reads as it
was judged; a Keep answers only the marks it showed), R5-READS-1 (an empty answer is never a full read), R5-READS-2 (the
content question asked again at Sign when a question's words changed since the last check), R5-READS-3 (the gates read
again before a read's send), R5-ACTS-2 (a segment the table does not print keeps its yes through another row's edit),
IDEN-R5-1 (an act of a table on a note without one answers release 4.2's 'shape'), R5-ROWS-5 (a value said only where
part of it prints is said so) and R5-READS-5 (the house rule names the ordered retries). Replay and hand-built answers
only; made-up words only.
"""
from __future__ import annotations

import json
from unittest import mock

from django.conf import settings
from django.test import SimpleTestCase

from dictation import library
from dictation import models as dm
from dictation.note import checks, compose, linecheck
from tests import dictation_label_support as ls
from tests import dictation_line_check as lc
from tests import dictation_note_support as ns
from tests import dictation_table_support as tables
from tests.test_dictation_line_check_stage import LineCheckCase
from tests.test_dictation_tables_merged import checked
from tests.test_dictation_tables_reads import left_out_answer, stored
from tests.test_dictation_tables_repair2 import duplex_answer, session as duplex_session
from tests.dictation_table_support import AutomaticRowCheck  # D833 (B): (A) is tested with its gate on

cell = tables.cell


def content_marks(evaluation, part):
    found = evaluation.part_states.get(part)
    return [mark for mark in (found['marks'] if found else []) if mark.startswith('content:')]


def keep_op(evaluation, part):
    return next(choice['op'] for item in evaluation.review()['items'] if item['id'] == part
                for choice in item['choices'] if choice['op']['op'] == checks.KEEP_PRINTED)


class Case(SimpleTestCase):
    maxDiff = None

    def setUp(self):
        library._loaded.clear()
        self.addCleanup(library._loaded.clear)


class AJudgementIsShownWheneverTheRowReadsAsJudgedTests(AutomaticRowCheck, Case):
    """R5-ACTS-1 (graded MEDIUM) and R5-READS-4 (LOW), a draft grouped by position (no labels record): the judgement
    before his latest Keep was never drawn again, so a Keep made while the row read otherwise answered a yes it never
    showed, and the note signed without the dictated 'no reflux.'."""

    def test_r5_acts_1_path_1_the_yes_is_shown_again_when_his_typed_cell_is_deleted(self):
        work = tables.TableSession(left_out_answer())
        marked = checked(work, parts={'left_out:i4': 'yes'})
        self.assertTrue(content_marks(marked, 'left_out:i4'))
        typed = work.do({'op': 'type_cell', 'item': 'i4', 'column': 'reflux', 'text': 'no reflux.'})
        self.assertEqual(content_marks(typed, 'left_out:i4'), [], 'the row reads otherwise')
        kept = work.do(keep_op(typed, 'left_out:i4'))
        self.assertFalse(kept.part_states['left_out:i4']['open'])
        row = next(line for line in kept.review()['lines'] if line['kind'] == 'row' and line['item'] == 'i4')
        back = work.do({'op': 'delete', 'sentence': row['cells'][2]['sentences'][0]['id']})
        state = back.part_states['left_out:i4']
        self.assertTrue(content_marks(back, 'left_out:i4'), 'the yes is shown again: its row reads as judged')
        self.assertTrue(state['open'])
        again = work.do(keep_op(back, 'left_out:i4'))
        self.assertFalse(again.part_states['left_out:i4']['open'], 'his Keep made while it showed answers it')

    def test_r5_reads_4_an_edit_back_to_the_judged_line_shows_the_judgement(self):
        work = tables.TableSession(left_out_answer())
        checked(work, parts={'left_out:i4': 'yes'})
        row = next(line for line in work.evaluation().review()['lines'] if line['kind'] == 'row' and line['item'] == 'i4')
        diameter = row['cells'][1]['sentences'][0]['id']
        six = work.do({'op': 'edit', 'sentence': diameter, 'text': 'six millimeters'})
        kept = work.do(keep_op(six, 'left_out:i4'))
        self.assertFalse(kept.part_states['left_out:i4']['open'])
        row = next(line for line in kept.review()['lines'] if line['kind'] == 'row' and line['item'] == 'i4')
        back = work.do({'op': 'edit', 'sentence': row['cells'][1]['sentences'][0]['id'], 'text': 'five millimeters'})
        self.assertTrue(back.part_states['left_out:i4']['open'])
        self.assertTrue(content_marks(back, 'left_out:i4'))


class ASegmentTheTableDoesNotPrintKeepsItsYesTests(AutomaticRowCheck, Case):
    """R5-ACTS-2's class with labels: the content judgement of a segment no row prints is about its own words - another
    row's edit never removes it."""

    def test_another_rows_edit_never_removes_the_yes_of_a_segment_no_row_prints(self):
        raw = tables.table_answer()
        raw['tables']['superficial']['rows'] = raw['tables']['superficial']['rows'][1:]  # row 1 (S3) printed nowhere
        work = ls.LabelledSession(raw)
        (question,) = [item for item in work.evaluation().open if item['kind'] == 'question']
        marked = checked(work, parts={question['id']: 'yes'})
        (question,) = [item for item in marked.open if item['kind'] == 'question']
        self.assertTrue(any(mark.startswith('content:') for mark in question['marks']))
        row = next(line for line in marked.review()['lines'] if line['kind'] == 'row')
        edited = work.do({'op': 'edit', 'sentence': row['cells'][1]['sentences'][0]['id'], 'text': 'five and a half'})
        (question,) = [item for item in edited.open if item['kind'] == 'question']
        self.assertTrue(any(mark.startswith('content:') for mark in question['marks']))


class TheContentQuestionIsAskedAgainWhenAQuestionChangesTests(AutomaticRowCheck, Case):
    """R5-READS-2 with labels: what a check covers includes each segment question's rows and words as asked - an act of
    his that changes what a question asks makes Sign's first step a check again."""

    def test_a_question_whose_words_changed_since_the_last_check_needs_a_check(self):
        # row 1 printed with row 2's values (row 2 dropped): one flagged question of both segments
        raw = tables.table_answer()
        rows = raw['tables']['superficial']['rows']
        rows[0]['cells'] = [cell('vein', 'S3', 'Great saphenous vein at the junction'),
                            cell('diameter', 'S4', 'five millimeters'), cell('reflux', 'S4', 'no reflux.')]
        raw['tables']['superficial']['rows'] = rows[:1]
        work = ls.LabelledSession(raw)
        done = checked(work)
        self.assertEqual(done.line_check['state'], 'done')
        (before,) = [item for item in done.open if item['kind'] == 'question']
        row = next(line for line in done.review()['lines'] if line['kind'] == 'row' and line['item'] == 'i3')
        # his unchanged Save of row 1's Diameter: the row reads the same, but the words it printed are segment 2's - his
        # Edit decides only its own segment's words (D828 (3)), so they are asked again by the question: its words
        # changed while the note's words did not (R5-READS-2's class: at 0ead2e3df the check stayed 'done')
        same = work.do({'op': 'edit', 'sentence': row['cells'][1]['sentences'][0]['id'], 'text': 'five millimeters'})
        (after,) = [item for item in same.open if item['kind'] == 'question']
        self.assertEqual(same.line_context, done.line_context, 'the note reads the same')
        self.assertTrue({35, 36} <= set(after['positions']) and not {35, 36} & set(before['positions']))
        self.assertEqual(same.line_check['state'], 'needed')


class AnEmptyStartsAnswerIsNoReadTests(AutomaticRowCheck, Case):
    """R5-READS-1, the row-start read of a draft grouped by position: {"starts": []} names not even the first segment
    the prompt asks for - the minimal valid answer is never a read."""

    def test_an_answer_naming_no_start_is_a_failed_read(self):
        evaluation = tables.TableSession(left_out_answer()).evaluation()
        with self.assertRaises(ValueError):
            linecheck.read_starts(json.dumps({'starts': []}), evaluation)


class TheGatesAreReadBeforeEveryReadTests(AutomaticRowCheck, tables.RouteMixin, LineCheckCase):
    """R5-READS-3: the row-start read reads the gates again before its send - a hold standing once the check's own send
    returned stops it."""

    def test_a_hold_standing_after_the_checks_send_stops_the_row_start_read(self):
        dictation = self.table(left_out_answer())
        self.asked(dictation)
        stored(dictation, starts=['Great saphenous vein at the junction', 'Mid thigh'])
        from dictation.note import labels as module
        with mock.patch.object(module, 'gates_closed', return_value='hold'):
            lc.run_queued(dictation, store=False)
        self.assertFalse(dm.DictationRun.objects.filter(dictation=dictation,
                                                        adapter_version=linecheck.STARTS_VERSION).exists())
        op = dm.NoteEdit.objects.filter(draft__dictation=dictation, op__op='line_check').order_by('-id').first().op
        self.assertEqual((op['starts']['state'], op['starts']['kind']), ('not_read', 'hold'))


class AnActOfATableOnANoteWithoutOneTests(AutomaticRowCheck, Case):
    """IDEN-R5-1: on a note without a table, the acts of a table answer release 4.2's 'shape' (nothing appended)."""

    def test_each_act_of_a_table_answers_shape(self):
        work = ns.Session(ns.clean_answer(), ns.CLEAN_TEXTS, template=ns.COLONOSCOPY)
        item = next(each.id for items in work.evaluation().sections.values() for each in items)
        for op in ({'op': 'delete_item', 'item': item, 'part': f'left_out:{item}'},
                   {'op': 'keep_printed', 'part': f'left_out:{item}', 'text': ''},
                   {'op': 'keep_stretch', 'row': item, 'text': ''},
                   {'op': 'keep_row', 'row': item, 'text': '', 'check': 1},
                   {'op': 'type_cell', 'item': item, 'column': 'vein', 'text': 'x'},
                   {'op': 'add_row', 'section': 'findings', 'cells': []},
                   {'op': 'answer', 'question': 'question:row:i1|s1', 'choice': 'keep_printed', 'key': '0'}):
            with self.subTest(op=op['op']):
                self.assertEqual(work.refused(op), 'shape')


class AValueSaidWherePartOfItPrintsTests(AutomaticRowCheck, Case):
    """R5-ROWS-5 (a draft grouped by position): 'accessory vein' listed before 'anterior accessory vein' is chained on
    the words inside the longer name - the longer row's item no longer says its name prints where only part of it
    does."""
    TEXTS = ('Venous duplex of both legs for reflux.',
             'right leg. great saphenous vein at the junction four millimeters reflux yes. anterior accessory vein '
             'reflux no five millimeters. accessory vein uh, reflux no. great saphenous vein in the thigh three '
             'millimeters reflux yes.',
             'Reflux as described in the tables.')

    def test_the_item_says_part_of_it_prints(self):
        rows = [[cell('vein', 'S2', 'right leg. great saphenous vein at the junction'),
                 cell('diameter', 'S2', 'four millimeters'), cell('reflux', 'S2', 'reflux yes.')],
                [cell('vein', 'S2', 'accessory vein'), cell('reflux', 'S2', 'reflux no.')],
                [cell('vein', 'S2', 'anterior accessory vein'), cell('reflux', 'S2', 'reflux no'),
                 cell('diameter', 'S2', 'five millimeters.')],
                [cell('vein', 'S2', 'great saphenous vein in the thigh'), cell('diameter', 'S2', 'three millimeters'),
                 cell('reflux', 'S2', 'reflux yes.')]]
        raw = duplex_answer(self.TEXTS, {'study': [[tables.sentence('S1', self.TEXTS[0])]],
                                         'impression': [[tables.sentence('S3', self.TEXTS[2])]]}, rows,
                            set_aside=[{'segment': 'S2', 'words': 'uh,', 'why': 'filler', 'kept_as': []}])
        evaluation = duplex_session(raw, self.TEXTS).evaluation()
        details = ' '.join(item['detail'] for item in evaluation.review()['items'] if item['kind'] == 'stretch')
        self.assertNotIn("Vein and segment 'anterior accessory vein' was said only where the note already prints it,",
                         details)
        self.assertIn("Vein and segment 'anterior accessory vein' was said only where the note already prints part of "
                      "it, 'accessory vein',", details)


class TheHouseRuleNamesTheOrderedRetriesTests(AutomaticRowCheck, SimpleTestCase):
    """R5-READS-5: ARCHITECTURE.md's Truth rule 2 names D818 (D)'s ordered retry and D828's labelling read - the code
    sends an unusable narrow read once more, and the canon says so."""

    def test_truth_rule_2_names_them(self):
        text = ' '.join((settings.BASE_DIR / 'ARCHITECTURE.md').read_text(encoding='utf-8').split())
        self.assertIn("a table note's narrow read that was not made (not sent, refused, declined, or an answer that is "
                      "not a full read) is sent ONCE more at once - D818 (D)'s row-start read", text)
        self.assertIn("the lead's D828 labelling read of a table note's dictation (`dictation/note/labels.py`)", text)
        self.assertIn('it is never made after an unknown outcome, and never a third time in that job', text)
