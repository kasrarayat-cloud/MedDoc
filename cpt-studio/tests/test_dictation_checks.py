"""The checks of a note draft (lane N; DS-23 as revision 5 shrinks and widens it; V1-D-20, V1-D-21, V1-D-26, V1-D-27).

Every test drives dictation.note.checks without the database, through tests.dictation_note_support.Session, which
validates each act on the state it would change exactly as the note route does. Each names the bad shape it fails on:
an exact section printing the writer's text or dropping a dictated "?" (N3); a word claimed twice or by nothing passing
unseen (N6); the list taken from the writer's `set_aside` instead of the transcript minus the printed words (N17); a
set-aside word printed or cleared without the doctor's own act (V1-D-20); Put it back offering one side only or
restoring more than the entry's own words; a held sentence changed; a correction treated as passive or without Keep
both (N7); a splice accepted (N15); a fact's words taken from another item, or not printed (N8); a misfit signable, or a
stored chosen id raised as one (N10, V1-D-21); V1-D-26's line without his choice; an invisible character printed (N11).

Table sections (lane B's B1, step T4; the lead's D777; tests/test_dictation_tables.py holds the rest): a table's cell
printed by N3 instead of BP-4's rule (its words joined by one space, nothing added); and every replayed draft without a
table composed or reviewed otherwise than release 4.2 did (BUILD-PLAN 5.1's identity pins).
"""
import copy
import hashlib
import itertools
import json
import random
import unicodedata
from collections import Counter

from django.test import SimpleTestCase

from dictation import library
from dictation.note import checks, schema
from tests import dictation_note_support as ns
from tests import dictation_table_support as tables
from tests import dictation_template_fixtures as fixtures

S = ns.sentence
src = ns.src


def listed_positions(evaluation):
    return [p for listed in evaluation.list_entries for p in listed['positions']]


class PartitionMixin:
    def assertPartition(self, evaluation):
        """N17: printed dictated positions and the list's positions partition the transcript's exactly; each listed
        position is in exactly one entry; every listed set-aside or unplaced word is decided or must-act; the page's
        list (review) equals the server's."""
        self.assertTrue(evaluation.readable, evaluation.reason)
        everything = set(range(len(evaluation.transcript.words)))
        printed = set(evaluation.printed)
        listed = listed_positions(evaluation)
        self.assertEqual(Counter(listed), Counter(set(listed)))  # each in exactly one entry
        self.assertEqual(printed | set(listed), everything)
        self.assertFalse(printed & set(listed))
        open_ids = {item['id'] for item in evaluation.open}
        for entry in evaluation.entries:
            if entry.listed or entry.used:
                self.assertTrue(entry.decision is not None or f'entry:{entry.id}' in open_ids, entry.id)
        review = evaluation.review()
        self.assertEqual(sorted(p for shown in review['not_in_note'] for p in shown['positions']), sorted(listed))
        marked = {word['position']: word for line in review['transcript'] for word in line['words']}
        for shown in review['not_in_note']:  # each listed word is struck through at its place, in its entry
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
                        self.assertEqual(sentence['text'], checks.print_words(words))


class WordsAndPrintingTests(SimpleTestCase):
    def test_keys_are_equal_for_nfc_and_nfd_input(self):
        rng = random.Random(1)
        pieces = ['e\u0301', '\u00e9', 'A\u030a', '\u00c5', 'n\u0303', 'o\u0308', 'K', '\u212a', '\u00b5', 'x', '.',
                  ',', '?', '"', '-', '%', '#', '\u2019']
        for _ in range(2000):
            word = ''.join(rng.choice(pieces) for _ in range(rng.randint(1, 5)))
            for form in ('NFC', 'NFD', 'NFKC'):
                if form == 'NFKC':
                    continue
                self.assertEqual(checks.word_key(unicodedata.normalize(form, word)), checks.word_key(word), word)

    def test_keys_strip_edge_punctuation_and_case_only(self):
        self.assertEqual(checks.word_key('No,'), 'no')
        self.assertEqual(checks.word_key('"malignant?"'), 'malignant')
        self.assertEqual(checks.word_key('80%'), '80')
        self.assertEqual(checks.word_key('#2'), '2')
        self.assertEqual(checks.word_key('%'), '')
        self.assertEqual(checks.word_key('5\u212a'), checks.word_key('5K'))      # the Kelvin sign is K in NFC
        # SPEC's case folding maps the micro sign to the Greek mu (CaseFolding.txt 00B5), so the keys are equal and
        # what prints is the transcript's own character either way
        self.assertEqual(checks.word_key('\u00b5g'), checks.word_key('\u03bcg'))

    def test_n3_changes_no_character_but_the_trimmed_end_the_first_letters_case_and_one_closing_period(self):
        """N3 after the trim (the lead's D957 and D958, release 4.5): of the words joined by one space only the marks
        , ; : . at the very END of the whole item go - a word that is nothing but them with its joining space - and then
        only the first character's case and at most one closing period change: so no printed sentence ends in , ; or :
        or in two of the marks, no letter or digit changes, and an item the trim leaves empty prints '' with no period.
        The trim is read here as characters (the joined words with END_MARKS and spaces stripped from their right),
        never through trim_end's own loop over words."""
        rng = random.Random(3)
        alphabet = ['a', 'B', 'polyp', '15', 'mm', '?', '%', '#2', 'malignant?', '80%', 'no,', '\u00e9t\u00e9', '.',
                    'ok.', 'why!', '(sigmoid)', 'stra\u00dfe', '\u01c6', 'pH', ',', ';', ':', 'knee,', 'knee,.', '2.1',
                    '.5', 'seconds:', 'a.m.', '...', 'wait\u2026', '2+.', '50%,', '"no",', '-5;', '5/6.', 'why!,']
        trimmed = emptied = 0
        for _ in range(5000):
            words = [rng.choice(alphabet) for _ in range(rng.randint(1, 6))]
            joined = ' '.join(words)
            core = joined.rstrip(checks.END_MARKS + ' ')
            printed = checks.print_words(words)
            trimmed += core != joined
            if not core:
                emptied += 1
                self.assertEqual(printed, '', words)
                continue
            if core[-1] in '?!':
                self.assertEqual(printed, printed[:len(core)], words)
            else:
                self.assertEqual(printed, printed[:len(core)] + '.', words)
            self.assertEqual(printed[1:len(core)], core[1:], words)
            self.assertIn(printed[0], (core[0], core[0].upper()), words)
            self.assertNotIn(printed[-1], ',;:', words)
            self.assertFalse(len(printed) > 1 and printed[-1] in checks.END_MARKS and printed[-2] in checks.END_MARKS,
                             words)
            self.assertEqual([ch for ch in printed[1:] if ch.isalnum()], [ch for ch in joined[1:] if ch.isalnum()],
                             words)
        self.assertGreater(trimmed, 1000, 'the alphabet exercises the trim')
        self.assertGreater(emptied, 10, 'and items it leaves empty')
        self.assertEqual(checks.print_words(['malignant?']), 'Malignant?')
        self.assertEqual(checks.print_words(['at', '80%']), 'At 80%.')
        self.assertEqual(checks.print_words(['polyp', '#2']), 'Polyp #2.')
        self.assertEqual(checks.print_words(['8', 'mm', 'polyp']), '8 mm polyp.')
        self.assertEqual(checks.print_words(['stra\u00dfe']), 'Stra\u00dfe.')

    def test_the_trim_takes_only_end_marks_off_the_very_end_of_a_whole_item(self):
        """D957/D958's cases (Fable's samples and the plan's edges): each item's words as a sentence (the trim, then N3's
        capital and one period) and as a cell (the trim, nothing added). Never at the start or inside, never any other
        mark; a lone mark word goes with its joining space; an item that is nothing but the marks prints nothing."""
        self.assertEqual(checks.END_MARKS, ',;:.')  # its own set: never TRAILING_MARKS, which reads copies
        cases = [  # (words, as a sentence, as a cell)
            (['knee,'], 'Knee.', 'knee'),
            (['knee,.'], 'Knee.', 'knee'),
            (['2.1', 'seconds,.'], '2.1 seconds.', '2.1 seconds'),
            (['.5', 'seconds,'], '.5 seconds.', '.5 seconds'),  # never at the start: '.5' keeps its point
            (['50%,'], '50%.', '50%'),
            (['2+.'], '2+.', '2+'),
            (['-5;'], '-5.', '-5'),
            (['5/6:'], '5/6.', '5/6'),
            (['"no",'], '"no".', '"no"'),  # a quote ends the trim
            (['(sigmoid).'], '(sigmoid).', '(sigmoid)'),
            (['left', 'knee', ','], 'Left knee.', 'left knee'),  # a lone ',' is a word: it goes with its space
            (['knee', '.'], 'Knee.', 'knee'),
            (['knee', ',', '.', ';', ':'], 'Knee.', 'knee'),
            (['no', ',', 'reflux'], 'No , reflux.', 'no , reflux'),  # never inside
            (['no,', 'reflux.'], 'No, reflux.', 'no, reflux'),
            ([',', '.'], '', ''),  # nothing but the marks: nothing printed, and no period
            (['.'], '', ''),
            ([','], '', ''),
            (['reflux?'], 'Reflux?', 'reflux?'),
            (['reflux?,'], 'Reflux?', 'reflux?'),  # '?' keeps, and ends the trim
            (['why!', ','], 'Why!', 'why!'),
            (['?'], '?', '?'),
            (['!'], '!', '!'),
            (['wait\u2026'], 'Wait\u2026.', 'wait\u2026'),  # the ellipsis character keeps (N3 then adds its period)
            (['wait...'], 'Wait.', 'wait'),  # three full stops are three marks
            (['at', '9', 'a.m.'], 'At 9 a.m.', 'at 9 a.m'),  # a cell loses an abbreviation's last full stop (D958)
            ([], '', ''),
        ]
        for words, sentence, cell in cases:
            with self.subTest(words=words):
                self.assertEqual(checks.print_words(words), sentence)
                self.assertEqual(checks.print_cell(words), cell)
                self.assertEqual(checks.print_cell(iter(words)), cell)  # words as _row_line and the card give them
                self.assertEqual(checks.print_words(iter(words)), sentence)
        self.assertEqual(checks.trim_end(['left', 'knee', ',']), ['left', 'knee'])
        self.assertEqual(checks.trim_end(word for word in ['a.', '.']), ['a'])
        self.assertEqual(checks.trim_end([',', ';']), [])

    def test_an_exact_section_prints_the_located_words_never_the_writers_text(self):
        raw = ns.answer({'procedure': [[S(src('S1', 'a 50 mm polyp'), text='A 15 mm polyp on the left.')]]})
        evaluation = ns.Session(raw, ['There was a 50 mm polyp on the right?']).evaluation()
        self.assertEqual(ns.texts_of(evaluation, 'procedure'), ['A 50 mm polyp.'])
        raw = ns.answer({'procedure': [[S(src('S1', 'a 50 mm polyp on the right?'))]]})
        evaluation = ns.Session(raw, ['There was a 50 mm polyp on the right?']).evaluation()
        self.assertEqual(ns.texts_of(evaluation, 'procedure'), ['A 50 mm polyp on the right?'])


class CellPrintingTests(SimpleTestCase):
    """BP-4 (the lead's D777), beside N3: a table's cell prints its located words joined by one space and nothing else -
    no capital added, no period added - while every other dictated sentence keeps N3's two changes. Both after the
    trim (the lead's D957 and D958, release 4.5): the marks , ; : . at the very end of the whole item go."""

    def test_a_cell_prints_its_words_trimmed_at_the_end_joined_by_one_space_and_nothing_else(self):
        """The trim read as characters - the words joined by one space with END_MARKS and spaces stripped from their
        right - never through trim_end's own loop: so no cell ends in , ; : or ., no letter or digit changes, and
        nothing but the end of the item is ever lost."""
        rng = random.Random(4)
        alphabet = ['a', 'B', 'polyp', '15', 'mm', '?', '%', '#2', 'malignant?', '80%', 'no,', '\u00e9t\u00e9', '.',
                    'ok.', 'why!', '(sigmoid)', 'stra\u00dfe', '\u01c6', 'pH', ',', ';', ':', 'knee,', 'knee,.', '2.1',
                    '.5', 'seconds:', 'a.m.', '...', 'wait\u2026', '2+.', '50%,', '"no",', '-5;', '5/6.', 'why!,']
        trimmed = 0
        for _ in range(5000):
            words = [rng.choice(alphabet) for _ in range(rng.randint(1, 6))]
            joined = ' '.join(words)
            printed = checks.print_cell(words)
            self.assertEqual(printed, joined.rstrip(checks.END_MARKS + ' '), words)
            self.assertTrue(joined.startswith(printed), words)
            self.assertFalse(printed.endswith(tuple(checks.END_MARKS)), words)
            self.assertEqual([ch for ch in printed if ch.isalnum()], [ch for ch in joined if ch.isalnum()], words)
            trimmed += printed != joined
        self.assertGreater(trimmed, 1000, 'the alphabet exercises the trim')
        self.assertEqual(checks.print_cell(['six', 'millimeters']), 'six millimeters')
        self.assertEqual(checks.print_cell(['no', 'reflux.']), 'no reflux')  # D957/D958: was 'no reflux.'
        self.assertEqual(checks.print_cell(['\u01c6']), '\u01c6')  # a lower-case letter whose capital is one character
        self.assertEqual(checks.print_cell([]), '')

    def test_in_one_draft_each_cell_prints_by_the_cell_rule_and_every_other_sentence_by_n3(self):
        evaluation = tables.TableSession().evaluation()
        self.assertTrue(evaluation.readable, evaluation.reason)
        printed = {}
        for key in evaluation.template.section_keys:
            for item in evaluation.sections[key]:
                for sentence in item.sentences:
                    words = [evaluation.transcript.words[p].text for p in sorted(sentence.positions)]
                    rule = checks.print_cell if sentence.column else checks.print_words
                    self.assertEqual(evaluation.sentence_text(sentence), rule(words), sentence.id)
                    printed[(key, sentence.column)] = printed.get((key, sentence.column), []) + [
                        evaluation.sentence_text(sentence)]
        self.assertEqual(printed[('superficial', 'diameter')], ['six millimeters', 'five millimeters'])
        self.assertEqual(printed[('superficial', 'vein')], ['Great saphenous vein at the junction', 'Mid thigh'])
        self.assertEqual(printed[('deep', '')],
                         ['The common femoral and femoral veins are compressible with no reflux.'])

    def test_a_table_draft_with_dictated_end_marks_prints_each_cell_and_sentence_trimmed_by_every_reader(self):
        """D957/D958 in one labelled draft, with the plan's edges: values said with trailing commas and ',.', a lone ','
        and lone ';' and '.' words after a value, and a perforator's Reflux cell that is nothing but a lone ',' and '.'
        - that cell prints nothing, so its part is dropped and the row still composes, while its words stay printed by
        it (never on the list); a sentence ending ',' prints one period; and each row's line as _row_line reads it (the
        parked readers' copy) is the composed one - every reader of a printed cell has the one trim."""
        texts = ('Venous duplex of the right leg for reflux.',
                 'Um, the common femoral and femoral veins are compressible with no reflux.',
                 'Great saphenous vein at the junction, six millimeters, with reflux of 2.1 seconds,.',
                 'Mid thigh, .5 millimeters , no reflux ; .',
                 'The small saphenous vein is not dilated,',
                 'Perforator at the mid calf, three millimeters, , .',
                 'Reflux in the great saphenous vein.')
        cell = tables.cell
        raw = tables.tag(tables.table_answer(
            facts=[tables.fact('legs', 'dictated', ('S1', 'right leg')), tables.fact('extent', 'not_dictated'),
                   tables.fact('reflux_position', 'not_dictated'),
                   tables.fact('reflux_times', 'dictated', ('S3', 'reflux of 2.1 seconds,.')),
                   tables.fact('diameters', 'dictated', ('S3', 'six millimeters,')),
                   tables.fact('clot_notified', 'not_dictated')],
            tables={'superficial': {'rows': [
                {'cells': [cell('vein', 'S3', 'Great saphenous vein at the junction,'),
                           cell('diameter', 'S3', 'six millimeters,'), cell('reflux', 'S3', 'with reflux of 2.1 seconds,.')]},
                {'cells': [cell('vein', 'S4', 'Mid thigh,'), cell('diameter', 'S4', '.5 millimeters ,'),
                           cell('reflux', 'S4', 'no reflux ; .')]}]},
                'perforators': {'rows': [
                    {'cells': [cell('perforator', 'S6', 'Perforator at the mid calf,'),
                               cell('diameter', 'S6', 'three millimeters,'), cell('reflux', 'S6', ', .')]}]}}), texts)
        evaluation = tables.TableSession(raw, texts).evaluation()
        self.assertTrue(evaluation.readable, evaluation.reason)
        self.assertTrue(evaluation.labelled)
        self.assertFalse({'not_found', 'joined', 'unprintable', 'too_wide'} & {item['kind'] for item in evaluation.open})
        cells = {(key, number, sentence.column): evaluation.sentence_text(sentence)
                 for key in ('superficial', 'perforators')
                 for number, item in enumerate((each for each in evaluation.sections[key] if each.row), 1)
                 for sentence in item.sentences}
        self.assertEqual(cells, {
            ('superficial', 1, 'vein'): 'Great saphenous vein at the junction',
            ('superficial', 1, 'diameter'): 'six millimeters',
            ('superficial', 1, 'reflux'): 'with reflux of 2.1 seconds',
            ('superficial', 2, 'vein'): 'Mid thigh',
            ('superficial', 2, 'diameter'): '.5 millimeters',  # its leading point kept
            ('superficial', 2, 'reflux'): 'no reflux',
            ('perforators', 1, 'perforator'): 'Perforator at the mid calf',
            ('perforators', 1, 'diameter'): 'three millimeters',
            ('perforators', 1, 'reflux'): ''})
        rows = ['Vein and segment: Great saphenous vein at the junction; Diameter: six millimeters; Reflux: with reflux of '
                '2.1 seconds',
                'Vein and segment: Mid thigh; Diameter: .5 millimeters; Reflux: no reflux',
                'Perforator and site: Perforator at the mid calf; Diameter: three millimeters']
        self.assertEqual(checks.printed_lines(evaluation.composition), [
            'Venous duplex of the right leg for reflux.',
            'The common femoral and femoral veins are compressible with no reflux.', rows[0], rows[1],
            'The small saphenous vein is not dilated.', rows[2], 'Reflux in the great saphenous vein.'])
        self.assertNotIn(',.', evaluation.text)
        review = evaluation.review()
        lines = [line for line in review['lines'] if line['kind'] == 'row']
        self.assertEqual([line['text'] for line in lines], rows)
        self.assertEqual([each['text'] for each in lines[2]['cells']], ['Perforator at the mid calf', 'three millimeters',
                                                                        ''])
        for line in lines:  # the parked readers' copy of a row line (_row_line) is the composed line
            key, _, item = evaluation.find_item(line['item'])
            self.assertEqual(evaluation._row_line(evaluation.template.section[key], item), line['text'])
        marks = next(sentence for sentence in next(each for each in evaluation.sections['perforators'] if each.row)
                     .sentences if sentence.column == 'reflux')
        self.assertEqual([evaluation.transcript.words[p].text for p in sorted(marks.positions)], [',', '.'])
        listed = set(listed_positions(evaluation))
        self.assertTrue(all(position in evaluation.printed for position in marks.positions), 'printed by its cell')
        self.assertFalse(marks.positions & listed, 'and on no list')
        self.assertEqual(set(evaluation.printed) | listed, set(range(len(evaluation.transcript.words))))
        self.assertFalse(set(evaluation.printed) & listed)
        for key in evaluation.template.section_keys:  # no letter or digit of a dictated item ever changes
            for item in evaluation.sections[key]:
                for sentence in item.sentences:
                    words = ' '.join(evaluation.transcript.words[p].text for p in sorted(sentence.positions))
                    self.assertEqual([ch.casefold() for ch in evaluation.sentence_text(sentence) if ch.isalnum()],
                                     [ch.casefold() for ch in words if ch.isalnum()], sentence.id)


# Release 4.4's replay of a type_cell, pinned from its source (c17aba6df, dictation/note/checks.py, Evaluation._apply_edit's
# TYPE_CELL arm: `if cell is not None and self.sentence_text(cell): raise Unreadable('replay')`, its print_cell the words
# joined by one space, UNTRIMMED): whether it applies ``op`` to the draft as ``evaluation`` holds it before the act - an
# edit is replayed by its sentence's id there exactly as here. The end-to-end proof under c17aba6df's own code, read from
# git objects into memory, is the build's probe (r45-build edits/refute-dict/probe_r44_type_it.py).
def release_4_4_replays(evaluation, op) -> bool:
    if not isinstance(op, dict) or op.get('op') != checks.TYPE_CELL:
        return True
    found = evaluation.find_item(op.get('item'))
    cell = next((each for each in found[2].sentences if each.column == op.get('column')), None) if found else None
    if cell is None:
        return True
    if cell.kind == checks.TYPED:
        return not cell.text
    return not ' '.join(evaluation.transcript.words[p].text for p in sorted(cell.positions))


class TypeItOnACellTheTrimEmptiesTests(SimpleTestCase):
    """The Dictation refutation's refute:clinical-text and refute:identity (LOW): a dictated cell made only of marks the
    trim takes (a lone ',' and '.': D957/D958) prints nothing, so the page offers Type it - and release 4.4, which prints
    those marks, ends its replay on a type_cell into a cell that prints anything. After a switch-back the draft holding
    his typed value - and every act of his on it - could not be shown or signed. His words there are now stored as an
    EDIT of that cell, which both releases replay by its id, the same act this release replayed Type it as; a column
    with no cell keeps type_cell; a cell that prints words still refuses Type it; and a held cell refuses it, as its
    Edit is refused."""
    TEXTS = ('Venous duplex of the right leg for reflux.',
             'Um, the common femoral and femoral veins are compressible with no reflux.',
             'Great saphenous vein at the junction, six millimeters, with reflux of 2.1 seconds,.',
             'Mid thigh, .5 millimeters , no reflux ; .',
             'The small saphenous vein is not dilated,',
             'Perforator at the mid calf, three millimeters, , .',
             'Reflux in the great saphenous vein.')

    def session(self, set_aside=()):
        cell = tables.cell
        raw = tables.tag(tables.table_answer(
            facts=[tables.fact('legs', 'dictated', ('S1', 'right leg')), tables.fact('extent', 'not_dictated'),
                   tables.fact('reflux_position', 'not_dictated'),
                   tables.fact('reflux_times', 'dictated', ('S3', 'reflux of 2.1 seconds,.')),
                   tables.fact('diameters', 'dictated', ('S3', 'six millimeters,')),
                   tables.fact('clot_notified', 'not_dictated')],
            set_aside=[{'segment': 'S2', 'words': 'Um,', 'why': 'filler', 'kept_as': []}] + list(set_aside),
            tables={'superficial': {'rows': [
                {'cells': [cell('vein', 'S3', 'Great saphenous vein at the junction,'),
                           cell('diameter', 'S3', 'six millimeters,'), cell('reflux', 'S3', 'with reflux of 2.1 seconds,.')]},
                {'cells': [cell('vein', 'S4', 'Mid thigh,'), cell('diameter', 'S4', '.5 millimeters ,'),
                           cell('reflux', 'S4', 'no reflux ; .')]}]},
                'perforators': {'rows': [
                    {'cells': [cell('perforator', 'S6', 'Perforator at the mid calf,'),
                               cell('diameter', 'S6', 'three millimeters,'), cell('reflux', 'S6', ', .')]}]}}), self.TEXTS)
        return tables.TableSession(raw, self.TEXTS)

    def perforator(self, evaluation, column):
        row = next(item for item in evaluation.sections['perforators'] if item.row)
        return row, next((each for each in row.sentences if each.column == column), None)

    def test_his_words_into_a_cell_the_trim_empties_are_an_edit_of_that_cell_which_release_4_4_replays(self):
        session = self.session()
        before = session.evaluation()
        self.assertTrue(before.readable, before.reason)
        row, cell = self.perforator(before, 'reflux')
        self.assertEqual([before.transcript.words[p].text for p in sorted(cell.positions)], [',', '.'])
        self.assertEqual(before.sentence_text(cell), '')  # the trim empties it: the page offers Type it
        typed = {'op': 'type_cell', 'item': row.id, 'column': 'reflux', 'text': '1.2 seconds'}
        self.assertFalse(release_4_4_replays(before, typed))  # the shape release 4.4's replay ends on
        after = session.do(dict(typed))
        self.assertEqual(session.acts, [('edit', 1, {'op': 'edit', 'sentence': cell.id, 'text': '1.2 seconds',
                                                     'claim': checks.TABLE_CLAIM})])
        self.assertTrue(release_4_4_replays(before, session.acts[0][2]))
        self.assertTrue(after.readable, after.reason)
        _, _, made = after.find_sentence(cell.id)
        self.assertEqual((made.kind, after.sentence_text(made)), (checks.TYPED, '1.2 seconds'))
        self.assertIn('Perforator and site: Perforator at the mid calf; Diameter: three millimeters; Reflux: 1.2 seconds',
                      checks.printed_lines(after.composition))
        # this release reads the stored edit exactly as it read the type_cell it stood for: the same note, list and items
        as_type_cell = checks.evaluate(session.template, session.answer, ns.segs(*session.texts),
                                       acts=[('edit', 1, dict(typed, claim=checks.TABLE_CLAIM))], typed=session.typed,
                                       name_to_print=session.name, username=session.username,
                                       other_templates=session.others, practice_name=session.practice)
        self.assertTrue(as_type_cell.readable, as_type_cell.reason)
        for view in (lambda e: e.text, lambda e: e.sha256, lambda e: sorted(e.printed.items()),
                     lambda e: [(listed['key'], tuple(listed['positions'])) for listed in e.list_entries],
                     lambda e: sorted(json.dumps(item, sort_keys=True, default=str) for item in e.open)):
            self.assertEqual(view(after), view(as_type_cell))

    def test_a_column_with_no_cell_keeps_type_cell_and_a_cell_that_prints_words_still_refuses_type_it(self):
        session = self.session()
        row, diameter = self.perforator(session.evaluation(), 'diameter')
        self.assertEqual(session.refused({'op': 'type_cell', 'item': row.id, 'column': 'diameter', 'text': '3 mm'}),
                         'choice')  # 'three millimeters' prints: its own Edit changes it
        session.do({'op': 'delete', 'sentence': diameter.id})
        session.do({'op': 'type_cell', 'item': row.id, 'column': 'diameter', 'text': '3 mm'})
        self.assertEqual(session.acts[-1], ('edit', 2, {'op': checks.TYPE_CELL, 'item': row.id, 'column': 'diameter',
                                                        'text': '3 mm', 'claim': checks.TABLE_CLAIM}))

    def test_a_held_cell_the_trim_empties_refuses_type_it_as_its_edit_is_refused(self):
        aside = {'segment': 'S6', 'words': ',', 'why': 'other', 'kept_as': []}  # the cell's lone ',' set aside too
        session = self.session(set_aside=[aside])
        before = session.evaluation()
        self.assertTrue(before.readable, before.reason)
        row, cell = self.perforator(before, 'reflux')
        self.assertTrue(before.holds.get(cell.id), 'its own word is a used entry undecided')
        self.assertEqual(session.refused({'op': 'edit', 'sentence': cell.id, 'text': '1.2 seconds'}), 'held')
        self.assertEqual(session.refused({'op': 'type_cell', 'item': row.id, 'column': 'reflux', 'text': '1.2 seconds'}),
                         'held')


class CensusTests(PartitionMixin, SimpleTestCase):
    """Every claim pattern over segments of up to four words from {a, b}, with repeats: each word claimed by sentence
    one, sentence two, a set-aside entry, or nothing, each label's runs its sources (DS-23's census)."""

    def test_census_of_the_accounting(self):
        cases = 0
        for size in range(1, 5):
            for words in itertools.product('ab', repeat=size):
                text = ' '.join(words)
                for pattern in itertools.product(('s1', 's2', 'set', '-'), repeat=size):
                    runs = []
                    for index, label in enumerate(pattern):
                        if runs and runs[-1][0] == label and runs[-1][2] == index:
                            runs[-1][2] = index + 1
                        else:
                            runs.append([label, index, index + 1])
                    sources = {label: [src('S1', ' '.join(words[a:b])) for (each, a, b) in runs if each == label]
                               for label in ('s1', 's2')}
                    sentences = [S(*sources[label]) for label in ('s1', 's2') if sources[label]]
                    sections = {'findings': [sentences]} if sentences else {}
                    set_aside = [ns.aside('S1', ' '.join(words[a:b])) for (each, a, b) in runs if each == 'set']
                    evaluation = ns.Session(ns.answer(sections, set_aside=set_aside), [text]).evaluation()
                    self.assertPartition(evaluation)
                    for sentence in evaluation.dictated():  # every located run carries exactly the cited keys
                        for run, source in zip(sentence.sources, sentence.raw_sources):
                            self.assertEqual([evaluation.transcript.words[p].key for p in run],
                                             [checks.word_key(word) for word in source['words'].split()])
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
                        set_aside_claims = claims.get(p, []).count('a')
                        if p not in evaluation.printed:
                            self.assertTrue(set_aside_claims or p in unplaced, (text, pattern, p))
                    cases += 1
        self.assertEqual(cases, sum(2 ** n * 4 ** n for n in range(1, 5)))

    def test_a_unique_run_claims_first_so_a_correct_partition_is_claimed_once(self):
        """Pass one of the fixed order: a source that occurs once claims it before any repeated source picks."""
        raw = ns.answer({'findings': [[S(src('S1', 'a'))], [S(src('S1', 'a b'))]]})
        evaluation = ns.Session(raw, ['a b a']).evaluation()
        self.assertEqual(evaluation.printed, {0: ['s2'], 1: ['s2'], 2: ['s1']})
        self.assertNotIn('used_twice', ns.open_kinds(evaluation))


class N15Tests(PartitionMixin, SimpleTestCase):
    def test_n15_accepts_exactly_the_single_runs(self):
        """Over generated placements in one segment of distinct words: a sentence is "joined from two places" exactly
        when another sentence prints a word between its first and last word, or its sources come out of order."""
        rng = random.Random(15)
        words = ['w0', 'w1', 'w2', 'w3', 'w4', 'w5', 'w6']
        for _ in range(1500):
            owner = [rng.choice(['A', 'B', 'set', '-']) for _ in words]
            runs = []
            for index, label in enumerate(owner):
                if runs and runs[-1][0] == label and runs[-1][2] == index:
                    runs[-1][2] = index + 1
                else:
                    runs.append([label, index, index + 1])
            a_runs = [(a, b) for (label, a, b) in runs if label == 'A']
            if not a_runs:
                continue
            reversed_order = rng.random() < 0.2 and len(a_runs) > 1
            a_sources = [src('S1', ' '.join(words[a:b])) for (a, b) in (a_runs[::-1] if reversed_order else a_runs)]
            b_sources = [src('S1', ' '.join(words[a:b])) for (label, a, b) in runs if label == 'B']
            sentences = [S(*a_sources)] + ([S(*b_sources)] if b_sources else [])
            set_aside = [ns.aside('S1', ' '.join(words[a:b])) for (label, a, b) in runs if label == 'set']
            evaluation = ns.Session(ns.answer({'findings': [sentences]}, set_aside=set_aside),
                                    [' '.join(words)]).evaluation()
            a_positions = [i for i, label in enumerate(owner) if label == 'A']
            between_b = any(owner[i] == 'B' for i in range(a_positions[0], a_positions[-1] + 1))
            expected = between_b or reversed_order
            joined = any(item['kind'] == 'joined' and item['sentence'] == 's1' for item in evaluation.open)
            self.assertEqual(joined, expected, (owner, reversed_order))
            self.assertPartition(evaluation)


class ListPlantTests(PartitionMixin, SimpleTestCase):
    """V1-D-20's plants (REV5:575-589): each needs one act of the doctor's, and prints only what he chose."""

    def session(self, sections, texts, set_aside=()):
        return ns.Session(ns.answer(sections, set_aside=set_aside), texts)

    def test_no_set_aside_inside_a_sentence(self):
        session = self.session({'procedure': [[S(src('S1', 'There was'), src('S1', 'perforation.'))]]},
                               ['There was no perforation.'], [ns.aside('S1', 'no')])
        evaluation = session.evaluation()
        self.assertEqual(ns.texts_of(evaluation, 'procedure'), ['There was perforation.'])
        entry = ns.entry(evaluation, 2, 3)
        self.assertEqual((entry.reason, entry.listed, entry.offers), ('filler', [2], ['s1']))
        self.assertIn('entry:2:3', [item['id'] for item in evaluation.open])
        self.assertFalse(evaluation.can_sign())
        self.assertPartition(evaluation)
        put_back = self.session({'procedure': [[S(src('S1', 'There was'), src('S1', 'perforation.'))]]},
                                ['There was no perforation.'], [ns.aside('S1', 'no')])
        after = put_back.do({'op': 'decide', 'start': 2, 'end': 3, 'choice': 'put_back', 'sentence': 's1'})
        self.assertEqual(ns.texts_of(after, 'procedure'), ['There was no perforation.'])
        self.assertTrue(after.can_sign())
        left = session.do({'op': 'decide', 'start': 2, 'end': 3, 'choice': 'leave_out'})
        self.assertEqual(ns.texts_of(left, 'procedure'), ['There was perforation.'])
        self.assertTrue(left.can_sign())  # his own act: it stays on the list, decided
        self.assertEqual(left.review()['not_in_note'][0]['decision'], 'leave_out')
        self.assertPartition(left)

    def test_no_set_aside_at_a_sentences_start(self):
        session = self.session({'procedure': [[S(src('S1', 'polyps were seen.'))]]}, ['No polyps were seen.'],
                               [ns.aside('S1', 'No')])
        evaluation = session.evaluation()
        self.assertEqual(ns.texts_of(evaluation, 'procedure'), ['Polyps were seen.'])
        self.assertEqual(ns.entry(evaluation, 0, 1).offers, ['s1'])
        after = session.do({'op': 'decide', 'start': 0, 'end': 1, 'choice': 'put_back', 'sentence': 's1'})
        self.assertEqual(ns.texts_of(after, 'procedure'), ['No polyps were seen.'])

    def test_a_count_word(self):
        session = self.session({'findings': [[S(src('S1', 'polyps were removed.'))]]}, ['Three polyps were removed.'],
                               [ns.aside('S1', 'Three', why='other')])
        evaluation = session.evaluation()
        self.assertEqual(ns.texts_of(evaluation, 'findings'), ['1. Polyps were removed.'])
        self.assertFalse(evaluation.can_sign())
        after = session.do({'op': 'decide', 'start': 0, 'end': 1, 'choice': 'put_back', 'sentence': 's1'})
        self.assertEqual(ns.texts_of(after, 'findings'), ['1. Three polyps were removed.'])

    def test_a_splice_whose_gap_is_set_aside(self):
        text = 'A polyp in the sigmoid colon was removed and a polyp in the rectum was biopsied.'
        session = self.session({'findings': [[S(src('S1', 'A polyp in the sigmoid colon'), src('S1', 'was biopsied.'))]]},
                               [text], [ns.aside('S1', 'was removed and a polyp in the rectum', why='other')])
        evaluation = session.evaluation()
        self.assertEqual(ns.texts_of(evaluation, 'findings'), ['1. A polyp in the sigmoid colon was biopsied.'])
        self.assertNotIn('joined', ns.open_kinds(evaluation))  # N15 skips set-aside words ...
        self.assertIn('entry', ns.open_kinds(evaluation))      # ... so the gap is one act of his
        self.assertEqual(evaluation.holds, {'s1': ['6:14']})
        after = session.do({'op': 'decide', 'start': 6, 'end': 14, 'choice': 'put_back', 'sentence': 's1'})
        self.assertEqual(ns.texts_of(after, 'findings'), ['1. ' + text])

    def test_an_organ_said_on_its_own(self):
        session = self.session({'findings': [[S(src('S1', 'The esophagus was examined.'))],
                                             [S(src('S3', 'Normal.'))]]},
                               ['The esophagus was examined.', 'Stomach.', 'Normal.'],
                               [ns.aside('S2', 'Stomach.', why='other')])
        evaluation = session.evaluation()
        entry = ns.entry(evaluation, 4, 5)
        self.assertEqual(entry.offers, ['s1', 's2'])  # both neighbours, neither preselected
        self.assertEqual(session.refused({'op': 'decide', 'start': 4, 'end': 5, 'choice': 'put_back'}), 'choice')
        after = session.do({'op': 'decide', 'start': 4, 'end': 5, 'choice': 'put_back', 'sentence': 's2'})
        self.assertEqual(ns.texts_of(after, 'findings'), ['1. The esophagus was examined.', '2. Stomach. Normal.'])
        self.assertPartition(after)

    def test_no_um_polyps_as_two_entries_alone_and_after_a_spoken_period_and_as_one_entry(self):
        two = self.session({'findings': [[S(src('S1', 'polyps were seen.'))]]}, ['No, um, polyps were seen.'],
                           [ns.aside('S1', 'No,'), ns.aside('S1', 'um,')])
        evaluation = two.evaluation()
        self.assertEqual([entry.key for entry in evaluation.entries if entry.listed], [(0, 1), (1, 2)])
        self.assertEqual(len([item for item in evaluation.open if item['kind'] == 'entry']), 2)
        after = two.do({'op': 'decide', 'start': 0, 'end': 1, 'choice': 'put_back', 'sentence': 's1'})
        self.assertEqual(ns.texts_of(after, 'findings'), ['1. No, polyps were seen.'])  # "um," stays out
        self.assertFalse(after.can_sign())
        after = two.do({'op': 'decide', 'start': 1, 'end': 2, 'choice': 'leave_out'})
        self.assertTrue(after.can_sign())
        self.assertPartition(after)

        period = self.session({'procedure': [[S(src('S1', 'The cecum was reached'))]],
                               'findings': [[S(src('S2', 'polyps were seen.'))]]},
                              ['The cecum was reached period.', 'No, um, polyps were seen.'],
                              [ns.aside('S1', 'period.', why='spoken_command'), ns.aside('S2', 'No,'),
                               ns.aside('S2', 'um,')])
        evaluation = period.evaluation()
        self.assertEqual(ns.entry(evaluation, 5, 6).offers, ['s1', 's2'])
        after = period.do({'op': 'decide', 'start': 5, 'end': 6, 'choice': 'put_back', 'sentence': 's2'})
        self.assertEqual(ns.texts_of(after, 'findings'), ['1. No, polyps were seen.'])
        self.assertEqual(ns.texts_of(after, 'procedure'), ['The cecum was reached.'])

        one = self.session({'findings': [[S(src('S1', 'polyps were seen.'))]]}, ['No, um, polyps were seen.'],
                           [ns.aside('S1', 'No, um,')])
        evaluation = one.evaluation()
        self.assertEqual([entry.key for entry in evaluation.entries if entry.listed], [(0, 2)])
        after = one.do({'op': 'decide', 'start': 0, 'end': 2, 'choice': 'put_back', 'sentence': 's1'})
        self.assertEqual(ns.texts_of(after, 'findings'), ['1. No, um, polyps were seen.'])

    def test_organ_uh_normal_and_stomach_um_normal_restore_only_the_organ(self):
        texts = ['The scope was advanced.', 'Esophagus, uh, normal.', 'Stomach.', 'Um, normal.']
        session = self.session({'findings': [[S(src('S1', 'The scope was advanced.'))], [S(src('S2', 'normal.'))],
                                             [S(src('S4', 'normal.'))]]}, texts,
                               [ns.aside('S2', 'Esophagus,', why='other'), ns.aside('S2', 'uh,'),
                                ns.aside('S3', 'Stomach.', why='other'), ns.aside('S4', 'Um,')])
        evaluation = session.evaluation()
        self.assertEqual(ns.entry(evaluation, 4, 5).offers, ['s1', 's2'])   # Esophagus,
        self.assertEqual(ns.entry(evaluation, 7, 8).offers, ['s2', 's3'])   # Stomach.
        after = session.do({'op': 'decide', 'start': 4, 'end': 5, 'choice': 'put_back', 'sentence': 's2'})
        after = session.do({'op': 'decide', 'start': 7, 'end': 8, 'choice': 'put_back', 'sentence': 's3'})
        self.assertEqual(ns.texts_of(after, 'findings'),
                         ['1. The scope was advanced.', '2. Esophagus, normal.', '3. Stomach. normal.'])
        self.assertEqual(len([item for item in after.open if item['kind'] == 'entry']), 2)  # uh, and Um, still his
        self.assertPartition(after)

    def test_tolerated_the_procedure_uh_poorly_period(self):
        session = self.session({'procedure': [[S(src('S1', 'The patient tolerated the procedure'), src('S1', 'poorly'))]]},
                               ['The patient tolerated the procedure uh poorly period.'],
                               [ns.aside('S1', 'uh'), ns.aside('S1', 'period.', why='spoken_command')])
        evaluation = session.evaluation()
        self.assertEqual(ns.texts_of(evaluation, 'procedure'), ['The patient tolerated the procedure poorly.'])
        self.assertEqual(ns.entry(evaluation, 5, 6).offers, ['s1'])
        self.assertEqual(ns.entry(evaluation, 7, 8).offers, ['s1'])
        dropped = self.session({'procedure': [[S(src('S1', 'The patient tolerated the procedure'))]]},
                               ['The patient tolerated the procedure uh poorly period.'],
                               [ns.aside('S1', 'uh poorly'), ns.aside('S1', 'period.', why='spoken_command')])
        evaluation = dropped.evaluation()
        self.assertEqual(ns.entry(evaluation, 5, 7).listed, [5, 6])  # "poorly" is never cleared unseen
        self.assertFalse(evaluation.can_sign())

    def test_two_read_as_a_list_number(self):
        session = self.session({'findings': [[S(src('S1', 'a polyp in the transverse colon.'))]]},
                               ['Two, a polyp in the transverse colon.'], [ns.aside('S1', 'Two,', why='spoken_command')])
        evaluation = session.evaluation()
        self.assertEqual(ns.texts_of(evaluation, 'findings'), ['1. A polyp in the transverse colon.'])
        after = session.do({'op': 'decide', 'start': 0, 'end': 1, 'choice': 'put_back', 'sentence': 's1'})
        self.assertEqual(ns.texts_of(after, 'findings'), ['1. Two, a polyp in the transverse colon.'])

    def test_no_bleeding_no_perforation_as_repetition_and_as_self_correction(self):
        for why in ('repetition', 'self_correction'):
            with self.subTest(why=why):
                session = self.session(
                    {'findings': [[S(src('S1', 'There was no bleeding,'), src('S1', 'perforation.'))]]},
                    ['There was no bleeding, no perforation.'],
                    [ns.aside('S1', 'no', why=why, kept_as=[src('S1', 'no')])])
                evaluation = session.evaluation()
                entry = ns.entry(evaluation, 4, 5)
                if why == 'self_correction':
                    # MERGE-2 of B1's second refutation (the lead's D792 (3)), changed on purpose: a self-correction's
                    # kept words are the occurrence FOLLOWING the corrected words in their segment, and the only other
                    # "no" here is said before them - so the entry links nothing (release 4.2 linked that earlier "no",
                    # and its Keep this one would have moved the "no" from "bleeding" to "perforation")
                    self.assertIsNone(entry.kept_as)
                    self.assertFalse(evaluation.valid_link(entry))
                    self.assertEqual(evaluation.choices(entry), ['put_back', 'leave_out'])
                    self.assertEqual(evaluation.choice_labels(entry)['put_back'], 'Put it back')
                    self.assertEqual(evaluation.choice_labels(entry)['leave_out'], 'Leave it out')
                else:  # a repetition's kept copy is located as release 4.2 locates it
                    self.assertEqual(entry.kept_as, (2,))
                    self.assertTrue(evaluation.valid_link(entry))
                    # the lead's D800 (1): Keep this one removed from every entry (a repetition's shared the op)
                    self.assertEqual(evaluation.choices(entry), ['put_back', 'leave_out'])
                    self.assertEqual(evaluation.choice_labels(entry)['put_back'], 'Keep both')
                    self.assertEqual(evaluation.choice_labels(entry)['leave_out'], 'Keep the printed one')
                self.assertIn('entry:4:5', [item['id'] for item in evaluation.open])  # never passive (N7)
                both = session.do({'op': 'decide', 'start': 4, 'end': 5, 'choice': 'put_back', 'sentence': 's1'})
                self.assertEqual(ns.texts_of(both, 'findings'), ['1. There was no bleeding, no perforation.'])
                self.assertPartition(both)

    def test_teen_numbers_and_stutters_either_copy_set_aside_keep_both_prints_both(self):
        cases = [
            ('There was a fourteen fourteen millimeter polyp.', [src('S1', 'There was a'),
                                                                 src('S1', 'fourteen millimeter polyp.')], 3, 4),
            ('There was a fourteen fourteen millimeter polyp.', [src('S1', 'There was a fourteen'),
                                                                 src('S1', 'millimeter polyp.')], 4, 3),
            ('Three three millimeter polyps were removed.', [src('S1', 'Three'),
                                                             src('S1', 'millimeter polyps were removed.')], 1, 0),
            ('Three three millimeter polyps were removed.', [src('S1', 'three millimeter polyps were removed.')], 0, 1),
        ]
        for text, sources, set_aside_at, kept_at in cases:
            with self.subTest(text=text, set_aside_at=set_aside_at):
                word = text.split()[set_aside_at]
                session = self.session({'findings': [[S(*sources)]]}, [text],
                                       [ns.aside('S1', word, why='repetition', kept_as=[src('S1', word)])])
                evaluation = session.evaluation()
                entry = ns.entry(evaluation, set_aside_at, set_aside_at + 1)
                self.assertEqual(entry.kept_as, (kept_at,))
                self.assertFalse(evaluation.can_sign())
                both = session.do({'op': 'decide', 'start': set_aside_at, 'end': set_aside_at + 1,
                                   'choice': 'put_back', 'sentence': 's1'})
                self.assertEqual(ns.texts_of(both, 'findings'), ['1. ' + text])
                session2 = self.session({'findings': [[S(*sources)]]}, [text],
                                        [ns.aside('S1', word, why='repetition', kept_as=[src('S1', word)])])
                # the lead's D800 (1): no Keep this one - Keep the printed one prints the same words, the copy kept
                self.assertEqual(session2.refused({'op': 'decide', 'start': set_aside_at, 'end': set_aside_at + 1,
                                                   'choice': 'keep_this_one'}), 'choice')
                printed_one = session2.do({'op': 'decide', 'start': set_aside_at, 'end': set_aside_at + 1,
                                           'choice': 'leave_out'})
                self.assertIn(kept_at, printed_one.printed)
                self.assertNotIn(set_aside_at, printed_one.printed)
                self.assertTrue(printed_one.can_sign())
                self.assertPartition(printed_one)

    def test_an_identifier_takes_n14s_two_choices_and_never_prints_unless_kept(self):
        session = self.session({'findings': [[S(src('S1', 'a polyp was removed.'))]]},
                               ['ZZPATIENTZZ Synthetic a polyp was removed.'],
                               [ns.aside('S1', 'ZZPATIENTZZ Synthetic', why='identifier')])
        evaluation = session.evaluation()
        self.assertNotIn('ZZPATIENTZZ', '\n'.join(evaluation.composition['lines']))
        entry = ns.entry(evaluation, 0, 2)
        self.assertEqual(evaluation.choice_labels(entry)['put_back'], "This is not the patient's identity: keep it")
        self.assertFalse(evaluation.can_sign())
        used = self.session({'findings': [[S(src('S1', 'ZZPATIENTZZ Synthetic a polyp was removed.'))]]},
                            ['ZZPATIENTZZ Synthetic a polyp was removed.'],
                            [ns.aside('S1', 'ZZPATIENTZZ Synthetic', why='identifier')])
        evaluation = used.evaluation()
        entry = ns.entry(evaluation, 0, 2)
        self.assertEqual((entry.listed, entry.used), ([], [0, 1]))  # printed and set aside: his act (N6, N14)
        self.assertFalse(evaluation.can_sign())
        self.assertEqual(evaluation.holds, {'s1': ['0:2']})
        left = used.do({'op': 'decide', 'start': 0, 'end': 2, 'choice': 'leave_out'})
        self.assertEqual(ns.texts_of(left, 'findings'), ['1. A polyp was removed.'])
        self.assertPartition(left)

    def test_a_word_claimed_by_nothing_is_on_the_list_and_must_act(self):
        session = self.session({'procedure': [[S(src('S1', 'There was'), src('S1', 'perforation.'))]]},
                               ['There was no perforation.'])
        evaluation = session.evaluation()
        entry = ns.entry(evaluation, 2, 3)
        self.assertEqual((entry.kind, entry.reason), (checks.UNPLACED, checks.UNPLACED))
        self.assertFalse(evaluation.can_sign())
        after = session.do({'op': 'decide', 'start': 2, 'end': 3, 'choice': 'put_back', 'sentence': 's1'})
        self.assertEqual(ns.texts_of(after, 'procedure'), ['There was no perforation.'])

    def test_the_list_is_the_transcript_less_the_printed_words_not_the_writers_set_aside(self):
        """N-8's shape: the writer lists only "um" but drops "no" silently; the list still holds "no"."""
        session = self.session({'procedure': [[S(src('S1', 'um There was'), src('S1', 'perforation.'))]]},
                               ['um There was no perforation.'], [ns.aside('S1', 'um')])
        evaluation = session.evaluation()
        self.assertEqual(sorted(listed_positions(evaluation)), [3])
        self.assertEqual(ns.entry(evaluation, 3, 4).kind, checks.UNPLACED)
        self.assertEqual(ns.entry(evaluation, 0, 1).used, [0])

    def test_a_set_aside_run_partly_printed_is_two_decisions_and_leave_it_out_never_takes_a_printed_word(self):
        session = self.session({'findings': [[S(src('S1', 'No polyps'))]]}, ['No polyps no'],
                               [ns.aside('S1', 'polyps no', why='other')])
        evaluation = session.evaluation()
        unprinted, printed = ns.entry(evaluation, 2, 3), ns.entry(evaluation, 1, 2)
        self.assertEqual((unprinted.listed, unprinted.used, printed.listed, printed.used), ([2], [], [], [1]))
        review = evaluation.review()
        self.assertEqual([(e['id'], e['words']) for e in review['not_in_note']], [('2:3', 'no')])
        self.assertEqual([(e['id'], e['words']) for e in review['used_and_set_aside']], [('1:2', 'polyps')])
        after = session.do({'op': 'decide', 'start': 2, 'end': 3, 'choice': 'leave_out'})
        self.assertEqual(ns.texts_of(after, 'findings'), ['1. No polyps.'])  # what he saw struck through stays out
        self.assertIn('entry:1:2', [item['id'] for item in after.open])     # the printed word is his own act
        kept = session.do({'op': 'decide', 'start': 1, 'end': 2, 'choice': 'put_back'})
        self.assertEqual(ns.texts_of(kept, 'findings'), ['1. No polyps.'])
        self.assertTrue(kept.can_sign())
        other = self.session({'findings': [[S(src('S1', 'No polyps'))]]}, ['No polyps no'],
                             [ns.aside('S1', 'polyps no', why='other')])
        left = other.do({'op': 'decide', 'start': 1, 'end': 2, 'choice': 'leave_out'})
        self.assertEqual(ns.texts_of(left, 'findings'), ['1. No.'])
        self.assertPartition(left)

    def test_keep_as_own_is_only_n2s_resolution(self):
        session = self.session({'findings': [[S(src('S1', 'A polyp.'), text='A large polyp.')],
                                             [S(src('S2', 'A cyst.'), src('S2', 'in the rectum'),
                                                text='A cyst somewhere in the rectum.')]]},
                               ['A polyp.', 'A cyst.'])
        self.assertEqual(session.refused({'op': 'keep_own', 'sentence': 's1'}), 'choice')
        evaluation = session.evaluation()
        self.assertEqual(next(s for sec in evaluation.review()['sections'] for item in sec['items']
                              for s in item['sentences'] if s['id'] == 's2')['keep_own_text'],
                         'A cyst somewhere in the rectum.')
        after = session.do({'op': 'keep_own', 'sentence': 's2'})
        self.assertEqual(ns.texts_of(after, 'findings'), ['1. A polyp.', '2. A cyst somewhere in the rectum.'])

    def test_put_back_offers_both_sides_and_restores_only_the_entrys_own_words(self):
        session = self.session({'findings': [[S(src('S1', 'A polyp.'))], [S(src('S2', 'was clipped.'))]]},
                               ['A polyp.', 'um no bleeding um It was clipped.'],
                               [ns.aside('S2', 'um', why='filler'), ns.aside('S2', 'no bleeding', why='other'),
                                ns.aside('S2', 'um It', why='filler')])
        evaluation = session.evaluation()
        entry = ns.entry(evaluation, 3, 5)
        self.assertEqual(entry.offers, ['s1', 's2'])
        after = session.do({'op': 'decide', 'start': 3, 'end': 5, 'choice': 'put_back', 'sentence': 's2'})
        self.assertEqual(ns.texts_of(after, 'findings'), ['1. A polyp.', '2. No bleeding was clipped.'])
        self.assertEqual(sorted(listed_positions(after)), [2, 5, 6])  # the other entries' words stay out
        self.assertPartition(after)

    def test_no_printed_word_on_either_side_offers_no_put_back(self):
        session = self.session({}, ['um no'], [ns.aside('S1', 'um no', why='other')])
        evaluation = session.evaluation()
        entry = ns.entry(evaluation, 0, 2)
        self.assertEqual((entry.offers, evaluation.choices(entry)), ([], ['leave_out']))
        self.assertEqual(session.refused({'op': 'decide', 'start': 0, 'end': 2, 'choice': 'put_back',
                                          'sentence': 's1'}), 'choice')


class HoldTests(PartitionMixin, SimpleTestCase):
    """V1-D-20 point 4 in the pure checks (the route's 409 is in tests/test_dictation_list.py)."""

    def test_an_entry_between_two_sentences_holds_both_and_each_change_is_refused(self):
        session = ns.Session(ns.answer({'findings': [[S(src('S1', 'A polyp.'))], [S(src('S2', 'was clipped.'))]]},
                                       set_aside=[ns.aside('S2', 'It')]), ['A polyp.', 'It was clipped.'])
        evaluation = session.evaluation()
        self.assertEqual(evaluation.holds, {'s1': ['2:3'], 's2': ['2:3']})
        for sentence_id in ('s1', 's2'):
            for op in ({'op': 'edit', 'sentence': sentence_id, 'text': 'Retyped.'},
                       {'op': 'delete', 'sentence': sentence_id}, {'op': 'keep_own', 'sentence': sentence_id}):
                self.assertEqual(session.refused(op), 'held', op)
        self.assertEqual(session.refused({'op': 'delete_item', 'item': 'i2'}), 'held')
        # D622 (the lead's decision before round 5): the note takes no move at all - refused as an act it does not take
        self.assertEqual(session.refused({'op': 'move', 'sentence': 's2', 'section': 'impression'}), 'shape')
        self.assertEqual(session.evaluation().holds, {'s1': ['2:3'], 's2': ['2:3']})

    def test_keep_as_own_of_a_held_sentence_not_found_is_refused_until_the_entry_is_decided(self):
        session = ns.Session(ns.answer({'procedure': [[S(src('S1', 'There was'), src('S1', 'perforation.'),
                                                         src('S1', 'at all'), text='There was no perforation at all.')]]},
                                       set_aside=[ns.aside('S1', 'no')]), ['There was no perforation.'])
        self.assertIn('not_found', ns.open_kinds(session.evaluation()))
        self.assertEqual(session.refused({'op': 'keep_own', 'sentence': 's1'}), 'held')
        session.do({'op': 'decide', 'start': 2, 'end': 3, 'choice': 'leave_out'})
        after = session.do({'op': 'keep_own', 'sentence': 's1'})
        self.assertEqual(ns.texts_of(after, 'procedure'), ['There was no perforation at all.'])
        self.assertPartition(after)

    def test_a_sentence_held_by_two_entries_stays_held_after_one_is_decided(self):
        session = ns.Session(ns.answer({'findings': [[S(src('S1', 'polyps were seen.'))]]},
                                       set_aside=[ns.aside('S1', 'No,'), ns.aside('S1', 'um,')]),
                             ['No, um, polyps were seen.'])
        session.do({'op': 'decide', 'start': 1, 'end': 2, 'choice': 'leave_out'})
        self.assertEqual(session.refused({'op': 'edit', 'sentence': 's1', 'text': 'Polyps were seen.'}), 'held')
        after = session.do({'op': 'decide', 'start': 0, 'end': 1, 'choice': 'leave_out'})
        self.assertEqual(after.holds, {})
        after = session.do({'op': 'edit', 'sentence': 's1', 'text': 'Polyps were seen.'})
        self.assertEqual(ns.texts_of(after, 'findings'), ['1. Polyps were seen.'])
        edited = [listed for listed in after.list_entries if listed['entry'] is None]
        self.assertEqual([listed['positions'] for listed in edited], [[2, 3, 4]])  # removed by his edit, decided
        self.assertTrue(after.can_sign())
        self.assertPartition(after)

    def test_after_put_back_the_edit_is_accepted_and_the_sentence_holds_the_word(self):
        session = ns.Session(ns.answer({'procedure': [[S(src('S1', 'There was'), src('S1', 'perforation.'))]]},
                                       set_aside=[ns.aside('S1', 'no')]), ['There was no perforation.'])
        after = session.do({'op': 'decide', 'start': 2, 'end': 3, 'choice': 'put_back', 'sentence': 's1'})
        self.assertIn(2, after.find_sentence('s1')[2].kept)
        self.assertEqual(ns.texts_of(after, 'procedure'), ['There was no perforation.'])
        after = session.do({'op': 'edit', 'sentence': 's1', 'text': 'There was no perforation at all.'})
        self.assertEqual(ns.texts_of(after, 'procedure'), ['There was no perforation at all.'])
        self.assertPartition(after)

    def test_a_flag_answer_lands_as_a_new_sentence_never_inside_a_held_one(self):
        raw = ns.answer({'findings': [[S(src('S1', 'A polyp'))]]}, set_aside=[ns.aside('S1', 'um')],
                        facts=[ns.fact('lesion_site', 'not_dictated', item=1),
                               ns.fact('lesion_action', 'dictated', src('S1', 'A polyp'), item=1),
                               ns.fact('indication_type', 'not_applicable', src('S1', 'A polyp')),
                               ns.fact('sedation_time', 'dictated', src('S1', 'A polyp'))])
        session = ns.Session(raw, ['A polyp um'], template=ns.COLONOSCOPY)
        after = session.do({'op': 'fact', 'fact': 'lesion_site', 'item': 'i1', 'answer': 'typed',
                            'text': 'In the sigmoid colon.'})
        item = after.find_item('i1')[2]
        self.assertEqual([s.id for s in item.sentences], ['s1', 't1'])
        self.assertEqual(after.find_sentence('s1')[2].positions, {0, 1})
        self.assertEqual(after.holds, {'s1': ['2:3']})


class PartitionPropertyTests(PartitionMixin, SimpleTestCase):
    def test_partition_over_generated_drafts_and_edit_logs(self):
        """Generated transcripts, answers (overlaps, gaps, repeats, corrections, identifiers) and edit logs; after every
        act the printed and listed positions partition the transcript, every held sentence refuses each change, and the
        page's list equals the server's."""
        rng = random.Random(20261128)
        vocabulary = ['no', 'polyp', 'a', 'um', 'two,', 'period.', 'sigmoid', 'was', 'seen.', '15', 'mm']
        whys = ['filler', 'spoken_command', 'self_correction', 'repetition', 'not_for_the_note', 'identifier', 'other']
        acted = 0
        for case in range(250):
            texts = [' '.join(rng.choice(vocabulary) for _ in range(rng.randint(1, 6)))
                     for _ in range(rng.randint(1, 3))]
            sections = {}
            for section in ('procedure', 'findings'):
                items = []
                for _ in range(rng.randint(0, 2)):
                    sentences = []
                    for _ in range(rng.randint(1, 2)):
                        sources = []
                        for _ in range(rng.randint(1, 2)):
                            segment = rng.randrange(len(texts))
                            words = texts[segment].split()
                            start = rng.randrange(len(words))
                            end = rng.randint(start + 1, len(words))
                            sources.append(src(f'S{segment + 1}', ' '.join(words[start:end])))
                        sentences.append(S(*sources))
                    items.append(sentences)
                if items:
                    sections[section] = items
            set_aside = []
            for _ in range(rng.randint(0, 3)):
                segment = rng.randrange(len(texts))
                words = texts[segment].split()
                start = rng.randrange(len(words))
                end = rng.randint(start + 1, min(len(words), start + 2))
                why = rng.choice(whys)
                kept = [src(f'S{segment + 1}', rng.choice(words))] if why in checks.CORRECTIONS else []
                set_aside.append(ns.aside(f'S{segment + 1}', ' '.join(words[start:end]), why=why, kept_as=kept))
            session = ns.Session(ns.answer(sections, set_aside=set_aside), texts)
            evaluation = session.evaluation()
            self.assertPartition(evaluation)
            for _ in range(rng.randint(0, 8)):
                options = []
                for entry in evaluation.entries:
                    for choice in evaluation.choices(entry):
                        if choice == 'put_back' and entry.listed:
                            for offer in entry.offers:
                                options.append({'op': 'decide', 'start': entry.key[0], 'end': entry.key[1],
                                                'choice': choice, 'sentence': offer})
                        else:
                            options.append({'op': 'decide', 'start': entry.key[0], 'end': entry.key[1],
                                            'choice': choice})
                for sentence in list(evaluation.dictated()):
                    if evaluation.holds.get(sentence.id):
                        for op in ({'op': 'delete', 'sentence': sentence.id},
                                   {'op': 'edit', 'sentence': sentence.id, 'text': 'Typed.'},
                                   {'op': 'keep_own', 'sentence': sentence.id}):
                            self.assertEqual(session.refused(op), 'held')
                    else:
                        options += [{'op': 'delete', 'sentence': sentence.id},
                                    {'op': 'edit', 'sentence': sentence.id, 'text': 'Typed sentence.'}]
                for item in evaluation.open:
                    if item['kind'] == 'used_twice':
                        for holder in item['sentences']:
                            options.append({'op': 'place', 'start': item['start'], 'end': item['end'],
                                            'sentence': holder})
                if not options:
                    break
                op = rng.choice(options)
                try:
                    evaluation = session.do(op)
                except checks.OpRefused as refused:
                    self.assertIn(refused.code, ('held', 'keep_own', 'choice'), op)
                    continue
                acted += 1
                self.assertPartition(evaluation)
        self.assertGreater(acted, 300)


class FitTests(SimpleTestCase):
    def evaluate(self, fits, better, others=None):
        raw = ns.answer({'procedure': [[S(src('S1', 'The scope was advanced.'))]]}, fits=fits, better=better)
        return ns.Session(raw, ['The scope was advanced.'], others=others).evaluation()

    def test_fits_false_is_a_misfit_with_the_refusal_sentence_verbatim(self):
        evaluation = self.evaluate(False, '')
        self.assertEqual(evaluation.fit['kind'], 'none')
        self.assertEqual(evaluation.fit['sentence'],
                         'The note writer found that this dictation does not fit Colonoscopy Report and named no '
                         'other note type, so it cannot be signed as Colonoscopy Report. Both procedures of one '
                         'session are dictated as two notes. Write it again, or discard it.')
        self.assertIn('fit', ns.open_kinds(evaluation))
        self.assertFalse(evaluation.can_sign())

    def test_a_better_template_naming_the_other_is_a_misfit_whatever_fits_says(self):
        for fits in (True, False):
            evaluation = self.evaluate(fits, 'gi.egd')
            self.assertEqual((evaluation.fit['kind'], evaluation.fit['better_template']), ('other', 'gi.egd'))
            self.assertIn('Upper Endoscopy (EGD) Report', evaluation.fit['sentence'])
            self.assertFalse(evaluation.can_sign())

    def test_a_stored_chosen_id_is_read_as_empty(self):
        evaluation = self.evaluate(True, 'gi.colonoscopy')
        self.assertFalse(evaluation.fit['misfit'])
        self.assertTrue(evaluation.can_sign())
        self.assertTrue(self.evaluate(True, '').can_sign())

    def test_an_unknown_named_template_stays_a_misfit(self):
        evaluation = self.evaluate(True, 'gi.egd', others={})
        self.assertEqual(evaluation.fit['kind'], 'none')
        self.assertFalse(evaluation.can_sign())

    def test_no_note_act_resolves_the_fit(self):
        raw = ns.answer({'procedure': [[S(src('S1', 'The scope was advanced.'))]]}, fits=False)
        session = ns.Session(raw, ['The scope was advanced.'])
        session.do({'op': 'edit', 'sentence': 's1', 'text': 'Typed.'})
        self.assertIn('fit', ns.open_kinds(session.evaluation()))


class SedationAnswerTests(SimpleTestCase):
    def session(self, status, fact_key='sedation_time'):
        facts = [ns.fact('indication_type', 'not_dictated'), ns.fact('sedation_time', 'not_dictated')]
        facts = [f for f in facts if f['fact'] != fact_key] + [ns.fact(fact_key, status, *(
            [src('S2', 'Sedation is as in the upper endoscopy note.')]
            if status in ('dictated', 'not_applicable') else []))]
        raw = ns.answer({'procedure': [[S(src('S1', 'The scope was advanced.'))]],
                         'sedation': [[S(src('S2', 'Sedation is as in the upper endoscopy note.'))]]}, facts=facts)
        return ns.Session(raw, ['The scope was advanced.', 'Sedation is as in the upper endoscopy note.'],
                          template=ns.COLONOSCOPY)

    def test_the_third_answer_prints_the_templates_fixed_line_only_by_his_choice(self):
        session = self.session('not_dictated')
        evaluation = session.evaluation()
        self.assertNotIn(ns.COLONOSCOPY['sedation_elsewhere_line'], evaluation.text)  # never on the writer's word
        flag = next(f for f in evaluation.review()['facts'] if f['fact'] == 'sedation_time')
        self.assertIn('sedation_elsewhere', flag['choices'])
        self.assertEqual(flag['elsewhere_line'], 'Moderate sedation: documented in the upper endoscopy note of this '
                                                 'session.')
        after = session.do({'op': 'fact', 'fact': 'sedation_time', 'item': '', 'answer': 'sedation_elsewhere'})
        self.assertEqual(ns.texts_of(after, 'sedation'),
                         ['Sedation is as in the upper endoscopy note.',
                          'Moderate sedation: documented in the upper endoscopy note of this session.'])
        self.assertNotIn('sedation_time', [item.get('fact') for item in after.open])

    def test_the_third_answer_is_refused_on_another_fact_or_another_status(self):
        session = self.session('not_dictated')
        self.assertEqual(session.refused({'op': 'fact', 'fact': 'indication_type', 'item': '',
                                          'answer': 'sedation_elsewhere'}), 'choice')
        # a judged fact (dictated, not applicable) takes the question's own answers since the review repair's FID-2,
        # and the third answer is not among them: refused as any choice not offered
        for status, code in (('partly', 'choice'), ('dictated', 'choice'), ('not_applicable', 'choice')):
            with self.subTest(status=status):
                self.assertEqual(self.session(status).refused(
                    {'op': 'fact', 'fact': 'sedation_time', 'item': '', 'answer': 'sedation_elsewhere'}), code)
        no_answer = ns.answer({'procedure': [[S(src('S1', 'The scope was advanced.'))]]})
        session = ns.Session(no_answer, ['The scope was advanced.'], template=ns.COLONOSCOPY)
        self.assertEqual(session.refused({'op': 'fact', 'fact': 'sedation_time', 'item': '',
                                          'answer': 'sedation_elsewhere'}), 'choice')

    def test_a_deleted_typed_answer_asks_the_question_again(self):
        session = self.session('not_dictated')
        after = session.do({'op': 'fact', 'fact': 'indication_type', 'item': '', 'answer': 'typed',
                            'text': 'Screening.'})
        self.assertNotIn('indication_type', [item.get('fact') for item in after.open])
        after = session.do({'op': 'delete', 'sentence': 't1'})
        self.assertIn('indication_type', [item.get('fact') for item in after.open])

    def test_the_payload_carries_every_printed_block_fixed_lines_included(self):
        session = self.session('not_dictated')
        after = session.do({'op': 'fact', 'fact': 'sedation_time', 'item': '', 'answer': 'sedation_elsewhere'})
        sedation = next(s for s in after.review()['sections'] if s['key'] == 'sedation')
        self.assertEqual([part['kind'] for block in sedation['blocks'] for part in block['parts']],
                         ['dictated', 'fixed'])
        fixed = [line for line in after.review()['lines'] if line['kind'] == 'fixed' and line['section'] == 'sedation']
        self.assertEqual([line['text'] for line in fixed], [ns.COLONOSCOPY['sedation_elsewhere_line']])

    def test_lane_ts_template_record_offers_the_third_answer_and_prints_its_line(self):
        """Lane T's record holds V1-D-26's data as one value, sedation_elsewhere {fact, choice, line} (library.Template):
        read there - the flat keys lane N's own fixtures use are not the record's."""
        from dictation import library
        for template_id, other in (('gi.colonoscopy', 'upper endoscopy'), ('gi.egd', 'colonoscopy')):
            record = library.load(template_id, 1)
            view = checks.TemplateView(record)
            self.assertEqual(view.sedation_line, f'Moderate sedation: documented in the {other} note of this session.')
            self.assertEqual(view.sedation_choice, f'My moderate sedation is documented in the {other} note of this '
                                                   'session')
            self.assertEqual(record.sedation_elsewhere.fact, checks.SEDATION_TIME)
        named_otherwise = {**ns.COLONOSCOPY, 'sedation_elsewhere_line': '', 'sedation_elsewhere_choice': '',
                           'sedation_elsewhere': {'fact': 'indication_type', 'choice': 'x', 'line': 'X line.'}}
        self.assertEqual(checks.TemplateView(named_otherwise).sedation_line, '')  # only on the sedation time

    def test_not_done_and_not_applicable_print_the_facts_label(self):
        session = self.session('not_dictated')
        after = session.do({'op': 'fact', 'fact': 'indication_type', 'item': '', 'answer': 'not_done'})
        self.assertEqual(ns.texts_of(after, 'indication'), ['Indication type: not done.'])
        after = session.do({'op': 'fact', 'fact': 'sedation_time', 'item': '', 'answer': 'not_applicable'})
        self.assertIn('Sedation time: not applicable.', ns.texts_of(after, 'sedation'))


class FactTests(SimpleTestCase):
    """N8: a note fact once with item 0; a finding fact once per item; not_applicable only with an `applies` text; a
    `dictated` fact's words printed by a sentence of its own item (a finding fact) or section (a note fact)."""

    def evaluation(self, facts, texts=None):
        raw = ns.answer({'indication': [[S(src('S1', 'Screening.'))]],
                         'findings': [[S(src('S2', 'A polyp in the sigmoid.'))], [S(src('S3', 'A cyst in the rectum.'))]]},
                        facts=facts)
        return ns.Session(raw, texts or ['Screening.', 'A polyp in the sigmoid.', 'A cyst in the rectum.'],
                          template=ns.COLONOSCOPY).evaluation()

    def reasons(self, evaluation):
        return {(slot['fact']['key'], slot['item']): slot['reason'] for slot in evaluation.slots}

    def test_each_slot(self):
        evaluation = self.evaluation([
            ns.fact('indication_type', 'dictated', src('S1', 'Screening.')),
            ns.fact('sedation_time', 'not_applicable', src('S1', 'Screening.')),
            ns.fact('lesion_site', 'dictated', src('S2', 'in the sigmoid.'), item=1),
            ns.fact('lesion_site', 'dictated', src('S2', 'in the sigmoid.'), item=2),  # another item's words
            ns.fact('lesion_action', 'partly', item=1, missing='the tool'),
        ])
        reasons = self.reasons(evaluation)
        self.assertEqual(reasons[('indication_type', '')], 'dictated')
        self.assertEqual(reasons[('sedation_time', '')], 'not_applicable')
        self.assertEqual(reasons[('lesion_site', 'i2')], 'dictated')
        self.assertEqual(reasons[('lesion_site', 'i3')], 'found_elsewhere')
        self.assertEqual(reasons[('lesion_action', 'i2')], 'partly')
        self.assertEqual(reasons[('lesion_action', 'i3')], 'not_checked')
        flags = {(item['fact'], item['item']) for item in evaluation.open if item['kind'] == 'flag'}
        self.assertEqual(flags, {('lesion_site', 'i3'), ('lesion_action', 'i2'), ('lesion_action', 'i3')})

    def test_not_applicable_needs_an_applies_text_and_a_note_fact_item_zero(self):
        reasons = self.reasons(self.evaluation([ns.fact('indication_type', 'not_applicable', src('S1', 'Screening.')),
                                                ns.fact('sedation_time', 'dictated', src('S1', 'Screening.'),
                                                        item=2)]))
        self.assertEqual(reasons[('indication_type', '')], 'not_applicable_refused')
        self.assertEqual(reasons[('sedation_time', '')], 'not_checked')

    def test_dictated_words_that_do_not_print_are_a_flag(self):
        raw = ns.answer({'indication': [[S(src('S1', 'Screening'))]]}, set_aside=[ns.aside('S1', 'colonoscopy.')],
                        facts=[ns.fact('indication_type', 'dictated', src('S1', 'colonoscopy.')),
                               ns.fact('sedation_time', 'dictated', src('S1', 'Screening')),
                               ns.fact('indication_type', 'dictated', src('S9', 'nothing'), item=0)])
        evaluation = ns.Session(raw, ['Screening colonoscopy.'], template=ns.COLONOSCOPY).evaluation()
        self.assertEqual(self.reasons(evaluation)[('indication_type', '')], 'answered_twice')
        raw['facts'] = raw['facts'][:2]
        evaluation = ns.Session(raw, ['Screening colonoscopy.'], template=ns.COLONOSCOPY).evaluation()
        self.assertEqual(self.reasons(evaluation)[('indication_type', '')], 'fact_not_in_note')
        self.assertEqual(self.reasons(evaluation)[('sedation_time', '')], 'found_elsewhere')

    def test_d622_no_sentence_enters_a_note_facts_answer_item_so_its_questions_are_never_a_findings(self):
        template = json.loads(json.dumps(ns.COLONOSCOPY))
        template['facts'].append({'key': 'polyp_count', 'kind': 'quality', 'scope': 'note', 'section': 'findings',
                                  'ask': 'How many polyps?', 'label': 'Polyps found'})
        raw = ns.answer({'findings': [[S(src('S1', 'A polyp in the sigmoid.'))]]},
                        facts=[ns.fact('polyp_count', 'not_dictated'),
                               ns.fact('lesion_site', 'dictated', src('S1', 'in the sigmoid.'), item=1),
                               ns.fact('lesion_action', 'dictated', src('S1', 'A polyp'), item=1)])
        session = ns.Session(raw, ['A polyp in the sigmoid.'], template=template)
        session.do({'op': 'fact', 'fact': 'polyp_count', 'item': '', 'answer': 'typed', 'text': 'One polyp.'})
        self.assertNotIn(('lesion_site', 'n1'), self.reasons(session.evaluation()))  # an answer is not a finding
        # D622: a move - the one way another sentence could enter an answer's item - is refused, so it stays an answer
        self.assertEqual(session.refused({'op': 'move', 'sentence': 's1', 'item': 'n1'}), 'shape')
        reasons = self.reasons(session.evaluation())
        self.assertNotIn(('lesion_site', 'n1'), reasons)
        self.assertEqual(reasons[('lesion_site', 'i1')], 'dictated')

    def test_deleting_a_finding_keeps_every_other_items_answers_on_their_own_items(self):
        raw = ns.answer({'findings': [[S(src('S1', 'A polyp in the sigmoid.'))], [S(src('S2', 'A cyst in the rectum.'))]]},
                        facts=[ns.fact('lesion_site', 'dictated', src('S1', 'in the sigmoid.'), item=1),
                               ns.fact('lesion_site', 'dictated', src('S2', 'in the rectum.'), item=2)])
        session = ns.Session(raw, ['A polyp in the sigmoid.', 'A cyst in the rectum.'], template=ns.COLONOSCOPY)
        after = session.do({'op': 'delete_item', 'item': 'i1'})
        reasons = self.reasons(after)
        self.assertEqual(reasons, {('indication_type', ''): 'not_checked', ('sedation_time', ''): 'not_checked',
                                   ('lesion_site', 'i2'): 'dictated', ('lesion_action', 'i2'): 'not_checked'})


class PrintableTests(SimpleTestCase):
    def test_invisible_and_bidirectional_characters_in_a_typed_answer_are_refused(self):
        raw = ns.answer({'procedure': [[S(src('S1', 'The scope was advanced.'))]]},
                        facts=[ns.fact('indication_type', 'not_dictated')])
        for character in ('\u202e', '\u200b', '\u00ad', '\u2060', '\ufeff', '\x07'):
            with self.subTest(character=unicodedata.name(character, hex(ord(character)))):
                session = ns.Session(raw, ['The scope was advanced.'], template=ns.COLONOSCOPY)
                self.assertEqual(session.refused({'op': 'fact', 'fact': 'indication_type', 'item': '',
                                                  'answer': 'typed', 'text': f'Scree{character}ning 51.'}),
                                 'unprintable')
        self.assertEqual(checks.unprintable('51\u202e'), 'RIGHT-TO-LEFT OVERRIDE')

    def test_crlf_and_nfd_typed_in_a_box_are_stored_canonical(self):
        self.assertEqual(checks.typed_text('Screening\r\ncolonoscopy  \tdone.'), 'Screening colonoscopy done.')
        self.assertEqual(checks.typed_text('Polype\u0301 removed.'), 'Polyp\u00e9 removed.')
        self.assertEqual(checks.field_value('patient', 'ZZPATIENTZZ\r\n Synthetic'), 'ZZPATIENTZZ Synthetic')

    def test_a_transcript_word_the_fonts_cannot_draw_is_a_must_act_mark(self):
        raw = ns.answer({'procedure': [[S(src('S1', 'Polyp\u200b 15 mm.'))]]})
        evaluation = ns.Session(raw, ['Polyp\u200b 15 mm.']).evaluation()
        marks = [item for item in evaluation.open if item['kind'] == 'unprintable']
        self.assertEqual(marks, [{'id': 'n11:s1', 'kind': 'unprintable', 'sentence': 's1',
                                  'character': 'ZERO WIDTH SPACE'}])

    def test_a_changed_number_a_swapped_side_a_moved_sentence_duplicate_segments_micro_and_kelvin(self):
        texts = ['A 15 mm polyp on the left.', 'No polyps.', 'No polyps.', '5 \u00b5g given.', 'At 5 K.']
        raw = ns.answer({'findings': [[S(src('S1', 'A 50 mm polyp on the left.'), text='A 50 mm polyp.')],
                                      [S(src('S1', 'on the left.'), src('S1', 'A 15 mm polyp'))]],
                         'impression': [[S(src('S3', 'No polyps.'))]],
                         'procedure': [[S(src('S4', '5 \u03bcg given.'))], [S(src('S5', 'At 5 \u212a.'))]]},
                        set_aside=[ns.aside('S2', 'No polyps.')])
        evaluation = ns.Session(raw, texts).evaluation()
        marks = {(item['kind'], item.get('sentence')) for item in evaluation.open}
        self.assertIn(('not_found', 's1'), marks)        # "50" is not what he said: nothing prints from it
        self.assertIn(('joined', 's2'), marks)           # the sides swapped: out of his order
        self.assertEqual(evaluation.printed.get(7), None)  # S2's "No polyps." is set aside, S3's prints
        self.assertEqual(evaluation.find_sentence('s3')[2].positions, {9, 10})
        self.assertEqual(texts_found(evaluation, 's4'), '5 \u00b5g given.')  # cited as mu, prints his micro sign
        self.assertEqual(texts_found(evaluation, 's5'), 'At 5 K.')  # cited as the Kelvin sign, prints his K
        raw_kelvin = ns.answer({'procedure': [[S(src('S1', 'At 5 K.'))]]})
        kelvin = ns.Session(raw_kelvin, ['At 5 \u212a.']).evaluation()  # a transcript that is not canonical
        self.assertEqual([item['character'] for item in kelvin.open if item['kind'] == 'unprintable'],
                         ['KELVIN SIGN'])
        self.assertEqual(ns.texts_of(evaluation, 'findings'), ['1. A 15 mm polyp on the left.'])


def texts_found(evaluation, sentence_id):
    return evaluation.sentence_text(evaluation.find_sentence(sentence_id)[2])


class NameToPrintTests(SimpleTestCase):
    def test_the_name_rules(self):
        self.assertEqual(checks.name_to_print_problem('Dr Signer Synthetic', 'dictator1'), '')
        for name, code in (('', 'unset'), (None, 'unset'), (' Dr A', 'not_normalised'), ('Dr  A', 'not_normalised'),
                           ('Dr\u00a0A', 'not_normalised'), ('x' * 121, 'too_long'), ('Dr\u202eA', 'hidden'),
                           ('Dr\u00adA', 'hidden'), ('...', 'no_letter_or_digit'), ('DICTATOR1', 'username'),
                           ('dictator1', 'username')):
            with self.subTest(name=name):
                self.assertEqual(checks.name_to_print_problem(name, 'dictator1'), code)


class OneTextTests(SimpleTestCase):
    """The sign repair (laneINT2/SIGN-REPAIR.md): the shown text is lane R's layout (DICT-R-2, DICT-R-3); what lane R's
    build would refuse at Sign is a must-act here first, never a refusal at Sign; every choice the review offers is
    exactly an act validate_op takes (DICT-R-4)."""

    def test_the_shown_text_is_lane_rs_lines_with_every_fixed_line_its_own(self):
        raw = ns.answer({'findings': [[S(src('S1', 'A polyp was removed.')), S(src('S2', 'It was retrieved.'))]]},
                        facts=[ns.fact('lesion_site', 'dictated', src('S1', 'A polyp'), item=1),
                               ns.fact('lesion_action', 'not_dictated', item=1),
                               ns.fact('indication_type', 'not_dictated'), ns.fact('sedation_time', 'not_dictated')])
        session = ns.Session(raw, ['A polyp was removed.', 'It was retrieved.'], template=ns.COLONOSCOPY)
        after = session.do({'op': 'fact', 'fact': 'lesion_action', 'item': 'i1', 'answer': 'not_done'})
        self.assertEqual(ns.texts_of(after, 'findings'), ['1. A polyp was removed. It was retrieved.',
                                                          '   What was done: not done.'])
        from dictation.render import note_text
        self.assertEqual(after.text, note_text.shown_text(after.composition))
        self.assertEqual(after.composition['lines'][-1], '')  # a blank line ends every section, the last too

    def test_right_to_left_letters_are_a_must_act_named_by_their_character(self):
        self.assertEqual(checks.unprintable('Polyp \u05d0 seen.'), 'HEBREW LETTER ALEF')
        self.assertEqual(checks.unprintable('Polyp \u0627 seen.'), 'ARABIC LETTER ALEF')
        raw = ns.answer({'procedure': [[S(src('S1'))]]})
        evaluation = ns.Session(raw, ['Polyp \u05d0 seen.']).evaluation()
        self.assertEqual([(item['kind'], item['character']) for item in evaluation.open if item['kind'] == 'unprintable'],
                         [('unprintable', 'HEBREW LETTER ALEF')])
        with self.assertRaises(checks.OpRefused):
            checks.typed_text('A polyp \u05d0.')
        with self.assertRaises(checks.OpRefused) as refused:  # lane R refuses a printed string with no ink
            checks.typed_text('\u2800')
        self.assertEqual(refused.exception.code, 'text')

    def test_a_typed_value_lane_r_would_refuse_is_a_must_act(self):
        for name, value in (('patient', ' ZZPATIENTZZ Synthetic'), ('place_of_service', 'Center '),
                            ('referring_clinician', 'Dr \u05d0')):
            with self.subTest(name=name):
                self.assertEqual(checks.field_problem(name, value), 'unprintable')
                typed = {**ns.ds.TYPED, name: value}
                evaluation = ns.Session(ns.answer({'procedure': [[S(src('S1'))]]}, set_aside=()), ['A polyp.'],
                                        typed=typed).evaluation()
                self.assertIn(f'field:{name}', [item['id'] for item in evaluation.open])
        evaluation = ns.Session(ns.answer({'procedure': [[S(src('S1'))]]}), ['A polyp.'],
                                practice=' Synthetic practice').evaluation()
        self.assertIn('practice_name', ns.open_kinds(evaluation))

    def test_a_draft_with_nothing_printed_is_shown_and_must_act(self):
        raw = ns.answer({}, set_aside=[ns.aside('S1', 'Um,')])
        evaluation = ns.Session(raw, ['Um, a polyp.']).evaluation()
        self.assertTrue(evaluation.readable)
        self.assertIn('empty_note', ns.open_kinds(evaluation))
        self.assertEqual(evaluation.text.split('\n')[2:], ['Colonoscopy Report', 'Date of service: 14 Jan 2027',
                                                           'Place of service: Synthetic Endoscopy Center',
                                                           'Endoscopist: Dr Signer Synthetic',
                                                           'Referring clinician: Dr Referring Example', ''])
        items = evaluation.review()['items']
        self.assertEqual([item['kind'] for item in items if item['kind'] == 'empty_note'], ['empty_note'])

    def test_every_choice_the_review_offers_is_an_act_validate_op_takes(self):
        texts = ['Colonoscopy with cold snare polypectomy.', 'A 5 mm polyp was removed.', 'In the rectum a cyst.']
        raw = ns.answer({'procedure': [[S(src('S1', 'Colonoscopy with hot snare polypectomy.'), text='Colonoscopy.')]],
                         'findings': [[S(src('S2'))], [S(src('S3')), S(src('S2', 'A 5 mm polyp'))]]},
                        facts=[ns.fact('indication_type', 'partly', missing='screening or not'),
                               ns.fact('sedation_time', 'not_dictated'),
                               ns.fact('lesion_site', 'dictated', src('S3', 'In the rectum'), item=2)])
        typed = {**ns.ds.TYPED, 'patient': ''}
        session = ns.Session(raw, texts, template=ns.COLONOSCOPY, typed=typed)
        evaluation = session.evaluation()
        for entry in evaluation.review()['not_in_note']:  # an undecided entry holds its sentences (V1-D-20 point 4)
            if entry['choices']:
                evaluation = session.do({'op': 'decide', 'start': entry['start'], 'end': entry['end'],
                                         'choice': 'leave_out'})
        self.assertFalse(evaluation.holds)
        items = evaluation.review()['items']
        kinds = {item['kind'] for item in items}
        self.assertTrue({'flag', 'not_found', 'used_twice', 'typed_field', 'gap'} <= kinds, kinds)
        for item in items:
            self.assertEqual(set(item), {'id', 'kind', 'label', 'detail', 'decided', 'sentence', 'sentences', 'choices'})
            self.assertTrue(item['label'])
            for choice in item['choices']:
                with self.subTest(item=item['id'], choice=choice['choice']):
                    self.assertEqual(set(choice), {'choice', 'label', 'text', 'op'})
                    op = dict(choice['op'])
                    if choice['text']:
                        op[choice['text']] = 'Synthetic Typed Words' if choice['text'] == 'value' else 'Typed words.'
                    kind, stored = checks.validate_op(evaluation, op)  # raises OpRefused when it is not an act
                    self.assertIn(kind, ('edit', 'decision'))


# --- every replayed draft without a table composes and reviews as at release 4.2, byte for byte (BUILD-PLAN 5.1) ------

def fixed_answers():
    """(name, FixedDictation) of every hand-written answer the identity pins measure (tests/dictation_template_fixtures.py
    without_tables): the walk's three (replay_answers.FIXED), one per D562 template without a table, and in place of
    vein.duplex@3's (a table template: its answer and note are new) vein.duplex@2's, the version it replaced, as 4.2
    offered it - a draft written in it before the change reads, composes and is checked as at 4.2."""
    yield from fixtures.without_tables()


class FixedSession(ns.Session):
    """A replayed dictation's draft through the pure checks as lane N's Session drives one: its released template, its
    answer stored as the stage stores a first send's (read alone) or as the review reads a text form's (with its
    template), its transcript, the typed form, the name to print, its category's other templates and the letterhead."""

    def __init__(self, fixed, *, with_template=True):
        self.template = library.load(*fixed.template)
        others = library.other_templates(self.template, fixed.category)
        text = json.dumps(fixed.answer)
        self.answer = (schema.read_answer(text, template=self.template, other_template_ids=[o.id for o in others])
                       if with_template else schema.read_answer(text))
        self.texts = list(fixed.segments)
        self.typed = dict(ns.ds.TYPED)
        self.name, self.username, self.practice = ns.NAME, ns.USERNAME, ns.PRACTICE
        self.others = {other.id: other.print_title for other in others}
        self.acts, self.edits, self.decisions = [], 0, 0


def answered(session):
    """The draft after the doctor answers, one act at a time in one fixed order, everything one act answers: each entry
    of the list Leave it out, each word used twice kept in its first sentence, each question its first one-click answer
    (else a typed one), each gap Not documented - every act validated on the state it changes."""
    evaluation = session.evaluation()
    for _ in range(500):
        review = evaluation.review()
        op = next(({'op': 'decide', 'start': entry['start'], 'end': entry['end'], 'choice': 'leave_out'}
                   for entry in review['not_in_note'] + review['used_and_set_aside']
                   if any(choice['choice'] == 'leave_out' for choice in entry['choices'])), None)
        for item in review['items'] if op is None else ():
            if item['kind'] == 'used_twice':
                op = item['choices'][0]['op']
            elif item['kind'] == 'flag':
                choice = next((each for each in item['choices'] if not each['text']), item['choices'][0])
                op = dict(choice['op'], **({choice['text']: 'Typed answer.'} if choice['text'] else {}))
            elif item['kind'] == 'gap':
                op = next(each['op'] for each in item['choices'] if each['choice'] == 'leave_out')
            if op is not None:
                break
        if op is None:
            return evaluation
        evaluation = session.do(op)
    raise AssertionError('the answers do not end')


def digest(value) -> str:
    return hashlib.sha256(schema.canonical_json(value)).hexdigest()


def with_keep_this_one(review):
    """``review`` with the one choice the lead's D800 (1) removed put back where release 4.2 (and every release up to
    D800) offered it - last, on each undecided entry that shows kept words - after holding that it is offered no longer:
    so a pin measured before D800 measures everything else of the payload byte for byte. Nothing else is touched."""
    for entry in review['not_in_note'] + review['used_and_set_aside']:
        choices = [choice['choice'] for choice in entry['choices']]
        assert 'keep_this_one' not in choices, entry
        if entry['kept_as'] and not entry['decided'] and choices:
            entry['choices'] = entry['choices'] + [{'choice': 'keep_this_one', 'label': 'Keep this one'}]
    return review


# The sha256 of the canonical JSON of each replayed draft's compositions, and of its review payloads, in three states -
# its answer read alone (the stage's first send), read with its template (the text form's and the review's), and after
# answered()'s acts - measured on release 4.2's code (dictation/note/checks.py, dictation/render and
# dictation/note/compose.py at this branch's base, byte for byte), before any table code reached them. A review payload
# is pinned less the one key table sections add to every line, `cells`, itself held to [] on each line of a draft
# without a table, and less the two keys lane B's B2 adds (BUILD-PLAN 4.4: `note_type` and the Sign box's
# `note_type`), each held to its value for a note chosen by hand. A failure here is the alarm working, never a reason
# to re-pin.
COMPOSITION_PINS = {
    'bariatric.endoscopic_sleeve': ('2840e98182ba918c52f8e4687ce2ab7e7e3ce43f633a55d626e54364a67b6b23',
                                    '463720bf92a81f156b041cf12f0bb7d864265b38554a6cc6f0127f6c43493030'),
    'bariatric.follow_up': ('4bce107102a185717fe012cdc1c7a19e42095011ab9fb3a2c963b2a7a12aeb0c',
                            '267f5b46c94c06442bb77644f31263000a561a49b993f557a6378858c7fa3b39'),
    'bariatric.gastric_bypass': ('71501a8db0eb10c899a531c128abcccef5608eb692224799ec48a774cf5e2922',
                                 'a522d74b23579c69774e74cdda8dd2066490faa541fbcaa8567cea02999cfe1b'),
    'bariatric.sleeve_gastrectomy': ('5ad2a5687ae706cb2931f132d969c1b2bb9c1f8f4d3bf8a6be73e708c6e7bb86',
                                     'fd25541a3c7d62ee912a065dc49aa6a1282384754dbd81e059dfa6246736d2fc'),
    'bariatric.weight_management': ('8b439a8b5224cc31e41bb36c8be3507965b88a7edcf451bd1f8d7cc9e42cb992',
                                    '72ebf23c90334f30a3da270c9631cdc029e6bc9873485dd7da5b9e0b830253a5'),
    'colonoscopy': ('bc81017511ba8e6fbf1bd6ee6290a5fb29dee97c9162aafcfc5ab4a879564288',
                    '102a0108655e2bebd088e0855de5fa381022447397dc665adef7ac774fbc7cbb'),
    'general.consultation': ('fdfcd654f7423b75a6d830c3323046a908fb4b5b881053fb5e54126234edabaa',
                             '9862fcf6e828e4ad3700163c57d89b275b42f2c5c2fcdf6f33fa69f707f147f3'),
    'general.follow_up': ('d0dff3b7f58ce6d14bf1492c6053e9671b3aed8ffb364668f346382f02199dc2',
                          'fef16e216ca93c6d9fbbe66d8ac8ef61776c495494469e36f6da61cbc1abe03b'),
    'general.letter': ('d567181deacb35a07a0b02a7c881c8b4cf6032e77409f257e679b425c71f3aff',
                       '45d8e5981a0e2d78ac7fd9a2694120dbca2040aa87b258cef45cc5cc32244e7b'),
    'general.postoperative': ('61c018d06c8edd91ad0c7aeae74ec2901d0f391d0d1d0ed31fe565c6dc849a78',
                              '4331ee6a3ca1bd18f1e0d8140343bd2cd267293611a42b7b43e8dfcc011007a9'),
    'general.procedure': ('0882a0ce5dc3b86ad64896a1caa97a0023950d6f198c7c4b44d4ade34eeea206',
                          '3dba7ae508f8b1f822dc9fc535d7f02b4b7707fce85f118e68f7b347e67ec9bf'),
    'misfit': ('735c58c6895e1cbb38ff0a24bc756c7e4c7e0b658ab9018d1e0cabc032241642',
               '17bdac7b25e5bd71895fa91da9a3e108f8359cf32f166392992fbf239873794b'),
    'neuro.acdf': ('22eb0efd7c9ebd0c641a27be987237da35d4f383bc490dc6662f8795bfbce3a8',
                   '38b50ec005d65c7fa69ba6f3c874e42316aeedec82c282fdec1ff61a64995fb9'),
    'neuro.cranial': ('2c29e7bc43a9aaea3b823b19fdbf92b51c49bcbee0b52462627f335f57e24e0c',
                      'f5bf6cc5ea926ea4edb3dcaa6265693051f14587ce59fd9ce9889eb7f1833ad4'),
    'neuro.lumbar_spine': ('351e196a486c63082a301e1e33fec73fc5e6ce5934bd36936ce5c3f8de758c93',
                           'b8337c27b53db18cf4bff7b060e529ac433e0e78bdd8ce400164a1596c396d82'),
    'neuro.office_visit': ('25858b9505ab39e151a98cdb61a87b00655b6a708f0256f3b97fa728c4d4acb4',
                           'd2a1fdad61a14781d2c196fa84ba3153d3b9b6a39f136b56a6cb17dfd28420ed'),
    'ortho.arthroplasty': ('a3b569bac5b7f6fe58a5bc64b267c55dc02cefa579f0b0c8ea033bbf00712fa3',
                           '0f5a8c97b7c2d0ab651e3ee203a7635e1e626f55a22f513bda51dc71535b5e25'),
    'ortho.arthroscopy': ('9bf3989063024862104e9af688ae7e2268543eaaeae5d6fca5a2dc3c72b3f7a2',
                          '9c765d5369d9e2a6f40e8e6f6d9d441300f1009126f6f1fbd2ea47cd36c6fd16'),
    'ortho.fracture_fixation': ('1666f103d61de50dffaa5753b252e2cd08fb92cad24d57e7e3243dab456e6dbd',
                                'd6004d2b838b6433001a75d23b7217642b992a5b96e766eac28ada63d6f596ba'),
    'ortho.joint_injection': ('412a6c3651e725b4f1f121f794d55aa4ccbb1d2d8ef72c34c1fdaff1e87f93d3',
                              '4fe55c59d2f91977d5e0e7860ff84b95f00577df1b362a7c8fa29dd4d2693b76'),
    'ortho.office_visit': ('1ae7cc64140905fe351ebd7c0af7ca9812729ff1625b6b3a8bb8f722378be69d',
                           '57032a5522e30ec6f6e0aec817847bcbe95024fde840c4f28d3de2da1ec006b3'),
    'upper_endoscopy': ('c60a95ae714a58fe464f4442cb118f04adbff098dba79f9822431e369c312e87',
                        '7a2bba42855c7f283946452f0e7b6e3059d51aa4b1806f3ac51d865838f52144'),
    'vein.consultation': ('035d2680cd1f2e16a6dfe4e89045401f867736973070207dacc4296a19b56731',
                          'eb34f1baaa68c0d48574fc53632fcbf60732c585569bd9e485c5fe5ae9c5ca46'),
    'vein.duplex': ('b62eb9e9cb94a826e78e1920563f9ea119bc7d6e421b5cdb7eefe0d45335fe74',
                    '5b2050338dc3069b9491d2480c3028b9b1b3e0bd80b4e3377fffe1f0a2ff3468'),
    'vein.nonthermal_ablation': ('c3ccd0b3399718118c96ba1d7e718caa2de17edd1acdd75c61d97bd2a0b1cc94',
                                 '4bcbbe8af527c517c04835432d53f4b54c960e44c481e193620dff35756661cd'),
    'vein.phlebectomy': ('5a9e11a10c04b52eff036921f77db281cbf40527c1816639edb6cd3bdb860f7a',
                         'a79766c65632fada56990a4ca8c42f30ddaa85b5f3ca1804aae691e11e2203d6'),
    'vein.sclerotherapy': ('be23d918cbda3f7a5bdd8e64f210fc89cd92476e40eec6f51dfff8650c033e8c',
                           '4d0049a665d8d9e2900d6a0a40ea15cd34a98eda23f581c90bc4f80bb9e7eb93'),
    'vein.thermal_ablation': ('d06bc47994c886ee8aa4a72044359474a12f76777d1f52129004726fa68650e0',
                              '76ecfe85ec92bd9e1bc789dd0872245942440d4d6c7507edd3c4a496335d1280'),
}


class TheNonTableDraftIsFourTwosTests(SimpleTestCase):
    maxDiff = None

    def setUp(self):
        library._loaded.clear()
        self.addCleanup(library._loaded.clear)

    def review_of(self, evaluation):
        review = copy.deepcopy(evaluation.review())
        for line in review['lines']:
            self.assertEqual(line.pop('cells', []), [])
        # the lead's D805 (B4): an entry inside a table row's stretch names that row - none in a note without a table
        for entry in review['not_in_note'] + review['used_and_set_aside']:
            self.assertEqual(entry.pop('within'), '')
        # lane B's B2: a note chosen by hand names its type and who chose it, and its Sign box names none
        self.assertEqual(review.pop('note_type'), {'title': evaluation.composition['template']['title'],
                                                   'print_title': evaluation.composition['template']['print_title'],
                                                   'choose_mode': 'doctor', 'chosen_by': 'doctor'})
        self.assertEqual((review['sign_box'].pop('note_type'), review['sign_box'].pop('printed_as')), ('', ''))
        return with_keep_this_one(review)

    def test_every_replayed_draft_without_a_table_composes_and_reviews_as_at_4_2_byte_for_byte(self):
        measured, acted = {}, 0
        for name, fixed in fixed_answers():
            alone, held = FixedSession(fixed, with_template=False), FixedSession(fixed)
            states = [alone.evaluation(), held.evaluation(), answered(held)]
            for state in states:
                self.assertTrue(state.readable, (name, state.reason))
            acted += len(held.acts)
            measured[name] = (digest([state.composition for state in states]),
                              digest([self.review_of(state) for state in states]))
        self.assertGreater(acted, 100)
        self.assertEqual(measured, COMPOSITION_PINS)


class TheTrimOnEveryRecordedDraftTests(SimpleTestCase):
    """The lead's D957 and D958 (release 4.5): the census over every recorded draft the identity pins replay
    (fixed_answers(): read alone, read with its template, and after answered()'s acts) and the table fixture's - every
    dictated sentence and cell prints its words less NOTHING BUT the marks , ; : . at the very end of the whole item
    (read as characters: the words joined by one space, END_MARKS and spaces stripped from their right), by its kind's
    rule (a cell nothing added; a sentence N3's capital and one period), and no printed item ends in , ; or : or in two
    of the marks."""

    def setUp(self):
        library._loaded.clear()
        self.addCleanup(library._loaded.clear)

    def assertOnlyEndMarksGo(self, evaluation, name) -> int:
        seen = 0
        for key in evaluation.template.section_keys:
            for item in evaluation.sections[key]:
                for sentence in item.sentences:
                    if sentence.kind != checks.DICTATED:
                        continue
                    where = (name, sentence.id)
                    joined = ' '.join(evaluation.transcript.words[p].text for p in sorted(sentence.positions))
                    core = joined.rstrip(checks.END_MARKS + ' ')
                    text = evaluation.sentence_text(sentence)
                    if sentence.column or not core:
                        self.assertEqual(text, core, where)
                    else:
                        self.assertEqual(text[1:len(core)], core[1:], where)
                        self.assertIn(text[:1], (core[0], core[0].upper()), where)
                        self.assertEqual(text[len(core):], '' if core[-1] in '?!' else '.', where)
                    self.assertFalse(text.endswith((',', ';', ':')), where)
                    self.assertFalse(len(text) > 1 and text[-1] in checks.END_MARKS and text[-2] in checks.END_MARKS,
                                     where)
                    seen += 1
        return seen

    def test_every_recorded_draft_loses_nothing_but_end_marks_at_the_end_of_an_item(self):
        seen = 0
        for name, fixed in fixed_answers():
            alone, held = FixedSession(fixed, with_template=False), FixedSession(fixed)
            for state in (alone.evaluation(), held.evaluation(), answered(held)):
                self.assertTrue(state.readable, (name, state.reason))
                seen += self.assertOnlyEndMarksGo(state, name)
        table = tables.TableSession().evaluation()
        self.assertTrue(table.readable, table.reason)
        seen += self.assertOnlyEndMarksGo(table, 'table')
        self.assertGreater(seen, 300)
