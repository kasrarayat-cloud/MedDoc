"""THE SEEDED MERGES (the lead's D811, after Fable 5.2's answer to brief 4; its test plan's B and A): two or three
dictated rows printed as ONE row of a table, made by editing the printed table of a correct random worksheet. Made-up
words only; no provider call. Not a test module (the suite runs tests/test_*.py only): the generator the CI property
(tests/test_dictation_tables_merged.py) and the lead's lab scripts both read - import it, call cases(trials, seed), and
put each case's `texts` and `answer` through the checks or the paid reads.

Each worksheet is one of tests/test_dictation_tables_seeded.py's (worksheet() and segments(): random two-leg vein
worksheets, the leg said first in each leg's first row - BP-7 - dictated in random segments), made correctly by the
writer, then merged one way at a time:

- every ADJACENT pair of the table's rows: the second row deleted, and the first given its own values ('first'), the
  second's ('second'), or each mix of the two by column ('mix diameter', 'mix reflux': that column the second's, the
  other the first's) - a column the giving row did not say is no cell;
- the table's FIRST row dropped (its words land before the table's first row) and its LAST row dropped;
- THREE rows merged into one (the first and the two after it), the first's values kept;
- on variant worksheets made for it: both rows with IDENTICAL values, an ALL-NORMAL second row (its reflux only, said
  'reflux no'), and a CONTAINED name - a 'femoral vein' row beside a 'common femoral vein' row, in either order.

A case is a dict: number, mode (segments()'s), kind, texts (the transcript's segments), answer (the writer's answer in
vein.duplex@3 shape, tests/test_dictation_tables_repair2.duplex_answer), rows (the dictated rows, each its words and
cells), label_of, keeper (the place in the PRINTED table of the row the merged words were given to, or None when the
first row was dropped), dropped (the places, in the DICTATED rows, of the rows the printed table lost), spans (each
dictated row's word positions in the transcript), starts (the true segment starts - each dictated row's first words in
spoken order, as a reader quotes them: the oracle's answer to the row-start read).
"""
import copy
import random

from tests import dictation_table_support as tables

VALUE_COLUMNS = ('diameter', 'reflux')
NORMAL = ('reflux', 'reflux no')  # an all-normal row says only this
CONTAINED = ('common femoral vein', 'femoral vein')  # a name inside another name (D811: femoral / common femoral)


def _seeded():
    from tests import test_dictation_tables_seeded as seeded  # one maker of worksheets (imported when used)
    return seeded


def row_of(leg, anchor, values, fillers=()):
    """A dictated row in worksheet()'s shape: its anchor, then its values in the order given, a set-aside 'uh,' before
    the values ``fillers`` names (their indexes)."""
    said, count = [anchor], 0
    for at, (_, words) in enumerate(values):
        if at in fillers:
            said.append('uh,')
            count += 1
        said.append(words)
    return {'leg': leg, 'words': ' '.join(said) + '.', 'cells': [('vein', anchor)] + list(values), 'fillers': count}


def _values(row):
    return [(column, words) for column, words in row['cells'] if column != 'vein']


def spans(texts, label_of, rows) -> list:
    """Each dictated row's word positions in the transcript (positions as the checks count them: the segments in order,
    each segment's words split on white space)."""
    start, at = {}, 0
    for number, text in enumerate(texts, 1):
        start[f'S{number}'] = at
        at += len(text.split())
    out, cursor = [], {}
    for index, row in enumerate(rows):
        label = label_of[index]
        segment_text = texts[int(label[1:]) - 1].split()
        offset = cursor.get(label, 0)
        size = len(row['words'].split())
        assert segment_text[offset:offset + size] == row['words'].split(), (index, label)
        out.append(tuple(range(start[label] + offset, start[label] + offset + size)))
        cursor[label] = offset + size
    return out


def true_starts(rows) -> list:
    """The oracle row-start read's answer: each dictated row's anchor words (its first words), in spoken order."""
    return [row['cells'][0][1] for row in rows]


def _answer(texts, table_rows, label_of, rows):
    return _seeded().answer(texts, table_rows, label_of, rows)


def merged(good, keep, gone, take):
    """The writer's rows with the rows at ``gone`` (places in ``good``) deleted and the row at ``keep`` given, for each
    value column, the cell of the row ``take`` names for it (the keeper itself, or one of ``gone``)."""
    made = copy.deepcopy(good)
    keeper = made[keep]
    cells = [cell for cell in keeper if cell['column'] == 'vein']
    for column in VALUE_COLUMNS:
        giver = good[take.get(column, keep)]
        cells += [copy.deepcopy(cell) for cell in giver if cell['column'] == column]
    made[keep] = cells
    return [row for at, row in enumerate(made) if at not in gone]


def merges(rows, label_of):
    """Every seeded merge of one worksheet: (kind, the writer's rows, keeper's printed place or None, dropped dictated
    places) - see the module."""
    seeded = _seeded()
    good = seeded.answer_rows(rows, label_of)
    out = []
    for first in range(len(good) - 1):
        second = first + 1
        out.append(('pair first', merged(good, first, {second}, {}), first, [second]))
        out.append(('pair second', merged(good, first, {second}, {c: second for c in VALUE_COLUMNS}), first, [second]))
        for column in VALUE_COLUMNS:
            out.append((f'pair mix {column}', merged(good, first, {second}, {column: second}), first, [second]))
    out.append(('first row dropped', [row for at, row in enumerate(good) if at != 0], None, [0]))
    last = len(good) - 1
    out.append(('last row dropped', [row for at, row in enumerate(good) if at != last], last - 1, [last]))
    for first in range(len(good) - 2):
        out.append(('three merged', merged(good, first, {first + 1, first + 2}, {}), first, [first + 1, first + 2]))
    return out


def variants(rows, rng):
    """The variant worksheets (see the module): (name, rows, the pair to merge - the first's place), each made from
    ``rows`` by giving one adjacent pair identical values, an all-normal second row, or a contained name."""
    out = []
    at = rng.randrange(len(rows) - 1)
    same = copy.deepcopy(rows)
    first = same[at]
    same[at + 1] = row_of(same[at + 1]['leg'], same[at + 1]['cells'][0][1], _values(first))
    out.append(('identical values', same, at))
    at = rng.randrange(len(rows) - 1)
    normal = copy.deepcopy(rows)
    normal[at + 1] = row_of(normal[at + 1]['leg'], normal[at + 1]['cells'][0][1], [NORMAL])
    out.append(('all-normal second row', normal, at))
    inner = [at for at in range(len(rows) - 1) if ' leg. ' not in rows[at]['cells'][0][1]]  # never a leg's opener row
    for order in (CONTAINED, CONTAINED[::-1]):
        at = rng.choice(inner)
        named = copy.deepcopy(rows)
        leg = named[at]['leg']
        named[at] = row_of(leg, order[0], _values(named[at]))
        named.insert(at + 1, row_of(leg, order[1], [('diameter', rng.choice(_seeded().DIAMETERS)), NORMAL]))
        out.append((f'contained name ({order[0]} then {order[1]})', named, at))
    return out


def _case(number, mode, kind, texts, label_of, rows, table_rows, keeper, dropped):
    return {'number': number, 'mode': mode, 'kind': kind, 'texts': texts, 'rows': rows, 'label_of': label_of,
            'answer': _answer(texts, table_rows, label_of, rows), 'keeper': keeper, 'dropped': list(dropped),
            'spans': spans(texts, label_of, rows), 'starts': true_starts(rows)}


def cases(trials, seed):
    """Every seeded merge of ``trials`` random worksheets (seed ``seed``), and of their variant worksheets."""
    seeded = _seeded()
    rng = random.Random(seed)
    for number in range(trials):
        rows = seeded.worksheet(rng)
        texts, label_of, mode = seeded.segments(rows, rng)
        for kind, table_rows, keeper, dropped in merges(rows, label_of):
            yield _case(number, mode, kind, texts, label_of, rows, table_rows, keeper, dropped)
        for name, varied, at in variants(rows, rng):
            texts, label_of, mode = seeded.segments(varied, rng)
            good = seeded.answer_rows(varied, label_of)
            table_rows = merged(good, at, {at + 1}, {c: at + 1 for c in VALUE_COLUMNS}) if name.startswith('identical') \
                else merged(good, at, {at + 1}, {})
            yield _case(number, mode, name, texts, label_of, varied, table_rows, at, [at + 1])


def clean(trials, seed):
    """Clean worksheets (their own stream, seed ``seed``): each as the writer makes it correctly, no merge - D's rows."""
    seeded = _seeded()
    rng = random.Random(seed)
    for number in range(trials):
        rows = seeded.worksheet(rng)
        texts, label_of, mode = seeded.segments(rows, rng)
        good = seeded.answer_rows(rows, label_of)
        yield {'number': number, 'mode': mode, 'kind': 'clean', 'texts': texts, 'rows': rows, 'label_of': label_of,
               'answer': _answer(texts, good, label_of, rows), 'keeper': None, 'dropped': [],
               'spans': spans(texts, label_of, rows), 'starts': true_starts(rows)}


def oracle_quotes(case) -> list:
    """The true starts as the row-start read answers them (quotes of each dictated row's first words)."""
    return list(case['starts'])


__all__ = ['cases', 'clean', 'merges', 'variants', 'merged', 'spans', 'true_starts', 'oracle_quotes', 'row_of',
           'tables']
