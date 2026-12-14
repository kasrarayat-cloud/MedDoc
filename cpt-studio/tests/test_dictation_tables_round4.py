"""Repair B6 of lane B's table sections: the lead's D818, after round 4 of the refutation (refute-r4/ROUND4-RESULT.json).
Made-up words only; no provider call (every read's answer is built here and read by the read's own reader, or stored
where lane T's replay writer reads it). Positions only - no word list, no word class (D568, D679): meaning stays the AI's
(the two narrow reads) and the doctor's. Each class holds one decision, each test written to fail on 17e2877fa first and
each finding's own input run again.

(A) KEEP AND MARKS BOUND TO WHAT WAS ASKED (ACTS-R4-1, ROWS-R4-2, R4-READS-2, ACTS-R4-6). Keep the row as printed is tied
    to the row's exact line, the exact words the item ASKED when it was pressed, the words it CARRIED as marked (a value
    said in its part that another row was given), and the marks it showed - marks by their content (a start by its
    position, a content judgement by the row line and the words it was given for), never by a check's id. Any change of
    any of them reopens it, carried words moving into the asking included. A content mark, once given for a part, is
    removed only by the doctor's own act on that row (a Keep made after it, Delete the row, his edit of that row) - never
    by another row's act, never by a later read; an unchanged judgement at a later check never reopens a Keep made
    after it.
(B) AN UNPLACED ROW IS ITS OWN (ROWS-R4-8). A row the chain could not place has its own part - the copy of its name
    that no chained row's anchor stands on, the one its own values follow - and its item quotes that; a value of it said
    in another row's part marks that row (both rows marked), so no act on one row moves another row's words through it.
(C) THE TIE OF A COPY (ROWS-R4-6). A value said in two rows' parts is traced to the copy in the row nearest the row it
    was given to, by the rows' order - so a shift marks the row that lost the value, and a copy of words a row prints
    itself marks only the copying row.
(D) A READ NOT MADE IS SAID WHERE HE SIGNS (ACTS-R4-2, R4-READS-3): when the row-start read of a note holding a row item
    was not made (not sent, refused, unreadable - or its check could not be made or read), the table section of the
    review says so in fixed words, which the page draws in the Sign box and the before-Sign list; Sign's check makes a
    read that fails once more, and a read that then succeeds and marks reopens the kept item before Sign.
(E) DELETE THE ROW SAYS WHAT IT LEAVES OUT (ROWS-R4-1, disclosure only - its scope is today's). Any Delete the row but
    the row item's own - the row line's, a marked item's, the row check's - is refused 'held' while that row's row item
    asks words, pointing to the item; the item's own Delete the row names every word it leaves out, in the item and as
    its button's description.
(F) The LOWs fixed here: Keep the table as printed tied to the table as it prints (ROWS-R4-9, ACTS-R4-3); an entry whose
    words stand in two rows' parts is answered by both rows' items (ACTS-R4-5).
"""
import copy
import json
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.test import SimpleTestCase

from dictation import library
from dictation import models as dm
from dictation.note import checks, compose, linecheck
from dictation.note import request as note_request
from tests import dictation_line_check as lc
from tests import dictation_note_support as ns
from tests import dictation_seeded_merges as merges
from tests import dictation_table_support as tables
from tests import test_dictation_tables_seeded as seeded
from tests.test_dictation_line_check_stage import LineCheckCase
from tests.test_dictation_tables_merged import checked, entries_of, item_shown, left_items, part_of
from tests.test_dictation_tables_reads import left_out_answer
from tests.test_dictation_tables_repair2 import duplex_answer, rows, session, unanswerable
from tests.test_dictation_tables_stretch import BASE, base, cell_of, port, single, stretch_items
from tests.dictation_table_support import AutomaticRowCheck  # D833 (B): (A) is tested with its gate on

LEFT_OUT = checks.LEFT_OUT
cell, src = tables.cell, tables.source


def sentence(segment, words):
    return {'text': words, 'sources': [src(segment, words)]}


def choice_op(evaluation, item_id, label):
    """The op of the item's choice so labelled, as the review offers it."""
    return next(choice['op'] for choice in item_shown(evaluation, item_id)['choices'] if choice['label'] == label)


def keep_op(evaluation, part):
    return next(choice['op'] for choice in item_shown(evaluation, part)['choices']
                if choice['op']['op'] == checks.KEEP_PRINTED)


def content_marks(evaluation, part):
    state = evaluation.part_states.get(part)
    return [mark for mark in (state or {}).get('marks', ()) if mark.startswith('content:')]


def acts_r4_1():
    """ACTS-R4-1's own input: the @4 fixture with a filler 'uh' in S3; the writer gives row 1's Reflux ('with reflux of two
    seconds.', said in row 1's part) to row 2 and drops row 2's own ('no reflux.') - so row 1's row item asks 'uh' and
    lists the reflux words a marked item carries."""
    texts = list(tables.TABLE_SEGMENTS)
    texts[2] = 'Great saphenous vein at the junction uh six millimeters with reflux of two seconds.'
    raw = tables.table_answer()
    superficial = raw['tables']['superficial']['rows']
    superficial[1]['cells'] = [each for each in superficial[1]['cells'] if each['column'] != 'reflux'] + [
        superficial[0]['cells'][2]]
    superficial[0]['cells'] = superficial[0]['cells'][:2]
    raw['set_aside'].append({'segment': 'S3', 'words': 'uh', 'why': 'filler', 'kept_as': []})
    return raw, texts


ROWS_R4_2_TEXTS = ('Venous duplex of both legs for reflux.',
                   'great saphenous vein at the junction six millimeters reflux yes previously four millimeters. '
                   'great saphenous vein in the thigh reflux no.',
                   'Reflux as described in the tables.')


def rows_r4_2():
    """ROWS-R4-2's own input: row 1 given its reflux only, row 2 given row 1's 'six millimeters' (a shift); row 1's part
    asks 'previously four millimeters.' and lists 'six millimeters', which the marked item carries."""
    s2 = 'S2'
    superficial = [[cell('vein', s2, 'great saphenous vein at the junction'), cell('reflux', s2, 'reflux yes')],
                   [cell('vein', s2, 'great saphenous vein in the thigh'), cell('diameter', s2, 'six millimeters'),
                    cell('reflux', s2, 'reflux no.')]]
    sections = {'study': [[sentence('S1', ROWS_R4_2_TEXTS[0])]], 'impression': [[sentence('S3', ROWS_R4_2_TEXTS[2])]]}
    return duplex_answer(ROWS_R4_2_TEXTS, sections, superficial), ROWS_R4_2_TEXTS


# --- (A) KEEP AND MARKS BOUND TO WHAT WAS ASKED -----------------------------------------------------------------------

class TheKeepIsBoundToWhatWasAskedTests(AutomaticRowCheck, SimpleTestCase):
    maxDiff = None

    def setUp(self):
        self.addCleanup(library._loaded.clear)

    def test_acts_r4_1_path_b_carried_words_moved_into_the_asking_by_another_rows_act_reopen_his_keep(self):
        """Path B: he keeps row 1 as printed (asking 'uh'; the reflux words a marked item carries), then answers the
        marked item by its Delete of row 2's Reflux - an act on row 2. The reflux words are row 1's to ask now: its kept
        item is asked again, never answered by the Keep made while they were carried."""
        work = tables.TableSession(*acts_r4_1())
        evaluation = work.evaluation()
        row_1 = rows(evaluation)[0]
        part = part_of(row_1.id)
        self.assertEqual(left_items(evaluation)[part]['positions'], [26])
        kept = work.do(keep_op(evaluation, part))
        self.assertNotIn(part, left_items(kept))
        delete = choice_op(kept, stretch_items(kept)[0]['id'], 'Delete Superficial veins, row 2, Reflux')
        after = work.do(delete)
        self.assertIn(part, left_items(after), 'the asking changed: his Keep no longer answers the item')
        self.assertEqual(left_items(after)[part]['positions'], [26, 29, 30, 31, 32, 33])
        self.assertIn("'with reflux of two seconds.'", item_shown(after, part)['detail'])
        self.assertFalse(after.can_sign())

    def test_acts_r4_1_path_a_an_act_on_another_row_never_closes_a_reopened_item(self):
        """Path A: Keep row 1 as printed; Keep row 2 (its Keep prints row 1's reflux in row 2: row 1's kept item is asked
        again); then the Delete of row 2's Reflux cell on its line - an act on row 2 - takes the words out again: row 1's
        item stays open, asking them."""
        work = tables.TableSession(*acts_r4_1())
        evaluation = work.evaluation()
        row_1, row_2 = rows(evaluation)[0], rows(evaluation)[1]
        part = part_of(row_1.id)
        work.do(keep_op(evaluation, part))
        kept_2 = work.do(choice_op(work.evaluation(), stretch_items(work.evaluation())[0]['id'],
                                   'Keep Superficial veins, row 2'))
        self.assertIn(part, left_items(kept_2), "row 1's part leaves out other words now")
        after = work.do({'op': 'delete', 'sentence': cell_of(kept_2, 2, 'reflux').id})
        self.assertIn(part, left_items(after), "an act on row 2 never closes row 1's item")
        self.assertEqual(left_items(after)[part]['positions'], [26, 29, 30, 31, 32, 33])

    def test_his_keep_records_what_it_asked_what_it_carried_and_its_marks_by_their_content(self):
        """The Keep stored is bound to the item as he saw it: its row line, the words it asked, the words it carried as
        marked, and its marks by their content - a start by its position, never a check's id."""
        work = tables.TableSession(*acts_r4_1())
        evaluation = work.evaluation()
        part = part_of(rows(evaluation)[0].id)
        kind, stored = checks.validate_op(evaluation, keep_op(evaluation, part))
        self.assertEqual(kind, 'edit')
        self.assertEqual({key: stored[key] for key in ('part', 'asked', 'carried', 'marks')},
                         {'part': part, 'asked': [26], 'carried': [29, 30, 31, 32, 33], 'marks': []})
        self.assertNotIn('left_out', stored)
        marked = checked(single('11'), starts=['right leg. great saphenous vein junction', 'great saphenous vein thigh',
                                               'great saphenous vein knee', 'small saphenous vein calf', 'femoral vein'])
        knee = part_of(rows(marked)[2].id)
        self.assertEqual(left_items(marked)[knee]['marks'], ['start:26'], "the calf row's start, by its position")

    def test_a_keep_stored_before_d818_is_read_as_not_made(self):
        """A Keep the row as printed stored in B5's shape - tied to every left-out word and to marks by a check's id - is
        read as not made: the note reads, and its item is asked again (one more press, never a tie that let another
        row's act close it)."""
        work = tables.TableSession(*acts_r4_1())
        evaluation = work.evaluation()
        part = part_of(rows(evaluation)[0].id)
        work.edits += 1
        work.acts.append(('edit', work.edits, {'op': checks.KEEP_PRINTED, 'part': part, 'text': keep_op(evaluation, part)['text'],
                                               'left_out': [26, 29, 30, 31, 32, 33], 'marks': []}))
        after = work.evaluation()
        self.assertTrue(after.readable, after.reason)
        self.assertIn(part, left_items(after))

    def test_rows_r4_2_another_rows_act_never_removes_a_content_mark_nor_lets_an_older_keep_answer(self):
        """ROWS-R4-2's own acts: (1) Keep row 1 as printed; (2) a check answers row 1 'yes' - marked, asked again; (3) the
        marked item's Delete of row 2's Diameter, an act on row 2 only, moves 'six millimeters' into row 1's asking;
        (4) the next check answers 'no' of the words it now asks. Row 1 stays open and marked throughout."""
        work = session(*rows_r4_2())
        evaluation = work.evaluation()
        part = part_of(rows(evaluation)[0].id)
        work.do(keep_op(evaluation, part))
        self.assertNotIn(part, left_items(work.evaluation()))
        marked = checked(work, parts={part: 'yes'})
        self.assertIn(part, left_items(marked))
        given = content_marks(marked, part)
        self.assertEqual(len(given), 1)
        after = work.do(choice_op(marked, stretch_items(marked)[0]['id'], 'Delete Superficial veins, row 2, Diameter'))
        self.assertIn(part, left_items(after), "an act on row 2 never answers row 1's item")
        self.assertEqual(content_marks(after, part), given, "nor removes its content mark")
        self.assertEqual(left_items(after)[part]['positions'], [13, 14, 17, 18, 19])
        later = checked(work, parts={part: 'no'})
        self.assertIn(part, left_items(later))
        self.assertEqual(content_marks(later, part), given, 'a later read never removes it')
        self.assertIn(checks.LEFT_OUT_WORDS['content_row'], item_shown(later, part)['detail'])

    def test_r4_reads_2_an_unchanged_judgement_at_a_later_check_never_reopens_a_keep_made_after_it(self):
        """R4-READS-2: check 1 marks row 2's item (yes, or unsure); he keeps it as printed; he edits only the
        impression; check 2 gives the same judgement of the same row line and words - his Keep still answers it."""
        for answer in ('yes', 'unsure'):
            with self.subTest(answer):
                work = tables.TableSession(left_out_answer())
                part = part_of(rows(work.evaluation())[1].id)
                marked = checked(work, parts={part: answer})
                self.assertIn(part, left_items(marked))
                kept = work.do(keep_op(marked, part))
                self.assertNotIn(part, left_items(kept))
                impression = kept.sections['impression'][0].sentences[0]
                work.do({'op': 'edit', 'sentence': impression.id, 'text': 'Reflux in the great saphenous vein only.'})
                again = checked(work, parts={part: answer})
                self.assertNotIn(part, left_items(again), 'the same judgement of the same words: still answered')

    def test_the_same_judgement_given_again_never_reopens_a_second_keep_made_after_it(self):
        """B6's own attack (the walk, seed 3): ACTS-R4-1's input - a check marks row 1's item 'yes'; he keeps it; his Keep
        of row 2 prints the words row 1 carried, so row 1's item is asked again; he keeps it again; a later check gives
        the same judgement of the same row line and words - his second Keep, made after that judgement, still answers it."""
        work = tables.TableSession(*acts_r4_1())
        part = part_of(rows(work.evaluation())[0].id)
        marked = checked(work, parts={part: 'yes'})
        work.do(keep_op(marked, part))
        evaluation = work.evaluation()
        kept_2 = work.do(choice_op(evaluation, stretch_items(evaluation)[0]['id'], 'Keep Superficial veins, row 2'))
        self.assertIn(part, left_items(kept_2), 'what it carried changed: asked again')
        again = work.do(keep_op(kept_2, part))
        self.assertNotIn(part, left_items(again))
        self.assertNotIn(part, left_items(checked(work, parts={part: 'yes'})), 'the same judgement: still answered')

    def test_acts_r4_6_case_11_the_same_yes_after_an_edit_of_another_row_keeps_the_keep(self):
        work = single('11')
        part = part_of(rows(work.evaluation())[2].id)
        marked = checked(work, parts={part: 'yes'})
        kept = work.do(keep_op(marked, part))
        work.do({'op': 'edit', 'sentence': cell_of(kept, 1, 'diameter').id, 'text': 'eight millimeters'})
        self.assertNotIn(part, left_items(checked(work, parts={part: 'yes'})))

    def test_a_content_mark_is_removed_only_by_his_own_act_on_that_row(self):
        """Case 11: a 'yes' marks the knee row's item. His Keep made after it answers it; his edit of that row removes
        it (the row reads otherwise: asked again, unmarked until a check judges it); Delete the row takes the item."""
        work = single('11')
        part = part_of(rows(work.evaluation())[2].id)
        marked = checked(work, parts={part: 'yes'})
        self.assertEqual(len(content_marks(marked, part)), 1)
        edited = work.do({'op': 'edit', 'sentence': cell_of(marked, 3, 'diameter').id, 'text': 'nine millimeters'})
        self.assertIn(part, left_items(edited))
        self.assertEqual(content_marks(edited, part), [], 'his edit of that row removed it')
        again = single('11')
        marked = checked(again, parts={part: 'yes'})
        kept = again.do(keep_op(marked, part))
        self.assertNotIn(part, left_items(kept), 'his Keep made after it answers it')
        self.assertNotIn(part, left_items(checked(again, parts={part: 'no'})))

    def test_a_keep_made_after_a_content_mark_answers_it_and_another_rows_act_reopens_the_item_without_it(self):
        """ROWS-R4-2's input, his Keep made AFTER the mark: (1) a check marks row 1 'yes'; (2) he keeps it as printed -
        his Keep answers the mark (removes it); (3) the marked item's Delete of row 2's Diameter moves 'six millimeters'
        into row 1's asking: asked again - without the mark his Keep answered (the next check judges the new words)."""
        work = session(*rows_r4_2())
        part = part_of(rows(work.evaluation())[0].id)
        marked = checked(work, parts={part: 'yes'})
        kept = work.do(keep_op(marked, part))
        self.assertNotIn(part, left_items(kept))
        after = work.do(choice_op(kept, stretch_items(kept)[0]['id'], 'Delete Superficial veins, row 2, Diameter'))
        self.assertIn(part, left_items(after), 'the asking changed: his Keep no longer answers the item')
        self.assertEqual(content_marks(after, part), [])
        self.assertNotIn(checks.LEFT_OUT_WORDS['content_row'], item_shown(after, part)['detail'])

    def test_a_new_judgement_after_his_keep_reopens_it_and_a_later_read_never_closes_it(self):
        work = single('11')
        part = part_of(rows(work.evaluation())[2].id)
        kept = work.do(keep_op(work.evaluation(), part))
        self.assertNotIn(part, left_items(kept))
        reopened = checked(work, parts={part: 'unsure'})
        self.assertIn(part, left_items(reopened), 'a mark his Keep never saw reopens it')
        self.assertIn(part, left_items(checked(work, parts={part: 'no'})))


# --- (B) AN UNPLACED ROW IS ITS OWN -----------------------------------------------------------------------------------

def seeded_case(number, kind, *, mode=None):
    """The committed seeded property's own input (seed 805, its 120 worksheets): ``number``'s ``kind``; with ``mode``,
    the same dictated rows and the same writer's rows cut into that segment mode instead."""
    for at, made_mode, made_kind, texts, made, affected, allowed, worksheet_rows, label_of in seeded.seeded(120, 805):
        if (at, made_kind) == (number, kind):
            if mode == 'leg':
                texts, label_of = by_leg(worksheet_rows, texts)
                made = relabelled(made, label_of, worksheet_rows)
            return texts, made, worksheet_rows, label_of
    raise AssertionError('no such case')


def by_leg(worksheet_rows, texts):
    """The study, each leg's rows its own segment, the impression (the verifier's control: MODE=leg)."""
    out, label_of = [texts[0]], {}
    for leg in ('right', 'left'):
        out.append(' '.join(row['words'] for row in worksheet_rows if row['leg'] == leg))
        for at, row in enumerate(worksheet_rows):
            if row['leg'] == leg:
                label_of[at] = f'S{len(out)}'
    out.append(texts[-1])
    return tuple(out), label_of


def relabelled(made, label_of, worksheet_rows):
    """The writer's rows with each cell citing the segment its words are said in under ``label_of``."""
    made = copy.deepcopy(made)
    taken = []
    for row in made:
        vein = next(each for each in row if each['column'] == 'vein')['text']
        at = next(index for index, said in enumerate(worksheet_rows) if said['cells'][0][1] == vein
                  and all(seeded.said_in(each['text'], said) for each in row) and index not in taken)
        taken.append(at)
        for each in row:
            each['sources'] = [src(label_of[at], each['text'])]
    assert sorted(taken) == list(range(len(worksheet_rows))), taken  # each writer's row its own dictated row
    return made


def unplaced_session(mode=None, drop_row_5_reflux=False):
    texts, made, worksheet_rows, label_of = seeded_case(3, 'reorder 1', mode=mode)
    made = copy.deepcopy(made)
    if drop_row_5_reflux:  # the verifier's second writer error: row 5's 'reflux yes' (60-61) left out
        made[4] = [each for each in made[4] if each['column'] != 'reflux']
    return session(seeded.answer(texts, made, label_of, worksheet_rows), texts)


class AnUnplacedRowIsItsOwnTests(AutomaticRowCheck, SimpleTestCase):
    maxDiff = None
    OWN = "You dictated 'small saphenous vein at the junction four millimeters uh, reflux yes.'."

    def setUp(self):
        self.addCleanup(library._loaded.clear)

    def unplaced(self, evaluation):
        (row,) = [item for item in evaluation.sections['superficial'] if item.row and item.id not in evaluation.windows]
        return row

    def test_rows_r4_8_the_seeded_propertys_own_input_quotes_its_own_words_and_keeps_its_own(self):
        """Seed 805, worksheet 3, 'reorder 1', one segment: the left leg's 'small saphenous vein at the junction' row is
        unplaced. Its part is its own words (130-141), never the right leg's row 5 (52-62): its item quotes them, says
        nothing of them being said with another row, and its Keep prints its own words."""
        evaluation = unplaced_session().evaluation()
        row = self.unplaced(evaluation)
        self.assertEqual(evaluation.loose[row.id], (130, 141))
        (opened,) = [item for item in stretch_items(evaluation) if row.id in item['rows']]
        detail = item_shown(evaluation, opened['id'])['detail']
        self.assertIn(self.OWN, detail)
        self.assertNotIn('six millimeters', detail)
        self.assertNotIn('was said with', detail)
        self.assertIn("Keep the row prints: 'Vein and segment: small saphenous vein at the junction; Diameter: four "
                      "millimeters; Reflux: reflux yes.'", detail)
        copies = sorted(tuple(copy_) for _sentence, _index, copy_, new in evaluation._said_copies(row) if new)
        self.assertEqual(copies, [(130, 131, 132, 133, 134, 135), (136, 137), (139, 140)])

    def test_an_unplaced_rows_part_starts_at_the_copy_of_its_name_its_values_follow(self):
        """The knee row, out of the table's order (unplaced), said its name twice - the first set aside as a repetition:
        its part starts at the copy its values follow, never the earlier copy (the fewest of its values missing, then
        the nearest)."""
        spoken = ('great saphenous vein thigh five millimeters reflux no. small saphenous vein calf four millimeters '
                  'reflux yes. great saphenous vein knee, great saphenous vein knee six millimeters reflux no.')
        table_rows = [{'vein': 'great saphenous vein thigh', 'diameter': 'five millimeters', 'reflux': 'reflux no.'},
                      {'vein': 'great saphenous vein knee', 'diameter': 'six millimeters', 'reflux': 'reflux no.'},
                      {'vein': 'small saphenous vein calf', 'diameter': 'four millimeters', 'reflux': 'reflux yes.'}]
        evaluation = session(*port(spoken, table_rows, set_aside=[
            {'segment': 'S1', 'words': 'great saphenous vein knee,', 'why': 'repetition', 'kept_as': []}])).evaluation()
        knee = rows(evaluation)[1]
        self.assertNotIn(knee.id, evaluation.windows)
        self.assertEqual(evaluation.loose[knee.id][0], 20, 'the copy its values follow (16 is the repetition)')

    def seeded_unplaced(self, seed, number, kind):
        for at, mode, made_kind, texts, made, _affected, _allowed, worksheet_rows, label_of in seeded.seeded(120, seed):
            if (at, made_kind) == (number, kind):
                evaluation = session(seeded.answer(texts, made, label_of, worksheet_rows), texts).evaluation()
                return evaluation, merges.spans(texts, label_of, worksheet_rows)
        raise AssertionError('no such case')

    def test_two_unplaced_rows_said_one_after_the_other_each_quote_only_their_own_words(self):
        """Seed 805, worksheet 19, 'reorder 2', each leg a segment (B6's own attack, lens 3): the knee and calf rows of
        the right leg both unplaced, said one after the other - each one's part ends where the other's begins."""
        evaluation, spans = self.seeded_unplaced(805, 19, 'reorder 2')
        rows_ = rows(evaluation)
        self.assertEqual([row.id for row in rows_ if row.id not in evaluation.windows], [rows_[3].id, rows_[4].id])
        self.assertEqual((evaluation.loose[rows_[4].id], evaluation.loose[rows_[3].id]),
                         ((spans[2][0], spans[2][-1] + 1), (spans[3][0], spans[3][-1] + 1)))

    def test_a_free_copy_of_its_name_another_rows_values_follow_is_never_an_unplaced_rows_part(self):
        """B6's own attack, lens 3, one segment, rows that trade places far apart: the chain's tie put a same-named row
        of the other leg on this unplaced row's own copy, so the only free copy of its name is that other row's words.
        It has no part of its own - its item quotes no one's dictation - rather than quote the other leg's words: seed
        805, worksheet 32 and seed 808, worksheet 0 (the other row's own values follow that copy better than the copy
        the chain gave it), seed 807, worksheet 11 (this row's own values follow the copy the chain gave the other row
        better than the free copy)."""
        for seed, number, place in ((805, 32, 3), (808, 0, 1), (807, 11, 1)):
            with self.subTest(seed=seed, worksheet=number):
                evaluation, _spans = self.seeded_unplaced(seed, number, 'reorder far')
                row = rows(evaluation)[place]
                self.assertNotIn(row.id, evaluation.windows)
                self.assertNotIn(row.id, evaluation.loose)
                (opened,) = [item for item in stretch_items(evaluation) if row.id in item['rows']]
                detail = item_shown(evaluation, opened['id'])['detail']
                self.assertIn("could not be placed in the order of this table's rows.", detail)
                self.assertNotIn("You dictated '", detail, "an unplaced row's own quote (STRETCH_WORDS['loose']): none")

    def test_the_verifiers_control_each_leg_its_own_segment_reads_the_same(self):
        evaluation = unplaced_session(mode='leg').evaluation()
        row = self.unplaced(evaluation)
        self.assertEqual(evaluation.loose[row.id], (130, 141))
        (opened,) = [item for item in stretch_items(evaluation) if row.id in item['rows']]
        self.assertIn(self.OWN, item_shown(evaluation, opened['id'])['detail'])

    def test_a_second_writer_error_leaves_the_other_rows_words_to_its_own_item_through_every_keep(self):
        """The verifier's section 5: row 5's 'reflux yes' (60-61) left out too. Those words are row 5's own item's to ask,
        never the unplaced row's to carry; after his Keep of the unplaced row (its own words) and every other item kept,
        row 5's item still asked them until his own answer."""
        for mode in (None, 'leg'):
            with self.subTest(mode=mode):
                work = unplaced_session(mode=mode, drop_row_5_reflux=True)
                evaluation = work.evaluation()
                row_5 = rows(evaluation)[4]
                self.assertIn(part_of(row_5.id), left_items(evaluation))
                self.assertEqual(left_items(evaluation)[part_of(row_5.id)]['positions'], [60, 61])
                self.assertFalse({60, 61} & set(evaluation.traced))
                row = self.unplaced(evaluation)
                (opened,) = [item for item in stretch_items(evaluation) if row.id in item['rows']]
                keep = next(choice['op'] for choice in item_shown(evaluation, opened['id'])['choices']
                            if choice['op'].get('op') == checks.KEEP_STRETCH and choice['op']['row'] == row.id)
                kept = work.do(keep)
                self.assertEqual(sorted(set(kept.printed) & set(range(130, 141))),
                                 [130, 131, 132, 133, 134, 135, 136, 137, 139, 140])
                self.assertNotIn(60, kept.printed)
                self.assertIn(part_of(row_5.id), left_items(kept), "row 5's own words: its own item asks them")

    def test_an_unplaced_rows_identical_twin_in_the_other_leg_is_never_its_part(self):
        """The left leg's calf row, reordered (unplaced), has an identical twin in the right leg whose Reflux the writer
        also left out: its part is its own words (24-32), never the twin's anchor (8-16) - so the twin's 'reflux yes.'
        stays the twin's own item's to ask, before and after his Keep of the unplaced row (which prints its own words)."""
        spoken = ('right leg. great saphenous vein thigh five millimeters. small saphenous vein calf four millimeters '
                  'reflux yes. left leg. great saphenous vein thigh six millimeters. small saphenous vein calf four '
                  'millimeters reflux yes.')
        table_rows = [{'vein': 'right leg. great saphenous vein thigh', 'diameter': 'five millimeters.'},
                      {'vein': 'small saphenous vein calf', 'diameter': 'four millimeters'},
                      {'vein': 'small saphenous vein calf', 'diameter': 'four millimeters', 'reflux': 'reflux yes.'},
                      {'vein': 'left leg. great saphenous vein thigh', 'diameter': 'six millimeters.'}]
        work = session(*port(spoken, table_rows))
        evaluation = work.evaluation()
        twin, unplaced = rows(evaluation)[1], rows(evaluation)[2]
        self.assertNotIn(unplaced.id, evaluation.windows)
        self.assertEqual(evaluation.loose[unplaced.id], (24, 32))
        self.assertEqual(left_items(evaluation)[part_of(twin.id)]['positions'], [14, 15])
        (opened,) = [item for item in stretch_items(evaluation) if unplaced.id in item['rows']]
        keep = next(choice['op'] for choice in item_shown(evaluation, opened['id'])['choices']
                    if choice['op'].get('op') == checks.KEEP_STRETCH and choice['op']['row'] == unplaced.id)
        kept = work.do(keep)
        self.assertEqual(sorted(set(kept.printed) & set(range(24, 32))), list(range(24, 32)))
        self.assertNotIn(14, kept.printed)
        self.assertEqual(left_items(kept)[part_of(twin.id)]['positions'], [14, 15])

    def test_a_value_of_an_unplaced_row_said_in_another_rows_part_marks_that_row(self):
        """BOTH ROWS MARKED reaches an unplaced row too: its Reflux said only in row 3's part (where row 3 left it out),
        the unplaced row's item says so and row 3 is marked with it - those words never leave row 3 unseen."""
        spoken = ('great saphenous vein junction seven millimeters reflux yes. great saphenous vein thigh five '
                  'millimeters. great saphenous vein knee four millimeters reflux no. small saphenous vein calf three '
                  'millimeters.')
        table_rows = [{'vein': 'great saphenous vein junction', 'diameter': 'seven millimeters', 'reflux': 'reflux yes.'},
                      {'vein': 'great saphenous vein knee', 'diameter': 'four millimeters'},
                      {'vein': 'great saphenous vein thigh', 'diameter': 'five millimeters', 'reflux': 'reflux no.'},
                      {'vein': 'small saphenous vein calf', 'diameter': 'three millimeters'}]
        evaluation = session(*port(spoken, table_rows)).evaluation()
        stored = [item.id for item in evaluation.sections['superficial'] if item.row]
        unplaced = [row for row in stored if row not in evaluation.windows]
        self.assertEqual(len(unplaced), 1)
        groups = [sorted(stored.index(row) + 1 for row in item['rows']) for item in stretch_items(evaluation)]
        holder = next(row for row in stored if row in evaluation.windows
                      and evaluation.windows[row][0] <= 17 < evaluation.windows[row][1])
        self.assertIn(sorted([stored.index(unplaced[0]) + 1, stored.index(holder) + 1]), groups)
        (opened,) = [item for item in stretch_items(evaluation) if unplaced[0] in item['rows']]
        self.assertIn("Its part of your dictation holds 'reflux no.', which the note writer gave to",
                      item_shown(evaluation, opened['id'])['detail'])
        # his Keep of the unplaced row prints those words in it: the row whose part holds them stays marked
        keep = next(choice['op'] for choice in item_shown(evaluation, opened['id'])['choices']
                    if choice['op'].get('op') == checks.KEEP_STRETCH and choice['op']['row'] == unplaced[0])
        after = session(*port(spoken, table_rows)).do(keep)
        self.assertIn(holder, {row for item in stretch_items(after) for row in item['rows']})
        self.assertIn("Its part of your dictation holds 'reflux no.', which prints in Superficial veins, row",
                      item_shown(after, next(item['id'] for item in stretch_items(after) if holder in item['rows']))['detail'])


# --- (C) THE TIE OF A COPY --------------------------------------------------------------------------------------------

def tie_session(texts, superficial, set_aside=()):
    sections = {'study': [[sentence('S1', texts[0])]], 'impression': [[sentence('S3', texts[2])]]}
    return session(duplex_answer(texts, sections, superficial, set_aside=set_aside), texts)


class TheTieOfACopyTests(AutomaticRowCheck, SimpleTestCase):
    maxDiff = None

    def setUp(self):
        self.addCleanup(library._loaded.clear)

    def stretch_rows(self, evaluation):
        stored = [item.id for item in evaluation.sections['superficial'] if item.row]
        return [sorted(stored.index(row) + 1 for row in item['rows']) for item in stretch_items(evaluation)]

    def test_rows_r4_6_a_shift_marks_the_row_that_lost_the_value_not_an_earlier_copy_left_out(self):
        """(a) Row 2's 'four millimeters' given to row 3 (which said none), the same words said, unprinted, in row 1's
        part ('previously four millimeters'): the value is traced to row 2's copy, the nearest row by order - row 2 is
        marked with row 3, row 1 is not."""
        s2 = 'S2'
        texts = ('Venous duplex of both legs for reflux.',
                 'great saphenous vein at the junction six millimeters previously four millimeters reflux yes. '
                 'great saphenous vein in the thigh four millimeters reflux no. '
                 'great saphenous vein at the knee reflux yes. '
                 'great saphenous vein in the calf three millimeters reflux no.',
                 'Reflux as described in the tables.')
        superficial = [
            [cell('vein', s2, 'great saphenous vein at the junction'), cell('diameter', s2, 'six millimeters'),
             cell('reflux', s2, 'reflux yes.')],
            [cell('vein', s2, 'great saphenous vein in the thigh'), cell('reflux', s2, 'reflux no.')],
            [cell('vein', s2, 'great saphenous vein at the knee'), cell('diameter', s2, 'four millimeters'),
             cell('reflux', s2, 'reflux yes.')],
            [cell('vein', s2, 'great saphenous vein in the calf'), cell('diameter', s2, 'three millimeters'),
             cell('reflux', s2, 'reflux no.')]]
        evaluation = tie_session(texts, superficial).evaluation()
        self.assertEqual(self.stretch_rows(evaluation), [[2, 3]])
        detail = item_shown(evaluation, stretch_items(evaluation)[0]['id'])['detail']
        self.assertIn("Diameter 'four millimeters' was said with Superficial veins, row 2.", detail)
        self.assertIn("Its part of your dictation holds 'four millimeters', which the note writer gave to Superficial "
                      'veins, row 3.', detail)

    def test_a_shift_past_a_row_printing_the_same_words_marks_the_row_that_lost_them(self):
        """Row 1's 'four millimeters' given to row 3 (a shift by two), row 2 printing its own 'four millimeters': the words
        the writer left out (row 1's) are the copy taken - a copy the note prints comes after - so row 1, which lost it,
        is marked with row 3, never row 2."""
        s2 = 'S2'
        texts = ('Venous duplex of both legs for reflux.',
                 'great saphenous vein at the junction four millimeters reflux yes. '
                 'great saphenous vein in the thigh four millimeters reflux no. '
                 'great saphenous vein at the knee reflux yes. '
                 'great saphenous vein in the calf three millimeters reflux no.',
                 'Reflux as described in the tables.')
        superficial = [
            [cell('vein', s2, 'great saphenous vein at the junction'), cell('reflux', s2, 'reflux yes.')],
            [cell('vein', s2, 'great saphenous vein in the thigh'), cell('diameter', s2, 'four millimeters'),
             cell('reflux', s2, 'reflux no.')],
            [cell('vein', s2, 'great saphenous vein at the knee'), cell('diameter', s2, 'four millimeters'),
             cell('reflux', s2, 'reflux yes.')],
            [cell('vein', s2, 'great saphenous vein in the calf'), cell('diameter', s2, 'three millimeters'),
             cell('reflux', s2, 'reflux no.')]]
        evaluation = tie_session(texts, superficial).evaluation()
        self.assertEqual(self.stretch_rows(evaluation), [[1, 3]])
        self.assertIn("Diameter 'four millimeters' was said with Superficial veins, row 1.",
                      item_shown(evaluation, stretch_items(evaluation)[0]['id'])['detail'])

    def test_rows_r4_6_a_copy_of_words_a_row_prints_itself_marks_only_the_copying_row(self):
        """(b) Row 2's printed 'reflux no.' copied into row 3, the same words said, unprinted, in row 1's corrected-away
        'reflux no I mean': row 3 copied the nearest row's printed words - only row 3 is marked, and its Keep is not
        offered (the words print already in row 2)."""
        s2 = 'S2'
        texts = ('Venous duplex of both legs for reflux.',
                 'great saphenous vein at the junction six millimeters reflux no I mean reflux yes. '
                 'great saphenous vein in the thigh five millimeters reflux no. '
                 'great saphenous vein at the knee four millimeters reflux yes.',
                 'Reflux as described in the tables.')
        superficial = [
            [cell('vein', s2, 'great saphenous vein at the junction'), cell('diameter', s2, 'six millimeters'),
             cell('reflux', s2, 'reflux yes.')],
            [cell('vein', s2, 'great saphenous vein in the thigh'), cell('diameter', s2, 'five millimeters'),
             cell('reflux', s2, 'reflux no.')],
            [cell('vein', s2, 'great saphenous vein at the knee'), cell('diameter', s2, 'four millimeters'),
             cell('reflux', s2, 'reflux no.')]]
        set_aside = [{'segment': s2, 'words': 'reflux no I mean', 'why': 'self_correction', 'kept_as': []}]
        evaluation = tie_session(texts, superficial, set_aside).evaluation()
        self.assertEqual(self.stretch_rows(evaluation), [[3]])
        item = item_shown(evaluation, stretch_items(evaluation)[0]['id'])
        self.assertIn("Reflux 'reflux no.' was said only where the note already prints it, in Superficial veins, row 2, "
                      'Reflux.', item['detail'])
        self.assertNotIn(checks.KEEP_STRETCH, [choice['op'].get('op') for choice in item['choices']])


# --- (D) A READ NOT MADE IS SAID WHERE HE SIGNS ----------------------------------------------------------------------

TRUE_STARTS = ['Great saphenous vein at the junction', 'Mid thigh', 'no reflux', 'Perforator at the mid calf']
PARAPHRASED = ['Great saphenous vein at the junction', 'the mid thigh', 'no reflux', 'Perforator at the mid calf']


class SecondReadAnswered:
    """Lane T's replay writer, but its SECOND row-start read finds the read's answer stored (the first finds none: not
    sent) - a read that fails once and then succeeds."""

    def __init__(self, real, store):
        self.real, self.store, self.reads = real, store, 0

    def __getattr__(self, name):
        return getattr(self.real, name)

    def send(self, request):
        if request.params.get('system') == linecheck.STARTS_SYSTEM:
            self.reads += 1
            if self.reads == 2:
                self.store()
        return self.real.send(request)


class AReadNotMadeIsSaidWhereHeSignsTests(AutomaticRowCheck, tables.RouteMixin, LineCheckCase):
    """Through lane N's routes and lane W's loop, in the page's own order: the row item answered (Keep the row as
    printed - Sign is offered only with nothing open), then Sign's first step (the check-lines route), the queued check
    run by worker.run_job, the review read again, then the sign route."""
    maxDiff = None

    def kept(self, raw=None):
        dictation = self.table(raw or left_out_answer())
        (item,) = [each for each in self.payload(dictation)['items'] if each['kind'] == LEFT_OUT]
        self.act(dictation, dict(next(choice['op'] for choice in item['choices']
                                      if choice['op']['op'] == checks.KEEP_PRINTED)))
        self.assertEqual(self.payload(dictation)['open_count'], 0)
        return dictation

    def store_read(self, dictation, starts):
        loaded = compose.load(dictation)
        draft = loaded.draft
        read = linecheck.build_starts(f'{draft.template_id}@{draft.template_version}', draft.template_sha256,
                                      loaded.evaluation)
        (Path(settings.NOTE_REPLAY_DIR) / f'{read.sha256}.json').write_text(json.dumps(lc.message({'starts': starts})),
                                                                           encoding='utf-8')

    def said(self, payload):
        return [section['starts_unread'] for section in payload['sections'] if section['shape'] == checks.TABLE]

    def starts_runs(self, dictation):
        return list(dm.DictationRun.objects.filter(dictation=dictation, adapter_version=linecheck.STARTS_VERSION)
                    .order_by('created_at').values_list('state', flat=True))

    def test_acts_r4_2_a_read_never_answered_is_made_once_more_and_said_at_the_sign_box_and_before_sign(self):
        dictation = self.kept()
        self.assertEqual(self.said(self.payload(dictation)), ['', ''], 'no read failed yet: nothing to say')
        self.asked(dictation)
        lc.store_answer(dictation)
        self.assertEqual(lc.run_queued(dictation, store=False), dm.DictationJob.SUCCEEDED)
        self.assertEqual(len(self.starts_runs(dictation)), 2, "Sign's check made the read once more")
        payload = self.payload(dictation)
        self.assertEqual((payload['open_count'], payload['line_check']['state']), (0, 'done'))
        self.assertEqual(self.said(payload), [checks.STARTS_UNREAD_NOTE] * 2)
        self.assertEqual(self.refusal(self.post(dictation, 'sign', {'shown_sha256': payload['shown_sha256']})), None)

    def test_acts_r4_2_an_unreadable_read_likewise(self):
        dictation = self.kept()
        self.asked(dictation)
        lc.store_answer(dictation)
        self.store_read(dictation, PARAPHRASED)
        self.assertEqual(lc.run_queued(dictation, store=False), dm.DictationJob.SUCCEEDED)
        self.assertEqual(len(self.starts_runs(dictation)), 2)
        self.assertEqual(self.said(self.payload(dictation)), [checks.STARTS_UNREAD_NOTE] * 2)

    def test_a_read_that_fails_once_then_succeeds_and_marks_reopens_the_kept_item_before_sign(self):
        dictation = self.kept()
        self.asked(dictation)
        lc.store_answer(dictation)
        real = note_request.writer
        with mock.patch.object(note_request, 'writer',
                               side_effect=lambda: SecondReadAnswered(real(), lambda: self.store_read(dictation,
                                                                                                      TRUE_STARTS))):
            self.assertEqual(lc.run_queued(dictation, store=False), dm.DictationJob.SUCCEEDED)
        self.assertEqual(len(self.starts_runs(dictation)), 2)
        payload = self.payload(dictation)
        (item,) = [each for each in payload['items'] if each['kind'] == LEFT_OUT]
        self.assertIn(checks.LEFT_OUT_WORDS['start'], item['detail'])
        self.assertEqual(self.said(payload), ['', ''])
        self.assertEqual(self.refusal(self.post(dictation, 'sign', {'shown_sha256': payload['shown_sha256']})), 'open')

    def test_r4_reads_3_a_check_that_could_not_be_read_says_no_read_was_made(self):
        dictation = self.table(left_out_answer())
        self.asked(dictation)
        request, _lines, _rows, _context = lc.request_now(dictation)
        (Path(settings.NOTE_REPLAY_DIR) / f'{request.sha256}.json').write_text(json.dumps(lc.message('not json')),
                                                                              encoding='utf-8')
        lc.run_queued(dictation, store=False)
        payload = self.payload(dictation)
        (item,) = [each for each in payload['items'] if each['kind'] == LEFT_OUT]
        self.assertIn(checks.LEFT_OUT_WORDS['starts_unread'], item['detail'])
        self.assertEqual(self.said(payload), [checks.STARTS_UNREAD_NOTE] * 2)

    def test_a_read_made_and_a_note_without_a_row_item_say_nothing(self):
        dictation = self.kept()
        self.asked(dictation)
        lc.store_answer(dictation)
        self.store_read(dictation, ['Great saphenous vein at the junction', 'Mid thigh', 'Perforator at the mid calf'])
        self.assertEqual(lc.run_queued(dictation, store=False), dm.DictationJob.SUCCEEDED)
        self.assertEqual(self.starts_runs(dictation), [dm.DictationRun.SUCCEEDED])
        self.assertEqual(self.said(self.payload(dictation)), ['', ''])
        plain = self.table()
        self.asked(plain)
        lc.store_answer(plain)
        lc.run_queued(plain, store=False)
        self.assertEqual(self.said(self.payload(plain)), ['', ''])


# --- (E) DELETE THE ROW SAYS WHAT IT LEAVES OUT ----------------------------------------------------------------------

BAKER_TEXTS = (
    'Venous duplex of the right leg for reflux.',
    'Great saphenous vein at the junction six millimeters with reflux.',
    'Mid thigh five millimeters no reflux. There is a Baker cyst in the popliteal fossa.',
    'Reflux in the great saphenous vein.',
)


def baker_raw():
    """ROWS-R4-1's input A: row 2's part holds another section's finding the writer placed nowhere."""
    fact = tables.fact
    return tables.table_answer(
        sections=[{'section': 'study', 'items': [{'sentences': [tables.sentence('S1')]}]},
                  {'section': 'impression', 'items': [{'sentences': [tables.sentence('S4')]}]}],
        facts=[fact(key, 'not_dictated') for key in ('legs', 'extent', 'reflux_position', 'reflux_times', 'diameters',
                                                     'clot_notified')],
        set_aside=[],
        tables={'superficial': {'rows': [
            {'cells': [cell('vein', 'S2', 'Great saphenous vein at the junction'),
                       cell('diameter', 'S2', 'six millimeters'), cell('reflux', 'S2', 'with reflux.')]},
            {'cells': [cell('vein', 'S3', 'Mid thigh'), cell('diameter', 'S3', 'five millimeters'),
                       cell('reflux', 'S3', 'no reflux.')]}]},
            'perforators': {'rows': []}})


DROPPED_TEXTS = ('Venous duplex of both legs for reflux.',
                 'great saphenous vein at the junction six millimeters reflux yes. great saphenous vein in the thigh five '
                 'millimeters reflux no. great saphenous vein at the knee four millimeters reflux yes.',
                 'Reflux as described in the tables.')


def dropped_last_row():
    """ROWS-R4-1's input B: the knee row dropped by the writer - its words are row 2's part's."""
    s2 = 'S2'
    superficial = [[cell('vein', s2, 'great saphenous vein at the junction'), cell('diameter', s2, 'six millimeters'),
                    cell('reflux', s2, 'reflux yes.')],
                   [cell('vein', s2, 'great saphenous vein in the thigh'), cell('diameter', s2, 'five millimeters'),
                    cell('reflux', s2, 'reflux no.')]]
    return tie_session(DROPPED_TEXTS, superficial)


class DeleteTheRowSaysWhatItLeavesOutTests(AutomaticRowCheck, SimpleTestCase):
    maxDiff = None

    def setUp(self):
        self.addCleanup(library._loaded.clear)

    def test_rows_r4_1_input_b_the_row_lines_delete_is_held_while_its_item_asks_and_the_items_own_names_the_words(self):
        work = dropped_last_row()
        evaluation = work.evaluation()
        row_2 = rows(evaluation)[1]
        part = part_of(row_2.id)
        knee = 'great saphenous vein at the knee four millimeters reflux yes.'
        self.assertEqual(work.refused({'op': 'delete_item', 'item': row_2.id}), 'held', "the row line's Delete the row")
        item = item_shown(evaluation, part)
        says = ("Delete the row takes 'Vein and segment: great saphenous vein in the thigh; Diameter: five millimeters; "
                f"Reflux: reflux no.' out of the note and leaves out every word of its part: '{knee}'.")
        self.assertIn(says, item['detail'])
        self.assertEqual(left_items(evaluation)[part]['delete_says'], says)
        delete = next(choice['op'] for choice in item['choices'] if choice['label'] == 'Delete the row')
        self.assertEqual(delete, {'op': 'delete_item', 'item': row_2.id, 'part': part})
        deleted = work.do(delete)
        self.assertNotIn(row_2.id, [row.id for row in rows(deleted)])
        self.assertEqual(left_items(deleted), {})
        # when the item is answered (kept as printed), nothing is asked: the row line's Delete the row is his again
        again = dropped_last_row()
        kept = again.do(keep_op(again.evaluation(), part))
        self.assertNotIn(part, left_items(kept))
        self.assertNotIn(row_2.id, [row.id for row in rows(again.do({'op': 'delete_item', 'item': row_2.id}))])

    def test_rows_r4_1_input_c_a_marked_items_delete_the_row_is_held_too(self):
        """Input C: row 2 also given row 1's 'six millimeters' (a marked item); that item's Delete the row of row 2 is
        refused while row 2's row item asks the Baker cyst words - its own item's Delete says them."""
        raw = baker_raw()
        raw['tables']['superficial']['rows'][1]['cells'][1] = cell('diameter', 'S2', 'six millimeters')
        work = tables.TableSession(raw, BAKER_TEXTS)
        evaluation = work.evaluation()
        row_2 = rows(evaluation)[1]
        delete = next(choice['op'] for choice in item_shown(evaluation, stretch_items(evaluation)[0]['id'])['choices']
                      if choice['op'] == {'op': 'delete_item', 'item': row_2.id})
        self.assertEqual(work.refused(delete), 'held')
        self.assertIn("'There is a Baker cyst in the popliteal fossa.'",
                      left_items(evaluation)[part_of(row_2.id)]['delete_says'])

    def test_a_carried_word_is_named_by_the_items_delete_too(self):
        """ACTS-R4-1's input: row 1's item asks 'uh' and carries 'with reflux of two seconds.' - its Delete names both."""
        evaluation = tables.TableSession(*acts_r4_1()).evaluation()
        part = part_of(rows(evaluation)[0].id)
        self.assertEqual(left_items(evaluation)[part]['delete_says'], (
            "Delete the row takes 'Vein and segment: Great saphenous vein at the junction; Diameter: six millimeters' "
            "out of the note and leaves out every word of its part: 'uh', 'with reflux of two seconds.'."))


class DeleteTheRowThroughTheRoutesTests(AutomaticRowCheck, tables.RouteMixin, LineCheckCase):
    """ROWS-R4-1's input A through lane N's note route: the row line's Delete the row is refused 409 'held', pointing to the
    row item; the item's own Delete names the finding, and decides it only when he presses it."""
    maxDiff = None

    def test_rows_r4_1_input_a_the_row_lines_delete_is_refused_and_the_items_own_names_the_finding(self):
        dictation, _draft = tables.review_dictation(self.membership, baker_raw(), BAKER_TEXTS, template=self.template,
                                                    others=[ns.COLONOSCOPY['id'], ns.EGD['id']])
        payload = self.payload(dictation)
        row_2 = next(line['item'] for line in payload['lines'] if line['kind'] == 'row' and 'Mid thigh' in line['text'])
        response = self.post(dictation, 'note', {'draft': payload['draft'], 'revision': payload['revision'],
                                                 'op': {'op': 'delete_item', 'item': row_2}})
        self.assertEqual((response.status_code, self.refusal(response)), (409, 'held'))
        self.assertEqual(response.json()['error'], checks.REFUSALS['held_row'])
        self.assertEqual(self.payload(dictation)['revision'], payload['revision'], 'nothing appended')
        (item,) = [each for each in payload['items'] if each['kind'] == LEFT_OUT and each['id'] == part_of(row_2)]
        self.assertIn("'There is a Baker cyst in the popliteal fossa.'", item['detail'])
        delete = next(choice['op'] for choice in item['choices'] if choice['label'] == 'Delete the row')
        self.act(dictation, delete)
        self.assertNotIn(row_2, [line['item'] for line in self.payload(dictation)['lines'] if line['kind'] == 'row'])


# --- (F) the LOWs -----------------------------------------------------------------------------------------------------

class TheLowsTests(AutomaticRowCheck, SimpleTestCase):
    maxDiff = None

    def setUp(self):
        self.addCleanup(library._loaded.clear)

    def test_rows_r4_9_acts_r4_3_keep_the_table_as_printed_holds_the_table_as_it_prints(self):
        """The table's first row dropped: its words are the item before the table's first row. Keep the table as printed
        holds that table as it prints - Add a row, then the Keep, then the Delete of his added row: asked again; an
        Edit of a row of the table: asked again."""
        work = session(*port(BASE, base()[1:]))
        evaluation = work.evaluation()
        part = f'{LEFT_OUT}:before:superficial'
        keep = keep_op(evaluation, part)
        self.assertEqual(keep['text'], '\n'.join(
            line['text'] for line in evaluation.review()['lines'] if line['kind'] == 'row' and line['section'] == 'superficial'))
        added = work.do({'op': 'add_row', 'section': 'superficial', 'cells': [
            {'column': 'vein', 'text': 'great saphenous vein junction'}, {'column': 'diameter', 'text': 'seven millimeters'}]})
        kept = work.do(keep_op(added, part))
        self.assertNotIn(part, left_items(kept))
        typed = [item for item in kept.sections['superficial'] if item.row and item.origin == 'typed'][0]
        self.assertIn(part, left_items(work.do({'op': 'delete_item', 'item': typed.id})), 'the table reads otherwise')
        again = session(*port(BASE, base()[1:]))
        kept = again.do(keep_op(again.evaluation(), part))
        edited = again.do({'op': 'edit', 'sentence': cell_of(kept, 1, 'diameter').id, 'text': 'nine millimeters'})
        self.assertIn(part, left_items(edited))

    def test_acts_r4_5_an_entry_in_two_rows_parts_is_answered_by_both_items(self):
        """ACTS-R4-5's input: the writer's set-aside 'no. great saphenous vein knee four' runs across row 2's part and row
        3's: its left-out words 'no.' and 'four' are each row's item's. The entry names its row item and is drawn
        answered only once both items are kept."""
        table_rows = base()
        table_rows[1]['reflux'] = 'reflux'
        del table_rows[2]['diameter']
        work = session(*port(BASE, table_rows, set_aside=[{'segment': 'S1', 'words': 'no. great saphenous vein knee four',
                                                           'why': 'repetition', 'kept_as': []}]))
        evaluation = work.evaluation()
        row_2, row_3 = rows(evaluation)[1], rows(evaluation)[2]
        entry = entries_of(evaluation)[(17, 23)]
        self.assertEqual((entry['within'], entry['decided'], entry['choices']), (part_of(row_2.id), False, []))
        once = work.do(keep_op(evaluation, part_of(row_2.id)))
        self.assertFalse(entries_of(once)[(17, 23)]['decided'], "row 3's item still asks 'four'")
        both = work.do(keep_op(once, part_of(row_3.id)))
        self.assertTrue(entries_of(both)[(17, 23)]['decided'])
        self.assertEqual(unanswerable(both), [])


__all__ = ['merges']
