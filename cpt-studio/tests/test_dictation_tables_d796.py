"""The lead's D796 on the tables' second repair's open items (lane B's table sections; made-up words only; no provider
call: every check answer is built here and read by the check's own reader).

- D796 (1), "Add a row": a table offers adding a row at its END whose cells are his own typed words (lane N's add_row,
  {op: add_row, section, cells: [{column, text}, ...]}): printed as his Type it's words are, checked by the check over
  each row (BP-10) like any row, and never moving a dictated word - so the value of a row the writer never made can be
  put in its own row: the listed words left out, the row added typed. A note without a table has no table to add to.
- D796 (2), D792's join rule RELAXED in one point: a SET-ASIDE word between a cell's words no longer breaks the cell's
  run - each set-aside word is already its own must-act entry until he decides it - so a filler inside a value, or
  between BP-7's leg opener and its row's first words, costs no second item. A word another sentence claims or claimed,
  or that an edit of another sentence took out, still breaks it, as does a word no sentence and no
  set-aside entry claims (on the list as unplaced): MERGE-1's shapes stay held (tests/test_dictation_tables_repair2.py
  TheCellsJoinIsOneRunTests, unchanged). Positions only; nothing here reads what a word means. Every note without a
  table is byte-identical to ec1128d95's (the pins: COMPOSITION_PINS, STORED_PINS, SCHEMA_PINS, REQUEST_PINS,
  CHECK_REQUEST_PINS, ONCE_PINS, the render goldens).

Each test names the bad shape it fails on; written to fail first on the merge of the tables' repairs into B2.

Since the lead's D811 (2) (lane B's B5) a word left out inside a row's part - a filler, a row the writer left out, a
cell's value said after a cut - is its row item's (or, before a table's first row, that part's item's): one item, not a
one-by-one entry. So here a filler "costs no second item" still, and is answered with its row item's Keep the row as
printed; Put it back of such a word is no longer offered (his Edit of the cell types it). D796 (2)'s join rule is
unchanged.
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
from tests.dictation_table_support import AutomaticRowCheck  # D833 (B): (A) is tested with its gate on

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


def keep_printed(work, row_number=None):
    """D811 (2): his Keep the row as printed of the row item of the row at ``row_number`` (1-based, as stored) - or, with
    None, of the first row item there is - on the note as it stands: the state after."""
    evaluation = work.evaluation()
    wanted = rows(evaluation)[row_number - 1].id if row_number else None
    item = next(item for item in evaluation.open if item['kind'] == checks.LEFT_OUT
                and (wanted is None or item['row'] == wanted))
    return work.do({'op': checks.KEEP_PRINTED, 'part': item['part'], 'text': item['text']})


def left_out_parts(evaluation):
    return {item['id']: item['positions'] for item in evaluation.open if item['kind'] == checks.LEFT_OUT}


def broken_rows(evaluation):
    """The rows the lead's D805 breaks (the anchored row rule's items), by their ids."""
    return {row for item in evaluation.open if item['kind'] == checks.STRETCH for row in item['rows']}


class ASetAsideWordNoLongerBreaksACellsRunTests(AutomaticRowCheck, SimpleTestCase):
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
                # D811 (2): the filler is row 2's item's - one item, no one-by-one answer
                self.assertEqual(left_out_parts(evaluation), {f'left_out:{rows(evaluation)[1].id}': [34]})
                self.assertNotIn('entry:34:35', open_ids(evaluation))
                self.assertEqual(unanswerable(evaluation), [])
                left = keep_printed(work, 2)
                self.assertFalse(joined(left, diameter.id))
                self.assertNotIn(diameter.id, {item.get('sentence') for item in left.open})
                self.assertEqual(row_lines(left)[1],
                                 'Vein and segment: Below knee; Diameter: four point, two millimeters; Reflux: no reflux.')
                back = session(raw, FILLER_TEXTS)
                self.assertEqual(back.refused({'op': 'decide', 'start': 34, 'end': 35, 'choice': 'put_back',
                                               'sentence': diameter.id}), 'choice', 'no one-by-one answer')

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
        self.assertEqual(left_out_parts(evaluation), {f'left_out:{rows(evaluation)[0].id}': [19]})  # D811 (2)
        left = keep_printed(work, 1)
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

    def test_a_set_aside_word_another_sentence_claimed_still_breaks_the_row_after_any_act(self):
        """D796 (2)'s bound: a set-aside word that ANOTHER sentence claims (here the table section's own sentence prints
        "uh,") once broke the diameter's run. Moved to the lead's D805 (B4): a word a sentence prints cuts the row's
        window, so the diameter claims only "four point," - its "two millimeters", and the Reflux, said after that word,
        claim nothing - and row 2 BREAKS, and stays broken after his Leave it out takes "uh," out of that sentence and
        after everything else is answered: no act on another sentence releases it (MERGE-1's rule)."""
        sections = dict(ONE_SECTIONS, superficial=[[sentence('S4', 'uh,')]])
        for form, cells in filler_forms().items():
            with self.subTest(form):
                raw = duplex_answer(FILLER_TEXTS, sections, [ONE_ROW_1, cells], [ONE_PERFORATOR],
                                    set_aside=[aside('S4', 'uh,')])
                work = session(raw, FILLER_TEXTS)
                evaluation = work.evaluation()
                row_2 = rows(evaluation)[1].id
                diameter = cells_of(evaluation, 2, 'diameter')[0]
                self.assertEqual(evaluation.sentence_text(diameter), 'four point,')
                self.assertFalse(joined(evaluation, diameter.id))
                self.assertIn(row_2, broken_rows(evaluation), 'another sentence prints the word after its first words')
                left = work.do({'op': 'decide', 'start': 34, 'end': 35, 'choice': 'leave_out'})
                self.assertIn(row_2, broken_rows(left), 'still broken')
                answered(work)
                self.assertIn(row_2, broken_rows(work.evaluation()))
                self.assertFalse(rows_checked(work).can_sign())

    def test_a_cell_never_takes_a_word_another_sentence_prints_and_its_row_breaks(self):
        """D796 (2)'s bound once held a cell sharing "four point," with the table section's own sentence (used twice),
        joined after "uh," was put back into that sentence. Moved to the lead's D805 (B4): a cell never takes a word a
        sentence prints, so row 2's diameter claims nothing - "four point," prints in the section's sentence only, and
        "two millimeters", said after it, lies outside the row's window - and row 2 breaks; Keep the row is not offered
        (its words print in the section), and no act on the filler or that sentence releases the row."""
        sections = dict(ONE_SECTIONS, superficial=[[sentence('S4', 'four point,')]])
        cells = filler_forms()['one cell']
        raw = duplex_answer(FILLER_TEXTS, sections, [ONE_ROW_1, cells], [ONE_PERFORATOR], set_aside=[aside('S4', 'uh,')])
        work = session(raw, FILLER_TEXTS)
        evaluation = work.evaluation()
        row_2 = rows(evaluation)[1].id
        diameter = cells_of(evaluation, 2, 'diameter')[0]
        said = next(item for item in evaluation.sections['superficial'] if not item.row).sentences[0]
        self.assertEqual((evaluation.sentence_text(diameter), evaluation.sentence_text(said)), ('', 'Four point,.'))
        self.assertNotIn('used_twice', {item['kind'] for item in evaluation.open})
        self.assertIn(row_2, broken_rows(evaluation))
        item = next(item for item in evaluation.review()['items'] if item['kind'] == checks.STRETCH)
        self.assertNotIn(checks.KEEP_STRETCH, [choice['op']['op'] for choice in item['choices']])
        self.assertIn("Diameter 'four point,' was said only where the note already prints it, in Superficial veins.",
                      item['detail'])
        # D811 (2): the words after the sentence's are the perforator table's words before its first row - the filler
        # one item there (row 2's values, said after it, its broken row's item's); kept out, the row is still broken
        self.assertEqual(left_out_parts(evaluation), {'left_out:before:perforators': [34]})
        kept = keep_printed(work)
        self.assertIn(row_2, broken_rows(kept))
        edited = work.do({'op': 'edit', 'sentence': said.id, 'text': 'Typed words.'})
        self.assertNotIn(34, edited.printed)
        self.assertIn(row_2, broken_rows(edited), 'an edit of another sentence released nothing')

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
        self.assertTrue(joined(keep_printed(work, 2), diameter.id), 'its row item answered: still joined')

    def test_a_sentence_that_is_no_cell_keeps_4_2s_n15_byte_for_byte(self):
        """Notes without a table: a sentence's N15 is release 4.2's, untouched by D796 - a sentence spliced across a
        set-aside word prints its words skipping the set-aside one and is not joined, as it never was; across another
        sentence's word it is joined."""
        texts = ['Polyp of four, uh, five millimeters in the sigmoid colon.']
        findings = [[ns.sentence(ns.src('S1', 'Polyp of four,'), ns.src('S1', 'five millimeters in the sigmoid colon.'))]]
        skipped = ns.Session(ns.answer({'findings': findings}, set_aside=[ns.aside('S1', 'uh,')]), texts).evaluation()
        said = skipped.sections['findings'][0].sentences[0]
        self.assertNotIn(f'n15:{said.id}', open_ids(skipped))


# --- D796 (1): Add a row - a table's row of his own typed words, at its end ------------------------------------------

def add_row(section, **cells):
    return {'op': 'add_row', 'section': section, 'cells': [{'column': column, 'text': words}
                                                           for column, words in cells.items()]}


ROW_LEFT_OUT = duplex_answer(ONE, ONE_SECTIONS, [ONE_ROW_1], [ONE_PERFORATOR])  # S4 [30-37] in no row: unplaced


class HisRowIsAddedAtItsTablesEndTests(AutomaticRowCheck, SimpleTestCase):
    maxDiff = None

    def setUp(self):
        self.addCleanup(library._loaded.clear)

    def positions_of(self, evaluation):
        return {sentence.id: sorted(sentence.positions) for sentence in evaluation.dictated()}

    def test_a_row_the_writer_never_made_goes_in_as_his_typed_row_and_the_row_check_reads_it(self):
        """The writer left row 2 out whole ("Below knee four point two millimeters no reflux." on the list, unplaced):
        he leaves the listed words out, then adds the row typed - it prints as the table's last row, the check over
        each row reads it, and no dictated word moved. On the merge there was no act to add a row (`shape`)."""
        work = session(ROW_LEFT_OUT, ONE)
        # D811 (2): the row left out lies in row 1's part - its row item, kept as printed (the words stay out)
        self.assertEqual(left_out_parts(work.evaluation()), {f'left_out:{rows(work.evaluation())[0].id}': list(range(30, 38))})
        keep_printed(work, 1)
        answered(work)
        before = rows_checked(work)
        self.assertTrue(before.can_sign(), [item['id'] for item in before.open])
        self.assertEqual(len(rows(before)), 1)
        added = work.do(add_row('superficial', vein='Below knee', diameter='four point two millimeters',
                                reflux='no reflux.'))
        self.assertEqual(self.positions_of(added), self.positions_of(before), 'nothing dictated moved')
        self.assertEqual(len(rows(added)), 2)
        row_2 = rows(added)[1]
        self.assertEqual([(cell_.column, cell_.kind, cell_.origin, added.sentence_text(cell_)) for cell_ in row_2.sentences],
                         [('vein', checks.TYPED, 'typed', 'Below knee'),
                          ('diameter', checks.TYPED, 'typed', 'four point two millimeters'),
                          ('reflux', checks.TYPED, 'typed', 'no reflux.')])
        self.assertEqual(row_lines(added),
                         [row_lines(before)[0],
                          'Vein and segment: Below knee; Diameter: four point two millimeters; Reflux: no reflux.',
                          *row_lines(before)[1:]])
        self.assertIn(row_2.id, [row['id'] for row in added.table_rows], 'the check over each row reads it')
        # Sign checks the rows as they now read first: the route refuses Sign while the check is needed (D609), as for
        # every changed row (tests/test_dictation_tables_repair.py) - can_sign() counts open items only
        self.assertEqual(added.line_check['state'], 'needed', 'Sign checks it first')
        checked = rows_checked(work)
        self.assertTrue(checked.can_sign(), [item['id'] for item in checked.open])
        self.assertIn('Vein and segment: Below knee; Diameter: four point two millimeters; Reflux: no reflux.',
                      checked.text)

    def test_the_row_stands_at_its_tables_end_and_an_empty_table_gets_its_first_row(self):
        """At the END of its table: after the table's last row, before the section's own sentences; a table with no row
        (the perforators the writer gave none) gets its first row."""
        sections = dict(ONE_SECTIONS, superficial=[[sentence('S6', ONE[5])]])
        sections['impression'] = []
        raw = duplex_answer(ONE, sections, [ONE_ROW_1], [])
        work = session(raw, ONE)
        added = work.do(add_row('superficial', vein='Above knee', reflux='no reflux.'))
        superficial = added.sections['superficial']
        self.assertEqual([item.row for item in superficial], [True, True, False], 'rows first, his last of them')
        self.assertEqual(added.sentence_text(superficial[1].sentences[0]), 'Above knee')
        perforators = work.do(add_row('perforators', perforator='Perforator at the lower calf',
                                      diameter='three millimeters'))
        self.assertEqual([item.row for item in perforators.sections['perforators']], [True])
        self.assertIn('Perforator and site: Perforator at the lower calf; Diameter: three millimeters',
                      [line['text'] for line in perforators.review()['lines'] if line['kind'] == 'row'])

    def test_his_row_is_a_row_like_any_other(self):
        """His row's cells are his typed sentences: each Edit and Delete is a sentence's, Type it fills a column he
        left empty, Delete the row takes it out - each the row's acts, and the row is checked again after each."""
        work = session(ROW_LEFT_OUT, ONE)
        keep_printed(work, 1)  # D811 (2): the row left out is row 1's item's
        added = work.do(add_row('superficial', vein='Below knee', diameter='  ', reflux='no reflux.'))
        row_2 = rows(added)[1]
        self.assertEqual([cell_.column for cell_ in row_2.sentences], ['vein', 'reflux'], 'a blank column is no cell')
        typed = work.do({'op': 'type_cell', 'item': row_2.id, 'column': 'diameter', 'text': 'four point two millimeters'})
        self.assertEqual(row_lines(typed)[1],
                         'Vein and segment: Below knee; Diameter: four point two millimeters; Reflux: no reflux.')
        vein = cells_of(typed, 2, 'vein')[0]
        edited = work.do({'op': 'edit', 'sentence': vein.id, 'text': 'Below the knee'})
        self.assertTrue(row_lines(edited)[1].startswith('Vein and segment: Below the knee;'))
        gone = work.do({'op': 'delete_item', 'item': row_2.id})
        self.assertEqual(len(rows(gone)), 1)

    def test_what_add_a_row_refuses(self):
        """Refused, each with its own code and nothing appended: a section that is no table, or no section; a column
        of no table of that section, or one given twice; a row whose every cell is empty; typed words every box refuses;
        any other key or shape."""
        work = session(ROW_LEFT_OUT, ONE)
        too_long = 'x' * (checks.TYPED_CHARS + 1)
        for name, op, code in (
                ('a section that is no table', add_row('impression', vein='Below knee'), 'choice'),
                ('a section that is no table, no cell', {'op': 'add_row', 'section': 'impression', 'cells': []}, 'choice'),
                ('no such section', add_row('organs', vein='Below knee'), 'choice'),
                ('a column of no table of it', add_row('superficial', perforator='Below knee'), 'choice'),
                ('a column given twice', {'op': 'add_row', 'section': 'superficial',
                                          'cells': [{'column': 'vein', 'text': 'Below knee'},
                                                    {'column': 'vein', 'text': 'Above knee'}]}, 'choice'),
                ('every cell empty', add_row('superficial', vein='  ', reflux=''), 'text'),
                ('no cell', {'op': 'add_row', 'section': 'superficial', 'cells': []}, 'text'),
                ('typed words too long', add_row('superficial', vein=too_long), 'too_long'),
                ('a cell not an object', {'op': 'add_row', 'section': 'superficial', 'cells': ['Below knee']}, 'shape'),
                ('a column that is no name', {'op': 'add_row', 'section': 'superficial',
                                              'cells': [{'column': ['vein'], 'text': 'Below knee'}]}, 'shape'),
                ('a cell with another key', {'op': 'add_row', 'section': 'superficial',
                                             'cells': [{'column': 'vein', 'text': 'Below knee', 'sources': []}]},
                 'shape'),
                ('cells not a list', {'op': 'add_row', 'section': 'superficial', 'cells': {'vein': 'Below knee'}},
                 'shape'),
                ('another key', dict(add_row('superficial', vein='Below knee'), item='i1'), 'shape')):
            with self.subTest(name):
                self.assertEqual(work.refused(op), code)

    def test_a_note_without_a_table_has_no_table_to_add_a_row_to(self):
        # IDEN-R5-1 (round 5; lane B's B6b): an act of a table on a note without one answers release 4.2's 'shape' (it
        # answered 'choice' since D796 (1))
        work = ns.Session(ns.clean_answer(), ns.CLEAN_TEXTS, template=ns.COLONOSCOPY)
        self.assertEqual(work.refused(add_row('findings', vein='Below knee')), 'shape')

    def test_the_review_names_each_tables_columns_for_his_row_and_a_note_without_a_table_is_as_it_was(self):
        """The page's Add a row needs each table's columns even when it prints no row: a table section of the review
        names them (key and title, in order); a section that is no table carries no such key (notes without a table
        are byte-identical)."""
        review = session(duplex_answer(ONE, ONE_SECTIONS, [ONE_ROW_1], []), ONE).evaluation().review()
        shown = {section['key']: section.get('columns') for section in review['sections']}
        self.assertEqual(shown['superficial'], [{'key': 'vein', 'title': 'Vein and segment'},
                                                {'key': 'diameter', 'title': 'Diameter'},
                                                {'key': 'reflux', 'title': 'Reflux'}])
        self.assertEqual(shown['perforators'], [{'key': 'perforator', 'title': 'Perforator and site'},
                                                {'key': 'diameter', 'title': 'Diameter'},
                                                {'key': 'reflux', 'title': 'Reflux'}])
        self.assertEqual({key for key, columns in shown.items() if columns is not None}, {'superficial', 'perforators'})
        plain = ns.Session(ns.clean_answer(), ns.CLEAN_TEXTS, template=ns.COLONOSCOPY).evaluation().review()
        self.assertFalse(any('columns' in section for section in plain['sections']))

    def test_the_contract_names_add_a_row(self):
        from tests.test_dictation_api import contract_route
        self.assertIn('{op: add_row, section, cells: [{column, text}, ...]}', contract_route('note')['request']['keys']['op'])
        self.assertTrue(json.dumps(contract_route('note')))
