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
Since lane B's B6h (the lead's D862 (W), after round 10's R10-WORDS-1): ONE ORDER places each row at the copy of its name
its own words follow before another row is said - never at an abandoned start of its name, nor by a word of the row said
once but late; and the set-aside's exact surface decides only where it tells the set-aside apart from a
cell citing the very same words (TABLE_CLAIM /5).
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
                key, number = stuttering
                title = 'Superficial veins' if key == 'superficial' else 'Perforator veins'
                for entry in evaluation.review()['used_and_set_aside']:
                    # since lane B's B6i (the lead's D879 (I2)): its Leave it out names the one place it takes the
                    # words out of - the stuttering row's own diameter
                    self.assertEqual([choice['label'] for choice in entry['choices']], [
                        'Keep it in the note', f'Leave it out of {title}, row {number}, Diameter'])
                    self.assertEqual((entry['kept_as'], entry['kept_as_words']), ([], ''))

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


class TheRowIsPlacedWhereItWasSaidTests(OneOrderTests):
    """R10-WORDS-1 (the lead's D862 (W), lane B's B6h): with an earlier, abandoned start of the stuttering row's name,
    ONE ORDER placed that row at the abandoned start - before the row said between - and crossed the two rows' copies,
    so the stutter card's Leave it out (striking the stutter's words) emptied ANOTHER row's diameter. Now each row is
    placed at the copy of its name its own words follow before another row is said (never by another word of the row said
    once, which can come late) and the set-aside's exact surface decides only where it tells the set-aside apart from a
    cell citing the very same words: every row prints its own saying, and no answer empties another row."""

    def cases(self):
        return list(ABANDONED_CASES.items()) + [('neither row said once', NEITHER), ('a late word of the row said once', LATE)]

    def stutter_run(self, evaluation, case):
        stutter_ = next(each for each in case['set_aside'] if each['words'].startswith(('5 millimeters 5', '6 millimeters 6')))
        found = checks.occurrences(evaluation.transcript, src('S2', stutter_['words']))
        self.assertEqual(len(found), 1)
        return set(found[0])

    def test_r9_words_2_each_row_prints_its_own_saying(self):
        for name, case in self.cases():
            with self.subTest(name):
                evaluation = self.evaluate(case)
                run = self.stutter_run(evaluation, case)
                stuttering = STUTTERING.get(name, 1)
                for number, _ in enumerate(case['tables']['superficial'], 1):
                    printed = self.diameter(evaluation, 'superficial', number).positions
                    if number == stuttering:
                        self.assertTrue(printed and printed <= run, (number, sorted(printed)))
                    else:
                        self.assertEqual(printed, self.truth(evaluation, case, 'superficial', number, 'diameter'),
                                         (number, sorted(printed)))

    def test_r9_words_2_no_answer_empties_a_row_its_card_does_not_strike(self):
        for name, case in self.cases():
            with self.subTest(name):
                stuttering = ('superficial', STUTTERING.get(name, 1))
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
                self.assertTrue(ends)
                for diameters, path in ends:
                    for place, printed in diameters.items():
                        if place != stuttering:
                            self.assertIn(read_as(printed), (('5', 'millimeters'), ('6', 'millimeters')),
                                          (name, place, path))

    def test_the_name_cell_prints_the_rows_own_saying_where_the_set_aside_cites_the_same_words(self):
        """R10-WORDS-1's aside_lower: the writer cites the abandoned 'Mid calf,' as 'mid calf' - the very words the row's
        name cell cites - so that surface tells the set-aside nothing: it takes the first copy (the abandoned start) and
        the row's name prints its own 'mid calf' said with its values; cited exactly ('Mid calf,') it decides as before."""
        for name in ('aside_lower', 'aside_exact', 'spoken_heading (p5)'):
            with self.subTest(name):
                case = ABANDONED_CASES[name]
                evaluation = self.evaluate(case)
                vein = next(cell for cell in self.rows(evaluation)[0].sentences if cell.column == 'vein')
                self.assertEqual(vein.positions, self.truth(evaluation, case, 'superficial', 1, 'vein'))

    def test_the_exact_surface_still_decides_where_it_tells_the_set_aside_apart(self):
        """B6f's case (test_dictation_tables_copies' selfcorrection_and_repetition_inside_rows): 'reflux 2 seconds,' set
        aside where 'reflux 2 seconds reflux 2 seconds,' was said, the rows citing 'reflux 2 seconds' and 'reflux 2
        seconds.' - no cell cites the set-aside's surface, so it takes the copy it names exactly."""
        from tests.test_dictation_tables_copies import CASES
        case = CASES['selfcorrection_and_repetition_inside_rows']
        evaluation = self.evaluate(case)
        reflux = next(cell for cell in self.rows(evaluation)[0].sentences if cell.column == 'reflux')
        self.assertEqual(reflux.positions, self.truth(evaluation, case, 'superficial', 1, 'reflux'))


class AUsedCardNamesNoKeptCopyOnceDecidedTests(Sayings):
    """R10-VIEW-2 (the lead's D862 (L), lane B's B6h): after the used card's Leave it out emptied the stuttering row, the
    decided card read 'Kept: “5 millimeters,”' - another row's copy, with a Play of that row's audio - as if the row's
    value still printed. A used entry's card names no copy as kept, undecided or decided."""

    def test_r10_view_2_the_decided_used_card_names_no_kept_copy(self):
        for name, case in (('three_rows', VARIANTS['three_rows']), ('SAME_TABLE', SAME_TABLE)):
            with self.subTest(name):
                evaluation = self.evaluate(case)
                [used] = evaluation.review()['used_and_set_aside']
                acts = self.act(case, [], {'op': 'decide', 'start': used['start'], 'end': used['end'],
                                           'choice': 'leave_out'})
                after = self.evaluate(case, acts)
                [decided] = [entry for entry in after.review()['used_and_set_aside'] + after.review()['not_in_note']
                             if entry['id'] == used['id']]
                self.assertEqual((decided['decided'], decided['kept_as'], decided['kept_as_words']), (True, [], ''))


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
