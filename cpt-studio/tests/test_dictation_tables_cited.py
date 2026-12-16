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

    # lane B's B6j step 5 (the lead's D885 (2)): R11-WORDS-1 left this list - its used entry printing in two rows was
    # B6i's coded claim's (the stutter's copy the rows' own stretches chose); with no tags its repeated value is NOT
    # PINNED and nothing it sets aside is used, so no Leave it out is there to unname
    CASES = ('one_aside_two_rows', 'nfn_two', 'R12-VIEW-1-two-places-stutter')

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

# --- (2) the labelled request, schema and reader (D885 (1); commit 2) --------------------------------------------------

def draft_of(case, mode='text', seeded=None, raw=None):
    """The case's draft - an answer the reader refuses is this test's failure, never an error of the test."""
    try:
        return aw.Draft(case, mode=mode, seeded=seeded, raw=raw)
    except schema.AnswerUnreadable as refused:
        raise AssertionError(f"{case['name']}: the {mode} answer was refused ({refused.reason})") from None


def built(texts, ref=rc.VEIN, specialty=None):
    library._loaded.clear()
    template = library.load(*ref)
    others = library.other_templates(template, [specialty or rc.SPECIALTY.get(tuple(ref), 'general')])
    answer_schema = schema.answer_schema(template, tuple(other.id for other in others))
    return note_request.build(template, others, list(texts), answer_schema)


def labelled_words(document):
    """[(label, word)] of a labelled document, across its lines in order (each word '[label]word')."""
    out = []
    for line in document.split('\n'):
        tag, _bar, words = line.partition(' | ')
        for token in words.split(' '):
            found = re.fullmatch(r'\[([a-z]+)\](.+)', token)
            assert found, (tag, token)
            out.append((found.group(1), found.group(2)))
    return out


class TheLabelledRequestTests(SimpleTestCase):
    """A table template's transcript document carries one letter label per word, label k the word at checks.Transcript
    position k across the WHOLE dictation; every other note's document is today's, byte for byte."""

    def assertLabelsArePositions(self, texts):
        request = built(texts)
        document = request.params['messages'][0]['content'][1]['source']['data']
        pairs = labelled_words(document)
        read = checks.Transcript([(f'S{n}', text) for n, text in enumerate(texts, start=1)])
        self.assertEqual([word for _label, word in pairs], [word.text for word in read.words])
        self.assertEqual([label for label, _word in pairs], [patterns.label(k) for k in range(len(read.words))])
        self.assertEqual(document.split('\n'), [f'S{n} | ' + ' '.join(
            f'[{patterns.label(word.position)}]{word.text}' for word in read.segment_words[n - 1])
            for n in range(1, len(texts) + 1)])
        self.assertEqual(request.text_sha256, __import__('hashlib').sha256(document.encode('utf-8')).hexdigest())
        return pairs

    def test_label_k_is_transcript_position_k_on_gv09_realistics_one_135_word_segment(self):
        pairs = self.assertLabelsArePositions([GV09_REALISTIC])
        self.assertEqual(len(pairs), 135)
        self.assertEqual((pairs[0], pairs[-1]), (('aa', 'right'), ('fe', 'confirmed')))

    def test_single_letter_words_keep_their_own_label(self):
        pairs = self.assertLabelsArePositions([rc.STUDY, 'Segment C a 5 millimeters, a no reflux.', 'C a.'])
        self.assertEqual(pairs[8:10], [('ai', 'Segment'), ('aj', 'C')])
        self.assertEqual(pairs[-2:], [('aq', 'C'), ('ar', 'a.')])

    def test_a_700_word_dictation_takes_three_letters_from_word_676_and_never_a_digit(self):
        texts = [' '.join(f'word{"" if n % 2 else "s"}' for n in range(350)) for _ in range(2)]
        pairs = self.assertLabelsArePositions(texts)
        self.assertEqual([label for label, _ in pairs[674:678]], ['zy', 'zz', 'aaa', 'aab'])
        self.assertFalse(any(char.isdigit() for label, _ in pairs for char in label))

    def test_no_label_on_a_document_of_a_note_without_a_table(self):
        texts = ['Colonoscopy to the cecum.', 'A 6 millimeter polyp removed.']
        request = built(texts, rc.COLONOSCOPY, 'gastroenterology')
        document = request.params['messages'][0]['content'][1]['source']['data']
        self.assertEqual(document, note_request.transcript_document(texts))
        self.assertEqual(document, 'S1 | Colonoscopy to the cecum.\nS2 | A 6 millimeter polyp removed.')
        self.assertNotIn('[', document)

    def test_the_shared_transcript_document_is_todays_for_every_caller(self):
        # the pick read (pick.py) and the line check (linecheck.py) call it: never labelled
        self.assertEqual(note_request.transcript_document([rc.STUDY, 'Mid thigh 5 millimeters.']),
                         f'S1 | {rc.STUDY}\nS2 | Mid thigh 5 millimeters.')


class TheLabelledAnswerTests(SimpleTestCase):
    """A table template's answer schema asks `tags` of every source and set-aside entry, the citation first in both
    orders a writer writes keys in; the reader stores a labelled table answer as note-answer@3 with its tags as written,
    refuses an untagged one, and reads every other answer as it always did."""
    maxDiff = None

    def setUp(self):
        library._loaded.clear()
        self.template = library.load(*rc.VEIN)
        self.others = [other.id for other in library.other_templates(self.template, ['vascular-surgery-vein'])]

    def test_tags_and_the_citation_first_orders_in_the_table_schema_only(self):
        built_ = schema.answer_schema(self.template, self.others)
        source = built_['$defs']['source']
        self.assertEqual((source['required'], list(source['properties'])), (['segment', 'tags', 'words'],) * 2)
        self.assertEqual(source['properties']['tags'], {'type': 'array', 'items': {'type': 'string'}})
        aside = built_['properties']['set_aside']['items']
        self.assertEqual(aside['required'], ['segment', 'tags', 'words', 'why', 'kept_as'])
        self.assertEqual(aside['properties']['tags'], {'type': 'array', 'items': {'type': 'string'}})
        sentence = built_['properties']['sections']['items']['properties']['items']['items']['properties']['sentences'][
            'items']
        self.assertEqual(sentence['required'], ['sources', 'text'])
        for key in built_['properties']['tables']['properties']:
            cell = built_['properties']['tables']['properties'][key]['properties']['rows']['items']['properties'][
                'cells']['items']
            # the citation first; release 4.5 (the lead's D958): the cell's `value` after it, in both orders
            self.assertEqual(cell['required'], ['column', 'sources', 'text', 'value'])
        self.assertEqual(note_request.forbidden_keys_in(built_), [])
        plain = schema.answer_schema(library.load(*rc.COLONOSCOPY), [])
        self.assertEqual(plain['$defs']['source']['required'], ['segment', 'words'])
        self.assertNotIn('tags', json.dumps(plain))

    def raw(self, case_name='R12-WORDS-1', mode='labelled'):
        return patterns.raw_answer(rc.CASES[case_name], self.template, mode)

    def test_an_untagged_table_answer_is_refused_by_its_fixed_reasons(self):
        for name, change, reason in (
                ('a cell source', lambda raw: raw['tables']['superficial']['rows'][0]['cells'][0]['sources'][0].pop('tags'),
                 'sources'),
                ('a sentence source', lambda raw: raw['sections'][0]['items'][0]['sentences'][0]['sources'][0].pop('tags'),
                 'sources'),
                ('a set-aside entry', lambda raw: raw['set_aside'][0].pop('tags'), 'set_aside'),
                ('tags that are no list', lambda raw: raw['set_aside'][0].update(tags='aa'), 'set_aside'),
                ('a tag that is no string', lambda raw: raw['tables']['superficial']['rows'][0]['cells'][0]['sources'][0]
                 .update(tags=[1]), 'sources')):
            raw = patterns.raw_answer(rc.CASES['R11-WORDS-2'], self.template, 'labelled')
            change(raw)
            with self.subTest(name), self.assertRaises(schema.AnswerUnreadable) as caught:
                schema.read_answer(json.dumps(raw))
            self.assertEqual(caught.exception.reason, reason)
        with self.assertRaises(schema.AnswerUnreadable) as caught:
            schema.read_answer(json.dumps(patterns.raw_answer(rc.CASES['R12-WORDS-1'], self.template, 'text')))
        self.assertEqual(caught.exception.reason, 'sources')

    def read(self, raw, **kwargs):
        try:
            return schema.read_answer(json.dumps(raw), **kwargs)
        except schema.AnswerUnreadable as refused:
            self.fail(f'the labelled answer was refused ({refused.reason})')

    def test_a_labelled_table_answer_is_stored_as_note_answer_3_with_its_tags_as_written(self):
        raw = patterns.raw_answer(rc.CASES['R11-WORDS-2'], self.template, 'labelled')
        stored = self.read(raw)
        self.assertEqual(stored['schema'], 'note-answer@3')
        held = self.read(raw, template=self.template, other_template_ids=self.others)
        self.assertEqual(held['sections'], stored['sections'])
        cells = [sentence for section in stored['sections'] for item in section['items'] if item['row']
                 for sentence in item['sentences']]
        self.assertEqual([source['tags'] for source in cells[2]['sources']], [['be', 'bf', 'bg']])  # 'reflux two seconds' 3rd: 30-32
        self.assertEqual([sorted(entry) for entry in stored['set_aside']],
                         [['id', 'kept_as', 'segment', 'tags', 'why', 'words']] * 2)
        self.assertTrue(hasattr(schema, 'table_answer'), 'one helper reads the version')
        self.assertTrue(schema.table_answer(stored))
        self.assertTrue(schema.table_answer(dict(stored, schema='note-answer@2')))
        self.assertFalse(schema.table_answer(dict(stored, schema='note-answer@1')))

    def test_a_note_without_a_table_is_read_and_stored_as_ever_and_a_tag_there_is_refused(self):
        procedure = library.load(*rc.PROCEDURE)
        case = rc.CASES['R12-VIEW-1']
        raw = patterns.raw_answer(case, procedure, 'text')
        self.assertEqual(schema.read_answer(json.dumps(raw))['schema'], 'note-answer@1')
        tagged = patterns.raw_answer(case, procedure, 'labelled')
        with self.assertRaises(schema.AnswerUnreadable):
            schema.read_answer(json.dumps(tagged))
        # B6j step 7 (mutant m6 survived the lines above: the set-aside entry's own keys refused it) - tags on a
        # sentence's source alone
        raw['sections'][0]['items'][0]['sentences'][0]['sources'][0]['tags'] = []
        with self.assertRaises(schema.AnswerUnreadable) as caught:
            schema.read_answer(json.dumps(raw))
        self.assertEqual(caught.exception.reason, 'sources')

    def test_the_review_reads_a_note_answer_3_into_its_rows(self):
        draft = draft_of(rc.CASES['R12-WORDS-1'], mode='labelled')
        evaluation = draft.evaluate()
        self.assertTrue(evaluation.readable, evaluation.reason)
        self.assertEqual(len([item for item in evaluation.sections['superficial'] if item.row]), 4)

    def test_the_stored_answers_version_decides_whether_tags_are_read(self):
        draft = draft_of(rc.CASES['R11-WORDS-2'], mode='labelled')
        template = checks.TemplateView(draft.template)
        stored = json.loads(json.dumps(draft.stored))
        self.assertIs(checks._stored_answer(stored, template), stored)
        untagged = json.loads(json.dumps(stored))
        untagged['set_aside'][0].pop('tags')
        for version, answer in (('note-answer@3 untagged', untagged), ('note-answer@2 tagged', dict(stored, schema='note-answer@2'))):
            with self.subTest(version), self.assertRaises(checks.Unreadable):
                checks._stored_answer(answer, template)

    def test_one_helper_reads_the_version_no_comparison_is_left_in_product_code(self):
        from pathlib import Path
        from django.conf import settings
        root = Path(settings.BASE_DIR) / 'dictation'
        found = []
        for path in sorted(root.rglob('*.py')):
            for number, line in enumerate(path.read_text(encoding='utf-8').split('\n'), start=1):
                code = line.split('#')[0]
                if "'note-answer@2'" in code or 'STORED_SCHEMA_TABLES' in code:
                    found.append(f'{path.relative_to(root)}:{number}')
        self.assertEqual([spot for spot in found if not spot.startswith('note/schema.py:')], [])
        self.assertEqual(len(found), 2, found)  # its definition, and the helper's one read of it (table_answer)


# --- (5) NO TAG: the coded copy rules deleted (D885 (2); commit 5) -----------------------------------------------------

def place_of(evaluation, sentence_id):
    """Where the page names a sentence or a cell - this module's own reading of the review, never checks' naming: a cell
    '<table title>, row N, <column title>' (N its row's place among its table's drawn row lines; its table and column
    titles alone when its row prints nothing - since lane B's B6l, the lead's D893 P5 (R13-VIEW-3), '<table title>,
    unprinted row M, <column title>', M its row's place among its table's rows that print nothing, in the note's order),
    any other sentence '<section title>, item K' (K the number the note prints) or its section's title alone."""
    review = evaluation.review()
    rows, numbers = {}, {}
    for line in review['lines']:
        if line['kind'] == 'row':
            rows.setdefault(line['section'], []).append(line['item'])
    for section in evaluation.composition['sections']:
        for block in section['blocks']:
            if block['item'] and block['number']:
                numbers[block['item']] = block['number']
    for key in evaluation.template.section_keys:
        section = evaluation.template.section[key]
        for item in evaluation.sections[key]:
            for sentence in item.sentences:
                if sentence.id != sentence_id:
                    continue
                if item.row:
                    column = dict(section['columns'])[sentence.column]
                    if item.id in rows.get(key, []):
                        return f"{section['title']}, row {rows[key].index(item.id) + 1}, {column}"
                    unprinted = [each.id for each in evaluation.sections[key]
                                 if each.row and each.id not in rows.get(key, [])]
                    return f"{section['title']}, unprinted row {unprinted.index(item.id) + 1}, {column}"
                return f"{section['title']}, item {numbers[item.id]}" if item.id in numbers else section['title']
    raise AssertionError(f'no sentence {sentence_id}')


def not_pinned_words():
    return checks.SENTENCE_MARKS.get('not_pinned')


def repeated(evaluation, source) -> bool:
    """Whether ``source``'s words are said more than once in the segment it names (this module's own count - since lane
    B's B6l, the lead's D893 P1, by their SURFACE: rc.surface_copies)."""
    words = source.get('words') if isinstance(source.get('words'), str) else ''
    return len(rc.surface_copies(evaluation.transcript, source.get('segment', ''), words)) > 1


def judge_not_pinned(test, evaluation, where=''):
    """Every N2 item of ``evaluation`` says NOT PINNED exactly when every source of its sentence that prints nothing is
    said more than once in the segment it names - and then names that sentence's place first; [the items so said]."""
    words = not_pinned_words()
    test.assertIsNotNone(words, "checks.SENTENCE_MARKS['not_pinned'] is missing")
    said = []
    for item in evaluation.review()['items']:
        if item['kind'] != 'not_found':
            continue
        found = evaluation.find_sentence(item['sentence'])
        test.assertIsNotNone(found, (where, item['id']))
        sentence = found[2]
        unlocated = [raw for raw, run in zip(sentence.raw_sources, sentence.sources) if run is None]
        test.assertTrue(unlocated, (where, item['id'], 'an N2 item on a sentence printing every source'))
        if all(repeated(evaluation, raw) for raw in unlocated):
            test.assertEqual(item['label'], words.format(place=place_of(evaluation, sentence.id)), (where, item['id']))
            said.append(item)
        else:
            test.assertEqual(item['label'], checks.SENTENCE_MARKS['not_found'], (where, item['id']))
    return said


# the N2 items saying NOT PINNED over every fixed case and every enumerated configuration, untagged (measured at step 5:
# 3,128 N2 items, 3,127 of them NOT PINNED - 281 in the fixed cases, 2,846 generated - and the one other R8-VIEW-1's
# name said nowhere; scratch/b6j/part2/probe/count-not-pinned-dev5.log)
MEASURED_NOT_PINNED_ITEMS = 3127


class TheNoTagStateTests(SimpleTestCase):
    """D885 (2), the coded copy rules deleted: while a table note's rows are checked by eye, a source said ONCE in the
    segment it names prints that copy; one said MORE THAN ONCE there is NOT PINNED - it prints nothing, its N2 item says
    so with its place first (Keep as your own, Type it as it should read, Delete it; Sign held) - and a set-aside entry
    said more than once claims nothing, its words listed where they were said. Read on every fixed case's UNTAGGED answer
    (frozen as B6i's reader stored it: note-answer@2) and on every enumerated configuration."""
    maxDiff = None

    def test_the_not_pinned_words_name_their_place_first_and_say_nothing_false(self):
        words = not_pinned_words()
        self.assertIsNotNone(words, "checks.SENTENCE_MARKS['not_pinned'] is missing")
        self.assertEqual(words, '{place}: said more than once in your dictation - which time belongs here is yours to '
                                'say')
        self.assertNotIn('not_placed', checks.SENTENCE_MARKS)
        self.assertFalse([text for text in checks.SENTENCE_MARKS.values() if 'never where' in text])
        self.assertEqual(checks.TABLE_CLAIM, 'by-eye/pinned/7')

    def test_every_fixed_case_untagged_prints_only_a_copy_said_once_and_asks_every_other(self):
        tally = {}
        for name, case in rc.table_cases().items():
            with self.subTest(case=name):
                evaluation = draft_of(case).evaluate()
                self.assertTrue(evaluation.readable, evaluation.reason)
                scored = patterns.score(case, evaluation)
                for (key, number, column, index), outcome in scored.items():
                    tally[outcome] = tally.get(outcome, 0) + 1
                for key, number, column, index, source in rc.cells_of(case):
                    outcome = scored[(key, number, column, index)]
                    if not source[2]:
                        continue  # a writer's error: no true copy (judged below)
                    found = rc.surface_copies(evaluation.transcript, source[0], source[1])  # B6l (D893 P1)
                    self.assertEqual(outcome, 'OWN' if len(found) == 1 else 'NOT_PINNED', (key, number, column, source[1]))
                printed = {position for sentence in evaluation.dictated() for position in sentence.positions}
                for sentence in evaluation.dictated():  # every sentence and cell: a copy said once, or nothing
                    for raw, run in zip(sentence.raw_sources, sentence.sources):
                        found = rc.surface_copies(evaluation.transcript, raw['segment'], raw['words'])
                        self.assertEqual(run, found[0] if len(found) == 1 else None, (sentence.id, raw))
                ids = [entry['id'] for entry in evaluation.answer['set_aside']]
                for entry, writer_id in zip(case['set_aside'], ids):  # said more than once: it claims nothing
                    found = rc.surface_copies(evaluation.transcript, entry[0], entry[1])
                    if len(found) < 2:
                        continue
                    self.assertFalse([each.id for each in evaluation.entries if each.writer_id == writer_id], entry[1])
                    for position in {p for run in found for p in run} - printed:  # listed where said, as no entry's
                        owners = {each.writer_id or each.kind for each in evaluation.entries if position in each.positions}
                        self.assertTrue(owners and writer_id not in owners, (entry[1], position, owners))
                judge_not_pinned(self, evaluation, name)
        self.assertNotIn('OTHER', tally)
        self.assertNotIn('OTHER_SILENT', tally)
        self.assertNotIn('EMPTY_SILENT', tally)
        self.assertEqual(sorted(tally), ['NOT_PINNED', 'NO_TRUTH', 'OWN'])

    def test_a_writers_error_cell_prints_nothing_silently(self):
        """The cells with no true copy (WRITER_ERRORS): each prints nothing and is asked, or prints the only copy of
        its words, which another place's item then names (used twice, used and set aside) - never silently."""
        for name, spots in WRITER_ERRORS.items():
            case = rc.CASES[name]
            evaluation = draft_of(case).evaluate()
            items = evaluation.open
            n2 = {item['sentence'] for item in items if item['kind'] == 'not_found'}
            twice = {p for item in items if item['kind'] == 'used_twice' for p in range(item['start'], item['end'])}
            used = {p for entry in evaluation.entries if entry.used for p in entry.used}
            cells = patterns.evaluation_cells(evaluation)
            for spot in spots:
                with self.subTest(case=name, cell=spot):
                    sentence = cells[spot]
                    self.assertTrue(sentence.id in n2 or (sentence.positions and sentence.positions <= (twice | used)),
                                    (sentence.id, sorted(sentence.positions)))

    def test_every_not_pinned_item_is_true_of_every_input_that_makes_it(self):
        """The inputs that make the NOT PINNED words, enumerated: every fixed case (table and not) and every configuration
        of the enumerating generator, untagged - each N2 item says NOT PINNED exactly when its sentence's every
        unlocated source is said more than once in its segment, its place first; a note without a table never does."""
        said = 0
        for name, case in list(rc.CASES.items()) + [(spec['name'], spec) for spec in patterns.configurations()]:
            with self.subTest(case=name):
                evaluation = draft_of(case).evaluate()
                self.assertTrue(evaluation.readable, evaluation.reason)
                made = judge_not_pinned(self, evaluation, name)
                if case['tables'] is None:
                    self.assertEqual(made, [], 'a note without a table')
                said += len(made)
        self.assertEqual(said, MEASURED_NOT_PINNED_ITEMS)

    def test_r12_words_1_untagged_asks_rows_2_to_4_by_their_place_and_prints_none_on_another_rows_copy(self):
        # R12-WORDS-1's rows share 'no reflux'; its diameter variant's share '6 millimeters' too
        for name, columns in (('R12-WORDS-1', ('reflux',)), ('R12-WORDS-1-diameter', ('diameter', 'reflux'))):
            case = rc.CASES[name]
            evaluation = draft_of(case).evaluate()
            scored = patterns.score(case, evaluation)
            with self.subTest(case=name):
                for column in columns:
                    self.assertEqual([scored[('superficial', row, column, 0)] for row in (2, 3, 4)], ['NOT_PINNED'] * 3)
                self.assertNotIn('OTHER', scored.values())
                labels = [item['label'] for item in evaluation.review()['items'] if item['kind'] == 'not_found']
                self.assertEqual(labels, [not_pinned_words().format(place=f'Superficial veins, row {row}, '
                                                                            f'{column.title()}')
                                          for row in (2, 3, 4) for column in columns])
                # B6j step 7 (mutant m17b survived: the expectation above reads the product's own words) - the place
                # first, written here
                self.assertEqual([label.split(': said more than once', 1)[0] for label in labels],
                                 [f'Superficial veins, row {row}, {column.title()}' for row in (2, 3, 4)
                                  for column in columns])
                self.assertFalse(any(evaluation.find_sentence(item['sentence'])[2].positions
                                     for item in evaluation.open if item['kind'] == 'not_found'))
                self.assertFalse(evaluation.can_sign())

    def test_r12_words_2_and_r12_view_3_say_nothing_false(self):
        for name in ('R12-WORDS-2', 'R12-VIEW-3a', 'R12-VIEW-3b', 'R12-VIEW-3b-aside', 'R12-VIEW-3c',
                     'R12-respectively', 'R12-stutter-second-row'):
            case = rc.CASES[name]
            evaluation = draft_of(case).evaluate()
            with self.subTest(case=name):
                said = judge_not_pinned(self, evaluation, name)
                labels = [item['label'] for item in evaluation.review()['items']]
                self.assertFalse([label for label in labels if 'never where' in label])
                self.assertEqual(len(said), len({item['label'] for item in said}), 'two items read alike')
                self.assertNotIn('OTHER', patterns.score(case, evaluation).values())

    def test_an_act_made_under_b6is_claim_reads_replay_and_one_under_this_claim_is_read(self):
        case = rc.CASES['R12-WORDS-1']
        draft = draft_of(case)
        first = patterns.evaluation_cells(draft.evaluate())[('superficial', 1, 'vein')]
        for claim, readable in (('by-eye/set-asides-first-own-stretch/6', False),
                                ('by-eye/set-asides-first-one-saying-one-order/5', False), (checks.TABLE_CLAIM, True)):
            with self.subTest(claim=claim):
                evaluation = draft.evaluate([['edit', 1, {'op': 'delete', 'sentence': first.id, 'claim': claim}]])
                self.assertEqual((evaluation.readable, evaluation.reason), (readable, '' if readable else 'replay'))

    def test_the_view_tags_a_row_on_the_copies_its_cells_print_and_nothing_else(self):
        for name, case in rc.table_cases().items():
            with self.subTest(case=name):
                review = draft_of(case).evaluate().review()
                cells = [sentence for section in review['sections'] for item in section['items']
                         for sentence in item['sentences'] if 'same_words' in sentence]
                self.assertTrue(cells)
                self.assertEqual([sentence['same_words'] for sentence in cells], [[]] * len(cells))

    def test_the_checks_module_says_no_code_chooses_among_copies(self):
        """In place of test_dictation_tables_one_order's docs pin (B6g's 'one saying is said as it ships'): the module
        says what ships since D885 (2), and none of the deleted rules."""
        docs = ' '.join(checks.__doc__.split())
        self.assertIn('NO CODE CHOOSES AMONG COPIES', docs)
        self.assertIn('is NOT PINNED: it claims nothing', docs)
        self.assertIn("A table note's claim, as it ships, chooses among no copies", docs)
        for gone in ("WHICH COPY A TABLE CELL PRINTS is its row's OWN STRETCH's", 'NO GUESS: its words stay on the list',
                     "is the writer's set-aside entries first, then the copy by surface"):
            self.assertNotIn(gone, docs)


# --- (6) TAGS: the writer's tags pin (D885 (1); commit 6) ----------------------------------------------------------------

# measured at step 6 (scratch/b6j/part2/probe): the seeded-wrong answers built over the table cases, by kind, and the
# cases whose two rows cite identical words in one column (the named residual's swap)
MEASURED_SEEDED = {'across_segments': 551, 'aside_on_cited': 11, 'fewer': 551, 'labels_in_words': 551, 'malformed': 551,
                   'more': 551, 'non_consecutive': 551, 'not_in_segment': 551, 'other_copy': 127, 'out_of_range': 551,
                   'shift': 551, 'two_rows_one_copy': 127}
MEASURED_SWAPS = {'cases': 63, 'both silent': 51, 'one named': 8, 'both named': 4}
R12_WORDS_1_VARIANTS = ('R12-WORDS-1', 'R12-WORDS-1-diameter', 'r12w-c2-s2_perforator_value_first_flips_superficial',
                        'r12w-c2-s2b_perforator_value_first_flips_superficial_no_reflux',
                        'r12w-c6-l1_two_legs_alike_value_first_junctions', 'r12w-c3-iden1_with_value_first_junction',
                        'r12w-c3-words1_digits_with_value_first_junction',
                        'r12w-c3-words2_going_back_with_value_first_reflux')


def writer_error_ids(case, evaluation):
    """The ids of the cells with no true copy (the writer's errors, nth 0) as the note holds them."""
    cells = patterns.evaluation_cells(evaluation)
    return {cells[(key, number, column)].id for key, number, column, _index, source in rc.cells_of(case)
            if not source[2] and (key, number, column) in cells}


class TheTagsPinTests(SimpleTestCase):
    """D885 (1), brief 6a-6b: in a labelled table answer (note-answer@3) a source's VALID tags - not empty, each a label of
    this draft's document, consecutive and in order, inside the segment it names, as many as its words, each position's
    word_key its word's; words '' with tags [] the whole segment - pin the run they label; anything else claims as a
    source with no tags does (its only copy, or NOT PINNED). No code chooses among copies anywhere in a table note."""
    maxDiff = None

    def test_r12_words_1_truth_tagged_prints_each_rows_own_copy_and_so_do_its_variants(self):
        evaluation = draft_of(rc.CASES['R12-WORDS-1'], mode='labelled').evaluate()
        cells = patterns.evaluation_cells(evaluation)
        self.assertEqual([sorted(cells[('superficial', row, 'reflux')].positions) for row in (2, 3, 4)],
                         [[20, 21], [26, 27], [32, 33]])
        for name in R12_WORDS_1_VARIANTS:
            case = rc.CASES[name]
            with self.subTest(case=name):
                evaluation = draft_of(case, mode='labelled').evaluate()
                self.assertTrue(evaluation.readable, evaluation.reason)
                self.assertEqual(set(patterns.score(case, evaluation).values()), {'OWN'})
                self.assertEqual([item['kind'] for item in evaluation.open if item['kind'] in ('not_found', 'used_twice')],
                                 [])

    def test_every_fixed_case_truth_tagged_prints_every_cell_own_and_asks_nothing(self):
        for name, case in rc.table_cases().items():
            with self.subTest(case=name):
                evaluation = draft_of(case, mode='labelled').evaluate()
                self.assertTrue(evaluation.readable, evaluation.reason)
                scored = patterns.score(case, evaluation)
                self.assertEqual({outcome for outcome in scored.values()} - {'NO_TRUTH'}, {'OWN'}, scored)
                errors = writer_error_ids(case, evaluation)
                asked = {item['sentence'] for item in evaluation.open if item['kind'] == 'not_found'}
                self.assertLessEqual(asked, errors, 'only a writer\'s error is asked')
                for sentence in evaluation.dictated():  # no sentence prints anything but its sources' tagged runs
                    if sentence.id not in errors:
                        self.assertNotIn(None, sentence.sources, sentence.id)

    def test_valid_tags_are_exactly_the_brief_s(self):
        from dictation.note.request import word_label
        case = rc.CASES['R12-WORDS-1']
        evaluation = draft_of(case, mode='labelled').evaluate()
        labels = {word_label(word.position): word.position for word in evaluation.transcript.words}
        self.assertTrue(hasattr(evaluation, '_tagged_run'), 'the tags are read')
        run = lambda source: evaluation._tagged_run(source, labels)  # noqa: E731
        tags = [word_label(position) for position in (20, 21)]
        self.assertEqual(run({'segment': 'S3', 'words': 'no reflux,', 'tags': tags}), (20, 21))
        self.assertEqual(run({'segment': 'S3', 'words': 'No REFLUX', 'tags': tags}), (20, 21))  # keys, not surface
        for why, source in (
                ('empty', {'segment': 'S3', 'words': 'no reflux', 'tags': []}),
                ('no label of this document', {'segment': 'S3', 'words': 'no reflux', 'tags': ['au', 'zzz']}),
                ('not a label at all', {'segment': 'S3', 'words': 'no reflux', 'tags': ['AU', 'AV']}),
                ('out of order', {'segment': 'S3', 'words': 'no reflux', 'tags': [tags[1], tags[0]]}),
                ('not consecutive', {'segment': 'S3', 'words': 'no reflux', 'tags': [tags[0], word_label(26)]}),
                # B6j step 7 (mutant m12 survived the line above: its words broke the key check too) - keys alike,
                # positions apart: 'no' of row 2 and 'reflux,' of row 3
                ('not consecutive, the words alike', {'segment': 'S3', 'words': 'no reflux', 'tags': [tags[0],
                                                                                                      word_label(27)]}),
                ('fewer than the words', {'segment': 'S3', 'words': 'no reflux', 'tags': tags[:1]}),
                ('more than the words', {'segment': 'S3', 'words': 'no reflux', 'tags': tags + [word_label(22)]}),
                ('another segment', {'segment': 'S2', 'words': 'no reflux', 'tags': tags}),
                ('across segments', {'segment': 'S1', 'words': 'reflux. Reflux', 'tags': [word_label(7), word_label(8)]}),
                ('words not those', {'segment': 'S3', 'words': 'mid thigh', 'tags': tags}),
                ('a label in the words', {'segment': 'S3', 'words': f'[{tags[0]}]no [{tags[1]}]reflux', 'tags': tags})):
            with self.subTest(why):
                self.assertIsNone(run(source))
        whole = tuple(word.position for word in evaluation.transcript.segment_words[1])
        self.assertEqual(run({'segment': 'S2', 'words': '', 'tags': []}), whole)
        self.assertIsNone(run({'segment': 'S2', 'words': '', 'tags': [word_label(whole[0])]}))

    def test_seeded_wrong_tags_end_asked_named_or_listed_never_silent(self):
        tally = {}
        for name, case in rc.table_cases().items():
            for kind, spot in patterns.seed_spots(case):
                with self.subTest(case=name, kind=kind, spot=spot[:2]):
                    evaluation = draft_of(case, mode='labelled', seeded=(kind, spot)).evaluate()
                    self.assertTrue(evaluation.readable, evaluation.reason)
                    scored = patterns.score(case, evaluation)
                    self.assertEqual([spot_ for spot_, outcome in scored.items()
                                      if outcome in ('OTHER_SILENT', 'EMPTY_SILENT', 'GONE')], [])
                    tally[kind] = tally.get(kind, 0) + 1
        self.assertEqual(tally, MEASURED_SEEDED)

    def test_the_named_residual_two_rows_swapping_identical_words_is_counted_as_other_never_accepted(self):
        """Two rows citing identical words in one column, their valid tags swapped: each prints the other's copy - the
        same words, so nothing the code reads can tell. Counted and reported as OTHER (the scorer reads the truth), never
        accepted as its own; most go unnamed by any item, some meet an item naming their words."""
        swaps = {'cases': 0, 'both silent': 0, 'one named': 0, 'both named': 0}
        for name, case in rc.table_cases().items():
            made = patterns.swap_answer(case, template_of(case))
            if made is None:
                continue
            raw, _pair = made
            evaluation = draft_of(case, raw=raw).evaluate()
            scored = patterns.score(case, evaluation)
            others = sorted(outcome for outcome in scored.values() if outcome.startswith('OTHER'))
            with self.subTest(case=name):
                self.assertEqual(len(others), 2, 'the swap is reported, never read as its own')
                self.assertEqual(sum(outcome == 'OWN' for outcome in scored.values()) + 2 + list(scored.values()).count(
                    'NO_TRUTH'), len(scored))
            swaps['cases'] += 1
            swaps[{2: 'both silent', 1: 'one named', 0: 'both named'}[others.count('OTHER_SILENT')]] += 1
        self.assertEqual(swaps, MEASURED_SWAPS)

    def test_a_kept_copy_and_a_fact_use_their_valid_tags_else_todays_location(self):
        """MOVED BY LANE B'S B6o (the lead's D906 (1)): VALID tags say which copy, as before; INVALID tags no longer fall
        back to today's location (B6j) - a kept copy is then no link and a fact is located nowhere, each asked."""
        from dictation.note.request import word_label
        case = rc.CASES['R8-WORDS-1']  # the restart: 'Mid thigh 5 millimeters,' set aside, kept as its second saying
        read = rc.transcript(case)
        kept = rc.true_run(read, case['set_aside'][0][4][0])
        draft = draft_of(case, mode='labelled')
        evaluation = draft.evaluate()
        self.assertEqual([each.kept_as for each in evaluation.entries if each.kind == checks.SET_ASIDE], [kept])
        raw = json.loads(json.dumps(draft.raw))
        raw['set_aside'][0]['kept_as'][0]['tags'] = [word_label(position + 1) for position in kept]  # not its words
        evaluation = draft_of(case, raw=raw).evaluate()
        self.assertEqual([each.kept_as for each in evaluation.entries if each.kind == checks.SET_ASIDE], [None],
                         "invalid tags: never today's location - no link, the entry asked with its own choices")
        case = rc.CASES['R12-WORDS-1']
        draft = draft_of(case, mode='labelled')
        last = rc.copies(rc.transcript(case), 'S3', 'no reflux')[2]
        raw = json.loads(json.dumps(draft.raw))
        fact = next(each for each in raw['facts'] if each['fact'] == 'reflux_times')
        fact.update(status='dictated', missing='', sources=[{'segment': 'S3', 'tags': [word_label(p) for p in last],
                                                             'words': 'no reflux'}])
        evaluation = draft_of(case, raw=raw).evaluate()
        self.assertEqual([each['runs'] for each in evaluation.writer_facts if each['fact'] == 'reflux_times'], [[last]])
        fact['sources'][0]['tags'] = []
        evaluation = draft_of(case, raw=raw).evaluate()
        self.assertEqual([each['runs'] for each in evaluation.writer_facts if each['fact'] == 'reflux_times'], [[None]],
                         'invalid tags: located nowhere, never the first copy in scope')
        [slot] = [slot for slot in evaluation.slots if slot['fact']['key'] == 'reflux_times']
        self.assertEqual((slot['state'], slot['reason']), ('open', 'fact_labels'))
