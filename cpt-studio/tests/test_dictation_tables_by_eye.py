"""ROWS CHECKED BY EYE (lane B's B6c: the lead's D833 (B), after the paid writer test D832 - 20 made-up dictations, 160
rows, 0 values in a wrong row or leg, 0 merges, drops or inventions - and six reviews in a row of the automatic row
check, D831). A table section ships as the note writer wrote it and the doctor checks its rows by eye against his
dictation, drawn beside each table with each row's words marked; the code keeps only the guarantee that held in every
review: every dictated word printed or asked exactly once, nothing printed that was not dictated.

(A)'s automatic row check - the anchored row rule (D805), the merged-row design and its row items (D811), the row-start
read and the content question (D811 (3)), the check over each row (BP-10), the labelling read and its grouping (D828) -
is parked behind ONE gate, dictation.note.checks.AUTOMATIC_ROW_CHECK, False as shipped. Its own tests hold it with the
gate on (tests/dictation_table_support.AutomaticRowCheck); these hold what ships.

B-2: every left-out word of a table note is asked exactly once - release 4.2's entries, one run of one segment at a
time in spoken order, each shown in its line of the dictation (its neighbouring words context only, never a row),
answered Put it back (into a sentence beside it, never a table cell) or Leave it out. B-3: no row-placement read or mark
- the labelling read and the row-start read are never made or asked for, no row item, stretch, question, run or 'Marked',
no row said checked or not checked, no word of a read that failed (none is expected); the check before Sign reads the
note's fixed lines alone, release 4.2's request byte for byte (the rows printed in its Note document as plain lines), and
asks no content question. Replay and fake writers only: nothing is sent anywhere; made-up words only.
"""
from __future__ import annotations

import copy
import json
import random
from unittest import mock

from django.test import SimpleTestCase

from dictation import library
from dictation import models as dm
from dictation.note import checks, compose, linecheck
from dictation.note import labels as note_labels
from dictation.note import request as note_request
from tests import dictation_label_support as ls
from tests import dictation_line_check as lc
from tests import dictation_table_support as tables
from tests.test_dictation_empty_retry import FakeWriter, TableAnswerCase, written
from tests.test_dictation_line_check_stage import LineCheckCase

FACT_KEYS = ('legs', 'extent', 'reflux_position', 'reflux_times', 'diameters', 'clot_notified')
ROW_MARK_KINDS = {checks.STRETCH, checks.LEFT_OUT, checks.QUESTION, checks.RUN, 'row'}

# A return (pair 05's class, D832): the writer put the junction's reflux, said after the next row, into the junction's
# row - as the paid writer did in every return it merged - and left the words of the return itself out.
RETURN_TEXTS = (
    'Venous duplex of the right leg for reflux.',                     # S1: 0-7
    'Great saphenous vein at the junction six millimeters.',          # S2: 8-15
    'Mid thigh five millimeters with reflux of two seconds.',         # S3: 16-24
    'Back to the junction, reflux of three seconds.',                 # S4: 25-32
    'The small saphenous vein is not dilated.',                       # S5: 33-39
)
# Words the writer left out: one between two cells of a row (14), one beside a sentence (29); a filler set aside (22).
LEFT_OUT_TEXTS = (
    'Venous duplex of the right leg for reflux.',                                                  # S1: 0-7
    'Great saphenous vein at the junction measuring six millimeters with reflux of two seconds.',  # S2: 8-21
    'Um, mid thigh five millimeters no reflux.',                                                   # S3: 22-28
    'Occluded.',                                                                                   # S4: 29
    'The small saphenous vein is not dilated.',                                                    # S5: 30-36
)


def cell(column, segment, words):
    return tables.cell(column, segment, words)


def answer_of(rows, *, sentence_segment='S5', set_aside=()):
    """The writer's answer of ``rows`` (superficial rows, each [cells]) under the made-up @4 fixture: the study, the
    superficial section's own sentence after its table, no perforator row, every fact not dictated."""
    return tables.table_answer(
        sections=[{'section': 'study', 'items': [{'sentences': [tables.sentence('S1')]}]},
                  {'section': 'superficial', 'items': [{'sentences': [tables.sentence(sentence_segment)]}]}],
        facts=[tables.fact(key, 'not_dictated') for key in FACT_KEYS],
        set_aside=list(set_aside),
        tables={'superficial': {'rows': [{'cells': row} for row in rows]}, 'perforators': {'rows': []}})


def return_answer():
    return answer_of([
        [cell('vein', 'S2', 'Great saphenous vein at the junction'), cell('diameter', 'S2', 'six millimeters.'),
         cell('reflux', 'S4', 'reflux of three seconds.')],
        [cell('vein', 'S3', 'Mid thigh'), cell('diameter', 'S3', 'five millimeters'),
         cell('reflux', 'S3', 'with reflux of two seconds.')]])


def left_out_answer():
    return answer_of([
        [cell('vein', 'S2', 'Great saphenous vein at the junction'), cell('diameter', 'S2', 'six millimeters'),
         cell('reflux', 'S2', 'with reflux of two seconds.')],
        [cell('vein', 'S3', 'mid thigh'), cell('diameter', 'S3', 'five millimeters'), cell('reflux', 'S3', 'no reflux.')]],
        set_aside=[{'segment': 'S3', 'words': 'Um,', 'why': 'filler', 'kept_as': []}])


def rows_of(evaluation):
    return [item for item in evaluation.sections['superficial'] if item.row]


def cells_of(evaluation, item):
    return {sentence.column: evaluation.sentence_text(sentence) for sentence in item.sentences}


def entries(review):
    return [(entry['start'], entry['end'], entry['reason'], [choice['choice'] for choice in entry['choices']],
             entry['decided']) for entry in review['not_in_note']]


def every_word_once(test, evaluation):
    """Every position printed, or on the list in exactly one entry - never both, never neither (N17)."""
    listed = {}
    for entry in evaluation.list_entries:
        for position in entry['positions']:
            listed[position] = listed.get(position, 0) + 1
    for position in range(len(evaluation.transcript.words)):
        test.assertEqual((position in evaluation.printed) + listed.get(position, 0), 1, position)


def no_row_mark(test, evaluation):
    review = evaluation.review()
    test.assertEqual([item['kind'] for item in evaluation.open if item['kind'] in ROW_MARK_KINDS], [])
    test.assertEqual([item['kind'] for item in review['items'] if item['kind'] in ROW_MARK_KINDS], [])
    test.assertEqual([section['starts_unread'] for section in review['sections'] if section['shape'] == 'table'],
                     ['', ''], 'no word of a read: none is expected, so none failed')
    test.assertEqual([entry['within'] for entry in review['not_in_note']], [''] * len(review['not_in_note']))
    test.assertFalse(any(item.get('marks') for item in evaluation.open))
    test.assertEqual((evaluation.stretches, evaluation.part_states, evaluation.questions, evaluation.runs),
                     ({}, {}, [], []))
    test.assertEqual((evaluation.label_mode, evaluation.starts_read, evaluation.starts_unread), (None, None, False))


class Fresh(SimpleTestCase):
    maxDiff = None

    def setUp(self):
        library._loaded.clear()
        self.addCleanup(library._loaded.clear)


class TheOneGateTests(Fresh):
    """D833 (B-3): (A)'s automatic row check is unreachable behind ONE gate, off as shipped."""

    def test_the_automatic_row_check_ships_off(self):
        self.assertIs(checks.AUTOMATIC_ROW_CHECK, False)

    def test_a_table_note_is_checked_by_eye_while_the_gate_is_off_and_a_note_without_a_table_never(self):
        self.assertTrue(tables.TableSession(left_out_answer(), LEFT_OUT_TEXTS).evaluation().by_eye)
        from tests import dictation_note_support as ns
        plain = ns.Session(ns.answer({'procedure': [[ns.sentence(ns.src('S1'))]]}), ['Colonoscopy to the cecum.'],
                           template=ns.PLAIN)
        self.assertFalse(plain.evaluation().by_eye, 'a note without a table is release 4.2 as it was')
        with mock.patch.object(checks, 'AUTOMATIC_ROW_CHECK', True):
            self.assertFalse(tables.TableSession(left_out_answer(), LEFT_OUT_TEXTS).evaluation().by_eye)

    def test_the_gate_on_reaches_the_automatic_row_check_again(self):
        """The same draft with the gate on is (A)'s: the anchored row rule leaves the return unprinted and marks it."""
        with mock.patch.object(checks, 'AUTOMATIC_ROW_CHECK', True):
            evaluation = tables.TableSession(return_answer(), RETURN_TEXTS).evaluation()
        self.assertEqual(cells_of(evaluation, rows_of(evaluation)[0])['reflux'], '')
        self.assertIn(checks.STRETCH, {item['kind'] for item in evaluation.open})


class TheTableShipsAsWrittenTests(Fresh):
    """D833: each cell prints the words its sources cite, located as every sentence is (the one claim order, in the
    segment the source names) - no anchor, window or OUTSIDE decides what a row prints."""

    def test_a_return_merged_into_its_row_prints_there_as_the_writer_wrote_it(self):
        evaluation = tables.TableSession(return_answer(), RETURN_TEXTS).evaluation()
        self.assertTrue(evaluation.readable, evaluation.reason)
        first, second = rows_of(evaluation)
        self.assertEqual(cells_of(evaluation, first), {'vein': 'Great saphenous vein at the junction',
                                                       'diameter': 'six millimeters',
                                                       'reflux': 'reflux of three seconds'})
        self.assertEqual(cells_of(evaluation, second), {'vein': 'Mid thigh', 'diameter': 'five millimeters',
                                                        'reflux': 'with reflux of two seconds'})
        review = evaluation.review()
        self.assertEqual(entries(review), [(25, 29, checks.UNPLACED, [checks.LEAVE_OUT], False)],
                         "only the return's own words are asked: once, by themselves")
        every_word_once(self, evaluation)
        no_row_mark(self, evaluation)

    def test_every_cell_prints_exactly_the_located_words_of_its_sources(self):
        for raw, texts in ((return_answer(), RETURN_TEXTS), (left_out_answer(), LEFT_OUT_TEXTS),
                           (tables.table_answer(), tables.TABLE_SEGMENTS)):
            evaluation = tables.TableSession(raw, texts).evaluation()
            for key in evaluation.template.section_keys:
                for item in evaluation.sections[key]:
                    for sentence in item.sentences if item.row else ():
                        located = set()
                        for source in sentence.raw_sources:
                            found = checks.occurrences(evaluation.transcript, source)
                            self.assertTrue(found, source)
                            located.update(next(run for run in found if set(run) <= sentence.positions))
                        with self.subTest(cell=sentence.id):
                            self.assertEqual(sentence.positions, located)
                            self.assertEqual(evaluation.sentence_text(sentence),  # less the trim's end marks
                                             evaluation.words_of(located).rstrip(checks.END_MARKS + ' '))

    def test_a_cell_whose_words_are_said_nowhere_it_names_prints_nothing_and_is_flagged(self):
        raw = return_answer()
        raw['tables']['superficial']['rows'][1]['cells'][1] = cell('diameter', 'S3', 'nine millimeters')
        evaluation = tables.TableSession(raw, RETURN_TEXTS).evaluation()
        second = rows_of(evaluation)[1]
        self.assertEqual(cells_of(evaluation, second)['diameter'], '')
        diameter = next(sentence for sentence in second.sentences if sentence.column == 'diameter')
        self.assertIn(f'n2:{diameter.id}', {item['id'] for item in evaluation.open}, 'N2: nothing printed undictated')
        self.assertIn((18, 20, checks.UNPLACED, [checks.LEAVE_OUT], False), entries(evaluation.review()))
        every_word_once(self, evaluation)


class EveryLeftOutWordIsAskedOnceTests(Fresh):
    """D833 (B-2): release 4.2's entries for every word a table note leaves out, in spoken order, one run of one
    segment each; Put it back offers the sentences beside it - never a table cell - else Leave it out alone."""

    def test_each_run_is_its_own_entry_in_spoken_order_and_no_cell_is_offered(self):
        evaluation = tables.TableSession(left_out_answer(), LEFT_OUT_TEXTS).evaluation()
        review = evaluation.review()
        sentence = next(item.sentences[0].id for item in evaluation.sections['superficial'] if not item.row)
        self.assertEqual(entries(review), [
            (14, 15, checks.UNPLACED, [checks.LEAVE_OUT], False),                    # between two cells: no offer
            (22, 23, 'filler', [checks.LEAVE_OUT], False),                           # set aside, its reason
            (29, 30, checks.UNPLACED, [checks.PUT_BACK, checks.LEAVE_OUT], False),   # beside a sentence
        ])
        offered = {entry['start']: [offer['sentence'] for offer in entry['offers']] for entry in review['not_in_note']}
        self.assertEqual(offered, {14: [], 22: [], 29: [sentence]})
        self.assertEqual([item['id'] for item in evaluation.open if item['kind'] == 'entry'],
                         ['entry:14:15', 'entry:22:23', 'entry:29:30'])
        every_word_once(self, evaluation)
        no_row_mark(self, evaluation)

    def test_the_entry_says_its_words_in_their_line_of_the_dictation_and_names_no_row(self):
        review = tables.TableSession(left_out_answer(), LEFT_OUT_TEXTS).evaluation().review()
        [measuring] = [entry for entry in review['not_in_note'] if entry['start'] == 14]
        self.assertEqual((measuring['words'], measuring['positions'], measuring['within']), ('measuring', [14], ''))
        line = [word['text'] for word in review['transcript'][1]['words']]
        self.assertEqual(' '.join(line), LEFT_OUT_TEXTS[1], 'its line of the dictation, which the page draws around it')

    def test_put_back_goes_into_the_sentence_offered_and_never_into_a_cell(self):
        session = tables.TableSession(left_out_answer(), LEFT_OUT_TEXTS)
        evaluation = session.evaluation()
        sentence = next(item.sentences[0].id for item in evaluation.sections['superficial'] if not item.row)
        reflux = next(s.id for s in rows_of(evaluation)[1].sentences if s.column == 'reflux')
        self.assertEqual(session.refused({'op': 'decide', 'start': 29, 'end': 30, 'choice': 'put_back',
                                          'sentence': reflux}), 'choice')
        self.assertEqual(session.refused({'op': 'decide', 'start': 14, 'end': 15, 'choice': 'put_back',
                                          'sentence': reflux}), 'choice')
        after = session.do({'op': 'decide', 'start': 29, 'end': 30, 'choice': 'put_back', 'sentence': sentence})
        self.assertIn(29, after.printed)
        self.assertEqual(after.printed[29], [sentence])
        every_word_once(self, after)

    def test_leave_it_out_decides_exactly_its_own_run(self):
        session = tables.TableSession(left_out_answer(), LEFT_OUT_TEXTS)
        after = session.do({'op': 'decide', 'start': 14, 'end': 15, 'choice': 'leave_out'})
        self.assertEqual([(start, decided) for start, _end, _reason, _choices, decided in entries(after.review())],
                         [(14, True), (22, False), (29, False)])
        every_word_once(self, after)


class NoAutomaticRowCheckTests(Fresh):
    """D833 (B-3): no row-placement read or mark - whatever an older draft carries: a labels record (read or not read),
    a check's rows, content answers or row starts, or (A)'s own acts."""

    def review_and_composition(self, evaluation):
        return json.dumps([evaluation.review(), evaluation.composition], sort_keys=True)

    def test_a_labelled_or_unlabelled_draft_reads_exactly_as_one_with_no_labels(self):
        session = tables.TableSession(left_out_answer(), LEFT_OUT_TEXTS)
        plain = self.review_and_composition(session.evaluation())
        true_ranges = ls.true_ranges(LEFT_OUT_TEXTS, [(0, 7, 'neither'), (8, 21, 'segment-1'), (22, 22, 'neither'),
                                                      (23, 28, 'segment-2'), (29, 36, 'neither')])
        for labels in ((checks.LABELS_READ, true_ranges), (checks.LABELS_NOT_READ, 'unreadable'),
                       (checks.LABELS_NOT_READ, 'not_made')):
            with self.subTest(labels=labels[0]):
                evaluation = checks.evaluate(session.template, session.answer, ls.segments_of(LEFT_OUT_TEXTS),
                                             acts=(), typed=session.typed, name_to_print=session.name,
                                             username=session.username, other_templates=session.others,
                                             practice_name=session.practice, labels=labels)
                self.assertEqual(self.review_and_composition(evaluation), plain)
                no_row_mark(self, evaluation)

    def test_a_checks_rows_parts_and_starts_mark_nothing(self):
        session = tables.TableSession(left_out_answer(), LEFT_OUT_TEXTS)
        evaluation = session.evaluation()
        row = evaluation.table_rows[0]
        for starts in ({'state': 'not_read', 'kind': 'unavailable', 'positions': []},
                       {'state': 'read', 'kind': '', 'positions': [14, 22]}):
            with self.subTest(starts=starts['state']):
                check = {'op': 'line_check', 'state': 'checked', 'kind': '', 'context': evaluation.line_context,
                         'run': '', 'job': '', 'lines': [],
                         'rows': [{'id': row['id'], 'text': row['text'], 'verdict': 'doubted', 'quote': 'measuring',
                                   'source': 'dictation'}],
                         'parts': [{'id': f"left_out:{row['id']}", 'text': row['text'], 'left_out': [14],
                                    'answer': 'yes'}],
                         'starts': starts}
                session.acts = [('edit', 1, check)]
                after = session.evaluation()
                self.assertTrue(after.readable, after.reason)
                no_row_mark(self, after)
                self.assertEqual(after.line_check['state'], 'none', 'no fixed line: nothing for a check to read')

    def test_the_automatic_row_checks_own_acts_in_an_older_log_read_fail_closed_and_its_labels_as_nothing(self):
        """The lead's D838 (C) (it supersedes B6c's 'read as nothing' for his acts): an act of his made under another
        claim rule makes the draft unreadable ('replay'); the loop's own labels record is no act of his."""
        session = tables.TableSession(left_out_answer(), LEFT_OUT_TEXTS)
        plain = self.review_and_composition(session.evaluation())
        row = session.evaluation().table_rows[0]
        older = [{'op': 'keep_printed', 'part': f"left_out:{row['id']}", 'text': row['text'], 'asked': [14],
                  'carried': [], 'marks': []},
                 {'op': 'keep_stretch', 'row': row['id'], 'text': row['text']},
                 {'op': 'keep_row', 'row': row['id'], 'text': row['text'], 'check': 1}]
        for op in older:
            with self.subTest(op=op['op']):
                session.acts = [('edit', 1, op)]
                self.assertEqual(session.evaluation().reason, 'replay')
        session.acts = [('edit', 1, {'op': 'labels', 'state': 'read', 'kind': '', 'run': '', 'request': '',
                                     'document': ''})]
        after = session.evaluation()
        self.assertTrue(after.readable, after.reason)
        self.assertEqual(self.review_and_composition(after), plain)

    def test_the_automatic_row_checks_answers_are_refused(self):
        session = tables.TableSession(left_out_answer(), LEFT_OUT_TEXTS)
        evaluation = session.evaluation()
        row = evaluation.table_rows[0]
        self.assertEqual(session.refused({'op': 'keep_printed', 'part': f"left_out:{row['id']}", 'text': row['text']}),
                         'missing')
        self.assertEqual(session.refused({'op': 'keep_stretch', 'row': row['id'], 'text': row['text']}), 'missing')
        self.assertEqual(session.refused({'op': 'keep_row', 'row': row['id'], 'text': row['text'], 'check': 1}),
                         'missing')
        self.assertEqual(session.refused({'op': 'answer', 'question': 'run:14:15', 'choice': 'leave_out',
                                          'key': '0' * 32}), 'shape')
        self.assertEqual(session.refused({'op': 'delete_item', 'item': row['id'], 'part': f"left_out:{row['id']}"}),
                         'shape')

    def test_the_paid_writer_tests_own_shapes_mark_no_row(self):
        """The return (pair 05), and a leg said once for the rows after it (every pair): no mark, no question of a
        row."""
        for raw, texts in ((return_answer(), RETURN_TEXTS), (left_out_answer(), LEFT_OUT_TEXTS)):
            no_row_mark(self, tables.TableSession(raw, texts).evaluation())


class TheDocumentsSayWhatShipsTests(SimpleTestCase):
    """GATE-R6-3 (the lead's D838 (F)): ARCHITECTURE.md and the dictation contract name the two narrow reads and the check
    over each row as PARKED - neither read is made; no table row is counted, checked or holds Sign; a table cell is never
    a Put it back offer while rows are checked by eye - and say what each act of his records (D838 (C))."""

    def test_architecture_names_the_reads_parked(self):
        from django.conf import settings
        text = ' '.join((settings.BASE_DIR / 'ARCHITECTURE.md').read_text(encoding='utf-8').split())
        self.assertIn("PARKED, as it ships (the lead's D833 (B), lane B's B6c and B6d)", text)
        # MOVED by lane B's B6k (the owner's D889 reverses D833 (B-3)): the table checker and its referee are AI reads of
        # a table note too - named, and still no narrow read of (A)'s
        self.assertIn("so neither narrow read below is made, the AI reads of a table note are the note writer's and, since "
                      "the owner's D889, the table checker's and its referee's above", text)

    def test_the_contract_says_no_table_row_is_counted_checked_or_holds_sign_by_eye(self):
        from django.conf import settings
        contract = json.loads((settings.BASE_DIR / 'ops' / 'verification' / 'dictation-contract.json')
                              .read_text(encoding='utf-8'))
        routes = {route['name']: route for route in contract['routes']}
        op = routes['note']['request']['keys']['op']
        self.assertIn("never a table cell while a table note's rows are checked by eye", op)
        for parked in ('keep_row', 'keep_stretch', 'keep_printed', 'answer'):
            self.assertRegex(op, r'\{op: ' + parked + r'[^}]*\} \(PARKED')
        self.assertIn('records the claim rule the act was made under', routes['note']['writes'])
        self.assertIn('unreadable, missing, held', routes['note']['refused'])
        self.assertIn('while rows are checked by eye, as it ships, a table row is never counted or checked',
                      routes['check_lines']['writes'])
        self.assertIn('a table row never holds Sign', routes['sign']['refused'])

    def test_r7_gate_1_no_row_is_checked_or_doubted_as_it_ships(self):
        """R7-GATE-1 (the lead's D843 (D)): Type it's and Add a row's clauses, the review's row item, the discard route's
        two row refusals, the note views' docstrings and checks.py's own say that while rows are checked by eye - as it
        ships - no row is checked or doubted: the check over each row is PARKED."""
        from django.conf import settings
        contract = json.loads((settings.BASE_DIR / 'ops' / 'verification' / 'dictation-contract.json')
                              .read_text(encoding='utf-8'))
        routes = {route['name']: route for route in contract['routes']}
        op = routes['note']['request']['keys']['op']
        type_cell = op[op.index('{op: type_cell'):op.index('{op: add_row')]
        add_row = op[op.index('{op: add_row'):op.index('{op: keep_stretch')]
        for clause in (type_cell, add_row):
            self.assertIn('no row is checked while rows are checked by eye, as it ships', clause)
            self.assertIn('with the PARKED check over each row on, the row is then checked', clause)
        review = routes['detail']['review']
        self.assertIn("a doubted table row's item (kind row, BP-10: PARKED with the check over each row - no row is "
                      "checked or doubted while rows are checked by eye, as it ships, so no such item is drawn)", review)
        self.assertIn('The two _rows refusals (D784) are PARKED with the check over each row',
                      routes['discard']['writes'])
        views_note = ' '.join((settings.BASE_DIR / 'dictation' / 'views_note.py').read_text(encoding='utf-8').split())
        self.assertNotIn('or the table rows the note prints are not checked against his dictation (D609, BP-10)',
                         views_note)
        self.assertIn('while the fixed lines he chose are not checked against his dictation (D609; with the PARKED check '
                      'over each row on, the table rows the note prints too: BP-10)', views_note)
        self.assertIn('the check of the fixed lines he chose (D609) - with the PARKED check over each row on, of each '
                      'table row the note prints too (BP-10); never a row while rows are checked by eye, as it ships',
                      views_note)
        for parked in ("BP-10's keep_row", "D805's keep_stretch", "D811's keep_printed"):
            self.assertIn(f'{parked} (PARKED', views_note)
        docs = ' '.join(checks.__doc__.split())
        self.assertNotIn("A required table with nothing in it is a gap as any required section is; an optional one is "
                         "left out. Before Sign, D609's check reads each row", docs)
        self.assertIn("With the parked check on, D609's check before Sign reads each row as it prints too", docs)

    def test_r8_gate_1_the_row_items_delete_the_labelling_read_and_the_row_check_are_named_parked(self):
        """R8-GATE-1 (round 8, R7-GATE-1's class): the note route's {op: delete_item, item, part} clause, checks.py's Put
        it back sentence, labels.py's WHEN, stage._store_draft's docstring and the discard route's two comments said the
        parked behaviour ships - as it ships, delete_item with a part is refused 'shape' on every table draft (one
        written before B6b included), Put it back never offers a cell, no labelling read is made or stored, and a table
        note's check reads no row. Each now names it PARKED."""
        from django.conf import settings

        from dictation.note import labels, stage
        contract = json.loads((settings.BASE_DIR / 'ops' / 'verification' / 'dictation-contract.json')
                              .read_text(encoding='utf-8'))
        op = {route['name']: route for route in contract['routes']}['note']['request']['keys']['op']
        clause = op[op.index('{op: delete_item, item, part}'):op.index('{op: answer')]
        review = {route['name']: route for route in contract['routes']}['detail']['review']
        self.assertIn("each choice's `choice` is its own id within its item - a used-twice item's 'place:<the sentence "
                      "its act keeps the words in>'", review)
        # lane B's B6j (the lead's D885 (2)): the clause B6f's view wrote (every copy of the same words its claim chose
        # among) went with the copy rules; a cell's same_words is [] and the view tags the copies its cells print
        self.assertIn("carries `same_words` (lane B's B6e, D843 (A) (3)), [] since lane B's B6j (the lead's D885 (2): no "
                      "copy is chosen among)", review)
        self.assertNotIn('every copy of the same words its claim chose among', review)
        self.assertIn('(PARKED with the row items', clause)
        self.assertIn("refused 'shape' while rows are checked by eye, as it ships - a draft written before lane B's "
                      "B6b included", clause)
        self.assertNotIn("a draft written before lane B's B6b only", clause)
        docs = ' '.join(checks.__doc__.split())
        self.assertNotIn('just after the listed ones), a cell among them named by its row and column;', docs)
        self.assertIn('just after the listed ones) - with the parked check on, a cell among them named by its row and '
                      'column, as it ships never a table cell ("Rows checked by eye", below);', docs)
        when = ' '.join(labels.__doc__.split())
        self.assertIn('WHEN (make, for_draft): PARKED with the check over each row - as it ships (rows checked by eye, '
                      'checks.AUTOMATIC_ROW_CHECK off) no labelling read is made, stored or made again at Sign, and a '
                      'labels record reads as none. With the parked check on: made when a draft', when)
        stored = ' '.join(stage._store_draft.__doc__.split())
        self.assertIn('With the PARKED check over each row on, a table template\'s draft is stored with its labels '
                      'record', stored)
        self.assertIn('as it ships (rows checked by eye) none is made or stored', stored)
        # the comments read as words: their line breaks and '#' marks taken out
        source = ' '.join((settings.BASE_DIR / 'dictation' / 'views.py').read_text(encoding='utf-8').replace('#', ' ').split())
        self.assertNotIn('a note whose template has a table - its rows are checked too', source)
        self.assertNotIn("D784: a table note's check reads its rows too, and says so", source)
        self.assertIn('PARKED with the check over each row: with it on its rows are checked too; as it ships '
                      'compose.table_note is false and neither is sent', source)
        self.assertIn("D784, PARKED with the check over each row: with it on, a table note's check reads its rows too, "
                      "and says so (compose.table_note is false as it ships)", source)


class HisActsTests(Fresh):
    """D833: his Edit or Delete of a cell and his Delete the row decide the words the row printed - as a sentence's
    Edit and Delete decide its words in release 4.2 - and never a word it did not print."""

    def test_delete_the_row_decides_its_printed_words_and_never_the_words_beside_them(self):
        session = tables.TableSession(left_out_answer(), LEFT_OUT_TEXTS)
        first = rows_of(session.evaluation())[0]
        after = session.do({'op': 'delete_item', 'item': first.id})
        study = next(item.sentences[0].id for item in after.sections['study'])
        # the row's own words: decided by his Delete, one list entry of that act (positions 8-13 and 15-21)
        [removed] = [entry for entry in after.review()['not_in_note'] if entry['reason'] == 'edit']
        self.assertEqual((removed['positions'], removed['decided']), (list(range(8, 14)) + list(range(15, 22)), True))
        # a word the row did not print is still asked, by itself: its Put it back now offers the sentence printing the
        # nearest printed word before it (the row's are gone) - never a table cell
        [measuring] = [entry for entry in after.review()['not_in_note'] if entry['start'] == 14]
        self.assertEqual(([choice['choice'] for choice in measuring['choices']], measuring['decided'],
                          [offer['sentence'] for offer in measuring['offers']]),
                         ([checks.PUT_BACK, checks.LEAVE_OUT], False, [study]))
        every_word_once(self, after)
        no_row_mark(self, after)

    def test_an_edit_of_a_cell_decides_its_old_words(self):
        session = tables.TableSession(left_out_answer(), LEFT_OUT_TEXTS)
        diameter = next(s.id for s in rows_of(session.evaluation())[0].sentences if s.column == 'diameter')
        after = session.do({'op': 'edit', 'sentence': diameter, 'text': 'seven millimeters'})
        self.assertEqual(cells_of(after, rows_of(after)[0])['diameter'], 'seven millimeters')
        removed = [(entry['start'], entry['end'], entry['decided']) for entry in after.review()['not_in_note']
                   if entry['reason'] == 'edit']
        self.assertEqual(removed, [(15, 17, True)])
        every_word_once(self, after)
        no_row_mark(self, after)

    def test_type_it_and_add_a_row_are_his_and_mark_nothing(self):
        session = tables.TableSession(left_out_answer(), LEFT_OUT_TEXTS)
        first = rows_of(session.evaluation())[0]
        reflux = next(s.id for s in first.sentences if s.column == 'reflux')
        session.do({'op': 'delete', 'sentence': reflux})
        after = session.do({'op': 'type_cell', 'item': first.id, 'column': 'reflux', 'text': 'Typed reflux.'})
        after = session.do({'op': 'add_row', 'section': 'superficial',
                            'cells': [{'column': 'vein', 'text': 'Typed vein'}]})
        self.assertEqual(cells_of(after, rows_of(after)[0])['reflux'], 'Typed reflux.')
        self.assertEqual(len(rows_of(after)), 3)
        every_word_once(self, after)
        no_row_mark(self, after)


def fixed_line_table(case, raw=None):
    """A table dictation in review whose open parts his own answers closed - each entry Leave it out, each gap typed -
    and one question answered by its one-click line (a fixed line), so a check before Sign stands."""
    dictation, _draft = tables.review_dictation(case.membership, raw, template=case.template,
                                                others=[tables.note_support.COLONOSCOPY['id'],
                                                        tables.note_support.EGD['id']])
    clicked = False
    for _ in range(40):
        payload = case.payload(dictation)
        entry = next((entry for entry in payload['not_in_note'] + payload['used_and_set_aside']
                      if any(choice['choice'] == 'leave_out' for choice in entry['choices'])), None)
        if entry is not None:
            case.act(dictation, {'op': 'decide', 'start': entry['start'], 'end': entry['end'], 'choice': 'leave_out'})
            continue
        item = next((item for item in payload['items'] if item['kind'] in ('gap', 'flag')), None)
        if item is None:
            return dictation
        line = next((choice for choice in item['choices'] if not choice['text']), None) if item['kind'] == 'flag' \
            and not clicked else None
        if line is not None:
            clicked = True
            case.act(dictation, line['op'])
            continue
        choice = next(choice for choice in item['choices'] if choice['text'])
        case.act(dictation, dict(choice['op'], **{choice['text']: 'Typed words.'}))
    raise AssertionError('the answers do not end')


class TheCheckReadsItsLinesAloneTests(tables.RouteMixin, LineCheckCase):
    """D833 (B-3): for a table note the check before Sign is release 4.2's line check - its fixed lines alone, the rows
    printed in its Note document as the plain lines they print, no row asked, no content question, no row-start or
    labelling read; a table note with no fixed line is not checked at all. Its words are release 4.2's."""

    def test_the_request_is_release_4_2s_shape_and_names_no_row(self):
        dictation = fixed_line_table(self)
        request, lines, rows, _context = lc.request_now(dictation)
        self.assertEqual((len(lines), rows), (1, []))
        params = request.params
        self.assertEqual(params['system'], linecheck.SYSTEM)
        content = params['messages'][0]['content']
        self.assertEqual([part['type'] for part in content], ['text', 'document', 'document', 'text'])
        self.assertEqual(content[0]['text'], f"{linecheck.LINES_TITLE}\nL1 | {lines[0]['text']}")
        self.assertEqual(content[3]['text'], linecheck.INSTRUCTION)
        self.assertEqual(set(params['output_config']['format']['schema']['properties']), {'lines'})
        note = content[2]['source']['data'].split('\n')
        evaluation = compose.load(dictation).evaluation
        for row in evaluation.table_rows:
            self.assertIn(row['text'], note, 'each row printed as the plain line it prints')
        self.assertFalse(any(line.startswith('[R') for line in note))
        self.assertEqual(linecheck.asked_parts(evaluation), [])

    def test_signs_check_makes_one_run_and_no_read_beside_it(self):
        dictation = fixed_line_table(self)
        self.asked(dictation)
        lc.store_answer(dictation)
        lc.run_queued(dictation, store=False)
        versions = list(dm.DictationRun.objects.filter(dictation=dictation, purpose=dm.DictationRun.CHECK_LINES)
                        .values_list('adapter_version', flat=True))
        self.assertEqual(versions, [linecheck.REQUEST_VERSION])
        [result] = [edit.op for edit in dm.NoteEdit.objects.filter(draft__dictation=dictation)
                    if edit.op.get('op') == 'line_check']
        self.assertEqual((result.get('rows', []), result.get('parts', []), result.get('starts')), ([], [], None))
        payload = self.payload(dictation)
        self.assertEqual(payload['line_check']['state'], 'done')
        self.assertFalse([item for item in payload['items'] if item['kind'] in ROW_MARK_KINDS])

    def test_a_table_note_with_no_fixed_line_is_not_checked(self):
        dictation = self.table()
        payload = self.payload(dictation)
        self.assertEqual((payload['line_check']['state'], payload['can_sign']), ('none', True))
        response = self.post(dictation, 'check-lines', {'draft': payload['draft']})
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()['error'], 'This note holds no line to check.')

    def test_a_check_queued_while_the_note_held_no_fixed_line_ends_with_nothing_checked_or_sent(self):
        dictation = self.table()
        draft = compose.live_draft(dictation)
        dm.DictationJob.objects.create(dictation=dictation, kind=dm.DictationJob.CHECK_LINES, requested_by=self.user,
                                       params={'draft': draft.pk})
        self.assertEqual(lc.run_queued(dictation, store=False), dm.DictationJob.CANCELLED)
        job = dm.DictationJob.objects.get(dictation=dictation, kind=dm.DictationJob.CHECK_LINES)
        self.assertEqual(job.error, linecheck.NOTHING_TO_CHECK, 'release 4.2\'s words: the note holds no fixed line')
        self.assertFalse(dm.DictationRun.objects.filter(dictation=dictation, purpose=dm.DictationRun.CHECK_LINES)
                         .exists(), 'nothing sent')

    def test_a_labels_record_is_never_read_while_rows_are_checked_by_eye(self):
        dictation = self.table()
        ls.record(compose.live_draft(dictation), 'not_read', kind='unavailable')
        with mock.patch.object(note_labels, 'for_evaluation', side_effect=AssertionError('a labels record was read')):
            evaluation = compose.load(dictation).evaluation
        self.assertTrue(evaluation.by_eye)
        no_row_mark(self, evaluation)

    def test_the_checks_words_for_a_table_note_are_release_4_2s(self):
        dictation = fixed_line_table(self)
        self.assertFalse(compose.table_note(dictation), 'no table note wording: its rows are not checked')
        response = self.post(dictation, 'sign', {'shown_sha256': self.payload(dictation)['shown_sha256']})
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()['error'], 'The lines you chose are checked against your dictation before you '
                                                   'sign. Press Sign to check them.')


class TheWriterIsAskedOnceTests(TableAnswerCase):
    """D833 (B-3): a table template's draft is stored after the writer's one send - no labelling read made, no labels
    record kept - and Write it again likewise."""

    def test_a_table_draft_is_written_by_one_send_and_carries_no_labels_record(self):
        dictation, _transcript, job = self.table_dictation()
        writer = FakeWriter(dictation, [written(tables.tag(tables.table_answer()))])
        outcome = self.run_stage(writer, job)
        self.assertEqual((outcome.state, len(writer.sends)), (dm.DictationJob.SUCCEEDED, 1))
        self.assertNotEqual(writer.sends[0].params['system'], note_labels.LABELS_SYSTEM)
        self.assertFalse(dm.DictationRun.objects.filter(dictation=dictation,
                                                        adapter_version=note_labels.LABELS_VERSION).exists())
        self.assertFalse([edit for edit in dm.NoteEdit.objects.filter(draft__dictation=dictation)
                          if edit.op.get('op') == 'labels'])
        evaluation = compose.load(dm.Dictation.objects.get(pk=dictation.pk)).evaluation
        self.assertTrue(evaluation.by_eye)
        no_row_mark(self, evaluation)

    def test_write_it_again_is_the_writers_one_send_again_and_no_read(self):
        dictation, _transcript, job = self.table_dictation()
        self.run_stage(FakeWriter(dictation, [written(tables.tag(tables.table_answer()))]), job)
        dm.DictationJob.objects.filter(pk=job.pk).update(state=dm.DictationJob.SUCCEEDED)
        # MOVED by lane B's B6k (the owner's D889): the stage queued the table check with the draft, and Write it again
        # waits for it - the loop runs it (its read answered as agreeing) first; it is its own job, never the writer's
        from studio.fable import client as fable_client
        from tests import dictation_table_checker_support as checker_support
        from tests.test_dictation_stage import message
        [check] = dm.DictationJob.objects.filter(dictation=dictation, kind=dm.DictationJob.CHECK_TABLE)
        agreeing = checker_support.agreeing_answer(compose.load(dictation).evaluation)
        checked = FakeWriter(dictation, [fable_client.message_outcome(message(agreeing), sent=True)])
        self.assertEqual(self.loop(checked, check), dm.DictationJob.SUCCEEDED)
        response = self.write_again(self.template.id, dictation)
        self.assertEqual(response.status_code, 200, response.content[:300])
        [again] = self.queued(dictation)
        writer = FakeWriter(dictation, [written(tables.tag(tables.table_answer()))])
        self.assertEqual(self.loop(writer, again), dm.DictationJob.SUCCEEDED)
        self.assertEqual(len(writer.sends), 1, 'the writer once; no labelling read')
        self.assertFalse(dm.DictationRun.objects.filter(dictation=dictation,
                                                        adapter_version=note_labels.LABELS_VERSION).exists())
        self.assertEqual(len(self.drafts(dictation)), 2)
        evaluation = compose.load(dm.Dictation.objects.get(pk=dictation.pk)).evaluation
        self.assertTrue(evaluation.by_eye)
        no_row_mark(self, evaluation)

    def test_the_writers_request_is_the_one_it_was(self):
        dictation, transcript, job = self.table_dictation()
        writer = FakeWriter(dictation, [written(tables.tag(tables.table_answer()))])
        self.run_stage(writer, job)
        others = library.other_templates(self.template, [tables.CATEGORY])
        from dictation.note import schema
        expected = note_request.build(self.template, others, transcript.segments,
                                      schema.answer_schema(self.template, tuple(other.id for other in others)))
        self.assertEqual(writer.sends[0].sha256, expected.sha256)
        self.assertEqual(copy.deepcopy(writer.sends[0].params), expected.params)


def by_eye_presses(evaluation) -> list:
    """Every press the review offers a table note now, each (op, the words its button names, the sentences it may
    change): an entry's Put it back into each sentence offered and its Leave it out, each row's Delete the row, each
    dictated cell's Edit and Delete, Type it in an empty cell, each table's Add a row."""
    out = []
    review = evaluation.review()
    for entry in review['not_in_note'] + review['used_and_set_aside']:
        span = {'op': 'decide', 'start': entry['start'], 'end': entry['end']}
        holding = {s for position in entry['used_positions'] for s in evaluation.printed.get(position, ())}
        for choice in entry['choices']:
            if choice['choice'] == checks.PUT_BACK and entry['offers']:
                for offer in entry['offers']:
                    out.append((dict(span, choice=checks.PUT_BACK, sentence=offer['sentence']), set(entry['positions']),
                                {offer['sentence']}))
            else:
                out.append((dict(span, choice=choice['choice']), set(entry['positions']), holding))
    for section in evaluation.template.sections:
        if section['shape'] != checks.TABLE:
            continue
        columns = [column for column, _title in section['columns']]
        for item in [item for item in evaluation.sections[section['key']] if item.row]:
            ids = {sentence.id for sentence in item.sentences}
            printed = set().union(*(s.positions for s in item.sentences if s.kind == checks.DICTATED))
            out.append(({'op': 'delete_item', 'item': item.id}, printed, ids))
            for sentence in item.sentences:
                if sentence.kind == checks.DICTATED and sentence.positions:
                    out.append(({'op': 'edit', 'sentence': sentence.id, 'text': 'Typed words.'},
                                set(sentence.positions), {sentence.id}))
                    out.append(({'op': 'delete', 'sentence': sentence.id}, set(sentence.positions), {sentence.id}))
            for column in columns:
                cell = next((s for s in item.sentences if s.column == column), None)
                if cell is None or not evaluation.sentence_text(cell):
                    out.append(({'op': 'type_cell', 'item': item.id, 'column': column, 'text': 'Typed words.'}, set(),
                                {cell.id} if cell is not None else set()))
        out.append(({'op': 'add_row', 'section': section['key'], 'cells': [{'column': columns[0], 'text': 'Typed.'}]},
                    set(), set()))
    return out


def snapshot(evaluation) -> dict:
    return {sentence.id: (sentence.kind, evaluation.sentence_text(sentence), frozenset(sentence.positions))
            for key in evaluation.template.section_keys for item in evaluation.sections[key]
            for sentence in item.sentences}


def by_eye_walk(session, rng, *, steps):
    """A random walk of his presses on a table note as it ships; the violations found, each with its step: a left-out
    word asked twice or not at all (and decided by no standing act of his), a word decided or printed that the press's
    button does not name, a sentence changed that the press does not name, a row mark."""
    from tests.test_dictation_tables_property import deciders, violations
    found, evaluation = [], session.evaluation()

    def marks(state):
        out = [item['kind'] for item in state.open if item['kind'] in ROW_MARK_KINDS or item.get('marks')]
        out += [section['starts_unread'] for section in state.review()['sections'] if section['shape'] == 'table'
                and section['starts_unread']]
        return out
    found += [(0, each) for each in violations(evaluation) + marks(evaluation)]
    for step in range(1, steps + 1):
        options = by_eye_presses(evaluation)
        if not options:
            break
        op, named, may_change = rng.choice(options)
        before, before_printed = snapshot(evaluation), set(evaluation.printed)
        before_done = set(deciders(evaluation))
        try:
            after = session.do(op)
        except checks.OpRefused:
            continue
        kind, act = ('decision' if session.acts[-1][0] == 'decision' else 'edit'), session.acts[-1][1]
        by = deciders(after)
        newly = {position for position in set(by) - before_done if by[position] == (kind, act)}
        newly |= set(after.printed) - before_printed
        found += [(step, ('decides_unnamed', op['op'], position)) for position in sorted(newly - named)]
        changed = {sentence for sentence, shown in before.items() if snapshot(after).get(sentence) != shown}
        found += [(step, ('changes_unnamed', op['op'], sentence)) for sentence in sorted(changed - may_change)]
        found += [(step, each) for each in violations(after) + marks(after)]
        evaluation = after
    return found


class TheGuaranteeHoldsInEveryStateOfAWalkTests(Fresh):
    """D833 (B-2), (B-3) as a property, on the true-label generators' table notes (tests/dictation_label_truth.py: clean
    tables, seeded merges, swaps, shifts and copies, remarks, brief 8's shapes, round 5's inputs, the named cases - every
    shape the automatic row check was measured on) and on this module's own: in every state of a random walk of his
    presses, every left-out word is asked by exactly one open entry or decided by a standing act of his; no press
    decides or prints a word its button does not name, nor changes a sentence it does not name; no row is marked."""

    def test_every_left_out_word_is_asked_once_and_no_row_is_marked_in_every_state(self):
        from tests import dictation_label_truth as truth
        from tests.test_dictation_tables_property import families
        rng = random.Random(833)
        cases = families()
        self.assertGreater(len(cases), 60)
        bad, presses = [], 0
        for case in cases:
            session = tables.TableSession(case['raw'], list(case['texts']), template=truth.template())
            found = by_eye_walk(session, rng, steps=14)
            presses += len(session.acts)
            bad += [(case['name'], each) for each in found]
        for raw, texts in ((return_answer(), RETURN_TEXTS), (left_out_answer(), LEFT_OUT_TEXTS)):
            for _ in range(6):
                session = tables.TableSession(raw, texts)
                bad += [(texts[1], each) for each in by_eye_walk(session, rng, steps=14)]
                presses += len(session.acts)
        self.assertEqual(bad, [])
        self.assertGreater(presses, 500)
