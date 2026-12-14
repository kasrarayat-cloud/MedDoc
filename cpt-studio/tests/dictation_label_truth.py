"""TRUE LABELS for the labelling read's property (lane B's B6b, stage 5: the lead's D828 (7)), ported from brief 9's
check's prototype (fable9-check/proto/cpt-studio/tests/f9p_truth.py, read-only; copied here with its generators kept
and its prototype Draft replaced by the product's own checks through tests.dictation_label_support.LabelledSession).
Not a test module. Every dictated word labelled as the generator knows it - each dictated row's words its own segment
(numbered in spoken order; a go-back or a late correction reusing its row's number, as the prototype's truth does), a
leg's spoken opener ('right leg.' / 'left leg.', BP-7) 'opener', every other word (remarks, a sentence's dropped tail,
the study and impression sentences) 'neither'; a filler said inside a row is that row's. Made-up words only; no provider
call. Built on the committed generators: tests/test_dictation_tables_seeded.py (worksheets with legs, openers and
fillers; the seeded errors), tests/dictation_seeded_merges.py (the seeded merges, the clean tables),
tests/test_dictation_tables_stretch.py (the named cases, hand-labelled here), round 5's R5-ROWS-1..4 inputs, brief 8's
shapes and brief 6's remark shapes (built here). A case is a dict: name, family, kind, mode, texts, raw (the writer's
answer, vein.duplex@3), true_all {position: label} for EVERY word, quotes, meta. ranges_for(case) - the true labels as
the read answers them (every word, echoed); session(case, labels) - the case through the product's checks.
"""
from __future__ import annotations

import copy
import random
import re

from tests import dictation_seeded_merges as merges
from tests import dictation_table_support as tables
from dictation import library
from tests import dictation_label_support as label_support
from tests import test_dictation_tables_seeded as seeded
from tests.test_dictation_tables_repair2 import duplex_answer

cell, src, sentence = tables.cell, tables.source, tables.sentence
STUDY, IMPRESSION = seeded.STUDY, seeded.IMPRESSION
OPENER = re.compile(r'^((?:right|left) leg\.) (.*)$')
REMARK6 = 'the patient was standing.'                    # brief 6's remark (printed in Technique, or placed nowhere)
REMARK8 = 'There is a Baker cyst in the popliteal fossa.'  # brief 8's finding said inside a row's part
SEG = 'segment-{}'


# --- assembling a labeled dictation ---------------------------------------------------------------------------------------

def assemble(groups):
    """groups: [[(words, label), ...] one transcript segment each] -> (texts, true_all {position: label})."""
    texts, true_all, at = [], {}, 0
    for pieces in groups:
        tokens = []
        for words, label in pieces:
            for token in words.split():
                true_all[at] = label
                at += 1
                tokens.append(token)
        texts.append(' '.join(tokens))
    return tuple(texts), true_all


def ranges_of(classes):
    """{position: label} -> label ranges {first, last, label} (consecutive positions of one label joined)."""
    out = []
    for position in sorted(classes):
        label = classes[position]
        if out and out[-1]['label'] == label and out[-1]['last'] == position - 1:
            out[-1]['last'] = position
        else:
            out.append({'first': position, 'last': position, 'label': label})
    return out


def ranges_for(case):
    """The case's true labels over EVERY word (the read is note-blind and labels the whole dictation, D828 (1)) as the
    read answers them: ranges echoing their first and last words."""
    words = [token for text in case['texts'] for token in text.split()]
    return [dict(each, first_word=words[each['first']], last_word=words[each['last']])
            for each in ranges_of(case['true_all'])]


def template():
    library._loaded.clear()
    return library.load('vein.duplex', 3)


def session(case, labels='true', *, kind='unreadable'):
    """``case`` through the product's checks: its writer's answer stored under vein.duplex@3, written from its texts,
    given ``labels`` - 'true' (its true ranges), a list of ranges (a corruption), None (no valid read)."""
    return label_support.LabelledSession(copy.deepcopy(case['raw']), list(case['texts']), template=template(),
                                         labels=ranges_for(case) if isinstance(labels, str) and labels == 'true'
                                         else labels, kind=kind)


# --- worksheets as labeled pieces -----------------------------------------------------------------------------------------

def row_pieces(row, k, mid=None):
    """A worksheet row's words as pieces: its opener (a leg's first row) 'opener', the rest segment-k; ``mid`` (words)
    said after its name, before its values, 'neither'."""
    words = row['words']
    out = []
    match = OPENER.match(words)
    if match:
        out.append((match.group(1), 'opener'))
        words = match.group(2)
    if mid is None:
        return out + [(words, SEG.format(k))]
    name = row['cells'][0][1]
    match = OPENER.match(name)
    name = match.group(2) if match else name
    assert words.startswith(name), (words, name)
    rest = words[len(name):].strip()
    return out + [(name, SEG.format(k)), (mid, 'neither')] + ([(rest, SEG.format(k))] if rest else [])


def worksheet_groups(rows, label_of, inserts=None, mid=None, tail=None):
    """The transcript of a worksheet as segments.segments() lays it out (S1 the study, the rows' segments, the
    impression), with ``inserts`` {row index: [(words, label)] said right after that row}, ``mid`` {row index: words
    said after its name} and ``tail`` [(words, label)] - extra segments before the impression."""
    inserts, mid = inserts or {}, mid or {}
    order = sorted(set(label_of.values()), key=lambda label: int(label[1:]))
    groups = [[(STUDY, 'neither')]]
    for label in order:
        pieces = []
        for at in sorted(a for a in label_of if label_of[a] == label):
            pieces += row_pieces(rows[at], at + 1, mid.get(at))
            pieces += inserts.get(at, [])
        groups.append(pieces)
    groups += tail or []
    groups.append([(IMPRESSION, 'neither')])
    return groups


def fillers(rows, label_of):
    return [{'segment': label_of[at], 'words': 'uh,', 'why': 'filler', 'kept_as': []}
            for at, row in enumerate(rows) for _ in range(row['fillers'])]


def writer_answer(texts, table_rows, label_of, rows, *, extra=None, set_aside=(), perforators=()):
    """The writer's answer (tests/test_dictation_tables_seeded.answer, widened): the study and impression sentences,
    ``extra`` {section: [[sentence, ...] an item, ...]}, each filler set aside, ``set_aside`` more entries."""
    sections = {'study': [[sentence('S1', STUDY)]], 'impression': [[sentence(f'S{len(texts)}', IMPRESSION)]]}
    for key, items in (extra or {}).items():
        sections.setdefault(key, []).extend(items)
    return duplex_answer(texts, sections, table_rows, perforators,
                         set_aside=fillers(rows, label_of) + list(set_aside))


def worksheet_case(name, family, kind, rows, label_of, mode, table_rows, *, inserts=None, mid=None, tail=None,
                   extra=None, set_aside=(), perforators=(), meta=None, quotes=None):
    texts, true_all = assemble(worksheet_groups(rows, label_of, inserts, mid, tail))
    raw = writer_answer(texts, table_rows, label_of, rows, extra=extra, set_aside=set_aside, perforators=perforators)
    return {'name': name, 'family': family, 'kind': kind, 'mode': mode, 'texts': texts, 'raw': raw,
            'true_all': true_all, 'quotes': quotes if quotes is not None else merges.true_starts(rows),
            'meta': dict(meta or {}, rows=rows, label_of=label_of)}


def _check_layout(rows, label_of, texts):
    made, _ = assemble(worksheet_groups(rows, label_of))
    assert made == tuple(texts), (made, texts)


# --- the committed families ---------------------------------------------------------------------------------------------

def clean_cases(trials, seed):
    """Clean worksheets (merges.clean's stream): the writer correct."""
    out = []
    for case in merges.clean(trials, seed):
        _check_layout(case['rows'], case['label_of'], case['texts'])
        out.append(worksheet_case(f"clean#{case['number']}", 'clean', 'clean', case['rows'], case['label_of'],
                                  case['mode'], seeded.answer_rows(case['rows'], case['label_of']),
                                  meta={'number': case['number']}))
    return out


def committed_merge_cases(trials, seed):
    """The committed seeded merges (merges.cases): every adjacent pair keeping the FIRST row's name (its own values,
    the second's, each column mix), the first / last row dropped, three merged, and the variants."""
    out = []
    for case in merges.cases(trials, seed):
        _check_layout(case['rows'], case['label_of'], case['texts'])
        made = worksheet_case(f"merge#{case['number']}:{case['kind']}", 'merge', case['kind'], case['rows'],
                              case['label_of'], case['mode'], [], meta={'number': case['number'],
                                                                        'keeper': case['keeper'],
                                                                        'dropped': case['dropped']})
        made['raw'] = case['answer']
        made['meta']['dropped_segments'] = [at + 1 for at in case['dropped']]
        out.append(made)
    return out


def merge_cases(trials, seed, *, names=('first', 'second'), values=('own', 'other', 'mix diameter', 'mix reflux'),
                remark=None, pairs='all'):
    """THE MERGE MATRIX (brief 9's bar): for each worksheet and each adjacent pair (k, k+1) of its rows, one printed row
    keeping the FIRST row's name or the SECOND's, given the name-giver's own values, the other row's, or a mix by
    column; position top / middle / bottom (and whether it crosses the legs); ``remark`` None, 'printed' (said between
    the two rows, printed in Technique) or 'unprinted' (said there, placed nowhere) - ACROSS A REMARK. ``pairs``: 'all'
    or 'one' (one random pair a worksheet)."""
    rng = random.Random(seed)
    out = []
    for number in range(trials):
        rows = seeded.worksheet(rng)
        texts0, label_of, mode = seeded.segments(rows, rng)
        good = seeded.answer_rows(rows, label_of)
        chosen = range(len(rows) - 1) if pairs == 'all' else [rng.randrange(len(rows) - 1)]
        for k in chosen:
            inserts, extra = {}, None
            if remark is not None:
                inserts = {k: [(REMARK6, 'neither')]}
                if remark == 'printed':
                    extra = {'technique': [[sentence(label_of[k], REMARK6)]]}
            where = 'top' if k == 0 else 'bottom' if k + 1 == len(rows) - 1 else 'middle'
            legs = 'across legs' if rows[k]['leg'] != rows[k + 1]['leg'] else 'one leg'
            for name in names:
                keep, gone = (k, k + 1) if name == 'first' else (k + 1, k)
                for value in values:
                    if value == 'own':
                        take = {}
                    elif value == 'other':
                        take = {c: gone for c in merges.VALUE_COLUMNS}
                    else:
                        take = {value.split()[1]: gone}
                    table_rows = merges.merged(good, keep, {gone}, take)
                    kind = f'{name} name, {value} values'
                    out.append(worksheet_case(
                        f'mm#{number}:{k}:{kind}:{where}', 'merge matrix', kind, rows, label_of, mode, table_rows,
                        inserts=inserts, extra=extra,
                        meta={'number': number, 'pair': k, 'name': name, 'values': value, 'where': where, 'legs': legs,
                              'remark': remark or 'none', 'keeper_row': keep, 'dropped_row': gone,
                              'dropped_segments': [gone + 1], 'keeper_segment': keep + 1}))
    return out


def error_cases(trials, seed):
    """The committed seeded errors (seeded.seeded): clean, swaps (1, 2, far), shifts, copies, the trailing 'no',
    reorders (1, 2, far) - each with the generator's affected and allowed rows (places in the writer's table)."""
    out = []
    for number, mode, kind, texts, made, affected, allowed, rows, label_of in seeded.seeded(trials, seed):
        _check_layout(rows, label_of, texts)
        out.append(worksheet_case(f'err#{number}:{kind}', 'error', kind, rows, label_of, mode, made,
                                  meta={'number': number, 'affected': sorted(affected), 'allowed': sorted(allowed)}))
    return out


# --- brief 6's remark shapes, brief 8's shapes ----------------------------------------------------------------------------

def remark_cases(trials, seed):
    """Brief 6's remark shapes on worksheets, clean and merged: a remark BETWEEN rows (printed in Technique / placed
    nowhere), ENDING the table (after the last row; printed / nowhere), a SENTENCE after the last row (printed in Other
    findings), the LAST TWO ROWS merged across a remark, a SECOND TABLE (a perforator row said after the superficial
    rows), a LATE CORRECTION (after the last row, a return to an earlier row's segment, the writer printing its value
    in that row), a remark said MID-ROW (after the name, before the values; printed / nowhere). Merged: the pair at
    the remark printed as ONE row keeping the first name (the second's values) and keeping the second name (its own)."""
    rng = random.Random(seed)
    out = []
    for number in range(trials):
        rows = seeded.worksheet(rng)
        texts0, label_of, mode = seeded.segments(rows, rng)
        good = seeded.answer_rows(rows, label_of)
        n = len(rows)
        k = rng.randrange(n - 1)
        last = n - 1

        def add(shape, table_rows, merged_kind, **kw):
            out.append(worksheet_case(f'rm#{number}:{shape}:{merged_kind}', 'remark', f'{shape} / {merged_kind}', rows,
                                      label_of, mode, table_rows, meta={'number': number, 'shape': shape,
                                                                        'merged': merged_kind, **kw.pop('meta', {})},
                                      **kw))

        def merged_variants(at):
            return [('clean', good, {}), ('first name merge', merges.merged(good, at, {at + 1},
                                                                          {c: at + 1 for c in merges.VALUE_COLUMNS}),
                                          {'dropped_segments': [at + 2]}),
                    ('second name merge', merges.merged(good, at + 1, {at}, {}), {'dropped_segments': [at + 1]})]
        for printed in ('printed', 'unprinted'):
            extra = {'technique': [[sentence(label_of[k], REMARK6)]]} if printed == 'printed' else None
            for merged_kind, table_rows, meta in merged_variants(k):
                add(f'between rows ({printed})', table_rows, merged_kind, inserts={k: [(REMARK6, 'neither')]},
                    extra=extra, meta=meta)
            extra = {'technique': [[sentence(label_of[last], REMARK6)]]} if printed == 'printed' else None
            add(f'ending the table ({printed})', good, 'clean', inserts={last: [(REMARK6, 'neither')]}, extra=extra)
            add(f'last two merged across a remark ({printed})',
                merges.merged(good, last - 1, {last}, {c: last for c in merges.VALUE_COLUMNS}), 'first name merge',
                inserts={last - 1: [(REMARK6, 'neither')]},
                extra={'technique': [[sentence(label_of[last - 1], REMARK6)]]} if printed == 'printed' else None,
                meta={'dropped_segments': [last + 1]})
            valued = [at for at, row in enumerate(rows) if len(row['cells']) > 1]
            at = rng.choice(valued)
            extra = {'technique': [[sentence(label_of[at], REMARK6)]]} if printed == 'printed' else None
            add(f'mid-row remark ({printed})', good, 'clean', mid={at: REMARK6}, extra=extra,
                meta={'mid_row': at})
        sentence_words = 'The small saphenous vein is not seen in the popliteal fossa.'
        add('a sentence after the last row', good, 'clean', inserts={last: [(sentence_words, 'neither')]},
            extra={'other': [[sentence(label_of[last], sentence_words)]]})
        perf = 'perforator at the mid calf three millimeters reflux yes.'
        perf_row = [cell('perforator', f'S{len(set(label_of.values())) + 2}', 'perforator at the mid calf'),
                    cell('diameter', f'S{len(set(label_of.values())) + 2}', 'three millimeters'),
                    cell('reflux', f'S{len(set(label_of.values())) + 2}', 'reflux yes.')]
        add('a second table', good, 'clean', tail=[[(perf, SEG.format(n + 1))]], perforators=[perf_row])
        with_diameter = [at for at, row in enumerate(rows) if any(c == 'diameter' for c, _ in row['cells'][1:])]
        if with_diameter:
            at = rng.choice(with_diameter)
            said = next(w for c, w in rows[at]['cells'] if c == 'diameter')
            other = next(d for d in seeded.DIAMETERS if d not in said)
            name = rows[at]['cells'][0][1]
            match = OPENER.match(name)
            name = match.group(2) if match else name
            correction = f'correction, the {name} is {other}.'
            corrected = copy.deepcopy(good)
            corrected[at] = [c for c in corrected[at] if c['column'] != 'diameter'] + [
                cell('diameter', label_of[last], other)]
            add('a late correction', corrected, 'clean', inserts={last: [(correction, SEG.format(at + 1))]},
                meta={'corrected_row': at})
    return out


def brief8_cases(trials, seed):
    """Brief 8's shapes: the Baker cyst finding placed nowhere AFTER a row's values and MID-ROW (after its name); the
    deep sentence's dropped TAIL before the table (printed '... with no reflux,'), alone and with the table's first row
    dropped, and with no period before a first row said in the same segment (G1); and the LEG OPENER row (the left
    leg's first row) - the case a breaker deletes (meta['opener_row'])."""
    rng = random.Random(seed)
    out = []
    deep = 'The common femoral and femoral veins are compressible with no reflux,'
    tail = 'um, and the popliteal vein is occluded.'
    for number in range(trials):
        rows = seeded.worksheet(rng)
        texts0, label_of, mode = seeded.segments(rows, rng)
        good = seeded.answer_rows(rows, label_of)
        target = rng.randrange(len(rows))
        out.append(worksheet_case(f'b8#{number}:baker after', 'brief8', 'Baker cyst after the values', rows, label_of,
                                  mode, good, inserts={target: [(REMARK8, 'neither')]},
                                  meta={'number': number, 'target': target}))
        out.append(worksheet_case(f'b8#{number}:baker mid', 'brief8', 'Baker cyst mid-row', rows, label_of, mode, good,
                                  mid={target: REMARK8}, meta={'number': number, 'target': target}))
        # the deep sentence's dropped tail, its own segment before the rows (S2), the rows after; label_of shifted
        shifted = {at: f'S{int(label[1:]) + 1}' for at, label in label_of.items()}
        groups = worksheet_groups(rows, shifted)
        groups.insert(1, [(deep, 'neither'), (tail, 'neither')])
        texts, true_all = assemble(groups)
        good_shifted = seeded.answer_rows(rows, shifted)
        for kind, table_rows, dropped in (('dropped tail', good_shifted, []),
                                          ('dropped tail and first row dropped', good_shifted[1:], [1])):
            raw = writer_answer(texts, table_rows, shifted, rows, extra={'deep': [[sentence('S2', deep)]]})
            out.append({'name': f'b8#{number}:{kind}', 'family': 'brief8', 'kind': kind, 'mode': mode, 'texts': texts,
                        'raw': raw, 'true_all': true_all, 'quotes': merges.true_starts(rows),
                        'meta': {'number': number, 'rows': rows, 'label_of': shifted, 'dropped_segments': dropped,
                                 'tail': tail}})
        # G1: no period - the first row said in the deep sentence's segment, the writer printing rows 2..
        first_label = label_of[0]
        g1 = worksheet_groups(rows, label_of)
        g1[1] = [(deep, 'neither')] + g1[1]
        texts, true_all = assemble(g1)
        raw = writer_answer(texts, good[1:], label_of, rows, extra={'deep': [[sentence(first_label, deep)]]})
        out.append({'name': f'b8#{number}:G1 no period, first row dropped', 'family': 'brief8',
                    'kind': 'G1 no period, first row dropped', 'mode': mode, 'texts': texts, 'raw': raw,
                    'true_all': true_all, 'quotes': merges.true_starts(rows),
                    'meta': {'number': number, 'rows': rows, 'label_of': label_of, 'dropped_segments': [1]}})
        left_first = next(at for at, row in enumerate(rows) if row['leg'] == 'left')
        out.append(worksheet_case(f'b8#{number}:leg opener', 'brief8', 'leg opener row', rows, label_of, mode, good,
                                  meta={'number': number, 'opener_row': left_first}))
    return out


# --- hand-labeled cases ---------------------------------------------------------------------------------------------------

def _seg(k):
    return SEG.format(k)


def hand_case(name, family, groups, table_rows, *, perforators=(), sections=None, set_aside=(), quotes=None,
              meta=None):
    """A hand case: ``groups`` the labeled transcript segments (S1..), ``table_rows`` [[(column, segment label, words)]],
    ``sections`` {section: [[(segment label, words)]]}."""
    texts, true_all = assemble(groups)
    superficial = [[cell(column, label, words) for column, label, words in row] for row in table_rows]
    perfs = [[cell(column, label, words) for column, label, words in row] for row in perforators]
    made = {key: [[sentence(label, words) for label, words in item] for item in items]
            for key, items in (sections or {}).items()}
    raw = duplex_answer(texts, made, superficial, perfs, set_aside=list(set_aside))
    return {'name': name, 'family': family, 'kind': name, 'mode': 'hand', 'texts': texts, 'raw': raw,
            'true_all': true_all, 'quotes': quotes or [], 'meta': dict(meta or {})}


R5_STUDY, R5_IMPRESSION = 'Venous duplex of both legs for reflux.', 'Reflux as described in the tables.'


def r5_cases():
    """Round 5's R5-ROWS-1..4 inputs (ROUND5-RESULT.json), rebuilt by hand, each with its escalation where it has one."""
    out = []
    # R5-ROWS-1: both legs' 'small saphenous vein at the junction' twins listed after their calf rows
    right = [('great saphenous vein at the junction', 'four millimeters', 'reflux yes.'),
             ('small saphenous vein at the junction', None, 'reflux no.'),
             ('small saphenous vein in the calf', 'three millimeters', 'reflux no.'),
             ('anterior accessory vein', 'five millimeters', 'reflux no.')]
    s2 = [('right leg.', 'opener'), ('great saphenous vein at the junction four millimeters reflux yes.', _seg(1)),
          ('small saphenous vein at the junction uh, reflux no.', _seg(2)),
          ('small saphenous vein in the calf three millimeters reflux no.', _seg(3)),
          ('anterior accessory vein five millimeters reflux no.', _seg(4)), ('left leg.', 'opener'),
          ('great saphenous vein at the junction five millimeters reflux yes.', _seg(5)),
          ('small saphenous vein at the junction reflux no six millimeters.', _seg(6)),
          ('small saphenous vein in the calf four millimeters reflux yes.', _seg(7)),
          ('anterior accessory vein three millimeters reflux yes.', _seg(8))]
    groups = [[(R5_STUDY, 'neither')], s2, [(R5_IMPRESSION, 'neither')]]

    def row(vein, diameter, reflux, opener=''):
        made = [('vein', 'S2', (opener + ' ' + vein).strip())]
        if diameter:
            made.append(('diameter', 'S2', diameter))
        if reflux:
            made.append(('reflux', 'S2', reflux))
        return made
    table = [row(*right[0], opener='right leg.'), row(*right[2]), row(*right[1]), row(*right[3]),
             row('great saphenous vein at the junction', 'five millimeters', 'reflux yes.', opener='left leg.'),
             row('small saphenous vein in the calf', 'four millimeters', 'reflux yes.'),
             row('small saphenous vein at the junction', 'six millimeters', 'reflux no'),
             row('anterior accessory vein', 'three millimeters', 'reflux yes.')]
    aside = [{'segment': 'S2', 'words': 'uh,', 'why': 'filler', 'kept_as': []}]
    quotes = ['right leg. great saphenous vein at the junction', 'small saphenous vein at the junction',
              'small saphenous vein in the calf', 'anterior accessory vein', 'left leg. great saphenous vein at the junction',
              'small saphenous vein at the junction', 'small saphenous vein in the calf', 'anterior accessory vein']
    out.append(hand_case('R5-ROWS-1 both twins unplaced', 'r5', groups, table, sections={
        'study': [[('S1', R5_STUDY)]], 'impression': [[('S3', R5_IMPRESSION)]]}, set_aside=aside, quotes=quotes,
        meta={'note': 'rows 3 and 7 (the SSV junction twins) are listed after their calf rows in both legs'}))
    escalated = copy.deepcopy(table)
    escalated[6] = row('small saphenous vein at the junction', 'six millimeters', None)
    out.append(hand_case('R5-ROWS-1 escalated (left SSVj reflux left out)', 'r5', groups, escalated, sections={
        'study': [[('S1', R5_STUDY)]], 'impression': [[('S3', R5_IMPRESSION)]]}, set_aside=aside, quotes=quotes,
        meta={'note': "the left SSV junction's 'reflux no' (left leg) is left out by the writer",
              'watch_words': 'reflux no six millimeters'}))
    # R5-ROWS-1, the builder's generator: seed 805 worksheet 4 (mode one), each leg's knee and calf rows swapped in BOTH
    # legs; escalation: the left knee's Diameter left out
    found = next((rows, label_of) for number, _m, kind, _t, _made, _a, _al, rows, label_of in seeded.seeded(5, 805)
                 if number == 4 and kind == 'clean')
    rows, label_of = found
    good = seeded.answer_rows(rows, label_of)
    order = list(range(len(rows)))
    for leg in ('right', 'left'):
        mine = [at for at, row in enumerate(rows) if row['leg'] == leg]
        if len(mine) > 3:
            a, b = mine[2], mine[3]
            order[a], order[b] = order[b], order[a]
    swapped = [copy.deepcopy(good[at]) for at in order]
    texts, true_all = assemble(worksheet_groups(rows, label_of))
    base = {'family': 'r5', 'mode': 'one', 'texts': texts, 'true_all': true_all, 'quotes': merges.true_starts(rows),
            'meta': {'rows': rows, 'label_of': label_of, 'order': order}}
    out.append(dict(base, name='R5-ROWS-1 builder generator (805 #4, knee and calf swapped in both legs)',
                    kind='R5-ROWS-1 generator', raw=writer_answer(texts, swapped, label_of, rows)))
    left_knee = next(at for at, row in enumerate(rows) if row['leg'] == 'left' and 'knee' in row['cells'][0][1])
    escalated = copy.deepcopy(swapped)
    place = order.index(left_knee)
    escalated[place] = [c for c in escalated[place] if c['column'] != 'diameter']
    out.append(dict(base, name="R5-ROWS-1 builder generator escalated (the left knee's diameter left out)",
                    kind='R5-ROWS-1 generator escalated', raw=writer_answer(texts, escalated, label_of, rows)))
    # R5-ROWS-1, the third shape: each leg its own segment, ONE reorder, the arch's remark naming the junction
    s2 = [('right leg.', 'opener'), ('great saphenous vein in the thigh five millimeters reflux no.', _seg(1))]
    s3 = [('left leg.', 'opener'), ('anterior accessory vein reflux no six millimeters.', _seg(2)),
          ('great saphenous vein at the knee four millimeters reflux no.', _seg(3)),
          ('great saphenous vein at the junction uh, reflux yes four millimeters.', _seg(4)),
          ('small saphenous vein at the junction reflux no six millimeters.', _seg(5)),
          ('vein of the posterior arch below the great saphenous vein at the junction, reflux yes four millimeters.',
           _seg(6))]
    groups = [[(R5_STUDY, 'neither')], s2, s3, [(R5_IMPRESSION, 'neither')]]
    arch = [('vein', 'S3', 'vein of the posterior arch'), ('diameter', 'S3', 'four millimeters.'),
            ('reflux', 'S3', 'reflux yes')]
    table = [[('vein', 'S2', 'right leg. great saphenous vein in the thigh'), ('diameter', 'S2', 'five millimeters'),
              ('reflux', 'S2', 'reflux no.')],
             [('vein', 'S3', 'left leg. anterior accessory vein'), ('diameter', 'S3', 'six millimeters.'),
              ('reflux', 'S3', 'reflux no')],
             [('vein', 'S3', 'small saphenous vein at the junction'), ('diameter', 'S3', 'six millimeters.'),
              ('reflux', 'S3', 'reflux no')],
             [('vein', 'S3', 'great saphenous vein at the junction'), ('diameter', 'S3', 'four millimeters.'),
              ('reflux', 'S3', 'reflux yes')],
             [('vein', 'S3', 'great saphenous vein at the knee'), ('diameter', 'S3', 'four millimeters'),
              ('reflux', 'S3', 'reflux no.')], arch]
    secs = {'study': [[('S1', R5_STUDY)]], 'impression': [[('S4', R5_IMPRESSION)]]}
    aside = [{'segment': 'S3', 'words': 'uh,', 'why': 'filler', 'kept_as': []}]
    quotes = ['right leg. great saphenous vein in the thigh', 'left leg. anterior accessory vein',
              'great saphenous vein at the knee', 'great saphenous vein at the junction',
              'small saphenous vein at the junction', 'vein of the posterior arch']
    out.append(hand_case('R5-ROWS-1 leg mode, the arch remark naming the junction', 'r5', groups, table, sections=secs,
                         set_aside=aside, quotes=quotes))
    escalated = copy.deepcopy(table)
    escalated[5] = [arch[0], arch[2]]
    out.append(hand_case("R5-ROWS-1 leg mode escalated (the arch's diameter left out)", 'r5', groups, escalated,
                         sections=secs, set_aside=aside, quotes=quotes, meta={'watch_words': 'four millimeters.'}))
    # R5-ROWS-2: the knee row listed after the SSV junction; the calf chained on a later remark naming it
    s2 = [('right leg.', 'opener'), ('great saphenous vein at the junction reflux yes five millimeters.', _seg(1)),
          ('great saphenous vein in the thigh reflux yes six millimeters.', _seg(2)),
          ('great saphenous vein at the knee three millimeters.', _seg(3)),
          ('great saphenous vein in the calf four millimeters reflux yes.', _seg(4)),
          ('small saphenous vein at the junction six millimeters reflux no near the great saphenous vein in the calf.',
           _seg(5))]
    groups = [[(R5_STUDY, 'neither')], s2, [(R5_IMPRESSION, 'neither')]]
    table = [row('great saphenous vein at the junction', 'five millimeters', 'reflux yes', opener='right leg.'),
             row('great saphenous vein in the thigh', 'six millimeters.', 'reflux yes'),
             row('small saphenous vein at the junction', 'six millimeters', 'reflux no'),
             row('great saphenous vein in the calf', 'four millimeters', 'reflux yes.'),
             row('great saphenous vein at the knee', 'three millimeters.', None)]
    quotes = ['right leg. great saphenous vein at the junction', 'great saphenous vein in the thigh',
              'great saphenous vein at the knee', 'great saphenous vein in the calf',
              'small saphenous vein at the junction']
    secs = {'study': [[('S1', R5_STUDY)]], 'impression': [[('S3', R5_IMPRESSION)]]}
    out.append(hand_case('R5-ROWS-2 knee unplaced, calf on a later remark', 'r5', groups, table, sections=secs,
                         quotes=quotes))
    escalated = copy.deepcopy(table)
    escalated[3] = row('great saphenous vein in the calf', 'four millimeters', None)
    escalated[4] = row('great saphenous vein at the knee', 'three millimeters.', 'reflux yes.')
    out.append(hand_case("R5-ROWS-2 escalated (the calf's reflux given to the knee)", 'r5', groups, escalated,
                         sections=secs, quotes=quotes, meta={'watch_words': 'reflux yes'}))
    # R5-ROWS-3: row 1's diameter moved to row 3; a comparison remark in row 4 says the same words
    segs = ['great saphenous vein at the junction four millimeters reflux yes.',
            'great saphenous vein in the thigh five millimeters reflux no.',
            'great saphenous vein at the knee reflux no.',
            'great saphenous vein in the calf three millimeters previously four millimeters reflux yes.']
    for layout in ('row', 'one'):
        if layout == 'row':
            groups = [[(R5_STUDY, 'neither')]] + [[(words, _seg(k))] for k, words in enumerate(segs, 1)] + \
                [[(R5_IMPRESSION, 'neither')]]
            labels = ['S2', 'S3', 'S4', 'S5']
            impression = 'S6'
        else:
            groups = [[(R5_STUDY, 'neither')], [(words, _seg(k)) for k, words in enumerate(segs, 1)],
                      [(R5_IMPRESSION, 'neither')]]
            labels = ['S2'] * 4
            impression = 'S3'
        table = [[('vein', labels[0], 'great saphenous vein at the junction'), ('reflux', labels[0], 'reflux yes.')],
                 [('vein', labels[1], 'great saphenous vein in the thigh'), ('diameter', labels[1], 'five millimeters'),
                  ('reflux', labels[1], 'reflux no.')],
                 [('vein', labels[2], 'great saphenous vein at the knee'), ('diameter', labels[0], 'four millimeters'),
                  ('reflux', labels[2], 'reflux no.')],
                 [('vein', labels[3], 'great saphenous vein in the calf'), ('diameter', labels[3], 'three millimeters'),
                  ('reflux', labels[3], 'reflux yes.')]]
        out.append(hand_case(f'R5-ROWS-3 shift past a comparison remark ({layout})', 'r5', groups, table, sections={
            'study': [[('S1', R5_STUDY)]], 'impression': [[(impression, R5_IMPRESSION)]]},
            quotes=['great saphenous vein at the junction', 'great saphenous vein in the thigh',
                    'great saphenous vein at the knee', 'great saphenous vein in the calf'],
            meta={'losing_row': 1, 'taking_row': 3, 'innocent_row': 4}))
    # R5-ROWS-4: row 3 copies row 2's 'reflux no.'; row 1's self-correction not set aside
    s2 = [('great saphenous vein at the junction six millimeters reflux no I mean reflux yes.', _seg(1)),
          ('great saphenous vein in the thigh five millimeters reflux no.', _seg(2)),
          ('great saphenous vein at the knee four millimeters reflux yes.', _seg(3))]
    groups = [[(R5_STUDY, 'neither')], s2, [(R5_IMPRESSION, 'neither')]]
    table = [[('vein', 'S2', 'great saphenous vein at the junction'), ('diameter', 'S2', 'six millimeters'),
              ('reflux', 'S2', 'reflux yes.')],
             [('vein', 'S2', 'great saphenous vein in the thigh'), ('diameter', 'S2', 'five millimeters'),
              ('reflux', 'S2', 'reflux no.')],
             [('vein', 'S2', 'great saphenous vein at the knee'), ('diameter', 'S2', 'four millimeters'),
              ('reflux', 'S2', 'reflux no.')]]
    out.append(hand_case('R5-ROWS-4 a copy, the self-correction not set aside', 'r5', groups, table, sections={
        'study': [[('S1', R5_STUDY)]], 'impression': [[('S3', R5_IMPRESSION)]]},
        quotes=['great saphenous vein at the junction', 'great saphenous vein in the thigh',
                'great saphenous vein at the knee'], meta={'copying_row': 3, 'innocent_row': 1}))
    return out


# --- the 29 named stretch cases, hand-labeled -----------------------------------------------------------------------------

def _named_pieces(transcript):
    """The true labels of a named case's one-segment dictation: split at each row's name as the ported cases say them
    (the case texts are fixed; this is the oracle for exactly those texts - asserted to cover them)."""
    starts = ['right leg. great saphenous vein junction', 'great saphenous vein thigh and knee', 'great saphenous vein thigh',
              'great saphenous vein knee', 'four millimeters great saphenous vein knee', 'small saphenous vein calf',
              'no reflux in the small saphenous vein calf', 'femoral vein', 'oh and the junction', 'left leg. great saphenous vein knee',
              'right leg. great saphenous vein knee', 'right great saphenous vein knee', 'left great saphenous vein knee',
              'right small saphenous vein calf', 'left small saphenous vein calf']
    words = transcript.split()
    cuts = []
    at = 0
    while at < len(words):
        found = None
        for start in sorted(starts, key=lambda s: -len(s.split())):
            size = len(start.split())
            if [w.strip('.,').lower() for w in words[at:at + size]] == [w.strip('.,').lower() for w in start.split()]:
                if at == 0 or words[at - 1].endswith('.') or start.startswith(('four', 'no reflux')) and \
                        words[at - 1].endswith('.'):
                    found = start
                    break
        if found is not None:
            cuts.append((at, found))
        at += 1
    pieces, k, seen = [], 0, {}
    for index, (begin, start) in enumerate(cuts):
        end = cuts[index + 1][0] if index + 1 < len(cuts) else len(words)
        chunk = words[begin:end]
        if start == 'oh and the junction':  # the go-back: a return to the junction's segment
            pieces.append((' '.join(chunk), _seg(seen['junction'])))
            continue
        if chunk[1:2] == ['leg.']:
            pieces.append((' '.join(chunk[:2]), 'opener'))
            chunk = chunk[2:]
        k += 1
        if 'junction' in start:
            seen['junction'] = k
        text = ' '.join(chunk)
        if 'the patient was standing' in text:  # case 16: the remark said mid-row, printed as a sentence
            name, rest = text.split(' the patient was standing ')
            pieces += [(name, _seg(k)), ('the patient was standing', 'neither'), (rest, _seg(k))]
            continue
        pieces.append((text, _seg(k)))
    assert ' '.join(w for p, _ in pieces for w in p.split()) == transcript, (pieces, transcript)
    return pieces


def named_cases():
    """The 29 named cases of tests/test_dictation_tables_stretch.py (their writer answers and acts), true-labeled."""
    from tests.test_dictation_tables_stretch import case_inputs
    out = []
    for name, raw, texts, acts, expected in case_inputs():
        (transcript,) = texts
        groups = [_named_pieces(transcript)]
        made_texts, true_all = assemble(groups)
        assert made_texts == tuple(texts)
        out.append({'name': f'named {name}', 'family': 'named', 'kind': name.split()[0], 'mode': 'one', 'texts': texts,
                    'raw': raw, 'true_all': true_all, 'quotes': [], 'meta': {'acts': acts, 'today_broken': expected}})
    return out


__all__ = ['assemble', 'ranges_for', 'session', 'clean_cases', 'committed_merge_cases', 'merge_cases', 'error_cases',
           'remark_cases', 'brief8_cases', 'r5_cases', 'named_cases', 'hand_case', 'worksheet_case']
