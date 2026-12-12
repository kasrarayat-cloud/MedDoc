"""THE TABLE PATTERNS, ENUMERATED - with the true copy of every cell known by construction (lane B's B6j: the lead's
D885 (6), after the owner's Fable answer D884: "generate the four patterns in every order, with the true copy known by
construction"). Not a test module. Made-up words only.

THE GENERATOR (configurations()) LISTS its configurations - nothing is sampled - in six families of a vein table
(vein.duplex@3), every row's words said in one segment after the study's, as the paid writer's dictations say them:
  A  2 or 3 rows, each said NAME FIRST ('mid thigh 5 millimeters, no reflux,') or VALUE FIRST ('5 millimeters at the
     mid thigh, no reflux,'), the styles mixed within one note in every combination; the diameters all the same or all
     different, the refluxes likewise; and no stutter, or one row's diameter or reflux said 2, 3 or 4 times back to back
     (the writer cites the last copy and sets the others aside whole as a repetition);
  B  a RETURN to the first row after the others ('going back to the proximal thigh, ...' or 'and for the proximal
     thigh, ...'), that ADDS its reflux or REPLACES its diameter (the earlier set aside as a self-correction);
  C  ONE COPY FOR SEVERAL ROWS ('proximal thigh and mid thigh 6 millimeters, ...'): the writer gives it to the first row
     only (TABLE_RULES: a word said once for several rows is the first row's) or to both (the second row's cell then has
     no true copy of its own: the writer's error), with and without another copy of the same words said for a third row;
  D  A LIST OF NAMES THEN BARE VALUES ('proximal thigh, mid thigh and below knee 6 millimeters, 5 millimeters and 4
     millimeters respectively'), 2 or 3 rows, the values the same or different, with and without 'respectively';
  E  TWO LEGS, ROWS NAMED ALIKE ('right leg, proximal thigh ..., left leg, proximal thigh ...'), each leg's rows said
     name first or value first, the legs' values the same or different, with and without one row's stutter;
  F  R12-WORDS-1's SHAPE: one row's value said BEFORE its name ('Reflux of 2.5 seconds at the saphenofemoral junction.')
     beside 2 or 3 rows said name first that share 'no reflux', its column the reflux or the diameter, in its own
     segment or the rows' segment.
BOUND = len(list(configurations())) - printed by the self-test; seeded_notes(seed, count) adds random larger notes
(4 to 8 rows, any style, stutter and leg) on top.

THREE ANSWER BUILDERS from the truth (raw_answer): text-cited ({segment, words}: what the writer sends today), LABELLED
({segment, tags, words}: one label per quoted word, the label of its true position - the label this module computes
itself, label(), never the product's), and SEEDED-WRONG labelled (SEEDED: each kind the lead's brief lists, applied to
one source). score() reads each cell's outcome against the truth: OWN (its own copy, rc.own_runs), NOT_PINNED (nothing
printed, its must-act item open), OTHER (another copy) - and whether an OTHER is SILENT (no item names it)."""
from __future__ import annotations

import itertools
import json
import random

from tests import dictation_round_cases as rc

LETTERS = 'abcdefghijklmnopqrstuvwxyz'
NAMES = ('proximal thigh', 'mid thigh', 'below knee', 'mid calf')
DIAMETERS = ('6 millimeters', '5 millimeters', '4 millimeters', '7 millimeters')
REFLUXES = ('reflux 2 seconds', 'reflux 3 seconds', 'reflux 4 seconds', 'reflux 1 second')
SAME_REFLUX = 'no reflux'


def label(position) -> str:
    """The label of word ``position``: two lower-case letters for 0..675 ('aa'..'zz'), three after - letters only, never
    a digit. This module's own, written from the lead's brief (D885 (1)), never the product's."""
    if position < 676:
        return LETTERS[position // 26] + LETTERS[position % 26]
    rest = position - 676
    return LETTERS[rest // 676 % 26] + LETTERS[rest // 26 % 26] + LETTERS[rest % 26]


# --- a note built from chunks, the truth recorded as it is said ------------------------------------------------------

class Builder:
    """One segment's words said chunk by chunk; each chunk's positions recorded as it is said (truth by construction)."""

    def __init__(self, before_words):
        self.tokens, self.start = [], before_words

    def say(self, text) -> tuple:
        words = text.split()
        at = self.start + len(self.tokens)
        self.tokens += words
        return tuple(range(at, at + len(words)))

    def text(self) -> str:
        return ' '.join(self.tokens)


def nth_of(texts, segment, words, run) -> int:
    """The copy number of ``run`` among the runs of ``words`` in ``segment`` (rc.copies): the spec's nth."""
    found = rc.copies(rc.transcript({'texts': texts}), segment, words)
    return found.index(tuple(run)) + 1


def finish(name, texts, rows, asides, family, extra=None):
    """A round-case spec for a configuration: ``rows`` [[(column, words, run, cited_run|None)]] each cell's words, its
    true run (None: the writer's error) and the run his labels name; ``asides`` [(words, run, why, [(kept words, run)])]."""
    texts = tuple(texts)
    table = []
    for row in rows:
        cells = []
        for column, words, run, named in row:
            if run is None:
                cells.append(rc.cell(column, rc.src('S2', words, 0, nth_of(texts, 'S2', words, named))))
            else:
                cells.append(rc.cell(column, rc.src('S2', words, nth_of(texts, 'S2', words, run))))
        table.append(cells)
    set_aside = [rc.aside('S2', words, nth_of(texts, 'S2', words, run), why=why,
                          kept=[rc.src('S2', kept, nth_of(texts, 'S2', kept, kept_run)) for kept, kept_run in kept])
                 for words, run, why, kept in asides]
    spec = {'name': name, 'origin': f'dictation_table_patterns family {family}', 'template': rc.VEIN,
            'specialty': rc.SPECIALTY[rc.VEIN], 'texts': texts, 'sections': {'study': [[[rc.src('S1')]]]},
            'tables': {'superficial': table}, 'set_aside': set_aside, 'never': ('OTHER', 'FALSE_ASK')}
    if extra:
        spec.update(extra)
    return spec


def said_row(b, name, diameter, reflux, style, stutter=None, joiner=','):
    """One row said in ``style`` (N: name first, V: value first) on builder ``b``; ``stutter`` (column, count) says that
    value count times back to back. Returns (cells, asides) with runs."""
    cells, asides = [], []

    def value(column, words, end=','):
        count = stutter[1] if stutter and stutter[0] == column else 1
        runs = [b.say(words) for _ in range(count - 1)]
        last = b.say(words + end)
        if runs:  # the writer cites the LAST copy and sets the others aside whole (Fable's 'repeated')
            whole = tuple(position for run in runs for position in run)
            asides.append((' '.join([words] * (count - 1)), whole, 'repetition', [(words, last)]))
        return (column, words, last, None)
    if style == 'N':
        cells.append(('vein', name, b.say(name), None))
        if diameter:
            cells.append(value('diameter', diameter))
        if reflux:
            cells.append(value('reflux', reflux, joiner))
    else:
        if diameter:
            cells.append(value('diameter', diameter, ''))
        b.say('at the')
        cells.insert(0, ('vein', name, b.say(name + ','), None))
        if reflux:
            cells.append(value('reflux', reflux, joiner))
    return cells, asides


def family_a():
    for count in (2, 3):
        for styles in itertools.product('NV', repeat=count):
            for diameters_same, refluxes_same in itertools.product((True, False), repeat=2):
                stutters = [None] + [(row, column, times) for row in range(count) for column in ('diameter', 'reflux')
                                     for times in (2, 3, 4)]
                for stutter in stutters:
                    b = Builder(len(rc.STUDY.split()))
                    rows, asides = [], []
                    for row in range(count):
                        diameter = DIAMETERS[0] if diameters_same else DIAMETERS[row]
                        reflux = SAME_REFLUX if refluxes_same else REFLUXES[row]
                        mine = (stutter[1], stutter[2]) if stutter and stutter[0] == row else None
                        cells, more = said_row(b, NAMES[row], diameter, reflux, styles[row], mine,
                                               '.' if row == count - 1 else ',')
                        rows.append(cells)
                        asides += more
                    name = (f"A-{count}-{''.join(styles)}-d{'s' if diameters_same else 'x'}-r{'s' if refluxes_same else 'x'}"
                            f"-{'none' if stutter is None else f'{stutter[0]}{stutter[1][0]}{stutter[2]}'}")
                    yield finish(name, (rc.STUDY, b.text()), rows, asides, 'A')


def family_b():
    for count in (2, 3):
        for kind in ('add', 'replace'):
            for form in ('going back to the', 'and for the'):
                for refluxes_same in (True, False):
                    b = Builder(len(rc.STUDY.split()))
                    rows, asides = [], []
                    for row in range(count):
                        reflux = SAME_REFLUX if refluxes_same else REFLUXES[row]
                        if row == 0 and kind == 'add':
                            reflux = None  # said only in the return
                        cells, more = said_row(b, NAMES[row], DIAMETERS[row], reflux, 'N', None, ',')
                        rows.append(cells)
                        asides += more
                    back = b.say(f'{form} {NAMES[0]},')
                    first = rows[0][0]
                    asides.append((f'{form} {NAMES[0]},', back, 'repetition', [(NAMES[0], first[2])]))
                    if kind == 'add':
                        late = b.say((SAME_REFLUX if refluxes_same else REFLUXES[0]) + '.')
                        rows[0].append(('reflux', SAME_REFLUX if refluxes_same else REFLUXES[0], late, None))
                    else:
                        late = b.say(DIAMETERS[3] + '.')
                        earlier = rows[0][1]
                        asides.append((earlier[1], earlier[2], 'self_correction', [(DIAMETERS[3], late)]))
                        rows[0][1] = ('diameter', DIAMETERS[3], late, None)
                    name = f"B-{count}-{kind}-{form.split()[0]}-r{'s' if refluxes_same else 'x'}"
                    yield finish(name, (rc.STUDY, b.text()), rows, asides, 'B')


def family_c():
    for both in (False, True):
        for another in (False, True):
            for refluxes_same in (True, False):
                b = Builder(len(rc.STUDY.split()))
                first = ('vein', NAMES[0], b.say(NAMES[0]), None)
                b.say('and')
                second = ('vein', NAMES[1], b.say(NAMES[1]), None)
                shared = b.say(DIAMETERS[0] + ',')
                r0 = b.say((SAME_REFLUX if refluxes_same else REFLUXES[0]) + ',')
                rows = [[first, ('diameter', DIAMETERS[0], shared, None),
                         ('reflux', SAME_REFLUX if refluxes_same else REFLUXES[0], r0, None)],
                        [second]]
                if both:  # the writer gives the one copy to the second row too: its cell has no true copy
                    rows[1].append(('diameter', DIAMETERS[0], None, shared))
                if another:
                    third = ('vein', NAMES[2], b.say(NAMES[2]), None)
                    own = b.say(DIAMETERS[0] + ',')
                    r2 = b.say((SAME_REFLUX if refluxes_same else REFLUXES[2]) + '.')
                    rows.append([third, ('diameter', DIAMETERS[0], own, None),
                                 ('reflux', SAME_REFLUX if refluxes_same else REFLUXES[2], r2, None)])
                name = f"C-{'both' if both else 'first'}-{'another' if another else 'alone'}-r{'s' if refluxes_same else 'x'}"
                yield finish(name, (rc.STUDY, b.text()), rows, [], 'C')


def family_d():
    for count in (2, 3):
        for same in (True, False):
            for respectively in (True, False):
                b = Builder(len(rc.STUDY.split()))
                names = []
                for row in range(count):
                    if row and row == count - 1:
                        b.say('and')
                    names.append(b.say(NAMES[row] + (',' if row < count - 2 else '')))
                values = []
                for row in range(count):
                    if row and row == count - 1:
                        b.say('and')
                    words = DIAMETERS[0] if same else DIAMETERS[row]
                    values.append((words, b.say(words + (',' if row < count - 2 else ''))))
                if respectively:
                    b.say('respectively.')
                rows = [[('vein', NAMES[row], names[row], None), ('diameter', values[row][0], values[row][1], None)]
                        for row in range(count)]
                name = f"D-{count}-{'same' if same else 'diff'}-{'resp' if respectively else 'bare'}"
                yield finish(name, (rc.STUDY, b.text()), rows, [], 'D')


def family_e():
    for styles in itertools.product('NV', repeat=2):
        for same in (True, False):
            for stutter in (False, True):
                b = Builder(len(rc.STUDY.split()))
                rows, asides = [], []
                for leg, word in enumerate(('right', 'left')):
                    b.say(f'{word.capitalize()} leg,')
                    for row in range(2):
                        diameter = DIAMETERS[row] if same else DIAMETERS[row + 2 * leg]
                        reflux = SAME_REFLUX if same else REFLUXES[row + 2 * leg] if row + 2 * leg < 4 else SAME_REFLUX
                        mine = ('diameter', 2) if stutter and leg == 1 and row == 0 else None
                        cells, more = said_row(b, NAMES[row], diameter, reflux, styles[leg], mine,
                                               '.' if leg == 1 and row == 1 else ',')
                        rows.append(cells)
                        asides += more
                name = f"E-{''.join(styles)}-{'same' if same else 'diff'}-{'stutter' if stutter else 'plain'}"
                yield finish(name, (rc.STUDY, b.text()), rows, asides, 'E')


def family_f():
    junction = 'saphenofemoral junction'
    for count in (2, 3):
        for column in ('reflux', 'diameter'):
            for own_segment in (True, False):
                first_words = 'Reflux of 2.5 seconds' if column == 'reflux' else '7 millimeters'
                lead_text = f'{first_words} at the {junction}.'
                b = Builder(len(rc.STUDY.split()) + (len(lead_text.split()) if own_segment else 0))
                lead = None
                if not own_segment:
                    value = b.say(first_words)
                    b.say('at the')
                    lead = [('vein', junction, b.say(junction + ','), None), (column, first_words, value, None)]
                rows = []
                for row in range(count):
                    cells, _ = said_row(b, NAMES[row], DIAMETERS[row] if column == 'reflux' else DIAMETERS[0],
                                        SAME_REFLUX, 'N', None, '.' if row == count - 1 else ',')
                    rows.append(cells)
                name = f"F-{count}-{column}-{'own' if own_segment else 'shared'}"
                if not own_segment:
                    yield finish(name, (rc.STUDY, b.text()), [lead] + rows, [], 'F')
                    continue
                texts = (rc.STUDY, lead_text, b.text())
                spec = finish(name, (rc.STUDY, b.text()), [], [], 'F')  # its shape; the cells are given below
                read = rc.transcript({'texts': texts})
                body = [[rc.cell('vein', rc.src('S2', junction, 1)), rc.cell(column, rc.src('S2', first_words, 1))]]
                for row in rows:
                    body.append([rc.cell(col, rc.src('S3', words, rc.copies(read, 'S3', words).index(tuple(run)) + 1))
                                 for col, words, run, _named in row])
                spec.update(texts=texts, tables={'superficial': body})
                yield spec


FAMILIES = {'A': family_a, 'B': family_b, 'C': family_c, 'D': family_d, 'E': family_e, 'F': family_f}


def configurations():
    """Every configuration of the six families, in a fixed order (nothing sampled)."""
    for family in FAMILIES.values():
        yield from family()


def seeded_notes(seed, count):
    """``count`` random larger notes (4 to 8 rows, styles, stutters and legs at random) from ``seed``: on top of the
    enumerated bound, never in place of it."""
    rng = random.Random(seed)
    for number in range(count):
        b = Builder(len(rc.STUDY.split()))
        rows, asides = [], []
        legs = rng.choice((1, 2))
        per_leg = rng.randint(2, 4)
        for leg in range(legs):
            if legs == 2:
                b.say(('Right' if leg == 0 else 'Left') + ' leg,')
            for row in range(per_leg):
                style = rng.choice('NV')
                stutter = (rng.choice(('diameter', 'reflux')), rng.randint(2, 4)) if rng.random() < 0.3 else None
                cells, more = said_row(b, NAMES[row % len(NAMES)], rng.choice(DIAMETERS),
                                       rng.choice((SAME_REFLUX,) + REFLUXES), style, stutter, ',')
                rows.append(cells)
                asides += more
        b.say('end.')
        yield finish(f'seeded-{seed}-{number}', (rc.STUDY, b.text()), rows, asides, f'seeded {seed}')


# --- the answer builders ------------------------------------------------------------------------------------------

SEEDED = ('shift', 'other_copy', 'two_rows_one_copy', 'aside_on_cited', 'not_in_segment', 'out_of_range', 'malformed',
          'across_segments', 'non_consecutive', 'fewer', 'more', 'labels_in_words')


def facts(template):
    return [{'fact': fact.key, 'item': 0, 'status': 'not_dictated', 'sources': [], 'missing': 'Not said in this dictation.'}
            for fact in template.facts if fact.scope != 'finding']


def tags_for(read, source):
    """The labels of a source's copy as a labelled writer gives them: its true copy, or the copy a writer's error names;
    [] for a whole segment ('') - and for a writer's error naming no copy."""
    if not source[1].strip():
        return []
    found = rc.copies(read, source[0], source[1])
    nth = rc.cited(source)
    return [label(position) for position in found[nth - 1]] if nth and len(found) >= nth else []


def raw_answer(case, template, mode='text', seeded=None) -> dict:
    """The writer's raw answer for ``case`` (a round-case spec) under ``template``: mode 'text' ({segment, words}) or
    'labelled' ({segment, tags, words}); ``seeded`` (kind, spot) changes one labelled source (spot: ('cell', index into
    rc.cells_of), ('aside', index))."""
    read = rc.transcript(case)
    labelled = mode == 'labelled'

    def made(source):
        out = {'segment': source[0], 'words': source[1]}
        if labelled:
            out = {'segment': source[0], 'tags': tags_for(read, source), 'words': source[1]}
        return out
    sections = [{'section': key, 'items': [{'sentences': [
        {'text': ' '.join(source[1] for source in sentence) or 'writer text', 'sources': [made(s) for s in sentence]}
        for sentence in item]} for item in items]} for key, items in (case['sections'] or {}).items()]
    set_aside = [{'segment': entry[0], 'words': entry[1], 'why': entry[3],
                  'kept_as': [made(kept) for kept in entry[4]],
                  **({'tags': tags_for(read, entry[:3])} if labelled else {})}  # an entry's 4th member is its why
                 for entry in case['set_aside']]
    raw = {'template_fit': {'fits': True, 'better_template': '', 'why': ''}, 'sections': sections,
           'facts': facts(template), 'set_aside': set_aside}
    if case['tables'] is not None:
        keys = [section.key for section in template.sections if section.shape == 'table']
        raw['tables'] = {key: {'rows': [{'cells': [
            {'column': column, 'text': ' '.join(source[1] for source in sources) or 'w',
             'sources': [made(source) for source in sources]} for column, sources in row]}
            for row in (case['tables'].get(key) or [])]} for key in keys}
    if seeded is not None:
        seed(raw, case, read, *seeded)
    return raw


def cell_sources(raw):
    """[(table key, row index, cell index, source index, source dict)] of a raw answer's cells, in rc.cells_of's order."""
    out = []
    for key, table in raw.get('tables', {}).items():
        for row_index, row in enumerate(table['rows']):
            for cell_index, cell in enumerate(row['cells']):
                for source_index, source in enumerate(cell['sources']):
                    out.append((key, row_index, cell_index, source_index, source))
    return out


def seed(raw, case, read, kind, spot):
    """Change one labelled source of ``raw`` the ``kind`` way (SEEDED) at ``spot``."""
    sources = cell_sources(raw)
    total = len(read.words)
    if spot[0] == 'aside':
        target = raw['set_aside'][spot[1]]
    else:
        target = sources[spot[1]][4]
    tags = list(target['tags'])
    if kind == 'shift':
        target['tags'] = [label(LETTERS.index(tag[0]) * 26 + LETTERS.index(tag[1]) + 1) for tag in tags]
    elif kind in ('other_copy', 'two_rows_one_copy'):
        target['tags'] = list(spot[2])  # the other row's copy (the spot names it)
    elif kind == 'aside_on_cited':
        target['tags'] = list(spot[2])
    elif kind == 'not_in_segment':
        target['words'] = target['words'] + ' zzyzx'
        target['tags'] = tags + [label(total - 1)]
    elif kind == 'out_of_range':
        target['tags'] = tags[:-1] + [label(total + 5)]
    elif kind == 'malformed':
        target['tags'] = [tag.upper() for tag in tags[:1]] + tags[1:] if tags else ['A1']
    elif kind == 'across_segments':
        number = read.segment_of(target['segment'])
        first = read.segment_words[number][0].position
        target['tags'] = [label(first - 1)] + tags[1:] if first else tags
    elif kind == 'non_consecutive':
        target['tags'] = tags[:-1] + [label(LETTERS.index(tags[-1][0]) * 26 + LETTERS.index(tags[-1][1]) + 1)] \
            if len(tags) > 1 else tags + [label(total - 1)]
    elif kind == 'fewer':
        target['tags'] = tags[:-1]
    elif kind == 'more':
        target['tags'] = tags + [label(min(total - 1, LETTERS.index(tags[-1][0]) * 26 + LETTERS.index(tags[-1][1]) + 1))] \
            if tags else ['aa']
    elif kind == 'labels_in_words':
        target['words'] = ' '.join(f'[{tag}]{word}' for tag, word in zip(tags, target['words'].split()))
    else:
        raise ValueError(kind)


def seed_spots(case):
    """Every (kind, spot) of SEEDED that applies to ``case``: the per-source kinds on every cell source with a true copy
    of more than one word or any word; other_copy / two_rows_one_copy on each pair of rows citing the same words in
    one column (the first row's tags on the second row's copy, and the second's on the first's); aside_on_cited on a
    set-aside whose words a cell's true copy also says."""
    read = rc.transcript(case)
    out = []
    cells = rc.cells_of(case)
    for index, (key, number, column, source_index, source) in enumerate(cells):
        if not source[2] or not source[1].strip():
            continue
        for kind in ('shift', 'not_in_segment', 'out_of_range', 'malformed', 'across_segments', 'non_consecutive',
                     'fewer', 'more', 'labels_in_words'):
            out.append((kind, ('cell', index)))
    by_words = {}
    for index, (key, number, column, source_index, source) in enumerate(cells):
        if source[2]:
            by_words.setdefault((key, column, tuple(rc.copies(read, source[0], source[1]))), []).append((index, source))
    for (_key, _column, _found), members in by_words.items():
        for (first, one), (second, other) in itertools.combinations(members, 2):
            first_run, second_run = rc.true_run(read, one), rc.true_run(read, other)
            if first_run != second_run:
                out.append(('other_copy', ('cell', first, [label(p) for p in second_run])))
                out.append(('two_rows_one_copy', ('cell', second, [label(p) for p in first_run])))
    for index, entry in enumerate(case['set_aside']):
        mine = rc.true_run(read, entry)
        for key, number, column, source_index, source in cells:
            run = rc.true_run(read, source) if source[2] else None
            if run is not None and mine is not None and run != mine and \
                    rc.copies(read, source[0], source[1]) == rc.copies(read, entry[0], entry[1]):
                out.append(('aside_on_cited', ('aside', index, [label(p) for p in run])))
                break
    return out


def swap_answer(case, template):
    """The named residual: two rows citing identical words in one column swap copies, with valid tags - a labelled
    answer, or None when no two rows cite identical words in one column."""
    read = rc.transcript(case)
    cells = rc.cells_of(case)
    for (one, two) in itertools.combinations(range(len(cells)), 2):
        a, b = cells[one], cells[two]
        if a[0] == b[0] and a[2] == b[2] and a[1] != b[1] and a[4][2] and b[4][2] and \
                rc.copies(read, a[4][0], a[4][1]) == rc.copies(read, b[4][0], b[4][1]) and \
                rc.true_run(read, a[4]) != rc.true_run(read, b[4]):
            raw = raw_answer(case, template, 'labelled')
            sources = cell_sources(raw)
            sources[one][4]['tags'], sources[two][4]['tags'] = (list(sources[two][4]['tags']),
                                                                list(sources[one][4]['tags']))
            return raw, (one, two)
    return None


# --- scoring --------------------------------------------------------------------------------------------------------

def evaluation_cells(evaluation):
    """{(table key, row number in the writer's order, column): sentence} for the rows the note still has."""
    out = {}
    for key in evaluation.template.section_keys:
        if evaluation.template.section[key]['shape'] != 'table':
            continue
        original = evaluation.original_items.get(key, [])
        for item in evaluation.sections[key]:
            if item.row and item.id in original:
                for sentence in item.sentences:
                    out[(key, original.index(item.id) + 1, sentence.column)] = sentence
    return out


def score(case, evaluation) -> dict:
    """{(table key, row, column, source index): outcome} of every cell source: OWN (prints one of its own runs, as the
    truth convention reads a stutter), NOT_PINNED (prints nothing, an N2 item open on its cell), OTHER (prints another
    copy; 'OTHER_SILENT' when no N2, used-twice or used-entry item names its words), NO_TRUTH (a writer's error: not
    scored), EMPTY_SILENT (prints nothing and no item asks)."""
    read = evaluation.transcript
    owns = rc.own_runs(case, read)
    by_cell = evaluation_cells(evaluation)
    items = evaluation.open
    n2 = {item['sentence'] for item in items if item['kind'] == 'not_found'}
    twice = {position for item in items if item['kind'] == 'used_twice' for position in range(item['start'], item['end'])}
    used = {position for entry in evaluation.entries if entry.used and entry.decision is None for position in entry.used}
    out = {}
    for key, number, column, index, source in rc.cells_of(case):
        sentence = by_cell.get((key, number, column))
        spot = (key, number, column, index)
        if not source[2]:
            out[spot] = 'NO_TRUTH'
            continue
        if sentence is None or sentence.kind != 'dictated':
            out[spot] = 'GONE'
            continue
        run = sentence.sources[index] if index < len(sentence.sources) else None
        if run is None:
            out[spot] = 'NOT_PINNED' if sentence.id in n2 else 'EMPTY_SILENT'
        elif tuple(run) in [tuple(each) for each in owns.get(spot, [])]:
            out[spot] = 'OWN'
        elif sentence.id in n2 or twice.intersection(run) or used.intersection(run):
            out[spot] = 'OTHER'
        else:
            out[spot] = 'OTHER_SILENT'
    return out


def as_json(raw) -> str:
    return json.dumps(raw)
