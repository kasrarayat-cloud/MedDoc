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
from tests.dictation_table_support import AutomaticRowCheck  # D833 (B): (A) is tested with its gate on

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


class TheActsAreLocalTests(AutomaticRowCheck, SimpleTestCase):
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


class ThePressTwiceAndTheSecondTabAreLocalTests(AutomaticRowCheck, ActsCase):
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


# --- the lead's D818 (A): a row item's answers bound to what it asked (round 4's ACTS-R4-1 and ROWS-R4-2) -------------

import json  # noqa: E402 (beside the class that uses them)

from dictation.note import linecheck  # noqa: E402
from tests import dictation_note_support as ns  # noqa: E402


def bound_inputs(rng):
    """The walk's table notes, each with row items that list words a marked item carries (a value said in the row's part
    that the writer gave to another row) - the shape an act on the taking row moves: round 4's own inputs (ACTS-R4-1's
    and ROWS-R4-2's, tests/test_dictation_tables_round4.py), B5's 7b with a filler in the knee row's part, and seeded
    worksheets (their set-aside 'uh,' fillers among the values) given one shift, copy, swap or trailing 'no'."""
    from tests import test_dictation_tables_round4 as round4
    from tests.test_dictation_tables_stretch import BASE, base, port
    spoken = BASE.replace('small saphenous vein calf three millimeters reflux yes',
                          'small saphenous vein calf three millimeters').replace(
        'great saphenous vein knee four', 'great saphenous vein knee uh four')
    slipped = base()
    slipped[3]['reflux'] = 'reflux no.'
    del slipped[2]['reflux']
    filler = [{'segment': 'S1', 'words': 'uh', 'why': 'filler', 'kept_as': []}]
    made = [('ACTS-R4-1', lambda: tables.TableSession(*round4.acts_r4_1())),
            ('ROWS-R4-2', lambda: session(*round4.rows_r4_2())),
            ('7b, a filler in the knee row', lambda: session(*port(spoken, slipped, set_aside=filler)))]
    while len(made) < 3 + BoundAnswersTests.SEEDED:
        rows = worksheet(rng)
        if not any(row['fillers'] for row in rows):
            continue
        texts, label_of, _mode = segments(rows, rng)
        kinds = [each for each in errors(rows, label_of, rng)
                 if each[0].split()[0] in ('shift', 'copy', 'swap', "trailing") and each[2]]
        if kinds:
            kind, table_rows, _affected, _allowed = rng.choice(kinds)
            raw = answer(texts, table_rows, label_of, rows)
            made.append((f'seeded {kind}', lambda raw=raw, texts=texts: session(raw, texts)))
    return made


def bound_state(evaluation):
    """{part id: (open, the words it asks, the words it carries as marked, its content marks)} of each row item now."""
    return {part: (state['open'], tuple(state['undecided']),
                   tuple(position for position in state['left'] if position in evaluation.traced),
                   frozenset(mark for mark in state['marks'] if mark.startswith('content:')))
            for part, state in evaluation.part_states.items()}


def part_named(evaluation, part, names, op) -> bool:
    """Whether ``op`` (``names``: what it names, named()) is his own act on ``part``'s row: an act naming the row, or his
    Keep the row as printed of the part; for a part before a table's first row (it keeps the table as printed), an act
    naming any row of that table or adding one."""
    if op is None:
        return False
    if op.get('op') == checks.KEEP_PRINTED and op.get('part') == part:
        return True
    info = evaluation.parts.get(part)
    if info is None:
        return False
    if info['row']:
        return info['row'] in names
    if op.get('op') == 'add_row' and op.get('section') == info['section']:
        return True
    rows_of = {item.id for item in evaluation.sections[info['section']] if item.row}
    return bool(rows_of & names)


def judged(work, answers):
    """A check the dictation loop appends now, every line and row agreeing and each row item answered as ``answers``
    says ({part id: 'yes' | 'no' | 'unsure'}, 'no' when not named), read by the check's own reader."""
    evaluation = work.evaluation()
    _request, lines, rows, context = asked_now(work)
    asked_parts = linecheck.asked_parts(evaluation)
    answer = {}
    if lines:
        answer['lines'] = [{'id': f'L{at}', 'contradicted': False, 'quote': ''} for at in range(1, len(lines) + 1)]
    if rows:
        answer['rows'] = [{'id': f'R{at}', 'wrong': False, 'quote': ''} for at in range(1, len(rows) + 1)]
    if asked_parts:
        answer['parts'] = [{'id': f'P{at}', 'says': answers.get(part['id'], 'no')}
                           for at, part in enumerate(asked_parts, 1)]
    line_verdicts, row_verdicts, part_verdicts = linecheck.read_full(json.dumps(answer), lines, rows, asked_parts,
                                                                    ns.segs(*work.texts), evaluation)
    work.edits += 1
    work.acts.append(('edit', work.edits, linecheck.result_op(context=context, lines=line_verdicts, rows=row_verdicts,
                                                            parts=part_verdicts, state='checked', job=work.edits)))
    return work.evaluation(), {(verdict['id'], verdict['text'], tuple(verdict['left_out'])): verdict['answer']
                               for verdict in part_verdicts}


class BoundAnswersTests(AutomaticRowCheck, SimpleTestCase):
    """The lead's D818 (A), round 4's two HIGHs (ACTS-R4-1, ROWS-R4-2) and their MEDIUM and LOW (R4-READS-2, ACTS-R4-6):
    random sequences of his acts - every act the review offers, a row item's Keep the row as printed and a marked item's
    answers most often - with checks whose content answers are yes, no or unsure among them, and checks that give again
    the judgements a check already gave. After every act and every check:

    - D803 (3)'s locality: every cell the act does not name is byte-identical, and every row it does not name keeps an
      open item if it had one (a marked item or its row item, one of them);
    - a row item he kept stays kept only while what it asked and what it carried are those he kept it with: a word moved
      into a kept item's asking (or out of its carrying) reopens it, and no act on another row closes one;
    - a content mark is never removed by an act on another row, nor by any check;
    - a check that gives again, of the same row line and the same words, the judgement a check already gave reopens no
      item kept since.

    Seed 818: the round's own inputs and seeded worksheets."""
    maxDiff = None
    SEQUENCES, STEPS, SEED, SEEDED = 60, 14, 818, 18

    def setUp(self):
        self.addCleanup(library._loaded.clear)

    def assertBound(self, before, after, op, why):
        names = named(before, op) if op is not None else set()
        old, new = cells(before), cells(after)
        for cell_id, (row, text, positions) in old.items():
            if cell_id in names or row in names:
                continue
            self.assertIn(cell_id, new, (why, op, 'a cell it does not name is gone'))
            self.assertEqual(new[cell_id][1:], (text, positions), (why, op, cell_id))
        old_items, new_items = row_items(before), row_items(after)
        for item_id, row in old_items.items():
            if row not in names:
                self.assertIn(item_id, new_items, (why, op, 'a check of a row it does not name cleared'))
        was, now = bound_state(before), bound_state(after)
        for part, (opened, asked, carried, marks) in now.items():
            if part not in was:
                continue
            was_open, was_asked, was_carried, was_marks = was[part]
            mine = part_named(before, part, names, op)
            if not opened and not (op is not None and op.get('op') == checks.KEEP_PRINTED and op.get('part') == part):
                # kept now, and not by this act: it was kept before, asking and carrying exactly the same words
                self.assertFalse(was_open and not mine, (why, op, part, 'an act on another row, or a check, closed it'))
                if not was_open:
                    self.assertEqual((asked, carried), (was_asked, was_carried),
                                     (why, op, part, 'a kept item asks or carries other words, still kept'))
            if not mine:
                self.assertLessEqual(was_marks, marks, (why, op, part, 'a content mark removed'))

    def test_his_keep_holds_only_what_it_asked_and_a_content_mark_only_his_own_act_removes(self):
        rng = random.Random(self.SEED)
        made, refused, checks_made, repeats, reopened_by_a_new_mark = 0, 0, 0, 0, 0
        inputs = bound_inputs(rng)
        for sequence in range(self.SEQUENCES):
            name, make = inputs[sequence % len(inputs)]
            work = make()
            judgements = {}  # (part, row line, words) -> the answer a check gave
            for step in range(self.STEPS):
                before = work.evaluation()
                self.assertTrue(before.readable, (name, before.reason))
                roll = rng.random()
                why = f'{name}, sequence {sequence} step {step}'
                checkable = before.part_states and (before.fixed_lines or before.table_rows)  # a check has lines or rows
                if roll < 0.22 and checkable:  # a check: each row item judged yes, unsure or no
                    answers = {part: rng.choice(('yes', 'yes', 'unsure', 'no', 'no')) for part in before.part_states}
                    after, given = judged(work, answers)
                    checks_made += 1
                    self.assertBound(before, after, None, why + ' (a check)')
                    reopened_by_a_new_mark += sum(1 for part, state in bound_state(after).items()
                                                  if state[0] and part in bound_state(before)
                                                  and not bound_state(before)[part][0])
                    judgements.update(given)
                    continue
                if roll < 0.30 and judgements and checkable:  # the same judgements given again
                    answers = {}
                    for part, state in before.part_states.items():
                        key = (part, state['text'], tuple(state['undecided']))
                        answers[part] = judgements.get(key, 'no')
                    after, _given = judged(work, answers)
                    repeats += 1
                    self.assertBound(before, after, None, why + ' (the judgements given again)')
                    for part, state in bound_state(before).items():
                        if not state[0]:
                            self.assertFalse(bound_state(after).get(part, (False,))[0],
                                             (why, part, 'the same judgement again reopened a kept item'))
                    continue
                choices = offered(before, rng)
                if not choices:
                    break
                keeps = [op for op in choices if op['op'] == checks.KEEP_PRINTED]
                marked = [op for op in choices if op['op'] in (checks.KEEP_STRETCH, 'delete', 'type_cell', 'delete_item')]
                pick = rng.random()
                op = rng.choice(keeps if keeps and pick < 0.35 else marked if marked and pick < 0.7 else choices)
                try:
                    after = work.do(op)
                except checks.OpRefused:
                    refused += 1
                    continue
                made += 1
                self.assertBound(before, after, op, why)
        self.assertGreater(made, 300)
        self.assertGreater(checks_made, 60)
        self.assertGreater(repeats, 20)
        self.assertGreater(reopened_by_a_new_mark, 10)
