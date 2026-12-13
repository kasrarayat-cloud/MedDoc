"""B6f's ONE SAYING - ITS TESTS RETIRED, ITS INPUTS PINNED AS FIXED CASES (lane B's B6j: the lead's D885 (2) - the coded
copy rules deleted, not repaired).

This module held B6f's rules after round 8 (R8-WORDS-1, R8-WORDS-2, R8-VIEW-1, -2 and -3): a restart's first saying set
aside by the writer, the writer's set-aside entries choosing their copy first, a row's sources said equally often taking
one saying, the view reading the note as it stands. The copy rules are gone (tests/test_dictation_tables_cited.py). What
it holds now: the restarts as their authors wrote them (RESTARTS; _random_restart, the random restarts' generator, each
its truth by construction) and the Sayings helpers the table modules use; TheRetiredTestsCasesTests - every spec its
retired tests built an answer from (60 of them rng 'b6f-restarts''s random restarts), a fixed case of
tests/dictation_coded_rule_cases.py ('sayings/<n>', its truth stated per cell); and the tests no copy rule decided,
kept: a used repetition is labelled Leave it out, never Keep the printed one; each used-twice choice is its own id; an
act recorded under B6e's rule reads 'replay'.
Each retired test and its replacement: B6j's step 5 commit message and BUILD-LOG. Made-up words only; nothing is sent
anywhere."""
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
from tests import dictation_coded_rule_cases as coded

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


class TheRetiredTestsCasesTests(coded.FixedCasePins, SimpleTestCase):
    """The specs this module's retired tests built their answers from, each a fixed case of
    tests/dictation_coded_rule_cases.py named 'sayings/<n>' (its origin the retired tests, its truth stated per cell),
    pinned as tests/test_dictation_tables_cited.py pins the rounds' cases (lane B's B6j: the lead's D885 (2))."""
    MODULE = 'sayings'
