"""THE MERGED-ROW DESIGN for table sections (the lead's D811, after Fable 5.2's answer to brief 4; lane B's B5). Plumbing
on word positions only - no word list, no word class, nothing that reads what a word means (D568, D679): meaning is the
AI's (the two narrow reads) or the doctor's. Made-up words only; no provider call (every read's answer is built here
and read by the read's own reader).

1. BOTH ROWS MARKED. A printed cell's value traced to another row's window ("said with row N") whose words sit UNPRINTED
   in row N's window marks row N too, in ONE item with the row that took them (as a swap's); a copy of words row N
   prints itself marks only the copying row; after his Keep of the taking row, row N - its part's words now printing in
   another row - stays marked until its own answer.
2. ROW ITEMS BY POSITION. A row's left-out words inside its window (its anchor to the next anchor, a word printed
   elsewhere, or the end), and a table's left-out words before its first anchor, are ONE row item each - not one-by-one
   entries: the item quotes that part of the dictation, names each word group with its reason, says what the row
   prints, and answers Keep the row as printed (an override tied to the row's exact content and its left-out words,
   which stay out; any change reopens it), Edit a cell (typed, never matched), Delete the row (its part's words decided
   by that delete) and Add a row. No answer pre-selected. A row item is not a flag: MARKED is a separate state.
3. THE AI ONLY ADDS MARKS. A row-start read (where the doctor starts each new segment) marks the row whose window holds
   a start, after its anchor, whose words are left out (the part before a table's first row likewise); the content
   question folded into the row check marks a row item answered yes or unsure. No read removes a mark or answers an
   item; a failed read adds none and says so.
4. THE SEEDED MERGES (tests/dictation_seeded_merges.py): with the reads giving nothing, every merge's dropped words sit
   in exactly ONE item (B = 0); with an oracle row-start read every merge marks a row (A = 0); swaps and shifts miss
   nothing and mark no innocent row, and a shift marks the row that lost its value; D, the clean rows carrying a row
   item, is printed, not asserted.
"""
import json
import random
import sys

from django.test import SimpleTestCase

from dictation import library
from dictation.note import checks, linecheck
from tests import dictation_note_support as ns
from tests import dictation_seeded_merges as merges
from tests.test_dictation_tables_repair2 import rows, session, unanswerable
from tests.test_dictation_tables_stretch import BASE, base, broken, cell_of, port, shown, single, stretch_items
from tests.dictation_table_support import AutomaticRowCheck  # D833 (B): (A) is tested with its gate on

LEFT_OUT = 'left_out'


def part_of(row_id):
    return f'{LEFT_OUT}:{row_id}'


def before(section='superficial'):
    return f'{LEFT_OUT}:before:{section}'


def left_items(evaluation):
    """{part id: open item} of the row items (kind left_out)."""
    return {item['id']: item for item in evaluation.open if item['kind'] == LEFT_OUT}


def item_shown(evaluation, item_id):
    return next(item for item in evaluation.review()['items'] if item['id'] == item_id)


def row_line(evaluation, row_number, section='superficial'):
    row = rows(evaluation, section)[row_number - 1]
    lines = [line['text'] for line in evaluation.review()['lines'] if line['kind'] == 'row' and line['item'] == row.id]
    return lines[0] if lines else ''


def entries_of(evaluation):
    return {(entry['start'], entry['end']): entry for entry in evaluation.review()['not_in_note']}


def stretch_rows(evaluation):
    """[[row places among the writer's rows, 1-based]] of each stretch item (the marked rows' items), in order."""
    stored = [item.id for item in evaluation.sections['superficial'] if item.row]
    return [sorted(stored.index(row) + 1 for row in item['rows']) for item in stretch_items(evaluation)]


def checked(work, *, parts=None, starts=None):
    """The check the dictation loop appends now, read by the check's own readers: every line and row agrees; each row item
    answered as ``parts`` says ({part id: 'yes' | 'no' | 'unsure'}, 'no' by default); and, when ``starts`` is given, the
    row-start read's answer - its quotes read by linecheck.read_starts, or 'failed' (a read that could not be made)."""
    evaluation = work.evaluation()
    _request, lines, row_list, context = asked_now(work)
    asked_parts = linecheck.asked_parts(evaluation)
    parts = parts or {}
    answer = {}
    if lines:
        answer['lines'] = [{'id': f'L{at}', 'contradicted': False, 'quote': ''} for at in range(1, len(lines) + 1)]
    if row_list:
        answer['rows'] = [{'id': f'R{at}', 'wrong': False, 'quote': ''} for at in range(1, len(row_list) + 1)]
    if asked_parts:
        answer['parts'] = [{'id': f'P{at}', 'says': parts.get(part['id'], 'no')} for at, part in enumerate(asked_parts, 1)]
    line_verdicts, row_verdicts, part_verdicts = linecheck.read_full(
        json.dumps(answer), lines, row_list, asked_parts, ns.segs(*work.texts), evaluation)
    read = None
    if starts == 'failed':
        read = {'state': 'not_read', 'kind': 'unreadable', 'positions': []}
    elif starts is not None:
        read = {'state': 'read', 'kind': '', 'positions': linecheck.read_starts(json.dumps({'starts': starts}),
                                                                                evaluation)}
    work.edits += 1
    work.acts.append(('edit', work.edits, linecheck.result_op(context=context, lines=line_verdicts, rows=row_verdicts,
                                                            parts=part_verdicts, starts=read, state='checked',
                                                            job=work.edits)))
    return work.evaluation()


def asked_now(work):
    from tests.test_dictation_line_check_principles import asked_now as principles_asked
    return principles_asked(work)


# --- 1. BOTH ROWS MARKED ------------------------------------------------------------------------------------------------

class BothRowsMarkedTests(AutomaticRowCheck, SimpleTestCase):
    maxDiff = None

    def setUp(self):
        self.addCleanup(library._loaded.clear)

    def test_6_the_column_pulled_up_marks_the_row_that_lost_its_value_in_one_item_with_the_rows_that_took(self):
        """Case 6 (a skipped measurement pulling the Diameter column up a row): rows 2, 3 and 4 each hold the value said
        in the next row's part, which sits unprinted there; so rows 3, 4 and 5 are marked too - row 5, which lost its
        value, among them (D805 alone broke rows 2-4) - all in ONE item, each row with its own answers."""
        work = single('6')
        evaluation = work.evaluation()
        self.assertEqual(broken(evaluation), [2, 3, 4, 5])
        self.assertEqual(stretch_rows(evaluation), [[2, 3, 4, 5]], 'one item')
        (opened,) = stretch_items(evaluation)
        item = item_shown(evaluation, opened['id'])
        self.assertEqual(item['label'], checks.STRETCH_GROUP_LABEL)
        self.assertIn("Superficial veins, row 5: you dictated 'femoral vein six millimeters reflux no.'. Its part of your "
                      "dictation holds 'six millimeters', which the note writer gave to Superficial veins, row 4.",
                      item['detail'])
        self.assertIn("Its part of your dictation holds 'four millimeters', which the note writer gave to Superficial "
                      'veins, row 2.', item['detail'])
        row_5 = rows(evaluation)[4]
        self.assertEqual([(choice['label'], choice['text'], choice['op']) for choice in item['choices'][-3:]], [
            ('Keep Superficial veins, row 5', '', {'op': checks.KEEP_STRETCH, 'row': row_5.id,
                                                   'text': 'Vein and segment: femoral vein; Reflux: reflux no.'}),
            ('Type Superficial veins, row 5, Diameter', 'text', {'op': 'type_cell', 'item': row_5.id,
                                                                'column': 'diameter'}),
            ('Delete Superficial veins, row 5', '', {'op': 'delete_item', 'item': row_5.id})])
        # the words the item carries are no row item's: each traced value is the marked item's alone
        self.assertEqual(left_items(evaluation), {})
        self.assertEqual(unanswerable(evaluation), [])

    def test_a_shift_marks_the_row_that_lost_its_value(self):
        """Row 4's diameter given to row 5, which said none: row 5 breaks (its Diameter said with row 4) and row 4 is
        marked in the same item (its part holds the value, unprinted)."""
        shifted = base()
        shifted[4]['diameter'] = 'three millimeters'
        del shifted[3]['diameter']
        evaluation = session(*port(BASE.replace('femoral vein six millimeters', 'femoral vein'), shifted)).evaluation()
        self.assertEqual(stretch_rows(evaluation), [[4, 5]])
        item = item_shown(evaluation, stretch_items(evaluation)[0]['id'])
        self.assertEqual(item['label'], checks.STRETCH_GROUP_LABEL)
        self.assertIn("Superficial veins, row 4: you dictated 'small saphenous vein calf three millimeters reflux yes.'. "
                      "Its part of your dictation holds 'three millimeters', which the note writer gave to Superficial "
                      'veins, row 5.', item['detail'])

    def test_a_copy_of_words_the_row_prints_itself_marks_only_the_copying_row(self):
        """Case 12: row 5 given 'four millimeters', which row 3 said and prints itself - only row 5 is marked."""
        evaluation = single('12').evaluation()
        self.assertEqual(stretch_rows(evaluation), [[5]])
        self.assertEqual(item_shown(evaluation, stretch_items(evaluation)[0]['id'])['label'], checks.STRETCH_LABEL)

    def test_words_the_rows_own_edit_decided_never_mark_it(self):
        """Case 12 (row 5 given 'four millimeters', which row 3 says and prints): only row 5 is marked. He then types row
        3's Diameter over its dictated words - his edit decides them - so the copy row 5's value is traced to is now row
        3's own decided words: they no longer wait unprinted in its part, and row 3 is not marked for them (found by the
        locality property: an act elsewhere freeing a copy moved a mark off a row, B5)."""
        work = single('12')
        evaluation = work.evaluation()
        typed = work.do({'op': 'edit', 'sentence': cell_of(evaluation, 3, 'diameter').id, 'text': 'four millimeters'})
        self.assertEqual(stretch_rows(typed), [[5]])
        self.assertIn("Diameter 'four millimeters' was said with Superficial veins, row 3.",
                      item_shown(typed, stretch_items(typed)[0]['id'])['detail'])

    def test_a_swap_stays_one_pair_item(self):
        """Case 2: each of the two rows holds the other's value - the pair's item, as before."""
        evaluation = single('2').evaluation()
        self.assertEqual(stretch_rows(evaluation), [[1, 4]])
        self.assertEqual(item_shown(evaluation, stretch_items(evaluation)[0]['id'])['label'], checks.STRETCH_PAIR_LABEL)

    def test_his_keep_of_the_taking_row_leaves_the_row_that_lost_it_marked_until_its_own_answer(self):
        """7b: row 4 holds row 3's 'reflux no.'. His Keep of row 4 claims the words where they were said - in row 3's
        part, after row 3's last printed word - so row 3, whose part's words now print in row 4, stays marked, alone,
        until his own answer: Keep it as it prints, Type its Reflux, or Delete it."""
        work = single('7b')
        evaluation = work.evaluation()
        self.assertEqual(stretch_rows(evaluation), [[3, 4]])
        row_3, row_4 = rows(evaluation)[2], rows(evaluation)[3]
        keep_4 = next(choice['op'] for choice in item_shown(evaluation, stretch_items(evaluation)[0]['id'])['choices']
                      if choice['op'].get('op') == checks.KEEP_STRETCH and choice['op']['row'] == row_4.id)
        kept = work.do(keep_4)
        self.assertEqual(stretch_rows(kept), [[3]])
        item = item_shown(kept, stretch_items(kept)[0]['id'])
        self.assertEqual(item['label'], checks.STRETCH_TAKEN_LABEL)
        self.assertIn("Its part of your dictation holds 'reflux no.', which prints in Superficial veins, row 4, Reflux.",
                      item['detail'])
        self.assertEqual([choice['label'] for choice in item['choices']], ['Keep the row', 'Type Reflux', 'Delete the row'])
        keep_3 = next(choice['op'] for choice in item['choices'] if choice['op']['op'] == checks.KEEP_STRETCH)
        self.assertEqual(keep_3, {'op': checks.KEEP_STRETCH, 'row': row_3.id, 'text': row_line(kept, 3)})
        done = work.do(keep_3)
        self.assertEqual(stretch_items(done), [])
        self.assertEqual(left_items(done), {})
        # any change of row 3 reopens it: his Keep held that exact row
        changed = work.do({'op': 'edit', 'sentence': cell_of(done, 3, 'diameter').id, 'text': 'five millimeters'})
        self.assertEqual(stretch_rows(changed), [[3]])

    def test_the_keep_of_a_row_that_claims_inside_another_rows_stretch_marks_that_row_before_and_after(self):
        """Row 1 given row 3's 'four millimeters' (row 3 given no diameter): rows 1 and 3 are one item from the start
        (D805 broke row 1 alone, and row 3 only after his Keep of row 1); after that Keep row 3 stays marked - the words
        now print in row 1, inside row 3's stretch."""
        shifted = base()
        shifted[0]['diameter'] = 'four millimeters'
        del shifted[2]['diameter']
        work = session(*port(BASE.replace('junction seven millimeters', 'junction'), shifted))
        evaluation = work.evaluation()
        self.assertEqual(stretch_rows(evaluation), [[1, 3]])
        row_1 = rows(evaluation)[0]
        keep = next(choice['op'] for choice in item_shown(evaluation, stretch_items(evaluation)[0]['id'])['choices']
                    if choice['op'].get('op') == checks.KEEP_STRETCH and choice['op']['row'] == row_1.id)
        kept = work.do(keep)
        self.assertEqual(stretch_rows(kept), [[3]])
        self.assertIn("Inside this row's part of your dictation the note prints other words: 'four millimeters'.",
                      item_shown(kept, stretch_items(kept)[0]['id'])['detail'])


# --- 2. ROW ITEMS BY POSITION -------------------------------------------------------------------------------------------

ROW_3_PRINTS = 'Vein and segment: great saphenous vein knee; Diameter: four millimeters; Reflux: reflux yes.'


class RowItemTests(AutomaticRowCheck, SimpleTestCase):
    maxDiff = None

    def setUp(self):
        self.addCleanup(library._loaded.clear)

    def test_11_two_dictated_rows_merged_into_one_are_one_row_item_with_its_words_and_answers(self):
        """Case 11: the calf row merged into the knee row (its reflux taken, the rest dropped) - no row breaks (D807's
        gap), and the dropped words are ONE row item of the knee row: the dictation of its part quoted, the words left
        out named with their reason, what it prints; Keep the row as printed, Edit each cell, Delete the row, Add a
        row - no answer pre-selected. Fixed words, pinned."""
        work = single('11')
        evaluation = work.evaluation()
        self.assertEqual(broken(evaluation), [])
        row_3 = rows(evaluation)[2]
        self.assertEqual(list(left_items(evaluation)), [part_of(row_3.id)])
        opened = left_items(evaluation)[part_of(row_3.id)]
        self.assertEqual((opened['row'], opened['section'], opened['positions'], opened['marks']),
                         (row_3.id, 'superficial', list(range(24, 32)), []))
        item = item_shown(evaluation, part_of(row_3.id))
        self.assertEqual((item['kind'], item['label']), (LEFT_OUT, checks.LEFT_OUT_LABEL))
        # the lead's D818 (moved): the item says where words of another section go (F, ROWS-R4-7) and what its own Delete
        # the row leaves out (E, ROWS-R4-1)
        self.assertEqual(item['detail'], (
            "Superficial veins, row 3: you dictated 'great saphenous vein knee four millimeters reflux no. small "
            "saphenous vein calf three millimeters reflux yes.'. Not in the note: 'reflux no. small saphenous vein calf "
            "three millimeters' (Not placed in the note). " + checks.LEFT_OUT_WORDS['elsewhere'] + " It prints: '"
            + ROW_3_PRINTS + "'. Delete the row takes '" + ROW_3_PRINTS + "' out of the note and leaves out every word "
            "of its part: 'reflux no. small saphenous vein calf three millimeters'."))
        self.assertEqual(item['sentences'], [s.id for s in row_3.sentences])
        vein, diameter, reflux = (cell_of(evaluation, 3, column) for column in ('vein', 'diameter', 'reflux'))
        self.assertEqual([(choice['label'], choice['text'], choice['op']) for choice in item['choices']], [
            ('Keep the row as printed', '', {'op': checks.KEEP_PRINTED, 'part': part_of(row_3.id), 'text': ROW_3_PRINTS}),
            ('Edit Vein and segment', 'text', {'op': 'edit', 'sentence': vein.id}),
            ('Edit Diameter', 'text', {'op': 'edit', 'sentence': diameter.id}),
            ('Edit Reflux', 'text', {'op': 'edit', 'sentence': reflux.id}),
            ('Delete the row', '', {'op': 'delete_item', 'item': row_3.id, 'part': part_of(row_3.id)}),
            ('Add a row', '', {'op': 'add_row', 'section': 'superficial'})])
        self.assertEqual(len({choice['choice'] for choice in item['choices']}), 6, 'each choice its own id')
        self.assertNotIn('default', json.dumps(item), 'no answer pre-selected')
        # the words are no one-by-one entry: shown on the list without a choice, named by the item that answers them
        entry = entries_of(evaluation)[(24, 32)]
        self.assertEqual((entry['choices'], entry['offers'], entry['decided'], entry['within']),
                         ([], [], False, part_of(row_3.id)))
        self.assertNotIn('entry:24:32', [item['id'] for item in evaluation.open])
        self.assertEqual(unanswerable(evaluation), [])

    def test_an_entry_inside_a_rows_part_is_answered_only_by_its_rows_item_and_holds_no_cell(self):
        """Case 9: the filler and the self-correction inside the knee row's part are its row item's - each keeps its
        reason; neither is decided one by one (refused, nothing appended), and neither holds a cell, so the item's Edit
        of a cell beside them is not refused."""
        work = single('9')
        evaluation = work.evaluation()
        row_3 = rows(evaluation)[2]
        item = item_shown(evaluation, part_of(row_3.id))
        self.assertIn("Not in the note: 'uh' (Filler), 'measures four i mean' (Self-correction).", item['detail'])
        for start, end in ((22, 23), (23, 27)):
            self.assertEqual(entries_of(evaluation)[(start, end)]['within'], part_of(row_3.id))
            self.assertEqual(work.refused({'op': 'decide', 'start': start, 'end': end, 'choice': 'leave_out'}), 'choice')
        self.assertEqual(evaluation.holds, {})
        edited = work.do({'op': 'edit', 'sentence': cell_of(evaluation, 3, 'diameter').id, 'text': 'six millimeters'})
        self.assertEqual(edited.sentence_text(cell_of(edited, 3, 'diameter')), 'six millimeters')

    def test_words_his_edit_took_out_stay_decided_and_are_shown_only(self):
        """Case 9, his Edit of the knee row's Diameter: its dictated words are his edit's (decided, shown with their
        reason) and the item asks only about the words still undecided."""
        work = single('9')
        evaluation = work.evaluation()
        edited = work.do({'op': 'edit', 'sentence': cell_of(evaluation, 3, 'diameter').id, 'text': 'six millimeters'})
        row_3 = rows(edited)[2]
        opened = left_items(edited)[part_of(row_3.id)]
        self.assertEqual(opened['positions'], [22, 23, 24, 25, 26], 'the undecided words only')
        self.assertIn("'six millimeters' (Removed by your edit)", item_shown(edited, part_of(row_3.id))['detail'])

    def test_keep_the_row_as_printed_holds_only_that_exact_row_and_its_left_out_words(self):
        """Keep the row as printed answers the item - the left-out words stay out, shown decided - and holds only that
        exact row: pressed twice it is refused `missing`; with other text `choice`; any change of the row reopens it."""
        work = single('11')
        evaluation = work.evaluation()
        row_3 = rows(evaluation)[2]
        keep = {'op': checks.KEEP_PRINTED, 'part': part_of(row_3.id), 'text': ROW_3_PRINTS}
        self.assertEqual(work.refused(dict(keep, text='Vein and segment: something else')), 'choice')
        kept = work.do(keep)
        self.assertEqual(left_items(kept), {})
        entry = entries_of(kept)[(24, 32)]
        self.assertEqual((entry['decided'], entry['decision'], entry['choices']), (True, checks.LEAVE_OUT, []))
        self.assertEqual(work.refused(keep), 'missing', 'pressed twice: the item is answered')
        self.assertEqual(row_line(kept, 3), ROW_3_PRINTS, 'nothing printed changed')
        changed = work.do({'op': 'edit', 'sentence': cell_of(kept, 3, 'reflux').id, 'text': 'reflux no'})
        reopened = left_items(changed)[part_of(row_3.id)]
        self.assertEqual(reopened['positions'], list(range(24, 32)))
        self.assertIn(f"It prints: '{row_line(changed, 3)}'.", item_shown(changed, part_of(row_3.id))['detail'])

    def test_his_keep_the_row_as_printed_holds_its_left_out_words_too(self):
        """7b with a filler in the knee row's part: its row item (the filler) kept as printed; then his Keep of row 4 claims
        row 3's 'reflux no.' where it was said - the knee row's line is unchanged, but the words its part leaves out are
        not those he kept it with, so its item is asked again."""
        spoken = BASE.replace('small saphenous vein calf three millimeters reflux yes',
                              'small saphenous vein calf three millimeters').replace(
            'great saphenous vein knee four', 'great saphenous vein knee uh four')
        slipped = base()
        slipped[3]['reflux'] = 'reflux no.'
        del slipped[2]['reflux']
        work = session(*port(spoken, slipped, set_aside=[{'segment': 'S1', 'words': 'uh', 'why': 'filler',
                                                          'kept_as': []}]))
        evaluation = work.evaluation()
        row_3, row_4 = rows(evaluation)[2], rows(evaluation)[3]
        part = part_of(row_3.id)
        self.assertEqual(left_items(evaluation)[part]['positions'], [22], 'the filler; the traced words are row 4\'s item\'s')
        kept = work.do({'op': checks.KEEP_PRINTED, 'part': part, 'text': row_line(evaluation, 3)})
        self.assertNotIn(part, left_items(kept))
        keep_4 = next(choice['op'] for choice in item_shown(kept, stretch_items(kept)[0]['id'])['choices']
                      if choice['op'].get('op') == checks.KEEP_STRETCH and choice['op']['row'] == row_4.id)
        after = work.do(keep_4)
        self.assertEqual(row_line(after, 3), row_line(kept, 3), "the knee row's line unchanged")
        self.assertIn(part, left_items(after), 'its left-out words changed: asked again')

    def test_words_an_act_on_another_row_took_out_are_this_rows_item_to_ask_again(self):
        """7b: his Keep of row 4 prints row 3's 'reflux no.' in row 4; he keeps row 3 as it prints; then his Edit of row
        4's Reflux takes those words out of the note - an act on row 4, never row 3's decision: row 3's item asks about
        them again."""
        work = single('7b')
        evaluation = work.evaluation()
        row_3, row_4 = rows(evaluation)[2], rows(evaluation)[3]
        keep_4 = next(choice['op'] for choice in item_shown(evaluation, stretch_items(evaluation)[0]['id'])['choices']
                      if choice['op'].get('op') == checks.KEEP_STRETCH and choice['op']['row'] == row_4.id)
        work.do(keep_4)
        kept = work.do({'op': checks.KEEP_STRETCH, 'row': row_3.id, 'text': row_line(work.evaluation(), 3)})
        self.assertEqual((stretch_items(kept), left_items(kept)), ([], {}))
        edited = work.do({'op': 'edit', 'sentence': cell_of(kept, 4, 'reflux').id, 'text': 'reflux yes'})
        self.assertEqual(left_items(edited)[part_of(row_3.id)]['positions'], [24, 25])

    def test_delete_the_row_decides_its_parts_words(self):
        """A deleted row's words are decided by that delete: every word of its part - its cells' and the words it left
        out - is his edit's, shown only; no item is left. Since the lead's D818 (E) (moved) the Delete that does so while
        the row item asks is the item's own (naming its part, saying every word it leaves out); the row line's is held."""
        work = single('11')
        evaluation = work.evaluation()
        row_3 = rows(evaluation)[2]
        self.assertEqual(work.refused({'op': 'delete_item', 'item': row_3.id}), 'held')
        deleted = work.do({'op': 'delete_item', 'item': row_3.id, 'part': part_of(row_3.id)})
        self.assertNotIn(row_3.id, [row.id for row in rows(deleted)])
        self.assertEqual(left_items(deleted), {})
        listed = [entry for entry in deleted.review()['not_in_note'] if entry['start'] < 34 and entry['end'] > 18]
        self.assertEqual([(entry['start'], entry['end'], entry['reason'], entry['decided']) for entry in listed],
                         [(18, 34, checks.EDITED, True)])
        self.assertEqual(deleted.open, [item for item in deleted.open if item['kind'] != LEFT_OUT])

    def test_edit_a_cell_is_typed_never_matched_and_add_a_row_adds_his_typed_row(self):
        """The item's Edit of a cell prints his typed words (never matched against the dictation); its Add a row adds a
        row of his typed words at the table's end; neither answers the item, which then shows the note as it prints."""
        work = single('11')
        evaluation = work.evaluation()
        row_3 = rows(evaluation)[2]
        item = item_shown(evaluation, part_of(row_3.id))
        edit = next(choice for choice in item['choices'] if choice['label'] == 'Edit Reflux')
        edited = work.do(dict(edit['op'], **{edit['text']: 'reflux no'}))
        self.assertEqual(edited.sentence_text(cell_of(edited, 3, 'reflux')), 'reflux no')
        self.assertIn(part_of(row_3.id), left_items(edited))
        add = next(choice for choice in item_shown(edited, part_of(row_3.id))['choices'] if choice['label'] == 'Add a row')
        added = work.do(dict(add['op'], cells=[{'column': 'vein', 'text': 'small saphenous vein calf'},
                                               {'column': 'diameter', 'text': 'three millimeters'},
                                               {'column': 'reflux', 'text': 'reflux yes'}]))
        self.assertEqual(row_line(added, 5), 'Vein and segment: small saphenous vein calf; Diameter: three millimeters; '
                                             'Reflux: reflux yes')
        self.assertIn(part_of(row_3.id), left_items(added))
        self.assertEqual(broken(added), [])

    def test_the_words_before_a_tables_first_row_are_one_item(self):
        """The table's first row dropped (the writer printed rows 2-5): its words land before the table's first anchor,
        after the last word printed before it - ONE item, which answers Keep the table as printed or Add a row."""
        work = session(*port(BASE, base()[1:]))
        evaluation = work.evaluation()
        self.assertEqual(broken(evaluation), [])
        self.assertEqual(list(left_items(evaluation)), [before()])
        opened = left_items(evaluation)[before()]
        self.assertEqual((opened['row'], opened['positions']), ('', list(range(0, 10))))
        item = item_shown(evaluation, before())
        self.assertEqual((item['label'], item['detail']), (checks.LEFT_OUT_BEFORE_LABEL, (
            "Before the first row of Superficial veins: you dictated 'right leg. great saphenous vein junction seven "
            "millimeters reflux yes.'. Not in the note: 'right leg. great saphenous vein junction seven millimeters "
            "reflux yes.' (Not placed in the note). " + checks.LEFT_OUT_WORDS['elsewhere'])))
        # the lead's D818 (F) (moved, ROWS-R4-9): Keep the table as printed is tied to the table as it prints, its rows
        table = '\n'.join(row_line(evaluation, number) for number in range(1, 5))
        self.assertEqual([(choice['label'], choice['op']) for choice in item['choices']], [
            ('Keep the table as printed', {'op': checks.KEEP_PRINTED, 'part': before(), 'text': table}),
            ('Add a row', {'op': 'add_row', 'section': 'superficial'})])
        kept = work.do({'op': checks.KEEP_PRINTED, 'part': before(), 'text': table})
        self.assertEqual(left_items(kept), {})
        self.assertEqual(kept.open, [item for item in kept.open if item['kind'] != 'entry'])

    def test_a_dropped_last_rows_words_are_the_row_before_its_item(self):
        """The table's last row dropped: its words land in the row before it's window (to the end) - that row's item."""
        evaluation = session(*port(BASE, base()[:4])).evaluation()
        row_4 = rows(evaluation)[3]
        self.assertEqual(list(left_items(evaluation)), [part_of(row_4.id)])
        self.assertEqual(left_items(evaluation)[part_of(row_4.id)]['positions'], list(range(34, 40)))

    def test_an_out_of_order_rows_words_are_its_own_item_not_a_row_item(self):
        """Case 13: the rows trading places are each their own (marked) item, which quotes their words and whose Keep
        prints them - those words are carried there, never a row item as well."""
        evaluation = single('13').evaluation()
        self.assertEqual(broken(evaluation), [1, 5])
        self.assertEqual(left_items(evaluation), {})

    def test_a_note_without_a_table_has_no_row_item(self):
        from tests.test_dictation_checks import FixedSession, fixed_answers
        library._loaded.clear()
        for name, fixed in fixed_answers():
            with self.subTest(name):
                evaluation = FixedSession(fixed).evaluation()
                self.assertEqual(left_items(evaluation), {})
                self.assertEqual({entry['within'] for entry in evaluation.review()['not_in_note']} - {''}, set())


# --- 3. THE AI ONLY ADDS MARKS ------------------------------------------------------------------------------------------

STARTS_11 = ['right leg. great saphenous vein junction', 'great saphenous vein thigh', 'great saphenous vein knee',
             'small saphenous vein calf', 'femoral vein']


class TheAIOnlyAddsMarksTests(AutomaticRowCheck, SimpleTestCase):
    maxDiff = None

    def setUp(self):
        self.addCleanup(library._loaded.clear)

    def test_a_segment_start_inside_a_rows_part_whose_words_are_left_out_marks_that_row(self):
        """Case 11 with the row-start read: the calf row's start sits in the knee row's part, after its anchor, its words
        left out - the knee row's item is marked (its own fixed words); the starts at printed anchors mark nothing."""
        work = single('11')
        marked = checked(work, starts=STARTS_11)
        row_3 = rows(marked)[2]
        (only,) = left_items(marked).values()
        self.assertEqual(only['id'], part_of(row_3.id))
        self.assertEqual([mark.split(':')[0] for mark in only['marks']], ['start'])
        self.assertIn(checks.LEFT_OUT_WORDS['start'], item_shown(marked, part_of(row_3.id))['detail'])
        self.assertEqual(broken(marked), [])

    def test_a_later_read_never_removes_a_mark(self):
        """The reads only add marks: a row-start read finding no start after one that marked the row leaves its mark (one
        read is made a draft; were there two, the first's marks would stand)."""
        work = single('11')
        part = part_of(rows(work.evaluation())[2].id)
        checked(work, starts=STARTS_11)
        later = checked(work, starts=['right leg. great saphenous vein junction'])
        self.assertEqual([mark.split(':')[0] for mark in left_items(later)[part]['marks']], ['start'])

    def test_his_own_rows_start_never_marks_it_even_when_his_edit_took_its_first_words_out(self):
        """A start marks a row only AFTER its anchor: the row's own first words, taken out by his Edit of its first cell
        (left out now), are where its own segment starts - no mark."""
        work = single('11')
        evaluation = work.evaluation()
        typed = work.do({'op': 'edit', 'sentence': cell_of(evaluation, 3, 'vein').id, 'text': 'knee'})
        part = part_of(rows(typed)[2].id)
        marked = checked(work, starts=STARTS_11[:3])
        self.assertEqual(left_items(marked)[part]['marks'], [], "the knee row's own start: no mark")
        self.assertIn(18, left_items(marked)[part]['left_out'], 'its first word is left out now')

    def test_a_start_before_a_tables_first_row_marks_that_parts_item_and_a_read_with_no_start_marks_nothing(self):
        work = session(*port(BASE, base()[1:]))
        # R5-READS-1 (lane B's B6b): an answer naming no start is no read at all - recorded not read, it marks nothing
        self.assertEqual(left_items(checked(work, starts='failed'))[before()]['marks'], [])
        marked = checked(work, starts=STARTS_11)
        self.assertEqual([mark.split(':')[0] for mark in left_items(marked)[before()]['marks']], ['start'])

    def test_a_start_at_a_word_the_note_prints_marks_nothing(self):
        """Case 11: starts located at words the knee row prints inside its part (its diameter, the calf's reflux it
        took) mark nothing - a start marks only where its word is left out; the calf row's own start, left out there,
        does (B5's mutation batch: m3b survived without this test)."""
        work = single('11')
        part = part_of(rows(work.evaluation())[2].id)
        printed = checked(work, starts=['great saphenous vein knee', 'four millimeters', 'reflux yes'])
        self.assertEqual(left_items(printed)[part]['marks'], [])
        marked = checked(work, starts=['great saphenous vein knee', 'small saphenous vein calf'])
        self.assertEqual([mark.split(':')[0] for mark in left_items(marked)[part]['marks']], ['start'])

    def test_a_clean_tables_true_starts_mark_nothing(self):
        work = single('1')
        clean = checked(work, starts=STARTS_11)
        self.assertEqual((left_items(clean), broken(clean)), ({}, []))

    def test_the_content_answer_yes_or_unsure_marks_the_row_item_and_no_neither_marks_nor_answers(self):
        work = single('11')
        part = part_of(rows(work.evaluation())[2].id)
        no = checked(work, parts={part: 'no'})
        self.assertEqual(left_items(no)[part]['marks'], [], 'no: no mark - and the item still stands')
        for answer in ('yes', 'unsure'):
            with self.subTest(answer):
                again = single('11')
                marked = checked(again, parts={part: answer})
                self.assertEqual([mark.split(':')[0] for mark in left_items(marked)[part]['marks']], ['content'])
                self.assertIn(checks.LEFT_OUT_WORDS['content_row'], item_shown(marked, part)['detail'])
                # a later read saying no never removes it
                later = checked(again, parts={part: 'no'})
                self.assertEqual([mark.split(':')[0] for mark in left_items(later)[part]['marks']], ['content'])

    def test_a_mark_never_answers_an_item_and_a_new_mark_reopens_a_kept_one(self):
        """His Keep of a row item records the marks it showed; a mark a later read adds reopens it (the AI only adds
        marks) - and no read ever answers it."""
        work = single('11')
        part = part_of(rows(work.evaluation())[2].id)
        kept = work.do({'op': checks.KEEP_PRINTED, 'part': part, 'text': ROW_3_PRINTS})
        self.assertEqual(left_items(kept), {})
        self.assertEqual(left_items(checked(work, parts={part: 'no'})), {}, 'no new mark: still answered')
        reopened = checked(work, starts=STARTS_11)
        self.assertEqual([mark.split(':')[0] for mark in left_items(reopened)[part]['marks']], ['start'])
        keep = next(choice['op'] for choice in item_shown(reopened, part)['choices']
                    if choice['op']['op'] == checks.KEEP_PRINTED)
        self.assertEqual(left_items(work.do(keep)), {})

    def test_a_failed_read_adds_no_mark_and_says_so_on_the_items_it_concerns(self):
        work = single('11')
        part = part_of(rows(work.evaluation())[2].id)
        failed = checked(work, starts='failed')
        self.assertEqual(left_items(failed)[part]['marks'], [])
        self.assertIn(checks.LEFT_OUT_WORDS['starts_unread'], item_shown(failed, part)['detail'])
        read = checked(work, starts=STARTS_11)
        self.assertNotIn(checks.LEFT_OUT_WORDS['starts_unread'], item_shown(read, part)['detail'])


# --- 4. THE SEEDED MERGES -----------------------------------------------------------------------------------------------

def carriers(evaluation) -> dict:
    """{position: [the ids of the must-act items that carry it]} for every word the note leaves out: a row item's words,
    a marked (stretch) item's traced words, an entry answered one by one."""
    out = {}
    for item in evaluation.open:
        if item['kind'] in (LEFT_OUT, checks.STRETCH):
            for position in item.get('positions', ()):
                out.setdefault(position, []).append(item['id'])
    for entry in evaluation.review()['not_in_note']:
        if not entry['within'] and not entry['decided']:
            for position in entry['positions']:
                out.setdefault(position, []).append(f"entry:{entry['id']}")
    return out


def marked_parts(evaluation) -> set:
    return {item['id'] for item in evaluation.open if item['kind'] == LEFT_OUT and item['marks']}


def dropped_positions(case, evaluation) -> set:
    """The dictated words of a merge that print nowhere: the merged rows' words (and the keeper's), less what prints."""
    involved = set(case['dropped']) | ({case['keeper']} if case['keeper'] is not None else set())
    said = set().union(*(set(case['spans'][at]) for at in involved))
    return {position for position in said if position not in evaluation.printed}


class TheSeededMergesTests(AutomaticRowCheck, SimpleTestCase):
    """Fable's plan (D811), the CI part: seed 811, 60 random worksheets and their variants - every adjacent pair merged
    (the first's values, the second's, each column mix), the first and last row dropped, three rows merged, identical
    values, an all-normal second row, a contained name."""
    maxDiff = None
    TRIALS, SEED = 60, 811

    def setUp(self):
        self.addCleanup(library._loaded.clear)

    def test_b_every_merges_dropped_words_sit_in_one_item_with_the_reads_off_and_an_empty_read(self):
        split, measured, kinds = [], 0, {}
        for case in merges.cases(self.TRIALS, self.SEED):
            work = session(case['answer'], case['texts'])
            for read in (None, 'failed'):  # R5-READS-1 (B6b): an empty answer is a read not made, which marks nothing
                evaluation = work.evaluation() if read is None else checked(work, starts=read)
                self.assertTrue(evaluation.readable, (case['number'], case['kind'], evaluation.reason))
                dropped = dropped_positions(case, evaluation)
                held = carriers(evaluation)
                owners = {owner for position in dropped for owner in held.get(position, ['NOTHING'])}
                if len(owners) != 1 or any(len(held.get(position, ())) != 1 for position in dropped):
                    split.append((case['number'], case['mode'], case['kind'], read, sorted(owners)))
            measured += 1
            kind = case['kind'].split(' (')[0].split(' ')[0]
            kinds[kind] = kinds.get(kind, 0) + 1
        self.assertEqual(split, [])
        self.assertGreater(measured, 1000)
        for kind in ('pair', 'first', 'last', 'three', 'identical', 'all-normal', 'contained'):
            self.assertGreater(kinds.get(kind, 0), 50 if kind in ('pair', 'three') else 40, kind)

    def test_a_with_an_oracle_row_start_read_every_seeded_merge_marks_a_row(self):
        unmarked = []
        for case in merges.cases(self.TRIALS, self.SEED):
            work = session(case['answer'], case['texts'])
            evaluation = checked(work, starts=merges.oracle_quotes(case))
            dropped = dropped_positions(case, evaluation)
            held = carriers(evaluation)
            owners = {owner for position in dropped for owner in held.get(position, ())}
            marked = marked_parts(evaluation)
            if not any(owner in marked or owner.startswith(f'{checks.STRETCH}:') for owner in owners):
                unmarked.append((case['number'], case['mode'], case['kind'], sorted(owners)))
        self.assertEqual(unmarked, [])

    def test_swaps_and_shifts_miss_nothing_mark_no_innocent_row_and_a_shift_marks_the_row_that_lost_its_value(self):
        """The seeded-error worksheets (tests/test_dictation_tables_seeded.py, seed 805, its 120), with the oracle read:
        every affected row of a swap, a shift and a copy is marked and no innocent row is - a marked row being a row of
        a marked item or a row whose row item a read marked; a shift marks the row that lost its value; a clean
        worksheet marks nothing."""
        from tests import test_dictation_tables_seeded as seeded
        missed, innocent, lost, clean_marked, counted = [], [], [], [], {}
        for number, mode, kind, texts, made, affected, allowed, worksheet_rows, label_of in seeded.seeded(120, 805):
            if not kind.startswith(('clean', 'swap', 'shift', 'copy')):
                continue
            work = session(seeded.answer(texts, made, label_of, worksheet_rows), texts)
            evaluation = checked(work, starts=merges.true_starts(worksheet_rows))
            stored = [item.id for item in evaluation.sections['superficial'] if item.row]
            marked = {stored.index(row) for item in evaluation.open if item['kind'] == checks.STRETCH
                      for row in item['rows']}
            marked |= {stored.index(item['row']) for item in evaluation.open
                       if item['kind'] == LEFT_OUT and item['marks'] and item['row'] in stored}
            counted[kind.split()[0]] = counted.get(kind.split()[0], 0) + 1
            if kind == 'clean':
                if marked:
                    clean_marked.append((number, mode, sorted(marked)))
                continue
            if affected - marked:
                missed.append((number, mode, kind, sorted(affected), sorted(marked)))
            if marked - allowed:
                innocent.append((number, mode, kind, sorted(allowed), sorted(marked)))
            if kind.startswith('shift') and not (allowed - affected) <= marked:
                lost.append((number, mode, kind, sorted(allowed - affected), sorted(marked)))
        self.assertEqual((missed, innocent, lost, clean_marked), ([], [], [], []))
        for kind in ('clean', 'swap', 'shift', 'copy'):
            self.assertGreater(counted.get(kind, 0), 50, kind)

    def test_d_the_clean_rows_carrying_a_row_item_are_reported(self):
        """D (Fable's plan: reported, never asserted): of the clean worksheets' rows, how many carry a row item - each
        a word left out inside the row's part, a set-aside 'uh,' in these worksheets. Printed to the log."""
        rows_seen, with_item = 0, 0
        for case in merges.clean(self.TRIALS, self.SEED):
            evaluation = session(case['answer'], case['texts']).evaluation()
            rows_seen += len(rows(evaluation))
            with_item += sum(1 for item in evaluation.open if item['kind'] == LEFT_OUT and item['row'])
        sys.stderr.write(f'\nD811 D: {with_item} of {rows_seen} clean rows carry a row item '
                         f'({100 * with_item / max(rows_seen, 1):.1f}%; seed {self.SEED}, {self.TRIALS} worksheets)\n')
        self.assertGreater(rows_seen, 0)


def lab_cases(trials=20, seed=811):
    """For a lab script: the seeded merges as plain data (tests/dictation_seeded_merges.cases)."""
    return list(merges.cases(trials, seed))


__all__ = ['lab_cases', 'random']
