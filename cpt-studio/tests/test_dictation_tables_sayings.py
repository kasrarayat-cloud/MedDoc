"""ONE ROW, ONE SAYING; THE WRITER'S SET-ASIDE CHOOSES FIRST; EVERY ANSWER DOES WHAT ITS LABEL SAYS (lane B's B6f: the
lead's D854, after round 8 of the refutation - R8-WORDS-1, R8-WORDS-2, R8-VIEW-1, R8-VIEW-2, R8-VIEW-3, R8-GATE-1).

While a table note's rows are checked by eye (D833 (B)):
(W1) D843's rule (1), the exact tier, is GONE: among a source's free copies the LOOSE surface decides (case-folded,
     each word's trailing sentence marks off, its leading marks and '%' kept) - and a row's sources said equally often
     in one segment are ONE SAYING: they claim together the first saying (their copies of one rank in spoken order)
     whose copies are all free - with none such each claims alone, so a row whose sayings are each partly taken can
     print words of two sayings, the same words (the lead's D859 (L), round 9's R9-WORDS-3);
(W2) the writer's set-aside entries said more than once choose their copy BEFORE the note's sentences and cells (as a
     set-aside said once already does): so a set-aside never takes a copy a printed cell or sentence holds while
     another copy is free, and a restart's first saying set aside leaves the row its own; and an entry whose words a
     cell prints is never labelled 'Keep both' / 'Keep the printed one' - its Leave it out says what it does;
(V1) a cell's `same_words` is read from the note AS IT STANDS after every act: a copy his own Edit, Delete or Delete
     the row took out drops out of its group, and a cell is tagged on the group only while it prints a whole copy;
(V2) every choice of a used-twice item has its own id - in notes WITH and WITHOUT a table - so each 'Keep it in ...'
     button sends its own act.
Every writer here is a correct writer cited in the paid writer's style (D832: a value's trailing mark dropped, a
sentence's first word's case changed). Made-up words only; nothing is sent anywhere."""
from __future__ import annotations

import copy
import itertools
import json
import random
import unicodedata

from django.test import SimpleTestCase

from dictation import library
from dictation.note import checks, schema
from tests import dictation_note_support as ns
from tests import dictation_table_support as tables
from tests.test_dictation_tables_copies import X, raw_of, segments, sentence, src
from tests.test_dictation_tables_paid_replay import SPECIALTY, TEMPLATE

MARKS = '.,;:?!…'
STUDY_TEXT = 'Venous duplex of the right leg for reflux.'
STUDY = {'study': [[sentence(src('S1'))]]}
MUST_ACT = ('used_twice', 'not_found', 'joined')


def read_as(text):
    """A text as the claim reads a copy against a citation (stated here, not taken from the code it checks)."""
    return tuple(unicodedata.normalize('NFC', unicodedata.normalize('NFC', word).casefold()).rstrip(MARKS)
                 for word in text.split())


def spec(texts, tables_, sections=None, set_aside=()):
    return {'texts': tuple(texts), 'sections': STUDY if sections is None else sections, 'tables': tables_,
            'set_aside': list(set_aside)}


def restart(s2, vein, diameter, reflux, aside, kept=None, more=()):
    """R8-WORDS-1's restart: one row's words said twice in one sentence, the first saying set aside by a correct writer
    as a repetition (cited as it reads), the row cited from the second saying (each (words, nth))."""
    return spec((STUDY_TEXT, s2), {'superficial': [
        [X('vein', ('S2',) + vein), X('diameter', ('S2',) + diameter), X('reflux', ('S2',) + reflux)]] + list(more)},
        set_aside=[{'segment': 'S2', 'words': aside, 'why': 'repetition',
                    'kept_as': [src('S2', aside.lower() if kept is None else kept)]}])


# R8-WORDS-1's own inputs (refute-r8/words/probe/t5_restart.py) - the row's truth is the SECOND saying
RESTARTS = {
    'v1_capital_first_dropped': restart('Mid thigh 5 millimeters, mid thigh 5 millimeters, reflux 2 seconds.',
                                        ('mid thigh', 2), ('5 millimeters', 2), ('reflux 2 seconds', 1),
                                        'Mid thigh 5 millimeters,'),
    'v1_capital_first_exact': restart('Mid thigh 5 millimeters, mid thigh 5 millimeters, reflux 2 seconds.',
                                      ('mid thigh', 2), ('5 millimeters,', 2), ('reflux 2 seconds.', 1),
                                      'Mid thigh 5 millimeters,'),
    'v2_paid_words': restart('Great saphenous vein mid thigh 5.4 millimeters, great saphenous vein mid thigh 5.4 '
                             'millimeters, reflux 1.6 seconds.', ('great saphenous vein mid thigh', 2),
                             ('5.4 millimeters', 2), ('reflux 1.6 seconds', 1),
                             'Great saphenous vein mid thigh 5.4 millimeters,'),
    'v7_mark_on_first_only': restart('Okay mid thigh 5 millimeters, mid thigh 5 millimeters reflux 2 seconds.',
                                     ('mid thigh', 2), ('5 millimeters', 2), ('reflux 2 seconds.', 1),
                                     'mid thigh 5 millimeters,'),
    'c_same_surfaces': restart('Okay, mid thigh 5 millimeters, mid thigh 5 millimeters, reflux 2 seconds.',
                               ('mid thigh', 2), ('5 millimeters', 2), ('reflux 2 seconds', 1),
                               'mid thigh 5 millimeters,'),
}
# R8-WORDS-2's own inputs (t10_v9.py, identical surfaces; t9_v8.py, the writer's capital): the junction's phrase said
# twice, the first time set aside; the mid calf says the same diameter
V9_TEXT = ('Okay, great saphenous vein at the junction 7.1 millimeters, great saphenous vein at the junction 7.1 '
           'millimeters, reflux 2 seconds, mid calf 7.1 millimeters, reflux 0.5 seconds.')
V8_TEXT = ('Great saphenous vein at the junction 7.1 millimeters, great saphenous vein at the junction 7.1 millimeters, '
           'reflux 2 seconds, mid calf 7.1 millimeters reflux 0.5 seconds.')
JUNCTION = 'great saphenous vein at the junction'


def junction_rows(diameters=(2, 3)):
    return {'superficial': [
        [X('vein', ('S2', JUNCTION, 2)), X('diameter', ('S2', '7.1 millimeters', diameters[0])),
         X('reflux', ('S2', 'reflux 2 seconds'))],
        [X('vein', ('S2', 'mid calf')), X('diameter', ('S2', '7.1 millimeters', diameters[1])),
         X('reflux', ('S2', 'reflux 0.5 seconds'))]]}


RESTARTS['v9_identical_surfaces'] = spec((STUDY_TEXT, V9_TEXT), junction_rows(), set_aside=[
    {'segment': 'S2', 'words': JUNCTION + ' 7.1 millimeters,', 'why': 'repetition',
     'kept_as': [src('S2', JUNCTION + ' 7.1 millimeters,')]},
    {'segment': 'S2', 'words': 'Okay,', 'why': 'filler', 'kept_as': []}])
RESTARTS['v8_writers_capital'] = spec((STUDY_TEXT, V8_TEXT), junction_rows(), set_aside=[
    {'segment': 'S2', 'words': 'Great saphenous vein at the junction 7.1 millimeters,', 'why': 'repetition',
     'kept_as': [src('S2', JUNCTION + ' 7.1 millimeters,')]}])
# the equal-surface case the other way round: the writer sets aside the SECOND saying and keeps the first - the claim
# cannot tell two equal sayings apart, so the row prints one whole saying and the set-aside holds the other
RESTARTS['v9_second_set_aside'] = spec((STUDY_TEXT, V9_TEXT), {'superficial': [
    [X('vein', ('S2', JUNCTION, 1)), X('diameter', ('S2', '7.1 millimeters', 1)), X('reflux', ('S2', 'reflux 2 seconds'))],
    [X('vein', ('S2', 'mid calf')), X('diameter', ('S2', '7.1 millimeters', 3)),
     X('reflux', ('S2', 'reflux 0.5 seconds'))]]}, set_aside=[
    {'segment': 'S2', 'words': JUNCTION + ' 7.1 millimeters,', 'why': 'repetition',
     'kept_as': [src('S2', 'great saphenous vein at the junction 7.1 millimeters,')]},
    {'segment': 'S2', 'words': 'Okay,', 'why': 'filler', 'kept_as': []}])
RESTARTS['c_second_set_aside'] = restart('Okay, mid thigh 5 millimeters, mid thigh 5 millimeters, reflux 2 seconds.',
                                         ('mid thigh', 1), ('5 millimeters', 1), ('reflux 2 seconds', 1),
                                         'mid thigh 5 millimeters,')


class Sayings(SimpleTestCase):
    maxDiff = None

    def setUp(self):
        library._loaded.clear()
        self.addCleanup(library._loaded.clear)
        self.template = library.load(*TEMPLATE)
        self.others = library.other_templates(self.template, [SPECIALTY])
        self.titles = {other.id: other.print_title or other.title for other in self.others}

    def evaluate(self, case, acts=()):
        stored = tables.frozen(raw_of(case, self.template), self.template,  # B6j: B6i's untagged answer, frozen
                               [other.id for other in self.others])
        acts = [tuple(act) for act in json.loads(json.dumps(list(acts)))]  # as the route stores and replays them
        return checks.evaluate(self.template, stored, segments(case['texts']), acts=acts, typed={},
                               name_to_print='', username='', other_templates=self.titles, practice_name='')

    def act(self, case, acts, op):
        """``acts`` and one more: ``op`` validated on the state it changes and stored as the note route stores it."""
        evaluation = self.evaluate(case, acts)
        kind, made = checks.validate_op(evaluation, op)
        if kind == 'edit':
            return list(acts) + [('edit', 1 + sum(act[0] == 'edit' for act in acts), made)]
        return list(acts) + [('decision', 1 + sum(act[0] == 'decision' for act in acts), made['start'], made['end'],
                              made['choice'], checks.decision_data(evaluation, made))]

    def rows(self, evaluation, key='superficial'):
        return [item for item in evaluation.sections[key] if item.row]

    def truth(self, evaluation, case, key, number, column):
        want = set()
        for each_column, sources in case['tables'][key][number - 1]:
            if each_column == column:
                for segment, words, nth in sources:
                    want.update(checks.occurrences(evaluation.transcript, src(segment, words))[nth - 1])
        return want

    def words(self, evaluation, positions):
        return ' '.join(evaluation.transcript.words[position].text for position in sorted(positions))

    def row_values(self, evaluation, key='superficial'):
        """Each row as it would be signed: {column: the words it prints, as read}."""
        return [{cell.column: read_as(evaluation.sentence_text(cell)) for cell in item.sentences}
                for item in self.rows(evaluation, key)]

    def dictated_values(self, evaluation, case, key='superficial'):
        return [{column: read_as(self.words(evaluation, self.truth(evaluation, case, key, number, column)))
                 for column, _ in row} for number, row in enumerate(case['tables'][key], 1)]

    def options(self, evaluation):
        """Every answer the page offers on the open used-twice, joined and not-found items and the undecided entries."""
        review = evaluation.review()
        out = []
        for item in review['items']:
            if item['kind'] in MUST_ACT:
                for choice in item['choices']:
                    if choice['op'].get('op') in ('place', 'keep_own', 'delete'):
                        out.append((f"{item['kind']}:{choice['label']}", choice['op']))
        for entry in review['not_in_note'] + review['used_and_set_aside']:
            if entry['decided'] or not entry['choices']:
                continue
            for choice in entry['choices']:
                base = {'op': 'decide', 'start': entry['start'], 'end': entry['end'], 'choice': choice['choice']}
                label = f"{entry['words']!r} {choice['label']}"
                if choice['choice'] == 'put_back' and entry['offers']:
                    out += [(f'{label} into {offer["sentence"]}', dict(base, sentence=offer['sentence']))
                            for offer in entry['offers']]
                else:
                    out.append((label, base))
        return out

    def every_answer_order(self, case, limit=6):
        """Every order of every answer the page offers, to nothing offered: {the rows as signed: [orders]}."""
        ends = {}

        def walk(acts, path, depth):
            evaluation = self.evaluate(case, acts)
            choices = self.options(evaluation)
            if not choices or depth >= limit:
                ends.setdefault(json.dumps(self.row_values(evaluation)), []).append(path)
                return
            for label, op in choices:
                try:
                    walk(self.act(case, acts, op), path + [label], depth + 1)
                except checks.OpRefused as refused:
                    ends.setdefault(f'REFUSED {refused.code}', []).append(path + [label])
        walk([], [], 0)
        return ends

    def shown_cells(self, evaluation):
        return {sentence_['id']: sentence_ for section in evaluation.review()['sections']
                for item in section['items'] for sentence_ in item['sentences']}


class TheRestartSignsWholeTests(Sayings):
    """R8-WORDS-1 and R8-WORDS-2: a restart's first saying set aside by a correct writer - the row prints its own
    saying whole, the set-aside holds the other saying (never words a cell prints), one entry opens, and EVERY order of
    every answer the page offers ends with each row printing its dictated values."""

    def test_each_restart_prints_the_row_on_one_saying_and_the_set_aside_on_the_other(self):
        for name, case in RESTARTS.items():
            with self.subTest(case=name):
                evaluation = self.evaluate(case)
                self.assertTrue(evaluation.readable and evaluation.by_eye, evaluation.reason)
                self.assertEqual(self.row_values(evaluation), self.dictated_values(evaluation, case))
                printed = set(evaluation.printed)
                for entry in evaluation.entries:
                    if entry.kind == checks.SET_ASIDE:
                        self.assertFalse(set(entry.positions) & printed,
                                         f'{name}: the set-aside {self.words(evaluation, entry.positions)!r} holds '
                                         'words a cell prints')
                        self.assertEqual(entry.used, [])
                self.assertEqual([item['kind'] for item in evaluation.open if item['kind'] in MUST_ACT], [])
                self.assertEqual(evaluation.review()['used_and_set_aside'], [])

    def test_the_rows_print_the_second_saying_when_the_first_is_set_aside(self):
        for name in ('v1_capital_first_dropped', 'v1_capital_first_exact', 'v2_paid_words', 'v7_mark_on_first_only',
                     'c_same_surfaces', 'v9_identical_surfaces', 'v8_writers_capital'):
            with self.subTest(case=name):
                case = RESTARTS[name]
                evaluation = self.evaluate(case)
                for number, item in enumerate(self.rows(evaluation), 1):
                    for cell in item.sentences:
                        self.assertEqual(set(cell.positions), self.truth(evaluation, case, 'superficial', number,
                                                                         cell.column), (name, number, cell.column))

    def test_every_answer_order_signs_every_row_whole(self):
        for name, case in RESTARTS.items():
            with self.subTest(case=name):
                evaluation = self.evaluate(case)
                want = json.dumps(self.dictated_values(evaluation, case))
                ends = self.every_answer_order(case)
                self.assertEqual(list(ends), [want], f'{name}: {json.dumps(ends)[:900]}')

    def test_keep_the_printed_one_keeps_the_printed_one(self):
        """t8_labels: the repetition's 'Keep the printed one' leaves the row printing every value it printed."""
        for name, case in RESTARTS.items():
            with self.subTest(case=name):
                evaluation = self.evaluate(case)
                before = self.row_values(evaluation)
                review = evaluation.review()
                [repetition] = [entry for entry in review['not_in_note'] + review['used_and_set_aside']
                                if entry['reason'] == 'repetition']
                labels = {choice['choice']: choice['label'] for choice in repetition['choices']}
                self.assertEqual(labels.get('leave_out'), 'Keep the printed one')
                acts = self.act(case, [], {'op': 'decide', 'start': repetition['start'], 'end': repetition['end'],
                                           'choice': 'leave_out'})
                self.assertEqual(self.row_values(self.evaluate(case, acts)), before)

    def test_the_set_aside_said_more_than_once_chooses_before_the_cells(self):
        """The writer's set-aside chooses its copy first - by surface among the free copies - so the cells, choosing
        after it, never take the copy the writer set aside while their own is free."""
        case = RESTARTS['v9_identical_surfaces']
        evaluation = self.evaluate(case)
        repetition = next(entry for entry in evaluation.entries if entry.reason == 'repetition')
        first = checks.occurrences(evaluation.transcript, src('S2', JUNCTION + ' 7.1 millimeters,'))[0]
        self.assertEqual(repetition.positions, first)
        self.assertEqual(repetition.listed, list(first))


class OneRowOneSayingTests(Sayings):
    """W1: the exact tier gone, a row's sources said equally often in a segment claim one saying together."""

    def test_the_loose_surface_decides_among_free_copies_the_exact_tier_is_gone(self):
        """A citation read exactly as the SECOND copy, loosely as both: no exact tier decides - and since lane B's B6i
        (the lead's D879 (I1)) each row prints the copy said in its own stretch, the rows listed in the spoken order or
        against it, and is tagged on that copy alone (no other row's copy of the same words)."""
        case = spec((STUDY_TEXT, 'Junction 6 millimeters reflux 2 seconds, mid thigh 7 millimeters reflux 2 seconds.'),
                    {'superficial': [[X('vein', ('S2', 'Junction')), X('diameter', ('S2', '6 millimeters')),
                                      X('reflux', ('S2', 'reflux 2 seconds', 1))],
                                     [X('vein', ('S2', 'mid thigh')), X('diameter', ('S2', '7 millimeters')),
                                      X('reflux', ('S2', 'reflux 2 seconds.', 2))]]})
        evaluation = self.evaluate(case)
        copies = checks.occurrences(evaluation.transcript, src('S2', 'reflux 2 seconds'))
        junction, thigh = (next(cell for cell in item.sentences if cell.column == 'reflux')
                           for item in self.rows(evaluation))
        self.assertEqual([sorted(junction.positions), sorted(thigh.positions)], [list(copies[0]), list(copies[1])])
        case['tables']['superficial'].reverse()  # rows listed against the spoken order, each cited as its own copy
        evaluation = self.evaluate(case)
        thigh, junction = (next(cell for cell in item.sentences if cell.column == 'reflux')
                           for item in self.rows(evaluation))
        self.assertEqual(sorted(thigh.positions), list(copies[1]), 'its own stretch: never the claim order across rows')
        self.assertEqual(sorted(junction.positions), list(copies[0]))
        self.assertEqual(read_as(evaluation.sentence_text(thigh)), read_as('reflux 2 seconds'))
        shown = self.shown_cells(evaluation)
        self.assertEqual([shown[cell.id]['same_words'] for cell in (thigh, junction)], [[], []])
        self.assertEqual([item['kind'] for item in evaluation.open if item['kind'] in MUST_ACT], [])

    def test_a_rows_sources_said_equally_often_take_one_saying(self):
        """The writer set aside only the first saying's diameter (any writer may): the vein's first free copy is the
        first saying's, the diameter's the second's - two sayings; one saying puts the row on the second, whole."""
        case = spec((STUDY_TEXT, 'Mid thigh 5 millimeters, mid thigh 5 millimeters, reflux 2 seconds.'),
                    {'superficial': [[X('vein', ('S2', 'mid thigh', 2)), X('diameter', ('S2', '5 millimeters', 2)),
                                      X('reflux', ('S2', 'reflux 2 seconds'))]]},
                    set_aside=[{'segment': 'S2', 'words': '5 millimeters,', 'why': 'repetition',
                                'kept_as': [src('S2', '5 millimeters,')]}])
        evaluation = self.evaluate(case)
        [row] = self.rows(evaluation)
        for cell in row.sentences:
            self.assertEqual(set(cell.positions), self.truth(evaluation, case, 'superficial', 1, cell.column), cell.column)
        listed = [entry['words'] for entry in evaluation.review()['not_in_note']]
        self.assertEqual(listed, ['Mid thigh', '5 millimeters,'])

    def test_one_saying_never_changes_a_value_only_which_copy_of_the_same_words(self):
        """Two rows whose values are said once each, beside a row whose name and diameter are said twice: one saying
        moves nothing that reads otherwise."""
        case = spec((STUDY_TEXT, 'Junction 6 millimeters, junction 6 millimeters, reflux 2 seconds, knee 4 millimeters, '
                     'no reflux.'),
                    {'superficial': [[X('vein', ('S2', 'junction', 2)), X('diameter', ('S2', '6 millimeters', 2)),
                                      X('reflux', ('S2', 'reflux 2 seconds'))],
                                     [X('vein', ('S2', 'knee')), X('diameter', ('S2', '4 millimeters')),
                                      X('reflux', ('S2', 'no reflux.'))]]})
        evaluation = self.evaluate(case)
        self.assertEqual(self.row_values(evaluation), self.dictated_values(evaluation, case))
        [first, _] = self.rows(evaluation)
        vein, diameter = (next(cell for cell in first.sentences if cell.column == column) for column in ('vein', 'diameter'))
        names = checks.occurrences(evaluation.transcript, src('S2', 'junction'))
        sizes = checks.occurrences(evaluation.transcript, src('S2', '6 millimeters'))
        self.assertIn((names.index(tuple(sorted(vein.positions))), sizes.index(tuple(sorted(diameter.positions)))),
                      [(0, 0), (1, 1)], 'one saying')

    def test_values_said_equally_often_only_by_chance_are_no_saying(self):
        """B6f's own attack (round 7's identity generator, case 39): row 2's diameter is said twice because row 1 says the
        same diameter, its reflux twice because the impression restates it - equal counts by chance, standing
        interleaved (row 1's diameter, row 2's diameter, row 2's reflux, the impression's): no saying, so each claims
        alone - row 2 its own diameter and reflux, the impression its own words."""
        texts = ('Venous duplex of the left leg.', 'proximal calf two millimeters, reflux four seconds. distal thigh two '
                 'millimeters, reflux 5 seconds impression reflux 5 seconds.')
        case = spec(texts, {'superficial': [[X('vein', ('S2', 'proximal calf')), X('diameter', ('S2', 'two millimeters,', 1)),
                                             X('reflux', ('S2', 'reflux four seconds.'))],
                                            [X('vein', ('S2', 'distal thigh')), X('diameter', ('S2', 'two millimeters,', 2)),
                                             X('reflux', ('S2', 'reflux 5 seconds', 1))]]},
                    {'study': [[sentence(src('S1'))]], 'impression': [[sentence(src('S2', 'reflux 5 seconds.'))]]},
                    set_aside=[{'segment': 'S2', 'words': 'impression', 'why': 'spoken_command', 'kept_as': []}])
        evaluation = self.evaluate(case)
        for number, item in enumerate(self.rows(evaluation), 1):
            for cell in item.sentences:
                self.assertEqual(set(cell.positions), self.truth(evaluation, case, 'superficial', number, cell.column),
                                 (number, cell.column))
        [impression] = evaluation.sections['impression'][0].sentences
        copies = checks.occurrences(evaluation.transcript, src('S2', 'reflux 5 seconds'))
        self.assertEqual(sorted(impression.positions), list(copies[1]), 'the impression its own copy')

    def test_no_free_copy_takes_the_copy_its_surface_cites_exactly_rule_4_unchanged(self):
        """The refuter's random walk r6_0288 (a careless writer cites row 2's reflux as '0.5 seconds', said for the
        perforator and the junction): since lane B's B6i (the lead's D879 (I1)) row 2's own stretch holds no copy of the
        two said, so it prints nothing - NO GUESS, its item says the words were said more than once, never where it was
        said - and the junction and the perforator print their own copies (B6e's rule (4) gave row 2 the perforator's
        copy, a word claimed twice)."""
        texts = ('Venous duplex of the right leg for reflux.',
                 'great saphenous vein at the junction 6 millimeters, reflux 0.5 seconds, mid thigh 6 millimeters, reflux '
                 '1.5 seconds. thigh perforator 4.5 millimeters, reflux 0.5 seconds.')
        case = spec(texts, {'superficial': [[X('vein', ('S2', JUNCTION)), X('diameter', ('S2', '6 millimeters,', 1)),
                                             X('reflux', ('S2', 'reflux 0.5 seconds,', 1))],
                                            [X('vein', ('S2', 'mid thigh')), X('diameter', ('S2', '6 millimeters,', 2)),
                                             X('reflux', ('S2', '0.5 seconds.', 2))]],
                            'perforators': [[X('perforator', ('S2', 'thigh perforator')),
                                             X('diameter', ('S2', '4.5 millimeters,')),
                                             X('reflux', ('S2', 'reflux 0.5 seconds.', 2))]]})
        evaluation = self.evaluate(case)
        self.assertEqual([item for item in evaluation.open if item['kind'] == 'used_twice'], [])
        perforator = next(cell for cell in self.rows(evaluation, 'perforators')[0].sentences if cell.column == 'reflux')
        row2 = next(cell for cell in self.rows(evaluation)[1].sentences if cell.column == 'reflux')
        junction = next(cell for cell in self.rows(evaluation)[0].sentences if cell.column == 'reflux')
        self.assertEqual(row2.positions, set())
        [item] = [each for each in evaluation.review()['items'] if each['sentence'] == row2.id]
        self.assertEqual((item['kind'], item['label']), ('not_found', checks.SENTENCE_MARKS['not_placed']))
        self.assertEqual(evaluation.sentence_text(perforator), 'reflux 0.5 seconds.')
        self.assertEqual(evaluation.sentence_text(junction), 'reflux 0.5 seconds,')
        self.assertFalse(set(junction.positions) & set(perforator.positions))

    def test_citations_sharing_a_word_are_no_saying_and_the_saying_opens_no_used_twice(self):
        """A careless writer's vein and diameter citations share a word ('mid thigh 5', '5 millimeters') in a restart
        said twice: no saying gives one word to two cells, so the saying rule takes none - each claims alone among its
        free copies - and the claim itself opens no used-twice item."""
        case = spec((STUDY_TEXT, 'Mid thigh 5 millimeters, mid thigh 5 millimeters, reflux 2 seconds.'),
                    {'superficial': [[X('vein', ('S2', 'mid thigh 5', 1)), X('diameter', ('S2', '5 millimeters', 2)),
                                      X('reflux', ('S2', 'reflux 2 seconds'))]]})
        evaluation = self.evaluate(case)
        self.assertEqual([item['kind'] for item in evaluation.open if item['kind'] == 'used_twice'], [])
        [row] = self.rows(evaluation)
        vein, diameter = (next(cell for cell in row.sentences if cell.column == column) for column in ('vein', 'diameter'))
        self.assertFalse(vein.positions & diameter.positions)


def _random_restart(rng):
    """t7_restart_random's shape, rebuilt here: a leg's rows in one sentence or one a row; one row's words said twice
    (a restart), the first saying set aside by a correct writer, the row cited from the second; marks dropped in the
    paid style or kept. Returns (case, truth columns per row)."""
    names = ['great saphenous vein at the junction', 'proximal thigh', 'mid thigh', 'distal thigh', 'at the knee',
             'small saphenous vein at the junction', 'mid calf']
    rows = [{'vein': name, 'diameter': rng.choice(['6', '6.5', '5', '5.4', '7.1', '4']) + ' millimeters',
             'reflux': 'reflux ' + rng.choice(['2', '2.4', '1.6', '0.5', '1']) + ' seconds'}
            for name in rng.sample(names, rng.randint(1, 3))]
    one_sentence, restarted = rng.random() < 0.6, rng.randrange(len(rows))
    columns = ['vein', 'diameter'] + (['reflux'] if rng.random() < 0.5 else [])
    style = rng.choice(['exact', 'drop', 'mixed'])
    segs, own = [], {}

    def add(text, tag):
        for token in text.split():
            segs[-1].append([token, tag])

    def mark(sign):
        segs[-1][-1][0] = segs[-1][-1][0].rstrip(',.') + sign
    if one_sentence:
        segs.append([])
    for number, row in enumerate(rows):
        if not one_sentence:
            segs.append([])
        starts = not segs[-1]
        if number == restarted:
            for column in columns:
                add(row[column], ('aside', column))
                if column != 'vein' and rng.random() < 0.8:
                    mark(',')
            if starts:
                segs[-1][0][0] = segs[-1][0][0][0].upper() + segs[-1][0][0][1:]
        first_word = not segs[-1]
        add(row['vein'], (number, 'vein'))
        if first_word:
            at = -len(row['vein'].split())
            segs[-1][at][0] = segs[-1][at][0].capitalize()
        add(row['diameter'], (number, 'diameter'))
        if rng.random() < 0.7:
            mark(',')
        add(row['reflux'], (number, 'reflux'))
        mark('.' if number == len(rows) - 1 or not one_sentence else ',')
    texts = [STUDY_TEXT] + [' '.join(token for token, _ in seg) for seg in segs]
    for label, seg in enumerate(segs, start=2):
        for at, (token, tag) in enumerate(seg):
            own.setdefault(tag, (f'S{label}', [], []))
            own[tag][1].append(at)
            own[tag][2].append(token)

    def cite(tag):
        label, _, tokens = own[tag]
        tokens = list(tokens)
        if style == 'drop' or (style == 'mixed' and rng.random() < 0.5):
            tokens[-1] = tokens[-1].rstrip(',.;:')
        return label, ' '.join(tokens)
    table = []
    for number in range(len(rows)):
        cells = []
        for column in ('vein', 'diameter', 'reflux'):
            label, words = cite((number, column))
            text = texts[int(label[1:]) - 1].split()
            keys = [checks.word_key(token) for token in words.split()]
            starts = [start for start in range(len(text) - len(keys) + 1)
                      if [checks.word_key(token) for token in text[start:start + len(keys)]] == keys]
            cells.append(X(column, (label, words, starts.index(own[(number, column)][1][0]) + 1)))
        table.append(cells)
    aside = [tag for tag in own if tag[0] == 'aside']
    label = own[aside[0]][0]
    words = ' '.join(token for tag in aside for token in own[tag][2])
    case = spec(texts, {'superficial': table}, set_aside=[
        {'segment': label, 'words': words, 'why': 'repetition',
         'kept_as': [src(label, ' '.join(own[(restarted, 'vein')][2]))]}])
    return case


class TheRandomRestartsTests(Sayings):
    """t7_restart_random's property in CI (the refuter's own generator runs at 300, 300 and 400 notes in the build's
    scratch): every row of a restart note, after the house's answers (every entry Leave it out, as
    tests/test_dictation_sign_path's walk answers), prints its dictated values - the restarted row's and every other's."""

    def test_no_row_is_signed_missing_a_dictated_value(self):
        rng = random.Random('b6f-restarts')
        lost = []
        for number in range(60):
            case = _random_restart(rng)
            acts = []
            for _ in range(20):
                evaluation = self.evaluate(case, acts)
                review = evaluation.review()
                entry = next((each for each in review['not_in_note'] + review['used_and_set_aside']
                              if not each['decided'] and each['choices']), None)
                if entry is None:
                    break
                acts = self.act(case, acts, {'op': 'decide', 'start': entry['start'], 'end': entry['end'],
                                             'choice': 'leave_out'})
            if self.row_values(evaluation) != self.dictated_values(evaluation, case):
                lost.append((number, case['texts'][1:], self.row_values(evaluation)))
        self.assertEqual(lost, [])


class EveryAnswerSaysWhatItDoesTests(Sayings):
    """W2: an entry whose words a cell prints is never labelled 'Keep both' / 'Keep the printed one' while rows are
    checked by eye - its Leave it out is labelled Leave it out, which is what it does."""

    def test_a_used_repetition_is_labelled_leave_it_out_never_keep_the_printed_one(self):
        """A writer who cites the row from the saying he set aside (so a cell prints the set-aside words): the entry is
        used, and its answers say so."""
        case = restart('Mid thigh 5 millimeters, mid thigh 5 millimeters, reflux 2 seconds.', ('mid thigh', 1),
                       ('5 millimeters', 1), ('reflux 2 seconds', 1), 'Mid thigh 5 millimeters,')
        case['texts'] = (STUDY_TEXT, 'Mid thigh 5 millimeters, reflux 2 seconds.')
        case['set_aside'][0]['kept_as'] = [src('S2', 'mid thigh 5 millimeters,')]
        evaluation = self.evaluate(case)
        review = evaluation.review()
        [used] = review['used_and_set_aside']
        labels = [choice['label'] for choice in used['choices']]
        self.assertNotIn('Keep the printed one', labels)
        self.assertNotIn('Keep both', labels)
        # its words print in the row's vein and diameter cells - since lane B's B6j (the lead's D885 (3)) ONE Leave it
        # out naming both (moved from B6i's D879 (I2): 'Leave it out of Superficial veins, row 1, Vein and segment' and
        # 'Leave it out of Superficial veins, row 1, Diameter', a Leave it out of each)
        self.assertEqual(labels, ['Keep it in the note', 'Leave it out of Superficial veins, row 1, Vein and segment and '
                                                         'Superficial veins, row 1, Diameter'])
        self.assertEqual([choice['choice'] for choice in used['choices']], ['put_back', 'leave_out'])


class TheViewReadsTheNoteAsItStandsTests(Sayings):
    """V1 (R8-VIEW-1, R8-VIEW-3): a cell's same_words after every act - never a copy his own act took out, and only
    while the cell prints a whole copy of the same words."""

    def view_tags(self, evaluation, key='superficial'):
        """{row number: every position the view tags with it} - its dictated cells' positions and same_words."""
        shown = self.shown_cells(evaluation)
        tags = {}
        for number, item in enumerate(self.rows(evaluation, key), 1):
            at = set()
            for cell in item.sentences:
                if cell.kind == checks.DICTATED:
                    at |= set(shown[cell.id]['positions']) | set(shown[cell.id].get('same_words', []))
            tags[number] = at
        return tags

    def assert_view_true(self, evaluation, key='superficial'):
        """The oracle: each row is tagged on every word it prints, and on a word it does not print only when it prints
        a whole copy of the same words (read as cited) of which that word is part - never on a copy his own act took
        out of the note."""
        words = evaluation.transcript.words
        taken = {position for position, (kind, _) in evaluation.owner.items() if kind != 'entry'}
        for number, item in enumerate(self.rows(evaluation, key), 1):
            printed = set().union(*(cell.positions for cell in item.sentences if cell.kind == checks.DICTATED))
            tagged = self.view_tags(evaluation, key)[number]
            self.assertLessEqual(printed, tagged, f'row {number} prints words the view leaves unmarked')
            runs = [tuple(cell.positions) for cell in item.sentences if cell.kind == checks.DICTATED and cell.positions]
            for position in tagged - printed:
                self.assertNotIn(position, taken, f'row {number} tagged on {words[position].text!r}@{position}, '
                                                  'which his own act took out')
                ok = False
                for run in runs:
                    run = sorted(run)
                    for offset in range(len(run)):
                        start = position - offset
                        candidate = list(range(start, start + len(run)))
                        if all(0 <= p < len(words) and words[p].segment == words[run[0]].segment for p in candidate) \
                                and [read_as(words[p].text) for p in candidate] == [read_as(words[p].text) for p in run]:
                            ok = True
                self.assertTrue(ok, f'row {number} tagged on {words[position].text!r}@{position}: it neither prints '
                                    'it nor prints the same words')

    def test_r8_view_1_a_used_twice_answer_leaves_no_mark_on_words_the_row_no_longer_prints(self):
        """defect_b.py / s13: row 2's slipped '2 seconds' (the proximal thigh, named nowhere in the dictation) - since
        lane B's B6i (the lead's D879 (I1)) its stretch holds none of the three copies said, so it prints nothing (NO
        GUESS: its item says the words were said more than once, never where it was said) and opens no used-twice item;
        every other row prints its own copy and the view is true, and stays true after his Delete of row 2's cell."""
        case = spec((STUDY_TEXT, 'Mid thigh reflux 2 seconds, below knee reflux 2 seconds, junction 2 seconds.',
                     'Reflux in the great saphenous vein.'),
                    {'superficial': [[X('vein', ('S2', 'junction')), X('reflux', ('S2', '2 seconds', 3))],
                                     [X('vein', ('S2', 'proximal thigh')), X('reflux', ('S2', '2 seconds', 3))],
                                     [X('vein', ('S2', 'Mid thigh')), X('reflux', ('S2', 'reflux 2 seconds', 1))],
                                     [X('vein', ('S2', 'below knee')), X('reflux', ('S2', 'reflux 2 seconds', 2))]]},
                    {'study': [[sentence(src('S1'))]], 'impression': [[sentence(src('S3'))]]})
        evaluation = self.evaluate(case)
        self.assert_view_true(evaluation)
        self.assertEqual([item for item in evaluation.review()['items'] if item['kind'] == 'used_twice'], [])
        for number in (1, 3, 4):
            reflux = next(cell for cell in self.rows(evaluation)[number - 1].sentences if cell.column == 'reflux')
            self.assertEqual(reflux.positions, self.truth(evaluation, case, 'superficial', number, 'reflux'), number)
        row2 = next(cell for cell in self.rows(evaluation)[1].sentences if cell.column == 'reflux')
        self.assertEqual(row2.positions, set())
        n2 = next(item for item in evaluation.review()['items'] if item['kind'] == 'not_found'
                  and item['sentence'] == row2.id)
        self.assertEqual(n2['label'], checks.SENTENCE_MARKS['not_placed'])
        acts = self.act(case, [], next(choice['op'] for choice in n2['choices'] if choice['op']['op'] == 'delete'))
        self.assert_view_true(self.evaluate(case, acts))

    def test_r8_view_3_a_copy_his_edit_delete_or_delete_the_row_took_out_leaves_the_group(self):
        """The refuter's L1: identical diameters and refluxes in two rows; his Edit of row 2's diameter, Delete of row
        1's reflux and Delete the row on row 1, one after another - after each, no row is tagged on a copy he took out,
        and a group left with one copy tags nothing beyond it."""
        case = spec((STUDY_TEXT, 'Great saphenous vein at the junction 6 millimeters, reflux 2 seconds, mid thigh 6 '
                                 'millimeters, reflux 2 seconds, below knee 4 millimeters, no reflux.'),
                    {'superficial': [[X('vein', ('S2', 'Great saphenous vein at the junction')),
                                      X('diameter', ('S2', '6 millimeters', 1)), X('reflux', ('S2', 'reflux 2 seconds', 1))],
                                     [X('vein', ('S2', 'mid thigh')), X('diameter', ('S2', '6 millimeters', 2)),
                                      X('reflux', ('S2', 'reflux 2 seconds', 2))],
                                     [X('vein', ('S2', 'below knee')), X('diameter', ('S2', '4 millimeters')),
                                      X('reflux', ('S2', 'no reflux.'))]]})
        evaluation = self.evaluate(case)
        self.assert_view_true(evaluation)
        sizes = checks.occurrences(evaluation.transcript, src('S2', '6 millimeters'))
        tags = self.view_tags(evaluation)
        # since lane B's B6i (the lead's D879 (I1)): as written each row on its own copy alone - never the other row's
        self.assertTrue(set(sizes[0]) <= tags[1] and not set(sizes[1]) & tags[1], 'as written: row 1 on its own copy')
        self.assertTrue(set(sizes[1]) <= tags[2] and not set(sizes[0]) & tags[2], 'as written: row 2 on its own copy')
        cell = lambda ev, number, column: next(each for each in self.rows(ev)[number - 1].sentences  # noqa: E731
                                               if each.column == column)
        acts = self.act(case, [], {'op': 'edit', 'sentence': cell(evaluation, 2, 'diameter').id, 'text': '7 millimeters'})
        after = self.evaluate(case, acts)
        self.assert_view_true(after)
        self.assertFalse(set(sizes[1]) & self.view_tags(after)[1], 'the copy his edit took out is no row 1 words')
        acts = self.act(case, acts, {'op': 'delete', 'sentence': cell(after, 1, 'reflux').id})
        after = self.evaluate(case, acts)
        self.assert_view_true(after)
        refluxes = checks.occurrences(after.transcript, src('S2', 'reflux 2 seconds'))
        self.assertFalse(set(refluxes[0]) & self.view_tags(after)[2], 'the reflux he deleted is no row 2 words')
        acts = self.act(case, acts, {'op': 'delete_item', 'item': self.rows(after)[0].id})
        after = self.evaluate(case, acts)
        self.assert_view_true(after)
        self.assertFalse(set(range(9, 19)) & self.view_tags(after)[1], 'the deleted row is no one\'s words')

    def test_a_cell_his_edit_took_off_those_words_is_tagged_on_none_and_the_other_copy_leaves_the_group(self):
        """B6e's own pin of this state, moved by R8-VIEW-3 - and, since lane B's B6i (the lead's D879 (I1)), on a row's
        own stutter (a row is no longer tagged on another row's copy of the same words): row 1's diameter said twice back
        to back is tagged on both copies; his Edit of it takes its copy out of the note, and the copy left is no group:
        tagged on nothing. Row 2, saying another value, is tagged on its own copy alone throughout."""
        case = spec((STUDY_TEXT, 'Junction 6 millimeters 6 millimeters, mid thigh 7 millimeters.'),
                    {'superficial': [[X('vein', ('S2', 'Junction')), X('diameter', ('S2', '6 millimeters', 1))],
                                     [X('vein', ('S2', 'mid thigh')), X('diameter', ('S2', '7 millimeters', 1))]]})
        evaluation = self.evaluate(case)
        first, second = (next(cell for cell in item.sentences if cell.column == 'diameter')
                         for item in self.rows(evaluation))
        both = sorted(p for run in checks.occurrences(evaluation.transcript, src('S2', '6 millimeters')) for p in run)
        shown = self.shown_cells(evaluation)
        self.assertEqual((shown[first.id]['same_words'], shown[second.id]['same_words']), (both, []))
        after = self.evaluate(case, self.act(case, [], {'op': 'edit', 'sentence': first.id, 'text': 'seven millimeters'}))
        shown = self.shown_cells(after)
        self.assertEqual((shown[first.id]['same_words'], shown[second.id]['same_words']), ([], []))

    def test_a_cell_printing_part_of_a_copy_is_tagged_on_no_other(self):
        """The rule itself, on a cell as the review reads one: of two live copies of the same words, a cell that prints
        only PART of one is tagged on none of them - whatever the act that left it so; one printing a whole copy is
        tagged on both."""
        case = spec((STUDY_TEXT, 'Junction 6 millimeters 6 millimeters, mid thigh 7 millimeters.'),
                    {'superficial': [[X('vein', ('S2', 'Junction')), X('diameter', ('S2', '6 millimeters', 1))],
                                     [X('vein', ('S2', 'mid thigh')), X('diameter', ('S2', '7 millimeters', 1))]]})
        evaluation = self.evaluate(case)  # since B6i (D879 (I1)): the two live copies are row 1's own stutter
        first = next(cell for cell in self.rows(evaluation)[0].sentences if cell.column == 'diameter')
        copies = checks.occurrences(evaluation.transcript, src('S2', '6 millimeters'))
        part = copy.copy(first)
        part.positions = {copies[0][0]}
        self.assertEqual(evaluation._same_words(part), [])
        self.assertEqual(evaluation._same_words(first), sorted(copies[0] + copies[1]))

    def test_a_left_over_copy_on_the_list_stays_tagged_with_the_rows_printing_the_same_words(self):
        """A copy no act of his took out - the writer's left-over, on the list ('knee 6 millimeters', no row of his):
        B6e Left (3) tagged it with every row printing the same words; since lane B's B6i (the lead's D879 (I1)) no row
        is tagged on a copy it does not print but its own stutter, so it is tagged with none and stays on the list,
        asked; each row prints its own copy."""
        case = spec((STUDY_TEXT, 'Junction 6 millimeters, mid thigh 6 millimeters, knee 6 millimeters.'),
                    {'superficial': [[X('vein', ('S2', 'Junction')), X('diameter', ('S2', '6 millimeters', 1))],
                                     [X('vein', ('S2', 'mid thigh')), X('diameter', ('S2', '6 millimeters', 2))]]})
        evaluation = self.evaluate(case)
        sizes = checks.occurrences(evaluation.transcript, src('S2', '6 millimeters'))
        tags = self.view_tags(evaluation)
        self.assertFalse(set(sizes[2]) & (tags[1] | tags[2]))
        self.assertTrue(set(sizes[0]) <= tags[1] and set(sizes[1]) <= tags[2])
        listed = {p for entry in evaluation.review()['not_in_note'] if not entry['decided'] for p in entry['positions']}
        self.assertLessEqual(set(sizes[2]), listed)
        self.assert_view_true(evaluation)


class EachChoiceHasItsOwnIdTests(Sayings):
    """V2 (R8-VIEW-2, live since release 4.2): each choice of a used-twice item is its own - a distinct id the page's
    button carries - so 'Keep it in <row 2>' sends row 2's act, in a note with a table and in one without."""

    def used_twice(self, review):
        [item] = [each for each in review['items'] if each['kind'] == 'used_twice']
        return item

    def assert_own_ids(self, item):
        ids = [choice['choice'] for choice in item['choices']]
        self.assertEqual(len(set(ids)), len(ids), ids)
        for choice in item['choices']:
            self.assertEqual(choice['choice'], f"place:{choice['op']['sentence']}")

    def test_l5_the_row_2_button_keeps_the_words_in_row_2(self):
        case = spec((STUDY_TEXT, 'Great saphenous vein at the junction 6 millimeters, mid thigh 5 millimeters, reflux 2 '
                                 'seconds.'),
                    {'superficial': [[X('vein', ('S2', 'Great saphenous vein at the junction')),
                                      X('diameter', ('S2', '6 millimeters')), X('reflux', ('S2', 'reflux 2 seconds.'))],
                                     [X('vein', ('S2', 'mid thigh')), X('diameter', ('S2', '5 millimeters')),
                                      X('reflux', ('S2', 'reflux 2 seconds.'))]]})
        evaluation = self.evaluate(case)
        item = self.used_twice(evaluation.review())
        self.assert_own_ids(item)
        row1, row2 = (next(cell for cell in row.sentences if cell.column == 'reflux') for row in self.rows(evaluation))
        pressed = next(choice for choice in item['choices'] if 'row 2' in choice['label'])
        self.assertEqual(pressed['op']['sentence'], row2.id)
        after = self.evaluate(case, self.act(case, [], pressed['op']))
        row1, row2 = (next(cell for cell in row.sentences if cell.column == 'reflux') for row in self.rows(after))
        self.assertEqual((after.sentence_text(row1), after.sentence_text(row2)), ('', 'reflux 2 seconds.'))

    def test_l3_three_rows_each_button_its_own_row(self):
        case = spec((STUDY_TEXT, 'Junction reflux 2 seconds, mid thigh, knee 6 millimeters.'),
                    {'superficial': [[X('vein', ('S2', 'Junction')), X('diameter', ('S2', '6 millimeters'))],
                                     [X('vein', ('S2', 'mid thigh,')), X('diameter', ('S2', '6 millimeters'))],
                                     [X('vein', ('S2', 'knee')), X('diameter', ('S2', '6 millimeters'))]]})
        evaluation = self.evaluate(case)
        item = self.used_twice(evaluation.review())
        self.assert_own_ids(item)
        self.assertEqual(len(item['choices']), 3)
        for at, choice in enumerate(item['choices']):
            after = self.evaluate(case, self.act(case, [], choice['op']))
            kept = [after.sentence_text(next(cell for cell in row.sentences if cell.column == 'diameter'))
                    for row in self.rows(after)]
            self.assertEqual(kept, ['6 millimeters.' if number == at else '' for number in range(3)])

    def test_a_note_without_a_table_the_second_sentences_button_keeps_the_words_there(self):
        """Release 4.2's own shape: two findings cite one dictated run - the second sentence's choice is its own and
        sends its own sentence. The one NAMED change to a note without a table: the choice ids (D854 (2))."""
        texts = ['Colonoscopy to the cecum.', 'Polyp 5 millimeters removed with a snare.']
        raw = ns.answer({'procedure': [[ns.sentence(ns.src('S1'))]],
                         'findings': [[ns.sentence(ns.src('S2', 'Polyp 5 millimeters'))],
                                      [ns.sentence(ns.src('S2', '5 millimeters removed with a snare.'))]]})
        session = ns.Session(raw, texts)
        evaluation = session.evaluation()
        self.assertFalse(evaluation.by_eye)
        item = self.used_twice(evaluation.review())
        self.assert_own_ids(item)
        first, second = (evaluation.sections['findings'][number].sentences[0] for number in (0, 1))
        pressed = item['choices'][1]
        self.assertEqual(pressed['op']['sentence'], second.id)
        after = session.do(pressed['op'])
        first, second = (after.sections['findings'][number].sentences[0] for number in (0, 1))
        self.assertEqual((after.sentence_text(first), after.sentence_text(second)),
                         ('Polyp.', '5 millimeters removed with a snare.'))
        self.assertEqual(session.acts[-1][2], {'op': 'place', 'start': 5, 'end': 7, 'sentence': second.id},
                         'what is stored is the act, never the choice id')

    def test_an_act_recorded_while_every_choice_was_named_place_is_still_decided(self):
        """A draft without a table whose 'Keep it in ...' was pressed before the ids were distinct: what the route
        stored is the act itself ({op: place, start, end, sentence} - no choice id ever reached the server), so it is
        replayed exactly as it was taken: still decided, the words where that act kept them, the item closed."""
        texts = ['Colonoscopy to the cecum.', 'Polyp 5 millimeters removed with a snare.']
        raw = ns.answer({'procedure': [[ns.sentence(ns.src('S1'))]],
                         'findings': [[ns.sentence(ns.src('S2', 'Polyp 5 millimeters'))],
                                      [ns.sentence(ns.src('S2', '5 millimeters removed with a snare.'))]]})
        session = ns.Session(raw, texts)
        first = session.evaluation().sections['findings'][0].sentences[0]
        session.acts = [('edit', 1, {'op': 'place', 'start': 5, 'end': 7, 'sentence': first.id})]
        session.edits = 1
        after = session.evaluation()
        self.assertTrue(after.readable)
        self.assertEqual(after.sentence_text(after.sections['findings'][0].sentences[0]), 'Polyp 5 millimeters.')
        self.assertNotIn('used_twice', [item['kind'] for item in after.open])


class TheClaimRuleIsBumpedTests(SimpleTestCase):
    """What a cell and a set-aside claim changed, so TABLE_CLAIM changed: an act recorded under B6e's rule reads
    unreadable ('replay') under this one (D838 (C))."""

    def test_an_act_recorded_under_b6es_rule_is_not_replayed(self):
        self.assertNotEqual(checks.TABLE_CLAIM, 'by-eye/copy-by-surface/2')
        library._loaded.clear()
        self.addCleanup(library._loaded.clear)
        session = tables.TableSession()
        evaluation = session.evaluation()
        self.assertTrue(evaluation.readable and evaluation.by_eye)
        typed = next(sentence_ for item in evaluation.sections['study'] for sentence_ in item.sentences)
        session.acts = [('edit', 1, {'op': 'edit', 'sentence': typed.id, 'text': 'Typed study line.',
                                     'claim': 'by-eye/copy-by-surface/2'})]
        session.edits = 1
        after = session.evaluation()
        self.assertEqual((after.readable, after.reason), (False, 'replay'))
