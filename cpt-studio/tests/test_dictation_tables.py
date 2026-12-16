"""Table sections in the checks of a note draft (lane B's B1, step T4; BUILD-PLAN 3.5 and 3.8; the lead's D777: DS-D-17
superseded for format @4 only, because a cell is a sentence - located, claimed, listed and must-act exactly as one).

Every test drives dictation.note.checks without the database, through tests.dictation_table_support.TableSession (lane
N's Session over the made-up @4 template: every act validated on the state it would change, as the note route does).
Each names the bad shape it fails on: a table draft unreadable, or a word of a row printed twice or by nothing with no
must-act item (the census: N6, N17); a cell's words not found, out of order or unprintable passing unseen (N2, N15,
N11), or a column title the note cannot print; a cell printed with N3's capital or period; a row line other than "Title:
words; Title: words" (its non-empty cells, in column order) in the shown text, the review's lines or the note's printed
lines; a word used for two rows named without its row and column; a required table with nothing in it signable, or an
optional one printed empty; a stored note-answer@2 of another shape read (a row outside a table or after its section's
sentences, a column of another table, a cell outside a row), or a note-answer@1 read otherwise than before; a template
section of an unknown shape read as paragraphs, or a table read without its columns; and lane R's note document reading
a table otherwise than lane N composes it, or the note document of a table draft not made, or its coding text other
than the lines lane N composed (BUILD-PLAN T5: the files draw a table).
"""
import copy
import itertools
import json
import types
import uuid
import zoneinfo
from collections import Counter
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

from dictation import library
from dictation.note import checks, schema
from dictation.render import note_document, note_docx, note_pdf, note_text
from tests import dictation_note_support as ns
from tests import dictation_table_support as tables
from tests.support import rounds as r
from tests.dictation_table_support import AutomaticRowCheck  # D833 (B): (A) is tested with its gate on

CONTRACT = json.loads((Path(settings.BASE_DIR) / 'ops' / 'verification' / 'dictation-contract.json')
                      .read_text(encoding='utf-8'))

src = tables.source
ROW_1 = ('Vein and segment: Great saphenous vein at the junction; Diameter: six millimeters; Reflux: with reflux of '
         'two seconds')
ROW_2 = 'Vein and segment: Mid thigh; Diameter: five millimeters; Reflux: no reflux'
PERFORATOR_ROW = 'Perforator and site: Perforator at the mid calf; Diameter: three millimeters; Reflux: with reflux'
SAID_THERE = 'The small saphenous vein is not dilated.'
LINE_KEYS = {'kind', 'text', 'field', 'value', 'section', 'item', 'sentences', 'fixed', 'cells'}


def row(*cells):
    return {'cells': list(cells)}


def with_tables(superficial=(), perforators=()):
    """`tables` of the fixture's two tables: each given as its rows."""
    return {'superficial': {'rows': list(superficial)}, 'perforators': {'rows': list(perforators)}}


def cell_of(evaluation, section, row_number, column):
    """The sentence of the ``row_number``-th row (from 1, as stored) of ``section`` under ``column``."""
    rows = [item for item in evaluation.sections[section] if item.row]
    return next(sentence for sentence in rows[row_number - 1].sentences if sentence.column == column)


def rows_of(evaluation):
    return [line for line in evaluation.review()['lines'] if line['kind'] == 'row']


class TablePartitionMixin:
    def assertPartition(self, evaluation):
        """N17 over a table draft: the printed dictated positions and the list's partition the transcript exactly, each
        listed position in exactly one entry, every listed or used set-aside word decided or must-act, the page's list
        the server's; each dictated sentence the review shows prints its words by its own rule - a cell by BP-4, every
        other sentence by N3 - and every row line is BP-11's line over its cells."""
        self.assertTrue(evaluation.readable, evaluation.reason)
        everything = set(range(len(evaluation.transcript.words)))
        printed = set(evaluation.printed)
        listed = [p for each in evaluation.list_entries for p in each['positions']]
        self.assertEqual(Counter(listed), Counter(set(listed)))
        self.assertEqual(printed | set(listed), everything)
        self.assertFalse(printed & set(listed))
        open_ids = {item['id'] for item in evaluation.open}
        for entry in evaluation.entries:
            if entry.listed or entry.used:
                if entry.key in evaluation.absorbed and entry.decision is None:
                    # the lead's D811 (2): words inside a row's part are its row item's - asked by it (open, or answered
                    # by his Keep the row as printed), or carried by a marked item (a broken row's value said there)
                    state = evaluation.part_states.get(evaluation.absorbed[entry.key]) or {'undecided': []}
                    self.assertTrue(all(p in state['undecided'] or p in evaluation.traced for p in entry.listed), entry.id)
                    continue
                self.assertTrue(entry.decision is not None or f'entry:{entry.id}' in open_ids, entry.id)
        review = evaluation.review()
        self.assertEqual(sorted(p for shown in review['not_in_note'] for p in shown['positions']), sorted(listed))
        marked = {word['position']: word for line in review['transcript'] for word in line['words']}
        for shown in review['not_in_note']:
            for position in shown['positions']:
                self.assertEqual((marked[position]['entry'], marked[position]['printed']), (shown['id'], False))
        self.assertEqual({p for p, word in marked.items() if word['printed']}, printed)
        shown_printed = {p for section in review['sections'] for item in section['items']
                         for sentence in item['sentences'] for p in sentence['positions']}
        self.assertEqual(shown_printed, printed)
        for section in review['sections']:
            for item in section['items']:
                for sentence in item['sentences']:
                    if sentence['kind'] == checks.DICTATED:
                        words = [evaluation.transcript.words[p].text for p in sentence['positions']]
                        rule = checks.print_cell if evaluation.find_sentence(sentence['id'])[2].column else \
                            checks.print_words
                        self.assertEqual(sentence['text'], rule(words))
        self.assertEqual('\n'.join(line['text'] for line in review['lines']), review['shown_text'])
        for line in review['lines']:
            self.assertEqual(set(line), LINE_KEYS)
            if line['kind'] == 'row':
                self.assertEqual(line['text'], note_document.printed_row((cell['title'], cell['text'])
                                                                         for cell in line['cells']))


class TableCase(SimpleTestCase):
    maxDiff = None

    def setUp(self):
        library._loaded.clear()
        self.addCleanup(library._loaded.clear)


# --- a table prints, is reviewed and is read as one note (BP-6, BP-11; BUILD-PLAN 3.5, 3.7, 3.8) ----------------------

class TheTablePrintsTests(AutomaticRowCheck, TablePartitionMixin, TableCase):
    def test_a_table_prints_each_row_on_one_line_its_cells_in_column_order_then_what_was_said_there(self):
        evaluation = tables.TableSession().evaluation()
        self.assertPartition(evaluation)
        self.assertEqual(ns.texts_of(evaluation, 'superficial'), [ROW_1, ROW_2, SAID_THERE])
        self.assertEqual(ns.texts_of(evaluation, 'perforators'), [PERFORATOR_ROW])
        self.assertEqual(ns.texts_of(evaluation, 'impression'), ['1. Reflux in the great saphenous vein.'])
        headings = [line.text for line in evaluation.shown_lines if line.kind == 'heading']
        self.assertEqual(headings, ['STUDY', 'DEEP VEINS', 'SUPERFICIAL VEINS', 'PERFORATOR VEINS', 'IMPRESSION'])
        # a row's cells given out of column order print in column order; an empty cell is left out of its line
        raw = tables.table_answer(tables=with_tables(superficial=[
            row(tables.cell('reflux', 'S3', 'with reflux of two seconds.'),
                tables.cell('diameter', 'S3', 'six millimeters'),
                tables.cell('vein', 'S3', 'Great saphenous vein at the junction')),
            row(tables.cell('reflux', 'S4', 'no reflux.'), tables.cell('vein', 'S4', 'Mid thigh'))]))
        evaluation = tables.TableSession(raw).evaluation()
        self.assertEqual(ns.texts_of(evaluation, 'superficial'),
                         [ROW_1, 'Vein and segment: Mid thigh; Reflux: no reflux', SAID_THERE])
        self.assertIn('entry', ns.open_kinds(evaluation))  # "five millimeters", in no cell: on the list, must-act

    def test_the_review_draws_each_row_line_with_its_cells_and_every_line_carries_every_key(self):
        evaluation = tables.TableSession().evaluation()
        review = evaluation.review()
        for line in review['lines']:
            self.assertEqual(set(line), LINE_KEYS)
            if line['kind'] != 'row':
                self.assertEqual(line['cells'], [])
        rows = rows_of(evaluation)
        self.assertEqual([line['text'] for line in rows], [ROW_1, ROW_2, PERFORATOR_ROW])
        first = rows[0]
        self.assertEqual((first['section'], first['item'], first['sentences'], first['fixed']),
                         ('superficial', 'i3', [], ''))

        def said(sentence_id, text):
            return {'id': sentence_id, 'text': text, 'held_by': []}
        # each cell names its bold run (the lead's D958): [] - an unlabelled draft's cells print plain
        self.assertEqual(first['cells'], [
            {'column': 'vein', 'title': 'Vein and segment', 'text': 'Great saphenous vein at the junction', 'strong': [],
             'sentences': [said('s3', 'Great saphenous vein at the junction')]},
            {'column': 'diameter', 'title': 'Diameter', 'text': 'six millimeters', 'strong': [],
             'sentences': [said('s4', 'six millimeters')]},
            {'column': 'reflux', 'title': 'Reflux', 'text': 'with reflux of two seconds', 'strong': [],
             'sentences': [said('s5', 'with reflux of two seconds')]}])
        self.assertEqual(rows[2]['section'], 'perforators')
        # an empty cell is drawn empty, every column in its place
        raw = tables.table_answer(tables=with_tables(superficial=[
            row(tables.cell('vein', 'S3', 'Great saphenous vein at the junction'),
                tables.cell('reflux', 'S3', 'with reflux of two seconds.'))]))
        cells = rows_of(tables.TableSession(raw).evaluation())[0]['cells']
        self.assertEqual([(cell['column'], cell['text'], cell['sentences']) for cell in cells][1],
                         ('diameter', '', []))
        self.assertEqual([cell['title'] for cell in cells], ['Vein and segment', 'Diameter', 'Reflux'])

    def test_the_review_of_a_table_draft_holds_to_lane_a_contract(self):
        payload = tables.TableSession().evaluation().review()
        payload.update({'schema': 'dictation-review@1', 'dictation': 'synthetic', 'draft': 1, 'revision': 0,
                        'signed': False})
        self.assertIn('row', [line['kind'] for line in payload['lines']])
        self.assertEqual(r.scan_customer().shape_problems(payload, {'ref': 'review'}, types=CONTRACT['types']), [])

    def test_the_notes_printed_lines_and_its_row_blocks_print_each_row_as_its_line(self):
        evaluation = tables.TableSession().evaluation()
        self.assertEqual(checks.printed_lines(evaluation.composition), [
            'Venous duplex of the right leg for reflux.',
            'The common femoral and femoral veins are compressible with no reflux.', ROW_1, ROW_2, SAID_THERE,
            PERFORATOR_ROW, 'Reflux in the great saphenous vein.'])
        superficial = next(s for s in evaluation.composition['sections'] if s['key'] == 'superficial')
        self.assertEqual([checks.printed_block(block) for block in superficial['blocks']], [ROW_1, ROW_2, SAID_THERE])

    def test_the_composition_holds_the_table_its_columns_rows_and_cells_and_every_other_section_as_before(self):
        evaluation = tables.TableSession().evaluation()
        sections = {section['key']: section for section in evaluation.composition['sections']}
        superficial = sections['superficial']
        self.assertEqual(superficial['shape'], 'table')
        self.assertEqual(superficial['columns'], [{'key': 'vein', 'title': 'Vein and segment'},
                                                  {'key': 'diameter', 'title': 'Diameter'},
                                                  {'key': 'reflux', 'title': 'Reflux'}])
        self.assertEqual(superficial['items'][0], {'item': 'i3', 'row': True, 'blocks': [
            {'kind': 'sentence', 'text': 'Great saphenous vein at the junction', 'id': 's3', 'column': 'vein'},
            {'kind': 'sentence', 'text': 'six millimeters', 'id': 's4', 'column': 'diameter'},
            {'kind': 'sentence', 'text': 'with reflux of two seconds', 'id': 's5', 'column': 'reflux'}]})
        self.assertEqual(superficial['items'][2], {'item': 'i5', 'blocks': [
            {'kind': 'sentence', 'text': SAID_THERE, 'id': 's9'}]})
        for key in ('study', 'deep', 'impression'):
            self.assertNotIn('columns', sections[key])
            for item in sections[key]['items']:
                self.assertNotIn('row', item)
                for block in item['blocks']:
                    self.assertNotIn('column', block)

    def test_a_fixed_line_of_a_table_section_prints_after_its_table_with_its_sentences(self):
        facts = [fact for fact in tables.table_answer()['facts'] if fact['fact'] != 'reflux_times']
        session = tables.TableSession(tables.table_answer(facts=facts + [tables.fact('reflux_times', 'not_dictated')]))
        after = session.do({'op': 'fact', 'fact': 'reflux_times', 'item': '', 'answer': 'not_applicable'})
        self.assertEqual(ns.texts_of(after, 'superficial'), [ROW_1, ROW_2, SAID_THERE, 'Reflux times: not applicable.'])

    def test_a_sections_sentences_claim_before_its_rows(self):
        """The claim order (the lead's D805, B4 - moved from "rows first"): every sentence that is no cell, and every
        set-aside entry, claim first, as release 4.2 claims them; then the anchors; then the cells - so the section's
        sentence takes the first "vein" and the row's anchor the one left."""
        raw = tables.table_answer(
            sections=[{'section': 'superficial', 'items': [{'sentences': [tables.sentence('S1', 'vein')]}]}],
            facts=[], set_aside=[], tables=with_tables(superficial=[row(tables.cell('vein', 'S1', 'vein'))]))
        evaluation = tables.TableSession(raw, ['vein vein']).evaluation()
        self.assertEqual(cell_of(evaluation, 'superficial', 1, 'vein').positions, {1})
        said = next(item for item in evaluation.sections['superficial'] if not item.row).sentences[0]
        self.assertEqual(said.positions, {0})


# --- the census: every word printed or listed exactly once, over table drafts (N6, N17; DS-23's census) ---------------

class TheCensusOverTablesTests(TablePartitionMixin, TableCase):
    """Every claim pattern over one segment of up to three words from {a, b}, with repeats: each word claimed by a cell
    of row 1 (two columns), a cell of row 2, a sentence of the table's own section, a set-aside entry, or nothing - each
    label's runs its sources."""

    LABELS = ('r1_vein', 'r1_diameter', 'r2_vein', 'said', 'set', '-')

    def test_census_of_the_accounting_over_table_drafts(self):
        template = tables.table_template()
        cases = 0
        for size in range(1, 4):
            for words in itertools.product('ab', repeat=size):
                text = ' '.join(words)
                for pattern in itertools.product(self.LABELS, repeat=size):
                    runs = []
                    for index, label in enumerate(pattern):
                        if runs and runs[-1][0] == label and runs[-1][2] == index:
                            runs[-1][2] = index + 1
                        else:
                            runs.append([label, index, index + 1])

                    def sources(label):
                        return [src('S1', ' '.join(words[a:b])) for (each, a, b) in runs if each == label]
                    cells_1 = [{'column': column, 'text': 'writer text', 'sources': sources(f'r1_{column}')}
                               for column in ('vein', 'diameter') if sources(f'r1_{column}')]
                    cells_2 = [{'column': 'vein', 'text': 'writer text', 'sources': sources('r2_vein')}] \
                        if sources('r2_vein') else []
                    said = [{'sentences': [{'text': 'writer text', 'sources': sources('said')}]}] if sources('said') \
                        else []
                    raw = tables.table_answer(
                        sections=[{'section': 'superficial', 'items': said}] if said else [], facts=[],
                        set_aside=[{'segment': 'S1', 'words': ' '.join(words[a:b]), 'why': 'filler', 'kept_as': []}
                                   for (each, a, b) in runs if each == 'set'],
                        tables=with_tables(superficial=[row(*cells) for cells in (cells_1, cells_2) if cells]))
                    evaluation = tables.TableSession(raw, [text], template=template).evaluation()
                    self.assertPartition(evaluation)
                    claims = evaluation.claims
                    unplaced = {p for e in evaluation.entries if e.kind == checks.UNPLACED for p in e.positions}
                    self.assertEqual(unplaced, {p for p in range(size) if p not in claims}, (text, pattern))
                    twice = {p for p, holders in evaluation.printed.items() if len(holders) > 1}
                    marked = {p for item in evaluation.open if item['kind'] == 'used_twice'
                              for p in range(item['start'], item['end'])}
                    self.assertEqual(twice, marked, (text, pattern))
                    if all(len(claims.get(p, ())) == 1 for p in range(size)):
                        self.assertFalse(twice or unplaced, (text, pattern))
                    for p in range(size):
                        if p not in evaluation.printed:
                            self.assertTrue(claims.get(p, []).count('a') or p in unplaced, (text, pattern, p))
                    cases += 1
        self.assertEqual(cases, sum(2 ** n * len(self.LABELS) ** n for n in range(1, 4)))


# --- each guard holds each cell, as it holds a sentence (N2, N6, N11, N15, N17) ---------------------------------------

class EachGuardHoldsEachCellTests(AutomaticRowCheck, TablePartitionMixin, TableCase):
    def test_n2_a_cell_whose_words_are_not_found_prints_nothing_and_must_be_acted_on(self):
        raw = tables.table_answer(tables=with_tables(superficial=[
            row(tables.cell('vein', 'S3', 'Great saphenous vein at the junction'),
                tables.cell('diameter', 'S3', 'sixty millimeters'),
                tables.cell('reflux', 'S3', 'with reflux of two seconds.')),
            row(tables.cell('vein', 'S4', 'Mid thigh'), tables.cell('diameter', 'S4', 'five millimeters'),
                tables.cell('reflux', 'S4', 'no reflux.'))]))
        session = tables.TableSession(raw)
        evaluation = session.evaluation()
        cell = cell_of(evaluation, 'superficial', 1, 'diameter')
        self.assertIn({'id': f'n2:{cell.id}', 'kind': 'not_found', 'sentence': cell.id}, evaluation.open)
        self.assertEqual(ns.texts_of(evaluation, 'superficial')[0],
                         'Vein and segment: Great saphenous vein at the junction; Reflux: with reflux of two seconds')
        self.assertPartition(evaluation)  # "six millimeters", in no cell now: on the list, must-act
        after = session.do({'op': 'keep_own', 'sentence': cell.id})  # N2's resolution: the writer's words, his own
        self.assertEqual(ns.texts_of(after, 'superficial')[0], ROW_1.replace('six millimeters', 'sixty millimeters'))

    def test_n15_a_cell_joined_across_a_word_it_does_not_print_must_be_acted_on_and_prints_in_his_order(self):
        """N15 for a cell, as the lead's D792 (2) settles it after B1's second refutation (B1 held the order of a
        cell's sources): a cell's printed words are one run of the transcript or it is joined, a must-act item - here
        row 2's Vein takes "no" across the Diameter's words; a cell prints its words in transcript order, so the order
        of its sources is no test - "thigh" then "Mid" prints "Mid thigh", nothing asked."""
        first = row(tables.cell('vein', 'S3', 'Great saphenous vein at the junction'),
                    tables.cell('diameter', 'S3', 'six millimeters'), tables.cell('reflux', 'S3', 'with reflux of two seconds.'))
        raw = tables.table_answer(tables=with_tables(superficial=[first, row(
            {'column': 'vein', 'text': 'Mid thigh no', 'sources': [src('S4', 'Mid thigh'), src('S4', 'no')]},
            tables.cell('diameter', 'S4', 'five millimeters'), tables.cell('reflux', 'S4', 'reflux.'))]))
        evaluation = tables.TableSession(raw).evaluation()
        cell = cell_of(evaluation, 'superficial', 2, 'vein')
        self.assertIn({'id': f'n15:{cell.id}', 'kind': 'joined', 'sentence': cell.id}, evaluation.open)
        self.assertPartition(evaluation)
        raw = tables.table_answer(tables=with_tables(superficial=[first, row(
            {'column': 'vein', 'text': 'Mid thigh', 'sources': [src('S4', 'thigh'), src('S4', 'Mid')]},
            tables.cell('diameter', 'S4', 'five millimeters'), tables.cell('reflux', 'S4', 'no reflux.'))]))
        evaluation = tables.TableSession(raw).evaluation()
        cell = cell_of(evaluation, 'superficial', 2, 'vein')
        self.assertEqual(evaluation.sentence_text(cell), 'Mid thigh')
        self.assertNotIn(f'n15:{cell.id}', {item['id'] for item in evaluation.open})
        self.assertPartition(evaluation)

    def test_n6_a_vein_name_used_for_two_rows_cannot_place_the_second_row(self):
        """A vein name said once, given to two rows: release 4.2's claim printed it twice (N6, "used twice"). Moved to
        the lead's D805 (B4): the second row's anchor would stand on the first's words, so the chain cannot hold it - it
        breaks, printing nothing, its words named where they were said (its name where the first row prints it: Keep the
        row not offered); no word prints twice, and his typed cells answer it."""
        texts = ['Great saphenous vein at the junction six millimeters mid thigh five millimeters.']
        raw = tables.table_answer(
            sections=[], facts=[], set_aside=[], tables=with_tables(superficial=[
                row(tables.cell('vein', 'S1', 'Great saphenous vein at the junction'),
                    tables.cell('diameter', 'S1', 'six millimeters')),
                row({'column': 'vein', 'text': 'Great saphenous vein mid thigh',
                     'sources': [src('S1', 'Great saphenous vein'), src('S1', 'mid thigh')]},
                    tables.cell('diameter', 'S1', 'five millimeters.'))]))
        session = tables.TableSession(raw, texts)
        evaluation = session.evaluation()
        first, second = evaluation.sections['superficial'][0], evaluation.sections['superficial'][1]
        self.assertEqual([item for item in evaluation.open if item['kind'] == 'used_twice'], [])
        self.assertPartition(evaluation)
        item = next(shown for shown in evaluation.review()['items'] if shown['kind'] == checks.STRETCH)
        # the lead's D818 (B) (moved): the second row has no part of its own - its only placing stands on row 1's anchor -
        # so its values said in row 1's part mark row 1 too, in one item (no act on one row moves another's words unseen)
        self.assertEqual(item['id'], f'stretch:{first.id}+{second.id}')
        self.assertIn("Vein and segment 'Great saphenous vein' was said only where the note already prints it, in "
                      'Superficial veins, row 1, Vein and segment.', item['detail'])
        self.assertNotIn(second.id, [choice['op'].get('row') for choice in item['choices']
                                     if choice['op']['op'] == checks.KEEP_STRETCH])
        session.do({'op': 'type_cell', 'item': second.id, 'column': 'vein', 'text': 'mid thigh'})
        after = session.do({'op': 'type_cell', 'item': second.id, 'column': 'diameter', 'text': 'five millimeters.'})
        self.assertEqual(ns.texts_of(after, 'superficial'), [
            'Vein and segment: Great saphenous vein at the junction; Diameter: six millimeters',
            'Vein and segment: mid thigh; Diameter: five millimeters.'])
        self.assertNotIn(checks.STRETCH, ns.open_kinds(after))
        self.assertPartition(after)

    def test_n11_a_cell_the_note_cannot_print_and_a_column_title_it_cannot_print_must_be_acted_on(self):
        texts = list(tables.TABLE_SEGMENTS)
        texts[3] = 'Mid​ thigh five millimeters no reflux.'
        raw = tables.table_answer()
        raw['tables']['superficial']['rows'][1]['cells'][0] = tables.cell('vein', 'S4', 'Mid​ thigh')
        evaluation = tables.TableSession(raw, texts).evaluation()
        cell = cell_of(evaluation, 'superficial', 2, 'vein')
        self.assertIn({'id': f'n11:{cell.id}', 'kind': 'unprintable', 'sentence': cell.id,
                       'character': 'ZERO WIDTH SPACE'}, evaluation.open)
        data = tables.table_data()
        superficial = next(section for section in data['sections'] if section['key'] == 'superficial')
        superficial['table_columns'][2]['title'] = 'Reflux א'
        evaluation = tables.TableSession(template=tables.table_template(data)).evaluation()
        self.assertTrue(evaluation.readable, evaluation.reason)
        self.assertIn({'id': 'template_text', 'kind': 'template_text', 'character': 'HEBREW LETTER ALEF'},
                      evaluation.open)

    def test_n17_a_word_left_between_two_cells_is_on_the_list_offered_to_both_and_put_back_into_one(self):
        raw = tables.table_answer(tables=with_tables(
            superficial=[row(tables.cell('vein', 'S3', 'Great saphenous vein at the junction'),
                             tables.cell('diameter', 'S3', 'six millimeters'),
                             tables.cell('reflux', 'S3', 'with reflux of two seconds.')),
                         row(tables.cell('vein', 'S4', 'Mid thigh'), tables.cell('reflux', 'S4', 'no reflux.'))],
            perforators=tables.table_answer()['tables']['perforators']['rows']))
        session = tables.TableSession(raw)
        evaluation = session.evaluation()
        vein, reflux = cell_of(evaluation, 'superficial', 2, 'vein'), cell_of(evaluation, 'superficial', 2, 'reflux')
        entry = ns.entry(evaluation, 35, 37)  # "five millimeters"
        self.assertEqual(entry.kind, checks.UNPLACED)
        # the lead's D811 (2): inside row 2's part, the row item's - on the list in one entry, asked by row 2's item, no
        # one-by-one answer and no hold; his Edit of the cell types the words where he wants them
        self.assertEqual([item['positions'] for item in evaluation.open if item['kind'] == checks.LEFT_OUT], [[35, 36]])
        self.assertNotIn('entry:35:37', {item['id'] for item in evaluation.open})
        self.assertEqual(evaluation.holds.get(vein.id), None)
        self.assertPartition(evaluation)
        self.assertEqual(session.refused({'op': 'decide', 'start': 35, 'end': 37, 'choice': 'put_back',
                                          'sentence': reflux.id}), 'choice')
        after = session.do({'op': 'edit', 'sentence': reflux.id, 'text': 'five millimeters no reflux.'})
        self.assertEqual(ns.texts_of(after, 'superficial')[1],
                         'Vein and segment: Mid thigh; Reflux: five millimeters no reflux.')
        self.assertPartition(after)


# --- an empty table (BUILD-PLAN 3.5; DS-D-15) -------------------------------------------------------------------------

class AnEmptyTableTests(TablePartitionMixin, TableCase):
    TEXTS = ['Venous duplex of the right leg for reflux.']

    def session(self):
        raw = tables.table_answer(sections=[{'section': 'study', 'items': [{'sentences': [tables.sentence('S1')]}]}],
                                  facts=[], set_aside=[], tables=with_tables())
        return tables.TableSession(raw, self.TEXTS)

    def test_a_required_table_with_nothing_in_it_is_a_gap_and_an_optional_one_is_left_out(self):
        evaluation = self.session().evaluation()
        self.assertPartition(evaluation)
        self.assertIn({'id': 'gap:superficial', 'kind': 'gap', 'section': 'superficial'}, evaluation.open)
        self.assertNotIn('gap:perforators', {item['id'] for item in evaluation.open})
        headings = [line.text for line in evaluation.shown_lines if line.kind == 'heading']
        self.assertEqual(headings, ['STUDY'])
        gap = next(item for item in evaluation.review()['items'] if item['id'] == 'gap:superficial')
        self.assertEqual(gap['label'], 'Nothing dictated for Superficial veins')

    def test_type_it_prints_his_sentence_under_the_empty_table_and_not_documented_prints_as_for_any_section(self):
        typed = self.session().do({'op': 'gap', 'section': 'superficial', 'answer': 'typed', 'text': 'Not examined.'})
        self.assertEqual(ns.texts_of(typed, 'superficial'), ['Not examined.'])
        superficial = next(s for s in typed.composition['sections'] if s['key'] == 'superficial')
        self.assertEqual((superficial['shape'], [item.get('row') for item in superficial['items']]), ('table', [None]))
        self.assertEqual(rows_of(typed), [])
        self.assertNotIn('gap:superficial', {item['id'] for item in typed.open})
        left = self.session().do({'op': 'gap', 'section': 'superficial', 'answer': 'leave_out'})
        self.assertEqual(ns.texts_of(left, 'superficial'), ['Not documented.'])


# --- the stored answer: note-answer@2 read as the reader stores it, note-answer@1 as before ---------------------------

class TheStoredAnswerTests(TableCase):
    def evaluate(self, stored, template=None, texts=tables.TABLE_SEGMENTS):
        return checks.evaluate(template or tables.table_template(), stored, ns.segs(*texts), typed=ns.ds.TYPED,
                               name_to_print=ns.NAME, username=ns.USERNAME, practice_name=ns.PRACTICE)

    def assertUnreadable(self, stored, template=None, texts=tables.TABLE_SEGMENTS):
        evaluation = self.evaluate(stored, template, texts)
        self.assertEqual((evaluation.readable, evaluation.reason), (False, 'answer'))

    def test_a_table_answer_stored_as_note_answer_2_is_read_each_row_an_item_each_cell_a_sentence(self):
        stored = tables.stored(tables.table_answer())
        self.assertEqual(stored['schema'], 'note-answer@2')
        evaluation = self.evaluate(stored)
        self.assertTrue(evaluation.readable, evaluation.reason)
        rows = [item for item in evaluation.sections['superficial'] if item.row]
        self.assertEqual([item.id for item in rows], ['i3', 'i4'])
        self.assertEqual([[sentence.column for sentence in item.sentences] for item in rows],
                         [['vein', 'diameter', 'reflux']] * 2)
        said = [item for item in evaluation.sections['superficial'] if not item.row]
        self.assertEqual([[sentence.column for sentence in item.sentences] for item in said], [['']])

    def test_a_note_answer_1_is_read_as_before_and_never_as_rows(self):
        raw = ns.answer({'procedure': [[ns.sentence(ns.src('S1', 'The scope was advanced.'))]]})
        stored = ns.stored(raw, ns.PLAIN)
        self.assertEqual(stored['schema'], 'note-answer@1')
        stored['sections'][0]['items'][0]['row'] = True  # a key note-answer@1 never has: not read
        stored['sections'][0]['items'][0]['sentences'][0]['column'] = 'vein'
        evaluation = self.evaluate(stored, ns.PLAIN, ['The scope was advanced.'])
        self.assertTrue(evaluation.readable, evaluation.reason)
        item = evaluation.sections['procedure'][0]
        self.assertEqual((item.row, item.sentences[0].column), (False, ''))
        self.assertEqual(ns.texts_of(evaluation, 'procedure'), ['The scope was advanced.'])
        unnamed = copy.deepcopy(stored)
        del unnamed['schema']  # a record naming no schema is read as note-answer@1, as it always was
        self.assertTrue(self.evaluate(unnamed, ns.PLAIN, ['The scope was advanced.']).readable)

    def test_a_stored_answer_of_another_schema_or_of_another_template_kind_is_unreadable(self):
        stored = tables.stored(tables.table_answer())
        # MOVED by lane B's B6j from note-answer@3, which it reads now (labelled): the next one no release stores
        self.assertUnreadable(dict(stored, schema='note-answer@4'))
        self.assertUnreadable(dict(stored, schema='note-answer@1'))  # a table template's answer is note-answer@2 (or @3)
        plain = ns.stored(ns.answer({'procedure': [[ns.sentence(ns.src('S1', 'The scope was advanced.'))]]}), ns.PLAIN)
        tabled = copy.deepcopy(plain)
        tabled['schema'] = 'note-answer@2'
        tabled['sections'][0]['items'][0]['row'] = False
        tabled['sections'][0]['items'][0]['sentences'][0]['column'] = ''
        self.assertUnreadable(tabled, ns.PLAIN, ['The scope was advanced.'])  # no table: never note-answer@2
        self.assertUnreadable(dict(plain, schema='note-answer@0'), ns.PLAIN, ['The scope was advanced.'])  # no other

    def test_each_part_of_a_note_answer_2_is_held_to_its_shape(self):
        def broken(change):
            stored = tables.stored(tables.table_answer())
            sections = {section['section']: section for section in stored['sections']}
            change(sections)
            return stored

        def set_row(value):
            def change(sections):
                sections['superficial']['items'][0]['row'] = value
            return change

        def drop(key, where):
            def change(sections):
                del where(sections)[key]
            return change
        cases = {
            'a row neither true nor false': set_row(1),
            'a row named by a string': set_row('true'),
            'an item that does not say whether it is a row': drop('row', lambda s: s['superficial']['items'][0]),
            'a sentence with no column': drop('column', lambda s: s['deep']['items'][0]['sentences'][0]),
            'a row outside a table': lambda s: s['deep']['items'][0].update(row=True),
            'a row after its section\'s sentences':
                lambda s: s['superficial'].update(items=s['superficial']['items'][2:] + s['superficial']['items'][:2]),
            'a row of no cell': lambda s: s['superficial']['items'][0].update(sentences=[]),
            'a cell of another table\'s column':
                lambda s: s['superficial']['items'][0]['sentences'][0].update(column='perforator'),
            'a cell of no column': lambda s: s['superficial']['items'][0]['sentences'][1].update(column=''),
            'a cell whose column is not text': lambda s: s['superficial']['items'][0]['sentences'][1].update(
                column=['diameter']),
            'a sentence outside a row with a column':
                lambda s: s['superficial']['items'][2]['sentences'][0].update(column='vein'),
        }
        for why, change in cases.items():
            with self.subTest(why):
                self.assertUnreadable(broken(change))


# --- lane T's record as the checks read it ----------------------------------------------------------------------------

class TheTemplateViewTests(TableCase):
    def test_each_section_carries_its_columns_a_table_its_own_and_every_other_none(self):
        view = checks.TemplateView(tables.table_template())
        self.assertEqual(view.section['superficial']['columns'],
                         (('vein', 'Vein and segment'), ('diameter', 'Diameter'), ('reflux', 'Reflux')))
        self.assertEqual(view.section['perforators']['columns'],
                         (('perforator', 'Perforator and site'), ('diameter', 'Diameter'), ('reflux', 'Reflux')))
        self.assertEqual({key: view.section[key]['columns'] for key in ('study', 'deep', 'impression')},
                         {'study': (), 'deep': (), 'impression': ()})
        self.assertEqual(view.section['superficial']['shape'], 'table')
        released = checks.TemplateView(library.load('vein.duplex', 2))  # a @3 record names no column
        self.assertEqual({section['columns'] for section in released.sections}, {()})
        self.assertEqual(checks.TemplateView(ns.COLONOSCOPY).section['findings']['columns'], ())

    def test_a_section_of_an_unknown_shape_is_unreadable_never_read_as_paragraphs(self):
        for shape in ('by_organ', 'Table', '', None, 'missing'):
            with self.subTest(shape=shape):
                data = tables.table_data()
                if shape == 'missing':
                    del data['sections'][0]['shape']
                else:
                    data['sections'][0]['shape'] = shape
                with self.assertRaises(checks.Unreadable) as refused:
                    checks.TemplateView(data)
                self.assertEqual(refused.exception.reason, 'template')
        self.assertEqual(checks.TemplateView(tables.table_data()).section['study']['shape'], 'paragraphs')

    def test_a_table_without_its_columns_or_columns_outside_a_table_are_unreadable(self):
        def table_columns(key, value):
            data = tables.table_data()
            next(section for section in data['sections'] if section['key'] == key)['table_columns'] = value
            return data
        cases = {
            'a table without columns': table_columns('superficial', []),
            'columns on a section that is no table': table_columns('deep', [{'key': 'vein', 'title': 'Vein'},
                                                                            {'key': 'size', 'title': 'Size'}]),
            'a column key twice': table_columns('superficial', [{'key': 'vein', 'title': 'Vein'},
                                                                {'key': 'vein', 'title': 'Other vein'}]),
            'a column with no key': table_columns('superficial', [{'title': 'Vein'}, {'key': 'size', 'title': 'Size'}]),
            'a column whose title is not text': table_columns('superficial', [{'key': 'vein', 'title': None},
                                                                              {'key': 'size', 'title': 'Size'}]),
        }
        for why, data in cases.items():
            with self.subTest(why):
                with self.assertRaises(checks.Unreadable) as refused:
                    checks.TemplateView(data)
                self.assertEqual(refused.exception.reason, 'template')


# --- the row line, and lane R's note document reading a table (BUILD-PLAN 3.8) ---------------------------------------

class TheRowLineTests(TableCase):
    def test_a_row_line_is_each_non_empty_cell_after_its_title_in_column_order_joined_by_a_semicolon(self):
        self.assertEqual(note_document.printed_row([('A', 'x y'), ('B', ''), ('C', 'z.')]), 'A: x y; C: z.')
        self.assertEqual(note_document.printed_row([('A', 'x')]), 'A: x')
        self.assertEqual(note_document.printed_row([('A', ''), ('B', '')]), '')
        self.assertEqual(note_document.printed_row([]), '')
        self.assertEqual(note_document.row_cells(('a', 'b', 'c'), [{'column': 'c', 'text': 'z.'},
                                                                   {'column': 'a', 'text': 'x'},
                                                                   {'column': 'a', 'text': 'y'}]), ('x y', '', 'z.'))


class TheNoteDocumentReadsATableTests(TableCase):
    def composition(self):
        return copy.deepcopy(tables.TableSession().evaluation().composition)

    def test_the_note_document_reads_a_tables_columns_rows_and_paragraphs_as_lane_n_composes_them(self):
        for strict in (False, True):
            with self.subTest(strict=strict):
                _, _, _, sections = note_document.parts(self.composition(), strict=strict)
                table = next(section for section in sections if section.key == 'superficial')
                self.assertIsInstance(table, note_document.TableSection)
                self.assertEqual(table.columns, ('Vein and segment', 'Diameter', 'Reflux'))
                self.assertEqual([row_.cells for row_ in table.rows], [
                    ('Great saphenous vein at the junction', 'six millimeters', 'with reflux of two seconds'),
                    ('Mid thigh', 'five millimeters', 'no reflux')])
                self.assertEqual([row_.text for row_ in table.rows], [ROW_1, ROW_2])
                self.assertEqual([p.text for item in table.items for p in item.paragraphs], [SAID_THERE])
                deep = next(section for section in sections if section.key == 'deep')
                self.assertIs(type(deep), note_document.Section)
        lines = note_text.shown_lines(self.composition(), strict=False)
        rows = [line for line in lines if line.kind == note_text.ROW]
        self.assertEqual([(line.text, line.item, line.blocks) for line in rows],
                         [(ROW_1, 0, (0, 1, 2)), (ROW_2, 1, (0, 1, 2)), (PERFORATOR_ROW, 0, (0, 1, 2))])
        said = next(line for line in lines if line.text == SAID_THERE)
        self.assertEqual((said.kind, said.item, said.blocks), ('sentence', 2, (0,)))

    def test_a_table_composed_otherwise_is_refused(self):
        def superficial(composition):
            return next(section for section in composition['sections'] if section['key'] == 'superficial')

        def deep(composition):
            return next(section for section in composition['sections'] if section['key'] == 'deep')

        def change(function):
            composition = self.composition()
            function(composition)
            return composition
        refused = {
            'a table without columns': (change(lambda c: superficial(c).pop('columns')),
                                        "a table's columns are not named, or one is named twice"),
            'a column twice': (change(lambda c: superficial(c)['columns'].append({'key': 'vein', 'title': 'Again'})),
                               "a table's columns are not named, or one is named twice"),
            'a row outside a table': (change(lambda c: deep(c)['items'][0].update(row=True)),
                                      'a row outside a table, or after its paragraphs'),
            'a row after its paragraphs': (change(lambda c: superficial(c).update(
                items=superficial(c)['items'][2:] + superficial(c)['items'][:2])),
                'a row outside a table, or after its paragraphs'),
            'a cell of no column of its table': (change(lambda c: superficial(c)['items'][0]['blocks'][0].update(
                column='perforator')), "a row's block is not a sentence under one of its table's columns"),
            'a fixed line in a row': (change(lambda c: superficial(c)['items'][0]['blocks'][1].update(kind='fixed')),
                                      "a row's block is not a sentence under one of its table's columns"),
        }
        for why, (composition, reason) in refused.items():
            with self.subTest(why):
                for strict in (False, True):
                    with self.assertRaises(note_document.NotPrintable) as caught:
                        note_document.parts(composition, strict=strict)
                    self.assertEqual(caught.exception.reason, reason)

    def test_a_table_note_is_filed_its_coding_text_the_lines_lane_n_composed(self):
        """BUILD-PLAN T5: the PDF and the Word file draw a table (tests/test_dictation_render.py reads every cell back
        from both), so build makes the note document of a table draft - it refused one until then, so that no rendering
        could print less than the signed text - and its coding text is lane N's composed lines, each row its one line,
        then the signature line."""
        composition = self.composition()
        signature = types.SimpleNamespace(  # the NoteSignature being signed, as build reads it (no database here)
            pk=uuid.UUID('6f1c2d3e-4b5a-4c6d-8e7f-0a1b2c3d4e5f'), print_name=types.SimpleNamespace(name=ns.NAME),
            signed_by=types.SimpleNamespace(username=ns.USERNAME),
            signed_at=datetime(2027, 1, 14, 21, 30, tzinfo=zoneinfo.ZoneInfo('America/Los_Angeles')),
            dictation=types.SimpleNamespace(workspace=types.SimpleNamespace(name=ns.PRACTICE, synthetic_only=True)))
        document = note_document.build(composition, signature)
        table = next(section for section in document.sections if section.key == 'superficial')
        self.assertIsInstance(table, note_document.TableSection)
        self.assertEqual([row_.text for row_ in table.rows], [ROW_1, ROW_2])
        text = note_text.render(document)
        self.assertEqual(text, '\n'.join(composition['lines'] + [document.signature_line]))
        self.assertTrue({ROW_1, ROW_2, PERFORATOR_ROW} <= set(text.split('\n')))
        for renderer in (note_pdf, note_docx):
            self.assertIsInstance(renderer.render(document), bytes)
