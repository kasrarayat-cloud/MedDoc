"""The lead's D796 on the tables' second repair's open items (lane B's table sections; made-up words only; no provider
call: every check answer is built here and read by the check's own reader).

- D796 (1), "Add a row": a table offers adding a row at its END whose cells are his own typed words (lane N's add_row,
  {op: add_row, section, cells: [{column, text}, ...]}): printed as his Type it's words are, checked by the check over
  each row (BP-10) like any row, and never moving a dictated word - so the value of a row the writer never made can be
  put in its own row: the listed words left out, the row added typed. A note without a table has no table to add to.
- D796 (2), D792's join rule RELAXED in one point: a SET-ASIDE word between a cell's words no longer breaks the cell's
  run - each set-aside word is already its own must-act entry until he decides it - so a filler inside a value, or
  between BP-7's leg opener and its row's first words, costs no second item. A word another sentence claims or claimed,
  or that an edit of another sentence (or a Keep this one) took out, still breaks it, as does a word no sentence and no
  set-aside entry claims (on the list as unplaced): MERGE-1's shapes stay held (tests/test_dictation_tables_repair2.py
  TheCellsJoinIsOneRunTests, unchanged). Positions only; nothing here reads what a word means. Every note without a
  table is byte-identical to ec1128d95's (the pins: COMPOSITION_PINS, STORED_PINS, SCHEMA_PINS, REQUEST_PINS,
  CHECK_REQUEST_PINS, ONCE_PINS, the render goldens).

Each test names the bad shape it fails on; written to fail first on the merge of the tables' repairs into B2.
"""
import json

from django.test import SimpleTestCase

from dictation import library
from dictation.note import checks
from tests import dictation_note_support as ns
from tests import dictation_table_support as tables
from tests.test_dictation_checks import answered
from tests.test_dictation_line_check_principles import rows_checked
from tests.test_dictation_tables_repair2 import (ONE, ONE_PERFORATOR, ONE_ROW_1, ONE_SECTIONS, aside, cells_of,
                                                 duplex_answer, joined, multi, row_lines, rows, sentence, session,
                                                 unanswerable)

cell = tables.cell

# --- D796 (2): a set-aside word between a cell's words no longer breaks its run --------------------------------------

# Row 2's diameter said around a filler the writer set aside: S4 [30-38], "uh," 34
FILLER_S4 = 'Below knee four point, uh, two millimeters no reflux.'
FILLER_TEXTS = ONE[:3] + (FILLER_S4,) + ONE[4:]
ROW_2_VEIN, ROW_2_REFLUX = cell('vein', 'S4', 'Below knee'), cell('reflux', 'S4', 'no reflux.')
# The leg opener said before row 1's first words, a filler between: S3 [17-32], "Uh," 19
LEG_S3 = 'Left leg. Uh, great saphenous vein at the junction seven millimeters with reflux of three seconds.'
LEG_TEXTS = ONE[:2] + (LEG_S3,) + ONE[3:]


def filler_forms():
    """Row 2's diameter as the writer can give it: one cell of two sources, or two cells of the column."""
    return {'one cell': [ROW_2_VEIN, multi('diameter', ('S4', 'four point,'), ('S4', 'two millimeters')), ROW_2_REFLUX],
            'two cells': [ROW_2_VEIN, cell('diameter', 'S4', 'four point,'), cell('diameter', 'S4', 'two millimeters'),
                          ROW_2_REFLUX]}


def open_ids(evaluation):
    return {item['id'] for item in evaluation.open}


class ASetAsideWordNoLongerBreaksACellsRunTests(SimpleTestCase):
    maxDiff = None

    def setUp(self):
        self.addCleanup(library._loaded.clear)

    def test_a_filler_inside_a_value_is_its_own_entry_and_the_cell_is_not_joined(self):
        """D796 (2): "four point, uh, two millimeters" with "uh," set aside: the diameter prints "four point, two
        millimeters" and is NOT joined - the filler is its own must-act entry (Put it back into the cell, or Leave it
        out), and once he decides it nothing is asked of the cell. On the merge (D792's rule) the cell was joined: a
        second item for the same filler."""
        for form, cells in filler_forms().items():
            with self.subTest(form):
                raw = duplex_answer(FILLER_TEXTS, ONE_SECTIONS, [ONE_ROW_1, cells], [ONE_PERFORATOR],
                                    set_aside=[aside('S4', 'uh,')])
                work = session(raw, FILLER_TEXTS)
                evaluation = work.evaluation()
                diameter = cells_of(evaluation, 2, 'diameter')[0]
                self.assertEqual(evaluation.sentence_text(diameter), 'four point, two millimeters')
                self.assertFalse(joined(evaluation, diameter.id), 'a set-aside word between its words')
                self.assertIn('entry:34:35', open_ids(evaluation), 'the filler: its own must-act entry')
                self.assertEqual(unanswerable(evaluation), [])
                left = work.do({'op': 'decide', 'start': 34, 'end': 35, 'choice': 'leave_out'})
                self.assertFalse(joined(left, diameter.id))
                self.assertNotIn(diameter.id, {item.get('sentence') for item in left.open})
                self.assertEqual(row_lines(left)[1],
                                 'Vein and segment: Below knee; Diameter: four point, two millimeters; Reflux: no reflux.')
                back = session(raw, FILLER_TEXTS)
                back.do({'op': 'decide', 'start': 34, 'end': 35, 'choice': 'put_back', 'sentence': diameter.id})
                put = back.evaluation()
                self.assertEqual(put.sentence_text(cells_of(put, 2, 'diameter')[0]), 'four point, uh, two millimeters')
                self.assertFalse(joined(put, diameter.id))

    def test_a_filler_between_the_leg_opener_and_its_rows_first_words_is_its_own_entry(self):
        """D796 (2), BP-7's leg opener: "Left leg. Uh, great saphenous vein at the junction" given as row 1's Vein with
        "Uh," set aside - the cell prints "Left leg. great saphenous vein at the junction", not joined; "Uh," is its own
        entry. On the merge the Vein cell was joined."""
        row_1 = [multi('vein', ('S3', 'Left leg.'), ('S3', 'great saphenous vein at the junction')),
                 cell('diameter', 'S3', 'seven millimeters'), cell('reflux', 'S3', 'with reflux of three seconds.')]
        raw = duplex_answer(LEG_TEXTS, ONE_SECTIONS, [row_1, [ROW_2_VEIN, cell('diameter', 'S4', 'four point two millimeters'),
                                                              ROW_2_REFLUX]], [ONE_PERFORATOR],
                            set_aside=[aside('S3', 'Uh,')])
        work = session(raw, LEG_TEXTS)
        evaluation = work.evaluation()
        vein = cells_of(evaluation, 1, 'vein')[0]
        self.assertEqual(evaluation.sentence_text(vein), 'Left leg. great saphenous vein at the junction')
        self.assertFalse(joined(evaluation, vein.id))
        self.assertIn('entry:19:20', open_ids(evaluation))
        left = work.do({'op': 'decide', 'start': 19, 'end': 20, 'choice': 'leave_out'})
        self.assertFalse(joined(left, vein.id))
        self.assertNotIn(vein.id, {item.get('sentence') for item in left.open})

    def test_a_set_aside_word_the_cell_itself_printed_and_he_left_out_does_not_break_it(self):
        """The writer gave the whole value as the cell and ALSO set its filler aside (a word "used and set aside"): his
        Leave it out takes "uh," out of the cell, and the cell prints "four point, two millimeters", not joined - the
        word was set aside, and no other sentence ever claimed it. On the merge his Leave it out made the cell joined."""
        cells = [ROW_2_VEIN, cell('diameter', 'S4', 'four point, uh, two millimeters'), ROW_2_REFLUX]
        raw = duplex_answer(FILLER_TEXTS, ONE_SECTIONS, [ONE_ROW_1, cells], [ONE_PERFORATOR],
                            set_aside=[aside('S4', 'uh,')])
        work = session(raw, FILLER_TEXTS)
        evaluation = work.evaluation()
        diameter = cells_of(evaluation, 2, 'diameter')[0]
        self.assertEqual(evaluation.sentence_text(diameter), 'four point, uh, two millimeters')
        self.assertIn('entry:34:35', open_ids(evaluation), 'used and set aside: his to decide')
        left = work.do({'op': 'decide', 'start': 34, 'end': 35, 'choice': 'leave_out'})
        self.assertEqual(left.sentence_text(cells_of(left, 2, 'diameter')[0]), 'four point, two millimeters')
        self.assertFalse(joined(left, diameter.id))

    def test_a_set_aside_word_another_sentence_claimed_still_breaks_the_run_after_any_act(self):
        """D796 (2)'s bound: a set-aside word that ANOTHER sentence claims (here the table section's own sentence prints
        "uh,") breaks the diameter's run while it prints there - and still after his Leave it out takes it out of that
        sentence: another sentence claimed it, so no act on another sentence releases the join (MERGE-1's rule)."""
        sections = dict(ONE_SECTIONS, superficial=[[sentence('S4', 'uh,')]])
        for form, cells in filler_forms().items():
            with self.subTest(form):
                raw = duplex_answer(FILLER_TEXTS, sections, [ONE_ROW_1, cells], [ONE_PERFORATOR],
                                    set_aside=[aside('S4', 'uh,')])
                work = session(raw, FILLER_TEXTS)
                evaluation = work.evaluation()
                diameter = cells_of(evaluation, 2, 'diameter')[0]
                self.assertTrue(joined(evaluation, diameter.id), 'another sentence prints the word between')
                left = work.do({'op': 'decide', 'start': 34, 'end': 35, 'choice': 'leave_out'})
                self.assertTrue(joined(left, diameter.id), 'another sentence claimed it: still joined')
                answered(work)
                self.assertTrue(joined(work.evaluation(), diameter.id))
                self.assertFalse(rows_checked(work).can_sign())

    def test_a_set_aside_word_put_back_into_another_sentence_breaks_the_run(self):
        """D796 (2)'s bound, the word printed NOW by another sentence: row 2's "four point," is used twice (the table
        section's own sentence prints it too), so Put it back of the filler offers that sentence beside the cell - put
        back there, "uh," prints in another sentence and the diameter is joined."""
        sections = dict(ONE_SECTIONS, superficial=[[sentence('S4', 'four point,')]])
        cells = filler_forms()['one cell']
        raw = duplex_answer(FILLER_TEXTS, sections, [ONE_ROW_1, cells], [ONE_PERFORATOR], set_aside=[aside('S4', 'uh,')])
        work = session(raw, FILLER_TEXTS)
        evaluation = work.evaluation()
        diameter = cells_of(evaluation, 2, 'diameter')[0]
        said = next(item for item in evaluation.sections['superficial'] if not item.row).sentences[0]
        self.assertFalse(joined(evaluation, diameter.id), 'the filler alone between its words')
        # the entry's offers: both sentences printing the word just before it
        self.assertEqual(sorted(evaluation.entry_by_key[(34, 35)].offers), sorted([diameter.id, said.id]))
        put = work.do({'op': 'decide', 'start': 34, 'end': 35, 'choice': 'put_back', 'sentence': said.id})
        self.assertEqual(put.printed.get(34), [said.id])
        self.assertTrue(joined(put, diameter.id), 'the word between now prints in another sentence')
        # and once his Edit of that sentence takes it out of print, an edit of another sentence removed it: still joined
        edited = work.do({'op': 'edit', 'sentence': said.id, 'text': 'Typed words.'})
        self.assertNotIn(34, edited.printed)
        self.assertTrue(joined(edited, diameter.id), 'an edit of another sentence took the word between out')

    def test_a_set_aside_word_another_cell_prints_and_his_edit_takes_out_still_breaks_the_run(self):
        """D796 (2)'s bound: the filler set aside and ALSO given to row 2's Reflux cell (it prints there): he keeps it
        where it prints, then edits that cell - the word leaves print by an edit of another sentence, which the writer's
        cell claimed: the diameter stays joined throughout."""
        cells = [ROW_2_VEIN, multi('diameter', ('S4', 'four point,'), ('S4', 'two millimeters')),
                 multi('reflux', ('S4', 'uh,'), ('S4', 'no reflux.'))]
        raw = duplex_answer(FILLER_TEXTS, ONE_SECTIONS, [ONE_ROW_1, cells], [ONE_PERFORATOR],
                            set_aside=[aside('S4', 'uh,')])
        work = session(raw, FILLER_TEXTS)
        evaluation = work.evaluation()
        diameter, reflux = cells_of(evaluation, 2, 'diameter')[0], cells_of(evaluation, 2, 'reflux')[0]
        self.assertTrue(joined(evaluation, diameter.id))
        kept = work.do({'op': 'decide', 'start': 34, 'end': 35, 'choice': 'put_back'})
        self.assertTrue(joined(kept, diameter.id))
        edited = work.do({'op': 'edit', 'sentence': reflux.id, 'text': 'no reflux.'})
        self.assertNotIn(34, edited.printed)
        self.assertTrue(joined(edited, diameter.id), 'an edit of another sentence took the word between out')

    def test_an_unplaced_word_between_a_cells_words_still_breaks_its_run(self):
        """D796 relaxes the SET-ASIDE word only: a word between a cell's words that no sentence and no set-aside entry
        claims (on the list as unplaced) still breaks the run, decided or not (MERGE-1's pure path's rule)."""
        cells = filler_forms()['one cell']
        raw = duplex_answer(FILLER_TEXTS, ONE_SECTIONS, [ONE_ROW_1, cells], [ONE_PERFORATOR])
        work = session(raw, FILLER_TEXTS)
        diameter = cells_of(work.evaluation(), 2, 'diameter')[0]
        self.assertTrue(joined(work.evaluation(), diameter.id))
        self.assertTrue(joined(work.do({'op': 'decide', 'start': 34, 'end': 35, 'choice': 'leave_out'}), diameter.id))

    def test_a_sentence_that_is_no_cell_keeps_4_2s_n15_byte_for_byte(self):
        """Notes without a table: a sentence's N15 is release 4.2's, untouched by D796 - a sentence spliced across a
        set-aside word prints its words skipping the set-aside one and is not joined, as it never was; across another
        sentence's word it is joined."""
        texts = ['Polyp of four, uh, five millimeters in the sigmoid colon.']
        findings = [[ns.sentence(ns.src('S1', 'Polyp of four,'), ns.src('S1', 'five millimeters in the sigmoid colon.'))]]
        skipped = ns.Session(ns.answer({'findings': findings}, set_aside=[ns.aside('S1', 'uh,')]), texts).evaluation()
        said = skipped.sections['findings'][0].sentences[0]
        self.assertNotIn(f'n15:{said.id}', open_ids(skipped))
