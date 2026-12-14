"""THE LABELS' CI PROPERTY (lane B's B6b, stage 5: the lead's D828 (7); brief 9's check's prototype, ported): the
product's checks run on the true-label generators - the seeded merges and the merge matrix, the seeded worksheets with
legs, openers and fillers, the seeded errors, the named stretch cases, D821's remark shapes, brief 8's shapes and round
5's inputs (tests/dictation_label_truth.py) - and under the label corrupter's sixteen kinds (tests/
dictation_label_corrupt.py).

THE CODE'S HALF, under every label it is given (true or corrupted), in every state of a random walk of presses through
validate_op: every left-out word is asked by exactly ONE open item or decided by a standing act of his; no press decides
or prints a word its button does not name; no row answer (Keep the row(s), Keep the table, Delete the row) decides a word
labelled neither or opener by the labels used. WITH TRUE LABELS: every merge's dropped segment in one flagged question
(each dropped segment its own); seeded swaps, shifts and copies flag every affected row and no innocent one; clean tables
flag nothing; round 5's R5-ROWS-1..4 flagged, and after a Keep of every question no row prints the words of two true
segments (the wrong leg's value never prints); brief 8's Baker cyst never in a row's question. Pure: no database, no
provider call; made-up words only. The heavier counts are B6b's attack's (scratch), not CI's.
"""
from __future__ import annotations

import random
from collections import defaultdict

from django.test import SimpleTestCase

from dictation import library
from dictation.note import checks
from tests import dictation_label_corrupt as corrupt
from tests import dictation_label_truth as truth
from tests.dictation_table_support import AutomaticRowCheck  # D833 (B): (A) is tested with its gate on

ROW_ANSWERS = ('keep_printed', 'keep_table', 'delete_item')


def entry_of(evaluation, entry_id):
    start, end = (int(part) for part in entry_id.split(':'))
    return evaluation.entry_by_key[(start, end)]


def askers(evaluation) -> dict:
    """{left-out position: [ids of the open items asking it]}."""
    out = defaultdict(list)
    for item in evaluation.open:
        if item['kind'] in (checks.QUESTION, checks.RUN):
            for position in item['positions']:
                out[position].append(item['id'])
        elif item['kind'] == 'entry':
            for position in entry_of(evaluation, item['entry']).listed:
                out[position].append(item['id'])
    return out


def decided(evaluation) -> set:
    """The left-out positions a standing act of his decided: his act's own (an Edit or Delete that decided them), an
    entry's decision, an answered question's or run's words."""
    printed = evaluation.printed
    out = {position for position, owner in evaluation.owner.items() if owner[0] == checks.EDITED
           and position not in printed}
    out |= {position for entry in evaluation.entries if entry.decision is not None for position in entry.listed}
    out |= {position for question in evaluation.questions if not question['open'] for position in question['asked']}
    out |= {position for run in evaluation.runs if not run['open'] for position in run['positions']}
    return out


def deciders(evaluation) -> dict:
    """{left-out position: the act that decides it} - ('edit', id) for his Edit or Delete that decided it or his answer
    to the question or run asking it; ('decision', id) for an entry's decision."""
    out = {}
    for position, owner in evaluation.owner.items():
        if owner[0] == checks.EDITED and position not in evaluation.printed:
            out[position] = ('edit', owner[1])
    for entry in evaluation.entries:
        if entry.decision is not None:
            for position in entry.listed:
                out[position] = ('decision', entry.decision[0])
    for item in evaluation.questions:
        if not item['open'] and item['key'] in evaluation.answers:
            for position in item['asked']:
                out[position] = ('edit', evaluation.answers[item['key']][0])
    for run in evaluation.runs:
        if not run['open'] and run['key'] in evaluation.answers:
            for position in run['positions']:
                out[position] = ('edit', evaluation.answers[run['key']][0])
    return out


def violations(evaluation) -> list:
    """The state invariants: every left-out word asked exactly once, or decided by a standing act."""
    found = []
    asking = askers(evaluation)
    done = decided(evaluation)
    for position in range(len(evaluation.transcript.words)):
        if position in evaluation.printed:
            continue
        if len(asking.get(position, ())) > 1:
            found.append(('asked_twice', position, asking[position]))
        elif not asking.get(position) and position not in done:
            found.append(('unasked', position, evaluation.transcript.words[position].text))
    return found


def presses(evaluation) -> list:
    """Every press the review offers now, each (op, the words its button names, whether it is a row answer)."""
    out = []
    review = evaluation.review()
    for item in review['items']:
        if item['kind'] not in (checks.QUESTION, checks.RUN):
            continue
        opened = next(each for each in evaluation.open if each['id'] == item['id'])
        for choice in item['choices']:
            op = dict(choice['op'])
            if op['op'] == checks.ADD_ROW:
                section = evaluation.template.section[op['section']]
                op['cells'] = [{'column': section['columns'][0][0], 'text': 'Typed words.'}]
                out.append((op, set(), False))
                continue
            if choice['text']:
                op[choice['text']] = 'Typed words.'
            if op['op'] == 'delete_item':
                found = evaluation.find_item(op['item'])
                named = set().union(*(sentence.positions for sentence in found[2].sentences
                                      if sentence.kind == checks.DICTATED)) if found else set()
            elif op['op'] in ('edit', 'delete'):
                found = evaluation.find_sentence(op['sentence'])
                named = set(found[2].positions) if found and found[2].kind == checks.DICTATED else set()
            elif op['op'] == checks.TYPE_CELL:
                named = set()
            else:
                named = set(opened['positions'])
            out.append((op, named, op['op'] == 'delete_item' or op.get('choice') in ROW_ANSWERS))
    for entry in review['not_in_note'] + review['used_and_set_aside']:
        for choice in entry['choices']:
            if choice['choice'] == 'put_back':
                for offer in entry['offers']:
                    out.append(({'op': 'decide', 'start': entry['start'], 'end': entry['end'], 'choice': 'put_back',
                                 'sentence': offer['sentence']}, set(entry['positions']), False))
                if not entry['offers']:
                    out.append(({'op': 'decide', 'start': entry['start'], 'end': entry['end'], 'choice': 'put_back'},
                                set(entry['positions']), False))
            else:
                out.append(({'op': 'decide', 'start': entry['start'], 'end': entry['end'], 'choice': choice['choice']},
                            set(entry['positions']), False))
    return out


def line_presses(evaluation) -> list:
    """A row line's own acts: each table row's Delete, each dictated cell's Edit (his words)."""
    out = []
    for section in evaluation.template.sections:
        if section['shape'] != checks.TABLE:
            continue
        for item in evaluation.sections[section['key']]:
            if not item.row:
                continue
            printed = set().union(*(s.positions for s in item.sentences if s.kind == checks.DICTATED))
            out.append(({'op': 'delete_item', 'item': item.id}, printed, True))
            for sentence in item.sentences:
                if sentence.kind == checks.DICTATED and sentence.positions:
                    out.append(({'op': 'edit', 'sentence': sentence.id, 'text': 'Typed words.'},
                                set(sentence.positions), False))
    return out


def walk(session, rng, *, steps=24, used_cover=None):
    """A random walk of presses (every one validated as the route validates it); the violations found, each with its
    step: the state invariants, a decided or printed word its button does not name, a row answer deciding a word
    labelled neither or opener by the labels used."""
    found = []
    evaluation = session.evaluation()
    found += [(0, each) for each in violations(evaluation)]
    for step in range(1, steps + 1):
        options = presses(evaluation)
        if rng.random() < 0.15:
            options = line_presses(evaluation) or options
        if not options:
            break
        op, named, row_answer = rng.choice(options)
        before_printed, before_done = set(evaluation.printed), decided(evaluation)
        before_asked = set(askers(evaluation))
        try:
            after = session.do(op)
        except checks.OpRefused:
            continue
        kind, act = ('decision' if session.acts[-1][0] == 'decision' else 'edit'), session.acts[-1][1]
        by = deciders(after)
        # decided by THIS press (an older answer of his answering a question that returned to the content it answered
        # is a rebound - D818 (A)'s binding, reported by the prototype apart - never this press's decision)
        now_done = {position for position in decided(after) - before_done if by.get(position) == (kind, act)}
        newly = (now_done & before_asked) | (set(after.printed) - before_printed)
        for position in sorted(newly - named):
            found.append((step, ('decides_unnamed', op['op'], position)))
        if row_answer:
            for position in sorted(now_done):
                klass = after._klass(position)
                if klass in (checks.NEITHER_CLASS, checks.OPENER_CLASS):
                    found.append((step, ('row_answer_decides', klass, op['op'], position)))
        found += [(step, each) for each in violations(after)]
        evaluation = after
    return found


def flagged_rows(evaluation) -> set:
    return {row for question in evaluation.questions if question['reasons'] for row in question['rows']}


class Case(SimpleTestCase):
    maxDiff = None

    def setUp(self):
        library._loaded.clear()
        self.addCleanup(library._loaded.clear)


def families():
    """A small sample of every family (CI's: B6b's attack runs the heavy counts)."""
    out = []
    out += truth.clean_cases(3, 811)
    out += truth.committed_merge_cases(2, 811)[::6]
    out += truth.merge_cases(1, 911, pairs='one')
    out += truth.error_cases(3, 805)
    out += truth.remark_cases(2, 6061)[::2]
    out += truth.brief8_cases(2, 8008)
    out += truth.r5_cases()
    out += truth.named_cases()[::3]
    return out


class TheCodesHalfHoldsUnderEveryLabelTests(AutomaticRowCheck, Case):
    def test_every_left_out_word_is_asked_once_in_every_state_of_a_walk_under_true_labels(self):
        rng = random.Random(828)
        cases = families()
        self.assertGreater(len(cases), 60)
        bad = []
        for case in cases:
            session = truth.session(case)
            bad += [(case['name'], each) for each in walk(session, rng, steps=16)]
        self.assertEqual(bad, [])

    def test_and_under_each_of_the_sixteen_corruptions(self):
        rng = random.Random(1616)
        cases = truth.committed_merge_cases(1, 811)[::8] + truth.brief8_cases(1, 8008) + truth.r5_cases()[:4] \
            + truth.error_cases(2, 805)[::4]
        self.assertEqual(len(corrupt.KINDS), 16)
        bad, made = [], 0
        for kind in corrupt.KINDS:
            for case in cases:
                corrupted = corrupt.corrupt(truth.ranges_for(case), kind, rng)
                if corrupted is None:
                    continue
                labels, _why = corrupted
                session = truth.session(case, labels)
                made += 1
                bad += [(kind, case['name'], each) for each in walk(session, rng, steps=10)]
        self.assertGreater(made, 100)
        self.assertEqual(bad, [])

    def test_without_a_valid_read_every_word_is_asked_once_and_no_delete_decides_a_word(self):
        rng = random.Random(55)
        bad = []
        for case in truth.brief8_cases(1, 8008) + truth.r5_cases()[:3]:
            session = truth.session(case, None)
            bad += [(case['name'], each) for each in walk(session, rng, steps=12)]
            evaluation = session.evaluation()
            self.assertEqual(evaluation.label_mode, checks.UNLABELLED)
            self.assertEqual(evaluation.questions, [], 'no grouping without labels: every word one run at a time')
            for act in session.acts:  # D828 (5), Q3-BRK-3: no Delete or Edit of a row decides a word without labels
                if act[0] == 'edit' and act[2].get('op') in ('delete_item', 'edit', 'delete'):
                    found = evaluation.edit_decides.get(act[1], set())
                    removed_row = evaluation.removed_row.get(act[1], '')
                    if removed_row:
                        self.assertEqual(found, set(), (case['name'], act))
        self.assertEqual(bad, [])


class WithTrueLabelsTests(AutomaticRowCheck, Case):
    def test_every_merges_dropped_segment_is_in_one_flagged_question(self):
        cases = truth.committed_merge_cases(2, 811) + truth.merge_cases(1, 911)
        missed = []
        for case in cases:
            evaluation = truth.session(case).evaluation()
            for k in case['meta'].get('dropped_segments', ()):
                holding = [question for question in evaluation.questions if k in question['segments']]
                if len(holding) != 1 or not holding[0]['reasons']:
                    missed.append((case['name'], k, [(q['id'], q['reasons']) for q in holding]))
        self.assertGreater(len(cases), 100)
        self.assertEqual(missed, [])

    def test_seeded_swaps_shifts_and_copies_flag_every_affected_row_and_no_innocent_one_and_clean_tables_none(self):
        cases = truth.error_cases(6, 805) + truth.clean_cases(4, 811)
        missed, innocent = [], []
        for case in cases:
            evaluation = truth.session(case).evaluation()
            rows = [item.id for item in evaluation.sections['superficial'] if item.row]
            flagged = flagged_rows(evaluation)
            if case['family'] == 'clean' or case['kind'] == 'clean':
                if evaluation.questions and any(question['reasons'] for question in evaluation.questions):
                    innocent.append((case['name'], sorted(flagged)))
                continue
            if not case['kind'].startswith(('swap', 'shift', 'copy', 'trailing')):
                continue
            affected = {rows[place] for place in case['meta']['affected'] if place < len(rows)}
            allowed = {rows[place] for place in case['meta']['allowed'] if place < len(rows)}
            if not affected <= flagged:
                missed.append((case['name'], sorted(affected - flagged)))
            if flagged - allowed - affected:
                innocent.append((case['name'], sorted(flagged - allowed - affected)))
        self.assertEqual((missed, innocent), ([], []))

    def test_round_5s_inputs_are_flagged_and_no_keep_prints_two_true_segments_in_one_row(self):
        for case in truth.r5_cases():
            with self.subTest(case=case['name']):
                session = truth.session(case)
                evaluation = session.evaluation()
                self.assertTrue(any(question['reasons'] for question in evaluation.questions), 'flagged')
                for _ in range(12):  # Keep on every question, as long as one is open
                    opened = [item for item in evaluation.review()['items'] if item['kind'] == checks.QUESTION]
                    if not opened:
                        break
                    choice = next(each for each in opened[0]['choices']
                                  if each['op'].get('choice') in ('keep_printed', 'keep_table'))
                    evaluation = session.do(choice['op'])
                true = {position: label for position, label in case['true_all'].items()}
                for key in ('superficial', 'perforators'):
                    for item in evaluation.sections[key]:
                        if not item.row:
                            continue
                        printed = set().union(*(s.positions for s in item.sentences if s.kind == checks.DICTATED))
                        segments = {true[p] for p in printed if true[p].startswith('segment-')}
                        self.assertLessEqual(len(segments), 1, (item.id, sorted(segments)))

    def test_the_baker_cyst_is_never_in_a_rows_question(self):
        for case in truth.brief8_cases(4, 8008):
            if 'Baker' not in case['kind']:
                continue
            evaluation = truth.session(case).evaluation()
            cyst = {position for position, label in case['true_all'].items() if label == 'neither'
                    and evaluation.transcript.words[position].segment not in (0, len(case['texts']) - 1)}
            for question in evaluation.questions:
                self.assertFalse(cyst & set(question['asked']), (case['name'], question['id']))
