"""B6g's ONE ORDER AND B6h's PLACE OF A ROW'S NAME - THEIR TESTS RETIRED, THEIR INPUTS PINNED AS FIXED CASES (lane B's
B6j: the lead's D885 (2) - the coded copy rules deleted, not repaired).

This module held round 9's R9-WORDS-2 and its variants under B6g's one order and B6h's placing of each row at the saying
of its name (round 10's R10-WORDS-1), and R10-VIEW-2's used card. The copy rules are gone
(tests/test_dictation_tables_cited.py). What it holds now: the specs as their authors wrote them;
TheRetiredTestsCasesTests - every spec its retired tests built an answer from, a fixed case of
tests/dictation_coded_rule_cases.py ('one_order/<n>', its truth stated per cell); and the tests no copy rule decided,
kept: the claim rule's name moves with what a cell claims, two sentences of a table note's section are labelled apart by
their own words, and the list's and the acts' parked sentences say so.
Each retired test and its replacement: B6j's step 5 commit message and BUILD-LOG. Made-up words only; nothing is sent
anywhere."""
from __future__ import annotations

from django.test import SimpleTestCase

from dictation import library
from dictation.note import checks
from tests import dictation_table_support as tables
from tests.test_dictation_tables_copies import X, sentence, src
from tests.test_dictation_tables_sayings import STUDY_TEXT, Sayings, read_as, spec
from tests import dictation_coded_rule_cases as coded


def stutter(name='5 millimeters 5 millimeters,'):
    return {'segment': 'S2', 'words': name, 'why': 'repetition', 'kept_as': [src('S2', '5 millimeters')]}


def row(vein, diameter_nth, reflux, first='vein'):
    return [X(first, ('S2', vein)), X('diameter', ('S2', '5 millimeters', diameter_nth)), X('reflux', ('S2', reflux))]


# R9-WORDS-2's own input (refute-r9/words/probe/tbl_cases.py g1_13c_same_table): the mid calf's stutter set aside WHOLE
# as one entry; below knee says the same diameter
SAME_TABLE = spec((STUDY_TEXT, 'Mid calf 5 millimeters 5 millimeters, reflux 2 seconds, below knee 5 millimeters, reflux '
                               '3 seconds.'),
                  {'superficial': [row('Mid calf', 1, 'reflux 2 seconds'), row('below knee', 3, 'reflux 3 seconds')]},
                  set_aside=[stutter()])
# its variants: across tables (g1_13b), the stutter in the later row (the mirror), three rows, the rows listed against
# the spoken order, and the stutter's set-aside cited with the copy's comma
VARIANTS = {
    'across_tables': spec((STUDY_TEXT, 'Mid calf 5 millimeters 5 millimeters, reflux 2 seconds, thigh perforator 5 '
                                       'millimeters, reflux 3 seconds.'),
                          {'superficial': [row('Mid calf', 1, 'reflux 2 seconds')],
                           'perforators': [row('thigh perforator', 3, 'reflux 3 seconds', first='perforator')]},
                          set_aside=[stutter()]),
    'the_later_row_stutters': spec((STUDY_TEXT, 'Mid calf 5 millimeters, reflux 2 seconds, below knee 5 millimeters 5 '
                                                'millimeters, reflux 3 seconds.'),
                                   {'superficial': [row('Mid calf', 1, 'reflux 2 seconds'),
                                                    row('below knee', 2, 'reflux 3 seconds')]},
                                   set_aside=[stutter()]),
    'three_rows': spec((STUDY_TEXT, 'Junction 5 millimeters, reflux 2 seconds, mid calf 5 millimeters 5 millimeters, '
                                    'reflux 3 seconds, below knee 5 millimeters, reflux 4 seconds.'),
                       {'superficial': [row('Junction', 1, 'reflux 2 seconds'), row('mid calf', 2, 'reflux 3 seconds'),
                                        row('below knee', 4, 'reflux 4 seconds')]},
                       set_aside=[stutter()]),
    'rows_against_the_spoken_order': spec((STUDY_TEXT, 'Mid calf 5 millimeters 5 millimeters, reflux 2 seconds, below '
                                                       'knee 5 millimeters, reflux 3 seconds.'),
                                          {'superficial': [row('below knee', 3, 'reflux 3 seconds'),
                                                           row('Mid calf', 1, 'reflux 2 seconds')]},
                                          set_aside=[stutter()]),
    'the_set_aside_cites_the_comma': spec((STUDY_TEXT, 'Mid calf 5 millimeters, 5 millimeters, reflux 2 seconds, below '
                                                       'knee 5 millimeters, reflux 3 seconds.'),
                                          {'superficial': [row('Mid calf', 2, 'reflux 2 seconds'),
                                                           row('below knee', 3, 'reflux 3 seconds')]},
                                          set_aside=[stutter('5 millimeters, 5 millimeters,')]),
}
# R9-WORDS-2's g2_164 (the refuter's generator, seed 2 case 164): a restart whose first saying the writer sets aside
# holds a copy of the value inside a LONGER run (kept as that run), the mid thigh's stutter set aside whole, two
# self-corrections, and the perforator says the value too - the mid thigh row takes its own stutter, not the restart's
G2_164_TEXT = ('Small saphenous vein at the junction 6 millimeters small saphenous vein at the junction 6 millimeters '
               'reflux 2 seconds, mid thigh 6 millimeters 6 millimeters, reflux 0.5 seconds, great saphenous vein at '
               'the junction 6 millimeters, I mean, 5 millimeters, reflux 2 seconds, mid thigh perforator 7 '
               'millimeters, I mean, 6 millimeters, reflux 2 seconds.')
VARIANTS['g2_164'] = spec(
    (STUDY_TEXT, G2_164_TEXT, 'Impression: small saphenous vein at the junction 6 millimeters reflux 2 seconds.'),
    {'superficial': [[X('vein', ('S2', 'Small saphenous vein at the junction')), X('diameter', ('S2', '6 millimeters', 1)),
                      X('reflux', ('S2', 'reflux 2 seconds,'))],
                     [X('vein', ('S2', 'mid thigh')), X('diameter', ('S2', '6 millimeters', 3)),
                      X('reflux', ('S2', 'reflux 0.5 seconds,'))],
                     [X('vein', ('S2', 'great saphenous vein at the junction')), X('diameter', ('S2', '5 millimeters')),
                      X('reflux', ('S2', 'reflux 2 seconds', 2))]],
     'perforators': [[X('perforator', ('S2', 'mid thigh perforator')), X('diameter', ('S2', '6 millimeters', 6)),
                      X('reflux', ('S2', 'reflux 2 seconds', 3))]]},
    sections={'study': [[sentence(src('S1'))]],
              'impression': [[sentence(src('S3', 'small saphenous vein at the junction 6 millimeters reflux 2 seconds.'))]]},
    set_aside=[{'segment': 'S2', 'words': 'small saphenous vein at the junction 6 millimeters', 'why': 'repetition',
                'kept_as': [src('S2', 'small saphenous vein at the junction 6 millimeters')]},
               {'segment': 'S2', 'words': '6 millimeters 6 millimeters,', 'why': 'repetition',
                'kept_as': [src('S2', '6 millimeters')]},
               {'segment': 'S2', 'words': '6 millimeters, I mean,', 'why': 'self_correction',
                'kept_as': [src('S2', '5 millimeters')]},
               {'segment': 'S2', 'words': '7 millimeters, I mean,', 'why': 'self_correction',
                'kept_as': [src('S2', '6 millimeters')]}])
STUTTERS = {'SAME_TABLE': ('superficial', 1), 'across_tables': ('superficial', 1), 'g2_164': ('superficial', 2),
            'the_later_row_stutters': ('superficial', 2), 'three_rows': ('superficial', 2),
            'rows_against_the_spoken_order': ('superficial', 2), 'the_set_aside_cites_the_comma': ('superficial', 1)}


class OneOrderTests(Sayings):
    """W (R9-WORDS-2): every row prints a copy of its own saying - the stuttering row a copy of its stutter, every other
    row the copy said with it - and no answer takes a value out of a row other than the one whose words its card
    strikes; the used entry is labelled Leave it out and names no copy as kept."""

    def cases(self):
        return [('SAME_TABLE', SAME_TABLE)] + list(VARIANTS.items())

    def stutter_run(self, evaluation, case):
        stutter = next(each for each in case['set_aside'] if each['kept_as'] == [src('S2', '5 millimeters')]
                       or each['words'] == '6 millimeters 6 millimeters,')
        found = checks.occurrences(evaluation.transcript, src('S2', stutter['words']))
        self.assertEqual(len(found), 1)
        return set(found[0])

    def diameter(self, evaluation, key, number):
        item = [each for each in evaluation.sections[key] if each.row][number - 1]
        return next(cell for cell in item.sentences if cell.column == 'diameter')

    def diameters(self, evaluation, case):
        return {(key, number): checks.print_cell(evaluation.transcript.words[position].text for position in
                                                 sorted(self.diameter(evaluation, key, number).positions))
                for key in ('superficial', 'perforators') for number, _ in enumerate(case['tables'].get(key, ()), 1)}

    def test_the_claim_rule_is_bumped(self):
        """B6f's rule (3) and - since the lead's D862 (W), lane B's B6h - B6g's (4): an act recorded under either is not
        replayed under this claim, which places rows and set-asides otherwise."""
        for old in ('by-eye/set-asides-first-one-saying/3', 'by-eye/set-asides-first-one-saying-one-order/4'):
            with self.subTest(old):
                self.assertNotEqual(checks.TABLE_CLAIM, old)
                library._loaded.clear()
                session = tables.TableSession()
                evaluation = session.evaluation()
                typed = next(sentence_ for item in evaluation.sections['study'] for sentence_ in item.sentences)
                session.acts = [('edit', 1, {'op': 'edit', 'sentence': typed.id, 'text': 'Typed study line.',
                                             'claim': old})]
                session.edits = 1
                after = session.evaluation()
                self.assertEqual((after.readable, after.reason), (False, 'replay'))


# R10-WORDS-1's own inputs (round 10's words lens: refute-r10/words/probe/p3_w_consistent.py, p5_w_natural.py, its
# signed name_restart) and round 10's w_abandoned shapes: an earlier, abandoned start of the stuttering row's name, said
# before another row - set aside in the paid writer's style (its trailing comma dropped, its capital lowered), cited
# exactly, set aside as a self-correction, or left unplaced; a spoken heading in front; and the stuttering row said with
# no word of it said once (its reflux the other row's too)
ABANDONED = 'Mid calf, below knee 5 millimeters, reflux 3 seconds, mid calf 5 millimeters 5 millimeters, reflux 2 seconds.'


def abandoned(text=ABANDONED, aside=None, why='repetition', kept='mid calf', more=(), stuttered='5 millimeters 5 '
              'millimeters,', reflux=('reflux 2 seconds', 'reflux 3 seconds')):
    return spec((STUDY_TEXT, text), {'superficial': [
        [X('vein', ('S2', 'mid calf', 2)), X('diameter', ('S2', '5 millimeters', 2)), X('reflux', ('S2', reflux[0]))],
        [X('vein', ('S2', 'below knee')), X('diameter', ('S2', '5 millimeters', 1)), X('reflux', ('S2', reflux[1]))]]},
        set_aside=list(more) + ([{'segment': 'S2', 'words': aside, 'why': why, 'kept_as': [src('S2', kept)]}]
                                if aside else []) + [stutter(stuttered)])


HEADING = ('Superficial veins, mid calf, below knee 5 millimeters, reflux 3 seconds, mid calf 5 millimeters 5 millimeters, '
           'reflux 2 seconds.')
SHARED_REFLUX = ('Superficial veins, mid calf, below knee 5 millimeters, reflux 2 seconds, mid calf 5 millimeters 5 '
                 'millimeters, reflux 2 seconds.')
COMMAND = {'segment': 'S2', 'words': 'Superficial veins,', 'why': 'spoken_command', 'kept_as': []}
ABANDONED_CASES = {
    'aside_lower': abandoned(aside='mid calf'),
    'aside_exact': abandoned(aside='Mid calf,'),
    'aside_selfcorr_lower': abandoned(aside='mid calf', why='self_correction', kept='below knee'),
    'unplaced (name_restart)': abandoned(),
    'spoken_heading (p5)': abandoned(HEADING, aside='mid calf', more=[COMMAND], stuttered='5 millimeters 5 millimeters'),
    'no word of the row said once': abandoned(SHARED_REFLUX, more=[COMMAND], reflux=('reflux 2 seconds', 'reflux 2 seconds')),
}
# the stuttering row's reflux the second 'reflux 2 seconds', the other row's the first
ABANDONED_CASES['no word of the row said once']['tables']['superficial'][0][2] = X('reflux', ('S2', 'reflux 2 seconds', 2))
# w_abandoned's seed 2 note 53: neither row has a word said once - a restart before, the stutter after
NEITHER = spec((STUDY_TEXT, 'Superficial veins, mid thigh, proximal thigh 6 millimeters, proximal thigh 6 millimeters, '
                            'reflux 1.6 seconds, mid thigh 6 millimeters 6 millimeters, reflux 1.6 seconds.'),
               {'superficial': [[X('vein', ('S2', 'proximal thigh', 2)), X('diameter', ('S2', '6 millimeters', 2)),
                                 X('reflux', ('S2', 'reflux 1.6 seconds', 1))],
                                [X('vein', ('S2', 'mid thigh', 2)), X('diameter', ('S2', '6 millimeters', 3)),
                                 X('reflux', ('S2', 'reflux 1.6 seconds', 2))]]},
               set_aside=[COMMAND, {'segment': 'S2', 'words': 'proximal thigh 6 millimeters,', 'why': 'repetition',
                                    'kept_as': [src('S2', 'proximal thigh 6 millimeters')]},
                          {'segment': 'S2', 'words': '6 millimeters 6 millimeters,', 'why': 'repetition',
                           'kept_as': [src('S2', '6 millimeters')]}])
# a row said first whose only word said once comes late (the mid calf's reflux, said again with its name after the
# next row): the next row stutters, its stutter set aside whole - placed by that late word, the mid calf row would come
# after the below knee row, which would take the mid calf's own copy and leave the mid calf on the stutter
LATE = spec((STUDY_TEXT, 'Mid calf 5 millimeters, below knee 5 millimeters 5 millimeters, reflux 3 seconds, mid calf reflux 2 '
                         'seconds.'),
            {'superficial': [[X('vein', ('S2', 'Mid calf', 1)), X('diameter', ('S2', '5 millimeters', 1)),
                              X('reflux', ('S2', 'reflux 2 seconds'))],
                             [X('vein', ('S2', 'below knee')), X('diameter', ('S2', '5 millimeters', 2)),
                              X('reflux', ('S2', 'reflux 3 seconds'))]]},
            set_aside=[stutter('5 millimeters 5 millimeters,')])
STUTTERING = {'neither row said once': 2, 'a late word of the row said once': 2}


class TheLabelsApartInATableNoteTests(Sayings):
    """R9-VIEW-1 in a table note: two Deep veins sentences sharing one dictated word - each button names its own
    sentence's words, and sends its own act."""

    def test_two_deep_veins_sentences_are_labelled_by_their_own_words(self):
        case = spec((STUDY_TEXT, 'Common femoral vein compressible with no reflux.',
                     'Great saphenous vein at the junction 6 millimeters, reflux 2 seconds.'),
                    {'superficial': [[X('vein', ('S3', 'Great saphenous vein at the junction')),
                                      X('diameter', ('S3', '6 millimeters')), X('reflux', ('S3', 'reflux 2 seconds.'))]]},
                    sections={'study': [[sentence(src('S1'))]],
                              'deep': [[sentence(src('S2', 'Common femoral vein compressible'))],
                                       [sentence(src('S2', 'compressible with no reflux.'))]]})
        evaluation = self.evaluate(case)
        [item] = [each for each in evaluation.review()['items'] if each['kind'] == 'used_twice']
        labels = [choice['label'] for choice in item['choices']]
        # the lead's D862 (B) (lane B's B6h, R10-VIEW-1): the words that tell the two apart first
        self.assertEqual(labels, ['Keep it in “Common femoral vein compressible.” (Deep veins)',
                                  'Keep it in “Compressible with no reflux.” (Deep veins)'])
        for choice in item['choices']:
            after = self.evaluate(case, self.act(case, [], choice['op']))
            kept = after.find_sentence(choice['op']['sentence'])[2]
            self.assertIn('compressible', after.sentence_text(kept).lower())


class TheDocumentsSayWhatShipsB6gTests(SimpleTestCase):
    """R9-WORDS-3 and R9-GATE-2 (D859 (L)): one saying claims only when one is wholly free - the documents no longer say a
    row never prints words from two sayings; and the list's and the acts' sentences about row items, keep_printed and a
    chained row's Delete are named parked; an entry whose words a sentence prints offers Keep it in the note / Leave it
    out, never Keep both / Keep the printed one."""

    def test_r9_gate_2_the_parked_sentences_of_the_list_and_the_acts(self):
        docs = ' '.join(checks.__doc__.split())
        self.assertIn("with the parked check on, the words of a table's part are its row item's", docs)
        self.assertIn("With the parked check on, D811's keep_printed records", docs)
        self.assertIn('An entry whose words a sentence prints - in any note - offers Keep it in the note and Leave it '
                      'out', docs)
        self.assertNotIn("A self-correction's or a repetition's entry offers Keep both (Put it back, into release 4.2's "
                         "places) and Keep the printed one (Leave it out), and shows", docs)


class TheRetiredTestsCasesTests(coded.FixedCasePins, SimpleTestCase):
    """The specs this module's retired tests built their answers from, each a fixed case of
    tests/dictation_coded_rule_cases.py named 'one_order/<n>' (its origin the retired tests, its truth stated per cell),
    pinned as tests/test_dictation_tables_cited.py pins the rounds' cases (lane B's B6j: the lead's D885 (2))."""
    MODULE = 'one_order'
