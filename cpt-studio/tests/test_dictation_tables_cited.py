"""THE TABLE CITATIONS, PINNED ON THE ROUNDS' OWN COUNTEREXAMPLES (lane B's B6j: the lead's D885, after the owner's Fable
answer D884 - writer-cited copies for table notes; the coded copy rules deleted; the code only checks).

The data: tests/dictation_round_cases.py (every confirmed WORDS, VIEW and IDEN input of rounds 8-12, round 12's words and
view cases, the D884 checkers' own), its truth re-derived from the transcript alone; tests/dictation_table_patterns.py
(the enumerated patterns, truth by construction, and the three answer builders). Each class names what it pins:
- THE TRUTH SELF-TEST: the positions the findings quote reproduce from the transcript; every case resolves; the
  generator lists its bound; the labels this module's builders give.
- THE LABELLED REQUEST (D885 (1)): a table template's transcript document carries one letter label per word, label k
  the word at Transcript position k across the whole dictation; every other document is today's, byte for byte.
- NO TAG (D885 (2), the coded copy rules deleted): a source said once in its segment prints that copy; one said more
  than once prints nothing, asked with a true sentence naming its place - never another row's copy.
- TAGS (D885 (1)): valid tags pin their run; every fixed case truth-tagged prints every cell's own copy and asks nothing;
  every seeded-wrong answer ends asked, used twice, used and set aside or listed - never a silent other copy.
Made-up words only; nothing is sent anywhere."""
from __future__ import annotations

import json
import re
import unittest

from django.test import SimpleTestCase

from dictation import library
from dictation.note import checks, schema
from dictation.note import request as note_request
from tests import dictation_answer_walk as aw
from tests import dictation_round_cases as rc
from tests import dictation_table_patterns as patterns

# The positions the findings quote, reproduced (fable-check-d884/stop-rounds fixed_cases.json 'expect': each the
# finding's own words - [what, case, segment, words, nth, [first, last position the finding quotes]])
QUOTED = [
    ('vein (2nd saying)', 'R8-WORDS-1', 'S2', 'mid thigh', 2, (12, 13)),
    ('diameter own (2nd saying)', 'R8-WORDS-1', 'S2', '5 millimeters', 2, (14, 15)),
    ('diameter the head printed (1st saying)', 'R8-WORDS-1', 'S2', '5 millimeters', 1, (10, 11)),
    ('junction name 2nd saying', 'R8-WORDS-2', 'S2', 'great saphenous vein at the junction', 2, (17, 22)),
    ('mid calf own diameter', 'R8-WORDS-2', 'S2', '7.1 millimeters', 3, (30, 31)),
    ('junction 2nd diameter (mid calf printed it)', 'R8-WORDS-2', 'S2', '7.1 millimeters', 2, (23, 24)),
    ('row 3 reflux', 'R8-VIEW-1', 'S2', 'reflux 2 seconds', 1, (10, 12)),
    ('row 4 reflux', 'R8-VIEW-1', 'S2', 'reflux 2 seconds', 2, (15, 17)),
    ('mid thigh reflux (op start 20 end 23)', 'R8-VIEW-2', 'S2', 'reflux 2 seconds', 1, (20, 22)),
    ('below knee own diameter (row 1 printed it)', 'R9-WORDS-2', 'S2', '5 millimeters', 3, (19, 20)),
    ('mid calf stutter 1st copy (row 2 printed it)', 'R9-WORDS-2', 'S2', '5 millimeters', 1, (10, 11)),
    ('mid calf real name', 'R10-WORDS-1', 'S2', 'mid calf', 2, (17, 18)),
    ('abandoned start', 'R10-WORDS-1', 'S2', 'mid calf', 1, (8, 9)),
    ('below knee diameter', 'R10-WORDS-1', 'S2', '5 millimeters', 1, (12, 13)),
    ('stutter 1st copy', 'R10-WORDS-1', 'S2', '5 millimeters', 2, (19, 20)),
    ('row 1 stutter 2nd copy (row 2 printed it)', 'R11-WORDS-1', 'S2', 'six point two millimeters', 2, (18, 21)),
    ('row 2 own stutter 1st', 'R11-WORDS-1', 'S2', 'six point two millimeters', 3, (27, 30)),
    ('row 2 own stutter 2nd', 'R11-WORDS-1', 'S2', 'six point two millimeters', 4, (31, 34)),
    ('proximal thigh late reflux', 'R11-WORDS-2', 'S2', 'reflux two seconds', 3, (30, 32)),
    ('mid thigh stutter 1st (row 1 printed it)', 'R11-WORDS-2', 'S2', 'reflux two seconds', 1, (18, 20)),
    ('mid thigh own diameter', 'R11-IDEN-1', 'S2', '6 millimeters', 1, (10, 11)),
    ('below knee stutter 1st (row 1 printed it)', 'R11-IDEN-1', 'S2', '6 millimeters', 2, (17, 18)),
    ('row 2 reflux', 'R12-WORDS-1', 'S3', 'no reflux', 1, (20, 21)),
    ('row 3 reflux', 'R12-WORDS-1', 'S3', 'no reflux', 2, (26, 27)),
    ('row 4 reflux', 'R12-WORDS-1', 'S3', 'no reflux', 3, (32, 33)),
    ('copy 1', 'R12-WORDS-2', 'S2', 'reflux 2 seconds', 1, (16, 18)),
    ('copy 2', 'R12-WORDS-2', 'S2', 'reflux 2 seconds', 2, (19, 21)),
    ("copy 3 (the calf's)", 'R12-WORDS-2', 'S2', 'reflux 2 seconds', 3, (26, 28)),
    ('identifier run (op start 8 end 15)', 'R12-VIEW-1', 'S3', rc.IDENT, 1, (8, 14)),
]
# the writer's own errors - cells with no true copy (the lead's D885 brief names them), by case
WRITER_ERRORS = {'R8-VIEW-1': [('superficial', 2, 'vein'), ('superficial', 2, 'reflux')],
                 'R8-VIEW-2': [('superficial', 1, 'reflux')],
                 'R12-VIEW-3b': [('superficial', 2, 'diameter')], 'R12-VIEW-3b-aside': [('superficial', 2, 'diameter')]}
# THE ENUMERATED BOUND (tests/dictation_table_patterns.configurations(), by family)
BOUND = {'A': 816, 'B': 16, 'C': 8, 'D': 8, 'E': 16, 'F': 8}
# gv09-realistic (the Dictation test's made-up spoken scenario, dict-test-20261212 lab/pairs): ONE 135-word segment
GV09_REALISTIC = (
    'right lower extremity venous duplex limited study indication right leg swelling after knee surgery uh two weeks ago '
    'supine exam compression and color doppler there is no there is no thrombus in the common femoral or femoral vein the '
    'popliteal vein is uh partially compressible with nonocclusive thrombus the peroneal veins are non compressible with '
    'occlusive thrombus hold on can you turn a little toward me thanks right leg great saphenous at the junction four '
    'point eight millimeters no reflux great saphenous at the knee three point nine millimeters no reflux small saphenous '
    'three point one millimeters no reflux there is a baker cyst four point two by two point one centimeters acute right '
    'popliteal and peroneal vein thrombosis nonocclusive in the popliteal results called to doctor ingrid palisade at '
    'three fifteen read back confirmed')


def template_of(case):
    library._loaded.clear()
    return library.load(*case['template'])


# --- (0) the truth self-test (green at every commit) ---------------------------------------------------------------

class TheTruthSelfTests(SimpleTestCase):
    maxDiff = None

    def test_the_positions_the_findings_quote_reproduce_from_the_transcript_alone(self):
        mismatches = []
        for what, name, segment, words, nth, (first, last) in QUOTED:
            found = rc.copies(rc.transcript(rc.CASES[name]), segment, words)
            got = found[nth - 1] if len(found) >= nth else None
            if got is None or (got[0], got[-1]) != (first, last):
                mismatches.append((name, what, got))
        self.assertEqual(mismatches, [])
        self.assertEqual(len(QUOTED), 29)

    def test_every_case_resolves_and_the_writers_errors_are_no_true_copy(self):
        self.assertEqual((len(rc.CASES), len(rc.table_cases()), len(rc.note_cases())), (109, 78, 31))
        for name, case in rc.CASES.items():
            read = rc.transcript(case)
            with self.subTest(case=name):
                errors = [(key, number, column) for key, number, column, _index, source in rc.cells_of(case)
                          if not source[2]]
                self.assertEqual(errors, WRITER_ERRORS.get(name, []))
                for key, number, column, _index, source in rc.cells_of(case):
                    if source[2]:
                        self.assertIsNotNone(rc.true_run(read, source), (key, number, column))
                for entry in case['set_aside']:
                    self.assertIsNotNone(rc.true_run(read, entry), entry)
                    for kept in entry[4]:
                        self.assertIsNotNone(rc.true_run(read, kept), kept)
                runs = [rc.true_run(read, source) for *_spot, source in rc.cells_of(case) if source[2]]
                for run, (key, number, column, index, source) in zip(runs, [c for c in rc.cells_of(case) if c[4][2]]):
                    self.assertEqual([read.words[position].key for position in run],
                                     [checks.word_key(token) for token in source[1].split()])

    def test_a_copy_in_a_rows_own_stutter_is_its_own_and_another_rows_equal_copy_never_is(self):
        owns = rc.own_runs(rc.CASES['R9-WORDS-2'])
        self.assertEqual(owns[('superficial', 1, 'diameter', 0)], [(10, 11), (12, 13)])  # the mid calf's stutter
        self.assertEqual(owns[('superficial', 2, 'diameter', 0)], [(19, 20)])  # below knee's: never the mid calf's
        owns = rc.own_runs(rc.CASES['R12-WORDS-1'])
        self.assertEqual([owns[('superficial', row, 'reflux', 0)] for row in (2, 3, 4)],
                         [[(20, 21)], [(26, 27)], [(32, 33)]])

    def test_the_generator_lists_its_bound_and_its_truth_by_construction(self):
        counted = {}
        names = set()
        for spec in patterns.configurations():
            counted[spec['name'][0]] = counted.get(spec['name'][0], 0) + 1
            self.assertNotIn(spec['name'], names)
            names.add(spec['name'])
            read = rc.transcript(spec)
            spots = set()
            for key, number, column, index, source in rc.cells_of(spec):
                if source[2]:
                    run = rc.true_run(read, source)
                    self.assertEqual([read.words[p].key for p in run],
                                     [checks.word_key(token) for token in source[1].split()], spec['name'])
                    self.assertFalse(spots & set(run), (spec['name'], 'two cells on one true copy'))
                    spots |= set(run)
        self.assertEqual(counted, BOUND)
        self.assertEqual(sum(counted.values()), 872)

    def test_the_builders_labels_are_letters_numbering_the_whole_dictation(self):
        labels = [patterns.label(position) for position in range(800)]
        self.assertEqual(labels[:3] + labels[674:678], ['aa', 'ab', 'ac', 'zy', 'zz', 'aaa', 'aab'])
        self.assertEqual(len(set(labels)), 800)
        self.assertTrue(all(re.fullmatch('[a-z]{2,3}', each) for each in labels))
        case = rc.CASES['R12-WORDS-1']
        raw = patterns.raw_answer(case, template_of(case), 'labelled')
        sources = patterns.cell_sources(raw)
        self.assertEqual([source['tags'] for *_rest, source in sources if source['words'] == 'no reflux'],
                         [['au', 'av'], ['ba', 'bb'], ['bg', 'bh']])  # 20-21, 26-27, 32-33
        self.assertEqual(json.loads(json.dumps(patterns.raw_answer(case, template_of(case))))['tables']['superficial']
                         ['rows'][1]['cells'][2]['sources'], [{'segment': 'S3', 'words': 'no reflux'}])



class TheStrictJudgeFiresWhereTheLenientOneCannotTests(SimpleTestCase):
    """The walk's positive control (tests/dictation_answer_walk.py): with a used entry's card put back to B6h's - ONE
    plain 'Leave it out' naming no place, its press taking the words out of every sentence printing them (the shape that
    emptied two rows: R11-WORDS-1, the answer-guard checker's t_one_aside_two_rows) - the strict judge fires, the lenient
    one (B6c's 'holding' reading: an answer naming nothing may change any sentence printing its words) stays at 0; and
    on the code as it is, neither fires on those notes. Scoped by a patch of this test alone."""

    CASES = ('one_aside_two_rows', 'R11-WORDS-1', 'nfn_two', 'R12-VIEW-1-two-places-stutter')

    def unnamed_plain_leave_out(self):
        from unittest import mock
        choices, labels = checks.Evaluation.choices, checks.Evaluation.choice_labels

        def plain(self, entry):
            made = choices(self, entry)
            if entry.used and any(choice == checks.LEAVE_OUT or choice.startswith('leave_out_of:') for choice in made):
                return [choice for choice in made if choice == checks.PUT_BACK] + [checks.LEAVE_OUT]
            return made

        def unnamed(self, entry):
            made = dict(labels(self, entry))
            if entry.used:
                made[checks.LEAVE_OUT] = 'Leave out' if entry.reason == checks.IDENTIFIER else 'Leave it out'
            return made
        return mock.patch.multiple(checks.Evaluation, choices=plain, choice_labels=unnamed)

    def test_the_strict_judge_fires_on_an_unnamed_leave_it_out_and_the_lenient_one_does_not(self):
        with self.unnamed_plain_leave_out():
            for name in self.CASES:
                with self.subTest(name):
                    strict = aw.walk(aw.Draft(rc.CASES[name]), cap=300)['tally']
                    lenient = aw.walk(aw.Draft(rc.CASES[name]), cap=300, lenient=True)['tally']
                    self.assertGreater(strict['W1'], 0)
                    self.assertEqual(lenient['W1'], 0)
        for name in self.CASES:
            with self.subTest(name, patched=False):
                self.assertEqual(aw.walk(aw.Draft(rc.CASES[name]), cap=300)['tally']['W1'], 0)
