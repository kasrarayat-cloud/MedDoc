"""B1's second repair (lane B's table sections; /home/claude/dictation-tables-auto-20261208/REPAIR-B1.md, round 2: the
lead's D792 after refute-b1r2/RESULT.json). Each class holds one of the lead's four decisions, its tests written to fail
on the first repair's head ad0b752ad first. Made-up words only (none of the refuters' fixtures copied); no provider call
(answers replayed).

- D792 (1): the first repair's acts are REMOVED, not repaired - move_words and the table places (an empty cell or a new
  row as a place for Put it back). In their place an empty cell of a row offers Type it (lane N's type_cell): his own
  typed words in that cell, printed as an Edit's are, the row then checked again. Put it back keeps release 4.2's
  meaning: the sentences printing the words just before and just after the listed ones, a cell among them named by its
  row and column. Each finding the removed acts bred (ACTS-1 to ACTS-7, FALSE-R2-1, FALSE-R2-3, FALSE-R2-4) is shown,
  on its own input, to reach no wrong and no unanswerable state now.
- D792 (2), the cell's join (MERGE-1, FALSE-R2-2, MERGE-3): the reader stores the writer's cells as given and each
  claims its words as B1 claimed them; the checks then merge a row's cells of one column into ONE cell printing in
  transcript order, held by N15 as one run of the transcript - any word between its words that it does not print
  breaks the run, so no act on another sentence releases a join; the order of a cell's sources is no test.

Since the lead's D811 (2) (lane B's B5) words left out inside a row's part - a filler, a value left out, a row the writer
left out - are that row's item's: one item, answered Keep the row as printed, Edit a cell, Delete the row or Add a row,
never decided one by one and holding no cell. The tests here that decided such words one by one act on them through
words_act: the entry's own decision where one is still offered, else the row item's Keep the row as printed.
"""
import copy

from django.test import SimpleTestCase

from dictation import library
from dictation.note import checks
from tests import dictation_table_support as tables
from tests.test_dictation_checks import answered, with_keep_this_one
from tests.test_dictation_line_check_principles import rows_checked
from tests.dictation_table_support import AutomaticRowCheck  # D833 (B): (A) is tested with its gate on

src, cell = tables.source, tables.cell


def duplex():
    library._loaded.clear()
    return library.load('vein.duplex', 3)


def sentence(segment, words):
    return {'text': words, 'sources': [src(segment, words)]}


def multi(column, *parts):
    """One cell of several sources (segment, words), in the order given."""
    return {'column': column, 'text': ' '.join(words for _, words in parts),
            'sources': [src(segment, words) for segment, words in parts]}


def duplex_answer(texts, sections, superficial, perforators=(), *, set_aside=()):
    """The writer's raw answer for ``texts`` in vein.duplex@3: ``sections`` {section key: [[sentence, ...] an item, ...]},
    the two tables' rows (each a list of cells), ``set_aside`` the writer's entries; every fact not dictated."""
    return {
        'template_fit': {'fits': True, 'better_template': '', 'why': ''},
        'sections': [{'section': key, 'items': [{'sentences': list(item)} for item in items]}
                     for key, items in sections.items()],
        'facts': [tables.fact(key, 'not_dictated') for key in ('legs', 'extent', 'reflux_position', 'reflux_times',
                                                                'diameters', 'clot_notified')],
        'set_aside': [dict(entry) for entry in set_aside],
        'tables': {'superficial': {'rows': [{'cells': list(row)} for row in superficial]},
                   'perforators': {'rows': [{'cells': list(row)} for row in perforators]}},
    }


def session(raw, texts):
    return tables.TableSession(copy.deepcopy(raw), texts, template=duplex())


def rows(evaluation, section='superficial'):
    return [item for item in evaluation.sections[section] if item.row]


def cells_of(evaluation, row_number, column, section='superficial'):
    return [s for s in rows(evaluation, section)[row_number - 1].sentences if s.column == column]


def row_lines(evaluation):
    return [line['text'] for line in evaluation.review()['lines'] if line['kind'] == 'row']


def offers_of(evaluation, start, end):
    entry = next(shown for shown in evaluation.review()['not_in_note'] if (shown['start'], shown['end']) == (start, end))
    return [offer['sentence'] for offer in entry['offers']]


def type_it(row, column, text):
    return {'op': 'type_cell', 'item': row.id, 'column': column, 'text': text}


def words_act(evaluation, start, end, choice='leave_out', sentence_id=None):
    """The act on the left-out words [start, end) as the review offers one now: the entry's own decision when it is
    answered one by one; for words a row item answers (the lead's D811 (2)), that item's Keep the row as printed; None for
    words a marked item carries (a broken row's value said there: its own answers are that row's)."""
    entry = evaluation.entry_by_key.get((start, end))
    if entry is not None and entry.key not in evaluation.absorbed:
        return {'op': 'decide', 'start': start, 'end': end, 'choice': choice, **({'sentence': sentence_id} if sentence_id
                                                                                  else {})}
    item = next((item for item in evaluation.open if item['kind'] == checks.LEFT_OUT
                 and set(range(start, end)) & set(item['positions'])), None)
    return {'op': checks.KEEP_PRINTED, 'part': item['part'], 'text': item['text']} if item is not None else None


def keep_rows_as_printed(work):
    """Every open row item answered Keep the row as printed (D811 (2)), one at a time: the state after."""
    evaluation = work.evaluation()
    for _ in range(20):
        item = next((item for item in evaluation.open if item['kind'] == checks.LEFT_OUT), None)
        if item is None:
            return evaluation
        evaluation = work.do({'op': checks.KEEP_PRINTED, 'part': item['part'], 'text': item['text']})
    raise AssertionError('the row items do not end')


def unanswerable(evaluation):
    """The open items of ``evaluation`` the page offers no act for (FID-1: every must-act item has its own way out): an
    entry with no choice; a mark of a sentence that is neither drawn (its line's Edit and Delete) nor given choices of
    its own; any other item with no choice but those whose answer is outside the note (the name to print, the
    practice's name, a template's text, a note past the page cap, an empty note: their own sentences say what to do)."""
    review = evaluation.review()
    drawn = {sentence['id'] for line in review['lines']
             for sentence in line['sentences'] + [each for cell_ in line['cells'] for each in cell_['sentences']]}
    entries = {entry['id']: entry for entry in review['not_in_note'] + review['used_and_set_aside']}
    items = {item['id']: item for item in review['items']}
    stuck = []
    for opened in evaluation.open:
        kind = opened['kind']
        if kind == 'entry':
            if not entries[opened['entry']]['choices']:
                stuck.append(opened['id'])
        elif kind in ('not_found', 'joined', 'unprintable', 'too_wide'):
            if not items[opened['id']]['choices'] and opened['sentence'] not in drawn:
                stuck.append(opened['id'])
        elif kind not in ('fit', 'name_to_print', 'practice_name', 'template_text', 'too_long', 'empty_note'):
            if not items[opened['id']]['choices']:
                stuck.append(opened['id'])
    return stuck


# A made-up bilateral duplex dictated leg by leg (S1..S9): positions in brackets
LEGS = (
    'Venous duplex of both legs for reflux.',                                              # S1 [0-6]
    'Right leg common femoral vein is compressible with no reflux.',                        # S2 [7-16]
    'Right great saphenous vein at the junction seven millimeters with reflux of three seconds.',  # S3 [17-30]
    'Right mid thigh four millimeters no reflux.',                                          # S4 [31-37]
    'Right perforator at the lower calf four millimeters with reflux.',                     # S5 [38-47]
    'Left leg common femoral vein is compressible with no reflux.',                         # S6 [48-57]
    'Left great saphenous vein at the junction five millimeters no reflux.',                # S7 [58-68]
    'Left perforator at the upper calf three millimeters with reflux.',                     # S8 [69-78]
    'Reflux in the right great saphenous vein.',                                            # S9 [79-85]
)
LEGS_SECTIONS = {'study': [[sentence('S1', LEGS[0])]], 'deep': [[sentence('S2', LEGS[1])], [sentence('S6', LEGS[5])]],
                 'impression': [[sentence('S9', LEGS[8])]]}
LEGS_SUPERFICIAL = [
    [cell('vein', 'S3', 'Right great saphenous vein at the junction'), cell('diameter', 'S3', 'seven millimeters'),
     cell('reflux', 'S3', 'with reflux of three seconds.')],
    [cell('vein', 'S4', 'Right mid thigh'), cell('diameter', 'S4', 'four millimeters'), cell('reflux', 'S4', 'no reflux.')],
    [cell('vein', 'S7', 'Left great saphenous vein at the junction'), cell('diameter', 'S7', 'five millimeters'),
     cell('reflux', 'S7', 'no reflux.')],
]
LEFT_PERFORATOR = [cell('perforator', 'S8', 'Left perforator at the upper calf'), cell('diameter', 'S8', 'three millimeters'),
                   cell('reflux', 'S8', 'with reflux.')]

# A made-up one-leg duplex (S1..S6)
ONE = (
    'Venous duplex of the left leg for reflux.',                                                     # S1 [0-7]
    'The common femoral vein is compressible with no reflux.',                                       # S2 [8-16]
    'Great saphenous vein at the junction seven millimeters with reflux of three seconds.',          # S3 [17-29]
    'Below knee four point two millimeters no reflux.',                                              # S4 [30-37]
    'Perforator at the lower calf three millimeters with reflux.',                                   # S5 [38-46]
    'Reflux in the great saphenous vein.',                                                           # S6 [47-52]
)
ONE_SECTIONS = {'study': [[sentence('S1', ONE[0])]], 'deep': [[sentence('S2', ONE[1])]],
                'impression': [[sentence('S6', ONE[5])]]}
ONE_ROW_1 = [cell('vein', 'S3', 'Great saphenous vein at the junction'), cell('diameter', 'S3', 'seven millimeters'),
             cell('reflux', 'S3', 'with reflux of three seconds.')]
ONE_PERFORATOR = [cell('perforator', 'S5', 'Perforator at the lower calf'), cell('diameter', 'S5', 'three millimeters'),
                  cell('reflux', 'S5', 'with reflux.')]


class TheRemovedActsEndTheirFindingsTests(AutomaticRowCheck, SimpleTestCase):
    """D792 (1): move_words and the table places are gone, so each finding they bred ends with them. On each finding's
    own shape (made-up words): no act moves dictated words into another cell or makes a row; Put it back offers exactly
    release 4.2's places, and each prints where its button says; every must-act item has an act that answers it; and
    the right value can be typed into its right cell wherever that cell is a cell of a row the note prints."""
    maxDiff = None

    def setUp(self):
        self.addCleanup(library._loaded.clear)

    def test_acts_1_a_value_split_under_another_column_reaches_its_cell_by_type_it_and_no_item_is_left_without_an_act(self):
        """ACTS-1: the writer's row 2 holds the diameter as two Reflux cells out of the order spoken and no Diameter.
        No move exists (refused as no act); the Reflux cell is drawn with its Edit and Delete; Type it in the empty
        Diameter cell and his Delete of the Reflux cell sign the value in its own column."""
        raw = duplex_answer(ONE, ONE_SECTIONS, [ONE_ROW_1, [cell('vein', 'S4', 'Below knee'),
                                                            cell('reflux', 'S4', 'point two millimeters'),
                                                            cell('reflux', 'S4', 'four'), cell('reflux', 'S4', 'no reflux.')]],
                            [ONE_PERFORATOR])
        work = session(raw, ONE)
        evaluation = work.evaluation()
        reflux = cells_of(evaluation, 2, 'reflux')[0]
        self.assertEqual(work.refused({'op': 'move_words', 'sentence': reflux.id, 'start': 32, 'end': 36,
                                       'column': 'diameter'}), 'shape')
        self.assertEqual(unanswerable(evaluation), [])
        work.do({'op': 'delete', 'sentence': reflux.id})
        row_2 = rows(work.evaluation())[1]
        work.do(type_it(row_2, 'diameter', 'four point two millimeters'))
        after = work.do(type_it(row_2, 'reflux', 'no reflux.'))
        self.assertEqual(row_lines(after)[1],
                         'Vein and segment: Below knee; Diameter: four point two millimeters; Reflux: no reflux.')
        self.assertEqual(unanswerable(answered(work)), [])
        checked = rows_checked(work)
        self.assertTrue(checked.can_sign(), [item['id'] for item in checked.open])

    def test_acts_2_a_row_left_out_in_a_two_leg_study_goes_back_only_where_its_button_names(self):
        """ACTS-2: the right leg's perforator (S5) left out of a study dictated leg by leg. Put it back offers exactly
        4.2's places - the right mid-thigh row's Reflux cell (the word before) and the left leg's deep sentence (the
        word after) - never a new superficial row; each prints his words exactly there. No row is made for it: a
        residual named in REPAIR-B1.md (a row the writer never made has no cell to type into)."""
        raw = duplex_answer(LEGS, LEGS_SECTIONS, LEGS_SUPERFICIAL, [LEFT_PERFORATOR])
        work = session(raw, LEGS)
        evaluation = work.evaluation()
        row_2_reflux = cells_of(evaluation, 2, 'reflux')[0]
        # the lead's D811 (2): the left-out perforator lies in row 2's part (its window, to the left leg's deep sentence):
        # its row item's - no one-by-one Put it back; its answers make no row and move no dictated word
        item = next(item for item in evaluation.open if item['kind'] == checks.LEFT_OUT)
        self.assertEqual((item['row'], item['positions']), (rows(evaluation)[1].id, list(range(38, 48))))
        self.assertEqual(offers_of(evaluation, 38, 48), [])
        self.assertEqual(work.refused({'op': 'decide', 'start': 38, 'end': 48, 'choice': 'put_back',
                                       'sentence': row_2_reflux.id}), 'choice')
        self.assertEqual(unanswerable(evaluation), [])
        kept = session(raw, LEGS).do({'op': checks.KEEP_PRINTED, 'part': item['part'], 'text': item['text']})
        self.assertEqual((len(rows(kept)), len(rows(kept, 'perforators'))), (3, 1), 'no row is made')
        self.assertEqual(row_lines(kept), row_lines(evaluation))
        added = session(raw, LEGS).do({'op': 'add_row', 'section': 'perforators', 'cells': [
            {'column': 'perforator', 'text': 'Right perforator at the lower calf'}]})
        self.assertEqual(len(rows(added, 'perforators')), 2, 'his own typed row, at its table\'s end')

    def test_acts_3_d2_a_run_holding_two_rows_values_is_typed_into_both_cells(self):
        """ACTS-3 (D2): 'no reflux above knee' (row 1's reflux, then row 2's vein) left out as one run of one segment.
        D805 (moved): row 2 then has no first cell of the dictation, so it cannot be placed - it breaks, printing nothing;
        his Type it in its empty Vein and Keep the row (its words claimed where said) place it; the run's Put it back
        offers 4.2's two places; his Leave it out, then Type it in row 1's empty Reflux, give both rows as dictated."""
        texts = ONE[:2] + ('Great saphenous vein at the junction seven millimeters no reflux above knee four millimeters '
                           'reflux of three seconds.',) + ONE[4:]
        raw = duplex_answer(texts, ONE_SECTIONS, [
            [cell('vein', 'S3', 'Great saphenous vein at the junction'), cell('diameter', 'S3', 'seven millimeters')],
            [cell('diameter', 'S3', 'four millimeters'), cell('reflux', 'S3', 'reflux of three seconds.')]],
            [[cell('perforator', 'S4', 'Perforator at the lower calf'), cell('diameter', 'S4', 'three millimeters'),
              cell('reflux', 'S4', 'with reflux.')]])
        raw['sections'][2]['items'][0]['sentences'][0] = sentence('S5', texts[4])
        work = session(raw, texts)
        row_1, row_2 = rows(work.evaluation())
        self.assertIn(row_2.id, stretched(work.evaluation()))
        typed = work.do(type_it(row_2, 'vein', 'above knee'))
        # the lead's D818 (B) (moved): row 2, with no part of its own, takes its values from row 1's part - row 1 is marked
        # with it, one item: his Keep is row 2's own; then row 1, whose part's words now print in row 2, is answered too
        keep = next(choice['op'] for item in typed.review()['items'] if item['kind'] == checks.STRETCH
                    for choice in item['choices'] if choice['op']['op'] == checks.KEEP_STRETCH
                    and choice['op']['row'] == row_2.id)
        evaluation = work.do(keep)
        self.assertNotIn(row_2.id, stretched(evaluation))
        self.assertEqual(stretched(evaluation), {row_1.id})
        # the run left out (its entry keyed as the claim made it, 25-35; Keep the row printed 29-34) lies in row 1's part:
        # since the lead's D811 (2) its row item's - no one-by-one places
        self.assertEqual(offers_of(evaluation, 25, 35), [])
        typed_1 = work.do(type_it(row_1, 'reflux', 'no reflux'))
        work.do(next(choice['op'] for item in typed_1.review()['items'] if item['kind'] == checks.STRETCH
                     for choice in item['choices'] if choice['op']['op'] == checks.KEEP_STRETCH))
        after = keep_rows_as_printed(work)
        self.assertEqual(row_lines(after)[:2], [
            'Vein and segment: Great saphenous vein at the junction; Diameter: seven millimeters; Reflux: no reflux',
            'Vein and segment: above knee; Diameter: four millimeters; Reflux: reflux of three seconds'])
        answered(work)
        self.assertTrue(rows_checked(work).can_sign())

    def test_acts_3_d_a_second_perforator_in_the_first_rows_cell_is_answered_by_his_edit_keep_or_delete(self):
        """ACTS-3 (D): a second perforator said after the first, written into the first row's Reflux cell. The check
        over each row doubts the row; Keep the row, Delete the row and his Edit of the cell each answer it (no act was
        ever able to make a second row: a residual named in REPAIR-B1.md)."""
        texts = ONE[:4] + ('Perforator at the lower calf three millimeters with reflux.',
                           'Perforator above the ankle two millimeters with reflux.', ONE[5])
        raw = duplex_answer(texts, {'study': [[sentence('S1', texts[0])]], 'deep': [[sentence('S2', texts[1])]],
                                    'impression': [[sentence('S7', texts[6])]]},
                            [ONE_ROW_1, [cell('vein', 'S4', 'Below knee'), cell('diameter', 'S4', 'four point two millimeters'),
                                         cell('reflux', 'S4', 'no reflux.')]],
                            [[cell('perforator', 'S5', 'Perforator at the lower calf'), cell('diameter', 'S5', 'three millimeters'),
                              cell('reflux', 'S5', 'with reflux.'), cell('reflux', 'S6', texts[5])]])
        for answer in ('keep_row', 'delete_item', 'edit'):
            with self.subTest(answer):
                work = session(raw, texts)
                answered(work)
                perforator = rows(work.evaluation(), 'perforators')[0]
                doubted = rows_checked(work, {perforator.id: texts[5]})
                item = next(each for each in doubted.review()['items'] if each['id'] == f'row:{perforator.id}')
                self.assertEqual(unanswerable(doubted), [])
                if answer == 'edit':
                    reflux = cells_of(doubted, 1, 'reflux', 'perforators')[0]
                    work.do({'op': 'edit', 'sentence': reflux.id, 'text': 'with reflux.'})
                else:
                    work.do(next(choice['op'] for choice in item['choices'] if choice['choice'] == answer))
                answered(work)
                checked = rows_checked(work)
                self.assertTrue(checked.can_sign(), (answer, [each['id'] for each in checked.open]))

    def test_acts_6_a_cell_his_delete_emptied_takes_his_typed_value_again(self):
        """ACTS-6: a touch a few pixels short of Move landed on Delete, whose cell then had no act and its value no way
        back. No Move is drawn now, and the cell his Delete emptied offers Type it."""
        raw = duplex_answer(ONE, ONE_SECTIONS, [ONE_ROW_1, [cell('vein', 'S4', 'Below knee'),
                                                            cell('diameter', 'S4', 'four point two millimeters'),
                                                            cell('reflux', 'S4', 'no reflux.')]], [ONE_PERFORATOR])
        work = session(raw, ONE)
        diameter = cells_of(work.evaluation(), 2, 'diameter')[0]
        emptied = work.do({'op': 'delete', 'sentence': diameter.id})
        line = [each for each in emptied.review()['lines'] if each['kind'] == 'row'][1]
        self.assertEqual([(each['column'], each['text']) for each in line['cells'] if not each['text']], [('diameter', '')])
        after = work.do(type_it(rows(emptied)[1], 'diameter', 'four point two millimeters'))
        self.assertEqual(row_lines(after)[1],
                         'Vein and segment: Below knee; Diameter: four point two millimeters; Reflux: no reflux')

    def test_false_r2_1_a_cell_the_writer_wrote_in_his_own_words_is_typed_into_and_the_dictated_value_never_deleted(self):
        """FALSE-R2-1: the writer's Diameter '4.2 mm' is found nowhere (N2, it prints nothing) and the dictated 'four
        point two millimeters' is left out. No place puts the dictated words into the writer's sentence any more, so
        the item's Delete it can never take them: Put it back offers 4.2's places (the cells either side); Type it in the
        empty Diameter cell makes it his typed value, which answers the writer's item; the dictated words stay his to
        decide."""
        raw = duplex_answer(ONE, ONE_SECTIONS, [ONE_ROW_1, [cell('vein', 'S4', 'Below knee'),
                                                            {'column': 'diameter', 'text': '4.2 mm', 'sources': [src('S4', '4.2 mm')]},
                                                            cell('reflux', 'S4', 'no reflux.')]], [ONE_PERFORATOR])
        work = session(raw, ONE)
        evaluation = work.evaluation()
        vein, diameter, reflux = (cells_of(evaluation, 2, column)[0] for column in ('vein', 'diameter', 'reflux'))
        self.assertIn(f'n2:{diameter.id}', {item['id'] for item in evaluation.open})
        # the lead's D811 (2): the dictated words left out are row 2's item's - no one-by-one places
        self.assertEqual(offers_of(evaluation, 32, 36), [])
        deleted = session(raw, ONE).do({'op': 'delete', 'sentence': diameter.id})  # the item's Delete it, at once
        self.assertEqual(next(entry for entry in deleted.review()['not_in_note'] if entry['start'] == 32)['decided'], False,
                         'the dictated words were never in the deleted sentence: still his to decide')
        self.assertIn(32, next(item for item in deleted.open if item['kind'] == checks.LEFT_OUT)['positions'],
                      'asked by row 2\'s item')
        typed = work.do(type_it(rows(evaluation)[1], 'diameter', 'four point two millimeters'))
        self.assertNotIn(f'n2:{diameter.id}', {item['id'] for item in typed.open})
        self.assertEqual([(each.kind, each.text) for each in cells_of(typed, 2, 'diameter')],
                         [(checks.TYPED, 'four point two millimeters')])
        keep_rows_as_printed(work)  # D811 (2): the dictated words kept out by row 2's item
        answered(work)
        self.assertTrue(rows_checked(work).can_sign())

    def test_false_r2_3_two_rows_said_in_one_sentence_and_left_out_go_back_only_by_4_2s_places(self):
        """FALSE-R2-3: two perforators said in one sentence, the perforator table given no row: their one entry offers
        exactly 4.2's places - the superficial section's sentence before them and the impression after - never a
        perforator row holding both (a table with no row of the writer's: a residual named in REPAIR-B1.md)."""
        texts = ONE[:4] + ('The small saphenous vein is not dilated.',
                           'Perforator at the lower calf three millimeters with reflux, perforator at the ankle two '
                           'millimeters with reflux.', ONE[5])
        sections = {'study': [[sentence('S1', texts[0])]], 'deep': [[sentence('S2', texts[1])]],
                    'superficial': [[sentence('S5', texts[4])]], 'impression': [[sentence('S7', texts[6])]]}
        raw = duplex_answer(texts, sections, [ONE_ROW_1, [cell('vein', 'S4', 'Below knee'),
                                                          cell('diameter', 'S4', 'four point two millimeters'),
                                                          cell('reflux', 'S4', 'no reflux.')]], [])
        work = session(raw, texts)
        evaluation = work.evaluation()
        said, impression = evaluation.sections['superficial'][-1].sentences[0], evaluation.sections['impression'][0].sentences[0]
        self.assertEqual(offers_of(evaluation, 45, 62), [said.id, impression.id])
        self.assertEqual(work.refused({'op': 'decide', 'start': 45, 'end': 62, 'choice': 'put_back',
                                       'sentence': 'first:perforators'}), 'choice')
        self.assertEqual(unanswerable(evaluation), [])

    def test_false_r2_4_type_it_beside_a_held_cell_changes_no_held_sentence(self):
        """FALSE-R2-4: the move's untested guard - a move into a cell an undecided entry holds - is gone with the move.
        Type it changes only the empty cell it fills (a new typed sentence, or the writer's that prints nothing, never
        held): every sentence an undecided entry's Put it back quotes reads as it did."""
        raw = duplex_answer(ONE, ONE_SECTIONS, [ONE_ROW_1, [cell('vein', 'S4', 'Below knee'),
                                                            cell('reflux', 'S4', 'no reflux.')]], [ONE_PERFORATOR])
        work = session(raw, ONE)
        evaluation = work.evaluation()
        # the lead's D811 (2): the diameter left out inside row 2's part is its row item's - it holds no cell
        self.assertEqual(evaluation.holds, {})
        texts_before = {s.id: evaluation.sentence_text(s) for s in evaluation.dictated()}
        after = work.do(type_it(rows(evaluation)[1], 'diameter', 'four point two millimeters'))
        self.assertEqual({s.id: after.sentence_text(s) for s in after.dictated()}, texts_before,
                         'Type it changed only the empty cell it filled')
        self.assertEqual([item['positions'] for item in after.open if item['kind'] == checks.LEFT_OUT],
                         [list(range(32, 36))], 'the dictated words: still his row item\'s to answer')


# --- D792 (2): the cell's join - claimed per cell as B1 claimed, merged a column at a time, held as one run -----------

def joined(evaluation, sentence_id):
    return f'n15:{sentence_id}' in {item['id'] for item in evaluation.open}


JOIN_S3 = 'Great saphenous vein at the junction seven millimeters no reflux.'  # S3 [17-26]: "no" 25, "reflux." 26
JOIN_ROW_1 = [cell('vein', 'S3', 'Great saphenous vein at the junction'), cell('diameter', 'S3', 'seven millimeters'),
              cell('reflux', 'S3', 'reflux.')]  # its "no" given to row 2 (the writer breaking TABLE_RULES)


def join_texts(s4):
    return ONE[:2] + (JOIN_S3, s4) + ONE[4:]


def join_answer(s4, row_2, *, set_aside=(), row_1=JOIN_ROW_1):
    texts = join_texts(s4)
    return duplex_answer(texts, ONE_SECTIONS, [row_1, row_2], [ONE_PERFORATOR], set_aside=set_aside), texts


def aside(segment, words, why='filler'):
    return {'segment': segment, 'words': words, 'why': why, 'kept_as': []}


def stretched(evaluation):
    """The rows the lead's D805 breaks (the anchored row rule's items), by their ids."""
    return {row for item in evaluation.open if item['kind'] == checks.STRETCH for row in item['rows']}


def leave(evaluation, words):
    """Leave it out, of the entry of the list whose words are ``words`` (words_act: its row item's Keep the row as
    printed when a row item answers it - the lead's D811 (2))."""
    entry = next(each for each in evaluation.review()['not_in_note'] if each['words'] == words)
    return words_act(evaluation, entry['start'], entry['end'])


class TheCellsJoinIsOneRunTests(AutomaticRowCheck, SimpleTestCase):
    """D792 (2): MERGE-1 (HIGH), FALSE-R2-2 and MERGE-3. Each cell the writer gave claims its words - since the lead's
    D805, only inside its row's window (the anchored row rule) - then a row's cells of one column are merged into ONE
    cell printing its words in transcript order (checks.Evaluation._one_cell_a_column); N15 holds that cell as one run
    of the transcript, and any word between its words that it does not print (another sentence's, now or once, one his
    edit took out, one on the list) breaks the run; a cell printing one run is never held joined by the order its
    sources were given in (FALSE-R2-2), and an interleaved split claims as spoken (MERGE-3). MERGE-1's shapes - row 1's
    "no" given to row 2 - are D805's now (moved, B4): the "no" lies outside row 2's window, so row 2's Reflux never
    claims it and row 2 BREAKS - one must-act item - and no act on another sentence releases it (on ad0b752ad his
    natural Edit of row 1's Reflux released row 2's join, and "no" signed in row 2). Each shape in the two forms the
    writer can give it - two cells of one column, or one cell of two sources - alike."""
    NO = 25  # row 1's "no" (S3, JOIN_S3)
    maxDiff = None

    def setUp(self):
        self.addCleanup(library._loaded.clear)

    def forms(self, row_2_two_cells):
        """The row given as written (a column's words as two cells), and the same words as ONE cell of their sources."""
        reflux = [each for each in row_2_two_cells if each['column'] == 'reflux']
        others = [each for each in row_2_two_cells if each['column'] != 'reflux']
        one = multi('reflux', *[(each['sources'][0]['segment'], each['sources'][0]['words']) for each in reflux])
        return {'two cells': row_2_two_cells, 'one cell': [one] + others}

    def assertStaysBroken(self, work, *acts):
        """D805 (moved from D792 (2)'s join, MERGE-1's safety kept): row 1's "no" prints nowhere in row 2, and row 2
        breaks - and stays broken after each of ``acts`` (callables of the evaluation giving an op: acts on other
        sentences), after every other part is answered and after a check of every row that agrees: Sign is never
        offered until he answers row 2's own item."""
        evaluation = work.evaluation()
        row_2 = rows(evaluation)[1].id

        def held(evaluation, why):
            self.assertIn(row_2, stretched(evaluation), why)
            printed = set().union(*(s.positions for s in evaluation.find_item(row_2)[2].sentences))
            self.assertNotIn(self.NO, printed, "row 1's 'no' printed in row 2")
        held(evaluation, [item['id'] for item in evaluation.open])
        for act in acts:
            op = act(evaluation)
            if op is None:
                continue  # D811: words a marked item carries - no act of their own
            evaluation = work.do(op)
            held(evaluation, 'an act on another sentence released the break')
        answered(work)
        checked = rows_checked(work)
        held(checked, 'answered and checked')
        self.assertFalse(checked.can_sign())
        return checked

    def test_merge_1_shape_a_his_edit_of_row_1s_reflux_never_releases_row_2s_break(self):
        """MERGE-1, shape A (made-up words): row 1's "no" (S3) given to row 2's Reflux before S4's "reflux of two
        seconds", "And" set aside; he leaves "And" out, then edits row 1's Reflux to "no reflux." - the natural fix of
        its visibly wrong "reflux.". On ad0b752ad the edit released the join and the note signed row 2 "no reflux of
        two seconds". D805: both of the Reflux's parts were said before row 2's own first words (with row 1), so it
        prints nothing and row 2 breaks."""
        s4 = 'And reflux of two seconds at mid thigh five millimeters.'  # S4 [27-36]
        row_2 = [cell('reflux', 'S3', 'no'), cell('reflux', 'S4', 'reflux of two seconds'), cell('vein', 'S4', 'at mid thigh'),
                 cell('diameter', 'S4', 'five millimeters.')]
        for form, cells in self.forms(row_2).items():
            with self.subTest(form):
                raw, texts = join_answer(s4, cells, set_aside=[aside('S4', 'And')])
                work = session(raw, texts)
                self.assertEqual(work.evaluation().sentence_text(cells_of(work.evaluation(), 2, 'reflux')[0]), '')
                self.assertStaysBroken(
                    work, lambda e: words_act(e, 27, 28),
                    lambda e: words_act(e, 25, 26, 'put_back', cells_of(e, 1, 'reflux')[0].id),
                    lambda e: words_act(e, 28, 32),  # row 2's own reflux
                    lambda e: {'op': 'edit', 'sentence': cells_of(e, 1, 'reflux')[0].id, 'text': 'no reflux.'})

    def test_merge_1_its_no_reflux_of_three_seconds_variant_with_a_filler_below_the_knee(self):
        """MERGE-1's verifier's variant (made-up words: a filler "Uh", "below the knee", "three seconds")."""
        s4 = 'Uh reflux of three seconds below the knee four millimeters.'  # S4 [27-36]
        row_2 = [cell('reflux', 'S3', 'no'), cell('reflux', 'S4', 'reflux of three seconds'),
                 cell('vein', 'S4', 'below the knee'), cell('diameter', 'S4', 'four millimeters.')]
        for form, cells in self.forms(row_2).items():
            with self.subTest(form):
                raw, texts = join_answer(s4, cells, set_aside=[aside('S4', 'Uh')])
                work = session(raw, texts)
                self.assertStaysBroken(
                    work, lambda e: words_act(e, 27, 28),
                    lambda e: words_act(e, 25, 26, 'put_back', cells_of(e, 1, 'reflux')[0].id),
                    lambda e: words_act(e, 28, 32),  # row 2's own reflux
                    lambda e: {'op': 'edit', 'sentence': cells_of(e, 1, 'reflux')[0].id, 'text': 'no reflux.'})

    def test_merge_1_shape_b_three_ordinary_edits_of_other_cells_never_release_the_break(self):
        """MERGE-1, shape B, in the template's own spoken order: S4's vein and diameter misheard; he corrects row 2's
        Vein, row 2's Diameter and row 1's Reflux, none of them the Reflux cell - on ad0b752ad the third released its
        join; under D805 row 2 breaks, its Reflux printing only its own "reflux of three seconds.", and stays broken."""
        s4 = 'Below the nee for millimeters reflux of three seconds.'  # S4 [27-35]
        row_2 = [cell('vein', 'S4', 'Below the nee'), cell('diameter', 'S4', 'for millimeters'), cell('reflux', 'S3', 'no'),
                 cell('reflux', 'S4', 'reflux of three seconds.')]
        for form, cells in self.forms(row_2).items():
            with self.subTest(form):
                raw, texts = join_answer(s4, cells)
                work = session(raw, texts)
                self.assertEqual(work.evaluation().sentence_text(cells_of(work.evaluation(), 2, 'reflux')[0]),
                                 'reflux of three seconds')
                self.assertStaysBroken(
                    work, lambda e: {'op': 'edit', 'sentence': cells_of(e, 2, 'vein')[0].id, 'text': 'Below the knee'},
                    lambda e: {'op': 'edit', 'sentence': cells_of(e, 2, 'diameter')[0].id, 'text': 'four millimeters'},
                    lambda e: words_act(e, 25, 26),
                    lambda e: {'op': 'edit', 'sentence': cells_of(e, 1, 'reflux')[0].id, 'text': 'no reflux.'})

    def test_merge_1s_pure_path_a_word_between_left_unplaced_breaks_the_row_from_the_start(self):
        """MERGE-1's variant: the writer leaves row 1's "reflux." in no cell at all (a run no sentence claims): on
        ad0b752ad N15 was silent from the start, and after Leave it out the note signed row 2 "no reflux of three
        seconds"; under D805 row 2 breaks from the start, and his Leave it out of the words on the list releases
        nothing."""
        s4 = 'Uh reflux of three seconds below the knee four millimeters.'
        row_1 = JOIN_ROW_1[:2]
        row_2 = [cell('reflux', 'S3', 'no'), cell('reflux', 'S4', 'reflux of three seconds'),
                 cell('vein', 'S4', 'below the knee'), cell('diameter', 'S4', 'four millimeters.')]
        for form, cells in self.forms(row_2).items():
            with self.subTest(form):
                raw, texts = join_answer(s4, cells, set_aside=[aside('S4', 'Uh')], row_1=row_1)
                work = session(raw, texts)
                self.assertStaysBroken(work, lambda e: leave(e, 'no reflux.'), lambda e: words_act(e, 27, 28))

    def test_merge_1_no_act_on_another_sentence_releases_the_break(self):
        """Every edit and every delete of each other dictated sentence of shape A's note, one at a time from its first
        state (once "And" is decided): row 2 stays broken (D805), its Reflux printing nothing."""
        s4 = 'And reflux of two seconds at mid thigh five millimeters.'
        row_2 = [cell('reflux', 'S3', 'no'), cell('reflux', 'S4', 'reflux of two seconds'), cell('vein', 'S4', 'at mid thigh'),
                 cell('diameter', 'S4', 'five millimeters.')]
        raw, texts = join_answer(s4, row_2, set_aside=[aside('S4', 'And')])
        first = session(raw, texts)
        for start, end in ((27, 28), (25, 26), (28, 32)):  # "And"; row 1's "no" (D805); row 2's reflux, said with row 1
            op = words_act(first.evaluation(), start, end)  # D811 (2): a row item's Keep the row as printed, if one asks
            if op is not None:
                first.do(op)
        evaluation = first.evaluation()
        reflux = cells_of(evaluation, 2, 'reflux')[0]
        others = [sentence.id for sentence in evaluation.dictated() if sentence.id != reflux.id]
        self.assertGreater(len(others), 8)
        tried = 0
        for other in others:
            for op in ({'op': 'edit', 'sentence': other, 'text': 'Typed words.'}, {'op': 'delete', 'sentence': other}):
                work = session(raw, texts)
                for start, end in ((27, 28), (25, 26), (28, 32)):
                    words_op = words_act(work.evaluation(), start, end)
                    if words_op is not None:
                        work.do(words_op)
                after = work.do(op)
                self.assertEqual(after.sentence_text(after.find_sentence(reflux.id)[2]), '')
                self.assertIn(rows(after)[1].id, stretched(after), op)
                tried += 1
        self.assertEqual(tried, 2 * len(others))

    def test_merge_3_an_interleaved_split_claims_as_b1_claimed_and_prints_as_dictated(self):
        """MERGE-3: "four" said twice in one segment and the row's cells given one word at a time, interleaved across
        Diameter and Reflux in the order spoken. Claimed per cell as B1 claimed them, Diameter prints "four millimeters"
        and Reflux "reflux four seconds.", one run each, nothing asked - on ad0b752ad the merge claimed first and the row
        printed "millimeters four" and "four reflux seconds.", both held joined."""
        s4 = 'Above knee four millimeters reflux four seconds.'  # S4 [27-33]: "four" 29 and 32
        row_2 = [cell('vein', 'S4', 'Above knee'), cell('reflux', 'S4', 'reflux'), cell('diameter', 'S4', 'four'),
                 cell('reflux', 'S4', 'four'), cell('diameter', 'S4', 'millimeters'), cell('reflux', 'S4', 'seconds.')]
        raw, texts = join_answer(s4, row_2, row_1=[cell('vein', 'S3', 'Great saphenous vein at the junction'),
                                                   cell('diameter', 'S3', 'seven millimeters'),
                                                   cell('reflux', 'S3', 'no reflux.')])
        evaluation = session(raw, texts).evaluation()
        self.assertEqual(row_lines(evaluation)[1],
                         'Vein and segment: Above knee; Diameter: four millimeters; Reflux: reflux four seconds')
        for column in ('vein', 'diameter', 'reflux'):
            self.assertFalse(joined(evaluation, cells_of(evaluation, 2, column)[0].id), column)

    def test_false_r2_2_a_merged_cell_that_prints_one_run_is_never_held_joined_by_its_sources_order(self):
        """FALSE-R2-2: a diameter written under Reflux as three Reflux cells out of the order spoken ("point two
        millimeters", "four", "no reflux."): the one Reflux cell prints "four point two millimeters no reflux." - one run,
        in the order spoken - so nothing holds it joined (on ad0b752ad its stale source order did, and once emptied it
        was an item with no act); the value under another column is the check over each row's to doubt and his to
        answer (Edit or Delete, Type it in the empty Diameter)."""
        evaluation = session(duplex_answer(ONE, ONE_SECTIONS, [ONE_ROW_1, [
            cell('vein', 'S4', 'Below knee'), cell('reflux', 'S4', 'point two millimeters'), cell('reflux', 'S4', 'four'),
            cell('reflux', 'S4', 'no reflux.')]], [ONE_PERFORATOR]), ONE).evaluation()
        reflux = cells_of(evaluation, 2, 'reflux')[0]
        self.assertEqual(evaluation.sentence_text(reflux), 'four point two millimeters no reflux')
        self.assertFalse(joined(evaluation, reflux.id))
        self.assertEqual(unanswerable(evaluation), [])

    def test_false_r2_2s_c2_a_cell_whose_words_another_sentence_prints_is_never_an_item_without_an_act(self):
        """FALSE-R2-2's C2 and ACTS-1's dead end: a cell whose every word another sentence prints (here the section's
        own sentence, which printed the same words) prints nothing and is no item of its own - never a "joined" item no
        button answers (on ad0b752ad the emptied cell's stale sources kept one open). Moved to D805: the cell no longer
        takes the words first (a cell never takes a word a sentence prints) - its row breaks, and that item's Type,
        Delete and Delete the row answer it; Keep the row is not offered, for its words print in the section."""
        raw = duplex_answer(ONE, ONE_SECTIONS, [ONE_ROW_1, [
            cell('vein', 'S4', 'Below knee'), cell('reflux', 'S4', 'point two millimeters no reflux.'),
            cell('reflux', 'S4', 'four')]], [ONE_PERFORATOR])
        raw['sections'].append({'section': 'superficial', 'items': [{'sentences': [sentence('S4', 'four point two millimeters no reflux.')]}]})
        work = session(raw, ONE)
        emptied = work.evaluation()
        self.assertNotIn('used_twice', {item['kind'] for item in emptied.open})
        reflux = cells_of(emptied, 2, 'reflux')[0]
        self.assertEqual(emptied.sentence_text(reflux), '')
        self.assertEqual([item['id'] for item in emptied.open if item.get('sentence') == reflux.id], [])
        self.assertEqual(unanswerable(emptied), [])
        row_2 = rows(emptied)[1].id
        item = next(item for item in emptied.review()['items'] if item['kind'] == checks.STRETCH)
        self.assertEqual([choice['op'] for choice in item['choices']], [
            {'op': 'type_cell', 'item': row_2, 'column': 'reflux'}, {'op': 'delete', 'sentence': reflux.id},
            {'op': 'delete_item', 'item': row_2}])
        typed = work.do({'op': 'type_cell', 'item': row_2, 'column': 'reflux', 'text': 'four point two millimeters'})
        self.assertNotIn(row_2, stretched(typed))

    def test_round_1s_cell_1_and_b1_false_1_are_still_held(self):
        """Round 1's inputs (refute-b1/RESULT.json), in made-up words: CELL-1's "no" given to the next row's Reflux
        breaks that row (D805, moved from its join), and it stays broken through his edit of every other cell of both
        rows; B1-FALSE-1's value split into two Diameter cells out of the order spoken prints in the order spoken, never
        "point two millimeters, four"."""
        s4 = 'Below knee four millimeters reflux of three seconds.'  # S4 [27-34]
        raw, texts = join_answer(s4, [cell('vein', 'S4', 'Below knee'), cell('diameter', 'S4', 'four millimeters'),
                                      cell('reflux', 'S3', 'no'), cell('reflux', 'S4', 'reflux of three seconds.')])
        work = session(raw, texts)
        self.assertStaysBroken(
            work, lambda e: words_act(e, 25, 26),  # row 1's "no" (D805), its row item's since D811 (2)
            *[lambda e, row=row, column=column: {'op': 'edit', 'sentence': cells_of(e, row, column)[0].id,
                                                 'text': 'Typed.'}
              for row, column in ((1, 'vein'), (1, 'diameter'), (1, 'reflux'), (2, 'vein'), (2, 'diameter'))])
        split = ONE[:3] + ('Below knee four point two millimeters, no reflux.',) + ONE[4:]
        evaluation = session(duplex_answer(split, ONE_SECTIONS, [ONE_ROW_1, [
            cell('vein', 'S4', 'Below knee'), cell('diameter', 'S4', 'point two millimeters,'), cell('diameter', 'S4', 'four'),
            cell('reflux', 'S4', 'no reflux.')]], [ONE_PERFORATOR]), split).evaluation()
        self.assertEqual(row_lines(evaluation)[1],
                         'Vein and segment: Below knee; Diameter: four point two millimeters; Reflux: no reflux')


# --- D792 (3): MERGE-2 - a self-correction's kept words are the occurrence that FOLLOWS its corrected words ----------

from tests import dictation_note_support as ns  # noqa: E402 (beside the round-2 classes that use it)
from tests.test_dictation_checks import digest  # noqa: E402

# A table note (vein.duplex@3): "seven millimeters" said for row 1, then row 2's "four, I mean, seven millimeters"
KEPT_S3 = ('Great saphenous vein at the junction seven millimeters with reflux, above knee four, I mean, seven millimeters '
           'no reflux.')  # S3 [17-35]: row 1's "seven millimeters" 23-24, "four," 29, "I mean," 30-31, row 2's copy 32-33
KEPT_TEXTS = ONE[:2] + (KEPT_S3, ONE[4], ONE[5])


def kept_table_answer():
    sections = {'study': [[sentence('S1', ONE[0])]], 'deep': [[sentence('S2', ONE[1])]],
                'impression': [[sentence('S5', ONE[5])]]}
    return duplex_answer(KEPT_TEXTS, sections, [
        [cell('vein', 'S3', 'Great saphenous vein at the junction'), cell('diameter', 'S3', 'seven millimeters'),
         cell('reflux', 'S3', 'with reflux,')],
        [cell('vein', 'S3', 'above knee'), cell('diameter', 'S3', 'seven millimeters'), cell('reflux', 'S3', 'no reflux.')]],
        [[cell('perforator', 'S4', 'Perforator at the lower calf'), cell('diameter', 'S4', 'three millimeters'),
          cell('reflux', 'S4', 'with reflux.')]],
        set_aside=[aside('S3', 'four,', 'self_correction') | {'kept_as': [src('S3', 'seven millimeters')]},
                   aside('S3', 'I mean,')])


# A note without a table (lane N's PLAIN template): the same defect, on release 4.2 too
PROSE = 'A polyp of seven millimeters in the sigmoid colon and a polyp of four, I mean, seven millimeters in the rectum.'
# [0-20]: item 1's "seven millimeters" 3-4, "and" 9, "four," 13, "I mean," 14-15, item 2's copy 16-17


def prose_session(text=PROSE, findings=None, set_aside=None):
    findings = findings if findings is not None else [
        [ns.sentence(ns.src('S1', 'A polyp of seven millimeters in the sigmoid colon'))],
        [ns.sentence(ns.src('S1', 'a polyp of'), ns.src('S1', 'seven millimeters in the rectum.'))]]
    set_aside = set_aside if set_aside is not None else [
        ns.aside('S1', 'and'), ns.aside('S1', 'four,', why='self_correction', kept_as=[ns.src('S1', 'seven millimeters')]),
        ns.aside('S1', 'I mean,')]
    return ns.Session(ns.answer({'findings': findings}, set_aside=set_aside), [text])


def decided(work, start, end, choice, sentence_id=None):
    op = {'op': 'decide', 'start': start, 'end': end, 'choice': choice}
    if sentence_id:
        op['sentence'] = sentence_id
    return work.do(op)


class TheKeptWordsFollowTheCorrectionTests(AutomaticRowCheck, SimpleTestCase):
    """D792 (3), MERGE-2 (HIGH, and on release 4.2 too): a self-correction's kept words were located at the first
    occurrence any sentence printed, anywhere in the segment, and Keep this one replaced them in whichever sentence or
    row printed that - row 2's "four, I mean, seven millimeters" kept as "four," replaced ROW 1's dictated seven
    millimeters. Now the kept words are the occurrence that FOLLOWS the corrected words in their own segment (positions
    only, never meaning); when that occurrence is not printed the entry links nothing and keeps its other choices; and
    the page names where they print (its row and column, or the sentence's section and item)."""
    maxDiff = None

    def setUp(self):
        self.addCleanup(library._loaded.clear)

    def test_merge_2_in_a_table_the_kept_words_shown_are_row_2s_own_copy_and_no_act_replaces_them(self):
        """Moved to the lead's D800 (1): the link D792 (3) located - row 2's own copy (32, 33), never row 1's - now
        labels the entry and shows the kept words as words; no act replaces them (Keep this one, which replaced them, is
        removed: refused as a choice not offered), and Keep the printed one leaves both rows as dictated."""
        work = session(kept_table_answer(), KEPT_TEXTS)
        evaluation = work.evaluation()
        entry = next(each for each in evaluation.review()['not_in_note'] if each['words'] == 'four,')
        self.assertEqual((entry['kept_as'], entry['kept_as_words']), ([32, 33], 'seven millimeters'))
        # the lead's D811 (2): inside row 2's part - its row item's, no choice of its own
        self.assertEqual((entry['choices'], entry['within']), ([], f'left_out:{rows(evaluation)[1].id}'))
        self.assertEqual(work.refused({'op': 'decide', 'start': 29, 'end': 30, 'choice': 'keep_this_one'}), 'choice')
        kept = work.do(words_act(evaluation, 29, 30))
        self.assertEqual(row_lines(kept)[:2], [
            'Vein and segment: Great saphenous vein at the junction; Diameter: seven millimeters; Reflux: with reflux',
            'Vein and segment: above knee; Diameter: seven millimeters; Reflux: no reflux'])

    def test_merge_2_in_a_note_without_a_table_the_kept_words_shown_are_the_copy_said_after_the_correction(self):
        """The same link for every note (release 4.2 linked item 1's copy), moved to the lead's D800 (1): it shows item
        2's copy (16, 17); Keep this one is no choice; Keep the printed one prints both findings as dictated."""
        work = prose_session()
        evaluation = work.evaluation()
        self.assertEqual(ns.entry(evaluation, 13, 14).kept_as, (16, 17))
        self.assertEqual(evaluation.choices(ns.entry(evaluation, 13, 14)), ['put_back', 'leave_out'])
        kept = decided(work, 13, 14, 'leave_out')
        self.assertEqual(ns.texts_of(kept, 'findings'), ['1. A polyp of seven millimeters in the sigmoid colon.',
                                                         '2. A polyp of seven millimeters in the rectum.'])

    def test_no_occurrence_of_the_kept_words_printed_after_the_correction_links_nothing(self):
        """When no occurrence follows the corrected words in their segment and prints - the kept words said only
        before them, said after them but left out of the note, or named in another segment - the entry links nothing:
        no Keep this one, no kept words named; Put it back and Leave it out stay."""
        cases = {
            'said only before the correction': prose_session(
                'A polyp of seven millimeters, uh, four, in the rectum.',
                [[ns.sentence(ns.src('S1', 'A polyp of seven millimeters,'), ns.src('S1', 'in the rectum.'))]],
                [ns.aside('S1', 'uh,'), ns.aside('S1', 'four,', why='self_correction',
                                                 kept_as=[ns.src('S1', 'seven millimeters')])]),
            'said after the correction and left out of the note': prose_session(
                'A polyp of four, I mean, seven millimeters in the rectum.',
                [[ns.sentence(ns.src('S1', 'A polyp of'), ns.src('S1', 'in the rectum.'))]],
                [ns.aside('S1', 'four,', why='self_correction', kept_as=[ns.src('S1', 'seven millimeters')]),
                 ns.aside('S1', 'I mean,')]),
        }
        for name, work in cases.items():
            with self.subTest(name):
                evaluation = work.evaluation()
                entry = next(each for each in evaluation.review()['not_in_note'] if each['words'] == 'four,')
                self.assertEqual((entry['kept_as'], entry['kept_as_words']), ([], ''))
                self.assertEqual([choice['choice'] for choice in entry['choices']], ['put_back', 'leave_out'])
                self.assertEqual(work.refused({'op': 'decide', 'start': entry['start'], 'end': entry['end'],
                                               'choice': 'keep_this_one'}), 'choice')
        other = ns.Session(ns.answer({'findings': [[ns.sentence(ns.src('S1', 'A polyp of')),
                                                    ns.sentence(ns.src('S2', ''))]]},
                                     set_aside=[ns.aside('S1', 'four,', why='self_correction',
                                                         kept_as=[ns.src('S2', 'seven millimeters')]),
                                                ns.aside('S1', 'I mean,')]),
                           ['A polyp of four, I mean,', 'seven millimeters in the rectum.'])
        self.assertIsNone(ns.entry(other.evaluation(), 3, 4).kept_as, 'named in another segment')


# A self-correction whose kept words occur once, after the corrected words ("four, I mean, seven millimeters"): a note
# without a table, and a table note. Their compositions and review payloads in the three states the lead's D800 (1)
# leaves - as read, after Keep both (the first place offered) and after Keep the printed one - measured on 731cb2be9's
# code, before D800 (final-suite/logs/m2/probe-once-pins.log): D792 (3)'s four-state pins, measured on ad0b752ad,
# held a state Keep this one made, which no act makes now. The table note's pin MOVED with the lead's D811 (2) (lane B's
# B5): its correction is its row item's - the states it reaches are as read and his Keep the row as printed, and its
# review holds that item - measured at B5 by this test itself; the note without a table is pinned as it was. The table
# note's review pin MOVED again with the lead's D818 (lane B's B6): its row item's words (where words of another section
# go, what its own Delete the row leaves out), its open item's carried words and Delete words, its table sections'
# `starts_unread` ('' here) - measured at B6 by this test itself; its composition and the note without a table unchanged.
# The table note's pins MOVED with the lead's D957/D958 (release 4.5, the trim): its dictated cells and row lines print
# with no , ; : . at an item's end - re-measured by this test itself; the r45 build's repin probe showed the old pins
# measure release 4.4's print functions exactly and every changed string is its old self less those marks (or a
# digest of such text); the note without a table is pinned as it was, unchanged.
ONCE_PROSE = 'A polyp of four, I mean, seven millimeters was removed from the rectum.'  # "four," 3, "I mean," 4-5
ONCE_S3 = 'Great saphenous vein at the junction four, I mean, seven millimeters with reflux of three seconds.'
ONCE_PINS = {'a table': ('e52585360e4c91d2f1e9019c1a3721fa88dd37dc657c5052e20df04776502c83',
                         '39ef849da72844fceaa5731593c10ccad6c68829952671b30881d89fce34dbd8'),
             'without a table': ('0b260ecd3a113ed23e1868376c88f6c9714fc286e82db1e999154a633fcd2a9d',
                                 '5e2002aba682f5035f0bdaca85e9e1a228ad8b2a671c212cc650f33551202f44')}
# The note without a table whose kept words occur twice (PROSE), after Keep the printed one: 731cb2be9's composition,
# measured - the act D800 (1) leaves prints both findings as dictated, as it did before
TWICE_PINS = {'prose, the printed one kept': '846dbacb02bf7b903c4aa43287252e0c591f905e5fb55c87de06bb218e96e8ca'}


def once_sessions():
    """{name: (a fresh session's maker, the self-correction entry's [start, end))} of the two notes above."""
    texts = ONE[:2] + (ONCE_S3,) + ONE[3:]
    table = duplex_answer(texts, ONE_SECTIONS, [
        [cell('vein', 'S3', 'Great saphenous vein at the junction'), cell('diameter', 'S3', 'seven millimeters'),
         cell('reflux', 'S3', 'with reflux of three seconds.')],
        [cell('vein', 'S4', 'Below knee'), cell('diameter', 'S4', 'four point two millimeters'),
         cell('reflux', 'S4', 'no reflux.')]], [ONE_PERFORATOR],
        set_aside=[aside('S3', 'four,', 'self_correction') | {'kept_as': [src('S3', 'seven millimeters')]},
                   aside('S3', 'I mean,')])
    findings = [[ns.sentence(ns.src('S1', 'A polyp of'), ns.src('S1', 'seven millimeters was removed from the rectum.'))]]
    set_aside = [ns.aside('S1', 'four,', why='self_correction', kept_as=[ns.src('S1', 'seven millimeters')]),
                 ns.aside('S1', 'I mean,')]
    return {'without a table': (lambda: prose_session(ONCE_PROSE, findings, set_aside), (3, 4)),
            'a table': (lambda: session(table, texts), (23, 24))}


class AKeptWordSaidOnceIsByteIdenticalTests(AutomaticRowCheck, SimpleTestCase):
    """D792 (3)'s bound, moved to the lead's D800 (1): a self-correction whose kept words are said once, after the
    corrected words, composes and reviews byte for byte as on 731cb2be9 in every state its entry can reach now - as read,
    Keep both, Keep the printed one - but for the one choice D800 (1) removed (with_keep_this_one puts it back where it
    was offered, after holding it is gone); and the note whose kept words occur twice composes as before after Keep the
    printed one, pinned by name."""
    maxDiff = None

    def setUp(self):
        self.addCleanup(library._loaded.clear)

    def review_by_hand(self, evaluation):
        """The review payload less the two keys lane B's B2 adds (BUILD-PLAN 4.4), each held to its value for a note
        chosen by hand - the pins were measured on ad0b752ad, before the merge with B2 (as tests/test_dictation_checks.py
        measures B1's 4.2 pins) - and less a table section's `columns` (the lead's D796 (1): the boxes of his Add a row),
        held to the template's columns in their order; a section that is no table has none."""
        review = copy.deepcopy(evaluation.review())
        # the lead's D805 (B4): an entry inside a table row's stretch names that row (`within`) - in the table note, the
        # self-correction said inside row 1; none in the note without a table
        tabled = any(section['shape'] == checks.TABLE for section in evaluation.template.sections)
        for entry in review['not_in_note'] + review['used_and_set_aside']:
            within = entry.pop('within')
            # since the lead's D811 (2) `within` names the row item answering the entry (B4's row naming superseded)
            self.assertEqual(within, f'left_out:{rows(evaluation)[0].id}' if tabled and entry['words'] in ('four,', 'I mean,')
                             else '', entry['words'])
        self.assertEqual(review.pop('note_type'), {'title': evaluation.composition['template']['title'],
                                                   'print_title': evaluation.composition['template']['print_title'],
                                                   'choose_mode': 'doctor', 'chosen_by': 'doctor'})
        self.assertEqual((review['sign_box'].pop('note_type'), review['sign_box'].pop('printed_as')), ('', ''))
        for section in review['sections']:
            columns = section.pop('columns', None)
            shaped = evaluation.template.section[section['key']]
            self.assertEqual(columns, [{'key': key, 'title': title} for key, title in shaped['columns']]
                             if shaped['shape'] == checks.TABLE else None, section['key'])
        return review

    def unmarked(self, made):
        """``made`` (a composition or a review) less each table cell's `strong` - the lead's D958 (release 4.5): every
        cell names its bold run, and none here prints one ([]: this draft has no mark), so the pins measured before
        stand for everything else, byte for byte."""
        made = copy.deepcopy(made)
        cells = [cell for section in made.get('sections', ()) for block in section.get('blocks', ())
                 for cell in block.get('cells', ())] + [cell for line in made.get('lines', ())
                                                        if isinstance(line, dict) for cell in line.get('cells', ())]
        for cell in cells:
            self.assertEqual(cell.pop('strong'), [])
        return made

    def test_a_kept_word_said_once_after_the_correction_composes_and_reviews_as_before(self):
        measured = {}
        for name, (made, (start, end)) in once_sessions().items():
            states = [made().evaluation()]
            work = made()
            first = work.evaluation()
            item = next((item for item in first.open if item['kind'] == checks.LEFT_OUT and start in item['positions']),
                        None)
            if item is not None:  # D811 (2): the table note's correction is its row item's
                states.append(made().do({'op': checks.KEEP_PRINTED, 'part': item['part'], 'text': item['text']}))
            else:
                offer = next(each for each in first.review()['not_in_note'] if each['start'] == start)['offers'][0][
                    'sentence']
                for choice, sentence_id in (('put_back', offer), ('leave_out', None)):
                    states.append(decided(made(), start, end, choice, sentence_id))
            measured[name] = (digest([self.unmarked(state.composition) for state in states]),
                              digest([self.unmarked(with_keep_this_one(self.review_by_hand(state))) for state in states]))
        print('\nONCE_PINS measured:', measured)
        self.assertEqual(measured, ONCE_PINS)

    def test_the_twice_said_note_composes_as_before_after_keep_the_printed_one_and_takes_no_keep_this_one(self):
        work = prose_session()
        self.assertEqual(work.refused({'op': 'decide', 'start': 13, 'end': 14, 'choice': 'keep_this_one'}), 'choice')
        kept = decided(work, 13, 14, 'leave_out')
        self.assertEqual({'prose, the printed one kept': digest(kept.composition)}, TWICE_PINS)
