"""Release 4.5 part 2, lane N: THE BOLD VALUE MARKS AND THE SIDE EMPHASIS (the lead's D958 - Fable's option (d) and its
interim side emphasis; dictation.note.checks' "Bold value marks"). Pure: the checks (dictation.note.checks), the comparison
(dictation.note.labels) and lane R's renderings over drafts stored as the review stores them (tests/dictation_answer_walk.
Draft); no database, no AI call, nothing sent. Made-up words only.

Cells stay whole runs. For each value cell the writer also points to the run that states its finding (its `value`,
stored as `value_run`: the labels of its first and last words), and a row whose first cell opens with a leg said on its
own to that leg (`opener`, `opener_run`). Evaluation.cell_strong alone decides what prints bold. What these hold:
- a valid mark prints bold in the composition, the review's cells, the PDF and the Word file - and never in the text:
  the shown text, the coding text, every line and the hand-off's paste are the plain words; the digest holds the runs;
- the limiters ('no', 'about', 'less than', 'up to', 'with Valsalva') print inside the run, the joining words outside it;
- a side row's opener prints bold with a heavier rule above its row; a row with none, none;
- a mark outside its cell, split across words, crossing into another cell, naming no label of the dictation, or one whose
  checker reading differs (or is missing, or read after an act) prints the cell AS TODAY and opens NO item;
- an act that moves the run makes the cell plain; a record that makes a value cell bold is no silent record, and the
  revision never moves back; a note over the page cap only because of its bold runs prints plain (no item);
- over every recorded draft (tests/dictation_round_cases.CASES), marks on every cell change no item, no word, no
  position and no list entry - only the digest and what is drawn bold; and every stored answer without marks prints as
  release 4.4 printed it, its digest the shown text's own sha256."""
from __future__ import annotations

import copy
import hashlib
import json
import types
import uuid
import zoneinfo
from datetime import datetime
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.test import SimpleTestCase

from dictation import library
from dictation.note import checks, compose, labels, schema
from dictation.render import note_document, note_docx, note_pdf, note_text
from tests import dictation_answer_walk as aw
from tests import dictation_round_cases as rc
from tests import dictation_table_support as tables

TEXTS = ('Venous duplex of both legs for reflux.',
         'The common femoral and femoral veins are compressible with no reflux.',
         'Left leg. great saphenous vein at the junction it is 6.4 mm with no reflux beyond 0.5 seconds,',
         'mid thigh about 5 mm reflux up to 3 seconds with Valsalva.',
         'Right leg. great saphenous vein at the knee less than 4 mm no reflux.',
         'Reflux in the left great saphenous vein.')
# each row of the superficial table as the writer gives it: (segment, its cells' words by column)
ROWS = (('S3', {'vein': 'Left leg. great saphenous vein at the junction', 'diameter': 'it is 6.4 mm',
                'reflux': 'with no reflux beyond 0.5 seconds,'}),
        ('S4', {'vein': 'mid thigh', 'diameter': 'about 5 mm', 'reflux': 'reflux up to 3 seconds with Valsalva.'}),
        ('S5', {'vein': 'Right leg. great saphenous vein at the knee', 'diameter': 'less than 4 mm',
                'reflux': 'no reflux.'}))
# the writer's marks, by row and column: the words of the run it points to (in its own segment); a first column's, the
# row's opener
MARKS = {(0, 'vein'): 'Left leg.', (0, 'diameter'): '6.4 mm', (0, 'reflux'): 'no reflux beyond 0.5 seconds,',
         (1, 'diameter'): 'about 5 mm', (1, 'reflux'): 'up to 3 seconds with Valsalva.',
         (2, 'vein'): 'Right leg.', (2, 'diameter'): 'less than 4 mm', (2, 'reflux'): 'no reflux.'}
# the checker's own cells, by row and column: the words it says each value with (the first column: the row's name)
HEARD = {(0, 'vein'): 'great saphenous vein at the junction', (0, 'diameter'): '6.4 mm',
         (0, 'reflux'): 'no reflux beyond 0.5 seconds,', (1, 'vein'): 'mid thigh', (1, 'diameter'): 'about 5 mm',
         (1, 'reflux'): 'up to 3 seconds with Valsalva.', (2, 'vein'): 'great saphenous vein at the knee',
         (2, 'diameter'): 'less than 4 mm', (2, 'reflux'): 'no reflux.'}
# what prints bold, by row and column ('' plain)
BOLD = {(0, 'vein'): 'Left leg.', (0, 'diameter'): '6.4 mm', (0, 'reflux'): 'no reflux beyond 0.5 seconds',
        (1, 'vein'): '', (1, 'diameter'): 'about 5 mm', (1, 'reflux'): 'up to 3 seconds with Valsalva',
        (2, 'vein'): 'Right leg.', (2, 'diameter'): 'less than 4 mm', (2, 'reflux'): 'no reflux'}
COLUMNS = ('vein', 'diameter', 'reflux')
PACIFIC = zoneinfo.ZoneInfo('America/Los_Angeles')


def at(texts, segment, phrase, nth=1):
    """The positions of the ``nth`` run of ``phrase``'s exact tokens in ``segment`` (a test's own reading)."""
    words = [(f'S{number}', token) for number, text in enumerate(texts, 1) for token in text.split()]
    wanted = phrase.split()
    own = [k for k, (label, _) in enumerate(words) if label == segment]
    runs = [own[start:start + len(wanted)] for start in range(len(own) - len(wanted) + 1)
            if [words[own[start + j]][1] for j in range(len(wanted))] == wanted]
    assert len(runs) >= nth, (segment, phrase, nth)
    return runs[nth - 1]


def source(texts, segment, phrase):
    return {'segment': segment, 'tags': [tables.label(p) for p in at(texts, segment, phrase)], 'words': phrase}


def raw_of(texts=TEXTS, rows=ROWS, extra_cells=None, set_aside=()):
    """A labelled writer's answer (note-answer@3) for ``texts``: the superficial table's ``rows`` ((segment, {column:
    words}), ...; ``extra_cells`` {row: [cell, ...]} added to a row), the study, deep and impression sentences whole
    segments, no fact dictated, ``set_aside`` entries."""
    whole = lambda label: {'text': 'writer text', 'sources': [{'segment': label, 'tags': [], 'words': ''}]}  # noqa
    made_rows = []
    for number, (segment, cells) in enumerate(rows):
        made = [{'column': column, 'text': words, 'sources': [source(texts, segment, words)]}
                for column, words in cells.items()]
        made += list((extra_cells or {}).get(number, ()))
        made_rows.append({'cells': made})
    return {
        'template_fit': {'fits': True, 'better_template': '', 'why': ''},
        'sections': [{'section': key, 'items': [{'sentences': [whole(label)]}]}
                     for key, label in (('study', 'S1'), ('deep', 'S2'), ('impression', f'S{len(texts)}'))],
        'facts': [tables.fact(key, 'not_dictated') for key in ('legs', 'extent', 'reflux_position', 'reflux_times',
                                                                'diameters', 'clot_notified')],
        'set_aside': list(set_aside),
        'tables': {'superficial': {'rows': made_rows}, 'perforators': {'rows': []}},
    }


def case_of(name, texts=TEXTS):
    return {'name': name, 'origin': 'release 4.5 part 2', 'template': rc.VEIN, 'specialty': rc.SPECIALTY[rc.VEIN],
            'texts': tuple(texts)}


def row_items(stored, key='superficial'):
    section = next(each for each in stored['sections'] if each['section'] == key)
    return [item for item in section['items'] if item.get('row')]


def marked(stored, marks, texts=TEXTS, rows=ROWS):
    """``stored`` with the writer's ``marks`` {(row, column): words, or (first label, last label)} stored as the reader
    stores them: a value cell's `value_run`, a first column's on its row item as `opener_run`."""
    stored = copy.deepcopy(stored)
    items = row_items(stored)
    for (number, column), words in marks.items():
        if isinstance(words, tuple):
            run = list(words)
        else:
            positions = at(texts, rows[number][0], words)
            run = [tables.label(positions[0]), tables.label(positions[-1])]
        if column == 'vein':
            items[number]['opener_run'] = run
        else:
            next(sentence for sentence in items[number]['sentences'] if sentence['column'] == column)['value_run'] = run
    return stored


def checker_text(evaluation, heard, texts=TEXTS, rows=ROWS):
    """The checker's answer text hearing ``heard`` {(row, column): words} of the superficial table."""
    words = evaluation.transcript.words
    out = {}
    for (number, column), phrase in sorted(heard.items()):
        positions = at(texts, rows[number][0], phrase)
        out.setdefault(number, []).append({'column': column, 'tags': [tables.label(p) for p in positions],
                                           'words': ' '.join(words[p].text for p in positions)})
    return json.dumps({'tables': {'superficial': {'rows': [{'cells': out[n]} for n in sorted(out)]},
                                  'perforators': {'rows': []}}})


def evaluate_draft(draft, acts=(), **kwargs):
    """``draft`` (an aw.Draft) evaluated as Draft.evaluate does - every act through a JSON round trip - with ``kwargs``
    (the table check's job state) passed on."""
    acts = [tuple(act) for act in json.loads(json.dumps(list(acts)))]
    return checks.evaluate(draft.template, copy.deepcopy(draft.stored), draft.segments, acts=acts, typed=dict(aw.TYPED),
                           name_to_print=aw.NAME, username=aw.USERNAME, other_templates=dict(draft.others),
                           practice_name=aw.PRACTICE, **kwargs)


class Note:
    """One marked draft: the writer's labelled answer stored with ``marks``, the checker hearing ``heard``, its record
    (no disputes when the two agree; the record's `runs` the checker's value runs, labels.value_runs)."""

    def __init__(self, marks=MARKS, heard=HEARD, raw=None, texts=TEXTS, rows=ROWS, name='bold marks'):
        library._loaded.clear()
        self.texts, self.rows = texts, rows
        self.plain_draft = aw.Draft(case_of(name, texts), raw=raw if raw is not None else raw_of(texts, rows))
        self.written = self.plain_draft.evaluate()
        assert self.written.readable, self.written.reason
        self.draft = aw.Draft(case_of(name, texts), stored=marked(self.plain_draft.stored, marks, texts, rows))
        self.heard = labels.read_check(checker_text(self.written, heard, texts, rows), self.written.transcript,
                                       self.draft.template)
        assert self.heard.valid, self.heard.problem
        self.found = labels.disputes(self.written, self.heard)
        self.runs = labels.value_runs(self.written, self.heard)

    def record(self, answers=None, runs=True, state=labels.CHECKED):
        made = labels.check_record(state=state, job=7, found=self.found, answers=answers,
                                   runs=self.runs if runs is True else runs or None)
        return json.loads(json.dumps(made))

    def acts(self, *acts, record=None):
        return [('edit', 1, self.record() if record is None else record)] + list(acts)

    def evaluate(self, acts=None, marks=True, **kwargs):
        return evaluate_draft(self.draft if marks else self.plain_draft, self.acts() if acts is None else acts, **kwargs)


def cell_of(evaluation, number, column, key='superficial'):
    rows = [item for item in evaluation.sections[key] if item.row]
    return rows[number], next(sentence for sentence in rows[number].sentences if sentence.column == column)


def bold_words(evaluation):
    """{(row, column): the words that print bold ('' none)} of the superficial table, read from the composition."""
    section = next(each for each in evaluation.composition['sections'] if each['key'] == 'superficial')
    out = {}
    for number, block in enumerate(each for each in section['blocks'] if each.get('row')):
        for cell in block['cells']:
            run = cell['strong']
            out[(number, cell['column'])] = ' '.join(cell['text'].split(' ')[run[0]:run[1] + 1]) if run else ''
    return out


def signature():
    workspace = types.SimpleNamespace(name=aw.PRACTICE, synthetic_only=True)
    return types.SimpleNamespace(pk=uuid.UUID(int=11), dictation=types.SimpleNamespace(workspace=workspace),
                                 print_name=types.SimpleNamespace(name=aw.NAME),
                                 signed_by=types.SimpleNamespace(username=aw.USERNAME),
                                 signed_at=datetime(2027, 1, 14, 21, 30, tzinfo=PACIFIC))


def plain_view(evaluation):
    """What prints and what is asked, never what is drawn bold: the shown text, the composition's lines, every cell's
    and sentence's positions and text, the printed map, the list and the open items."""
    return {'text': evaluation.text, 'lines': evaluation.composition['lines'],
            'printed': sorted((position, tuple(ids)) for position, ids in evaluation.printed.items()),
            'list': [(listed['key'], tuple(listed['positions'])) for listed in evaluation.list_entries],
            'open': sorted(json.dumps(item, sort_keys=True, default=str) for item in evaluation.open),
            'cells': [(sentence.id, sentence.kind, sorted(sentence.positions), evaluation.sentence_text(sentence))
                      for key in evaluation.template.section_keys for item in evaluation.sections[key]
                      for sentence in item.sentences]}


class BoldCase(SimpleTestCase):
    maxDiff = None

    def setUp(self):
        library._loaded.clear()
        self.addCleanup(library._loaded.clear)

    def assertPlainAsToday(self, evaluation, today):
        """``evaluation`` prints and asks exactly what ``today`` (the same draft with no mark) does, nothing bold, and
        its digest is the shown text's own sha256."""
        self.assertEqual(plain_view(evaluation), plain_view(today))
        self.assertEqual(evaluation.strong_count, 0)
        self.assertEqual(evaluation.sha256, hashlib.sha256(evaluation.text.encode('utf-8')).hexdigest())
        self.assertEqual(evaluation.sha256, today.sha256)


class AValidMarkTests(BoldCase):
    def test_a_valid_mark_prints_bold_where_both_readings_agree_and_never_in_the_text(self):
        note = Note()
        self.assertEqual(note.found, [])  # the two readings agree on every cell
        _, s = cell_of(note.written, 0, 'diameter')
        self.assertEqual(note.runs[s.id], [at(TEXTS, 'S3', '6.4 mm')[0], at(TEXTS, 'S3', '6.4 mm')[-1]])
        evaluation, today = note.evaluate(), note.evaluate(marks=False)
        self.assertTrue(evaluation.readable, evaluation.reason)
        self.assertEqual(bold_words(evaluation), BOLD)
        self.assertEqual(evaluation.strong_count, 8)
        # the words never change: the text, the lines, the cells, the list and the items are today's
        self.assertEqual(plain_view(evaluation), plain_view(today))
        self.assertEqual(bold_words(today), {key: '' for key in BOLD})
        # the review draws each cell's run, [] where none; its shown text plain, its digest what is signed
        review = evaluation.review()
        rows = [line for line in review['lines'] if line['kind'] == 'row']
        self.assertEqual([[cell['strong'] for cell in line['cells']] for line in rows],
                         [[[0, 1], [2, 3], [1, 5]], [[], [0, 2], [1, 6]], [[0, 1], [0, 3], [0, 1]]])
        self.assertEqual(review['shown_text'], today.review()['shown_text'])
        lines = note_text.shown_lines(evaluation.composition, strict=False)
        self.assertEqual(review['shown_sha256'], note_text.digest(lines))
        self.assertNotEqual(review['shown_sha256'], hashlib.sha256(review['shown_text'].encode('utf-8')).hexdigest())
        self.assertEqual(note_text.shown_digest(evaluation.composition), evaluation.sha256)  # what Sign makes again
        self.assertEqual(today.sha256, hashlib.sha256(today.text.encode('utf-8')).hexdigest())
        # what lane R prints: bold in the PDF and the Word file, never in the coding text (the billing hand-off)
        document = note_document.build(evaluation.composition, signature())
        plain = note_document.build(today.composition, signature())
        self.assertEqual(note_text.render(document), note_text.render(plain))
        self.assertNotIn('\u0002', note_text.render(document))
        rows_ = next(part for part in document.sections if isinstance(part, note_document.TableSection)).rows
        self.assertEqual([note_document.rule_above(row) for row in rows_], [True, False, True])
        self.assertEqual([[note_document.cell_pieces(text, run) for text, run in zip(row.cells, row.strong)]
                          for row in rows_][1][1], [(True, 'about 5 mm')])
        self.assertEqual(_document_xml(note_docx.render(document)).count('<w:b/>'), 8)  # one bold run a marked cell
        self.assertNotIn('<w:b/>', _document_xml(note_docx.render(plain)))
        self.assertNotEqual(note_pdf.render(document), note_pdf.render(plain))

    def test_each_limiter_prints_inside_its_run_and_the_joining_words_outside(self):
        evaluation = Note().evaluate()
        bold = bold_words(evaluation)
        for (number, column), limiter in (((0, 'reflux'), 'no'), ((1, 'diameter'), 'about'),
                                         ((2, 'diameter'), 'less than'), ((1, 'reflux'), 'up to'),
                                         ((1, 'reflux'), 'with Valsalva'), ((2, 'reflux'), 'no')):
            with self.subTest(limiter=limiter):
                self.assertIn(limiter, bold[(number, column)])
        for (number, column), joining in (((0, 'diameter'), 'it is'), ((0, 'reflux'), 'with'),
                                          ((1, 'reflux'), 'reflux up')):
            with self.subTest(joining=joining):
                _, sentence = cell_of(evaluation, number, column)
                self.assertTrue(evaluation.sentence_text(sentence).startswith(joining.split()[0]))
                self.assertFalse(bold[(number, column)].startswith(joining))

    def test_the_side_row_prints_its_leg_bold_with_a_heavier_rule_and_needs_no_checker_reading(self):
        note = Note()
        for name, acts, kwargs in (('with the record', None, {}),
                                   ('with no check at all', [], {}),
                                   ('a check not made', [('edit', 1, note.record(state=labels.NOT_CHECKED))], {})):
            with self.subTest(name):
                evaluation = note.evaluate(acts)
                bold = bold_words(evaluation)
                self.assertEqual((bold[(0, 'vein')], bold[(1, 'vein')], bold[(2, 'vein')]), ('Left leg.', '', 'Right leg.'))
                document = note_document.build(evaluation.composition, signature())
                rows = next(part for part in document.sections if isinstance(part, note_document.TableSection)).rows
                self.assertEqual([note_document.rule_above(row) for row in rows], [True, False, True])
                if name != 'with the record':  # a value cell is never bold without the checker's agreeing record
                    self.assertEqual({key: value for key, value in bold.items() if key[1] != 'vein'},
                                     {key: '' for key in BOLD if key[1] != 'vein'})

    def test_an_opener_that_is_the_whole_cell_or_not_its_start_prints_plain(self):
        texts = TEXTS[:2] + ('Left leg. great saphenous vein at the junction it is 6.4 mm with no reflux beyond 0.5 '
                             'seconds,',) + TEXTS[3:]
        note = Note()
        today = note.evaluate(marks=False)
        first, before = at(texts, 'S3', 'Left')[0], at(texts, 'S2', 'reflux.')[0]
        for name, mark in (('the whole cell', 'Left leg. great saphenous vein at the junction'),
                           ('not its start', 'great saphenous'),
                           ('a value cell\'s words', '6.4 mm'),
                           ('its last word before its first, outside the cell',
                            (tables.label(first), tables.label(before)))):
            with self.subTest(name):
                marks = dict(MARKS)
                marks[(0, 'vein')] = mark
                evaluation = Note(marks=marks, texts=texts).evaluate()
                self.assertEqual(bold_words(evaluation)[(0, 'vein')], '')
                self.assertEqual(plain_view(evaluation), plain_view(today))
                document = note_document.build(evaluation.composition, signature())
                rows = next(part for part in document.sections if isinstance(part, note_document.TableSection)).rows
                self.assertFalse(note_document.rule_above(rows[0]))

    def test_a_lone_mark_word_at_the_tail_is_not_drawn_and_a_run_of_nothing_else_prints_plain(self):
        """A lone ',' word at a cell's end prints nothing (the trim), so it is never drawn; and the two readings are
        compared with the same trim (D957; the Dictation refutation's refute:false-green, LOW): runs that differ only by
        that trailing word - the writer's with it and the checker's without, or the other way - agree, and draw the run
        the cell prints."""
        texts = TEXTS[:3] + ('mid thigh about 5 mm reflux up to 3 seconds with Valsalva ,',) + TEXTS[4:]
        rows = (ROWS[0], ('S4', dict(ROWS[1][1], reflux='reflux up to 3 seconds with Valsalva ,')), ROWS[2])
        heard = dict(HEARD)
        full, cut = 'up to 3 seconds with Valsalva ,', 'up to 3 seconds with Valsalva'
        for mark, said, drawn in ((full, full, cut), (',', ',', ''), (full, cut, cut), (cut, full, cut)):
            with self.subTest(mark=mark, heard=said):
                marks, heard[(1, 'reflux')] = dict(MARKS), said
                marks[(1, 'reflux')] = mark
                note = Note(marks=marks, heard=heard, texts=texts, rows=rows)
                evaluation = note.evaluate()
                self.assertEqual(bold_words(evaluation)[(1, 'reflux')], drawn)
                _, sentence = cell_of(evaluation, 1, 'reflux')
                self.assertEqual(evaluation.sentence_text(sentence), 'reflux up to 3 seconds with Valsalva')
                self.assertEqual(plain_view(evaluation), plain_view(note.evaluate(marks=False)))


    def test_runs_differing_by_a_mark_word_the_trim_keeps_or_past_the_cell_print_plain(self):
        """The comparison's trim moves a run's last word back over the cell's TRAILING words the trim drops, and nothing
        else: a lone ',' inside the cell, which prints, is a word of the run like any other - a writer's run ending
        before it and a checker's ending on it differ, and the cell prints plain; and a run that goes on past the cell's
        trailing ',' into a word the cell does not print (a record the loop never writes) differs too."""
        texts = TEXTS[:3] + ('mid thigh about 5 mm reflux up to 3 seconds , with Valsalva.',) + TEXTS[4:]
        rows = (ROWS[0], ('S4', dict(ROWS[1][1], reflux='reflux up to 3 seconds , with Valsalva.')), ROWS[2])
        marks, heard = dict(MARKS), dict(HEARD)
        marks[(1, 'reflux')], heard[(1, 'reflux')] = 'up to 3 seconds', 'up to 3 seconds ,'
        note = Note(marks=marks, heard=heard, texts=texts, rows=rows)
        self.assertEqual(note.found, [])
        evaluation = note.evaluate()
        self.assertEqual(bold_words(evaluation)[(1, 'reflux')], '')
        self.assertEqual(bold_words(evaluation)[(1, 'diameter')], 'about 5 mm')  # the control: its neighbour agrees
        heard[(1, 'reflux')] = 'up to 3 seconds'
        self.assertEqual(bold_words(Note(marks=marks, heard=heard, texts=texts, rows=rows).evaluate())[(1, 'reflux')],
                         'up to 3 seconds')  # and the same run heard alike prints bold
        # past the cell: the lone ',' at its end, then the next segment's first word
        texts = TEXTS[:3] + ('mid thigh about 5 mm reflux up to 3 seconds with Valsalva ,',) + TEXTS[4:]
        rows = (ROWS[0], ('S4', dict(ROWS[1][1], reflux='reflux up to 3 seconds with Valsalva ,')), ROWS[2])
        marks[(1, 'reflux')] = heard[(1, 'reflux')] = 'up to 3 seconds with Valsalva'
        note = Note(marks=marks, heard=heard, texts=texts, rows=rows)
        _, cell = cell_of(note.written, 1, 'reflux')
        first = note.runs[cell.id][0]
        for last, drawn in ((at(texts, 'S4', ',')[0], 'up to 3 seconds with Valsalva'),  # over the ',' alone: agrees
                            (at(texts, 'S5', 'Right')[0], '')):  # on into a word the cell does not print: differs
            with self.subTest(last=last):
                made = note.record(runs=dict(note.runs, **{cell.id: [first, last]}))
                self.assertEqual(bold_words(note.evaluate([('edit', 1, made)]))[(1, 'reflux')], drawn)


class TheWritersMarksReadTests(BoldCase):
    def test_the_writers_value_and_opener_read_by_the_reader_print_as_the_stored_marks_do(self):
        """The writer's answer as the schema asks it - each cell's `value` and each row's `opener`, {first, last} of its
        own labels, "" for none - read by the reader (dictation.note.schema.read_answer) stores the marks this module
        stores by hand, and prints the same bold; the reader's stored answer less them is today's, byte for byte."""
        raw = raw_of()
        for number, row in enumerate(raw['tables']['superficial']['rows']):
            for cell in row['cells']:
                words = MARKS.get((number, cell['column']))
                run = at(TEXTS, ROWS[number][0], words) if words and cell['column'] != 'vein' else []
                cell['value'] = {'first': tables.label(run[0]) if run else '', 'last': tables.label(run[-1]) if run else ''}
            opener = MARKS.get((number, 'vein'))
            run = at(TEXTS, ROWS[number][0], opener) if opener else []
            row['opener'] = {'first': tables.label(run[0]) if run else '', 'last': tables.label(run[-1]) if run else ''}
        read = aw.Draft(case_of('read marks'), raw=raw)
        note = Note()
        self.assertEqual(read.stored, note.draft.stored)  # what the reader stores is what this module stores
        self.assertEqual(bold_words(evaluate_draft(read, note.acts())), BOLD)
        plain = copy.deepcopy(read.stored)
        for item in row_items(plain):
            item.pop('opener_run', None)
            for sentence in item['sentences']:
                sentence.pop('value_run', None)
        self.assertEqual(schema.answer_sha256(plain), schema.answer_sha256(note.plain_draft.stored))


class AnInvalidMarkTests(BoldCase):
    """A missing or invalid mark prints the cell AS TODAY and opens NO item (D958)."""

    def test_a_mark_outside_its_cell_split_across_words_or_crossing_a_cell_is_ignored(self):
        texts = TEXTS[:3] + ('mid thigh about um 5 mm reflux up to 3 seconds with Valsalva.',) + TEXTS[4:]
        rows = (ROWS[0], ('S4', {'vein': 'mid thigh', 'diameter': 'about um 5 mm',
                                 'reflux': 'reflux up to 3 seconds with Valsalva.'}), ROWS[2])
        heard = dict(HEARD)
        heard[(1, 'diameter')] = 'about um 5 mm'
        cases = {
            'another cell\'s words': (0, 'diameter', 'with no reflux'),
            'another row\'s words': (0, 'diameter', ('6.4', 'mm')),  # labels resolved in row 2 below
            'crossing into the next cell': (0, 'diameter', ('6.4', 'with')),
            'first after last': (0, 'diameter', ('mm', '6.4')),
            'a label of no word of the dictation': (0, 'diameter', ('zzzz', 'zzzz')),
            'a word the writer set aside inside it (split across words)': (1, 'diameter', ('about', 'mm')),
        }
        aside = [{'segment': 'S4', 'tags': [tables.label(at(texts, 'S4', 'um')[0])], 'words': 'um', 'why': 'filler',
                  'kept_as': []}]
        raw = raw_of(texts, rows, set_aside=aside)
        raw['tables']['superficial']['rows'][1]['cells'][1] = {
            'column': 'diameter', 'text': 'about 5 mm', 'sources': [source(texts, 'S4', 'about'),
                                                                     source(texts, 'S4', '5 mm')]}
        base = Note(marks={}, heard=heard, raw=raw, texts=texts, rows=rows)
        today = base.evaluate(marks=False)
        self.assertTrue(today.readable, today.reason)
        _, cut = cell_of(today, 1, 'diameter')
        self.assertEqual(today.sentence_text(cut), 'about 5 mm')  # 'um' set aside inside it: one run (D796 (2))
        for name, (number, column, words) in cases.items():
            with self.subTest(name):
                if name == 'another row\'s words':
                    positions = at(texts, 'S5', '4 mm')
                    words = (tables.label(positions[0]), tables.label(positions[1]))
                elif isinstance(words, tuple) and name != 'a label of no word of the dictation':
                    segment = rows[number][0]
                    words = (tables.label(at(texts, segment, words[0])[0]), tables.label(at(texts, segment, words[1])[0]))
                elif not isinstance(words, tuple):
                    positions = at(texts, 'S3', words)
                    words = (tables.label(positions[0]), tables.label(positions[-1]))
                note = Note(marks={(number, column): words}, heard=heard, raw=raw, texts=texts, rows=rows)
                evaluation = note.evaluate()
                self.assertTrue(evaluation.readable, evaluation.reason)
                self.assertPlainAsToday(evaluation, today)
                # and with the checker's run made the mark itself: the cell's own check alone refuses it
                resolved = note.written._resolved(words)
                if resolved is not None:
                    _, cell = cell_of(note.written, number, column)
                    made = note.record(runs=dict(note.runs, **{cell.id: list(resolved)}))
                    agreed = note.evaluate([('edit', 1, made)])
                    self.assertPlainAsToday(agreed, base.evaluate([('edit', 1, made)], marks=False))

    def test_a_mark_the_stored_answer_holds_malformed_prints_plain_and_reads(self):
        """Only _stored_run decides here (the Dictation refutation's refute:false-green, LOW: malformed marks naming
        words outside every cell printed plain by the position rule whatever _stored_run accepted, so its guards were held
        by nothing): every malformed shape names labels INSIDE the marked cell - row 1's Diameter '6.4 mm' and the
        row's opener 'Left leg.' - and the record's run for the cell is the run a lenient reading of the shape would make
        (its first two labels; one label read as a one-word run), so each would print bold the moment _stored_run read
        it. The well-formed marks beside them, the controls, do print bold."""
        note = Note(marks={})
        today = note.evaluate(marks=False)
        _, cell = cell_of(note.written, 0, 'diameter')
        six, mm = at(TEXTS, 'S3', '6.4 mm')
        f, l = tables.label(six), tables.label(mm)
        f0, l0 = (tables.label(position) for position in at(TEXTS, 'S3', 'Left leg.'))

        def evaluated(value_run, opener_run, run):
            stored = copy.deepcopy(note.plain_draft.stored)
            items = row_items(stored)
            items[0]['opener_run'] = opener_run
            next(each for each in items[0]['sentences'] if each['column'] == 'diameter')['value_run'] = value_run
            record = note.record(runs=dict(note.runs, **{cell.id: list(run)}))
            return aw.Draft(case_of('malformed'), stored=stored).evaluate(note.acts(record=record))
        for value_run, opener_run, run, drawn in (([f, l], [f0, l0], (six, mm), ('6.4 mm', 'Left leg.')),
                                                  ([f, f], None, (six, six), ('6.4', ''))):
            with self.subTest(control=value_run):
                bold = bold_words(evaluated(value_run, opener_run, run))
                self.assertEqual((bold[(0, 'diameter')], bold[(0, 'vein')]), drawn)
        for value_run, opener_run, run in (([f, l, 'x'], [f0, l0, 'x'], (six, mm)), ([f, l, l], [f0, l0, l0], (six, mm)),
                                           ((f, l, 'x'), (f0, l0, 'x'), (six, mm)),
                                           ({'first': f, 'last': l}, {'first': f0, 'last': l0}, (six, mm)),
                                           ([f], [f0], (six, six)), ((f,), (f0,), (six, six)), (f, f0, (six, six)),
                                           ([f, 7], [f0, 7], (six, six)), ([f, ''], [f0, ''], (six, six)),
                                           (['', l], ['', l0], (mm, mm)), ([f, None], [f0, None], (six, six))):
            with self.subTest(bad=value_run):
                evaluation = evaluated(value_run, opener_run, run)
                self.assertTrue(evaluation.readable, evaluation.reason)
                self.assertPlainAsToday(evaluation, today)


class BothReadingsTests(BoldCase):
    """Where the table check read also marks, a cell prints plain wherever the two differ - and while the check is out,
    when it was not made, when it was read after an act, or when its record carries no run (release 4.4's)."""

    def test_a_checker_run_other_than_the_writers_mark_prints_the_cell_plain(self):
        heard = dict(HEARD)
        heard[(0, 'diameter')] = '6.4'  # the checker's value without its unit
        heard[(1, 'reflux')] = 'reflux up to 3 seconds with Valsalva.'  # the joining word in its value
        note = Note(heard=heard)
        self.assertEqual(note.found, [])  # still no dispute: a boundary is never a disagreement
        bold = bold_words(note.evaluate())
        self.assertEqual((bold[(0, 'diameter')], bold[(1, 'reflux')]), ('', ''))
        self.assertEqual(bold[(0, 'reflux')], BOLD[(0, 'reflux')])  # the cells that agree still print bold
        self.assertEqual(plain_view(note.evaluate()), plain_view(note.evaluate(marks=False)))

    def test_no_bold_value_while_the_check_is_out_not_made_read_after_an_act_or_without_runs(self):
        note = Note()
        today = note.evaluate(marks=False)
        _, cell = cell_of(today, 2, 'reflux')
        edited = note.draft.press([], {'op': 'edit', 'sentence': cell.id, 'text': 'no reflux seen'})
        cases = {
            'the check out': note.evaluate([], table_check='checking'),
            'no check': note.evaluate([]),
            'a check not made': note.evaluate([('edit', 1, note.record(state=labels.NOT_CHECKED))], table_check='ended'),
            'release 4.4\'s record, no runs': note.evaluate([('edit', 1, note.record(runs=None))]),
            'a record read after an act of his': note.evaluate(list(edited) + [('edit', 2, note.record())]),
        }
        self.assertTrue(cases['the check out'].table_checking)
        self.assertFalse(cases['a record read after an act of his'].table_check_first)
        for name, evaluation in cases.items():
            with self.subTest(name):
                self.assertTrue(evaluation.readable, evaluation.reason)
                values = {key: value for key, value in bold_words(evaluation).items() if key[1] != 'vein'}
                self.assertEqual(values, {key: '' for key in values})

    def test_a_disputed_or_repinned_cell_prints_plain(self):
        """The checker hears a value's SAME words at their other copy: a dispute of that cell. The referee's checker copy
        pins the cell to it (only the marks move: a repin), its writer's copy or unsure leave the dispute standing - in
        every case the cell prints plain, while the cells the two readings agree on keep their bold."""
        texts = TEXTS[:2] + ('Left leg. great saphenous vein at the junction 6.4 mm with no reflux beyond 0.5 seconds, '
                             '6.4 mm',) + TEXTS[3:]
        rows = (('S3', {'vein': 'Left leg. great saphenous vein at the junction', 'diameter': '6.4 mm',
                        'reflux': 'with no reflux beyond 0.5 seconds,'}),) + ROWS[1:]
        note = Note(texts=texts, rows=rows)
        self.assertEqual(note.found, [])
        self.assertEqual(bold_words(note.evaluate())[(0, 'diameter')], '6.4 mm')  # the control: both agree, bold
        checker = json.loads(checker_text(note.written, HEARD, texts, rows))
        second = at(texts, 'S3', '6.4 mm', nth=2)
        diameter = next(cell for cell in checker['tables']['superficial']['rows'][0]['cells']
                        if cell['column'] == 'diameter')
        diameter['tags'] = [tables.label(p) for p in second]
        note.heard = labels.read_check(json.dumps(checker), note.written.transcript, note.draft.template)
        self.assertTrue(note.heard.valid, note.heard.problem)
        note.found = labels.disputes(note.written, note.heard)
        note.runs = labels.value_runs(note.written, note.heard)
        self.assertEqual([dispute['column'] for dispute in note.found], ['diameter'])
        for answer in ('checker', 'writer', 'unsure'):
            with self.subTest(answer=answer):
                evaluation = note.evaluate([('edit', 1, note.record(answers=[answer]))])
                self.assertTrue(evaluation.readable, evaluation.reason)
                self.assertEqual(bold_words(evaluation)[(0, 'diameter')], '')
                self.assertEqual(bold_words(evaluation)[(0, 'reflux')], BOLD[(0, 'reflux')])
                self.assertFalse([item for item in evaluation.open if item.get('table_check')])  # same words: no item
        _, pinned = cell_of(note.evaluate([('edit', 1, note.record(answers=['checker']))]), 0, 'diameter')
        self.assertEqual(sorted(pinned.positions), second)  # the referee's copy pinned: only the marks moved

    def test_a_record_naming_a_dispute_of_the_cell_prints_it_plain_whatever_its_runs_say(self):
        """A record the dictation loop never writes - a dispute of the cell AND its checker run equal to the writer's mark
        (value_runs keeps a run only for a cell that agrees) - still prints the cell plain: a dispute alone is enough."""
        note = Note()
        _, cell = cell_of(note.written, 0, 'diameter')
        made = note.record()
        made['disputes'] = [{'sentence': cell.id, 'table': 'superficial', 'item': cell_of(note.written, 0, 'vein')[0].id,
                             'column': 'diameter', 'printed': sorted(cell.positions), 'heard': sorted(cell.positions),
                             'answer': 'writer'}]
        self.assertEqual(made['runs'][cell.id], [at(TEXTS, 'S3', '6.4 mm')[0], at(TEXTS, 'S3', '6.4 mm')[-1]])
        evaluation = note.evaluate([('edit', 1, made)])
        self.assertTrue(evaluation.readable, evaluation.reason)
        self.assertEqual(bold_words(evaluation)[(0, 'diameter')], '')
        self.assertEqual(bold_words(evaluation)[(0, 'reflux')], BOLD[(0, 'reflux')])

    def test_a_malformed_runs_drops_the_bold_only_never_the_record(self):
        note = Note()
        _, cell = cell_of(note.written, 0, 'diameter')
        size = len(note.written.transcript.words)
        for runs in ({cell.id: [3]}, {cell.id: [5, 2]}, {cell.id: [0, size]}, {cell.id: ['a', 'b']}, [1, 2], 'x',
                     {cell.id: [True, 3]}):
            with self.subTest(runs=runs):
                made = note.record(runs=None)
                made['runs'] = runs
                evaluation = note.evaluate([('edit', 1, made)])
                self.assertTrue(evaluation.readable, evaluation.reason)
                values = {key: value for key, value in bold_words(evaluation).items() if key[1] != 'vein'}
                self.assertEqual(values, {key: '' for key in values})
                self.assertEqual(evaluation.table_check['state'], checks.TABLE_CHECKED)  # the record stands
                self.assertEqual(checks._check_runs(runs, size), {})
                self.assertFalse([item for item in evaluation.open if item.get('table_check')])
        # one malformed entry beside good ones drops them all - never only the bad one
        made = note.record()
        made['runs'] = dict(made['runs'], s999=[5, 2])
        evaluation = note.evaluate([('edit', 1, made)])
        values = {key: value for key, value in bold_words(evaluation).items() if key[1] != 'vein'}
        self.assertEqual(values, {key: '' for key in values})

    def test_the_record_keeps_the_checkers_run_of_each_agreeing_value_cell_only(self):
        note = Note()
        values = {cell_of(note.written, number, column)[1].id for number in range(3) for column in ('diameter', 'reflux')}
        self.assertEqual(set(note.runs), values)  # every agreeing value cell, never a first column's
        self.assertEqual(note.runs[cell_of(note.written, 1, 'reflux')[1].id],
                         [at(TEXTS, 'S4', 'up to 3 seconds with Valsalva.')[0], at(TEXTS, 'S4', 'Valsalva.')[0]])
        record = note.record()
        self.assertEqual(record['runs'], {key: list(value) for key, value in note.runs.items()})
        self.assertNotIn('runs', labels.check_record(state=labels.CHECKED, job=7))  # none: no key (as release 4.4's)
        # a cell the checker heard in pieces ('no reflux 0.5 seconds,' without 'beyond') still agrees, and keeps no run
        pieces = labels.TableRead(True, '', tuple(
            (key, number, column, positions[:2] + positions[3:] if (number, column) == (0, 'reflux') else positions)
            for key, number, column, positions in note.heard.cells))
        self.assertEqual(labels.disputes(note.written, pieces), [])
        self.assertNotIn(cell_of(note.written, 0, 'reflux')[1].id, labels.value_runs(note.written, pieces))
        self.assertIn(cell_of(note.written, 0, 'diameter')[1].id, labels.value_runs(note.written, pieces))


class ActsTests(BoldCase):
    def test_edit_keep_as_your_own_and_type_it_print_plain_and_delete_the_row_takes_it_away(self):
        note = Note()
        evaluation = note.evaluate()
        row, cell = cell_of(evaluation, 0, 'diameter')
        edited = note.draft.press(note.acts(), {'op': 'edit', 'sentence': cell.id, 'text': 'it is 6.4 mm'})
        after = note.draft.evaluate(edited)
        self.assertEqual(after.sentence_text(cell_of(after, 0, 'diameter')[1]), 'it is 6.4 mm')
        self.assertEqual(bold_words(after)[(0, 'diameter')], '')  # his typed words print plain
        self.assertEqual(bold_words(after)[(0, 'reflux')], BOLD[(0, 'reflux')])
        deleted = note.draft.evaluate(note.draft.press(note.acts(), {'op': 'delete_item', 'item': row.id}))
        self.assertNotIn((2, 'vein'), bold_words(deleted))
        self.assertEqual(bold_words(deleted)[(1, 'vein')], 'Right leg.')  # the next row's opener still bold
        # Type it into an empty cell: his words, plain
        rows = (ROWS[0], ('S4', {'vein': 'mid thigh', 'diameter': 'about 5 mm'}), ROWS[2])
        partial = Note(rows=rows, heard={key: value for key, value in HEARD.items() if key != (1, 'reflux')},
                       marks={key: value for key, value in MARKS.items() if key != (1, 'reflux')})
        typed_row = cell_of(partial.written, 1, 'vein')[0]
        typed = partial.draft.evaluate(partial.draft.press(partial.acts(), {
            'op': 'type_cell', 'item': typed_row.id, 'column': 'reflux', 'text': 'up to 3 seconds'}))
        self.assertEqual(bold_words(typed)[(1, 'reflux')], '')
        self.assertEqual(bold_words(typed)[(1, 'diameter')], 'about 5 mm')
        # Keep as your own (a cell its labels do not pin: its N2 item's answer) prints his kept text plain
        raw = raw_of()
        raw['tables']['superficial']['rows'][0]['cells'][1]['sources'][0]['tags'] = ['zz', 'zz', 'zz', 'zz']
        unpinned = Note(raw=raw)
        _, lost = cell_of(unpinned.written, 0, 'diameter')
        kept = unpinned.draft.evaluate(unpinned.draft.press(unpinned.acts(), {'op': 'keep_own', 'sentence': lost.id}))
        self.assertEqual(bold_words(kept)[(0, 'diameter')], '')

    def test_leave_it_out_inside_the_run_prints_plain_and_keep_it_in_the_note_keeps_it_bold(self):
        """A word the writer set aside that the cell also prints (N6's used and set aside): Leave it out takes it out of
        the cell, so the run is broken and the cell prints plain; Keep it in the note keeps the run and its bold."""
        aside = [{'segment': 'S4', 'tags': [tables.label(at(TEXTS, 'S4', 'about')[0])], 'words': 'about',
                  'why': 'filler', 'kept_as': []}]
        note = Note(raw=raw_of(set_aside=aside))
        evaluation = note.evaluate()
        self.assertEqual(bold_words(evaluation)[(1, 'diameter')], 'about 5 mm')  # printed now: bold now
        entry = next(each for each in evaluation.entries if each.used)
        for choice, drawn, text in (('leave_out', '', '5 mm'), ('put_back', 'about 5 mm', 'about 5 mm')):
            with self.subTest(choice=choice):
                op = {'op': 'decide', 'start': entry.key[0], 'end': entry.key[1], 'choice': choice}
                after = note.draft.evaluate(note.draft.press(note.acts(), op, evaluation))
                self.assertEqual(after.sentence_text(cell_of(after, 1, 'diameter')[1]), text)
                self.assertEqual(bold_words(after)[(1, 'diameter')], drawn)

    def test_a_word_used_twice_inside_the_run_or_a_merged_cell_prints_plain(self):
        extra = {0: [{'column': 'reflux', 'text': 'mm', 'sources': [source(TEXTS, 'S3', 'mm')]}]}
        twice = Note(raw=raw_of(extra_cells=extra))
        evaluation = twice.evaluate()
        self.assertIn('used_twice', [item['kind'] for item in evaluation.open])
        self.assertEqual(bold_words(evaluation)[(0, 'diameter')], '')
        merged_raw = raw_of(rows=(('S3', {'vein': ROWS[0][1]['vein'], 'diameter': 'it is',
                                          'reflux': ROWS[0][1]['reflux']}),) + ROWS[1:],
                            extra_cells={0: [{'column': 'diameter', 'text': '6.4 mm',
                                              'sources': [source(TEXTS, 'S3', '6.4 mm')]}]})
        merged = Note(raw=merged_raw)
        evaluation = merged.evaluate()
        _, cell = cell_of(evaluation, 0, 'diameter')
        self.assertTrue(cell.merged)
        self.assertEqual(evaluation.sentence_text(cell), 'it is 6.4 mm')
        self.assertEqual(bold_words(evaluation)[(0, 'diameter')], '')


class SilentRecordTests(BoldCase):
    def test_a_record_that_makes_a_value_cell_bold_is_no_silent_record_and_the_revision_never_moves_back(self):
        note = Note()
        bold = note.evaluate()
        self.assertEqual(bold.silent_checks, 0)  # it changes what the page draws (D800 (2))
        self.assertEqual(note.evaluate([('edit', 1, note.record(runs=None))]).silent_checks, 1)  # 4.4's: silent
        self.assertEqual(note.evaluate(marks=False).silent_checks, 1)  # no mark: nothing changes, silent as before
        acted = note.acts()
        for number, column in [key for key, words in BOLD.items() if words and key[1] != 'vein']:
            _, cell = cell_of(note.draft.evaluate(acted), number, column)
            acted = note.draft.press(acted, {'op': 'edit', 'sentence': cell.id, 'text': 'typed over'})
        after = note.draft.evaluate(acted)
        self.assertEqual({key: value for key, value in bold_words(after).items() if key[1] != 'vein'},
                         {key: '' for key in BOLD if key[1] != 'vein'})  # every value cell typed over: none bold
        self.assertEqual(after.silent_checks, 0)  # the record still counted: the revision never moves back
        # a superseded record whose runs could make a cell bold is never counted silent
        superseded = note.evaluate([('edit', 1, note.record()), ('edit', 2, note.record(runs=None))])
        self.assertEqual(superseded.silent_checks, 1)
        both_plain = note.evaluate([('edit', 1, note.record(runs=None)), ('edit', 2, note.record(runs=None))])
        self.assertEqual(both_plain.silent_checks, 2)

    def test_a_superseded_record_whose_run_differs_from_a_mark_only_by_a_trailing_mark_word_is_never_silent(self):
        """The comparison's trim on a superseded record too (the Dictation refutation's refute:false-green, LOW): its
        run of a cell that differs from the writer's mark only by the cell's trailing lone ',' could make that cell bold,
        so it is never counted silent (fail-closed) - read before the claim, the rule there is the wider one: the same
        first word, and every word between the two last ones nothing but END_MARKS."""
        texts = TEXTS[:3] + ('mid thigh about 5 mm reflux up to 3 seconds with Valsalva ,',) + TEXTS[4:]
        rows = (ROWS[0], ('S4', dict(ROWS[1][1], reflux='reflux up to 3 seconds with Valsalva ,')), ROWS[2])
        marks, heard = dict(MARKS), dict(HEARD)
        marks[(1, 'reflux')], heard[(1, 'reflux')] = 'up to 3 seconds with Valsalva', 'up to 3 seconds with Valsalva ,'
        note = Note(marks=marks, heard=heard, texts=texts, rows=rows)
        _, cell = cell_of(note.written, 1, 'reflux')
        only = {cell.id: note.runs[cell.id]}  # the record's one run: the checker's, its trailing ',' included
        self.assertEqual(only[cell.id][-1], at(texts, 'S4', ',')[0])
        alone = note.evaluate([('edit', 1, note.record(runs=only))])
        self.assertEqual(bold_words(alone)[(1, 'reflux')], 'up to 3 seconds with Valsalva')  # it bolds as the latest
        self.assertEqual(alone.silent_checks, 0)
        superseded = note.evaluate([('edit', 1, note.record(runs=only)), ('edit', 2, note.record(runs=None))])
        self.assertEqual(superseded.silent_checks, 1)  # the later record alone is silent
        never = note.evaluate([('edit', 1, note.record(runs={cell.id: [only[cell.id][0], only[cell.id][1] - 2]})),
                               ('edit', 2, note.record(runs=None))])
        self.assertEqual(never.silent_checks, 2)  # the control: a run cut short by a word could bold nothing


class AFindingSaidAcrossTwoCellsTests(BoldCase):
    """The Dictation refutation's refute:clinical-text (MEDIUM): a "no" said once for the values of TWO cells - 'no
    dilation or reflux beyond 0.5 seconds', the writer's cells Diameter 'no dilation or' and Reflux 'reflux beyond 0.5
    seconds.' - leaves the Reflux cell's finding without its "no". Both readings can agree on its part (a word belongs to
    one cell, and the writer prints a word once), and no code can see a denial in a neighbouring cell without a word list
    (D568). So the writer is told, in MARK_RULES' one added sentence (prompt.py; pinned in
    tests/test_dictation_note_request.py), to point to nothing in such a cell: its empty mark prints the cell plain,
    while the cell holding the "no" and every other row keep their bold. The paid lab's N07 asks the writer itself."""
    TEXTS = ('Venous duplex of the right leg for reflux.',
             'The common femoral and femoral veins are compressible with no reflux.',
             'Right leg. small saphenous vein at the junction no dilation or reflux beyond 0.5 seconds.',
             'great saphenous vein at the junction 6.4 mm reflux 2 seconds.',
             'Reflux in the right great saphenous vein.')
    ROWS = (('S3', {'vein': 'Right leg. small saphenous vein at the junction', 'diameter': 'no dilation or',
                    'reflux': 'reflux beyond 0.5 seconds.'}),
            ('S4', {'vein': 'great saphenous vein at the junction', 'diameter': '6.4 mm', 'reflux': 'reflux 2 seconds.'}))
    HEARD = {(0, 'vein'): 'small saphenous vein at the junction', (0, 'diameter'): 'no dilation',
             (0, 'reflux'): 'reflux beyond 0.5 seconds.', (1, 'vein'): 'great saphenous vein at the junction',
             (1, 'diameter'): '6.4 mm', (1, 'reflux'): '2 seconds.'}
    # the writer as MARK_RULES now tells it: the Reflux cell of row 1 points to nothing (its "no" is in the Diameter cell)
    MARKS = {(0, 'vein'): 'Right leg.', (0, 'diameter'): 'no dilation', (1, 'diameter'): '6.4 mm',
             (1, 'reflux'): '2 seconds.'}

    def test_the_cell_whose_no_is_in_another_cell_points_to_nothing_and_prints_plain(self):
        note = Note(marks=self.MARKS, heard=self.HEARD, texts=self.TEXTS, rows=self.ROWS, name='across two cells')
        self.assertEqual(note.found, [])  # the two readings agree on every cell: no dispute, no item
        evaluation = note.evaluate()
        self.assertTrue(evaluation.readable, evaluation.reason)
        self.assertEqual(bold_words(evaluation), {(0, 'vein'): 'Right leg.', (0, 'diameter'): 'no dilation',
                                                  (0, 'reflux'): '', (1, 'vein'): '', (1, 'diameter'): '6.4 mm',
                                                  (1, 'reflux'): '2 seconds'})
        self.assertEqual(plain_view(evaluation), plain_view(note.evaluate(marks=False)))  # the words are today's
        # the hazard the sentence closes, which code alone cannot see (D568): the writer's part pointed to anyway prints
        # bold as abnormal reflux - so the writer's rule, and the paid lab's N07, are its guard
        pointed = dict(self.MARKS)
        pointed[(0, 'reflux')] = 'reflux beyond 0.5 seconds.'
        hazard = Note(marks=pointed, heard=self.HEARD, texts=self.TEXTS, rows=self.ROWS, name='across two cells').evaluate()
        self.assertEqual(bold_words(hazard)[(0, 'reflux')], 'reflux beyond 0.5 seconds')


def kinds(evaluation):
    return [item['kind'] for item in evaluation.open]


class PageCapTests(BoldCase):
    """compose._page_cap, compose.load's own page-cap step, held whole (the Dictation refutation's refute:false-green,
    LOW: the test of _plain_fits alone held nothing of the condition that decides the item - a mutant dropping the plain
    fallback passed it), lane R's page count (compose._over_cap) stood in for: the note over the cap only while it prints
    bold, over it either way, or within it. tests/test_dictation_table_check_signed.py's MarkedNoteSignedTests holds
    compose.load itself to the same three on a marked draft in the database."""

    def test_a_note_over_the_page_cap_only_because_of_its_bold_prints_plain_and_opens_no_item(self):
        evaluation = Note().evaluate()
        before = plain_view(evaluation)
        self.assertEqual(evaluation.strong_count, 8)
        with mock.patch.object(compose, '_over_cap', side_effect=lambda d, dr, ev, n, a: ev.strong_count > 0):
            compose._page_cap(None, None, evaluation, None, None)
        self.assertTrue(evaluation.marks_off)
        self.assertEqual(evaluation.strong_count, 0)
        self.assertEqual(bold_words(evaluation), {key: '' for key in BOLD})
        self.assertNotIn('too_long', kinds(evaluation))  # no item ever comes from a mark
        self.assertEqual(plain_view(evaluation), before)
        self.assertEqual(evaluation.sha256, hashlib.sha256(evaluation.text.encode('utf-8')).hexdigest())

    def test_a_note_over_the_cap_plain_too_prints_plain_and_opens_its_too_long_item(self):
        evaluation = Note().evaluate()
        with mock.patch.object(compose, '_over_cap', return_value=True):
            compose._page_cap(None, None, evaluation, None, None)
        self.assertEqual((evaluation.marks_off, evaluation.strong_count), (True, 0))
        self.assertEqual(kinds(evaluation).count('too_long'), 1)  # told before Sign
        # a note with no bold run over the cap: its item, and nothing to fall back to
        plain = Note().evaluate(marks=False)
        with mock.patch.object(compose, '_over_cap', return_value=True):
            compose._page_cap(None, None, plain, None, None)
        self.assertEqual(kinds(plain).count('too_long'), 1)
        self.assertFalse(plain.marks_off)

    def test_a_note_within_the_cap_keeps_its_bold_and_opens_nothing(self):
        evaluation = Note().evaluate()
        with mock.patch.object(compose, '_over_cap', return_value=False) as counted:
            compose._page_cap(None, None, evaluation, None, None)
        self.assertEqual(counted.call_count, 1)  # counted once, as it prints
        self.assertEqual((evaluation.marks_off, evaluation.strong_count), (False, 8))
        self.assertEqual(bold_words(evaluation), BOLD)
        self.assertNotIn('too_long', kinds(evaluation))

    def test_a_bold_word_wider_than_its_column_prints_plain_never_too_wide(self):
        width = note_pdf.cell_width(3, 1)
        from studio import physician_pdf
        word = next('W' * wide + 'i' * narrow for wide in range(1, 80) for narrow in range(12)
                    if note_pdf._word_width('W' * wide + 'i' * narrow, note_pdf.MIN_CELL_SIZE) <= width
                    < note_pdf._word_width('W' * wide + 'i' * narrow, note_pdf.MIN_CELL_SIZE, physician_pdf.BODY_SEMI))
        texts = TEXTS[:3] + (f'mid thigh about {word} reflux up to 3 seconds with Valsalva.',) + TEXTS[4:]
        rows = (ROWS[0], ('S4', dict(ROWS[1][1], diameter=f'about {word}')), ROWS[2])
        marks, heard = dict(MARKS), dict(HEARD)
        marks[(1, 'diameter')] = heard[(1, 'diameter')] = f'about {word}'
        note = Note(marks=marks, heard=heard, texts=texts, rows=rows)
        evaluation = note.evaluate()
        self.assertEqual(bold_words(evaluation)[(1, 'diameter')], '')
        self.assertNotIn('too_wide', [item['kind'] for item in evaluation.open])
        self.assertEqual(plain_view(evaluation), plain_view(note.evaluate(marks=False)))
        self.assertEqual(bold_words(evaluation)[(0, 'diameter')], '6.4 mm')


class RecordedDraftsTests(BoldCase):
    """Over every recorded draft (tests/dictation_round_cases.CASES, as the strict walk builds them): marks on every
    cell - each value cell's whole run, each first cell's first two words as an opener - with a CHECKED record whose runs
    are those marks change NO item, word, position or list entry; and with no mark, every draft prints as release 4.4
    printed it: no bold, its digest the shown text's own sha256."""

    def test_marks_open_no_item_and_change_no_printed_character_on_any_recorded_draft(self):
        seen = bolded = 0
        for name in sorted(rc.CASES):
            case = rc.CASES[name]
            try:
                draft = aw.Draft(case, mode='labelled')
            except Exception:  # noqa: BLE001 - a case the labelled writer's answer cannot carry (census.py's count)
                continue
            if not (checks.table_answer(draft.stored) and checks.labelled_answer(draft.stored)):
                continue
            written = draft.evaluate()
            if not written.readable:
                continue
            seen += 1
            stored, runs = copy.deepcopy(draft.stored), {}
            items = {item['id']: item for section in stored['sections'] for item in section['items']}
            sentences = {sentence['id']: sentence for item in items.values() for sentence in item['sentences']}
            for key in written.template.section_keys:
                columns = written.template.section[key]['columns']
                for item in written.sections[key]:
                    if not item.row:
                        continue
                    for sentence in item.sentences:
                        ordered = sorted(sentence.positions)
                        if not ordered or ordered != list(range(ordered[0], ordered[-1] + 1)):
                            continue
                        if sentence.column == columns[0][0]:
                            if len(ordered) > 2:
                                items[item.id]['opener_run'] = [tables.label(ordered[0]), tables.label(ordered[1])]
                        elif sentence.id in sentences:
                            sentences[sentence.id]['value_run'] = [tables.label(ordered[0]), tables.label(ordered[-1])]
                            runs[sentence.id] = [ordered[0], ordered[-1]]
            record = json.loads(json.dumps(labels.check_record(state=labels.CHECKED, job=7, runs=runs)))
            plain_record = json.loads(json.dumps(labels.check_record(state=labels.CHECKED, job=7)))
            marked_draft = aw.Draft(case, stored=stored)
            with self.subTest(name):
                for acts in ((), (('edit', 1, record),)):
                    evaluation = marked_draft.evaluate(acts)
                    today = draft.evaluate(acts if not acts else (('edit', 1, plain_record),))
                    self.assertEqual(evaluation.readable, today.readable)
                    if not today.readable:
                        continue
                    self.assertEqual(plain_view(evaluation), plain_view(today))
                    self.assertEqual(today.strong_count, 0)
                    self.assertEqual(today.sha256, hashlib.sha256(today.text.encode('utf-8')).hexdigest())
                    self.assertEqual(evaluation.sha256 == today.sha256, evaluation.strong_count == 0)
                    bolded += evaluation.strong_count
                    document_plain = None
                    try:
                        document_plain = note_document.build(today.composition, signature())
                    except note_document.NotPrintable:
                        pass
                    if document_plain is not None:
                        document = note_document.build(evaluation.composition, signature())
                        self.assertEqual(note_text.render(document), note_text.render(document_plain))
        self.assertGreater(seen, 20, 'the recorded labelled table drafts are read')
        self.assertGreater(bolded, 50, 'and their marks print bold')


class PageParityTests(BoldCase):
    """ONE fixture for the page and the server (tests/frontend/strong-tail.json): the review lane N serves for the marked
    draft, its runs and its signed digest. The server is held to it here; tests/frontend/dictation.test.cjs draws it and
    holds the page's read-back (drawnRuns) and its Sign's digest to it - so the page's tail and the server's cannot drift
    apart without one of the two failing."""

    def test_the_server_serves_and_signs_the_fixture_the_page_is_held_to(self):
        fixture = json.loads((Path(settings.BASE_DIR) / 'tests' / 'frontend' / 'strong-tail.json')
                             .read_text(encoding='utf-8'))
        evaluation = Note().evaluate()
        review = json.loads(json.dumps(evaluation.review()))
        self.assertEqual(fixture['review'], review)
        lines = note_text.shown_lines(evaluation.composition, strict=False)
        self.assertEqual(fixture['runs'], note_text.strong_runs(lines))
        self.assertEqual(len(fixture['runs']), 8)
        self.assertEqual(fixture['signed_sha256'], evaluation.sha256)
        self.assertEqual(fixture['signed_sha256'], review['shown_sha256'])
        self.assertEqual(fixture['signed_sha256'], hashlib.sha256(
            (review['shown_text'] + '\n\u0002' + json.dumps(fixture['runs'], separators=(',', ':'))).encode('utf-8'))
            .hexdigest())
        # the runs as the page draws them: each from a row line's cell, its column the cell's place in that line
        rows = {at: line for at, line in enumerate(review['lines']) if line['kind'] == 'row'}
        self.assertEqual(fixture['runs'], [[at, column, *cell['strong']] for at, line in rows.items()
                                           for column, cell in enumerate(line['cells']) if cell['strong']])


def _document_xml(data) -> str:
    import io
    import zipfile
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        return archive.read('word/document.xml').decode('utf-8')
