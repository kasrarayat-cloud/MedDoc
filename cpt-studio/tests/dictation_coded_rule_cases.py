"""THE RETIRED CODED-RULE TESTS' OWN INPUTS, AS FIXED CASES (lane B's B6j: the lead's D885 (2) - the coded copy rules
deleted, not repaired; its brief's 5d: "rewrite every table test pinned to a coded rule as a fixed-case pin naming its
case and truth"). Not a test module: the suite runs tests/test_*.py only. Made-up words only - every dictation here is
one a retired test wrote, no patient, no real number.

Every draft the retired tests of tests/test_dictation_tables_{surface, copies, sayings, one_order, own_stretch} gave to
dictation.note.checks.evaluate at c16148d3d - captured as each test gave it, deduplicated, its acts left out (the strict
walk, tests/dictation_answer_walk.py, presses every answer) - is one case here, in tests/dictation_round_cases.py's
format, so every reader of that module reads these too (rc.copies, rc.true_run, rc.own_runs, rc.cells_of; the walk's
Draft; tests/dictation_table_patterns.raw_answer and score):

    CASES[name] = {name, origin, template, specialty, texts, sections, tables, set_aside, never}

named '<module>/<n>' in the order the module first evaluated it, `origin` the retired tests that evaluated it (each
'<Class>.<test>'). The data is tests/dictation_coded_rule_cases.json, written by B6j's converter (scratch/b6j/part2/probe/
convert_captured.py, its every derivation printed in part2/probe/convert.log).

THE TRUTH of each source - [segment, words, nth], nth the true copy among rc.copies of those words in that segment,
read from the transcript alone, never from any claim:
- a cell source of a retired module's own spec (its X(column, (segment, words, nth)): 'the copy said for this cell')
  takes that spec's nth;
- any source said once in its segment, nth 1 - its only copy;
- a cell source of a test's own inline answer said more than once, read by hand from its dictation and written down
  in the json's `read_by_hand` with the reason;
- a sentence's source said more than once, nth 1, logged (as tests/dictation_round_cases.py's converted cases);
- a set-aside entry's and a kept copy's, tests/dictation_round_cases.py's ONE stated rule (the copy of its words no cell
  or sentence truth holds; a stutter set aside whole, its copies in order; a kept copy the one a truth holds, nearest
  after the entry first);
- nth 0, no true copy: the writer's own error (a source said nowhere in the segment it names).
The pins (FixedCasePins, used by each retired test's module) read them as tests/test_dictation_tables_cited.py reads
the rounds' cases."""
from __future__ import annotations

import json
from pathlib import Path

from tests import dictation_round_cases as rc

DATA = Path(__file__).with_name('dictation_coded_rule_cases.json')
MODULES = ('surface', 'copies', 'sayings', 'one_order', 'own_stretch')
NEVER = rc.TABLE_NEVER
CASES = {}


def _load():
    data = json.loads(DATA.read_text(encoding='utf-8'))
    for case in data['cases']:
        template = tuple(case['template'])
        CASES[case['name']] = {'name': case['name'], 'origin': tuple(case['origin']), 'template': template,
                               'specialty': rc.SPECIALTY[template], 'texts': tuple(case['texts']),
                               'sections': case['sections'], 'tables': case['tables'],
                               'set_aside': [list(each) for each in case['set_aside']], 'never': NEVER}
    return data


DATA_READ = _load()


def of_module(module) -> dict:
    """The cases of one retired module, in order."""
    return {name: case for name, case in CASES.items() if name.split('/')[0] == module}


def origins() -> dict:
    """{retired test ('<module>.<Class>.<test>'): [its cases]} - the replacement table (B6j's commit and BUILD-LOG)."""
    out = {}
    for name, case in CASES.items():
        module = name.split('/')[0]
        for test in case['origin']:
            out.setdefault(f'{module}.{test}', []).append(name)
    return out


class FixedCasePins:
    """The pins of one retired module's cases (``MODULE``), mixed into a SimpleTestCase: their truth resolves, and with
    no tags (the frozen untagged answer, B6i's note-answer@2) each cell prints its only copy or is NOT PINNED with a true
    sentence naming its place - never another copy - and a set-aside said more than once claims nothing."""
    MODULE = ''
    maxDiff = None

    def cases(self) -> dict:
        made = of_module(self.MODULE)
        self.assertTrue(made, f'no case of {self.MODULE}')
        return made

    def test_each_case_names_its_truth(self):
        for name, case in self.cases().items():
            read = rc.transcript(case)
            with self.subTest(case=name):
                for key, number, column, index, source in rc.cells_of(case):
                    if source[2]:
                        run = rc.true_run(read, source)
                        self.assertIsNotNone(run, (key, number, column, source))
                for entry in case['set_aside']:
                    self.assertIsNotNone(rc.true_run(read, entry), entry)

    def test_each_case_untagged_prints_only_a_copy_said_once_and_asks_every_other(self):
        from tests import dictation_answer_walk as aw
        from tests import dictation_table_patterns as patterns
        from tests.test_dictation_tables_cited import judge_not_pinned
        for name, case in self.cases().items():
            with self.subTest(case=name):
                evaluation = aw.Draft(case).evaluate()
                self.assertTrue(evaluation.readable, evaluation.reason)
                if case['tables'] is None:
                    continue
                scored = patterns.score(case, evaluation)
                for key, number, column, index, source in rc.cells_of(case):
                    if source[2]:  # lane B's B6l (D893 P1): said once BY ITS SURFACE
                        found = rc.surface_copies(evaluation.transcript, source[0], source[1])
                        self.assertEqual(scored[(key, number, column, index)], 'OWN' if len(found) == 1 else 'NOT_PINNED',
                                         (key, number, column, source[1]))
                for sentence in evaluation.dictated():
                    for raw, run in zip(sentence.raw_sources, sentence.sources):
                        found = rc.surface_copies(evaluation.transcript, raw['segment'], raw['words'])
                        self.assertEqual(run, found[0] if len(found) == 1 else None, (sentence.id, raw))
                ids = [entry['id'] for entry in evaluation.answer['set_aside']]
                for entry, writer_id in zip(case['set_aside'], ids):
                    if len(rc.surface_copies(evaluation.transcript, entry[0], entry[1])) > 1:
                        self.assertFalse([each.id for each in evaluation.entries if each.writer_id == writer_id], entry)
                judge_not_pinned(self, evaluation, name)

    def test_each_case_truth_tagged_prints_every_cell_with_a_truth_on_its_own_copy(self):
        """Step 6 (the lead's D885 (1)): each case's labelled answer, built from its truth (tests/
        dictation_table_patterns.raw_answer's 'labelled'), prints every cell that has a true copy on that copy; a writer's
        error (nth 0) is never silent."""
        from tests import dictation_answer_walk as aw
        from tests import dictation_table_patterns as patterns
        for name, case in self.cases().items():
            if case['tables'] is None:
                continue
            with self.subTest(case=name):
                evaluation = aw.Draft(case, mode='labelled').evaluate()
                self.assertTrue(evaluation.readable, evaluation.reason)
                scored = patterns.score(case, evaluation)
                self.assertEqual(set(scored.values()) - {'NO_TRUTH'}, {'OWN'}, scored)
