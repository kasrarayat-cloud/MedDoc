"""B6e's COPY BY SURFACE - ITS TESTS RETIRED, ITS INPUTS PINNED AS FIXED CASES (lane B's B6j: the lead's D885 (2),
after round 12 and the owner's Fable answer D884 - the coded copy rules deleted, not repaired).

This module held B6e's copy by surface (the lead's D843 (A), (B), after round 7's R7-WORDS-1, R7-VIEW-A1, R7-WORDS-2 and
R7-IDEN-1) and B6i's own stretch over it: which copy of words said more than once a table cell, or a table note's
sentence, printed. That rule is gone: while a table note's rows are checked by eye a source said once in the segment it
names prints that copy, one said more than once is NOT PINNED - it prints nothing, its N2 item says so, its place first
- and a labelled answer's valid tags pin their run (tests/test_dictation_tables_cited.py). What it holds now:
- TheRetiredTestsCasesTests: every spec its retired tests built an answer from, a fixed case of
  tests/dictation_coded_rule_cases.py ('surface/<n>', its truth stated per cell), pinned as every fixed case is;
- TheGeneratedNotesTests: the retired property's own generator (generated(), below; seeds 843, 1843 and 2843, 120 notes
  each), every cell's truth by construction, read untagged: its one copy or NOT PINNED, never another copy;
- the tests no copy rule decided, kept as they were: a source said once claims its copy whatever its surface; a note
  without a table claims as release 4.2, byte for byte; an act recorded under B6d's rule is not replayed.
Each retired test and its replacement: B6j's step 5 commit message and BUILD-LOG. Made-up words only; nothing is sent
anywhere."""
from __future__ import annotations

import copy
import json
import random
import unicodedata

from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

from dictation import library
from dictation import models as dm
from dictation.note import checks, schema, stage
from dictation.note import request as note_request
from tests import dictation_note_support as ns
from tests import dictation_support as ds
from tests import dictation_table_support as tables
from tests.test_dictation_sign_path import NOW, TableSignPathTests
from tests.test_dictation_tables_copies import X, raw_of, segments, sentence, src
from tests.test_dictation_tables_paid_replay import DOCUMENTS, SPECIALTY, TEMPLATE, segments_of
from tests import dictation_coded_rule_cases as coded
from tests import dictation_round_cases as rc

STUDY = {'study': [[sentence(src('S1'))]]}
MUST_ACT = ('used_twice', 'not_found', 'joined')
# D843 (A) (2), stated here on its own so the property's oracle is not the code it checks: the closed set of trailing
# sentence marks - full stop, comma, semicolon, colon, question mark, exclamation mark, ellipsis - and a word read as
# cited: NFC, case-folded, NFC, those marks taken off its end only
MARKS = '.,;:?!\u2026'


def read_as(word):
    return unicodedata.normalize('NFC', unicodedata.normalize('NFC', word).casefold()).rstrip(MARKS)


def spec(texts, tables_, sections=None, set_aside=()):
    return {'texts': tuple(texts), 'sections': STUDY if sections is None else sections, 'tables': tables_,
            'set_aside': list(set_aside)}


# R7-WORDS-1 (its own input): a grouped list - the diameters in one sentence, the reflux values in the next, each value
# said right after its vein's name there - every value cited without its trailing punctuation
GROUPED = ('Venous duplex of the right leg for reflux.',
           'Diameters, great saphenous vein at the junction 6 millimeters, proximal thigh 5 millimeters.',
           'Reflux, junction .5 seconds, proximal thigh 5 seconds.',
           'Deep veins normal.')
GROUPED_SECTIONS = {'study': [[sentence(src('S1'))]], 'deep': [[sentence(src('S4'))]]}
GROUPED_ROWS = {'superficial': [
    [X('vein', ('S2', 'great saphenous vein at the junction')), X('diameter', ('S2', '6 millimeters')),
     X('reflux', ('S3', '.5 seconds', 1))],
    [X('vein', ('S2', 'proximal thigh')), X('diameter', ('S2', '5 millimeters')), X('reflux', ('S3', '5 seconds', 2))]]}
CASES = {
    'r7w1_grouped_bare': spec(GROUPED, GROUPED_ROWS, GROUPED_SECTIONS),
    # its second variant: the reflux sentence's names set aside as repetitions, as p05-realistic did
    'r7w1_grouped_names_set_aside': spec(GROUPED, GROUPED_ROWS, GROUPED_SECTIONS, set_aside=[
        {'segment': 'S3', 'words': 'junction', 'why': 'repetition',
         'kept_as': [src('S2', 'great saphenous vein at the junction')]},
        {'segment': 'S3', 'words': 'proximal thigh', 'why': 'repetition', 'kept_as': [src('S2', 'proximal thigh')]}]),
    # returns given at the end and merged into their rows
    'r7w1_returns_merged': spec(
        ('Venous duplex of the right leg for reflux.', 'Great saphenous vein at the junction 6 millimeters.',
         'Proximal thigh 5 millimeters.', 'Mid thigh 4.1 millimeters, reflux 2.0 seconds.',
         'Going back to the junction, reflux .5 seconds, and the proximal thigh, 5 seconds.'),
        {'superficial': [
            [X('vein', ('S2', 'Great saphenous vein at the junction')), X('diameter', ('S2', '6 millimeters')),
             X('reflux', ('S5', '.5 seconds', 1))],
            [X('vein', ('S3', 'Proximal thigh')), X('diameter', ('S3', '5 millimeters')),
             X('reflux', ('S5', '5 seconds', 2))],
            [X('vein', ('S4', 'Mid thigh')), X('diameter', ('S4', '4.1 millimeters')),
             X('reflux', ('S4', 'reflux 2.0 seconds'))]]}),
    # across legs
    'r7w1_legs': spec(
        ('Bilateral venous duplex for reflux.',
         'Right great saphenous vein at the junction 6 millimeters, left great saphenous vein at the junction 5 '
         'millimeters.',
         'Reflux, right junction .5 seconds, left junction 5 seconds.'),
        {'superficial': [
            [X('vein', ('S2', 'Right great saphenous vein at the junction')), X('diameter', ('S2', '6 millimeters')),
             X('reflux', ('S3', '.5 seconds', 1))],
            [X('vein', ('S2', 'left great saphenous vein at the junction')), X('diameter', ('S2', '5 millimeters')),
             X('reflux', ('S3', '5 seconds', 2))]]}),
    # across tables, 'respectively'
    'r7w1_tables_respectively': spec(
        ('Venous duplex of the left leg for reflux.',
         'The small saphenous vein measures 4 millimeters and the mid calf perforator 3 millimeters, with reflux of 5 '
         'seconds, and .5 seconds, respectively.',
         'Deep veins normal.'),
        {'superficial': [[X('vein', ('S2', 'small saphenous vein')), X('diameter', ('S2', '4 millimeters')),
                          X('reflux', ('S2', '5 seconds', 1))]],
         'perforators': [[X('perforator', ('S2', 'mid calf perforator')), X('diameter', ('S2', '3 millimeters')),
                          X('reflux', ('S2', '.5 seconds', 2))]]},
        {'study': [[sentence(src('S1'))]], 'deep': [[sentence(src('S3'))]]}),
    # R7-VIEW-A1 (its own inputs): values said before their row's name, cited bare (a33) - and with the identical
    # diameters said twice (a30)
    'r7va1_a33_value_before_name_bare': spec(
        ('Venous duplex of the right leg for reflux.',
         'Reflux of .5 seconds, at the junction; reflux of 5 seconds, at mid thigh.'),
        {'superficial': [[X('vein', ('S2', 'at the junction;')), X('reflux', ('S2', 'Reflux of .5 seconds', 1))],
                         [X('vein', ('S2', 'at mid thigh.')), X('reflux', ('S2', 'reflux of 5 seconds', 2))]]}),
    'r7va1_a30_value_before_name_bare': spec(
        ('Venous duplex of the right leg for reflux.',
         'Six millimeters, reflux of .5 seconds, at the junction. Six millimeters, reflux of 5 seconds, at mid thigh.'),
        {'superficial': [[X('vein', ('S2', 'at the junction.')), X('diameter', ('S2', 'Six millimeters', 1)),
                          X('reflux', ('S2', 'reflux of .5 seconds', 1))],
                         [X('vein', ('S2', 'at mid thigh.')), X('diameter', ('S2', 'Six millimeters', 2)),
                          X('reflux', ('S2', 'reflux of 5 seconds', 2))]]}),
    # its verifier's variants: the 5 said first; three rows; '5%' and '5'; a lower-cased first word, punctuation kept
    'r7va1_five_first': spec(
        ('Venous duplex of the right leg for reflux.',
         'Reflux of 5 seconds, at mid thigh; reflux of .5 seconds, at the junction.'),
        {'superficial': [[X('vein', ('S2', 'at the junction.')), X('reflux', ('S2', 'reflux of .5 seconds', 2))],
                         [X('vein', ('S2', 'at mid thigh;')), X('reflux', ('S2', 'Reflux of 5 seconds', 1))]]}),
    'r7va1_three_rows': spec(
        ('Venous duplex of the right leg for reflux.',
         'Reflux of .5 seconds, at the junction; reflux of 5 seconds, at mid thigh; reflux of 5 seconds, at the knee.'),
        {'superficial': [[X('vein', ('S2', 'at the junction;')), X('reflux', ('S2', 'Reflux of .5 seconds', 1))],
                         [X('vein', ('S2', 'at mid thigh;')), X('reflux', ('S2', 'reflux of 5 seconds', 2))],
                         [X('vein', ('S2', 'at the knee.')), X('reflux', ('S2', 'reflux of 5 seconds', 3))]]}),
    'r7va1_percent': spec(
        ('Venous duplex of the left leg for reflux.', 'Narrowing of 5%, at the junction; narrowing of 5, at mid thigh.'),
        {'superficial': [[X('vein', ('S2', 'at the junction;')), X('diameter', ('S2', 'Narrowing of 5%', 1))],
                         [X('vein', ('S2', 'at mid thigh.')), X('diameter', ('S2', 'narrowing of 5', 2))]]}),
    'r7va1_lower_case_punctuation_kept': spec(
        ('Venous duplex of the right leg for reflux.',
         'Reflux of .5 seconds, at the junction. Reflux of 5 seconds, at mid thigh.'),
        {'superficial': [[X('vein', ('S2', 'at the junction.')), X('reflux', ('S2', 'reflux of .5 seconds,', 1))],
                         [X('vein', ('S2', 'at mid thigh.')), X('reflux', ('S2', 'reflux of 5 seconds,', 2))]]}),
}

# R7-IDEN-1 (its own input, case I): an impression restating row 1's reflux at the end of the rows' segment, every
# citation exact; 'impression' set aside as a spoken command
IMPRESSION = ('Venous duplex of the left leg for reflux.', 'Deep veins normal.',
              'Great saphenous vein at the junction 6 millimeters reflux 2 seconds, mid thigh 5 millimeters reflux 1 '
              'second, impression reflux 2 seconds.')


def impression_case(row_reflux, impression_words, texts=IMPRESSION, two_rows=True):
    rows = [[X('vein', ('S3', 'Great saphenous vein at the junction')), X('diameter', ('S3', '6 millimeters')),
             X('reflux', ('S3', row_reflux, 1))]]
    if two_rows:
        rows.append([X('vein', ('S3', 'mid thigh')), X('diameter', ('S3', '5 millimeters')),
                     X('reflux', ('S3', 'reflux 1 second,'))])
    return spec(texts, {'superficial': rows},
                {'study': [[sentence(src('S1'))]], 'deep': [[sentence(src('S2'))]],
                 'impression': [[sentence(src('S3', impression_words))]]},
                set_aside=[{'segment': 'S3', 'words': 'impression', 'why': 'spoken_command', 'kept_as': []}])


CASES['r7i1_case_i'] = impression_case('reflux 2 seconds,', 'reflux 2 seconds.')
CASES['r7i1_case_i_bare'] = impression_case('reflux 2 seconds', 'reflux 2 seconds')
CASES['r7i1_variant_b_one_row'] = impression_case(
    'reflux 2 seconds,', 'reflux 2 seconds.', two_rows=False,
    texts=IMPRESSION[:2] + ('Great saphenous vein at the junction 6 millimeters reflux 2 seconds, impression reflux 2 '
                            'seconds.',))


class Surface(SimpleTestCase):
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
        return checks.evaluate(self.template, stored, segments(case['texts']), acts=list(acts), typed={},
                               name_to_print='', username='', other_templates=self.titles, practice_name='')

    def rows(self, evaluation, key):
        return [item for item in evaluation.sections[key] if item.row]

    def cell(self, evaluation, key, number, column):
        return next(sentence_ for sentence_ in self.rows(evaluation, key)[number - 1].sentences
                    if sentence_.column == column)

    def truth(self, evaluation, case, key, number, column):
        """The positions of the copies the case says this cell's words were said in (each source's nth copy)."""
        want = set()
        for each_column, sources in case['tables'][key][number - 1]:
            if each_column == column:
                for segment, words, nth in sources:
                    want.update(checks.occurrences(evaluation.transcript, src(segment, words))[nth - 1])
        return want

    def must_act(self, evaluation):
        return [(item['kind'], item.get('sentence') or tuple(item.get('sentences', ()))) for item in evaluation.open
                if item['kind'] in MUST_ACT]

    def each_cell_its_own(self, name):
        case = CASES[name]
        evaluation = self.evaluate(case)
        self.assertTrue(evaluation.readable, evaluation.reason)
        self.assertTrue(evaluation.by_eye)
        for key in case['tables']:
            for number, item in enumerate(self.rows(evaluation, key), 1):
                for cell in item.sentences:
                    self.assertEqual(set(cell.positions), self.truth(evaluation, case, key, number, cell.column),
                                     f'{name}: {key} row {number} {cell.column} prints '
                                     f'{evaluation.sentence_text(cell)!r}')
        return evaluation


class TheRulesTests(Surface):
    """D843 (A)'s five rules, each on its own input."""

    def test_a_source_said_once_claims_first_whatever_its_surface(self):
        """Lane B's B6l (the lead's D893 P1, D843: '.5' never equals '5'): a source is said once BY ITS SURFACE - a cited
        'reflux 5 seconds' where only 'reflux .5 seconds,' was said is said nowhere: the cell prints nothing and its N2
        item asks (Not found in your dictation), never the '.5' copy (word_key read the two alike, and the cell printed
        a value its writer did not quote: round 13's R13-WORDS-2 class)."""
        CASES['_once'] = spec(
            ('Venous duplex of the right leg for reflux.', 'Junction reflux .5 seconds, mid thigh no reflux.'),
            {'superficial': [[X('vein', ('S2', 'Junction')), X('reflux', ('S2', 'reflux 5 seconds'))],
                             [X('vein', ('S2', 'mid thigh')), X('reflux', ('S2', 'no reflux'))]]})
        self.addCleanup(CASES.pop, '_once')
        evaluation = self.evaluate(CASES['_once'])
        cell = self.cell(evaluation, 'superficial', 1, 'reflux')
        self.assertEqual(evaluation.sentence_text(cell), '')
        self.assertEqual([(item['kind'], item['sentence']) for item in evaluation.open if item['kind'] == 'not_found'],
                         [('not_found', cell.id)])

    def test_a_note_without_a_table_keeps_release_4_2s_claim_byte_for_byte(self):
        """Release 4.2's rule for a note without a table, unchanged: a sentence's source said twice takes its first free
        copy by key - here the '5', though it cites '.5' - and no surface is read."""
        texts = ['Colonoscopy to the cecum.', 'Polyp 5 millimeters, polyp .5 millimeters, removed.']
        raw = ns.answer({'procedure': [[ns.sentence(ns.src('S1'))]],
                         'findings': [[ns.sentence(ns.src('S2', 'polyp .5 millimeters'))],
                                      [ns.sentence(ns.src('S2', 'removed.'))]]})
        evaluation = ns.Session(raw, texts).evaluation()
        self.assertFalse(evaluation.by_eye)
        found = evaluation.sections['findings'][0].sentences[0]
        self.assertEqual(sorted(found.positions), [4, 5, 6])
        self.assertEqual(evaluation.sentence_text(found), 'Polyp 5 millimeters,.')
        self.assertNotIn('same_words', json.dumps(evaluation.review()))


class TheOldRuleIsNotReplayedTests(SimpleTestCase):
    """D843: what a cell claims changed, so TABLE_CLAIM changed - an act recorded under B6d's rule is not replayed under
    this one (D838 (C): the draft reads unreadable, 'replay', and the page offers Try again)."""

    def test_an_act_recorded_under_b6ds_rule_is_not_replayed(self):
        self.assertNotEqual(checks.TABLE_CLAIM, 'by-eye/copy-said-with-its-row/1')
        session = tables.TableSession()
        cell = next(sentence_ for item in session.evaluation().sections['superficial'] if item.row
                    for sentence_ in item.sentences)
        for claim, readable in (('by-eye/copy-said-with-its-row/1', False), (checks.TABLE_CLAIM, True)):
            with self.subTest(claim=claim):
                session.acts = [('edit', 1, {'op': 'delete', 'sentence': cell.id, 'claim': claim})]
                evaluation = session.evaluation()
                self.assertEqual((evaluation.readable, evaluation.reason), (readable, '' if readable else 'replay'))


# --- THE PROPERTY: generated notes in every punctuation style the paid writer uses ----------------------------------
VEINS = ('great saphenous vein at the junction', 'proximal thigh', 'mid thigh', 'distal thigh', 'knee', 'proximal calf',
         'small saphenous vein at the junction', 'mid calf', 'anterior accessory vein')
PERFORATORS = ('mid calf perforator', 'distal calf perforator', 'thigh perforator')
DIAMETERS = ('4', '5', '6', '4.5', '5.2', 'six', '.5', '0.5')
REFLUX = ('.5', '5', '0.5', '2', '1.5', '.8', '8', '5%')
ENDS = (',', '.', ';', ':', '')
STRUCTURES = ('normal', 'grouped', 'returns', 'legs', 'tables', 'respectively', 'before')
STYLES = ('kept', 'dropped', 'mixed', 'case')


def generated(rng):
    """One made-up vein dictation built FROM its rows in one of seven spoken structures - each vein, its diameter, its
    reflux; the diameters then the reflux values; values forgotten and given at the end; both legs alike; two tables;
    'respectively'; values said before the name - perhaps an impression restating a row's reflux, in the rows' segment
    or its own, the rows perhaps listed by name - and a careful writer's answer citing each cell's own words in one of
    the paid writer's styles: punctuation kept, dropped, either, or a first word's case changed. Returns (structure,
    style, texts, raw, truth, cited, listed): truth[tag] = (segment index, first word, words) of the words said for
    tag (row index, column) or ('impression', 'reflux'); cited[tag] = (segment label, cited words); listed[table] = the
    row indexes in the writer's order."""
    structure, style = rng.choice(STRUCTURES), rng.choice(STYLES)
    names = rng.sample(VEINS, rng.randint(2, 4))
    value = rng.choice(REFLUX)
    same = rng.random() < 0.5  # identical reflux values in neighbouring rows
    rows = [{'table': 'superficial', 'name': name, 'diameter': rng.choice(DIAMETERS),
             'reflux': value if same else rng.choice(REFLUX)} for name in names]
    if structure in ('tables', 'respectively'):
        rows[-1].update(table='perforators', name=rng.choice(PERFORATORS))
    if structure == 'legs':
        rows += [dict(row) for row in rows]  # the left leg: the same veins and values as the right
    spoken = []  # the segments after the study's, each a list of (word, tag or None)

    def end(word):
        return word + rng.choice(ENDS)

    def head(tokens):
        return [(tokens[0][0][0].upper() + tokens[0][0][1:], tokens[0][1])] + tokens[1:] if tokens else tokens

    def name(i):
        return [(word, (i, 'name')) for word in rows[i]['name'].split()]

    def diameter(i):
        return [(rows[i]['diameter'], (i, 'diameter')), (end('millimeters'), (i, 'diameter'))]

    def reflux(i, tag=None):
        tag = tag or (i, 'reflux')
        if rows[i]['reflux'] == '5%':
            return [('reflux', tag), (end('5%'), tag)]
        return [('reflux', tag), (rows[i]['reflux'], tag), (end('seconds'), tag)]

    every = range(len(rows))
    if structure in ('normal', 'tables', 'legs'):
        parts = [head(name(i) + diameter(i) + reflux(i)) for i in every]
        spoken += [sum(parts, [])] if rng.random() < 0.5 else parts
    elif structure == 'grouped':
        spoken.append([('Diameters,', None)] + sum((name(i) + diameter(i) for i in every), []))
        spoken.append([('Reflux,', None)] + sum(([(rows[i]['name'].split()[-1], None)] + reflux(i)[1:] for i in every),
                                               []))
    elif structure == 'returns':
        spoken += [head(name(i) + diameter(i)) for i in every]
        spoken.append([('Going', None), ('back', None), ('to', None)]
                      + sum(([('the', None), (rows[i]['name'].split()[-1], None)] + reflux(i)[1:] for i in every), []))
    elif structure == 'respectively':
        spoken.append(sum(([('the', None)] + name(i) + diameter(i) for i in every), []) + [('with', None)]
                      + sum((reflux(i) for i in every), []) + [('respectively.', None)])
    else:  # before: each row's values said before its name
        tokens = []
        for i in every:
            part = reflux(i) + diameter(i) + [('at', None)] + name(i)
            tokens += part[:-1] + [(end(part[-1][0]), part[-1][1])]
        spoken.append(head(tokens))
    restated = rng.randrange(len(rows)) if rng.random() < 0.5 else None
    if restated is not None:  # an impression restating a row's reflux: in the rows' last segment, or a segment of its own
        words_ = [('Impression,', None)] + reflux(restated, ('impression', 'reflux'))
        spoken[-1:] = [spoken[-1] + words_] if rng.random() < 0.5 else [spoken[-1], words_]
    texts, truth = ['Venous duplex of the right leg for reflux.'], {}
    for tokens in spoken:
        for at, (word, tag) in enumerate(tokens):
            if tag is not None:
                truth.setdefault(tag, [len(texts), at, 0])[2] += 1
        texts.append(' '.join(word for word, _ in tokens))
    cited = {}

    def cite(tag):
        segment, start, count = truth[tag]
        tokens = texts[segment].split()[start:start + count]
        if style == 'dropped' or (style == 'mixed' and rng.random() < 0.5):
            tokens[-1] = tokens[-1].rstrip(MARKS) or tokens[-1]
        if style == 'case' and tokens[0][0].isalpha() and rng.random() < 0.5:
            tokens[0] = tokens[0][0].swapcase() + tokens[0][1:]
        cited[tag] = (f'S{segment + 1}', ' '.join(tokens))
        return src(*cited[tag])

    listed = {key: [i for i in every if rows[i]['table'] == key] for key in ('superficial', 'perforators')}
    if rng.random() < 0.3:  # the writer lists the rows by vein name, not in the spoken order
        listed = {key: sorted(indexes, key=lambda i: rows[i]['name']) for key, indexes in listed.items()}
    by_table = {}
    for key, indexes in listed.items():
        first = 'vein' if key == 'superficial' else 'perforator'
        by_table[key] = {'rows': [{'cells': [{'column': column, 'text': 'writer text', 'sources': [cite((i, tag))]}
                                             for column, tag in ((first, 'name'), ('diameter', 'diameter'),
                                                                 ('reflux', 'reflux'))]} for i in indexes]}
    sections = [{'section': 'study', 'items': [{'sentences': [sentence(src('S1'))]}]}]
    if restated is not None:
        sections.append({'section': 'impression',
                         'items': [{'sentences': [sentence(cite(('impression', 'reflux')))]}]})
    raw = {'template_fit': {'fits': True, 'better_template': '', 'why': ''}, 'sections': sections,
           'facts': [{'fact': key, 'item': 0, 'status': 'not_dictated', 'sources': [], 'missing': 'Not said.'}
                     for key in ('legs', 'extent', 'reflux_position', 'reflux_times', 'diameters', 'clot_notified')],
           'set_aside': [], 'tables': by_table}
    return structure, style, texts, raw, truth, cited, listed


class TheRetiredTestsCasesTests(coded.FixedCasePins, SimpleTestCase):
    """The specs this module's retired tests built their answers from, each a fixed case of
    tests/dictation_coded_rule_cases.py named 'surface/<n>' (its origin the retired tests, its truth stated per cell),
    pinned as tests/test_dictation_tables_cited.py pins the rounds' cases (lane B's B6j: the lead's D885 (2))."""
    MODULE = 'surface'


# measured at step 5, the cells and impressions of the 360 generated notes untagged (scratch/b6j/part2): {'own': 2695,
# 'not_pinned': 1302, 'items': 1302}; since lane B's B6l (the lead's D893 P1) a source is said once BY ITS SURFACE, so 86
# cited copies the word keys counted twice ('.5' and '5', '5%' and '5', ...) are each said once and print their own copy
# (measured: scratch/b6l/logs/surface-dev9.log) - never another (each asserted above)
MEASURED_GENERATED = {'own': 2781, 'not_pinned': 1216, 'items': 1216}


class TheGeneratedNotesTests(Surface):
    """In place of B6e's property (TheSurfacePropertyTests, retired): the same generated notes - seeds 843, 1843 and 2843,
    120 each, every punctuation style the paid writer uses - read UNTAGGED (frozen as B6i's reader stored them): each cell
    prints the copy said for it (its truth by construction) when its words are said once in the segment it names, else
    nothing - NOT PINNED, its N2 item true and naming its place; never another copy; a sentence likewise; and every
    dictated word printed or on the list exactly once."""
    SEEDS = (843, 1843, 2843)
    CASES_A_SEED = 120

    def test_each_cell_prints_its_one_copy_or_is_asked_never_another(self):
        from tests.test_dictation_tables_cited import judge_not_pinned
        tally = {'own': 0, 'not_pinned': 0, 'items': 0}
        for seed in self.SEEDS:
            rng = random.Random(seed)
            for number in range(self.CASES_A_SEED):
                structure, style, texts, raw, truth, cited, listed = generated(rng)
                with self.subTest(seed=seed, case=number, structure=structure, style=style):
                    stored = tables.frozen(raw, self.template, [other.id for other in self.others])
                    evaluation = checks.evaluate(self.template, stored, segments(texts), acts=(), typed={},
                                                 name_to_print='', username='', other_templates=self.titles,
                                                 practice_name='')
                    self.assertTrue(evaluation.readable, evaluation.reason)
                    starts = [segment[0].position for segment in evaluation.transcript.segment_words]
                    own = {tag: tuple(range(starts[segment] + start, starts[segment] + start + count))
                           for tag, (segment, start, count) in truth.items()}
                    printed = {}
                    for key in ('superficial', 'perforators'):
                        for number_, item in enumerate(self.rows(evaluation, key)):
                            for cell in item.sentences:
                                tag = (listed[key][number_], 'name' if cell.column in ('vein', 'perforator')
                                       else cell.column)
                                printed[tag] = tuple(sorted(cell.positions))
                    if ('impression', 'reflux') in truth:
                        [impression] = evaluation.sections['impression'][0].sentences
                        printed[('impression', 'reflux')] = tuple(sorted(impression.positions))
                    for tag, (segment, words) in cited.items():  # lane B's B6l (D893 P1): said once BY ITS SURFACE
                        found = rc.surface_copies(evaluation.transcript, segment, words)
                        if len(found) == 1:
                            self.assertEqual(printed[tag], own[tag], (tag, words))
                            tally['own'] += 1
                        else:
                            self.assertEqual(printed[tag], (), (tag, words, 'a guess'))
                            tally['not_pinned'] += 1
                    tally['items'] += len(judge_not_pinned(self, evaluation, f'{seed}/{number}'))
                    on_list = {}
                    for entry in evaluation.list_entries:
                        for position in entry['positions']:
                            on_list[position] = on_list.get(position, 0) + 1
                    for position in range(len(evaluation.transcript.words)):
                        self.assertEqual((position in evaluation.printed) + on_list.get(position, 0), 1, position)
        self.assertEqual(tally, MEASURED_GENERATED)
