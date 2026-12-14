"""The anchored row rule (the lead's D805, list-free per D807): THE ROW IS ONE STRETCH of a table section (lane B's B1;
made-up words only; no provider call). Plumbing on word positions only - no word list, no word class, nothing that reads
what a word means (D568, D679): meaning stays the row check's (Fable's) and the doctor's.

- (a) ANCHORS FIRST. Each row's first-column cell (with any opener the writer put there: BP-7, no heading rows) is its
  anchor, located before any other cell of its table as the longest chain of rows, in table order, whose anchors were
  said in spoken order (ties to the earliest; a name said twice takes the copy right before the row's values). A row
  outside that chain, or a row with dictated cells and no dictated anchor, breaks.
- (b) A ROW'S WINDOW runs from its anchor's first word to the first word of the next anchor in spoken order, or of
  anything printed outside the row, or to the end; it depends on the anchors alone.
- (c) A row's other cells are claimed ONLY inside its window (whole words, the first unclaimed copy); a cell whose words
  are not there is claimed nowhere, prints nothing until he answers, and the item says where its words were said.
- (d) A word printed by another row or by a sentence inside a row's stretch breaks the row; a set-aside or unclaimed
  word does not (each is its own must-act entry).
- (e) A row that breaks is ONE must-act item (a swap's two rows one item): Keep the row, Type (a cell), Delete (a cell),
  Delete the row - fixed words, no answer pre-selected.
- (f) Typed cells and added rows are never matched.
- (g) The claim order: every sentence that is no cell, and every set-aside entry, first, as release 4.2 claims them;
  then the anchors of every table; then the windows; then the cells - so a sentence never loses a word to a cell, and a
  cell never takes a word a sentence prints.

The named cases are the reference program's 29 (Fable 5.2's stretch_rule.py), ported to this model: each case's whole
dictation one segment, a heading's words the opener of the first row under it (BP-7: no heading rows - in 15a-15d the
side said in that row's anchor), the doctor's typed cell (case 17) his Edit after the draft. The rows each case breaks
are the list-free copy's (stretch_rule_nolists.py, D807) on these same inputs - run once and recorded in BUILD-LOG.md B4 -
but for the six the lead's D811 (1) changes (BOTH ROWS MARKED: a value traced to another row's window whose words sit
unprinted there marks that row too, in one item with the row that took them): 6 [2, 3, 4] -> [2, 3, 4, 5] (row 5 lost
its value to row 4), 7b and 7c [4] -> [3, 4] (row 3's 'reflux no.' / 'no.' given to row 4), 8b [3] -> [2, 3] (row 3's
diameter, said first, sits in row 2's part), 8c [4] -> [3, 4] (row 4's 'no reflux', said first, sits in row 3's part),
10a [1] -> [1, 5] (the go-back value sits in row 5's part). BUILD-LOG.md B5 records why.
"""
import copy

from django.test import SimpleTestCase

from dictation import library
from dictation.note import checks
from tests import dictation_table_support as tables
from tests.test_dictation_tables_repair2 import duplex_answer, row_lines, rows, sentence, session, unanswerable
from tests.dictation_table_support import AutomaticRowCheck  # D833 (B): (A) is tested with its gate on

cell, src = tables.cell, tables.source

BASE = ('right leg. great saphenous vein junction seven millimeters reflux yes. '
        'great saphenous vein thigh five millimeters reflux no. '
        'great saphenous vein knee four millimeters reflux no. '
        'small saphenous vein calf three millimeters reflux yes. '
        'femoral vein six millimeters reflux no.')
LEGS = ('right leg. great saphenous vein knee four millimeters reflux no. '
        'small saphenous vein calf three millimeters reflux no. '
        'left leg. great saphenous vein knee six millimeters reflux yes. '
        'small saphenous vein calf three millimeters reflux no.')
TOGETHER = BASE.replace('great saphenous vein thigh five millimeters reflux no. great saphenous vein knee four '
                        'millimeters reflux no.', 'great saphenous vein thigh and knee both four millimeters reflux no.')
GO_BACK = BASE.replace('junction seven millimeters', 'junction') + ' oh and the junction was seven millimeters.'
INTERLEAVED = ('right great saphenous vein knee four millimeters reflux no. '
               'left great saphenous vein knee four millimeters reflux yes. '
               'right small saphenous vein calf three millimeters reflux no. '
               'left small saphenous vein calf three millimeters reflux no.')


def base():
    """BASE's five rows as the writer gives them: the heading's words open row 1's Vein and segment (BP-7)."""
    return [{'vein': 'right leg. great saphenous vein junction', 'diameter': 'seven millimeters', 'reflux': 'reflux yes.'},
            {'vein': 'great saphenous vein thigh', 'diameter': 'five millimeters', 'reflux': 'reflux no.'},
            {'vein': 'great saphenous vein knee', 'diameter': 'four millimeters', 'reflux': 'reflux no.'},
            {'vein': 'small saphenous vein calf', 'diameter': 'three millimeters', 'reflux': 'reflux yes.'},
            {'vein': 'femoral vein', 'diameter': 'six millimeters', 'reflux': 'reflux no.'}]


def legs():
    return [{'vein': 'right leg. great saphenous vein knee', 'diameter': 'four millimeters', 'reflux': 'reflux no.'},
            {'vein': 'small saphenous vein calf', 'diameter': 'three millimeters', 'reflux': 'reflux no.'},
            {'vein': 'left leg. great saphenous vein knee', 'diameter': 'six millimeters', 'reflux': 'reflux yes.'},
            {'vein': 'small saphenous vein calf', 'diameter': 'three millimeters', 'reflux': 'reflux no.'}]


def swapped(rows_, first, second, column):
    rows_[first][column], rows_[second][column] = rows_[second][column], rows_[first][column]
    return rows_


def port(transcript, table_rows, *, sections=None, set_aside=()):
    """A ported case as the writer answers it in vein.duplex@3: the whole dictation one segment, S1; each row a dict
    {column: its words}, every cell citing S1; ``sections`` {section: [[sentence words, ...] an item, ...]} in S1."""
    made = {key: [[sentence('S1', words) for words in item] for item in items] for key, items in (sections or {}).items()}
    superficial = [[cell(column, 'S1', words) for column, words in row.items()] for row in table_rows]
    return duplex_answer((transcript,), made, superficial, set_aside=set_aside), (transcript,)


def stretch_items(evaluation):
    return [item for item in evaluation.open if item['kind'] == 'stretch']


def broken(evaluation, section='superficial'):
    """The rows the anchored row rule breaks: their places among the writer's rows (1-based, as stored)."""
    stored = [item.id for item in evaluation.sections[section] if item.row]
    hit = {row for item in stretch_items(evaluation) for row in item['rows']}
    return sorted(stored.index(row) + 1 for row in hit if row in stored)


def shown(evaluation, item_id):
    return next(item for item in evaluation.review()['items'] if item['id'] == item_id)


def cell_of(evaluation, row_number, column, section='superficial'):
    return [s for s in rows(evaluation, section)[row_number - 1].sentences if s.column == column][0]


def case_inputs():
    """(name, answer, texts, acts, expected broken rows) for each of the 29 named cases, ported (see the module)."""
    out = []

    def case(name, transcript, table_rows, expected, *, sections=None, set_aside=(), acts=()):
        raw, texts = port(transcript, table_rows, sections=sections, set_aside=set_aside)
        out.append((name, raw, texts, list(acts), expected))

    case('1 clean dictation', BASE, base(), [])
    case('2 swap diameters, rows 1 and 4', BASE, swapped(base(), 0, 3, 'diameter'), [1, 4])
    case('3 swap diameters, neighbours 2 and 3', BASE, swapped(base(), 1, 2, 'diameter'), [2, 3])
    case("4 swap of identical words ('reflux no' twice)", BASE, swapped(base(), 1, 2, 'reflux'), [])
    case('5 swap reflux yes/no, rows 2 and 4', BASE, swapped(base(), 1, 3, 'reflux'), [2, 4])
    skipped = base()
    skipped[1]['diameter'], skipped[2]['diameter'], skipped[3]['diameter'] = (
        'four millimeters', 'three millimeters', 'six millimeters')
    del skipped[4]['diameter']
    case('6 skipped diameter, column pulled up by one',
         BASE.replace('great saphenous vein thigh five millimeters', 'great saphenous vein thigh'), skipped, [2, 3, 4, 5])
    no_reflux = BASE.replace('small saphenous vein calf three millimeters reflux yes',
                             'small saphenous vein calf three millimeters')
    plain = base()
    del plain[3]['reflux']
    case('7a row with no reflux said, table correct', no_reflux, plain, [])
    slipped = base()
    slipped[3]['reflux'] = 'reflux no.'
    del slipped[2]['reflux']
    case("7b the row above's trailing 'reflux no' slips down a row", no_reflux, slipped, [3, 4])
    trailing = base()
    trailing[2]['reflux'], trailing[3]['reflux'] = 'reflux', 'no.'
    case("7c the original bug: a trailing 'no' attached to the next row", no_reflux, trailing, [3, 4])
    case('8a reflux said before diameter', BASE.replace('great saphenous vein knee four millimeters reflux no',
                                                       'great saphenous vein knee reflux no four millimeters'),
         [dict(row, reflux='reflux no') if at == 2 else row for at, row in enumerate(base())], [])
    case('8b diameter said before the vein name', BASE.replace('great saphenous vein knee four millimeters reflux no',
                                                              'four millimeters great saphenous vein knee reflux no'),
         base(), [2, 3])
    first = base()
    first[3]['reflux'] = 'no reflux'
    case("8c 'no reflux in the small saphenous vein...'",
         BASE.replace('small saphenous vein calf three millimeters reflux yes',
                      'no reflux in the small saphenous vein calf three millimeters'),
         [dict(row, diameter='three millimeters.') if at == 3 else row for at, row in enumerate(first)], [3, 4])
    corrected = base()
    corrected[2]['diameter'] = 'six millimeters'
    case("9 self-correction 'four, I mean, six millimeters'",
         BASE.replace('great saphenous vein knee four millimeters',
                      'great saphenous vein knee uh measures four i mean six millimeters'), corrected, [],
         set_aside=[{'segment': 'S1', 'words': 'uh', 'why': 'filler', 'kept_as': []},
                    {'segment': 'S1', 'words': 'measures four i mean', 'why': 'self_correction',
                     'kept_as': [src('S1', 'six millimeters')]}])
    qualified = base()
    qualified[2]['reflux'] = 'reflux.'
    case("9b qualifiers the writer left out of the cells ('about', 'mild')",
         BASE.replace('great saphenous vein knee four millimeters reflux no',
                      'great saphenous vein knee about four millimeters with mild reflux'), qualified, [])
    case('10a go-back value filled into the earlier row', GO_BACK, base(), [1, 5])
    unfilled = base()
    del unfilled[0]['diameter']
    case('10b go-back printed as a sentence under the table', GO_BACK, unfilled, [],
         sections={'superficial': [['oh and the junction was seven millimeters.']]})
    own_row = copy.deepcopy(unfilled) + [{'vein': 'junction', 'diameter': 'seven millimeters.'}]
    case('10c go-back printed as its own row where it was said', GO_BACK, own_row, [])
    merged = base()
    merged[2]['reflux'] = 'reflux yes.'
    del merged[3]
    case('11 two dictated rows merged into one', BASE, merged, [])
    twice = base()
    twice[4]['diameter'] = 'four millimeters'
    case('12 value said once, printed in two rows', BASE, twice, [5])
    traded = base()
    traded[0], traded[4] = traded[4], traded[0]
    case('13 two rows trade places in the table', BASE, traded, [1, 5])
    case('14 both legs interleaved, side said in every row', INTERLEAVED, [
        {'vein': 'right great saphenous vein knee', 'diameter': 'four millimeters', 'reflux': 'reflux no.'},
        {'vein': 'left great saphenous vein knee', 'diameter': 'four millimeters', 'reflux': 'reflux yes.'},
        {'vein': 'right small saphenous vein calf', 'diameter': 'three millimeters', 'reflux': 'reflux no.'},
        {'vein': 'left small saphenous vein calf', 'diameter': 'three millimeters', 'reflux': 'reflux no.'}], [])
    case('15a the same vein names under both legs (the side said in each leg first row)', LEGS, legs(), [])
    case('15b right and left knee diameters swapped', LEGS, swapped(legs(), 0, 2, 'diameter'), [1, 3])
    missing = legs()
    del missing[1]
    case('15c a dictated row is missing from the table', LEGS, missing, [])
    wrong_side = swapped(swapped(legs(), 0, 2, 'diameter'), 0, 2, 'reflux')
    case('15d the right and left knee rows under the wrong side', LEGS, wrong_side, [1, 3])
    case('16 remark said mid-row and printed as a sentence', BASE.replace(
        'great saphenous vein knee four millimeters', 'great saphenous vein knee the patient was standing four millimeters'),
        base(), [3], sections={'technique': [['the patient was standing']]})
    case("17 the doctor typed over a cell, repeating another row's words", BASE, base(), [],
         acts=[('edit', 3, 'diameter', 'six millimeters')])
    together = base()
    together[1] = {'vein': 'great saphenous vein thigh and knee both', 'diameter': 'four millimeters',
                   'reflux': 'reflux no.'}
    del together[2]
    case('18 one value for two segments, printed as ONE row naming both', TOGETHER, together, [])
    copied = base()
    copied[1] = {'vein': 'great saphenous vein thigh', 'diameter': 'four millimeters', 'reflux': 'reflux no.'}
    copied[2] = {'vein': 'knee', 'diameter': 'four millimeters', 'reflux': 'reflux no.'}
    case('19 the same value copied into two rows', TOGETHER, copied, [2])
    return out


def run_case(raw, texts, acts):
    work = session(raw, texts)
    for act, row_number, column, text in acts:
        target = cell_of(work.evaluation(), row_number, column)
        work.do({'op': act, 'sentence': target.id, 'text': text})
    return work, work.evaluation()


class TheNamedCasesTests(AutomaticRowCheck, SimpleTestCase):
    """The reference program's 29 named cases (stretch_rule.py), ported (see the module): each breaks exactly the rows
    the list-free copy breaks on the same inputs - swaps at distance 1 and far, an identical-word swap not flagged, a
    skipped measurement pulling a column up, the trailing 'no', value-first phrasing (the accepted cost, D805), the
    go-backs, merged rows (D807's known gap: no break), a value printed twice, rows trading places, both legs, a remark
    printed as a sentence mid-row, a typed cell never matched."""
    maxDiff = None

    def setUp(self):
        self.addCleanup(library._loaded.clear)

    def test_the_29_named_cases_row_items(self):
        """The lead's D811 (2), on the named cases: the rows whose part holds words left out of the note - each such row
        ONE row item (a traced value is its marked item's, never a row item too)."""
        expected = {'8c': [3], '9': [3], '9b': [3], '10a': [5], '10c': [5, 6], '11': [3], '12': [5], '15c': [1],
                    '19': [2, 3]}
        for name, raw, texts, acts, _broken in case_inputs():
            with self.subTest(name):
                _work, evaluation = run_case(raw, texts, acts)
                stored = [item.id for item in evaluation.sections['superficial'] if item.row]
                parts = [item['row'] for item in evaluation.open if item['kind'] == 'left_out']
                self.assertNotIn('', parts, 'no part before a first row here')
                self.assertEqual(sorted(stored.index(row) + 1 for row in parts), expected.get(name.split()[0], []))

    def test_the_29_named_cases_break_exactly_the_reference_rows(self):
        made = case_inputs()
        self.assertEqual(len(made), 29)
        for name, raw, texts, acts, expected in made:
            with self.subTest(name):
                _work, evaluation = run_case(raw, texts, acts)
                self.assertTrue(evaluation.readable, evaluation.reason)
                self.assertEqual(broken(evaluation), expected)
                self.assertEqual(unanswerable(evaluation), [], 'every must-act item has its own way out (FID-1)')

    def test_a_row_that_breaks_is_one_item_and_a_swaps_two_rows_are_one(self):
        """(e): a swap's two rows (each holding a value said with the other) are ONE item naming both; a row broken alone
        is one item; no item names a row twice."""
        made = {name.split()[0]: (raw, texts, acts) for name, raw, texts, acts, _ in case_inputs()}
        for name, pairs in (('2', [[1, 4]]), ('3', [[2, 3]]), ('5', [[2, 4]]), ('15b', [[1, 3]]), ('7c', [[3, 4]]),
                            ('12', [[5]]), ('13', [[1], [5]]), ('6', [[2, 3, 4, 5]])):
            with self.subTest(name):
                _work, evaluation = run_case(*made[name])
                stored = [item.id for item in evaluation.sections['superficial'] if item.row]
                self.assertEqual(sorted(sorted(stored.index(row) + 1 for row in item['rows'])
                                        for item in stretch_items(evaluation)), pairs)

    def test_typed_cells_and_added_rows_are_never_matched(self):
        """(f), case 17: his Edit typed another row's words over row 3's diameter - row 5 keeps its own, nothing breaks;
        and a row he adds, typed, is never matched whatever its words."""
        made = {name.split()[0]: (raw, texts, acts) for name, raw, texts, acts, _ in case_inputs()}
        work, evaluation = run_case(*made['17'])
        self.assertEqual((broken(evaluation), evaluation.sentence_text(cell_of(evaluation, 5, 'diameter'))),
                         ([], 'six millimeters'))
        added = work.do({'op': 'add_row', 'section': 'superficial', 'cells': [
            {'column': 'vein', 'text': 'great saphenous vein knee'}, {'column': 'diameter', 'text': 'seven millimeters'}]})
        self.assertEqual((broken(added), stretch_items(added)), ([], []))


# --- (g) the claim order -----------------------------------------------------------------------------------------------

# A made-up one-leg study: S1 the study, S2 rows 1-3 in one segment (row 2 says no diameter), S3 the impression
ORDER_TEXTS = ('Venous duplex of the left leg.',
               'great saphenous vein junction four millimeters reflux yes. mid thigh reflux no. '
               'below knee four millimeters reflux no.',
               'Other findings four millimeters cyst and four millimeters node.')


def order_answer(superficial, *, other_words='four millimeters cyst'):
    sections = {'study': [[sentence('S1', ORDER_TEXTS[0])]], 'other': [[sentence('S3', other_words)]]}
    return duplex_answer(ORDER_TEXTS, sections, superficial)


class TheClaimOrderTests(AutomaticRowCheck, SimpleTestCase):
    """(g): every sentence that is no cell and every set-aside entry claim first, exactly as release 4.2 claims them;
    then the anchors; then each cell inside its own row's window. So a sentence elsewhere never loses a word to a cell,
    a cell never takes a word a sentence prints, and a value said twice resolves to the copy said in its own row."""
    maxDiff = None

    def setUp(self):
        self.addCleanup(library._loaded.clear)

    def test_a_value_said_in_two_rows_resolves_to_the_copy_in_its_own_row(self):
        """D803's example: 'four millimeters' said in rows 1 and 3; the writer gave row 1 no diameter. Release 4.2's
        order gave row 3's cell the FIRST free copy - row 1's words - and left row 3's own unplaced; the window gives
        row 3 its own copy, and row 1's stays on the list where it was said."""
        superficial = [[cell('vein', 'S2', 'great saphenous vein junction'), cell('reflux', 'S2', 'reflux yes.')],
                       [cell('vein', 'S2', 'mid thigh'), cell('reflux', 'S2', 'reflux no.')],
                       [cell('vein', 'S2', 'below knee'), cell('diameter', 'S2', 'four millimeters'),
                        cell('reflux', 'S2', 'reflux no.')]]
        work = session(order_answer(superficial), ORDER_TEXTS)
        evaluation = work.evaluation()
        words = evaluation.transcript.words
        diameter = cell_of(evaluation, 3, 'diameter')
        self.assertEqual([words[p].text for p in sorted(diameter.positions)], ['four', 'millimeters'])
        self.assertTrue(min(diameter.positions) > min(cell_of(evaluation, 3, 'vein').positions), 'its own row\'s copy')
        self.assertEqual(broken(evaluation), [])
        listed = [entry for entry in evaluation.review()['not_in_note'] if entry['words'] == 'four millimeters']
        self.assertEqual(len(listed), 1, "row 1's diameter, on the list where it was said")
        self.assertTrue(listed[0]['start'] < min(cell_of(evaluation, 2, 'vein').positions))

    def test_a_sentence_after_the_tables_never_loses_its_copy_to_a_cell_outside_its_window(self):
        """Other findings (a section after the tables) cites 'four millimeters' said twice in S3; a cell of row 2 cites
        the same words in S3 - outside its window. Release 4.2's one order let the cell take the first copy and moved the
        sentence to the second; now the sentence keeps its first copy, the cell claims nothing and its row breaks."""
        superficial = [[cell('vein', 'S2', 'great saphenous vein junction'), cell('diameter', 'S2', 'four millimeters'),
                        cell('reflux', 'S2', 'reflux yes.')],
                       [cell('vein', 'S2', 'mid thigh'), cell('diameter', 'S3', 'four millimeters'),
                        cell('reflux', 'S2', 'reflux no.')],
                       [cell('vein', 'S2', 'below knee'), cell('diameter', 'S2', 'four millimeters'),
                        cell('reflux', 'S2', 'reflux no.')]]
        raw = order_answer(superficial)
        raw['sections'][1]['items'][0]['sentences'][0] = sentence('S3', 'four millimeters')
        work = session(raw, ORDER_TEXTS)
        evaluation = work.evaluation()
        other = evaluation.sections['other'][0].sentences[0]
        first_copy = evaluation.transcript.segment_words[2][2].position  # S3's first "four"
        self.assertEqual(sorted(other.positions), [first_copy, first_copy + 1])
        self.assertEqual(cell_of(evaluation, 2, 'diameter').positions, set())
        self.assertEqual(broken(evaluation), [2])
        self.assertNotIn('used_twice', {item['kind'] for item in evaluation.open})

    def test_a_cell_never_takes_a_word_a_sentence_prints(self):
        """Row 2's diameter cites the words Other findings prints: release 4.2 printed them twice (used twice); now the
        cell claims nothing, its row breaks, the item says the words print only where the note already prints them, and
        Keep the row is not offered."""
        superficial = [[cell('vein', 'S2', 'great saphenous vein junction'), cell('diameter', 'S2', 'four millimeters'),
                        cell('reflux', 'S2', 'reflux yes.')],
                       [cell('vein', 'S2', 'mid thigh'), cell('diameter', 'S3', 'four millimeters cyst'),
                        cell('reflux', 'S2', 'reflux no.')],
                       [cell('vein', 'S2', 'below knee'), cell('diameter', 'S2', 'four millimeters'),
                        cell('reflux', 'S2', 'reflux no.')]]
        work = session(order_answer(superficial), ORDER_TEXTS)
        evaluation = work.evaluation()
        self.assertEqual(cell_of(evaluation, 2, 'diameter').positions, set())
        self.assertEqual(broken(evaluation), [2])
        self.assertFalse([p for p, ids in evaluation.printed.items() if len(ids) > 1], 'no word printed twice')
        item = shown(evaluation, stretch_items(evaluation)[0]['id'])
        self.assertIn("Diameter 'four millimeters cyst' was said only where the note already prints it, in Other "
                      'findings.', item['detail'])
        self.assertNotIn(checks.KEEP_STRETCH, [choice['op']['op'] for choice in item['choices']])


# --- (e) the item: its words and its answers -------------------------------------------------------------------------

def single(name):
    raw, texts, acts = {n.split()[0]: (r, t, a) for n, r, t, a, _ in case_inputs()}[name]
    return session(raw, texts)


def holders_decided(work, sentence_ids):
    """Each undecided entry holding one of ``sentence_ids`` decided Leave it out first - as the page asks a held
    sentence's holders before its Delete (V1-D-20 point 4; the item lists its rows' cells): the state after."""
    evaluation = work.evaluation()
    for _ in range(50):
        held = {entry for sentence_id in sentence_ids for entry in evaluation.holds.get(sentence_id, ())}
        review = evaluation.review()
        entry = next((each for each in review['not_in_note'] + review['used_and_set_aside']
                      if each['id'] in held and not each['decided']), None)
        if entry is None:
            return evaluation
        evaluation = work.do({'op': 'decide', 'start': entry['start'], 'end': entry['end'], 'choice': 'leave_out'})
    raise AssertionError('the holders do not end')


class TheItemTests(AutomaticRowCheck, SimpleTestCase):
    """(e): one must-act item for a row that breaks - it names the row and the cell, quotes the dictation from the row's
    anchor to the next, says where the value was said and what will print; Keep the row (a recorded override tied to the
    row's exact content), Type (typed, never matched), Delete (its words back on the list where they were said),
    Delete the row (the item says what stops printing); no answer pre-selected. Fixed words, pinned."""
    maxDiff = None

    def setUp(self):
        self.addCleanup(library._loaded.clear)

    def test_7c_the_items_words_and_choices_are_these(self):
        """7c (the original bug: a trailing 'no' attached to the next row): row 4 holds row 3's 'no.', which sits unprinted
        in row 3's part - the lead's D811 (1): ONE item for both rows, each row's words and answers (B4 named row 4
        alone). Fixed words, pinned."""
        work = single('7c')
        evaluation = work.evaluation()
        (opened,) = stretch_items(evaluation)
        row_3, row_4 = rows(evaluation)[2], rows(evaluation)[3]
        item = shown(evaluation, opened['id'])
        self.assertEqual((item['id'], item['label']), (f'stretch:{row_3.id}+{row_4.id}', checks.STRETCH_GROUP_LABEL))
        self.assertEqual(item['label'], "A value said in one of these rows' part of your dictation was given to another "
                                        'of them.')
        self.assertEqual(item['detail'], (
            "Superficial veins, row 3: you dictated 'great saphenous vein knee four millimeters reflux no.'. "
            "Its part of your dictation holds 'no.', which the note writer gave to Superficial veins, row 4. "
            "It prints now: 'Vein and segment: great saphenous vein knee; Diameter: four millimeters; Reflux: reflux'. "
            "Keep the row prints: 'Vein and segment: great saphenous vein knee; Diameter: four millimeters; Reflux: "
            "reflux'. "
            "Delete the row takes 'Vein and segment: great saphenous vein knee; Diameter: four millimeters; Reflux: "
            "reflux' out of the note. "
            "Superficial veins, row 4: you dictated 'small saphenous vein calf three millimeters.'. "
            "Reflux 'no.' was said with Superficial veins, row 3. "
            "It prints now: 'Vein and segment: small saphenous vein calf; Diameter: three millimeters.'. "
            "Keep the row prints: 'Vein and segment: small saphenous vein calf; Diameter: three millimeters.; Reflux: "
            "no.'. "
            "Delete the row takes 'Vein and segment: small saphenous vein calf; Diameter: three millimeters.' out of the "
            "note."))
        reflux_3, reflux_4 = cell_of(evaluation, 3, 'reflux'), cell_of(evaluation, 4, 'reflux')
        self.assertEqual([(choice['label'], choice['text'], choice['op']) for choice in item['choices']], [
            ('Keep Superficial veins, row 3', '', {'op': 'keep_stretch', 'row': row_3.id, 'text': (
                'Vein and segment: great saphenous vein knee; Diameter: four millimeters; Reflux: reflux')}),
            ('Type Superficial veins, row 3, Reflux', 'text', {'op': 'edit', 'sentence': reflux_3.id}),
            ('Delete Superficial veins, row 3', '', {'op': 'delete_item', 'item': row_3.id}),
            ('Keep Superficial veins, row 4', '', {'op': 'keep_stretch', 'row': row_4.id, 'text': (
                'Vein and segment: small saphenous vein calf; Diameter: three millimeters.; Reflux: no.')}),
            ('Type Superficial veins, row 4, Reflux', 'text', {'op': 'type_cell', 'item': row_4.id, 'column': 'reflux'}),
            ('Delete Superficial veins, row 4, Reflux', '', {'op': 'delete', 'sentence': reflux_4.id}),
            ('Delete Superficial veins, row 4', '', {'op': 'delete_item', 'item': row_4.id})])
        self.assertEqual(len({choice['choice'] for choice in item['choices']}), 7, 'each choice its own id')
        self.assertNotIn('default', str(item), 'no answer pre-selected')

    def test_2_a_swaps_two_rows_are_one_item_with_each_rows_answers(self):
        work = single('2')
        evaluation = work.evaluation()
        (opened,) = stretch_items(evaluation)
        item = shown(evaluation, opened['id'])
        self.assertEqual(item['label'], "These two rows each hold a value said with the other row.")
        self.assertEqual([choice['label'] for choice in item['choices']], [
            'Keep Superficial veins, row 1', 'Type Superficial veins, row 1, Diameter',
            'Delete Superficial veins, row 1, Diameter', 'Delete Superficial veins, row 1',
            'Keep Superficial veins, row 4', 'Type Superficial veins, row 4, Diameter',
            'Delete Superficial veins, row 4, Diameter', 'Delete Superficial veins, row 4'])
        self.assertIn("Diameter 'three millimeters' was said with Superficial veins, row 4.", item['detail'])
        self.assertIn("Diameter 'seven millimeters' was said with Superficial veins, row 1.", item['detail'])

    def test_keep_the_row_claims_the_words_where_they_were_said_and_holds_only_that_exact_row(self):
        """Keep the row (10a): row 1's diameter, said after the femoral row, is claimed where it was said and prints in
        row 1; row 1's part of the item is answered and nothing else changes - but the femoral row, whose part held the
        words (the lead's D811 (1): one item with row 1), stays marked until its own answer; then any change of row 1 -
        his Edit of its Reflux - reopens it, and Keep the row is offered again for the row as it now reads."""
        work = single('10a')
        before = work.evaluation()
        item = shown(before, stretch_items(before)[0]['id'])
        keep = next(choice['op'] for choice in item['choices'] if choice['op']['op'] == checks.KEEP_STRETCH)
        self.assertEqual(keep['row'], rows(before)[0].id)
        others = {s.id: before.sentence_text(s) for row in rows(before)[1:] for s in row.sentences}
        kept = work.do(keep)
        self.assertEqual(broken(kept), [5], "the femoral row: its part's words print in row 1 now")
        self.assertEqual(row_lines(kept)[0], keep['text'])
        self.assertEqual(kept.sentence_text(cell_of(kept, 1, 'diameter')), 'seven millimeters.')
        self.assertEqual({s.id: kept.sentence_text(s) for row in rows(kept)[1:] for s in row.sentences}, others)
        self.assertEqual(work.refused(keep), 'missing', 'pressed twice: row 1 is answered')
        changed = work.do({'op': 'edit', 'sentence': cell_of(kept, 1, 'reflux').id, 'text': 'reflux yes'})
        self.assertEqual(broken(changed), [1, 5], 'a change of the kept row reopens it')
        again = shown(changed, stretch_items(changed)[0]['id'])
        self.assertIn(checks.KEEP_STRETCH, [choice['op']['op'] for choice in again['choices']])

    def test_keep_the_row_is_not_offered_when_the_words_print_in_another_row(self):
        """12: row 5's diameter was said once and prints in row 3 - Keep would print it twice: not offered, and refused
        if sent; Type, Delete and Delete the row answer it."""
        work = single('12')
        evaluation = work.evaluation()
        item = shown(evaluation, stretch_items(evaluation)[0]['id'])
        self.assertEqual([choice['label'] for choice in item['choices']], ['Type Diameter', 'Delete Diameter',
                                                                            'Delete the row'])
        self.assertIn("Diameter 'four millimeters' was said only where the note already prints it, in Superficial veins, "
                      'row 3, Diameter.', item['detail'])
        row_5 = rows(evaluation)[4]
        self.assertEqual(work.refused({'op': checks.KEEP_STRETCH, 'row': row_5.id, 'text': row_lines(evaluation)[4]}),
                         'choice')

    def test_type_delete_and_delete_the_row_each_answer_it(self):
        """7c (the trailing 'no' given to the next row): his typed value in the broken cell is never matched and answers
        it; Delete leaves its words on the list where they were said; Delete the row takes the row out; and each act
        changes no other row's printed words."""
        for answer in ('type', 'delete', 'delete_row'):
            with self.subTest(answer):
                work = single('7c')
                evaluation = work.evaluation()
                row_4 = rows(evaluation)[3]
                reflux = cell_of(evaluation, 4, 'reflux')
                others = {s.id: evaluation.sentence_text(s) for row in rows(evaluation) if row.id != row_4.id
                          for s in row.sentences}
                if answer == 'type':
                    after = work.do({'op': 'type_cell', 'item': row_4.id, 'column': 'reflux', 'text': 'no reflux'})
                    self.assertEqual(after.sentence_text(cell_of(after, 4, 'reflux')), 'no reflux')
                elif answer == 'delete':
                    after = work.do({'op': 'delete', 'sentence': reflux.id})
                    listed = [entry for entry in after.review()['not_in_note'] if entry['words'] == 'no.']
                    self.assertEqual(len(listed), 1, 'its words on the list where they were said')
                else:
                    holders_decided(work, [s.id for s in row_4.sentences])  # the page asks them first
                    after = work.do({'op': 'delete_item', 'item': row_4.id})
                    self.assertNotIn(row_4.id, [row.id for row in rows(after)])
                self.assertEqual(stretch_items(after), [])
                self.assertEqual({s.id: after.sentence_text(s) for row in rows(after) if row.id != row_4.id
                                  for s in row.sentences}, others)

    def test_an_out_of_order_row_prints_nothing_until_he_answers_and_keep_places_it_where_said(self):
        """13: rows 1 and 5 trade places in the table - outside the chain, each prints nothing (its words stay on the
        list), its item says it was said out of order; his Keep the row claims its words where they were said."""
        work = single('13')
        evaluation = work.evaluation()
        self.assertEqual(broken(evaluation), [1, 5])
        self.assertEqual([evaluation.sentence_text(s) for s in rows(evaluation)[0].sentences], ['', '', ''])
        first = next(item for item in stretch_items(evaluation) if rows(evaluation)[0].id in item['rows'])
        item = shown(evaluation, first['id'])
        self.assertIn("its Vein and segment could not be placed in the order of this table's rows.", item['detail'])
        self.assertIn('It prints nothing now.', item['detail'])
        keep = next(choice['op'] for choice in item['choices'] if choice['op']['op'] == checks.KEEP_STRETCH)
        kept = work.do(keep)
        self.assertEqual(broken(kept), [5])
        self.assertEqual(row_lines(kept)[0], 'Vein and segment: femoral vein; Diameter: six millimeters; Reflux: reflux no.')

    def test_an_out_of_order_rows_item_never_says_its_own_words_were_said_with_another_row(self):
        """13, the item's words (B4's attack): a row that could not be placed was said in its own part, which the item
        quotes - its words are not "said with" the placed row whose part they happen to fall in (the femoral row, said
        last, falls in the calf row's part; the junction row, said first, before any placed row's), nor "outside any
        row". Only a word of it said outside its own part gets a line of its own."""
        evaluation = single('13').evaluation()
        details = {item['rows'][0]: shown(evaluation, item['id'])['detail'] for item in stretch_items(evaluation)}
        femoral, junction = rows(evaluation)[0].id, rows(evaluation)[4].id
        self.assertEqual(details[femoral], (
            "Superficial veins, a row that prints nothing now: its Vein and segment could not be placed in the order of "
            "this table's rows. You dictated 'femoral vein six millimeters reflux no.'. It prints nothing now. Keep the "
            "row prints: 'Vein and segment: femoral vein; Diameter: six millimeters; Reflux: reflux no.'. Delete the row "
            "takes nothing out of the note."))
        self.assertEqual(details[junction], (
            "Superficial veins, a row that prints nothing now: its Vein and segment could not be placed in the order of "
            "this table's rows. You dictated 'right leg. great saphenous vein junction seven millimeters reflux yes.'. It "
            "prints nothing now. Keep the row prints: 'Vein and segment: right leg. great saphenous vein junction; "
            "Diameter: seven millimeters; Reflux: reflux yes.'. Delete the row takes nothing out of the note."))
        # the control: the femoral row given the junction's 'reflux yes.' - said outside its own part - keeps that line
        traded = base()
        traded[0], traded[4] = traded[4], traded[0]
        traded[0]['reflux'] = 'reflux yes.'
        evaluation = session(*port(BASE, traded)).evaluation()
        item = next(item for item in stretch_items(evaluation) if rows(evaluation)[0].id in item['rows'])
        detail = shown(evaluation, item['id'])['detail']
        self.assertIn("Reflux 'reflux yes.' was said outside any row.", detail)
        self.assertNotIn("'femoral vein' was said", detail)
        self.assertNotIn("'six millimeters' was said", detail)

    def test_keep_the_row_of_an_unplaced_row_claims_the_copy_said_in_its_own_part(self):
        """(e) "claims the words where said", for rows that could not be placed (B4's attack): the rows given in the
        reverse of the order he said them - only the femoral row, said first, is placed; the four others break, and
        'reflux no.' and 'reflux yes.' are each said in more than one of their parts. Each item says nothing of where its
        own words were said (they are in its quoted part), and each Keep the row claims the copy said in that row's own
        part - never an identical copy said for another row - so after his four Keeps every row prints from its own
        part, nothing breaks, and nothing is left on the list."""
        spoken = ('femoral vein six millimeters reflux no. small saphenous vein calf three millimeters reflux yes. '
                  'great saphenous vein knee four millimeters reflux no. great saphenous vein thigh five millimeters '
                  'reflux no. right leg. great saphenous vein junction seven millimeters reflux yes.')
        work = session(*port(spoken, base()))
        evaluation = work.evaluation()
        self.assertEqual(broken(evaluation), [1, 2, 3, 4])
        for item in stretch_items(evaluation):
            self.assertNotIn('was said', shown(evaluation, item['id'])['detail'])
        parts = {0: range(30, 40), 1: range(22, 30), 2: range(14, 22), 3: range(6, 14)}  # junction, thigh, knee, calf
        for place in (0, 1, 2, 3):
            row_id = rows(evaluation)[place].id
            keep = next(choice['op'] for item in stretch_items(evaluation) for choice in shown(evaluation, item['id'])[
                'choices'] if choice['op'].get('op') == checks.KEEP_STRETCH and choice['op']['row'] == row_id)
            evaluation = work.do(keep)
            row = next(item for item in rows(evaluation) if item.id == row_id)
            self.assertEqual(set().union(*(s.positions for s in row.sentences)), set(parts[place]), place)
        self.assertEqual(broken(evaluation), [])
        self.assertEqual(evaluation.review()['not_in_note'], [])
        self.assertEqual(row_lines(evaluation), [
            'Vein and segment: right leg. great saphenous vein junction; Diameter: seven millimeters; Reflux: reflux yes.',
            'Vein and segment: great saphenous vein thigh; Diameter: five millimeters; Reflux: reflux no.',
            'Vein and segment: great saphenous vein knee; Diameter: four millimeters; Reflux: reflux no.',
            'Vein and segment: small saphenous vein calf; Diameter: three millimeters; Reflux: reflux yes.',
            'Vein and segment: femoral vein; Diameter: six millimeters; Reflux: reflux no.'])

    def test_keep_the_row_claims_its_own_parts_copy_before_one_said_for_another_row(self):
        """(e) "where said" first (B4's attack): row 1's 'reflux no.' was also given to a sentence, which claims first -
        row 1's Reflux claims nothing and the row breaks. He deletes that sentence (its words are his delete's now) and
        keeps row 1: the Keep claims the 'reflux no.' said in row 1's own part - not the identical words said in row 2's
        part, which the writer left out of row 2 and which stay on the list for him to decide."""
        spoken = ('right leg. great saphenous vein junction seven millimeters reflux no. '
                  'great saphenous vein thigh five millimeters reflux no.')
        made = base()[:2]
        made[0]['reflux'] = 'reflux no.'
        del made[1]['reflux']
        work = session(*port(spoken, made, sections={'deep': [['reflux no.']]}))
        evaluation = work.evaluation()
        deep = evaluation.sections['deep'][0].sentences[0]
        # D811 (1): row 1's Reflux is traced to the copy said in row 2's part, unprinted there - row 2 is marked too
        self.assertEqual((deep.positions, broken(evaluation)), ({8, 9}, [1, 2]))
        evaluation = work.do({'op': 'delete', 'sentence': deep.id})
        row_id = rows(evaluation)[0].id
        keep = next(choice['op'] for item in stretch_items(evaluation) for choice in shown(evaluation, item['id'])[
            'choices'] if choice['op'].get('op') == checks.KEEP_STRETCH and choice['op']['row'] == row_id)
        evaluation = work.do(keep)
        self.assertEqual(cell_of(evaluation, 1, 'reflux').positions, {8, 9})
        self.assertEqual([(entry['start'], entry['end'], entry['words']) for entry in evaluation.review()['not_in_note']],
                         [(16, 18, 'reflux no.')])
        self.assertEqual(broken(evaluation), [])

    def test_keep_the_row_claims_the_copy_the_writer_set_aside_last(self):
        """(e), the last tie of the copy his Keep claims (B4's mutant mz19 survived without it): two copies said in the
        row's own part, neither his edits took out - the first set aside by the writer as a repetition, the second
        claimed by nothing. A sentence said right after the anchor ends row 1's window, so its values claim nothing and
        the row breaks; his Keep claims the copy the writer did not set aside, and the repetition stays his to decide."""
        spoken = ('right leg. great saphenous vein junction the study was limited seven millimeters seven millimeters '
                  'reflux yes. great saphenous vein thigh five millimeters reflux no.')
        made = base()[:2]
        made[0]['diameter'] = 'seven millimeters'
        work = session(*port(spoken, made, sections={'technique': [['the study was limited']]}, set_aside=(
            {'segment': 'S1', 'words': 'seven millimeters', 'why': 'repetition',
             'kept_as': [src('S1', 'seven millimeters')]},)))
        evaluation = work.evaluation()
        self.assertEqual(broken(evaluation), [1])
        row_id = rows(evaluation)[0].id
        keep = next(choice['op'] for item in stretch_items(evaluation) for choice in shown(evaluation, item['id'])[
            'choices'] if choice['op'].get('op') == checks.KEEP_STRETCH and choice['op']['row'] == row_id)
        evaluation = work.do(keep)
        self.assertEqual(cell_of(evaluation, 1, 'diameter').positions, {12, 13})
        self.assertEqual([(entry['start'], entry['end'], entry['reason']) for entry in
                          evaluation.review()['not_in_note']], [(10, 12, 'repetition')])
        self.assertEqual(broken(evaluation), [])

    def test_a_word_a_sentence_prints_inside_a_rows_stretch_breaks_it_and_a_set_aside_one_does_not(self):
        """(d): a remark printed by another section's sentence inside the knee row's stretch breaks it (case 16); a
        filler set aside, a self-correction set aside, and words nothing claims inside a stretch do not (cases 9, 9b) -
        each is its own must-act entry, named by its row."""
        sixteen = single('16').evaluation()
        self.assertEqual(broken(sixteen), [3])
        # (b): the remark's first word ends the knee row's window - its values, said after it, claim nothing (they
        # print nowhere until he answers) and the item says where they were said
        self.assertEqual([sixteen.sentence_text(cell_of(sixteen, 3, column)) for column in ('vein', 'diameter', 'reflux')],
                         ['great saphenous vein knee', '', ''])
        self.assertIn("Diameter 'four millimeters' was said in this row's part of your dictation, but after words the note "
                      'prints elsewhere.', shown(sixteen, stretch_items(sixteen)[0]['id'])['detail'])
        for name in ('9', '9b'):
            with self.subTest(name):
                evaluation = single(name).evaluation()
                self.assertEqual(broken(evaluation), [])
                self.assertTrue([entry for entry in evaluation.review()['not_in_note'] if not entry['decided']])

    def test_every_act_on_a_broken_row_leaves_every_other_rows_words_byte_identical(self):
        """(f): Keep, Type, Delete and Delete the row of the swap's rows (2) change no other row's printed words."""
        work = single('2')
        evaluation = work.evaluation()
        item = shown(evaluation, stretch_items(evaluation)[0]['id'])
        for choice in item['choices']:
            with self.subTest(choice['label']):
                again = single('2')
                op = dict(choice['op'], **({choice['text']: 'typed value'} if choice['text'] else {}))
                if op['op'] != checks.KEEP_STRETCH:  # the page asks the holders of the item's cells first
                    holders_decided(again, item['sentences'])
                before = again.evaluation()
                after = again.do(op)
                named = {op.get('row'), op.get('item'), next((row.id for row in rows(before)
                                                             for s in row.sentences if s.id == op.get('sentence')), None)}
                self.assertEqual({s.id: after.sentence_text(s) for row in rows(after) if row.id not in named
                                  for s in row.sentences},
                                 {s.id: before.sentence_text(s) for row in rows(before) if row.id not in named
                                  for s in row.sentences})


class ANoteWithoutATableTests(AutomaticRowCheck, SimpleTestCase):
    """(h): the rule reads tables only - a note without a table claims, composes and reviews exactly as before
    (tests/test_dictation_checks.py COMPOSITION_PINS hold the 28 replayed drafts; BUILD-LOG.md B4 records the
    differential against 6e4c77b5c); here, a sentence of a note without a table is never touched by a table rule."""

    def test_no_item_of_the_rule_and_no_window_in_a_note_without_a_table(self):
        from tests.test_dictation_checks import FixedSession, fixed_answers
        library._loaded.clear()
        self.addCleanup(library._loaded.clear)
        for name, fixed in fixed_answers():
            with self.subTest(name):
                evaluation = FixedSession(fixed).evaluation()
                self.assertEqual([item for item in evaluation.open if item['kind'] == 'stretch'], [])
                self.assertEqual(evaluation.windows, {})
# --- (a), (c), (d), (e): the edges each rule holds ---------------------------------------------------------------------

def segmented(texts, table_rows, **changes):
    """A writer's answer over several segments: ``table_rows`` [[(column, segment, words)...]...]."""
    superficial = [[cell(column, segment, words) for column, segment, words in row] for row in table_rows]
    return duplex_answer(tuple(texts), changes.pop('sections', {}), superficial, **changes)


class TheRulesEdgesTests(AutomaticRowCheck, SimpleTestCase):
    """Each rule of the anchored row rule at its edge: a name said twice takes the copy right before its row's values
    (a); a cell's words are looked for by position in its row's window, the segment its source names first, then any
    segment of the window, so the same words given with another row's segment are its own row's (c) and a swap of
    identical words does not flag; his Keep of a row claiming a word inside another row's stretch breaks that row (d);
    an entry inside a row's stretch names that row (d); the item and its act hold to lane A's contract (e)."""
    maxDiff = None

    def setUp(self):
        self.addCleanup(library._loaded.clear)

    def test_a_name_said_twice_takes_the_copy_right_before_its_rows_values(self):
        """'great saphenous vein knee' said twice in a row (a repetition the writer set aside): the chain alone would
        place the anchor on the first copy; the copy right before the row's values is taken, and the first stays the
        writer's set-aside entry - not printed, not used twice."""
        text = BASE.replace('great saphenous vein knee four', 'great saphenous vein knee great saphenous vein knee four')
        raw, texts = port(text, base(), set_aside=[{'segment': 'S1', 'words': 'great saphenous vein knee', 'why': 'repetition',
                                                   'kept_as': [src('S1', 'great saphenous vein knee')]}])
        evaluation = session(raw, texts).evaluation()
        words = evaluation.transcript.words
        knee = [w.position for w in words if w.key == 'knee']
        self.assertEqual(len(knee), 2)
        self.assertIn(knee[1], cell_of(evaluation, 3, 'vein').positions, 'the copy right before its values')
        self.assertNotIn(knee[0], evaluation.printed)
        self.assertEqual(broken(evaluation), [])
        self.assertNotIn('used_twice', {item['kind'] for item in evaluation.open})

    def test_the_same_words_given_with_another_rows_segment_are_its_own_rows_and_a_swap_of_identical_words_flags_nothing(self):
        """Each row said in a segment of its own: the writer swapped two identical reflux values between rows 2 and 3,
        each citing the other's segment - the same words stand in each row's own window, so each prints its own and
        nothing breaks (D805 (c): a cell is placed by position, never by the segment it names alone). The same swap of
        different words breaks both rows."""
        texts = ('right leg. great saphenous vein junction seven millimeters reflux yes.',
                 'great saphenous vein thigh five millimeters reflux no.', 'great saphenous vein knee four millimeters reflux no.',
                 'femoral vein six millimeters reflux yes.')

        def rows_(swap):
            reflux = {2: 'S3', 3: 'S2'} if swap else {2: 'S2', 3: 'S3'}
            return [[('vein', 'S1', 'right leg. great saphenous vein junction'), ('diameter', 'S1', 'seven millimeters'),
                     ('reflux', 'S1', 'reflux yes.')],
                    [('vein', 'S2', 'great saphenous vein thigh'), ('diameter', 'S2', 'five millimeters'),
                     ('reflux', reflux[2], 'reflux no.')],
                    [('vein', 'S3', 'great saphenous vein knee'), ('diameter', 'S3', 'four millimeters'),
                     ('reflux', reflux[3], 'reflux no.')],
                    [('vein', 'S4', 'femoral vein'), ('diameter', 'S4', 'six millimeters'), ('reflux', 'S4', 'reflux yes.')]]
        for swap in (False, True):
            with self.subTest(swap=swap):
                evaluation = session(segmented(texts, rows_(swap)), texts).evaluation()
                self.assertEqual(broken(evaluation), [])
                for row in (2, 3):
                    reflux = cell_of(evaluation, row, 'reflux')
                    self.assertEqual(evaluation.transcript.words[min(reflux.positions)].segment, row - 1, 'its own row')
        different = rows_(False)
        different[1][2], different[3][2] = ('reflux', 'S4', 'reflux yes.'), ('reflux', 'S2', 'reflux no.')
        self.assertEqual(broken(session(segmented(texts, different), texts).evaluation()), [2, 4])

    def test_his_keep_of_a_row_claiming_a_word_inside_another_rows_stretch_breaks_that_row(self):
        """Row 1 given row 3's 'four millimeters' (row 3 given no diameter: its value said and left out inside its
        stretch): row 1 breaks, and - the lead's D811 (1) - row 3 is marked with it, one item. His Keep of row 1 claims
        the words where they were said - inside row 3's stretch - so row 3 breaks still (a word another row prints inside
        its stretch, D805 (d)); its own words unchanged."""
        shifted = base()
        shifted[0]['diameter'] = 'four millimeters'
        del shifted[2]['diameter']
        raw, texts = port(BASE.replace('junction seven millimeters', 'junction'), shifted)
        work = session(raw, texts)
        evaluation = work.evaluation()
        self.assertEqual(broken(evaluation), [1, 3])
        row_3 = {s.id: evaluation.sentence_text(s) for s in rows(evaluation)[2].sentences}
        keep = next(choice['op'] for choice in shown(evaluation, stretch_items(evaluation)[0]['id'])['choices']
                    if choice['op']['op'] == checks.KEEP_STRETCH and choice['op']['row'] == rows(evaluation)[0].id)
        kept = work.do(keep)
        self.assertEqual(broken(kept), [3])
        self.assertEqual({s.id: kept.sentence_text(s) for s in rows(kept)[2].sentences}, row_3)
        item = shown(kept, stretch_items(kept)[0]['id'])
        self.assertIn("Inside this row's part of your dictation the note prints other words: 'four millimeters'.",
                      item['detail'])

    def test_an_entry_inside_a_rows_part_names_that_rows_item(self):
        """(d): the set-aside and unclaimed words inside a row's stretch break nothing - and since the lead's D811 (2)
        they are no entries of their own: each such entry names the row item that answers it (`within`, the item's id,
        positions only - B4's "Said inside <row>" superseded), and so does a word left out after the row's last cell,
        inside its window; an entry outside every row's part names none."""
        evaluation = single('9').evaluation()
        named = {entry['words']: entry['within'] for entry in evaluation.review()['not_in_note']}
        self.assertEqual(named['uh'], f'left_out:{rows(evaluation)[2].id}')
        self.assertEqual(named['measures four i mean'], f'left_out:{rows(evaluation)[2].id}')
        missing = single('15c').evaluation()  # the calf row the writer left out: said after row 1's last cell
        after = [entry for entry in missing.review()['not_in_note'] if entry['words'].startswith('small saphenous')]
        self.assertEqual([entry['within'] for entry in after], [f'left_out:{rows(missing)[0].id}'],
                         "in row 1's window: its item's")
        sixteen = single('16').evaluation()  # words after the remark that cuts the knee row's window: in no part
        self.assertEqual({entry['within'] for entry in sixteen.review()['not_in_note']}, {''})

    def test_the_item_and_its_act_hold_to_lane_as_contract(self):
        import json
        from pathlib import Path

        from django.conf import settings
        from tests.support import rounds as r
        contract = json.loads((Path(settings.BASE_DIR) / 'ops' / 'verification' / 'dictation-contract.json')
                              .read_text(encoding='utf-8'))
        work = single('2')
        payload = work.evaluation().review()
        payload.update({'schema': 'dictation-review@1', 'dictation': 'synthetic', 'draft': 1, 'revision': 0,
                        'signed': False})
        self.assertEqual(r.scan_customer().shape_problems(payload, {'ref': 'review'}, types=contract['types']), [])
        note = next(route for route in contract['routes'] if route['name'] == 'note')
        self.assertIn('{op: keep_stretch, row, text}', note['request']['keys']['op'])
