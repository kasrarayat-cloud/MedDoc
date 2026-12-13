"""THE STRICT WALK WITH THE TABLE CHECK'S ITEMS PRESENT (lane B's B6k: the owner's D889) - B6j's strict answer walk and
answer guard (tests/dictation_answer_walk.py; the lead's D885 (4), (5)) over the rounds' table cases with the check's
record first in the act log (Sign waits for the check, so it stands before any act of his), in each of the record's
shapes: a check not made (every row of the writer's an item), a dispute the referee could not settle (a row item
showing both), and a swap the referee settled for the checker with the same words (pinned: only the marks move). W1-W4,
LABEL_AMBIGUOUS and GUARD none; every row item's Keep the row and Delete the row pressed and judged by the place its
label names. Made-up words only; nothing is sent anywhere."""
from __future__ import annotations

import json
from collections import Counter

from django.test import SimpleTestCase

from dictation.note import checks, labels
from tests import dictation_answer_walk as aw
from tests import dictation_round_cases as rc
from tests import dictation_table_checker_support as cs
from tests import dictation_table_patterns as patterns
from tests.test_dictation_answers_change_only_what_they_name import CAP, failures

ANSWER = {'A': 'writer', 'B': 'checker', 'unsure': 'unsure'}  # labels.WRITER_COPY, CHECKER_COPY, UNSURE_COPY


def record(found, copies=None, state=None):
    state = state or labels.CHECKED
    answers = None if copies is None else [ANSWER[copy] for copy in copies]
    return json.loads(json.dumps(labels.check_record(state=state, job=7, found=found, answers=answers)))


def drafts(case):
    """[(shape, Draft)] of ``case`` labelled from its truth, each with one table check record first."""
    draft = aw.Draft(case, mode='labelled')
    evaluation = draft.evaluate()
    out = [('not_checked', aw.Draft(case, mode='labelled', records=[record([], state=labels.NOT_CHECKED)]))]
    cells = cs.checker_cells(case)
    if cells:
        dropped = labels.read_check(cs.checker_answer(case, draft.template, ('drop', len(cells) - 1)),
                                    evaluation.transcript, draft.template)
        found = labels.disputes(evaluation, dropped)
        out.append(('unsure', aw.Draft(case, mode='labelled', records=[record(found, ['unsure'] * len(found))])))
    swapped = patterns.swap_answer(case, draft.template)
    if swapped is not None:
        moved = aw.Draft(case, raw=swapped[0])
        truth = labels.read_check(cs.checker_answer(case, draft.template), evaluation.transcript, draft.template)
        found = labels.disputes(moved.evaluate(), truth)
        out.append(('pinned', aw.Draft(case, raw=swapped[0],
                                       records=[record(found, cs.truth_referee(case, moved.evaluate(), found))])))
    return out


class TheStrictWalkWithTheChecksItemsTests(SimpleTestCase):
    maxDiff = None

    def setUp(self):
        self.assertTrue(hasattr(labels, 'check_record') and hasattr(checks, 'TABLE_CHECK'),
                        "lane B's B6k: the table check's record")
        super().setUp()

    def test_every_answer_changes_only_what_its_label_names_with_the_checks_items_present(self):
        bad, truncated, shapes, items = {}, {}, Counter(), Counter()
        for name, case in rc.table_cases().items():
            for shape, draft in drafts(case):
                first = draft.evaluate(draft.records)
                opened = [item for item in first.open if item.get('table_check')]
                items[shape] += len(opened)
                if shape == 'pinned':  # an item only where the copy the referee chose prints other words (or none)
                    for item in opened:
                        for dispute in item['disputes']:
                            words = first.transcript.words
                            self.assertNotEqual([words[at].key for at in dispute['heard']],
                                                [words[at].key for at in dispute['printed']], (name, dispute))
                result = aw.walk(draft, cap=CAP)
                found = failures(result)
                if found:
                    bad[(name, shape)] = (found, {code: result['examples'].get(code) for code in found})
                if result['tally']['TRUNCATED']:
                    truncated[(name, shape)] = result['tally']['states']
                shapes[shape] += 1
        self.assertEqual(bad, {})
        self.assertEqual(truncated, {})
        self.assertGreater(items['not_checked'], 100, 'every row of the writer an item')
        self.assertGreater(items['unsure'], 50, 'a dispute the referee could not settle')
        self.assertGreater(shapes['pinned'], 5)
