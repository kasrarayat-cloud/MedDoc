"""A SET-ASIDE SAID ONCE NEVER PUSHES A ROW ONTO ANOTHER ROW'S COPY; TWO CHOICES OF ONE ITEM LABELLED APART; THE
DOCUMENTS SAY WHAT SHIPS (lane B's B6g: the lead's D859 (W), (B), (L), after round 9 - R9-WORDS-2, R9-VIEW-1,
R9-WORDS-3, R9-GATE-2).

(W) While a table note's rows are checked by eye, the sources citing the same words in one segment - each said more than
    once, in no saying - whose FREE copies are fewer than they are, while copies only the writer's set-aside entries hold
    read as cited too, take their copies together (ONE ORDER, checks._claim_by_surface): in their rows' spoken order
    (each row placed by the first word its cells said once claim there), as many free copies as can be, then the
    set-aside's copies they still need - so the writer's whole stutter set aside as one entry leaves its row on the
    stutter, and the next row that says the same value keeps its own copy (R9-WORDS-2: row 1 took row 2's copy and
    row 2 the set-aside's, whose Leave it out emptied row 2);
(B) two choices of one used-twice item that would read alike are labelled apart by each sentence's own words;
(L) the documents name the parked region's sentences parked, and say one saying claims only when one is wholly free.
Every writer here cites in the paid writer's style; made-up words only; nothing is sent anywhere."""
from __future__ import annotations

from django.test import SimpleTestCase

from dictation import library
from dictation.note import checks
from tests import dictation_table_support as tables
from tests.test_dictation_tables_copies import X, sentence, src
from tests.test_dictation_tables_sayings import STUDY_TEXT, Sayings, read_as, spec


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

    def test_r9_words_2_each_row_prints_its_own_saying(self):
        for name, case in self.cases():
            with self.subTest(name):
                evaluation = self.evaluate(case)
                run = self.stutter_run(evaluation, case)
                stuttering = STUTTERS[name]
                for key in ('superficial', 'perforators'):
                    for number, _ in enumerate(case['tables'].get(key, ()), 1):
                        printed = self.diameter(evaluation, key, number).positions
                        if (key, number) == stuttering:
                            self.assertTrue(printed and printed <= run, (key, number, sorted(printed)))
                        else:
                            self.assertEqual(printed, self.truth(evaluation, case, key, number, 'diameter'),
                                             (key, number))

    def diameters(self, evaluation, case):
        return {(key, number): checks.print_cell(evaluation.transcript.words[position].text for position in
                                                 sorted(self.diameter(evaluation, key, number).positions))
                for key in ('superficial', 'perforators') for number, _ in enumerate(case['tables'].get(key, ()), 1)}

    def test_r9_words_2_no_answer_empties_a_row_its_card_does_not_strike(self):
        for name, case in self.cases():
            with self.subTest(name):
                stuttering = STUTTERS[name]
                ends = []

                def walk(acts, path, depth):
                    evaluation = self.evaluate(case, acts)
                    self.assertTrue(evaluation.readable, (evaluation.reason, path))
                    choices = self.options(evaluation)
                    if not choices or depth >= 6:
                        ends.append((self.diameters(evaluation, case), path))
                        return
                    for label, op in choices:
                        walk(self.act(case, acts, op), path + [label], depth + 1)
                walk([], [], 0)
                for diameters, path in ends:
                    for place, printed in diameters.items():
                        if place != stuttering:
                            self.assertIn(read_as(printed), (('5', 'millimeters'), ('6', 'millimeters')),
                                          (name, place, path))
                evaluation = self.evaluate(case)
                for entry in evaluation.review()['used_and_set_aside']:
                    self.assertEqual([choice['label'] for choice in entry['choices']], ['Keep it in the note',
                                                                                         'Leave it out'])
                    self.assertEqual((entry['kept_as'], entry['kept_as_words']), ([], ''))

    def test_the_claim_rule_is_bumped(self):
        self.assertNotEqual(checks.TABLE_CLAIM, 'by-eye/set-asides-first-one-saying/3')
        library._loaded.clear()
        session = tables.TableSession()
        evaluation = session.evaluation()
        typed = next(sentence_ for item in evaluation.sections['study'] for sentence_ in item.sentences)
        session.acts = [('edit', 1, {'op': 'edit', 'sentence': typed.id, 'text': 'Typed study line.',
                                     'claim': 'by-eye/set-asides-first-one-saying/3'})]
        session.edits = 1
        after = session.evaluation()
        self.assertEqual((after.readable, after.reason), (False, 'replay'))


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
        self.assertEqual(labels, ['Keep it in Deep veins: “Common femoral vein compressible.”',
                                  'Keep it in Deep veins: “Compressible with no reflux.”'])
        for choice in item['choices']:
            after = self.evaluate(case, self.act(case, [], choice['op']))
            kept = after.find_sentence(choice['op']['sentence'])[2]
            self.assertIn('compressible', after.sentence_text(kept).lower())


class TheDocumentsSayWhatShipsB6gTests(SimpleTestCase):
    """R9-WORDS-3 and R9-GATE-2 (D859 (L)): one saying claims only when one is wholly free - the documents no longer say a
    row never prints words from two sayings; and the list's and the acts' sentences about row items, keep_printed and a
    chained row's Delete are named parked; an entry whose words a sentence prints offers Keep it in the note / Leave it
    out, never Keep both / Keep the printed one."""

    def test_r9_words_3_one_saying_is_said_as_it_ships(self):
        docs = ' '.join(checks.__doc__.split())
        claim = ' '.join(checks.Evaluation._claim_by_surface.__doc__.split())
        for text in (docs, claim):
            self.assertNotIn('so a row never prints words from two different sayings', text)
            self.assertNotIn('So a row never prints words from two different sayings', text)
        self.assertIn('a row whose sayings are each partly taken can print words of two sayings - the same words', docs)
        self.assertIn('a row whose sayings are each partly taken can print words of two sayings - the same words', claim)

    def test_r9_gate_2_the_parked_sentences_of_the_list_and_the_acts(self):
        docs = ' '.join(checks.__doc__.split())
        self.assertIn("with the parked check on, the words of a table's part are its row item's", docs)
        self.assertIn("With the parked check on, D811's keep_printed records", docs)
        self.assertIn('An entry whose words a sentence prints - in any note - offers Keep it in the note and Leave it '
                      'out', docs)
        self.assertNotIn("A self-correction's or a repetition's entry offers Keep both (Put it back, into release 4.2's "
                         "places) and Keep the printed one (Leave it out), and shows", docs)
