"""The anchored row rule's seeded-error property (the lead's D805, list-free per D807; D803 (4)'s errors, through lane
N's own checks - no provider call, made-up words only): random two-leg vein worksheets with heavily repeated values
(four diameters, two reflux values, the same vein and segment names in both legs, the leg said first in each leg's
first row - BP-7), dictated in random segments (a row a segment, a leg a segment, all in one, or rows grouped), each
answered correctly by the writer, then given one seeded error at a time:

- a swap of one column's values between two rows at distance 1, 2 and far (three or more rows apart);
- a shift of a row's value into a row that said none for that column;
- the trailing 'no' of a row's reflux given to the next row (the original bug, D803);
- a value copied into a second row that said another value;
- two rows reordered in the table.

Every affected row breaks and no innocent row does; a swap of identical words does not flag; a clean worksheet breaks
nothing. Two rows trading places one or two rows apart leave the longest chain ambiguous: the rule breaks exactly one
fewest set of rows whose removal leaves the rest in spoken order - one of the two moved rows when they are
neighbours, two of the three rows of the span two apart - and every moved row's words print only as said. The same
inputs through the reference program's list-free copy give the same broken rows (BUILD-LOG.md B4, recorded once).
"""
import copy
import random

from django.test import SimpleTestCase

from dictation import library
from tests import dictation_table_support as tables
from tests.test_dictation_tables_repair2 import duplex_answer, session
from tests.dictation_table_support import AutomaticRowCheck  # D833 (B): (A) is tested with its gate on

cell, sentence = tables.cell, tables.sentence

NAMES = ('great saphenous vein at the junction', 'great saphenous vein in the thigh', 'great saphenous vein at the knee',
         'great saphenous vein in the calf', 'small saphenous vein at the junction', 'small saphenous vein in the calf',
         'anterior accessory vein', 'vein of the posterior arch')
DIAMETERS = ('three millimeters', 'four millimeters', 'five millimeters', 'six millimeters')
REFLUX = ('reflux yes', 'reflux no')
STUDY = 'Venous duplex of both legs for reflux.'
IMPRESSION = 'Reflux as described in the tables.'
MODES = ('row', 'leg', 'one', 'groups')


def worksheet(rng):
    """A made-up worksheet: [{'leg', 'words', 'cells': [(column, words)], 'fillers': n}] in spoken (and table) order.
    A row's words: its anchor (the leg first in a leg's first row), then its values in a random order, a set-aside
    "uh," before a value now and then, "measures" opening a diameter now and then (a joining word, in its cell: BP-5)."""
    rows = []
    for leg in ('right', 'left'):
        for at, name in enumerate(NAMES[:rng.randint(3, len(NAMES))]):
            anchor = (f'{leg} leg. ' if at == 0 else '') + name
            values = []
            if rng.random() > 0.12:
                values.append(('diameter', ('measures ' if rng.random() < 0.25 else '') + rng.choice(DIAMETERS)))
            if rng.random() > 0.12:
                values.append(('reflux', rng.choice(REFLUX)))
            rng.shuffle(values)
            said, fillers = [anchor], 0
            for _, words in values:
                if rng.random() < 0.3:
                    said.append('uh,')
                    fillers += 1
                said.append(words)
            rows.append({'leg': leg, 'words': ' '.join(said) + '.', 'cells': [('vein', anchor)] + values,
                         'fillers': fillers})
    return rows


def segments(rows, rng):
    """(texts, the segment label of each row): the study, the rows cut into segments by a random mode, the
    impression."""
    mode = rng.choice(MODES)
    groups = []
    if mode == 'row':
        groups = [[at] for at in range(len(rows))]
    elif mode == 'leg':
        for leg in ('right', 'left'):
            groups.append([at for at, row in enumerate(rows) if row['leg'] == leg])
    elif mode == 'one':
        groups = [list(range(len(rows)))]
    else:
        at = 0
        while at < len(rows):
            size = rng.randint(1, 3)
            groups.append(list(range(at, min(at + size, len(rows)))))
            at += size
    texts, label_of = [STUDY], {}
    for group in groups:
        texts.append(' '.join(rows[at]['words'] for at in group))
        for at in group:
            label_of[at] = f'S{len(texts)}'
    texts.append(IMPRESSION)
    return tuple(texts), label_of, mode


def answer_rows(rows, label_of):
    """The writer's correct rows: each cell its words, citing its row's segment."""
    return [[cell(column, label_of[at], words) for column, words in row['cells']] for at, row in enumerate(rows)]


def answer(texts, table_rows, label_of, rows):
    set_aside = [{'segment': label_of[at], 'words': 'uh,', 'why': 'filler', 'kept_as': []}
                 for at, row in enumerate(rows) for _ in range(row['fillers'])]
    sections = {'study': [[sentence('S1', STUDY)]], 'impression': [[sentence(f'S{len(texts)}', IMPRESSION)]]}
    return duplex_answer(texts, sections, table_rows, set_aside=set_aside)


def keys(words):
    from dictation.note import checks
    return [checks.word_key(word) for word in words.split()]


def said_in(text, row) -> bool:
    """Whether ``text``'s words stand, one run, among the words said for ``row`` (its own part of the dictation)."""
    wanted, said = keys(text), keys(row['words'])
    return any(said[at:at + len(wanted)] == wanted for at in range(len(said) - len(wanted) + 1))


def content(row):
    """A row as it prints: each cell's column and words (its keys), in column order - the words' order within the
    row as said is no part of it."""
    return sorted((column, tuple(keys(words))) for column, words in row['cells'])


def has(row, column):
    return any(each['column'] == column for each in row)


def value(row, column):
    return next(each for each in row if each['column'] == column)


def errors(rows, label_of, rng):
    """Every seeded error this worksheet allows, each (kind, the rows as the writer then gives them, the rows it
    affects, the rows that may break): rows by their place in the table, 0-based."""
    good = answer_rows(rows, label_of)
    out = []
    for column in ('diameter', 'reflux'):
        holding = [at for at, row in enumerate(good) if has(row, column)]
        for name, near in (('swap 1', lambda d: d == 1), ('swap 2', lambda d: d == 2), ('swap far', lambda d: d >= 3)):
            pairs = [(a, b) for a in holding for b in holding if a < b and near(b - a)]
            if not pairs:
                continue
            a, b = rng.choice(pairs)
            made = copy.deepcopy(good)
            first, second = value(made[a], column), value(made[b], column)
            first['text'], first['sources'], second['text'], second['sources'] = (
                second['text'], second['sources'], first['text'], first['sources'])
            # a row is affected when the value it now holds is not said in its own part (the same words are not)
            affected = {at for at, each in ((a, first), (b, second)) if not said_in(each['text'], rows[at])}
            out.append((f'{name} {column}' + ('' if affected else ' (the same words)'), made, affected, affected))
        empty = [at for at, row in enumerate(good) if not has(row, column)]
        if holding and empty:
            a, b = rng.choice(holding), rng.choice(empty)
            made = copy.deepcopy(good)
            moved = value(made[a], column)
            made[a].remove(moved)
            made[b].append(moved)
            out.append((f'shift {column}', made, set() if said_in(moved['text'], rows[b]) else {b}, {a, b}))
        copies = [(a, b) for a in holding for b in holding if a != b
                  and not said_in(value(good[a], column)['text'], rows[b])]
        if copies:
            a, b = rng.choice(copies)
            made = copy.deepcopy(good)
            value(made[b], column).update(copy.deepcopy({key: value(good[a], column)[key]
                                                         for key in ('text', 'sources')}))
            out.append((f'copy {column}', made, {b}, {b}))
    trailing = [at for at in range(len(good) - 1) if has(good[at], 'reflux')
                and keys(value(good[at], 'reflux')['text']) == ['reflux', 'no'] and not has(good[at + 1], 'reflux')]
    if trailing:
        a = rng.choice(trailing)
        made = copy.deepcopy(good)
        label = value(made[a], 'reflux')['sources'][0]['segment']
        value(made[a], 'reflux').update(text='reflux', sources=[tables.source(label, 'reflux')])
        made[a + 1].append(cell('reflux', label, 'no'))
        out.append(("trailing 'no'", made, {a + 1}, {a, a + 1}))
    for name, near in (('reorder 1', lambda d: d == 1), ('reorder 2', lambda d: d == 2),
                       ('reorder far', lambda d: d >= 3)):
        pairs = [(a, b) for a in range(len(good)) for b in range(len(good)) if a < b and near(b - a)]
        a, b = rng.choice(pairs)
        made = copy.deepcopy(good)
        made[a], made[b] = made[b], made[a]
        same = content(rows[a]) == content(rows[b])  # two rows that print alike: nothing moved
        out.append((name + (' (the same words)' if same else ''), made, set() if same else {a, b},
                    set() if same else set(range(a, b + 1))))
    return out


def broken_rows(evaluation):
    stored = [item.id for item in evaluation.sections['superficial'] if item.row]
    hit = {row for item in evaluation.open if item['kind'] == 'stretch' for row in item['rows']}
    return {stored.index(row) for row in hit if row in stored}


def seeded(trials, seed):
    """(worksheet number, mode, kind, expected affected, allowed, broken) for every seeded error of ``trials`` random
    worksheets, and for each clean one (kind 'clean')."""
    rng = random.Random(seed)
    for number in range(trials):
        rows = worksheet(rng)
        texts, label_of, mode = segments(rows, rng)
        good = answer_rows(rows, label_of)
        yield number, mode, 'clean', texts, good, set(), set(), rows, label_of
        for kind, made, affected, allowed in errors(rows, label_of, rng):
            yield number, mode, kind, texts, made, affected, allowed, rows, label_of


class TheSeededErrorPropertyTests(AutomaticRowCheck, SimpleTestCase):
    """D805's property on random worksheets (see the module): seed 805, 120 worksheets, every error each allows."""
    maxDiff = None
    TRIALS, SEED = 120, 805
    # the named limit, measured with this seed and pinned so that any change of it shows (B4): of the reorders, 11 said
    # in ONE segment broke one row more than the moved two (a neighbour, its name said in the other leg too - the chain's
    # tie, as the reference program's), and 1 reorder of two rows that print alike, each in its own segment, broke both
    AMBIGUOUS = 12

    def setUp(self):
        self.addCleanup(library._loaded.clear)

    def test_every_affected_row_breaks_and_no_innocent_row_does(self):
        missed, innocent, ambiguous, measured = [], [], [], {}
        for number, mode, kind, texts, made, affected, allowed, rows, label_of in seeded(self.TRIALS, self.SEED):
            evaluation = session(answer(texts, made, label_of, rows), texts).evaluation()
            self.assertTrue(evaluation.readable, (number, kind, evaluation.reason))
            broken = broken_rows(evaluation)
            measured[kind.split(' (')[0].split()[0]] = measured.get(kind.split(' (')[0].split()[0], 0) + 1
            if kind.startswith('reorder'):
                # rows that print alike are one row to the rule (it reads positions and words, never which leg a row
                # was meant for): a moved row may stand where its twin was said, and the twin break in its place
                twins = {at for at in range(len(rows)) for moved in affected
                         if at not in affected and content(rows[at]) == content(rows[moved])}
                if affected and not broken & (affected | twins):
                    missed.append((number, mode, kind, sorted(affected), sorted(broken)))  # a reorder never passes
                    continue
                # the fewest rows whose removal leaves the rest in spoken order: one of two neighbours; two of the three
                # rows of a span two apart (the chain's tie - either is a fewest set); the two moved rows when farther
                fewest = {'reorder 1': 1, 'reorder 2': 2}.get(kind, 2)
                exact = len(broken) == fewest and not broken - (allowed | twins if kind != 'reorder far'
                                                                else affected | twins)
                if not affected or (mode == 'one' and not exact):
                    # the named limit (D805's "ties to the earliest", as the reference program ties): rows that trade
                    # places among names said in both legs in ONE segment may break a row beside the moved one, and
                    # two rows that print alike, said in their own segments, break when reordered - counted, pinned
                    if broken if not affected else True:
                        ambiguous.append((number, mode, kind, sorted(affected), sorted(broken)))
                    continue
                if len(broken) != fewest:
                    missed.append((number, mode, kind, sorted(affected), sorted(broken)))
                if broken - (allowed | twins if kind != 'reorder far' else affected | twins):
                    innocent.append((number, mode, kind, sorted(allowed), sorted(broken)))
                continue
            if affected - broken:
                missed.append((number, mode, kind, sorted(affected), sorted(broken)))
            if broken - allowed:
                innocent.append((number, mode, kind, sorted(allowed), sorted(broken)))
        self.assertEqual((missed, innocent), ([], []))
        self.assertEqual(len(ambiguous), self.AMBIGUOUS, ambiguous)
        for kind in ('clean', 'swap', 'shift', 'copy', 'trailing', 'reorder'):  # each error class was seeded
            self.assertGreater(measured.get(kind, 0), 10 if kind != 'trailing' else 3, kind)
