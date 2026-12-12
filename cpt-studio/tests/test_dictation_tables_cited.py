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
            self.assertEqual(cell['required'], ['column', 'sources', 'text'])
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
