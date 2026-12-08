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
"""
import copy

from django.test import SimpleTestCase

from dictation import library
from dictation.note import checks
from tests import dictation_table_support as tables
from tests.test_dictation_checks import answered
from tests.test_dictation_line_check_principles import rows_checked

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


class TheRemovedActsEndTheirFindingsTests(SimpleTestCase):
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
        left_deep = evaluation.sections['deep'][1].sentences[0]
        self.assertEqual(offers_of(evaluation, 38, 48), [row_2_reflux.id, left_deep.id])
        self.assertEqual(unanswerable(evaluation), [])
        for offer in (row_2_reflux.id, left_deep.id):
            after = session(raw, LEGS).do({'op': 'decide', 'start': 38, 'end': 48, 'choice': 'put_back', 'sentence': offer})
            self.assertEqual((len(rows(after)), len(rows(after, 'perforators'))), (3, 1), 'no row is made')
            self.assertTrue(set(range(38, 48)) <= after.find_sentence(offer)[2].positions)

    def test_acts_3_d2_a_run_holding_two_rows_values_is_typed_into_both_cells(self):
        """ACTS-3 (D2): 'no reflux above knee' (row 1's reflux, then row 2's vein) left out as one run of one segment.
        Its Put it back offers 4.2's two places; his Leave it out, then Type it in row 1's empty Reflux and row 2's
        empty Vein cell, give both rows exactly as dictated."""
        texts = ONE[:2] + ('Great saphenous vein at the junction seven millimeters no reflux above knee four millimeters '
                           'reflux of three seconds.',) + ONE[4:]
        raw = duplex_answer(texts, ONE_SECTIONS, [
            [cell('vein', 'S3', 'Great saphenous vein at the junction'), cell('diameter', 'S3', 'seven millimeters')],
            [cell('diameter', 'S3', 'four millimeters'), cell('reflux', 'S3', 'reflux of three seconds.')]],
            [[cell('perforator', 'S4', 'Perforator at the lower calf'), cell('diameter', 'S4', 'three millimeters'),
              cell('reflux', 'S4', 'with reflux.')]])
        raw['sections'][2]['items'][0]['sentences'][0] = sentence('S5', texts[4])
        work = session(raw, texts)
        evaluation = work.evaluation()
        self.assertEqual(offers_of(evaluation, 25, 29), [cells_of(evaluation, 1, 'diameter')[0].id,
                                                          cells_of(evaluation, 2, 'diameter')[0].id])
        work.do({'op': 'decide', 'start': 25, 'end': 29, 'choice': 'leave_out'})
        row_1, row_2 = rows(work.evaluation())
        work.do(type_it(row_1, 'reflux', 'no reflux'))
        after = work.do(type_it(row_2, 'vein', 'above knee'))
        self.assertEqual(row_lines(after)[:2], [
            'Vein and segment: Great saphenous vein at the junction; Diameter: seven millimeters; Reflux: no reflux',
            'Vein and segment: above knee; Diameter: four millimeters; Reflux: reflux of three seconds.'])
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
                         'Vein and segment: Below knee; Diameter: four point two millimeters; Reflux: no reflux.')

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
        self.assertEqual(offers_of(evaluation, 32, 36), [vein.id, reflux.id])
        deleted = session(raw, ONE).do({'op': 'delete', 'sentence': diameter.id})  # the item's Delete it, at once
        self.assertEqual(next(entry for entry in deleted.review()['not_in_note'] if entry['start'] == 32)['decided'], False,
                         'the dictated words were never in the deleted sentence: still his to decide')
        typed = work.do(type_it(rows(evaluation)[1], 'diameter', 'four point two millimeters'))
        self.assertNotIn(f'n2:{diameter.id}', {item['id'] for item in typed.open})
        self.assertEqual([(each.kind, each.text) for each in cells_of(typed, 2, 'diameter')],
                         [(checks.TYPED, 'four point two millimeters')])
        work.do({'op': 'decide', 'start': 32, 'end': 36, 'choice': 'leave_out'})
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
        held = {sentence_id: evaluation.sentence_text(evaluation.find_sentence(sentence_id)[2])
                for sentence_id in evaluation.holds}
        self.assertEqual(set(held), {cells_of(evaluation, 2, 'vein')[0].id, cells_of(evaluation, 2, 'reflux')[0].id})
        after = work.do(type_it(rows(evaluation)[1], 'diameter', 'four point two millimeters'))
        self.assertEqual({sentence_id: after.sentence_text(after.find_sentence(sentence_id)[2]) for sentence_id in held}, held)
        self.assertEqual(set(after.holds), set(held), 'still held, its entry still undecided')
