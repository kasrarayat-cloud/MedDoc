"""Locality of the doctor's acts on a table note (the lead's D803 (3), with D805's rule; lane B's B1 - made-up words
only, no provider call: every check answer is built here and read by the check's own reader).

Random sequences of his acts - Edit, Delete, Type it, Add a row, Put it back, Leave it out, Delete the row, Keep the row
(the anchored row rule's item, and the check over each row's), the stretch item's other answers - with a press made
twice, a check whose answer comes back after an act made while it was out, and, through the note route itself, a press
sent twice and a second tab acting on a drawing the note has moved past. After each act:

- every cell it does not name prints byte for byte what it printed, from the same words;
- no check is cleared without running again: every must-act item of a row the act does not name stays open (an act
  may add one - his Keep of a row can break the row whose part it claims from - never take one away), and a check of
  the rows that was not done is not done until a check runs - or until the note returns to exactly a note a check ran
  on (its text and what its row items leave out: a typed cell typed then deleted, say), which that check still covers,
  as D609 covers a note by the text it read (B5's walk found the return; 346bc02ea's checks cover it alike). Since the
  lead's D811 a row's words carried by a marked
  item (a value another row took from its part) go back to its row item when that other row is answered, so for a
  row the act does not name its marked item and its row item are one: the row keeps one of them, never neither.

What an act names: its sentence's cell (Edit, Delete, Type it), its row (Delete the row, Keep the row, Type it's row,
and D811's Keep the row as printed), the cell it puts words back into (Put it back), the cells printing the words a
Leave it out takes out (a used entry), and the row it adds (Add a row - the row item's own Add a row among them).
"""
import copy
import random

from django.test import SimpleTestCase

from dictation import library
from dictation.note import checks
from tests import dictation_table_support as tables
from tests.test_dictation_line_check_principles import asked_now, record, rows_checked
from tests.test_dictation_tables_repair2 import session
from tests.test_dictation_tables_seeded import answer, errors, segments, worksheet

ROW_KINDS = ('stretch', 'row', 'left_out')  # the must-act items of a row as a whole
CELL_KINDS = ('not_found', 'joined', 'unprintable', 'too_wide')  # a cell's own


def cells(evaluation):
    """{cell id: (its row's id, its printed text, its positions)} of every cell of every table row."""
    out = {}
    for section in evaluation.template.sections:
        if section['shape'] != checks.TABLE:
            continue
        for item in evaluation.sections[section['key']]:
            if item.row:
                for sentence in item.sentences:
                    out[sentence.id] = (item.id, evaluation.sentence_text(sentence), tuple(sorted(sentence.positions)))
    return out


def row_items(evaluation):
    """{open item id: the row it belongs to} for each must-act item of a table row, or of one of its cells."""
    rows = {}
    for item in evaluation.open:
        if item['kind'] == 'stretch':  # a swap's item may part when one of its rows is answered: each row's own
            for row in item['rows']:
                rows[f'marked-or-words@{row}'] = row
        elif item['kind'] == 'left_out' and item['row']:  # D811: a row's item of its left-out words (see the module)
            rows[f'marked-or-words@{item["row"]}'] = item['row']
        elif item['kind'] == 'row':
            rows[item['id']] = item['row']
        elif item['kind'] in CELL_KINDS:
            found = evaluation.find_sentence(item['sentence'])
            if found is not None and found[0].row:
                rows[item['id']] = found[0].id
    return rows


def named(evaluation, op) -> set:
    """The rows (ids) and cells (ids) an act names (see the module)."""
    kind, out = op.get('op'), set()
    if kind in ('edit', 'delete', 'keep_own'):
        found = evaluation.find_sentence(op['sentence'])
        if found is not None:
            out |= {op['sentence'], found[0].id}
    elif kind in ('delete_item', 'type_cell'):
        out.add(op['item'])
    elif kind in (checks.KEEP_STRETCH, checks.KEEP_ROW):
        out.add(op['row'])
    elif kind == checks.KEEP_PRINTED:  # D811: Keep the row as printed names its row (a part before a table's first
        found = evaluation.find_item(op['part'].split(':', 1)[1]) if op['part'].count(':') == 1 else None  # row: none
        out |= {found[2].id} if found is not None else set()
    elif kind == 'decide':
        if op.get('sentence'):
            found = evaluation.find_sentence(op['sentence'])
            out |= {op['sentence'], found[0].id} if found is not None else set()
        entry = evaluation.entry_by_key.get((op['start'], op['end']))
        for position in (entry.used if entry is not None else ()):
            for sentence_id in evaluation.printed.get(position, ()):
                found = evaluation.find_sentence(sentence_id)
                out |= {sentence_id, found[0].id} if found is not None else set()
    return out


def snapshot(evaluation):
    """What a check reads of a note: its text and, for each row item, the words it asks about."""
    return evaluation.text, tuple((part, tuple(state['undecided'])) for part, state in evaluation.part_states.items())


def offered(evaluation, rng):
    """Every act the review offers now, as the page would send it (typed words filled in)."""
    review = evaluation.review()
    ops = []
    for entry in review['not_in_note'] + review['used_and_set_aside']:
        for choice in entry['choices']:
            base = {'op': 'decide', 'start': entry['start'], 'end': entry['end'], 'choice': choice['choice']}
            if choice['choice'] == 'put_back' and entry['offers']:
                ops += [dict(base, sentence=offer['sentence']) for offer in entry['offers']]
            else:
                ops.append(base)
    for item in review['items']:
        for choice in item['choices']:
            op = dict(choice['op'])
            if choice['text']:
                op[choice['text']] = rng.choice(('typed value', 'four millimeters', 'reflux no'))
            if op['op'] == 'add_row' and 'cells' not in op:  # D811: a row item's Add a row opens the table's row box
                op['cells'] = [{'column': 'vein', 'text': 'typed value'}, {'column': 'reflux', 'text': 'reflux no'}]
            ops.append(op)
    for line in review['lines']:
        for cell in line['cells']:
            for sentence in cell['sentences']:
                ops += [{'op': 'edit', 'sentence': sentence['id'], 'text': rng.choice(('typed value', 'five millimeters'))},
                        {'op': 'delete', 'sentence': sentence['id']}]
            if not cell['text']:
                ops.append({'op': 'type_cell', 'item': line['item'], 'column': cell['column'], 'text': 'typed value'})
        if line['kind'] == 'row':
            ops.append({'op': 'delete_item', 'item': line['item']})
    for section in review['sections']:
        if section.get('columns'):
            ops.append({'op': 'add_row', 'section': section['key'], 'cells': [
                {'column': column['key'], 'text': 'typed value'} for column in section['columns'][:2]]})
    return ops


class TheActsAreLocalTests(SimpleTestCase):
    """D803 (3): random sequences of his acts on random table notes, each with a seeded error (so the anchored row
    rule's items are among the acts offered) - after each act every cell it does not name is byte-identical and no
    check is cleared without running again (see the module). Seed 803."""
    maxDiff = None
    SEQUENCES, STEPS, SEED = 40, 12, 803

    def setUp(self):
        self.addCleanup(library._loaded.clear)

    checked = {}  # each check's context: the note it read (snapshot), by the sequence's checks recorded

    def assertLocal(self, before, after, op, why):
        names = named(before, op)
        old, new = cells(before), cells(after)
        for cell_id, (row, text, positions) in old.items():
            if cell_id in names or row in names:
                continue
            self.assertIn(cell_id, new, (why, op, 'a cell it does not name is gone'))
            self.assertEqual(new[cell_id][1:], (text, positions), (why, op, cell_id))
        old_items, new_items = row_items(before), row_items(after)
        for item_id, row in old_items.items():
            if row in names:
                continue
            self.assertIn(item_id, new_items, (why, op, 'a check of a row it does not name cleared'))
        if before.line_check['state'] != 'done' and after.line_check['state'] == 'done':
            # done again only by a return to exactly a note a check ran on (see the module)
            self.assertEqual(self.checked.get(after.line_context), snapshot(after), (why, op, 'a check done without running'))

    def test_random_sequences_of_his_acts_change_only_what_they_name(self):
        rng = random.Random(self.SEED)
        made, refused, doubles, during = 0, 0, 0, 0
        for sequence in range(self.SEQUENCES):
            rows = worksheet(rng)
            texts, label_of, _mode = segments(rows, rng)
            kinds = errors(rows, label_of, rng)
            _kind, table_rows, _affected, _allowed = rng.choice(kinds)
            work = session(answer(texts, table_rows, label_of, rows), texts)
            self.checked = {}
            for step in range(self.STEPS):
                before = work.evaluation()
                self.assertTrue(before.readable, before.reason)
                roll = rng.random()
                if roll < 0.12 and before.table_rows:  # the check over each row runs: some rows doubted
                    doubted = {row['id']: texts[1 + rng.randrange(len(texts) - 2)]
                               for row in before.table_rows if rng.random() < 0.3}
                    rows_checked(work, doubted)
                    self.checked[before.line_context] = snapshot(before)
                    continue
                choices = offered(before, rng)
                if not choices:
                    break
                op = rng.choice(choices)
                checking = roll < 0.25 and before.table_rows  # an act made while a check is out
                if checking:
                    _request, lines, check_rows, context = asked_now(work)
                try:
                    after = work.do(op)
                except checks.OpRefused:
                    refused += 1
                    continue
                made += 1
                self.assertLocal(before, after, op, f'sequence {sequence} step {step}')
                if checking:  # the check's answer comes back, of the note as it was sent: it covers nothing changed
                    during += 1
                    verdicts = [{'id': row['id'], 'text': row['text'], 'verdict': checks.AGREES, 'quote': '', 'source': ''}
                                for row in check_rows]
                    lines_ = [dict(line, verdict=checks.AGREES, quote='', source='') for line in lines]
                    late = record(work, lines_, verdicts, context=context)
                    self.checked[context] = snapshot(before)
                    if after.line_context != context:
                        self.assertNotEqual(late.line_check['state'], 'done', 'a check of the note before his act')
                if rng.random() < 0.3:  # the same press again, on the note it left
                    doubles += 1
                    again_before = work.evaluation()
                    try:
                        again = work.do(op)
                    except checks.OpRefused:
                        continue
                    self.assertLocal(again_before, again, op, 'pressed twice')
        self.assertGreater(made, 200)
        self.assertGreater(during, 10)
        self.assertGreater(doubles, 30)


# --- through the note route itself: a press sent twice, and a second tab --------------------------------------------

from tests.test_dictation_d800_acts import ActsCase  # noqa: E402 (beside the route class that uses it)


class ThePressTwiceAndTheSecondTabAreLocalTests(ActsCase):
    """D803 (3) through lane N's note route (the revision the page sends, D800 (2)): random acts the review offers on a
    table note in review, each sent twice with the revision the page drew - the second refused `changed`, nothing
    appended - and an act of a second tab that drew the note before it refused `changed` too; after each, every cell
    the landed act does not name is byte-identical and every must-act item of a row it does not name stays open."""

    def evaluation(self):
        from dictation import models as dm
        from dictation.note import compose
        return compose.load(dm.Dictation.objects.get(pk=self.dictation.pk)).evaluation

    def test_a_press_sent_twice_and_a_second_tab_change_only_what_the_landed_act_names(self):
        rng = random.Random(805)
        landed = 0
        for _ in range(10):
            before = self.evaluation()
            choices = offered(before, rng)
            if not choices:
                break
            op = rng.choice(choices)
            drawn = self.payload(self.dictation)
            body = {'draft': drawn['draft'], 'revision': drawn['revision'], 'op': op}
            first = self.post(self.dictation, 'note', body)
            if first.status_code != 200:  # refused for its own reason (a held sentence, ...): nothing appended
                self.assertEqual(self.payload(self.dictation)['revision'], drawn['revision'])
                continue
            acts = self.acts()
            again = self.post(self.dictation, 'note', body)  # the same press again
            self.assertEqual((again.status_code, self.refusal(again)), (409, 'changed'))
            other = rng.choice(offered(before, rng))  # a second tab, on the drawing the first act moved past
            stale = self.post(self.dictation, 'note', dict(body, op=other))
            self.assertEqual((stale.status_code, self.refusal(stale)), (409, 'changed'))
            self.assertEqual(self.acts(), acts, 'one act landed')
            after = self.evaluation()
            names = named(before, op)
            for cell_id, (row, text, positions) in cells(before).items():
                if cell_id in names or row in names:
                    continue
                self.assertIn(cell_id, cells(after), (op, 'a cell it does not name is gone'))
                self.assertEqual(cells(after)[cell_id][1:], (text, positions), (op, cell_id))
            for item_id, row in row_items(before).items():
                if row not in names:
                    self.assertIn(item_id, row_items(after), (op, item_id))
            landed += 1
        self.assertGreater(landed, 3)
