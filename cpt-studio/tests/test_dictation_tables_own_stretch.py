"""A ROW PRINTS ITS OWN SAYING; AN ANSWER TOUCHES ONLY WHAT ITS CARD NAMES (lane B's B6i: the lead's D879, after round
11 of the refutation - R11-WORDS-1, R11-WORDS-2 and R11-IDEN-1 - the fourth round in a row to find a table row printing
another row's copy of repeated words; two invariants in place of the tiers that each answered the last counterexample).

(I1) PLACEMENT BY THE ROW'S OWN STRETCH. While a table note's rows are checked by eye, the dictation is cut, in speech
     order, at every saying of any row's name - printed, unplaced or set aside by the writer - and a row's cell prints a
     copy of its cited words said inside that row's own stretch (the part its words are said in: after its name, or -
     where a column's values are said before the names, 'five millimeters at the mid thigh' - before it; a row named
     again later owns that later part too). When the row's own parts hold no copy: the copy the writer cited only when it
     is the only copy that reads as cited; else NO GUESS - the cell prints nothing and its must-act item says why, and
     its words stay on the list where they were said.
(I2) AN ANSWER TOUCHES ONLY WHAT ITS CARD NAMES. A used entry's card names every place its words print in; its Leave it
     out takes them out of that place alone, and when they print in more than one place it is offered once per place,
     each answer naming its place - never as a plain Leave it out. I2 holds even where I1 does not decide (the writer's
     own set-aside spanning two rows' values is built here so).

Every input is a round-11 input or its variant, cited in the paid writer's styles; made-up words only; nothing is sent
anywhere."""
from __future__ import annotations

import json

from dictation.note import checks
from tests.test_dictation_tables_copies import X, sentence, src
from tests.test_dictation_tables_sayings import STUDY_TEXT, Sayings, restart, spec

SPOKEN = ('great saphenous vein at the junction six point two millimeters six point two millimeters reflux two seconds '
          'proximal thigh six point two millimeters six point two millimeters no reflux')
SIX = 'six point two millimeters'


def stutter(words, kept):
    return {'segment': 'S2', 'words': words, 'why': 'repetition', 'kept_as': [src('S2', kept)]}


def three(name, diameter, reflux, first='vein'):
    """A row of (words, nth) specs: name, diameter, reflux."""
    return [X(first, ('S2',) + name), X('diameter', ('S2',) + diameter), X('reflux', ('S2',) + reflux)]


# R11-WORDS-1 (refute-r11/words/probe/w_two_stutters.py): both rows stutter the same value, each stutter set aside
# whole; the base in spoken numbers, one unpunctuated segment (the paid lab's p08), and its variants V1, V5-V9
TWO_STUTTERS = {
    'base_spoken_numbers': spec((STUDY_TEXT, SPOKEN), {'superficial': [
        three(('great saphenous vein at the junction', 1), (SIX, 1), ('reflux two seconds', 1)),
        three(('proximal thigh', 1), (SIX, 3), ('no reflux', 1))]},
        set_aside=[stutter(f'{SIX} {SIX}', SIX), stutter(f'{SIX} {SIX}', SIX)]),
    'v1_digits': spec((STUDY_TEXT, 'Mid thigh 5 millimeters 5 millimeters, reflux 2 seconds, below knee 5 millimeters 5 '
                                   'millimeters, reflux 3 seconds.'), {'superficial': [
        three(('Mid thigh', 1), ('5 millimeters', 1), ('reflux 2 seconds', 1)),
        three(('below knee', 1), ('5 millimeters', 3), ('reflux 3 seconds', 1))]},
        set_aside=[stutter('5 millimeters 5 millimeters,', '5 millimeters')] * 2),
    'v5_mixed_citation': spec((STUDY_TEXT, 'Mid thigh 5 millimeters 5 millimeters, reflux 2 seconds, below knee 5 '
                                           'millimeters 5 millimeters, reflux 3 seconds.'), {'superficial': [
        three(('Mid thigh', 1), ('5 millimeters', 1), ('reflux 2 seconds', 1)),
        three(('below knee', 1), ('5 millimeters,', 4), ('reflux 3 seconds', 1))]},
        set_aside=[stutter('5 millimeters 5 millimeters,', '5 millimeters')] * 2),
    'v6_pause_in_second': spec((STUDY_TEXT, 'Mid thigh 5 millimeters 5 millimeters, reflux 2 seconds, below knee 5 '
                                            'millimeters, 5 millimeters, reflux 3 seconds.'), {'superficial': [
        three(('Mid thigh', 1), ('5 millimeters', 1), ('reflux 2 seconds', 1)),
        three(('below knee', 1), ('5 millimeters', 3), ('reflux 3 seconds', 1))]},
        set_aside=[stutter('5 millimeters 5 millimeters,', '5 millimeters'),
                   stutter('5 millimeters, 5 millimeters,', '5 millimeters')]),
    'v8_two_legs': spec((STUDY_TEXT,
                         'right leg great saphenous vein at the junction six point two millimeters six point two '
                         'millimeters reflux two seconds proximal thigh five point one millimeters reflux one second at '
                         'the knee four point eight millimeters no reflux left leg great saphenous vein at the junction '
                         'seven point zero millimeters reflux three seconds proximal thigh six point two millimeters six '
                         'point two millimeters no reflux'), {'superficial': [
        three(('right leg great saphenous vein at the junction', 1), (SIX, 1), ('reflux two seconds', 1)),
        three(('proximal thigh', 1), ('five point one millimeters', 1), ('reflux one second', 1)),
        three(('at the knee', 1), ('four point eight millimeters', 1), ('no reflux', 1)),
        three(('left leg great saphenous vein at the junction', 1), ('seven point zero millimeters', 1),
              ('reflux three seconds', 1)),
        three(('proximal thigh', 2), (SIX, 3), ('no reflux', 2))]},
        set_aside=[stutter(f'{SIX} {SIX}', SIX), stutter(f'{SIX} {SIX}', SIX)]),
    'v9_two_tables': spec((STUDY_TEXT, 'mid thigh six millimeters six millimeters reflux two seconds mid calf perforator '
                                       'six millimeters six millimeters reflux one second'), {
        'superficial': [three(('mid thigh', 1), ('six millimeters', 1), ('reflux two seconds', 1))],
        'perforators': [three(('mid calf perforator', 1), ('six millimeters', 3), ('reflux one second', 1),
                              first='perforator')]},
        set_aside=[stutter('six millimeters six millimeters', 'six millimeters')] * 2),
}
# R11-WORDS-2 (refute-r11/words/probe/w_going_back.py): the proximal thigh's reflux said LATE with its name said again;
# the mid thigh stutters the same reflux, set aside whole; the 'going back to the proximal thigh' set aside as the paid
# writer's p05 did (kept as the name), or left unplaced (the control)
GOING_BACK_TEXT = ('proximal thigh six point six millimeters mid thigh five millimeters reflux two seconds reflux two '
                   'seconds going back to the proximal thigh reflux two seconds')
GOING_BACK_ROWS = {'superficial': [
    three(('proximal thigh', 1), ('six point six millimeters', 1), ('reflux two seconds', 3)),
    three(('mid thigh', 1), ('five millimeters', 1), ('reflux two seconds', 1))]}
GOING_BACK = {
    'going_back_set_aside': spec((STUDY_TEXT, GOING_BACK_TEXT), GOING_BACK_ROWS, set_aside=[
        stutter('reflux two seconds reflux two seconds', 'reflux two seconds'),
        stutter('going back to the proximal thigh', 'proximal thigh')]),
    'going_back_unplaced': spec((STUDY_TEXT, GOING_BACK_TEXT), GOING_BACK_ROWS, set_aside=[
        stutter('reflux two seconds reflux two seconds', 'reflux two seconds')]),
    'p05_words': spec((STUDY_TEXT, 'Proximal thigh 6.6 millimeters, mid thigh 5 millimeters, reflux 2.3 seconds reflux '
                                   '2.3 seconds, going back to the proximal thigh, reflux there was 2.3 seconds.'),
                      {'superficial': [three(('Proximal thigh', 1), ('6.6 millimeters', 1), ('2.3 seconds', 3)),
                                       three(('mid thigh', 1), ('5 millimeters', 1), ('2.3 seconds', 1))]},
                      set_aside=[stutter('reflux 2.3 seconds reflux 2.3 seconds', 'reflux 2.3 seconds'),
                                 stutter('going back to the proximal thigh', 'Proximal thigh')]),
}
# A RESTART whose set-aside the writer cited in the surface of the row's OWN saying (its capital M): the abandoned first
# saying is the one the set-aside takes - the copy no cell needs - and the row prints the saying its reflux follows
RESTART_OWN_SURFACE = {
    'aside_cites_the_rows_own_surface': restart('mid thigh 5 millimeters, Mid thigh 5 millimeters, reflux 2 seconds.',
                                                ('Mid thigh', 2), ('5 millimeters', 2), ('reflux 2 seconds', 1),
                                                'Mid thigh 5 millimeters,', kept='Mid thigh 5 millimeters'),
}
# TWO SET-ASIDES, ONE AFTER THE OTHER (round 9's generator, seed 3 case 100): the row restarts and the perforator stutters;
# the first set-aside takes the restart's second saying (its exact surface), and the second - the perforator's stutter -
# must then leave the row the one copy of its stretch still free, taking one of the stutter's own
TWO_ASIDES = {
    'restart_then_stutter': spec(
        (STUDY_TEXT, 'Distal thigh 4.5 millimeters distal thigh 4.5 millimeters reflux 2 seconds, mid calf perforator 4.5 '
                     'millimeters 4.5 millimeters, reflux 2 seconds.'),
        {'superficial': [three(('Distal thigh', 1), ('4.5 millimeters', 1), ('reflux 2 seconds', 1))],
         'perforators': [three(('mid calf perforator', 1), ('4.5 millimeters', 4), ('reflux 2 seconds', 2),
                               first='perforator')]},
        set_aside=[stutter('distal thigh 4.5 millimeters', 'distal thigh 4.5 millimeters'),
                   stutter('4.5 millimeters', '4.5 millimeters')]),
}
# A RETURN NAMING TWO ROWS AND A THIRD BY A PART OF ITS NAME (round 7's generator, case 567): 'the thigh' is no saying of
# the proximal thigh's name, so the words after the mid calf are not the proximal thigh's in any order - no side is
# read from them, and each row named again prints its own reflux
RETURNS = {
    'partial_name_after_the_named_rows': spec(
        (STUDY_TEXT, 'mid thigh 6 millimeters.', 'mid calf 5.2 millimeters.', 'proximal thigh 3.8 millimeters.',
         'Going back to the mid thigh, .5 seconds, and the mid calf, .5 seconds, and the thigh, .8 seconds.'),
        {'superficial': [
            [X('vein', ('S2', 'mid thigh')), X('diameter', ('S2', '6 millimeters')), X('reflux', ('S5', '.5 seconds', 1))],
            [X('vein', ('S3', 'mid calf')), X('diameter', ('S3', '5.2 millimeters')), X('reflux', ('S5', '.5 seconds', 2))],
            [X('vein', ('S4', 'proximal thigh')), X('diameter', ('S4', '3.8 millimeters')),
             X('reflux', ('S5', '.8 seconds'))]]}),
}
# R11-IDEN-1 (refute-r11/identity/probe/w2_case.py): the LATER row stutters, the writer sets aside the stutter's FIRST
# copy by its exact surface (the only copy said without its comma) and cites each row's value bare
IDEN_SECTIONS = {'study': [[sentence(src('S1'))]], 'deep': [[sentence(src('S3'))]]}
IDEN = {
    'iden_diameter': spec((STUDY_TEXT, 'Mid thigh 6 millimeters, reflux 2 seconds, below knee 6 millimeters 6 '
                                       'millimeters, reflux 3 seconds.', 'Deep veins compressible.'),
                          {'superficial': [three(('mid thigh', 1), ('6 millimeters', 1), ('reflux 2 seconds', 1)),
                                           three(('below knee', 1), ('6 millimeters', 3), ('reflux 3 seconds', 1))]},
                          sections=IDEN_SECTIONS,
                          set_aside=[{'segment': 'S2', 'words': '6 millimeters', 'why': 'repetition',
                                      'kept_as': [src('S2', '6 millimeters,')]}]),
    'iden_reflux': spec((STUDY_TEXT, 'Mid thigh 5 millimeters, no reflux, below knee 4 millimeters, no reflux no '
                                     'reflux.', 'Deep veins compressible.'),
                        {'superficial': [three(('mid thigh', 1), ('5 millimeters', 1), ('no reflux', 1)),
                                         three(('below knee', 1), ('4 millimeters', 1), ('no reflux', 3))]},
                        sections=IDEN_SECTIONS,
                        set_aside=[{'segment': 'S2', 'words': 'no reflux', 'why': 'repetition',
                                    'kept_as': [src('S2', 'no reflux.')]}]),
    'iden_comma_control': spec((STUDY_TEXT, 'Mid thigh 6 millimeters, reflux 2 seconds, below knee 6 millimeters 6 '
                                            'millimeters, reflux 3 seconds.', 'Deep veins compressible.'),
                               {'superficial': [three(('mid thigh', 1), ('6 millimeters,', 1), ('reflux 2 seconds,', 1)),
                                                three(('below knee', 1), ('6 millimeters,', 3),
                                                      ('reflux 3 seconds.', 1))]},
                               sections=IDEN_SECTIONS,
                               set_aside=[{'segment': 'S2', 'words': '6 millimeters', 'why': 'repetition',
                                           'kept_as': [src('S2', '6 millimeters,')]}]),
    # seed 31001 case 70 (the identity lens's own generator): across the two tables
    'iden_case_70_across_tables': spec(
        (STUDY_TEXT, 'Mid calf 4 millimeters, reflux 0.5 seconds, mid thigh 5 millimeters, reflux 2 seconds, thigh '
                     'perforator 4 millimeters 4 millimeters, no reflux.', 'Deep veins compressible.'),
        {'superficial': [three(('Mid calf', 1), ('4 millimeters', 1), ('reflux 0.5 seconds', 1)),
                         three(('mid thigh', 1), ('5 millimeters', 1), ('reflux 2 seconds', 1))],
         'perforators': [three(('thigh perforator', 1), ('4 millimeters', 3), ('no reflux', 1), first='perforator')]},
        sections=IDEN_SECTIONS,
        set_aside=[{'segment': 'S2', 'words': '4 millimeters', 'why': 'repetition',
                    'kept_as': [src('S2', '4 millimeters,')]}]),
}
# VALUES SAID BEFORE THEIR ROW'S NAME keep working: each value once; the same value by every row; a column said before
# the names and another after them; a stutter before the name set aside whole
VALUE_FIRST = {
    'said_once_before_the_name': spec((STUDY_TEXT, 'Five millimeters at the mid thigh with reflux two seconds, six '
                                                   'millimeters at the below knee with no reflux.'), {'superficial': [
        three(('mid thigh', 1), ('Five millimeters', 1), ('reflux two seconds', 1)),
        three(('below knee', 1), ('six millimeters', 1), ('no reflux', 1))]}),
    'the_same_value_before_each_name': spec((STUDY_TEXT, 'Five millimeters at the mid thigh, five millimeters at the '
                                                         'below knee, five millimeters at the mid calf.'), {'superficial': [
        [X('vein', ('S2', 'mid thigh')), X('diameter', ('S2', 'five millimeters', 1))],
        [X('vein', ('S2', 'below knee')), X('diameter', ('S2', 'five millimeters', 2))],
        [X('vein', ('S2', 'mid calf')), X('diameter', ('S2', 'five millimeters', 3))]]}),
    'diameter_before_reflux_after': spec((STUDY_TEXT, '5 millimeters at the junction with reflux 2 seconds, 5 '
                                                      'millimeters at the mid thigh with reflux 3 seconds.'),
                                         {'superficial': [
                                             three(('junction', 1), ('5 millimeters', 1), ('reflux 2 seconds', 1)),
                                             three(('mid thigh', 1), ('5 millimeters', 2), ('reflux 3 seconds', 1))]}),
    'a_stutter_before_the_name': spec((STUDY_TEXT, '5 millimeters 5 millimeters at the mid thigh, 5 millimeters at the '
                                                   'below knee.'), {'superficial': [
        [X('vein', ('S2', 'mid thigh')), X('diameter', ('S2', '5 millimeters', 1))],
        [X('vein', ('S2', 'below knee')), X('diameter', ('S2', '5 millimeters', 3))]]},
        set_aside=[stutter('5 millimeters 5 millimeters', '5 millimeters')]),
    # each value said before its row's name and again in a remark the writer prints as its own sentence: the remark's
    # copy is the sentence's, never a vote for which side of the names the column is said on
    'a_remark_repeats_each_value': spec(
        (STUDY_TEXT, '5 millimeters at the mid thigh, measuring 5 millimeters across, 6 millimeters at the below knee, '
                     'measuring 6 millimeters across.'), {'superficial': [
            [X('vein', ('S2', 'mid thigh')), X('diameter', ('S2', '5 millimeters', 1))],
            [X('vein', ('S2', 'below knee')), X('diameter', ('S2', '6 millimeters', 1))]]},
        sections={'study': [[sentence(src('S1'))]], 'impression': [[sentence(src('S2', 'measuring 5 millimeters across'))],
                                                                   [sentence(src('S2', 'measuring 6 millimeters across.'))]]}),
    # B6i's own generator (seed 1, case 91): the impression restates a row in its own words, in the same segment - a
    # name a sentence that is no cell prints, said once: it cuts, but is that row's place no more (its reflux is not the
    # one said after it - the junction's)
    'restated_in_the_impression': spec(
        (STUDY_TEXT, '7 millimeters, at the proximal thigh, reflux 3 seconds, 6 millimeters, at the junction, reflux 3 '
                     'seconds, impression proximal thigh 7 millimeters.'), {'superficial': [
            three(('proximal thigh', 1), ('7 millimeters', 1), ('reflux 3 seconds', 1)),
            three(('junction', 1), ('6 millimeters', 1), ('reflux 3 seconds', 2))]},
        sections={'study': [[sentence(src('S1'))]], 'impression': [[sentence(src('S2', 'proximal thigh 7 millimeters'))]]}),
}
# ROWS NAMED ALIKE, listed in another order than said: each saying of the shared name is the row's whose own value said
# once lies beside it, on its column's side - else the row's that has none anywhere - so the row listed first but said
# second never takes the first saying's copy of the value both rows say, and a value said between the two sayings is the
# earlier one's (the values said after the names) or the later one's (said before them)
ALIKE_OUT_OF_ORDER = {
    'values_after_the_names': spec((STUDY_TEXT, 'Right leg proximal thigh 5 millimeters, reflux 2 seconds, left leg '
                                                'proximal thigh 5 millimeters.'), {'superficial': [
        [X('vein', ('S2', 'proximal thigh', 2)), X('diameter', ('S2', '5 millimeters', 2))],
        three(('proximal thigh', 1), ('5 millimeters', 1), ('reflux 2 seconds', 1))]}),
    'values_before_the_names': spec((STUDY_TEXT, 'Right leg 5 millimeters with reflux 2 seconds at the proximal thigh, '
                                                 'left leg 5 millimeters with no reflux at the proximal thigh.'),
                                    {'superficial': [
        three(('proximal thigh', 2), ('5 millimeters', 2), ('no reflux', 1)),
        three(('proximal thigh', 1), ('5 millimeters', 1), ('reflux 2 seconds', 1))]}),
}
# A VALUE BOTH ROWS NAMED ALIKE CITE tells them nothing apart: the writer gave the right leg's proximal thigh the left
# leg's diameter, never said where the right one was - it is the left row's saying of the name, and the right row's cell
# is no guess (asked), never the left row's copy
SHARED_VALUE = spec((STUDY_TEXT, 'Right leg proximal thigh reflux 2 seconds, mid calf 5 millimeters, left leg proximal '
                                 'thigh 5 millimeters.'), {'superficial': [
    three(('proximal thigh', 1), ('5 millimeters', 1), ('reflux 2 seconds', 1)),
    [X('vein', ('S2', 'mid calf')), X('diameter', ('S2', '5 millimeters', 1))],
    [X('vein', ('S2', 'proximal thigh', 2)), X('diameter', ('S2', '5 millimeters', 2))]]})
# NO GUESS: the writer gave the junction row a diameter its own part never says; the words are said twice, each in
# another row's part - the junction's cell prints neither, its must-act item says why, and each row keeps its own
NO_GUESS = spec((STUDY_TEXT, 'Mid thigh 5 millimeters, reflux 2 seconds, below knee 5 millimeters, reflux 3 seconds, '
                             'junction reflux 4 seconds.'), {'superficial': [
    three(('Mid thigh', 1), ('5 millimeters', 1), ('reflux 2 seconds', 1)),
    three(('below knee', 1), ('5 millimeters', 2), ('reflux 3 seconds', 1)),
    three(('junction', 1), ('5 millimeters', 1), ('reflux 4 seconds', 1))]})
# I2 IN A TABLE, where no claim chooses: the writer set aside ONE run said once that holds BOTH rows' values (each value
# said once, so each cell prints its only copy) - a used entry whose words print in two rows
ONE_ASIDE_TWO_ROWS = spec((STUDY_TEXT, 'Mid thigh, below knee: 5 millimeters, 6 millimeters, reflux 2 seconds, reflux 3 '
                                       'seconds.'), {'superficial': [
    three(('Mid thigh', 1), ('5 millimeters', 1), ('reflux 2 seconds', 1)),
    three(('below knee', 1), ('6 millimeters', 1), ('reflux 3 seconds', 1))]},
    set_aside=[{'segment': 'S2', 'words': '5 millimeters, 6 millimeters,', 'why': 'not_for_the_note', 'kept_as': []}])


class OwnStretch(Sayings):
    def all_cases(self):
        return {**TWO_STUTTERS, **GOING_BACK, **IDEN, **VALUE_FIRST, **RESTART_OWN_SURFACE, **TWO_ASIDES, **RETURNS}

    def cell(self, evaluation, key, number, column):
        item = self.rows(evaluation, key)[number - 1]
        return next(each for each in item.sentences if each.column == column)

    def own(self, evaluation, case, key, number):
        """Every position said for row ``number`` of ``key``: each cell's own copy (the case's truth), every copy of the
        same words said right against it, without a word between (its stutter), and its name wherever said when no
        other row is named alike - built here from the case, not taken from the code it checks."""
        own = set()
        names = [rows[0][1][0][1].lower() for rows in [row for each in case['tables'].values() for row in each]]
        for column, sources in case['tables'][key][number - 1]:
            for segment, words, nth in sources:
                runs = checks.occurrences(evaluation.transcript, src(segment, words))
                if column in ('vein', 'perforator') and names.count(words.lower()) == 1:
                    for run in runs:  # its own name, said again: its own words wherever said
                        own.update(run)
                at = nth - 1
                own.update(runs[at])
                low, high = at, at
                while low > 0 and runs[low - 1][-1] + 1 == runs[low][0]:
                    low -= 1
                    own.update(runs[low])
                while high + 1 < len(runs) and runs[high][-1] + 1 == runs[high + 1][0]:
                    high += 1
                    own.update(runs[high])
        return own


class EachRowPrintsItsOwnSayingTests(OwnStretch):
    """I1: in every round-11 input and its variants every cell prints a copy said in its own row's part."""

    def test_every_cell_prints_a_copy_of_its_own_rows_part(self):
        for name, case in self.all_cases().items():
            with self.subTest(name):
                evaluation = self.evaluate(case)
                self.assertTrue(evaluation.readable, evaluation.reason)
                for key, rows in case['tables'].items():
                    for number, cells in enumerate(rows, 1):
                        own = self.own(evaluation, case, key, number)
                        for column, _ in cells:
                            printed = self.cell(evaluation, key, number, column).positions
                            self.assertTrue(printed, (key, number, column))
                            self.assertLessEqual(printed, own, (key, number, column, sorted(printed), sorted(own)))

    def test_r11_iden_1_the_set_aside_holds_the_stutter_never_the_rows_own_copy(self):
        for name in ('iden_diameter', 'iden_reflux', 'iden_comma_control', 'iden_case_70_across_tables'):
            with self.subTest(name):
                case = IDEN[name]
                evaluation = self.evaluate(case)
                key, number = ('perforators', 1) if name == 'iden_case_70_across_tables' else ('superficial', 2)
                column = 'reflux' if name == 'iden_reflux' else 'diameter'
                words = dict(case['tables'][key][number - 1])[column][0][1]
                found = checks.occurrences(evaluation.transcript, src('S2', words))
                stuttering = set(found[-1]) | set(found[-2])
                listed = [entry for entry in evaluation.review()['not_in_note'] if entry['reason'] == 'repetition']
                self.assertEqual(len(listed), 1)
                self.assertLessEqual(set(listed[0]['positions']), stuttering, listed[0])

    def test_r11_words_2_the_late_reflux_is_the_returning_rows_in_both_styles(self):
        for name, case in GOING_BACK.items():
            with self.subTest(name):
                evaluation = self.evaluate(case)
                late = self.truth(evaluation, case, 'superficial', 1, 'reflux')
                self.assertEqual(self.cell(evaluation, 'superficial', 1, 'reflux').positions, late)

    def test_values_said_before_their_rows_name_keep_working(self):
        for name, case in VALUE_FIRST.items():
            with self.subTest(name):
                evaluation = self.evaluate(case)
                for number, cells in enumerate(case['tables']['superficial'], 1):
                    for column, _ in cells:
                        if column == 'diameter' and name == 'a_stutter_before_the_name' and number == 1:
                            continue  # the stuttering row prints a copy of its own stutter (the next test)
                        self.assertEqual(self.cell(evaluation, 'superficial', number, column).positions,
                                         self.truth(evaluation, case, 'superficial', number, column),
                                         (number, column))
        evaluation = self.evaluate(VALUE_FIRST['a_stutter_before_the_name'])
        run = set(checks.occurrences(evaluation.transcript, src('S2', '5 millimeters 5 millimeters'))[0])
        self.assertLessEqual(self.cell(evaluation, 'superficial', 1, 'diameter').positions, run)

    def test_rows_named_alike_listed_out_of_spoken_order_each_print_their_own(self):
        for name, case in ALIKE_OUT_OF_ORDER.items():
            with self.subTest(name):
                evaluation = self.evaluate(case)
                self.assertTrue(evaluation.readable, evaluation.reason)
                for number, cells in enumerate(case['tables']['superficial'], 1):
                    for column, _ in cells:
                        self.assertEqual(self.cell(evaluation, 'superficial', number, column).positions,
                                         self.truth(evaluation, case, 'superficial', number, column), (number, column))

    def test_a_value_both_rows_named_alike_cite_tells_them_nothing_apart(self):
        evaluation = self.evaluate(SHARED_VALUE)
        self.assertEqual(self.cell(evaluation, 'superficial', 1, 'diameter').positions, set())
        for number, column in ((1, 'vein'), (1, 'reflux'), (2, 'vein'), (2, 'diameter'), (3, 'vein'), (3, 'diameter')):
            self.assertEqual(self.cell(evaluation, 'superficial', number, column).positions,
                             self.truth(evaluation, SHARED_VALUE, 'superficial', number, column), (number, column))

    def test_a_set_aside_never_takes_the_one_copy_a_row_has_left(self):
        evaluation = self.evaluate(TWO_ASIDES['restart_then_stutter'])
        review = evaluation.review()
        self.assertEqual(review['used_and_set_aside'], [], 'no set-aside holds a copy a cell prints')
        self.assertEqual(self.cell(evaluation, 'superficial', 1, 'diameter').positions,
                         self.truth(evaluation, TWO_ASIDES['restart_then_stutter'], 'superficial', 1, 'diameter'))

    def test_no_guess_the_cell_prints_nothing_and_says_why(self):
        evaluation = self.evaluate(NO_GUESS)
        self.assertEqual(self.cell(evaluation, 'superficial', 3, 'diameter').positions, set())
        for number in (1, 2):  # each row that said it keeps its own copy, printed once
            self.assertEqual(self.cell(evaluation, 'superficial', number, 'diameter').positions,
                             self.truth(evaluation, NO_GUESS, 'superficial', number, 'diameter'))
        cell = self.cell(evaluation, 'superficial', 3, 'diameter')
        item = next(each for each in evaluation.review()['items'] if each['sentence'] == cell.id)
        self.assertEqual(item['kind'], 'not_found')
        self.assertIn('more than once', item['label'])
        self.assertNotIn('Not found in your dictation', item['label'])
        self.assertEqual([choice['choice'] for choice in item['choices']], ['keep_own', 'edit', 'delete'])
        self.assertFalse([each for each in evaluation.open if each['kind'] == 'used_twice'])
        self.assertFalse(evaluation.can_sign())


class TheViewMarksARowOnlyOnItsOwnWordsTests(OwnStretch):
    """I1 in the dictation view beside the table: a row is tagged only on words said in its own part."""

    def test_no_row_is_tagged_on_another_rows_words(self):
        for name, case in self.all_cases().items():
            with self.subTest(name):
                evaluation = self.evaluate(case)
                cells = self.shown_cells(evaluation)
                for key, rows in case['tables'].items():
                    for number, _ in enumerate(rows, 1):
                        own = self.own(evaluation, case, key, number)
                        for cell in self.rows(evaluation, key)[number - 1].sentences:
                            shown = cells[cell.id]
                            tagged = set(shown['positions']) | set(shown.get('same_words') or ())
                            self.assertLessEqual(tagged, own, (key, number, cell.column, sorted(tagged - own)))


class AnAnswerTouchesOnlyWhatItsCardNamesTests(OwnStretch):
    """I2: every press of every answer, in every order, changes only the places its card names - read from the card's
    own words: the place of each sentence or cell it changes, as the page names it, is in the label of the button
    pressed (a used-twice item's: in its own label or its other choices', one a place)."""

    def place(self, evaluation, sentence_id):
        """Where a sentence prints, in the page's words - built here, not taken from the code it checks."""
        found = evaluation.find_sentence(sentence_id)
        item, _, sentence_ = found
        section = evaluation.template.section[item.section]
        if item.row:
            rows = [each for each in evaluation.sections[item.section] if each.row]
            column = dict(section['columns'])[sentence_.column]
            return f"{section['title']}, row {rows.index(item) + 1}, {column}"
        return section['title']

    def presses(self, case):
        """Every press of every entry answer and used-twice choice the page offers, in every order (depth 6):
        [(the card's words, the label, the places it changed)]."""
        out = []

        def walk(acts, depth):
            evaluation = self.evaluate(case, acts)
            review = evaluation.review()
            options = []
            for entry in review['not_in_note'] + review['used_and_set_aside']:
                if entry['decided'] or not entry['choices']:
                    continue
                for choice in entry['choices']:
                    op = {'op': 'decide', 'start': entry['start'], 'end': entry['end'], 'choice': choice['choice']}
                    if choice['choice'] == 'put_back' and entry['offers']:
                        options += [('', f"{choice['label']} into {offer['section_title']}",
                                     dict(op, sentence=offer['sentence'])) for offer in entry['offers']]
                    else:
                        options.append(('', choice['label'], op))
            for item in review['items']:
                if item['kind'] == 'used_twice':  # the item names each place, one choice a place
                    named = ' '.join([item['label']] + [choice['label'] for choice in item['choices']])
                    options += [(named, choice['label'], choice['op']) for choice in item['choices']]
            if not options or depth >= 6:
                return
            before = {sentence_.id: set(sentence_.positions) for sentence_ in evaluation.dictated()}
            for card, label, op in options:
                after_acts = self.act(case, acts, op)
                after = self.evaluate(case, after_acts)
                now = {sentence_.id: set(sentence_.positions) for sentence_ in after.dictated()}
                changed = [sid for sid in before if before[sid] != now.get(sid, set())]
                out.append((card, label, [self.place(evaluation, sid) for sid in changed]))
                walk(after_acts, depth + 1)
        walk([], 0)
        return out

    def test_every_press_names_every_place_it_changes(self):
        cases = {**self.all_cases(), 'one_aside_two_rows': ONE_ASIDE_TWO_ROWS}
        for name, case in cases.items():
            with self.subTest(name):
                for card, label, places in self.presses(case):
                    for where in places:
                        self.assertIn(where, f'{card} {label}', (card, label, places))

    def test_a_used_entry_printing_in_two_rows_is_offered_once_per_row_never_a_plain_leave_it_out(self):
        evaluation = self.evaluate(ONE_ASIDE_TWO_ROWS)
        review = evaluation.review()
        used = [entry for entry in review['used_and_set_aside'] if not entry['decided']]
        self.assertEqual(len(used), 1)
        labels = [choice['label'] for choice in used[0]['choices']]
        self.assertNotIn('Leave it out', labels)
        self.assertEqual(labels, ['Keep it in the note', 'Leave it out of Superficial veins, row 1, Diameter',
                                  'Leave it out of Superficial veins, row 2, Diameter'])
        self.assertTrue(all(choice['choice'].startswith('leave_out_of:') for choice in used[0]['choices'][1:]))
        # each answer takes the words out of the row it names, and no other
        for number, choice in ((1, used[0]['choices'][1]), (2, used[0]['choices'][2])):
            op = {'op': 'decide', 'start': used[0]['start'], 'end': used[0]['end'], 'choice': choice['choice']}
            made = self.act(ONE_ASIDE_TWO_ROWS, [], op)
            self.assertEqual((made[-1][4], made[-1][5]['sentence']), ('leave_out_of', choice['choice'].split(':', 1)[1]))
            after = self.evaluate(ONE_ASIDE_TWO_ROWS, made)
            for other in (1, 2):
                diameter = self.cell(after, 'superficial', other, 'diameter')
                self.assertEqual(bool(diameter.positions), other != number, (number, other))
        # a plain Leave it out is refused
        with self.assertRaises(checks.OpRefused):
            checks.validate_op(evaluation, {'op': 'decide', 'start': used[0]['start'], 'end': used[0]['end'],
                                            'choice': 'leave_out'})

    def test_r11_words_1_no_answer_empties_a_row_but_through_its_own_card(self):
        for name, case in TWO_STUTTERS.items():
            with self.subTest(name):
                for card, label, places in self.presses(case):
                    self.assertLessEqual(len(places), 1, (card, label, places))


class TheClaimRuleIsBumpedTests(Sayings):
    """A table draft holding an act recorded under B6h's rule is not replayed under this one: it reads 'replay'."""

    def test_an_act_recorded_under_b6hs_rule_reads_replay(self):
        case = TWO_STUTTERS['v1_digits']
        evaluation = self.evaluate(case)
        self.assertNotEqual(checks.TABLE_CLAIM, 'by-eye/set-asides-first-one-saying-one-order/5')
        entry = next(each for each in evaluation.review()['not_in_note'] + evaluation.review()['used_and_set_aside']
                     if each['choices'])
        old = ('decision', 1, entry['start'], entry['end'], entry['choices'][0]['choice'],
               {'after_edit': 0, 'claim': 'by-eye/set-asides-first-one-saying-one-order/5'})
        replayed = self.evaluate(case, [old])
        self.assertFalse(replayed.readable)
        self.assertEqual(replayed.reason, 'replay')
        made = self.act(case, [], {'op': 'decide', 'start': entry['start'], 'end': entry['end'],
                                   'choice': entry['choices'][0]['choice']})
        self.assertEqual(json.loads(json.dumps(made))[0][5]['claim'], checks.TABLE_CLAIM)
        self.assertTrue(self.evaluate(case, made).readable)
