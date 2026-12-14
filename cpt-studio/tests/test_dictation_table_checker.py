"""THE TABLE CHECKER, PURE (lane B's B6k: the owner's D889 - "then add it", by his standing D568: independent reads that
must AGREE, a Fable REFEREE for disagreements, a person only where the referee is unsure; code is plumbing).

Each class names what it pins - no AI call, no database, nothing sent; every answer a FIXTURE built from the truth
(tests/dictation_table_checker_support.py):
- THE CHECKER'S REQUEST: note-blind (no note text, no cell text, no patient, no typed word), the template's own table
  definitions (never ROW_FALLBACK), the writer's own labelled dictation byte for byte, the text form; pinned.
- ITS READER: a full read, or NO read - every malformed answer, never a partial one.
- THE COMPARISON: cells only; agreement says nothing; each disagreement shape is one dispute of its cell.
- THE REFEREE: its request (the disputes, never which reading is whose) and its strict reader.
- THE ANSWER APPLIED: A - nothing; B, the same words - the cell pinned (only the marks move); B, other words, unsure, or no
  answer - a must-act row item showing both; a check not made - every row the doctor's to check; a check out - Sign waits.
Made-up words only."""
from __future__ import annotations

import hashlib
import json

from django.test import SimpleTestCase

from dictation import library
from dictation.note import checks, labels
from dictation.note import request as note_request
from tests import dictation_answer_walk as aw
from tests import dictation_round_cases as rc
from tests import dictation_table_checker_support as cs
from tests import dictation_table_patterns as patterns

ANSWER = {'A': 'writer', 'B': 'checker', 'unsure': 'unsure'}  # labels.WRITER_COPY, CHECKER_COPY, UNSURE_COPY (pinned below)
CANARIES = ('Synthetic Walker', '1970-01-01', 'Synthetic Vein Center', 'Dr Referring Example', 'ZZWRITERTEXTZZ')


def case_of(name):
    return rc.CASES[name]


class Built(SimpleTestCase):
    """Every class here first asserts that the checker exists (lane B's B6k), so a run on a code without it fails on an
    assertion, never on an import or a missing name."""

    def setUp(self):
        for name in ('build_check', 'read_check', 'disputes', 'build_referee', 'read_referee', 'check_record'):
            self.assertTrue(hasattr(labels, name), f"lane B's B6k: labels.{name}")
        self.assertTrue(hasattr(checks, 'TABLE_CHECK'), "lane B's B6k: the check's record")
        super().setUp()


def made(case, mode='labelled', seeded=None, raw=None):
    """A draft of ``case`` through the pure checks (the strict walk's Draft: stored as the review stores it)."""
    return aw.Draft(case, mode=mode, seeded=seeded, raw=raw)


def heard(case, draft, text=None):
    """The checker's read of ``text`` (the truth answer by default) for ``draft``."""
    text = cs.checker_answer(case, draft.template) if text is None else text
    return labels.read_check(text, draft.evaluate().transcript, draft.template)


def record(found, copies=None, state=None):
    state = state or labels.CHECKED
    answers = None if copies is None else [ANSWER[copy] for copy in copies]
    return json.loads(json.dumps(labels.check_record(state=state, job=7, found=found, answers=answers)))


def with_record(draft, op, acts=(), at=1):
    """``draft`` evaluated with the check's record at edit ``at`` among ``acts``."""
    return draft.evaluate([('edit', at, op)] + list(acts))


def items_of(evaluation):
    return [item for item in evaluation.open if item.get('table_check') or item['kind'] == checks.TABLE_CHECKING]


def labelled_raw(case, template, text='ZZWRITERTEXTZZ'):
    """The labelled writer's answer for ``case`` with every cell's and sentence's writer text replaced by ``text``."""
    raw = patterns.raw_answer(case, template, 'labelled')
    for table in raw.get('tables', {}).values():
        for row in table['rows']:
            for cell in row['cells']:
                cell['text'] = text
    for section in raw['sections']:
        for item in section['items']:
            for sentence in item['sentences']:
                sentence['text'] = text
    return raw


class TheCheckersRequestTests(Built):
    """The checker's request (labels.build_check): note-blind - built from the template and the confirmed segments alone,
    so no note text, cell text, patient or typed word can reach it - its definitions the template's own words, its
    dictation the writer's own labelled document byte for byte, the text form; every word pinned."""

    def setUp(self):
        super().setUp()
        library._loaded.clear()
        self.template = library.load('vein.duplex', 3)
        self.case = case_of('R12-WORDS-1')
        self.texts = list(self.case['texts'])

    def test_the_request_holds_the_definitions_the_writers_labelled_dictation_and_the_instruction_only(self):
        request = labels.build_check(self.template, self.texts)
        params = request.params
        self.assertEqual(set(params), set(note_request.REQUEST_KEYS))
        self.assertEqual(note_request.forbidden_keys_in(params), [])
        self.assertEqual((params['model'], params['max_tokens']), (note_request.NOTE_MODEL, labels.CHECK_MAX_TOKENS))
        self.assertEqual(params['output_config'], {'effort': 'high'}, 'the text form: no format (D734)')
        content = params['messages'][0]['content']
        self.assertEqual([part['type'] for part in content], ['text', 'document', 'text'])
        self.assertEqual(content[0]['text'], labels.check_definitions(self.template))
        self.assertEqual(content[1]['title'], 'Dictation')
        writer = note_request.build(self.template, (), self.texts, {'type': 'object'})
        self.assertEqual(content[1]['source']['data'], writer.params['messages'][0]['content'][1]['source']['data'],
                         "the writer's own labelled document, byte for byte")
        self.assertEqual(content[1]['source']['data'], note_request.labelled_document(self.texts))
        self.assertEqual(request.text_sha256, writer.text_sha256)
        self.assertEqual(content[2]['text'], labels.CHECK_INSTRUCTION)
        schema = json.dumps(labels.check_schema(self.template), ensure_ascii=False, separators=(',', ':'))
        self.assertEqual(params['system'], labels.CHECK_SYSTEM + '\n\n' + note_request.TEXT_FORM_LEAD + '\n' + schema)

    def test_it_is_note_blind_whatever_the_note_says(self):
        """The request takes no answer at all; and a draft whose every text is a canary changes nothing in it."""
        before = labels.build_check(self.template, self.texts)
        draft = made(self.case, raw=labelled_raw(self.case, self.template))
        self.assertEqual(labels.build_check(draft.template, [row['text'] for row in draft.segments]).sha256,
                         before.sha256)
        sent = json.dumps(before.params)
        for canary in CANARIES + ('Interpreting physician', 'Was the reflux tested'):
            with self.subTest(canary=canary):
                self.assertNotIn(canary, sent)

    def test_the_definitions_are_the_templates_own_words_never_the_untried_fallback(self):
        text = labels.check_definitions(self.template)
        self.assertNotIn('One row is one', text)
        self.assertEqual(text.split('\n')[0], labels.TABLES_TITLE)
        self.assertEqual(text.split('\n')[1:], [
            'superficial | Superficial veins | By leg: each vein and segment, then its diameter, then its reflux. | '
            'vein = Vein and segment; diameter = Diameter; reflux = Reflux',
            'perforators | Perforator veins | Each refluxing perforator: its site, then its diameter, then its '
            'reflux. | perforator = Perforator and site; diameter = Diameter; reflux = Reflux'])

    def test_a_template_without_a_table_has_no_check(self):
        with self.assertRaises(note_request.RequestRefused):
            labels.build_check(library.load('vein.duplex', 2), self.texts)

    def test_every_word_it_sends_is_pinned(self):
        pins = {
            'CHECK_SYSTEM': hashlib.sha256(labels.CHECK_SYSTEM.encode('utf-8')).hexdigest(),
            'REFEREE_SYSTEM': hashlib.sha256(labels.REFEREE_SYSTEM.encode('utf-8')).hexdigest(),
            'TABLES_TITLE': hashlib.sha256(labels.TABLES_TITLE.encode('utf-8')).hexdigest(),
            'REFEREE_TITLE': hashlib.sha256(labels.REFEREE_TITLE.encode('utf-8')).hexdigest(),
            'request R12-WORDS-1': labels.build_check(self.template, self.texts).sha256,
        }
        self.assertEqual(pins, CHECK_PINS)
        self.assertEqual((labels.CHECK_VERSION, labels.REFEREE_VERSION, labels.CHECK_MAX_TOKENS,
                          labels.REFEREE_MAX_TOKENS, labels.CHECK_EFFORT),
                         ('dictation-table-check@1', 'dictation-table-referee@1', 16_000, 16_000, 'high'))
        self.assertEqual(ANSWER, {'A': labels.WRITER_COPY, 'B': labels.CHECKER_COPY, 'unsure': labels.UNSURE_COPY})
        self.assertEqual(labels.ANSWERS, ('writer', 'checker', 'unsure', 'none'))


# B6k's new pins (moved only by a deliberate change of a word the checker or the referee is sent)
CHECK_PINS = {
    'CHECK_SYSTEM': '1331e6b4f5f547836b76adfb99272066d4a28ec72bb5c24fa9a14e58f6e5125d',
    'REFEREE_SYSTEM': '32a7f6c3525888c686cfbf34293a3ccd45bb37a02fc1c425d9bc5eb9fdf3e197',
    'TABLES_TITLE': '010aa1a82049cf2c2e21cec2088636d9b2e0c6aad9b7085a31d521c481879e30',
    'REFEREE_TITLE': '7d0e1c152c5efa035692b8b573c5b4678c0d7b03dbf304dacff257cd3febc207',
    'request R12-WORDS-1': '26a492af37b57ce098da529beec5f8f64a79cfc1881c20ff3283da2f5c834e19',
}


class TheCheckersReaderTests(Built):
    """labels.read_check: a full read or NO read - every malformed answer is no read, never a partial one."""

    def setUp(self):
        super().setUp()
        self.case = case_of('R12-WORDS-1')
        self.draft = made(self.case)
        self.transcript = self.draft.evaluate().transcript
        self.truth = json.loads(cs.checker_answer(self.case, self.draft.template))

    def read(self, data):
        text = data if isinstance(data, str) else json.dumps(data)
        return labels.read_check(text, self.transcript, self.draft.template)

    def test_the_truth_is_a_full_read_of_every_cell(self):
        read = self.read(self.truth)
        self.assertTrue(read.valid, read.problem)
        self.assertEqual([cell[:3] for cell in read.cells],
                         [('superficial', 0, 'vein'), ('superficial', 0, 'reflux'), ('superficial', 1, 'vein'),
                          ('superficial', 1, 'diameter'), ('superficial', 1, 'reflux'), ('superficial', 2, 'vein'),
                          ('superficial', 2, 'diameter'), ('superficial', 2, 'reflux'), ('superficial', 3, 'vein'),
                          ('superficial', 3, 'diameter'), ('superficial', 3, 'reflux')])
        self.assertEqual(read.cells[4][3], (20, 21), "row 2's own 'no reflux'")
        self.assertTrue(self.read('```json\n' + json.dumps(self.truth) + '\n```').valid, 'one fence stripped')

    def test_every_malformed_answer_is_no_read(self):
        import copy
        cell = ('tables', 'superficial', 'rows', 1, 'cells', 2)

        def changed(path, value=None, drop=None):
            data = copy.deepcopy(self.truth)
            at = data
            for step in path[:-1]:
                at = at[step]
            if drop:
                del at[path[-1]][drop]
            else:
                at[path[-1]] = value
            return data
        shift = copy.deepcopy(self.truth)
        target = shift['tables']['superficial']['rows'][1]['cells'][2]
        target['tags'] = [cs.label(patterns.LETTERS.index(tag[0]) * 26 + patterns.LETTERS.index(tag[1]) + 1)
                          for tag in target['tags']]
        twice = copy.deepcopy(self.truth)
        twice['tables']['superficial']['rows'][2]['cells'][2] = dict(self.truth['tables']['superficial']['rows'][1]['cells'][2])
        # labels out of order (or one label twice) whose words echo them as given: the order rule alone refuses it
        backwards = copy.deepcopy(self.truth)
        turned = backwards['tables']['superficial']['rows'][1]['cells'][2]
        self.assertGreater(len(turned['tags']), 1)
        turned['tags'], turned['words'] = list(reversed(turned['tags'])), ' '.join(reversed(turned['words'].split()))
        self.assertEqual(self.read(backwards).problem, 'label')
        doubled = copy.deepcopy(self.truth)
        again = doubled['tables']['superficial']['rows'][1]['cells'][2]
        again['tags'], again['words'] = again['tags'][:1] * 2, ' '.join(again['words'].split()[:1] * 2)
        self.assertEqual(self.read(doubled).problem, 'label')
        # one column twice in a row, the second cell's words no other cell's: the column rule alone refuses it
        column_twice = copy.deepcopy(self.truth)
        moved = column_twice['tables']['superficial']['rows'][3]['cells'].pop(1)
        self.assertEqual(moved['column'], 'diameter')
        column_twice['tables']['superficial']['rows'][2]['cells'].append(moved)
        self.assertEqual(self.read(column_twice).problem, 'column')
        cases = {
            'not JSON': 'the rows are fine',
            'prose before it': 'Here it is: ' + json.dumps(self.truth),
            'two fences': '```\n```json\n' + json.dumps(self.truth) + '\n```\n```',
            'a key more': dict(self.truth, rows=[]),
            'a table missing': {'tables': {'superficial': self.truth['tables']['superficial']}},
            'a table the template lacks': {'tables': dict(self.truth['tables'], deep={'rows': []})},
            'a row key more': changed(('tables', 'superficial', 'rows', 0), {'cells': self.truth['tables']['superficial']['rows'][0]['cells'], 'name': []}),
            'a row of no cell': changed(('tables', 'superficial', 'rows', 0), {'cells': []}),
            'a cell key missing': changed(cell, drop='words'),
            'a column of another table': changed(cell + ('column',), 'perforator'),
            'a column twice in a row': changed(('tables', 'superficial', 'rows', 1, 'cells'),
                                               self.truth['tables']['superficial']['rows'][1]['cells'][:2]
                                               + [dict(self.truth['tables']['superficial']['rows'][1]['cells'][1])]),
            'no tag': changed(cell + ('tags',), []),
            'a tag not a string': changed(cell + ('tags',), [1, 2]),
            'a label with a digit': changed(cell + ('tags',), ['a1', 'a2']),
            'a label past the dictation': changed(cell + ('tags',), ['zy', 'zz']),
            'labels out of order': changed(cell + ('tags',), list(reversed(self.truth['tables']['superficial']['rows'][1]['cells'][2]['tags']))),
            'words that do not echo the labels': shift,
            'fewer words than labels': changed(cell + ('words',), 'no'),
            'a word in two cells': twice,
            'a column twice in a row, other words': column_twice,
            'labels out of order, the words in that order': backwards,
            'one label twice, its word twice': doubled,
            'a repeated key': '{"tables": {}, "tables": {}}',
            'NaN': '{"tables": NaN}',
        }
        for name, data in cases.items():
            with self.subTest(name=name):
                read = self.read(data)
                self.assertFalse(read.valid, name)
                self.assertEqual(read.cells, (), 'no partial read')


class TheComparisonTests(Built):
    """labels.disputes: cells only, mechanical, flags only - agreement says nothing; a cell the checker heard in another
    row or column, or did not hear, is a dispute of that cell, with the checker's copy of the same row and column."""

    def test_a_true_writer_and_a_true_checker_agree_on_every_fixed_and_generated_case(self):
        names = [name for name in rc.table_cases()]
        configurations = list(patterns.configurations())
        both = 0
        for case in [rc.CASES[name] for name in names] + configurations:
            draft = made(case)
            evaluation = draft.evaluate()
            read = heard(case, draft)
            self.assertTrue(read.valid, (case['name'], read.problem))
            found = labels.disputes(evaluation, read)
            # the one disagreement is one copy given to two rows - the writer's own error (family C 'both': no true
            # copy of its own), or a copy the truth gives two rows ('5 millimeters ... reflux 2 seconds each'): the
            # checker gives it to the first row only, as TABLE_RULES does and it is told; a cell that prints nothing
            # (a name never said: no copy to cite) is no cell the comparison reads
            printed = patterns.evaluation_cells(evaluation)
            read_ = rc.transcript(case)
            taken, errors = set(), set()
            for key, number, column, _, source in rc.cells_of(case):
                run = set(rc.true_run(read_, source) or ()) if source[2] else set()
                if getattr(printed.get((key, number, column)), 'positions', None) and (not run or run <= taken):
                    errors.add((key, number, column))
                taken |= run
            rows = {item_id: (key, number + 1) for key, ids in evaluation.original_items.items()
                    for number, item_id in enumerate(ids)}
            self.assertEqual({(dispute['table'], rows[dispute['item']][1], dispute['column']) for dispute in found},
                             errors, case['name'])
            both += bool(found)
        self.assertGreaterEqual(both, 4, "family C 'both' at least")

    def test_a_cell_printed_on_another_rows_copy_is_disputed_with_its_own_rows_copy(self):
        case = case_of('R12-WORDS-1')
        spots = [spot for kind, spot in patterns.seed_spots(case) if kind == 'other_copy']
        self.assertTrue(spots)
        for spot in spots:
            with self.subTest(spot=spot):
                draft = made(case, seeded=('other_copy', spot))
                found = labels.disputes(draft.evaluate(), heard(case, made(case)))
                self.assertEqual(len(found), 1)
                self.assertEqual(found[0]['column'], 'reflux')
                self.assertNotEqual(found[0]['printed'], found[0]['heard'])
                self.assertEqual(len(found[0]['heard']), 2, "the checker's copy of the same row and column")

    def test_two_rows_swapping_identical_words_are_both_disputed(self):
        found_any = 0
        for case in list(patterns.configurations())[:120]:
            swapped = patterns.swap_answer(case, made(case).template)
            if swapped is None:
                continue
            found = labels.disputes(made(case, raw=swapped[0]).evaluate(), heard(case, made(case)))
            self.assertEqual(len(found), 2, case['name'])
            self.assertEqual({tuple(dispute['printed']) for dispute in found},
                             {tuple(dispute['heard']) for dispute in found}, 'each the other copy')
            found_any += 1
        self.assertGreater(found_any, 50)

    def test_a_value_the_checker_did_not_hear_is_disputed_with_no_copy(self):
        """A value the checker did not hear: that cell alone, with no copy. Lane B's B6l (the lead's D893 P3): a NAME it did
        not hear leaves its writer row matched to no checker row - every cell of that row is disputed, with no copy."""
        case = case_of('R12-WORDS-1')
        draft = made(case)
        cells = cs.checker_cells(case)
        for spot, (key, number, column, positions) in enumerate(cells):
            with self.subTest(spot=spot):
                read = heard(case, draft, cs.checker_answer(case, draft.template, ('drop', spot)))
                found = labels.disputes(draft.evaluate(), read)
                if column == 'vein':
                    row = [(each[2], list(each[3]), []) for each in cells if each[:2] == (key, number)]
                    self.assertEqual([(dispute['column'], dispute['printed'], dispute['heard']) for dispute in found], row)
                else:
                    self.assertEqual([(dispute['column'], dispute['printed'], dispute['heard']) for dispute in found],
                                     [(column, list(positions), [])])

    def test_a_name_printed_on_another_rows_copy_matches_that_row_and_its_values_are_disputed(self):
        """Lane B's B6l (the lead's D893 P3, R13-WORDS-3): rows are matched by their exact name labels, never by votes - a
        name on another row's copy matches THAT checker row, so the row's own values are the cells disputed (each against
        that row's copy), and the referee is asked which copy holds the named row's value: never the circular question
        of whether a name is its own row's. (B6k's vote matching disputed the name alone.)"""
        case = next(case for case in patterns.configurations() if case['name'] == 'E-NN-same-plain')
        spots = [spot for kind, spot in patterns.seed_spots(case) if kind == 'other_copy' and spot[1] == 0]
        self.assertTrue(spots)
        draft = made(case, seeded=('other_copy', spots[0]))
        found = labels.disputes(draft.evaluate(), heard(case, made(case)))
        self.assertEqual(sorted(dispute['column'] for dispute in found), ['diameter', 'reflux'])
        self.assertTrue(all(dispute['heard'] and dispute['heard'] != dispute['printed'] for dispute in found), found)

    def test_a_name_heard_in_another_checker_row_matches_that_row(self):
        """The checker gives row 1's name to its row 2 (in place of row 2's own). Lane B's B6l (the lead's D893 P3): row 1
        is matched to the checker row naming its name copy - the checker's row 2 - so its two values are disputed against
        that row's (B6k's votes kept it on the checker's row 1 and disputed its name alone); row 2, whose name copy no
        checker row names, has every cell disputed with no copy."""
        case = next(case for case in patterns.configurations() if case['name'] == 'E-NN-same-plain')
        draft = made(case)
        evaluation = draft.evaluate()
        data = json.loads(cs.checker_answer(case, draft.template))
        rows = data['tables']['superficial']['rows']
        name = rows[0]['cells'].pop(0)
        self.assertEqual((name['column'], rows[1]['cells'][0]['column']), ('vein', 'vein'))
        rows[1]['cells'][0] = name
        read = labels.read_check(json.dumps(data), evaluation.transcript, draft.template)
        self.assertTrue(read.valid, read.problem)
        found = labels.disputes(evaluation, read)
        first, second = evaluation.original_items['superficial'][:2]
        theirs = {column: list(positions) for key, number, column, positions in cs.checker_cells(case)
                  if (key, number) == ('superficial', 1)}
        self.assertEqual([(dispute['column'], dispute['heard']) for dispute in found if dispute['item'] == first],
                         [('diameter', theirs['diameter']), ('reflux', theirs['reflux'])], "matched to the checker's row 2")
        self.assertEqual(sorted({(dispute['column'], tuple(dispute['heard'])) for dispute in found
                                 if dispute['item'] == second}), [('diameter', ()), ('reflux', ()), ('vein', ())])

    def test_a_copy_two_rows_print_is_no_vote_so_a_row_of_shared_values_keeps_its_own_name(self):
        """One copy printed by two rows ('each') is no evidence of which row it is: the second row's name votes alone,
        so its shared values - the checker gave them to the first row only - are its cells disputed, never its name."""
        case = {'name': 'B6k-shared-both', 'origin': "lane B's B6k mutation pin k13", 'template': rc.VEIN,
                'specialty': rc.SPECIALTY[rc.VEIN],
                'texts': (rc.STUDY, 'proximal thigh and mid thigh measure 5 millimeters with reflux 2 seconds each.'),
                'sections': {'study': [[[rc.src('S1')]]]},
                'tables': {'superficial': [
                    [rc.cell('vein', rc.src('S2', 'proximal thigh')), rc.cell('diameter', rc.src('S2', '5 millimeters')),
                     rc.cell('reflux', rc.src('S2', 'reflux 2 seconds'))],
                    [rc.cell('vein', rc.src('S2', 'mid thigh')), rc.cell('diameter', rc.src('S2', '5 millimeters')),
                     rc.cell('reflux', rc.src('S2', 'reflux 2 seconds'))]]},
                'set_aside': [], 'never': ()}
        draft = made(case)
        evaluation = draft.evaluate()
        second = evaluation.original_items['superficial'][1]
        shared = {position for position, printers in evaluation.printed_map().items() if len(printers) > 1}
        self.assertEqual(len(shared), 5, "'5 millimeters' and 'reflux 2 seconds', printed by both rows")
        read = heard(case, draft)
        self.assertTrue(read.valid, read.problem)
        found = labels.disputes(evaluation, read)
        self.assertEqual(sorted((dispute['column'], tuple(dispute['heard'])) for dispute in found
                                if dispute['item'] == second), [('diameter', ()), ('reflux', ())])
        self.assertEqual([dispute for dispute in found if dispute['item'] != second], [])

    def swap_settled(self, name):
        """The named residual of round case ``name`` (two rows swapping identical words, valid tags) compared with the
        true checker, and the disputes settled by a referee reading the truth: (disputes, scores after)."""
        case = case_of(name)
        true = made(case)
        swapped = made(case, raw=patterns.swap_answer(case, true.template)[0])
        evaluation = swapped.evaluate()
        found = labels.disputes(evaluation, heard(case, true))
        after = with_record(swapped, record(found, cs.truth_referee(case, evaluation, found)))
        return case, evaluation, found, patterns.score(case, after)

    def test_a_sentence_printing_a_rows_words_leaves_the_rows_cells_voting(self):
        """The impression repeats the rows' names on the rows' own copies: those copies are printed twice - by a cell and
        by a sentence - yet a sentence is no other row, so the names still vote: the two swapped diameters are the cells
        disputed, each against its own row's copy, and the truth's referee pins both back."""
        case, evaluation, found, scored = self.swap_settled('r12w-c1-c1_impression_after_rows_separate_sources')
        self.assertTrue({8, 9, 15, 16} <= {position for position, printers in evaluation.printed_map().items()
                                          if len(printers) > 1}, 'the names, printed by a cell and a sentence')
        self.assertEqual(sorted((dispute['column'], tuple(dispute['printed']), tuple(dispute['heard'])) for dispute in found),
                         [('diameter', (10, 11), (17, 18)), ('diameter', (17, 18), (10, 11))])
        self.assertEqual(set(scored.values()) - {'OWN', 'NO_TRUTH'}, set(), scored)

    def test_two_junction_rows_on_each_others_name_copy_are_disputed_by_their_values(self):
        """A junction row is its name and one value: the right leg's junction row printing the left leg's 'junction'.
        Lane B's B6l (the lead's D893 P3): matched by its name copy, it is compared with the checker's LEFT junction row -
        its diameter (its own, '7 millimeters') disputed against that row's ('8 millimeters'), and the left row's the
        other way: other words, so the referee's answer is a must-act item for each, showing both - never silent. (B6k's
        tie rule disputed the names against each other - the circular question round 13 refuted.)"""
        case = case_of('r12w-c6-l1_two_legs_alike_value_first_junctions')
        true = made(case)
        swapped = made(case, raw=patterns.swap_answer(case, true.template)[0])
        evaluation = swapped.evaluate()
        found = labels.disputes(evaluation, heard(case, true))
        words = evaluation.transcript.words
        self.assertEqual(sorted((dispute['column'], ' '.join(words[at].text for at in dispute['printed']),
                                 ' '.join(words[at].text for at in dispute['heard'])) for dispute in found),
                         [('diameter', '7 millimeters', '8 millimeters'), ('diameter', '8 millimeters', '7 millimeters')])
        after = with_record(swapped, record(found, ['B', 'B']))  # a referee reading the row its name copy names
        self.assertEqual(sorted(item['table_check'] for item in items_of(after)), [checks.DISPUTED] * 2)
        self.assertEqual(after.text, evaluation.text, 'nothing printed changes until he answers')

    def test_boundary_words_are_never_a_disagreement(self):
        """A writer's cell that also prints words the checker gave no cell (an opener, a joining word) agrees; so does
        a checker's cell holding more words than the writer's."""
        case = next(case for case in patterns.configurations() if case['name'].startswith('E-NN'))
        draft = made(case)
        evaluation = draft.evaluate()
        self.assertIn('Right', [word.text for word in evaluation.transcript.words])
        data = json.loads(cs.checker_answer(case, draft.template))
        first = data['tables']['superficial']['rows'][0]['cells'][0]  # the right leg's first name, after 'Right leg,'
        words = evaluation.transcript.words
        at = [word.position for word in words if word.text == 'leg,'][0]
        self.assertEqual(cs.label(at + 1), first['tags'][0])
        widened = dict(first, tags=[cs.label(at - 1), cs.label(at)] + first['tags'],
                       words=' '.join([words[at - 1].text, words[at].text, first['words']]))
        data['tables']['superficial']['rows'][0]['cells'][0] = widened
        self.assertEqual(labels.disputes(evaluation, labels.read_check(json.dumps(data), evaluation.transcript,
                                                                       draft.template)), [])
        # the writer's cell printing a word the checker gave NO cell (the checker's cell narrower): it agrees too
        data = json.loads(cs.checker_answer(case, draft.template))
        first = data['tables']['superficial']['rows'][0]['cells'][0]
        self.assertGreater(len(first['tags']), 1)
        narrowed = dict(first, tags=first['tags'][1:], words=' '.join(first['words'].split()[1:]))
        data['tables']['superficial']['rows'][0]['cells'][0] = narrowed
        read = labels.read_check(json.dumps(data), evaluation.transcript, draft.template)
        self.assertTrue(read.valid, read.problem)
        self.assertEqual(labels.disputes(evaluation, read), [])

    def test_a_value_heard_under_another_column_is_disputed(self):
        case = case_of('R12-WORDS-1')
        draft = made(case)
        evaluation = draft.evaluate()
        data = json.loads(cs.checker_answer(case, draft.template))
        row = data['tables']['superficial']['rows'][1]['cells']
        diameter = next(cell for cell in row if cell['column'] == 'diameter')
        diameter['column'] = 'reflux'
        row[:] = [cell for cell in row if cell is diameter or cell['column'] != 'reflux']
        found = labels.disputes(evaluation, labels.read_check(json.dumps(data), evaluation.transcript, draft.template))
        self.assertEqual(sorted(dispute['column'] for dispute in found), ['diameter', 'reflux'])
        by = {dispute['column']: dispute for dispute in found}
        self.assertEqual(by['diameter']['heard'], [], 'the checker heard no diameter in that row')
        self.assertEqual(by['reflux']['heard'], by['diameter']['printed'], "its reflux there: the diameter's words")

    def test_a_row_the_votes_cannot_settle_matches_no_checker_row(self):
        """Two cells, each heard in another checker row, the name in neither: no row is guessed - each cell is
        disputed with no copy of the checker's."""
        case = case_of('R12-WORDS-1')
        draft = made(case)
        evaluation = draft.evaluate()
        data = json.loads(cs.checker_answer(case, draft.template))
        rows = data['tables']['superficial']['rows']
        rows[1]['cells'] = [cell for cell in rows[1]['cells'] if cell['column'] != 'vein']  # its name heard nowhere
        moved = next(cell for cell in rows[1]['cells'] if cell['column'] == 'reflux')
        rows[1]['cells'].remove(moved)
        rows[2]['cells'] = [cell for cell in rows[2]['cells'] if cell['column'] != 'reflux'] + [moved]
        found = labels.disputes(evaluation, labels.read_check(json.dumps(data), evaluation.transcript, draft.template))
        row_two = [dispute for dispute in found if dispute['item'] == evaluation.original_items['superficial'][1]]
        self.assertEqual(sorted(dispute['column'] for dispute in row_two), ['diameter', 'reflux', 'vein'])
        self.assertEqual({tuple(dispute['heard']) for dispute in row_two}, {()})

    def test_a_cell_that_prints_nothing_is_never_compared(self):
        """Untagged: a source said more than once is NOT PINNED (prints nothing, its N2 item asks) - the checker's
        disagreement could add nothing to that question."""
        case = case_of('R12-WORDS-1')
        draft = made(case, mode='text')
        evaluation = draft.evaluate()
        unpinned = [item['sentence'] for item in evaluation.open if item['kind'] == 'not_found']
        self.assertTrue(unpinned)
        found = labels.disputes(evaluation, heard(case, draft))
        self.assertFalse(set(unpinned) & {dispute['sentence'] for dispute in found})


class TheRefereeTests(Built):
    """The referee's request (labels.build_referee: the disputes only, never which reading is whose, never the writer's
    text) and its strict reader."""

    def setUp(self):
        super().setUp()
        self.case = next(case for case in patterns.configurations() if patterns.swap_answer(case, made(case).template))
        self.draft = made(self.case, raw=patterns.swap_answer(self.case, made(self.case).template)[0])
        self.evaluation = self.draft.evaluate()
        self.found = labels.disputes(self.evaluation, heard(self.case, made(self.case)))
        self.assertEqual(len(self.found), 2)

    def test_the_request_lists_each_disputed_cell_with_both_readings_and_nothing_of_the_note(self):
        request = labels.build_referee(self.draft.template, [row['text'] for row in self.draft.segments],
                                       self.evaluation, self.found)
        params = request.params
        self.assertEqual(set(params), set(note_request.REQUEST_KEYS))
        self.assertEqual(note_request.forbidden_keys_in(params), [])
        self.assertEqual(params['output_config'], {'effort': 'high'})
        content = params['messages'][0]['content']
        self.assertEqual([part['type'] for part in content], ['text', 'document', 'text', 'text'])
        self.assertEqual(content[1]['source']['data'],
                         note_request.labelled_document([row['text'] for row in self.draft.segments]))
        lines = content[2]['text'].split('\n')
        self.assertEqual(lines[0], labels.REFEREE_TITLE)
        self.assertEqual(len(lines), 3)
        for number, (line, dispute) in enumerate(zip(lines[1:], self.found), 1):
            self.assertTrue(line.startswith(f'C{number} | Superficial veins | '), line)
            a = ' '.join(f'[{cs.label(at)}]{self.evaluation.transcript.words[at].text}' for at in dispute['printed'])
            b = ' '.join(f'[{cs.label(at)}]{self.evaluation.transcript.words[at].text}' for at in dispute['heard'])
            self.assertTrue(line.endswith(f' | A: {a} | B: {b}'), line)
        self.assertEqual(content[3]['text'], labels.REFEREE_INSTRUCTION)
        for never in ('writer', 'checker', 'note prints', 'second reading') + CANARIES:
            with self.subTest(never=never):
                self.assertNotIn(never, content[2]['text'])
        raw = labelled_raw(self.case, self.draft.template)
        sent = json.dumps(labels.build_referee(self.draft.template, [row['text'] for row in self.draft.segments],
                                               made(self.case, raw=raw).evaluate(), self.found).params)
        self.assertNotIn('ZZWRITERTEXTZZ', sent, "the writer's text never reaches the referee")

    def test_a_note_with_no_dispute_has_no_referee(self):
        with self.assertRaises(note_request.RequestRefused):
            labels.build_referee(self.draft.template, [row['text'] for row in self.draft.segments],
                                 self.evaluation, [])

    def test_the_reader_takes_exactly_each_cell_once_its_labels_echoing_the_reading_it_chose(self):
        self.assertEqual(labels.read_referee(cs.referee_answer(self.found, ['A', 'B']), self.found),
                         (labels.WRITER_COPY, labels.CHECKER_COPY))
        self.assertEqual(labels.read_referee(cs.referee_answer(self.found, ['unsure', 'unsure']), self.found),
                         (labels.UNSURE_COPY, labels.UNSURE_COPY))
        good = json.loads(cs.referee_answer(self.found, ['A', 'B']))
        bad = {
            'a cell missing': {'cells': good['cells'][:1]},
            'a cell twice': {'cells': good['cells'] + good['cells'][:1]},
            'an id not asked': {'cells': good['cells'] + [dict(good['cells'][0], id='C9')]},
            'a copy neither A, B nor unsure': {'cells': [dict(good['cells'][0], copy='C'), good['cells'][1]]},
            'labels not the chosen reading': {'cells': [dict(good['cells'][0], tags=list(reversed(good['cells'][0]['tags']))),
                                                        good['cells'][1]]},
            'labels of the other reading': {'cells': [dict(good['cells'][0], copy='B'), good['cells'][1]]},
            'unsure with labels': {'cells': [dict(good['cells'][0], copy='unsure'), good['cells'][1]]},
            'a key more': {'cells': good['cells'], 'why': ''},
            'not JSON': 'A and B',
        }
        for name, data in bad.items():
            with self.subTest(name=name):
                self.assertIsNone(labels.read_referee(data if isinstance(data, str) else json.dumps(data), self.found))


class TheAnswerAppliedTests(Built):
    """dictation.note.checks applies the record exactly (see its TABLE_CHECK)."""

    def setUp(self):
        super().setUp()
        self.case = next(case for case in patterns.configurations() if patterns.swap_answer(case, made(case).template))
        self.true_draft = made(self.case)
        self.swapped = patterns.swap_answer(self.case, self.true_draft.template)[0]
        self.draft = made(self.case, raw=self.swapped)
        self.found = labels.disputes(self.draft.evaluate(), heard(self.case, self.true_draft))

    def body(self, evaluation):
        return evaluation.text

    def test_the_writers_copy_changes_nothing(self):
        after = with_record(self.draft, record(self.found, ['A', 'A']))
        before = self.draft.evaluate()
        self.assertEqual(after.text, before.text)
        self.assertEqual(after.printed_map(), before.printed_map())
        self.assertEqual(items_of(after), [])
        self.assertEqual(after.silent_checks, 1, 'a record that changes nothing the page draws')

    def test_the_checkers_copy_of_the_same_words_pins_the_cell_only_the_marks_move(self):
        before = self.draft.evaluate()
        after = with_record(self.draft, record(self.found, ['B', 'B']))
        self.assertEqual(after.text, before.text, 'nothing printed changes')
        self.assertEqual(items_of(after), [])
        self.assertEqual(set(after.repinned), {dispute['sentence'] for dispute in self.found})
        scored = patterns.score(self.case, after)
        self.assertEqual(set(scored.values()) - {'OWN', 'NO_TRUTH'}, set(), scored)
        self.assertNotEqual(after.printed_map(), before.printed_map(), 'the marks moved')
        self.assertEqual(after.silent_checks, 0)

    def test_a_record_after_an_act_of_his_reads_fail_closed_every_printed_row_his_to_check(self):
        """Lane B's B6l (the lead's D893 P2, R13-IDEN-1): his acts wait for the check (dictation.views_note), so a record
        an act of his precedes is an older or hand-written log - read FAIL-CLOSED: no pin applied, every printed row of
        the writer's a must-act 'not double-checked' item, never a silent skip (B6k dropped the referee's answer here)."""
        field = ('edit', 1, {'op': 'field', 'field': 'patient', 'value': 'Walker Typed', 'claim': checks.TABLE_CLAIM})
        after = self.draft.evaluate([field, ('edit', 2, record(self.found, ['B', 'B']))])
        self.assertFalse(after.table_check_first)
        self.assertEqual(after.repinned, {})
        rows = [row['id'] for row in after.table_rows]
        self.assertEqual(sorted((item['row'], item['table_check']) for item in items_of(after)),
                         sorted((row, checks.TABLE_NOT_CHECKED) for row in rows), 'every printed row his to check')
        self.assertEqual(after.silent_checks, 0)
        later = self.draft.evaluate([('edit', 1, record(self.found, ['B', 'B'])), ('edit', 2, field[2])])
        self.assertTrue(later.table_check_first)
        self.assertEqual(set(later.repinned), {dispute['sentence'] for dispute in self.found})

    def test_other_words_unsure_or_no_answer_open_a_row_item_showing_both(self):
        case = case_of('R12-WORDS-1')
        draft = made(case)
        for spot, (key, number, column, positions) in enumerate(cs.checker_cells(case)):
            read = heard(case, draft, cs.checker_answer(case, draft.template, ('drop', spot)))
            found = labels.disputes(draft.evaluate(), read)
            for copies in (['B'], ['unsure'], None):
                with self.subTest(spot=spot, copies=copies):
                    after = with_record(draft, record(found, copies))
                    items = items_of(after)
                    self.assertEqual(len(items), 1)
                    item = items[0]
                    self.assertEqual((item['kind'], item['table_check'], item['check']), ('row', checks.DISPUTED, 1))
                    shown = next(each for each in after.review()['items'] if each['id'] == item['id'])
                    self.assertTrue(shown['label'].startswith(f'Superficial veins, row {number + 1}: a second reading'),
                                    shown['label'])
                    words = ' '.join(after.transcript.words[at].text for at in positions)
                    title = dict(after.template.section['superficial']['columns'])[column]
                    self.assertIn(f"{title}: this row prints '{checks.print_cell(words.split())}'; the second reading "
                                  f"did not hear that as this row's {title}.", shown['detail'])
                    self.assertEqual([choice['choice'] for choice in shown['choices']], ['keep_row', 'delete_item'])
                    self.assertFalse(after.can_sign())

    def test_his_keep_the_row_or_his_edit_of_the_cell_or_delete_the_row_answers_it(self):
        case = case_of('R12-WORDS-1')
        draft = made(case)
        read = heard(case, draft, cs.checker_answer(case, draft.template, ('drop', 4)))
        found = labels.disputes(draft.evaluate(), read)
        op = record(found, ['unsure'])
        opened = with_record(draft, op)
        shown = next(each for each in opened.review()['items'] if each.get('kind') == 'row')
        acts = [('edit', 1, op)]
        for choice in shown['choices']:
            with self.subTest(choice=choice['choice']):
                pressed = draft.press(acts, choice['op'], opened)
                self.assertEqual(items_of(draft.evaluate(pressed)), [])
        edited = draft.press(acts, {'op': 'edit', 'sentence': found[0]['sentence'], 'text': 'Typed.'}, opened)
        self.assertEqual(items_of(draft.evaluate(edited)), [])

    def test_a_check_not_made_leaves_every_row_of_the_writers_to_check(self):
        case = case_of('R12-WORDS-1')
        draft = made(case)
        after = with_record(draft, record([], state=labels.NOT_CHECKED))
        items = items_of(after)
        self.assertEqual([item['row'] for item in items], draft.evaluate().original_items['superficial'])
        shown = {each['id']: each for each in after.review()['items']}
        for item in items:
            self.assertTrue(shown[item['id']]['label'].endswith(
                'a second reading of your dictation could not check this row - check it against your dictation '
                'yourself'))
        acts = [('edit', 1, record([], state=labels.NOT_CHECKED))]
        # a row he types himself (Add a row) is his, not the writer's: no item asks him to check it
        typed = draft.press(acts, {'op': 'add_row', 'section': 'superficial', 'cells': [
            {'column': 'vein', 'text': 'typed vein'}, {'column': 'diameter', 'text': 'typed size'}]}, draft.evaluate(acts))
        added = draft.evaluate(typed)
        mine = [item.id for item in added.sections['superficial'] if item.row and item.origin == 'typed']
        self.assertEqual(len(mine), 1)
        self.assertEqual([item['row'] for item in items_of(added)], draft.evaluate().original_items['superficial'])
        for item in items:
            choice = shown[item['id']]['choices'][0]
            acts = draft.press(acts, choice['op'], draft.evaluate(acts))
        self.assertEqual(items_of(draft.evaluate(acts)), [])

    def test_a_check_whose_job_ended_with_no_record_is_a_check_not_made_and_one_still_out_holds_sign(self):
        case = case_of('R12-WORDS-1')
        draft = made(case)
        args = dict(typed=dict(aw.TYPED), name_to_print=aw.NAME, username=aw.USERNAME,
                    other_templates=dict(draft.others), practice_name=aw.PRACTICE)
        ended = checks.evaluate(draft.template, draft.stored, draft.segments, table_check='ended', **args)
        self.assertEqual(len(items_of(ended)), 4)
        self.assertEqual({item['check'] for item in items_of(ended)}, {0})
        out = checks.evaluate(draft.template, draft.stored, draft.segments, table_check='checking', **args)
        self.assertTrue(out.table_checking)
        self.assertEqual([item['kind'] for item in items_of(out)], [checks.TABLE_CHECKING])
        self.assertEqual(next(each for each in out.review()['items'] if each['kind'] == checks.TABLE_CHECKING)['label'],
                         checks.OTHER_MARKS[checks.TABLE_CHECKING])
        self.assertFalse(out.can_sign())
        none = checks.evaluate(draft.template, draft.stored, draft.segments, **args)
        self.assertEqual(items_of(none), [], 'no check of this draft: written before B6k')
        self.assertFalse(none.table_checking)

    def test_a_dispute_of_other_words_prints_what_it_printed_until_he_answers(self):
        case = case_of('R12-WORDS-1')
        draft = made(case)
        read = heard(case, draft, cs.checker_answer(case, draft.template, ('drop', 4)))
        found = labels.disputes(draft.evaluate(), read)
        for copies in (['B'], ['unsure'], None):
            with self.subTest(copies=copies):
                after = with_record(draft, record(found, copies))
                self.assertEqual(after.text, draft.evaluate().text, 'never applied silently')
                self.assertEqual(after.repinned, {})

    def test_a_malformed_record_is_passed_over_and_the_check_reads_as_ended_with_none(self):
        case = case_of('R12-WORDS-1')
        draft = made(case)
        args = dict(typed=dict(aw.TYPED), name_to_print=aw.NAME, username=aw.USERNAME,
                    other_templates=dict(draft.others), practice_name=aw.PRACTICE)
        good = record([], state=labels.CHECKED)
        for name, op in (('no state', dict(good, state='done')), ('disputes not a list', dict(good, disputes={})),
                         ('a position past the dictation', dict(good, disputes=[{
                             'sentence': 's1', 'table': 'superficial', 'item': 'i1', 'column': 'vein',
                             'printed': [999], 'heard': [], 'answer': 'unsure'}])),
                         ('an answer of no kind', dict(good, disputes=[{
                             'sentence': 's1', 'table': 'superficial', 'item': 'i1', 'column': 'vein',
                             'printed': [1], 'heard': [], 'answer': 'maybe'}]))):
            with self.subTest(name=name):
                after = checks.evaluate(draft.template, draft.stored, draft.segments, acts=[('edit', 1, op)],
                                        table_check='ended', **args)
                self.assertIsNone(after.table_check)
                self.assertEqual({item['table_check'] for item in items_of(after)}, {checks.TABLE_NOT_CHECKED})

    def test_a_note_without_a_table_reads_no_check(self):
        case = case_of('nfn_two')
        draft = made(case, mode='text')
        op = {'op': labels.TABLE_CHECK, 'state': labels.NOT_CHECKED, 'kind': 'failed', 'disputes': []}
        self.assertEqual(with_record(draft, op).text, draft.evaluate().text)
        self.assertEqual(items_of(with_record(draft, op)), [])
