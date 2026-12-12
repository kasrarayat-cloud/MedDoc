"""THE COPY BY SURFACE, NO NEARNESS (lane B's B6e: the lead's D843 (A), (B), after round 7's R7-WORDS-1, R7-VIEW-A1,
R7-WORDS-2 and R7-IDEN-1). While a table note's rows are checked by eye (D833 (B)), a source - a table cell's, or a
sentence's of that note - whose word keys are said more than once in the segment it names claims, among the FREE copies
(none of whose words another source claims):
(1) GONE since the lead's D854 (lane B's B6f, after round 8's R8-WORDS-1: it split one row across two sayings of the same
    words) - B6e's copy whose surface is the cited words exactly first; the loose surface below decides among free
    copies (tests/test_dictation_tables_sayings.py: the writer's set-aside entries choose first, a row's sources said
    equally often one saying);
(2) the first whose surface equals them case-folded with only each word's trailing sentence marks taken off
    (checks.TRAILING_MARKS, a closed set: a leading mark stays, so a cited '.5' never reads as '5'; no other mark goes,
    so '5%' never reads as '5');
(3) several free copies reading as cited are the same words: the first of them is taken, in the one claim order, and
    the dictation view tags every such copy with every row printing one of them (the review's `same_words`);
(4) no free copy at all: release 4.2's first occurrence - of the copies reading as cited when any does - a word claimed
    twice, N6's must-act item;
(5) free copies, none reading as cited: the source prints nothing (N2's must-act item) and its words stay on the list,
    asked - never a guess.
Sources whose keys are said once claim first, as release 4.2's do, then (D854) the set-aside entries said more than once;
a note WITHOUT a table claims exactly as release 4.2. Nothing measures where a copy stands: there is no nearness.

Every input is a careful writer's answer cited in the paid writer's style (D832: trailing punctuation dropped in 210 of
453 cell citations; a sentence's first word's case changed). Made-up words only; nothing is sent anywhere."""
from __future__ import annotations

import copy
import json
import random
import unicodedata

from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

from dictation import library
from dictation import models as dm
from dictation.note import checks, schema, stage
from dictation.note import request as note_request
from tests import dictation_note_support as ns
from tests import dictation_support as ds
from tests import dictation_table_support as tables
from tests.test_dictation_sign_path import NOW, TableSignPathTests
from tests.test_dictation_tables_copies import X, raw_of, segments, sentence, src
from tests.test_dictation_tables_paid_replay import DOCUMENTS, SPECIALTY, TEMPLATE, segments_of

STUDY = {'study': [[sentence(src('S1'))]]}
MUST_ACT = ('used_twice', 'not_found', 'joined')
# D843 (A) (2), stated here on its own so the property's oracle is not the code it checks: the closed set of trailing
# sentence marks - full stop, comma, semicolon, colon, question mark, exclamation mark, ellipsis - and a word read as
# cited: NFC, case-folded, NFC, those marks taken off its end only
MARKS = '.,;:?!\u2026'


def read_as(word):
    return unicodedata.normalize('NFC', unicodedata.normalize('NFC', word).casefold()).rstrip(MARKS)


def spec(texts, tables_, sections=None, set_aside=()):
    return {'texts': tuple(texts), 'sections': STUDY if sections is None else sections, 'tables': tables_,
            'set_aside': list(set_aside)}


# R7-WORDS-1 (its own input): a grouped list - the diameters in one sentence, the reflux values in the next, each value
# said right after its vein's name there - every value cited without its trailing punctuation
GROUPED = ('Venous duplex of the right leg for reflux.',
           'Diameters, great saphenous vein at the junction 6 millimeters, proximal thigh 5 millimeters.',
           'Reflux, junction .5 seconds, proximal thigh 5 seconds.',
           'Deep veins normal.')
GROUPED_SECTIONS = {'study': [[sentence(src('S1'))]], 'deep': [[sentence(src('S4'))]]}
GROUPED_ROWS = {'superficial': [
    [X('vein', ('S2', 'great saphenous vein at the junction')), X('diameter', ('S2', '6 millimeters')),
     X('reflux', ('S3', '.5 seconds', 1))],
    [X('vein', ('S2', 'proximal thigh')), X('diameter', ('S2', '5 millimeters')), X('reflux', ('S3', '5 seconds', 2))]]}
CASES = {
    'r7w1_grouped_bare': spec(GROUPED, GROUPED_ROWS, GROUPED_SECTIONS),
    # its second variant: the reflux sentence's names set aside as repetitions, as p05-realistic did
    'r7w1_grouped_names_set_aside': spec(GROUPED, GROUPED_ROWS, GROUPED_SECTIONS, set_aside=[
        {'segment': 'S3', 'words': 'junction', 'why': 'repetition',
         'kept_as': [src('S2', 'great saphenous vein at the junction')]},
        {'segment': 'S3', 'words': 'proximal thigh', 'why': 'repetition', 'kept_as': [src('S2', 'proximal thigh')]}]),
    # returns given at the end and merged into their rows
    'r7w1_returns_merged': spec(
        ('Venous duplex of the right leg for reflux.', 'Great saphenous vein at the junction 6 millimeters.',
         'Proximal thigh 5 millimeters.', 'Mid thigh 4.1 millimeters, reflux 2.0 seconds.',
         'Going back to the junction, reflux .5 seconds, and the proximal thigh, 5 seconds.'),
        {'superficial': [
            [X('vein', ('S2', 'Great saphenous vein at the junction')), X('diameter', ('S2', '6 millimeters')),
             X('reflux', ('S5', '.5 seconds', 1))],
            [X('vein', ('S3', 'Proximal thigh')), X('diameter', ('S3', '5 millimeters')),
             X('reflux', ('S5', '5 seconds', 2))],
            [X('vein', ('S4', 'Mid thigh')), X('diameter', ('S4', '4.1 millimeters')),
             X('reflux', ('S4', 'reflux 2.0 seconds'))]]}),
    # across legs
    'r7w1_legs': spec(
        ('Bilateral venous duplex for reflux.',
         'Right great saphenous vein at the junction 6 millimeters, left great saphenous vein at the junction 5 '
         'millimeters.',
         'Reflux, right junction .5 seconds, left junction 5 seconds.'),
        {'superficial': [
            [X('vein', ('S2', 'Right great saphenous vein at the junction')), X('diameter', ('S2', '6 millimeters')),
             X('reflux', ('S3', '.5 seconds', 1))],
            [X('vein', ('S2', 'left great saphenous vein at the junction')), X('diameter', ('S2', '5 millimeters')),
             X('reflux', ('S3', '5 seconds', 2))]]}),
    # across tables, 'respectively'
    'r7w1_tables_respectively': spec(
        ('Venous duplex of the left leg for reflux.',
         'The small saphenous vein measures 4 millimeters and the mid calf perforator 3 millimeters, with reflux of 5 '
         'seconds, and .5 seconds, respectively.',
         'Deep veins normal.'),
        {'superficial': [[X('vein', ('S2', 'small saphenous vein')), X('diameter', ('S2', '4 millimeters')),
                          X('reflux', ('S2', '5 seconds', 1))]],
         'perforators': [[X('perforator', ('S2', 'mid calf perforator')), X('diameter', ('S2', '3 millimeters')),
                          X('reflux', ('S2', '.5 seconds', 2))]]},
        {'study': [[sentence(src('S1'))]], 'deep': [[sentence(src('S3'))]]}),
    # R7-VIEW-A1 (its own inputs): values said before their row's name, cited bare (a33) - and with the identical
    # diameters said twice (a30)
    'r7va1_a33_value_before_name_bare': spec(
        ('Venous duplex of the right leg for reflux.',
         'Reflux of .5 seconds, at the junction; reflux of 5 seconds, at mid thigh.'),
        {'superficial': [[X('vein', ('S2', 'at the junction;')), X('reflux', ('S2', 'Reflux of .5 seconds', 1))],
                         [X('vein', ('S2', 'at mid thigh.')), X('reflux', ('S2', 'reflux of 5 seconds', 2))]]}),
    'r7va1_a30_value_before_name_bare': spec(
        ('Venous duplex of the right leg for reflux.',
         'Six millimeters, reflux of .5 seconds, at the junction. Six millimeters, reflux of 5 seconds, at mid thigh.'),
        {'superficial': [[X('vein', ('S2', 'at the junction.')), X('diameter', ('S2', 'Six millimeters', 1)),
                          X('reflux', ('S2', 'reflux of .5 seconds', 1))],
                         [X('vein', ('S2', 'at mid thigh.')), X('diameter', ('S2', 'Six millimeters', 2)),
                          X('reflux', ('S2', 'reflux of 5 seconds', 2))]]}),
    # its verifier's variants: the 5 said first; three rows; '5%' and '5'; a lower-cased first word, punctuation kept
    'r7va1_five_first': spec(
        ('Venous duplex of the right leg for reflux.',
         'Reflux of 5 seconds, at mid thigh; reflux of .5 seconds, at the junction.'),
        {'superficial': [[X('vein', ('S2', 'at the junction.')), X('reflux', ('S2', 'reflux of .5 seconds', 2))],
                         [X('vein', ('S2', 'at mid thigh;')), X('reflux', ('S2', 'Reflux of 5 seconds', 1))]]}),
    'r7va1_three_rows': spec(
        ('Venous duplex of the right leg for reflux.',
         'Reflux of .5 seconds, at the junction; reflux of 5 seconds, at mid thigh; reflux of 5 seconds, at the knee.'),
        {'superficial': [[X('vein', ('S2', 'at the junction;')), X('reflux', ('S2', 'Reflux of .5 seconds', 1))],
                         [X('vein', ('S2', 'at mid thigh;')), X('reflux', ('S2', 'reflux of 5 seconds', 2))],
                         [X('vein', ('S2', 'at the knee.')), X('reflux', ('S2', 'reflux of 5 seconds', 3))]]}),
    'r7va1_percent': spec(
        ('Venous duplex of the left leg for reflux.', 'Narrowing of 5%, at the junction; narrowing of 5, at mid thigh.'),
        {'superficial': [[X('vein', ('S2', 'at the junction;')), X('diameter', ('S2', 'Narrowing of 5%', 1))],
                         [X('vein', ('S2', 'at mid thigh.')), X('diameter', ('S2', 'narrowing of 5', 2))]]}),
    'r7va1_lower_case_punctuation_kept': spec(
        ('Venous duplex of the right leg for reflux.',
         'Reflux of .5 seconds, at the junction. Reflux of 5 seconds, at mid thigh.'),
        {'superficial': [[X('vein', ('S2', 'at the junction.')), X('reflux', ('S2', 'reflux of .5 seconds,', 1))],
                         [X('vein', ('S2', 'at mid thigh.')), X('reflux', ('S2', 'reflux of 5 seconds,', 2))]]}),
}

# R7-IDEN-1 (its own input, case I): an impression restating row 1's reflux at the end of the rows' segment, every
# citation exact; 'impression' set aside as a spoken command
IMPRESSION = ('Venous duplex of the left leg for reflux.', 'Deep veins normal.',
              'Great saphenous vein at the junction 6 millimeters reflux 2 seconds, mid thigh 5 millimeters reflux 1 '
              'second, impression reflux 2 seconds.')


def impression_case(row_reflux, impression_words, texts=IMPRESSION, two_rows=True):
    rows = [[X('vein', ('S3', 'Great saphenous vein at the junction')), X('diameter', ('S3', '6 millimeters')),
             X('reflux', ('S3', row_reflux, 1))]]
    if two_rows:
        rows.append([X('vein', ('S3', 'mid thigh')), X('diameter', ('S3', '5 millimeters')),
                     X('reflux', ('S3', 'reflux 1 second,'))])
    return spec(texts, {'superficial': rows},
                {'study': [[sentence(src('S1'))]], 'deep': [[sentence(src('S2'))]],
                 'impression': [[sentence(src('S3', impression_words))]]},
                set_aside=[{'segment': 'S3', 'words': 'impression', 'why': 'spoken_command', 'kept_as': []}])


CASES['r7i1_case_i'] = impression_case('reflux 2 seconds,', 'reflux 2 seconds.')
CASES['r7i1_case_i_bare'] = impression_case('reflux 2 seconds', 'reflux 2 seconds')
CASES['r7i1_variant_b_one_row'] = impression_case(
    'reflux 2 seconds,', 'reflux 2 seconds.', two_rows=False,
    texts=IMPRESSION[:2] + ('Great saphenous vein at the junction 6 millimeters reflux 2 seconds, impression reflux 2 '
                            'seconds.',))


class Surface(SimpleTestCase):
    maxDiff = None

    def setUp(self):
        library._loaded.clear()
        self.addCleanup(library._loaded.clear)
        self.template = library.load(*TEMPLATE)
        self.others = library.other_templates(self.template, [SPECIALTY])
        self.titles = {other.id: other.print_title or other.title for other in self.others}

    def evaluate(self, case, acts=()):
        stored = schema.read_answer(json.dumps(raw_of(case, self.template)), template=self.template,
                                    other_template_ids=[other.id for other in self.others])
        return checks.evaluate(self.template, stored, segments(case['texts']), acts=list(acts), typed={},
                               name_to_print='', username='', other_templates=self.titles, practice_name='')

    def rows(self, evaluation, key):
        return [item for item in evaluation.sections[key] if item.row]

    def cell(self, evaluation, key, number, column):
        return next(sentence_ for sentence_ in self.rows(evaluation, key)[number - 1].sentences
                    if sentence_.column == column)

    def truth(self, evaluation, case, key, number, column):
        """The positions of the copies the case says this cell's words were said in (each source's nth copy)."""
        want = set()
        for each_column, sources in case['tables'][key][number - 1]:
            if each_column == column:
                for segment, words, nth in sources:
                    want.update(checks.occurrences(evaluation.transcript, src(segment, words))[nth - 1])
        return want

    def must_act(self, evaluation):
        return [(item['kind'], item.get('sentence') or tuple(item.get('sentences', ()))) for item in evaluation.open
                if item['kind'] in MUST_ACT]

    def each_cell_its_own(self, name):
        case = CASES[name]
        evaluation = self.evaluate(case)
        self.assertTrue(evaluation.readable, evaluation.reason)
        self.assertTrue(evaluation.by_eye)
        for key in case['tables']:
            for number, item in enumerate(self.rows(evaluation, key), 1):
                for cell in item.sentences:
                    self.assertEqual(set(cell.positions), self.truth(evaluation, case, key, number, cell.column),
                                     f'{name}: {key} row {number} {cell.column} prints '
                                     f'{evaluation.sentence_text(cell)!r}')
        return evaluation


class TheRoundSevenInputsTests(Surface):
    """Each round-7 finding's own input, and the variants its refuter and verifier named: every cell prints its own
    copy, and no must-act item opens on a correct answer."""

    def test_r7_words_1_a_grouped_list_cited_bare_prints_each_reflux_value_in_its_own_row(self):
        for name in ('r7w1_grouped_bare', 'r7w1_grouped_names_set_aside'):
            with self.subTest(case=name):
                evaluation = self.each_cell_its_own(name)
                self.assertEqual(self.must_act(evaluation), [])
                self.assertEqual([evaluation.sentence_text(self.cell(evaluation, 'superficial', number, 'reflux'))
                                  for number in (1, 2)], ['.5 seconds,', '5 seconds.'])
                self.assertIn('Vein and segment: great saphenous vein at the junction; Diameter: 6 millimeters,; '
                              'Reflux: .5 seconds,', evaluation.text)

    def test_r7_words_1_returns_merged_into_their_rows_across_legs_and_across_tables(self):
        for name in ('r7w1_returns_merged', 'r7w1_legs', 'r7w1_tables_respectively'):
            with self.subTest(case=name):
                self.assertEqual(self.must_act(self.each_cell_its_own(name)), [])

    def test_r7_view_a1_values_said_before_their_names_each_in_its_own_row(self):
        for name in ('r7va1_a33_value_before_name_bare', 'r7va1_a30_value_before_name_bare', 'r7va1_five_first',
                     'r7va1_three_rows', 'r7va1_percent', 'r7va1_lower_case_punctuation_kept'):
            with self.subTest(case=name):
                self.assertEqual(self.must_act(self.each_cell_its_own(name)), [])

    def test_r7_words_2_p09_short_cited_bare_takes_its_own_free_copy_and_asks_nothing(self):
        """The real paid answer p09-short, one citation made bare as the writer does in 46% of them: row 2's '6,' cited
        '6' (row 1's '6 millimeters,' holds the other copy of '6'), and row 2's 'reflux 2.' cited 'reflux 2'."""
        [document] = [each for each in DOCUMENTS if each['doc'] == 'p09-short']
        for column, words, want in (('diameter', '6', [13]), ('reflux', 'reflux 2', [14, 15])):
            with self.subTest(column=column):
                raw = json.loads(document['answer_text'])
                [cell] = [each for each in raw['tables']['superficial']['rows'][1]['cells'] if each['column'] == column]
                cell['sources'][0]['words'] = words
                stored = schema.read_answer(json.dumps(raw), template=self.template,
                                            other_template_ids=[other.id for other in self.others])
                evaluation = checks.evaluate(self.template, stored, segments_of(document['text']), acts=(), typed={},
                                             name_to_print='', username='', other_templates=self.titles,
                                             practice_name='')
                self.assertEqual(sorted(self.cell(evaluation, 'superficial', 2, column).positions), want)
                self.assertEqual(sorted(self.cell(evaluation, 'superficial', 1, 'diameter').positions), [7, 8])
                self.assertEqual(sorted(self.cell(evaluation, 'superficial', 1, 'reflux').positions), [9, 10, 11])
                self.assertEqual(self.must_act(evaluation), [])
                self.assertEqual([entry['words'] for entry in evaluation.review()['not_in_note']], ['5.1, I mean'],
                                 "only the writer's own self-correction is asked")

    def test_r7_iden_1_the_impression_takes_its_own_copy(self):
        for name in ('r7i1_case_i', 'r7i1_case_i_bare', 'r7i1_variant_b_one_row'):
            with self.subTest(case=name):
                evaluation = self.each_cell_its_own(name)
                [impression] = evaluation.sections['impression'][0].sentences
                restated = checks.occurrences(evaluation.transcript, src('S3', 'reflux 2 seconds'))
                self.assertEqual(sorted(impression.positions), list(restated[1]), 'its own words, said after the rows')
                self.assertEqual(evaluation.sentence_text(impression).rstrip('.,'), 'Reflux 2 seconds')
                self.assertEqual(self.must_act(evaluation), [])
                [entry] = evaluation.review()['not_in_note']
                self.assertEqual((entry['words'], entry['reason']), ('impression', 'spoken_command'))
                self.assertIn(checks.PUT_BACK, [choice['choice'] for choice in entry['choices']])

    def test_r7_iden_1_case_f_the_writers_reuse_is_used_twice_on_the_pair_that_cites_it(self):
        """Case F: the perforator's reflux is said '.5 seconds,' and the small saphenous vein's '5 seconds.'; the writer
        cites the perforator's words for the impression too. The impression prints the '.5' it cites - never the small
        saphenous vein's '5' - and the 'used twice' item names the perforator's cell and the impression."""
        case = spec(('Venous duplex of the left leg for reflux.', 'Deep veins normal.',
                     'Mid calf perforator 3 millimeters reflux .5 seconds, small saphenous vein 4 millimeters 5 seconds.'),
                    {'superficial': [[X('vein', ('S3', 'small saphenous vein')), X('diameter', ('S3', '4 millimeters')),
                                      X('reflux', ('S3', '5 seconds.', 2))]],
                     'perforators': [[X('perforator', ('S3', 'Mid calf perforator')), X('diameter', ('S3', '3 millimeters')),
                                      X('reflux', ('S3', 'reflux .5 seconds,'))]]},
                    {'study': [[sentence(src('S1'))]], 'deep': [[sentence(src('S2'))]],
                     'impression': [[sentence(src('S3', '.5 seconds,'))]]})
        CASES['_case_f'] = case
        self.addCleanup(CASES.pop, '_case_f')
        evaluation = self.each_cell_its_own('_case_f')
        [impression] = evaluation.sections['impression'][0].sentences
        perforator = self.cell(evaluation, 'perforators', 1, 'reflux')
        self.assertEqual(evaluation.sentence_text(impression), '.5 seconds,.')
        self.assertTrue(set(impression.positions) <= set(perforator.positions))
        [twice] = [item for item in evaluation.open if item['kind'] == 'used_twice']
        self.assertEqual(set(twice['sentences']), {perforator.id, impression.id})


class TheRulesTests(Surface):
    """D843 (A)'s five rules, each on its own input."""

    def test_rule_1_is_gone_the_loose_surface_takes_the_claim_orders_copy_the_same_words_both_tagged(self):
        """Rows listed against the spoken order, each reflux cited with its own copy's punctuation. B6e's rule (1) let the
        exact surface decide; the lead's D854 dropped it (R8-WORDS-1): both copies read as 'reflux 2 seconds' - and since
        lane B's B6i (the lead's D879 (I1)) each row prints the copy said in its own stretch, whatever the order the rows
        are listed in, tagged on it alone; nothing must-act."""
        CASES['_exact'] = spec(
            ('Venous duplex of the right leg for reflux.',
             'Junction 6 millimeters reflux 2 seconds, mid thigh 7 millimeters reflux 2 seconds.'),
            {'superficial': [[X('vein', ('S2', 'mid thigh')), X('diameter', ('S2', '7 millimeters')),
                              X('reflux', ('S2', 'reflux 2 seconds.', 2))],
                             [X('vein', ('S2', 'Junction')), X('diameter', ('S2', '6 millimeters')),
                              X('reflux', ('S2', 'reflux 2 seconds,', 1))]]})
        self.addCleanup(CASES.pop, '_exact')
        evaluation = self.evaluate(CASES['_exact'])
        copies = checks.occurrences(evaluation.transcript, src('S2', 'reflux 2 seconds'))
        thigh, junction = (self.cell(evaluation, 'superficial', number, 'reflux') for number in (1, 2))
        # since lane B's B6i (the lead's D879 (I1)): each row the copy said in its own stretch - never the claim order's
        self.assertEqual([sorted(thigh.positions), sorted(junction.positions)], [list(copies[1]), list(copies[0])])
        self.assertEqual([read_as(evaluation.sentence_text(cell)) for cell in (thigh, junction)], ['reflux 2 seconds'] * 2)
        shown = {sentence_['id']: sentence_ for section in evaluation.review()['sections']
                 for item in section['items'] for sentence_ in item['sentences']}
        self.assertEqual([shown[cell.id]['same_words'] for cell in (thigh, junction)], [[], []])
        self.assertEqual(self.must_act(evaluation), [])

    def test_rule_2_case_and_only_trailing_sentence_marks_are_set_aside(self):
        self.assertEqual(checks.TRAILING_MARKS, MARKS)
        self.assertTrue(all(unicodedata.category(mark) == 'Po' for mark in checks.TRAILING_MARKS))
        words = ('Reflux', 'SECONDS.', '5,', '5;', '5:', '5?', '5!', '5\u2026', '5.,', '.5', '.5,', '5%', '5%.', '(5', '5)',
                 '\u2018leg\u2019', 'Stra\u00dfe')
        self.assertEqual([checks.loose_surface(word) for word in words],
                         ['reflux', 'seconds', '5', '5', '5', '5', '5', '5', '5', '.5', '.5', '5%', '5%', '(5', '5)',
                          '\u2018leg\u2019', 'strasse'])
        self.assertEqual([checks.loose_surface(word) for word in words], [read_as(word) for word in words])
        for mark in checks.TRAILING_MARKS:
            with self.subTest(mark=mark):
                CASES['_marks'] = spec(
                    ('Venous duplex of the right leg for reflux.',
                     f'Junction reflux .5 seconds{mark} mid thigh reflux 5 seconds{mark}'),
                    {'superficial': [[X('vein', ('S2', 'Junction')), X('reflux', ('S2', 'reflux .5 seconds', 1))],
                                     [X('vein', ('S2', 'mid thigh')), X('reflux', ('S2', 'Reflux 5 SECONDS', 2))]]})
                try:
                    self.assertEqual(self.must_act(self.each_cell_its_own('_marks')), [])
                finally:
                    CASES.pop('_marks')

    def test_rule_3_several_free_copies_reading_as_cited_are_the_same_words_the_first_taken_every_copy_tagged(self):
        """Identical values in neighbouring rows, cited bare: since lane B's B6i (the lead's D879 (I1)) each row prints
        the copy said in its own stretch and the review tags it on that copy alone (B6e tagged every copy with every
        row printing one of them)."""
        CASES['_same'] = spec(
            ('Venous duplex of the right leg for reflux.',
             'Proximal thigh 6.5, reflux 2.4, mid 6.5, reflux 2.4, distal 5.0, reflux 2.4.'),
            {'superficial': [[X('vein', ('S2', 'Proximal thigh')), X('diameter', ('S2', '6.5', 1)),
                              X('reflux', ('S2', 'reflux 2.4', 1))],
                             [X('vein', ('S2', 'mid')), X('diameter', ('S2', '6.5', 2)), X('reflux', ('S2', 'reflux 2.4', 2))],
                             [X('vein', ('S2', 'distal')), X('diameter', ('S2', '5.0')), X('reflux', ('S2', 'reflux 2.4', 3))]]})
        self.addCleanup(CASES.pop, '_same')
        evaluation = self.each_cell_its_own('_same')
        self.assertEqual(self.must_act(evaluation), [])
        shown = {sentence_['id']: sentence_ for section in evaluation.review()['sections']
                 for item in section['items'] for sentence_ in item['sentences']}
        diameters = [self.cell(evaluation, 'superficial', number, 'diameter') for number in (1, 2, 3)]
        refluxes = [self.cell(evaluation, 'superficial', number, 'reflux') for number in (1, 2, 3)]
        self.assertEqual([shown[cell.id]['same_words'] for cell in diameters], [[], [], []])
        self.assertEqual([shown[cell.id]['same_words'] for cell in refluxes], [[], [], []])
        self.assertEqual(shown[self.cell(evaluation, 'superficial', 1, 'vein').id]['same_words'], [])

    def test_rule_3_rows_listed_against_the_spoken_order_take_the_claim_orders_copy_and_both_are_tagged(self):
        CASES['_by_order'] = spec(
            ('Venous duplex of the right leg for reflux.',
             'Great saphenous vein at the junction six millimeters reflux two seconds, mid thigh six millimeters reflux '
             'two seconds.'),
            {'superficial': [[X('vein', ('S2', 'mid thigh')), X('diameter', ('S2', 'six millimeters', 2)),
                              X('reflux', ('S2', 'reflux two seconds', 2))],
                             [X('vein', ('S2', 'Great saphenous vein at the junction')),
                              X('diameter', ('S2', 'six millimeters', 1)), X('reflux', ('S2', 'reflux two seconds', 1))]]})
        self.addCleanup(CASES.pop, '_by_order')
        evaluation = self.evaluate(CASES['_by_order'])
        reflux = [self.cell(evaluation, 'superficial', number, 'reflux') for number in (1, 2)]
        copies = checks.occurrences(evaluation.transcript, src('S2', 'reflux two seconds'))
        self.assertEqual([sorted(cell.positions) for cell in reflux], [list(copies[1]), list(copies[0])],
                         "since B6i (D879 (I1)): each row its own stretch's copy, listed against the spoken order")
        self.assertEqual(self.must_act(evaluation), [])
        shown = {sentence_['id']: sentence_ for section in evaluation.review()['sections']
                 for item in section['items'] for sentence_ in item['sentences']}
        self.assertEqual([shown[cell.id]['same_words'] for cell in reflux], [[], []])

    def test_rule_4_no_free_copy_takes_the_first_copy_reading_as_cited_used_twice(self):
        """The writer cites the junction's '.5' for the knee too: no free copy is left, so the knee's cell takes the
        first copy that reads as cited - the junction's '.5', a word claimed twice (N6) - never the mid thigh's '5'."""
        CASES['_reuse'] = spec(
            ('Venous duplex of the right leg for reflux.',
             'Mid thigh reflux 5 seconds, junction reflux .5 seconds, knee.'),
            {'superficial': [[X('vein', ('S2', 'Mid thigh')), X('reflux', ('S2', 'reflux 5 seconds', 1))],
                             [X('vein', ('S2', 'junction')), X('reflux', ('S2', 'reflux .5 seconds', 2))],
                             [X('vein', ('S2', 'knee.')), X('reflux', ('S2', 'reflux .5 seconds', 2))]]})
        self.addCleanup(CASES.pop, '_reuse')
        evaluation = self.each_cell_its_own('_reuse')
        junction, knee = (self.cell(evaluation, 'superficial', number, 'reflux') for number in (2, 3))
        self.assertEqual(evaluation.sentence_text(knee), 'reflux .5 seconds,')
        [twice] = [item for item in evaluation.open if item['kind'] == 'used_twice']
        self.assertEqual(set(twice['sentences']), {junction.id, knee.id})

    def test_rule_4_no_free_copy_and_none_reading_as_cited_is_release_4_2s_first_occurrence(self):
        CASES['_none_reads'] = spec(
            ('Venous duplex of the right leg for reflux.',
             'Mid thigh reflux 5 seconds, junction reflux .5 seconds, knee.'),
            {'superficial': [[X('vein', ('S2', 'Mid thigh')), X('reflux', ('S2', 'reflux 5 seconds', 1))],
                             [X('vein', ('S2', 'junction')), X('reflux', ('S2', 'reflux .5 seconds', 2))],
                             [X('vein', ('S2', 'knee.')), X('reflux', ('S2', '(reflux 5 seconds', 1))]]})
        self.addCleanup(CASES.pop, '_none_reads')
        evaluation = self.evaluate(CASES['_none_reads'])
        # since lane B's B6i (the lead's D879 (I1)): the knee's citation reads as no copy at all and its stretch holds
        # none - nothing printed, its N2 item (B6e's rule (4) took the mid thigh's copy, a word claimed twice)
        knee = self.cell(evaluation, 'superficial', 3, 'reflux')
        self.assertEqual(knee.positions, set())
        self.assertNotIn('used_twice', [item['kind'] for item in evaluation.open])
        self.assertIn(('not_found', knee.id), self.must_act(evaluation))

    def test_rule_5_free_copies_none_reading_as_cited_print_nothing_and_its_words_are_asked(self):
        """The writer cites the perforator's '.5' for the small saphenous vein too: since lane B's B6i (the lead's D879
        (I1)) the perforator prints the '.5' said in its own stretch; the vein's stretch holds none, and that '.5' is the
        one copy reading as cited - the writer's cited copy - so the vein prints it too, a word used twice the doctor
        answers; the vein's own '5' does not read as '.5': it is asked, never printed for '.5'."""
        CASES['_none_free_reads'] = spec(
            ('Left leg study.', 'Mid calf perforator reflux .5 seconds, small saphenous vein reflux 5 seconds.'),
            {'superficial': [[X('vein', ('S2', 'small saphenous vein')), X('reflux', ('S2', 'reflux .5 seconds,', 1))]],
             'perforators': [[X('perforator', ('S2', 'Mid calf perforator')), X('reflux', ('S2', 'reflux .5 seconds,', 1))]]})
        self.addCleanup(CASES.pop, '_none_free_reads')
        evaluation = self.evaluate(CASES['_none_free_reads'])
        vein = self.cell(evaluation, 'superficial', 1, 'reflux')
        perforator = self.cell(evaluation, 'perforators', 1, 'reflux')
        self.assertEqual(evaluation.sentence_text(vein), 'reflux .5 seconds,')
        self.assertEqual(evaluation.sentence_text(perforator), 'reflux .5 seconds,')
        self.assertEqual(perforator.positions, vein.positions)
        self.assertEqual([kind for kind, _ in self.must_act(evaluation)], ['used_twice'])
        [asked] = evaluation.review()['not_in_note']
        self.assertEqual((asked['words'], asked['decided']), ('reflux 5 seconds.', False))
        self.assertNotIn('5', evaluation.text.split('Perforator')[1].split(), "a '5' is never printed for '.5'")
        self.assertNotIn('reflux 5 seconds', evaluation.text.split('Perforator')[1])

    def test_a_source_said_fewer_times_claims_first_the_one_order_among_equals(self):
        """B6e's own attack: a short citation's words said inside a longer citation's copies - 'junction' inside the
        vein names of both legs, 'Mid calf' inside 'Mid calf perforator', '5%' inside '5% millimeters' - each read as the
        short one's citation (its case changed at a sentence start, or a copy with no trailing mark). Were the short one
        to claim first it would take a copy inside another row's name, and that row the other leg's copy, and the last one
        a word claimed twice (N6) - its own words then asked. Its words are said more often than the longer one's (each
        longer copy holds a copy of them), so a source said fewer times claims first - release 4.2's 'said once first',
        carried on - and the one claim order decides among equals: so an impression restating a row's whole run, its
        words said as often as the row's, still claims after the row (a longer citation first would take the row's
        copy and leave the row the impression's, untagged). Every cell its own copy, nothing must-act."""
        names = 'Great saphenous vein at the junction'
        CASES['_junction'] = spec(
            ('Venous duplex of both legs for reflux.',
             'Great saphenous vein at the junction 5 millimeters, Junction 6 millimeters, small saphenous vein at the junction 4 '
             'millimeters, great saphenous vein at the junction 7 millimeters, Junction 8 millimeters, small saphenous vein at '
             'the junction 3 millimeters.'),
            {'superficial': [[X('vein', ('S2', names, 1)), X('diameter', ('S2', '5 millimeters'))],
                             [X('vein', ('S2', 'junction', 2)), X('diameter', ('S2', '6 millimeters'))],
                             [X('vein', ('S2', 'small saphenous vein at the junction', 1)), X('diameter', ('S2', '4 millimeters'))],
                             [X('vein', ('S2', names.lower(), 2)), X('diameter', ('S2', '7 millimeters'))],
                             [X('vein', ('S2', 'junction', 5)), X('diameter', ('S2', '8 millimeters'))],
                             [X('vein', ('S2', 'small saphenous vein at the junction', 2)), X('diameter', ('S2', '3 millimeters'))]]})
        CASES['_mid_calf'] = spec(
            ('Venous duplex of both legs for reflux.',
             'Mid calf 6.5 millimeters, Mid calf perforator 6 millimeters, mid calf 5.5 millimeters, mid calf perforator 4 '
             'millimeters.'),
            {'superficial': [[X('vein', ('S2', 'Mid calf', 1)), X('diameter', ('S2', '6.5 millimeters'))],
                             [X('vein', ('S2', 'Mid calf', 3)), X('diameter', ('S2', '5.5 millimeters'))]],
             'perforators': [[X('perforator', ('S2', 'Mid calf perforator', 1)), X('diameter', ('S2', '6 millimeters'))],
                             [X('perforator', ('S2', 'mid calf perforator', 2)), X('diameter', ('S2', '4 millimeters'))]]})
        CASES['_percent'] = spec(
            ('Venous duplex of the right leg for reflux.',
             'Knee 5% millimeters, reflux 5%. Junction 5% millimeters, reflux 2 seconds.'),
            {'superficial': [[X('vein', ('S2', 'Knee')), X('diameter', ('S2', '5% millimeters', 1)), X('reflux', ('S2', '5%', 2))],
                             [X('vein', ('S2', 'Junction')), X('diameter', ('S2', '5% millimeters', 2)),
                              X('reflux', ('S2', 'reflux 2 seconds'))]]})
        CASES['_restated'] = spec(
            ('Venous duplex of the right leg for reflux.',
             'great saphenous vein at the junction reflux 2 seconds diameter 6 millimeters mid thigh reflux 1 second '
             'impression great saphenous vein at the junction reflux 2 seconds'),
            {'superficial': [[X('vein', ('S2', 'great saphenous vein at the junction', 1)),
                              X('diameter', ('S2', '6 millimeters')), X('reflux', ('S2', 'reflux 2 seconds', 1))],
                             [X('vein', ('S2', 'mid thigh')), X('reflux', ('S2', 'reflux 1 second'))]]},
            {'study': [[sentence(src('S1'))]],
             'impression': [[sentence(src('S2', 'great saphenous vein at the junction reflux 2 seconds'))]]},
            set_aside=[{'segment': 'S2', 'words': 'diameter', 'why': 'filler', 'kept_as': []},
                       {'segment': 'S2', 'words': 'impression', 'why': 'spoken_command', 'kept_as': []}])
        for name, uncited in (('_junction', []), ('_mid_calf', []), ('_percent', ['reflux']),
                              ('_restated', ['diameter', 'impression'])):
            with self.subTest(case=name):
                try:
                    evaluation = self.each_cell_its_own(name)
                    self.assertEqual(self.must_act(evaluation), [])
                    self.assertEqual([entry['words'] for entry in evaluation.review()['not_in_note']], uncited,
                                     'only the words the writer left uncited or set aside are asked')
                    if name == '_restated':
                        [impression] = evaluation.sections['impression'][0].sentences
                        restated = checks.occurrences(evaluation.transcript, src('S2', 'great saphenous vein at the '
                                                                                      'junction reflux 2 seconds'))
                        self.assertEqual(sorted(impression.positions), list(restated[1]), 'the impression its own copy')
                finally:
                    CASES.pop(name)

    def test_a_source_said_once_claims_first_whatever_its_surface(self):
        CASES['_once'] = spec(
            ('Venous duplex of the right leg for reflux.', 'Junction reflux .5 seconds, mid thigh no reflux.'),
            {'superficial': [[X('vein', ('S2', 'Junction')), X('reflux', ('S2', 'reflux 5 seconds'))],
                             [X('vein', ('S2', 'mid thigh')), X('reflux', ('S2', 'no reflux'))]]})
        self.addCleanup(CASES.pop, '_once')
        evaluation = self.each_cell_its_own('_once')
        self.assertEqual(evaluation.sentence_text(self.cell(evaluation, 'superficial', 1, 'reflux')), 'reflux .5 seconds,')
        self.assertEqual(self.must_act(evaluation), [])

    def test_a_table_notes_sentences_claim_by_surface_in_the_one_order(self):
        """The superficial section's own sentence (after its rows, BP-6) and a row cite the same words: the row takes the
        copy of its own stretch first, the sentence the next - the same words - and, since lane B's B6i (the lead's D879
        (I1)), the row's cell is tagged on its own copy alone (the sentence's copy is the sentence's); a sentence whose
        citation reads as no free copy prints nothing for it (N2), never another value."""
        CASES['_sentence'] = spec(
            ('Venous duplex of the right leg for reflux.',
             'Junction 6 millimeters reflux 2 seconds, reflux 2 seconds, noted. Mid thigh reflux 5 seconds, then reflux '
             '5 seconds.'),
            {'superficial': [[X('vein', ('S2', 'Junction')), X('diameter', ('S2', '6 millimeters')),
                              X('reflux', ('S2', 'reflux 2 seconds,', 1))],
                             [X('vein', ('S2', 'Mid thigh')), X('reflux', ('S2', 'reflux 5 seconds', 1))]]},
            {'study': [[sentence(src('S1'))]], 'superficial': [[sentence(src('S2', 'reflux 2 seconds,'))]],
             'impression': [[sentence(src('S2', 'reflux .5 seconds'))]]})
        self.addCleanup(CASES.pop, '_sentence')
        evaluation = self.each_cell_its_own('_sentence')
        [own] = [item.sentences[0] for item in evaluation.sections['superficial'] if not item.row]
        copies = checks.occurrences(evaluation.transcript, src('S2', 'reflux 2 seconds'))
        self.assertEqual(sorted(own.positions), list(copies[1]))
        reflux = self.cell(evaluation, 'superficial', 1, 'reflux')
        shown = {sentence_['id']: sentence_ for section in evaluation.review()['sections']
                 for item in section['items'] for sentence_ in item['sentences']}
        self.assertEqual(sorted(reflux.positions), list(copies[0]))
        self.assertEqual(shown[reflux.id]['same_words'], [])
        self.assertNotIn('same_words', shown[own.id], 'a sentence is no row: never tagged')
        [impression] = evaluation.sections['impression'][0].sentences
        self.assertEqual(sorted(impression.positions), [], "'.5' reads as no free copy: nothing printed for it")
        self.assertIn(('not_found', impression.id), self.must_act(evaluation))

    def test_a_note_without_a_table_keeps_release_4_2s_claim_byte_for_byte(self):
        """Release 4.2's rule for a note without a table, unchanged: a sentence's source said twice takes its first free
        copy by key - here the '5', though it cites '.5' - and no surface is read."""
        texts = ['Colonoscopy to the cecum.', 'Polyp 5 millimeters, polyp .5 millimeters, removed.']
        raw = ns.answer({'procedure': [[ns.sentence(ns.src('S1'))]],
                         'findings': [[ns.sentence(ns.src('S2', 'polyp .5 millimeters'))],
                                      [ns.sentence(ns.src('S2', 'removed.'))]]})
        evaluation = ns.Session(raw, texts).evaluation()
        self.assertFalse(evaluation.by_eye)
        found = evaluation.sections['findings'][0].sentences[0]
        self.assertEqual(sorted(found.positions), [4, 5, 6])
        self.assertEqual(evaluation.sentence_text(found), 'Polyp 5 millimeters,.')
        self.assertNotIn('same_words', json.dumps(evaluation.review()))


class TheViewTagsEveryCopyTests(Surface):
    """D843 (A) (3) in the review: a cell's `same_words` - every copy of the same words a claim chose among, when the row
    prints one of them; [] for every other cell; no such key outside a table note's cells."""

    def test_a_cell_whose_words_are_said_once_or_distinguished_by_surface_is_tagged_on_its_own_words_only(self):
        evaluation = self.evaluate(CASES['r7w1_grouped_bare'])
        for section in evaluation.review()['sections']:
            for item in section['items']:
                for sentence_ in item['sentences']:
                    self.assertEqual(sentence_.get('same_words', []), [], sentence_['id'])

    def test_a_cell_his_edit_took_off_those_words_is_tagged_on_none(self):
        """Moved by the lead's D854 (B6f, R8-VIEW-3): his Edit took the first diameter's copy out of the note, so it
        leaves the group of the same words - the second cell, the one left printing them, is tagged on its own copy
        only (B6e pinned it on both)."""
        CASES['_edited'] = spec(
            ('Venous duplex of the right leg for reflux.', 'Junction 6 millimeters, mid thigh 6 millimeters.'),
            {'superficial': [[X('vein', ('S2', 'Junction')), X('diameter', ('S2', '6 millimeters', 1))],
                             [X('vein', ('S2', 'mid thigh')), X('diameter', ('S2', '6 millimeters', 2))]]})
        self.addCleanup(CASES.pop, '_edited')
        evaluation = self.evaluate(CASES['_edited'])
        first, second = (self.cell(evaluation, 'superficial', number, 'diameter') for number in (1, 2))
        after = self.evaluate(CASES['_edited'], acts=[('edit', 1, {'op': 'edit', 'sentence': first.id,
                                                                   'text': 'seven millimeters',
                                                                   'claim': checks.TABLE_CLAIM})])
        shown = {sentence_['id']: sentence_ for section in after.review()['sections']
                 for item in section['items'] for sentence_ in item['sentences']}
        self.assertEqual((shown[first.id]['same_words'], shown[second.id]['same_words']), ([], []))


class TheOldRuleIsNotReplayedTests(SimpleTestCase):
    """D843: what a cell claims changed, so TABLE_CLAIM changed - an act recorded under B6d's rule is not replayed under
    this one (D838 (C): the draft reads unreadable, 'replay', and the page offers Try again)."""

    def test_an_act_recorded_under_b6ds_rule_is_not_replayed(self):
        self.assertNotEqual(checks.TABLE_CLAIM, 'by-eye/copy-said-with-its-row/1')
        session = tables.TableSession()
        cell = next(sentence_ for item in session.evaluation().sections['superficial'] if item.row
                    for sentence_ in item.sentences)
        for claim, readable in (('by-eye/copy-said-with-its-row/1', False), (checks.TABLE_CLAIM, True)):
            with self.subTest(claim=claim):
                session.acts = [('edit', 1, {'op': 'delete', 'sentence': cell.id, 'claim': claim})]
                evaluation = session.evaluation()
                self.assertEqual((evaluation.readable, evaluation.reason), (readable, '' if readable else 'replay'))


# --- THE PROPERTY: generated notes in every punctuation style the paid writer uses ----------------------------------
VEINS = ('great saphenous vein at the junction', 'proximal thigh', 'mid thigh', 'distal thigh', 'knee', 'proximal calf',
         'small saphenous vein at the junction', 'mid calf', 'anterior accessory vein')
PERFORATORS = ('mid calf perforator', 'distal calf perforator', 'thigh perforator')
DIAMETERS = ('4', '5', '6', '4.5', '5.2', 'six', '.5', '0.5')
REFLUX = ('.5', '5', '0.5', '2', '1.5', '.8', '8', '5%')
ENDS = (',', '.', ';', ':', '')
STRUCTURES = ('normal', 'grouped', 'returns', 'legs', 'tables', 'respectively', 'before')
STYLES = ('kept', 'dropped', 'mixed', 'case')


def generated(rng):
    """One made-up vein dictation built FROM its rows in one of seven spoken structures - each vein, its diameter, its
    reflux; the diameters then the reflux values; values forgotten and given at the end; both legs alike; two tables;
    'respectively'; values said before the name - perhaps an impression restating a row's reflux, in the rows' segment
    or its own, the rows perhaps listed by name - and a careful writer's answer citing each cell's own words in one of
    the paid writer's styles: punctuation kept, dropped, either, or a first word's case changed. Returns (structure,
    style, texts, raw, truth, cited, listed): truth[tag] = (segment index, first word, words) of the words said for
    tag (row index, column) or ('impression', 'reflux'); cited[tag] = (segment label, cited words); listed[table] = the
    row indexes in the writer's order."""
    structure, style = rng.choice(STRUCTURES), rng.choice(STYLES)
    names = rng.sample(VEINS, rng.randint(2, 4))
    value = rng.choice(REFLUX)
    same = rng.random() < 0.5  # identical reflux values in neighbouring rows
    rows = [{'table': 'superficial', 'name': name, 'diameter': rng.choice(DIAMETERS),
             'reflux': value if same else rng.choice(REFLUX)} for name in names]
    if structure in ('tables', 'respectively'):
        rows[-1].update(table='perforators', name=rng.choice(PERFORATORS))
    if structure == 'legs':
        rows += [dict(row) for row in rows]  # the left leg: the same veins and values as the right
    spoken = []  # the segments after the study's, each a list of (word, tag or None)

    def end(word):
        return word + rng.choice(ENDS)

    def head(tokens):
        return [(tokens[0][0][0].upper() + tokens[0][0][1:], tokens[0][1])] + tokens[1:] if tokens else tokens

    def name(i):
        return [(word, (i, 'name')) for word in rows[i]['name'].split()]

    def diameter(i):
        return [(rows[i]['diameter'], (i, 'diameter')), (end('millimeters'), (i, 'diameter'))]

    def reflux(i, tag=None):
        tag = tag or (i, 'reflux')
        if rows[i]['reflux'] == '5%':
            return [('reflux', tag), (end('5%'), tag)]
        return [('reflux', tag), (rows[i]['reflux'], tag), (end('seconds'), tag)]

    every = range(len(rows))
    if structure in ('normal', 'tables', 'legs'):
        parts = [head(name(i) + diameter(i) + reflux(i)) for i in every]
        spoken += [sum(parts, [])] if rng.random() < 0.5 else parts
    elif structure == 'grouped':
        spoken.append([('Diameters,', None)] + sum((name(i) + diameter(i) for i in every), []))
        spoken.append([('Reflux,', None)] + sum(([(rows[i]['name'].split()[-1], None)] + reflux(i)[1:] for i in every),
                                               []))
    elif structure == 'returns':
        spoken += [head(name(i) + diameter(i)) for i in every]
        spoken.append([('Going', None), ('back', None), ('to', None)]
                      + sum(([('the', None), (rows[i]['name'].split()[-1], None)] + reflux(i)[1:] for i in every), []))
    elif structure == 'respectively':
        spoken.append(sum(([('the', None)] + name(i) + diameter(i) for i in every), []) + [('with', None)]
                      + sum((reflux(i) for i in every), []) + [('respectively.', None)])
    else:  # before: each row's values said before its name
        tokens = []
        for i in every:
            part = reflux(i) + diameter(i) + [('at', None)] + name(i)
            tokens += part[:-1] + [(end(part[-1][0]), part[-1][1])]
        spoken.append(head(tokens))
    restated = rng.randrange(len(rows)) if rng.random() < 0.5 else None
    if restated is not None:  # an impression restating a row's reflux: in the rows' last segment, or a segment of its own
        words_ = [('Impression,', None)] + reflux(restated, ('impression', 'reflux'))
        spoken[-1:] = [spoken[-1] + words_] if rng.random() < 0.5 else [spoken[-1], words_]
    texts, truth = ['Venous duplex of the right leg for reflux.'], {}
    for tokens in spoken:
        for at, (word, tag) in enumerate(tokens):
            if tag is not None:
                truth.setdefault(tag, [len(texts), at, 0])[2] += 1
        texts.append(' '.join(word for word, _ in tokens))
    cited = {}

    def cite(tag):
        segment, start, count = truth[tag]
        tokens = texts[segment].split()[start:start + count]
        if style == 'dropped' or (style == 'mixed' and rng.random() < 0.5):
            tokens[-1] = tokens[-1].rstrip(MARKS) or tokens[-1]
        if style == 'case' and tokens[0][0].isalpha() and rng.random() < 0.5:
            tokens[0] = tokens[0][0].swapcase() + tokens[0][1:]
        cited[tag] = (f'S{segment + 1}', ' '.join(tokens))
        return src(*cited[tag])

    listed = {key: [i for i in every if rows[i]['table'] == key] for key in ('superficial', 'perforators')}
    if rng.random() < 0.3:  # the writer lists the rows by vein name, not in the spoken order
        listed = {key: sorted(indexes, key=lambda i: rows[i]['name']) for key, indexes in listed.items()}
    by_table = {}
    for key, indexes in listed.items():
        first = 'vein' if key == 'superficial' else 'perforator'
        by_table[key] = {'rows': [{'cells': [{'column': column, 'text': 'writer text', 'sources': [cite((i, tag))]}
                                             for column, tag in ((first, 'name'), ('diameter', 'diameter'),
                                                                 ('reflux', 'reflux'))]} for i in indexes]}
    sections = [{'section': 'study', 'items': [{'sentences': [sentence(src('S1'))]}]}]
    if restated is not None:
        sections.append({'section': 'impression',
                         'items': [{'sentences': [sentence(cite(('impression', 'reflux')))]}]})
    raw = {'template_fit': {'fits': True, 'better_template': '', 'why': ''}, 'sections': sections,
           'facts': [{'fact': key, 'item': 0, 'status': 'not_dictated', 'sources': [], 'missing': 'Not said.'}
                     for key in ('legs', 'extent', 'reflux_position', 'reflux_times', 'diameters', 'clot_notified')],
           'set_aside': [], 'tables': by_table}
    return structure, style, texts, raw, truth, cited, listed


class TheSurfacePropertyTests(Surface):
    """THE PROPERTY (D843 (A), as the lead's D879 (I1) - lane B's B6i - holds it): over generated notes in every
    punctuation style the paid writer uses - trailing punctuation kept or dropped, the case of a first word changed - no
    cell prints a copy whose surface (rule 2) differs from its citation's; EVERY CELL PRINTS ITS OWN COPY - the one said
    for it - or, where no stretch can tell the copies apart (a list said away from its rows' names, 'respectively', a
    return said with part of a name), NOTHING, its N2 item saying so (NO GUESS) - never another row's copy, and it is
    tagged on no other row's copy; a sentence that is no cell prints a copy reading as it cites; nothing a correct answer
    cites opens a must-act item but those; and every dictated word is printed or on the list exactly once."""
    CASES_A_SEED = 120
    SEEDS = (843, 1843, 2843)

    def test_no_cell_prints_another_surface_and_no_two_surfaces_exchange_copies(self):
        loose = lambda text: tuple(read_as(word) for word in text.split())  # noqa: E731
        for seed in self.SEEDS:
            rng = random.Random(seed)
            for number in range(self.CASES_A_SEED):
                structure, style, texts, raw, truth, cited, listed = generated(rng)
                with self.subTest(seed=seed, case=number, structure=structure, style=style):
                    stored = schema.read_answer(json.dumps(raw), template=self.template,
                                                other_template_ids=[other.id for other in self.others])
                    evaluation = checks.evaluate(self.template, stored, segments(texts), acts=(), typed={},
                                                 name_to_print='', username='', other_templates=self.titles,
                                                 practice_name='')
                    self.assertTrue(evaluation.readable, evaluation.reason)
                    words = evaluation.transcript.words
                    starts = [segment[0].position for segment in evaluation.transcript.segment_words]
                    own = {tag: tuple(range(starts[segment] + start, starts[segment] + start + count))
                           for tag, (segment, start, count) in truth.items()}
                    printed = {}
                    for key in ('superficial', 'perforators'):
                        for number_, item in enumerate(self.rows(evaluation, key)):
                            i = listed[key][number_]
                            for cell in item.sentences:
                                tag = (i, 'name' if cell.column in ('vein', 'perforator') else cell.column)
                                printed[tag] = (cell, tuple(sorted(cell.positions)))
                    if ('impression', 'reflux') in truth:
                        [impression] = evaluation.sections['impression'][0].sentences
                        printed[('impression', 'reflux')] = (impression, tuple(sorted(impression.positions)))
                    groups = {}
                    for tag, (segment, words_) in cited.items():
                        groups.setdefault((segment, loose(words_)), []).append(tag)
                    shown = {sentence_['id']: sentence_ for section in evaluation.review()['sections']
                             for item in section['items'] for sentence_ in item['sentences']}
                    unplaced = []
                    for (segment, surface), tags in groups.items():
                        for tag in tags:
                            cell, got = printed[tag]
                            if tag[0] == 'impression':  # a sentence: a copy reading as it cites
                                text = ' '.join(words[p].text for p in got)
                                self.assertEqual(loose(text), surface, f'{tag} prints {text!r}')
                                continue
                            if not got:
                                self.assertIn(cell.id, evaluation.unplaced, f'{texts} {cited}: {tag} printed nothing')
                                unplaced.append(('not_found', cell.id))
                                continue
                            self.assertEqual(got, own[tag], f'{texts} {cited}: {tag} prints {got}, not its own')
                            self.assertLessEqual(set(shown[cell.id]['same_words']), set(own[tag]), tag)
                    self.assertEqual(sorted(self.must_act(evaluation)), sorted(unplaced))
                    on_list = {}
                    for entry in evaluation.list_entries:
                        for position in entry['positions']:
                            on_list[position] = on_list.get(position, 0) + 1
                    for position in range(len(words)):
                        self.assertEqual((position in evaluation.printed) + on_list.get(position, 0), 1, position)


class TheCopyBySurfaceIsSignedTests(TableSignPathTests):
    """R7-WORDS-1's own input through every lane (round 7's words lens signed the swap so): the writer's answer replayed
    by lane T's stage, the page's own code for every click, the real Sign, both files and the hand-off - each reflux
    value printed, signed, coded and filed in its own row."""
    test_a_replayed_table_note_is_signed_shown_coded_and_printed_byte_for_byte = None
    test_t8_a_value_drawn_under_another_column_is_never_signed = None

    def replayed(self, name):
        self.assertEqual(name, 'table')
        case = CASES['r7w1_grouped_bare']
        template = library.load(*self.TEMPLATE)
        dictation = ds.dictation(self.membership, state=dm.Dictation.WRITING, template_id=template.id,
                                 template_version=template.version, now=NOW)
        dm.Dictation.objects.filter(pk=dictation.pk).update(template_sha256=template.sha256)
        dictation.refresh_from_db()
        text = ' '.join(case['texts'])
        transcript = dm.TranscriptVersion.objects.create(
            dictation=dictation, kind=dm.TranscriptVersion.DOCTOR, text=text, sha256=ds.sha(text), created_by=self.user,
            segments=segments(case['texts']))
        request = note_request.for_draft(dictation, transcript, template)
        message = {'id': 'msg_synthetic_replay_surface', 'type': 'message', 'role': 'assistant',
                   'model': note_request.NOTE_MODEL,
                   'content': [{'type': 'text', 'text': json.dumps(raw_of(case, template), ensure_ascii=False,
                                                                   separators=(',', ':'))}],
                   'stop_reason': 'end_turn', 'stop_sequence': None, 'usage': {'input_tokens': 0, 'output_tokens': 0}}
        (Path(settings.NOTE_REPLAY_DIR) / f'{request.sha256}.json').write_text(json.dumps(message), encoding='utf-8')
        job = dm.DictationJob.objects.create(dictation=dictation, kind=dm.DictationJob.WRITE_NOTE,
                                             state=dm.DictationJob.RUNNING, params={}, requested_by=self.user)
        outcome = stage.write_note(job, now=NOW)
        self.assertEqual(outcome.state, dm.DictationJob.SUCCEEDED, outcome)
        dictation.refresh_from_db()
        return dictation, template

    def test_each_reflux_value_of_a_grouped_list_is_signed_coded_and_filed_in_its_own_row(self):
        dictation, template, detail, page, body, answer = self.walk('table')
        self.assertShownSignedCodedPrinted(dictation, template, detail, page, body, answer)
        junction = 'Vein and segment: great saphenous vein at the junction; Diameter: 6 millimeters,; Reflux: .5 seconds,'
        thigh = 'Vein and segment: proximal thigh; Diameter: 5 millimeters.; Reflux: 5 seconds.'
        rows = [line['text'] for line in detail['review']['lines'] if line['kind'] == 'row']
        self.assertEqual(rows, [junction, thigh])
        signed = dm.NoteSignature.objects.get(dictation=dictation).text
        self.assertIn(junction, signed)
        self.assertIn(thigh, signed)
        self.assertEqual(dm.DictationLink.objects.get(dictation=dictation).revision.pasted_text, signed)
        tables_ = [part for part in self.word_paragraphs(self.downloaded(dictation, 'docx')) if isinstance(part, list)]
        by_first = {row[0]: row for table in tables_ for row in table}
        self.assertEqual(by_first['great saphenous vein at the junction'],
                         ['great saphenous vein at the junction', '6 millimeters,', '.5 seconds,'])
        self.assertEqual(by_first['proximal thigh'], ['proximal thigh', '5 millimeters.', '5 seconds.'])
        pdf = self.pdf_text(self.downloaded(dictation, 'pdf'))
        # the PDF wraps the long vein name in its cell; each value follows its own row's name
        self.assertIn('junction\n6 millimeters,\n.5 seconds,\nproximal thigh\n5 millimeters.\n5 seconds.\n', pdf)
