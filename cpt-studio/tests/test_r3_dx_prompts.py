"""Release 3, R3-6 (lane C; D430): the reader's and the checker's instructions for ICD-10-CM.

- With ICD-10 off the coder is sent release 2's texts: READER_SYSTEM, CHECKER_SYSTEM, practice_context,
  reader_instruction and checker_instruction equal release 2's own (tests/support/release2.py, its pinned prompts.py),
  value for value (D-X-41's text half; R2-3's request pins hold the requests themselves).
- READER_SYSTEM_DX and CHECKER_SYSTEM_DX are release 2's texts rebuilt with exactly the pinned parts: each replaced
  sentence in its own place, each new paragraph at its pinned place, every other character release 2's (the whole-text
  check of tests/test_question_ids.py, G3, applied to release 3's change).
- The ICD-10-CM paragraphs name uncertain wording by the ICD-10-CM Official Guidelines' own words (IV.H) as a class, and
  never by the exposed slot list's phrases (D-X-56); no example names an ICD-10-CM code, and Z86.010 nowhere
  (specification 2.1); the office rule holds for every added sentence (2.8).
- checker_instruction_dx: the reader's lines with their pointers, then its diagnoses, then the facts only when given,
  then the questions and the practice context.
Synthetic text only; nothing reaches the network."""
import json
import re

from django.test import SimpleTestCase

from studio.fable import prompts
from tests.support import release2

SEPARATOR = re.compile(r'(\n|(?<=[.?!]) +)')

# The ICD-10-CM Official Guidelines' own words for uncertain diagnoses (IV.H, p.114), as a class (D-X-56)
IV_H = '(probable, suspected, questionable, rule out, compatible with, consistent with, working diagnosis, or any similar ' \
       'wording)'
# the exposed slot list's hedges (measure-scratch/MEASURE-NOTES.md: DEV material, D-F-46), which no text may use
EXPOSED_HEDGES = ('possible', 'likely', 'suspicious for', 'cannot exclude')

READER_ICD = (
    'Also code the diagnoses for this encounter in ICD-10-CM, following the ICD-10-CM Official Guidelines for Coding '
    'and Reporting for outpatient and physician services, for the date of service. Code only what the treating provider '
    'states for this encounter; never derive a diagnosis from test results, images, vital signs or symptoms. A diagnosis '
    f'written with uncertainty {IV_H} is not coded as confirmed: code the signs, symptoms, findings or reason for the '
    'visit instead. Use the specificity the document supports, and the unspecified code when it supports no more. List '
    'first the diagnosis chiefly responsible for the service: for a procedure, its reason, or the confirmed '
    'postoperative diagnosis when it differs; when the visit is for a screening, the screening code, with any condition '
    'found listed after it; when the exam was done for a symptom, it is not a screening: list the symptom, or the '
    'condition the exam confirmed. Code a coexisting condition only when the document states it and it affects this '
    "encounter's care, and do not code a sign or symptom that is integral to a confirmed diagnosis. Never code a "
    "condition treated before that no longer exists as a current one; its history may be coded when it affects this "
    "encounter's care. Code a complication or a cause-and-effect link only when the provider states the link; "
    'otherwise ask. A diagnosis from an interpreted report counts only when this encounter\'s final report is in the '
    'document. Follow the classification\'s own instructions and use every required character. Every diagnosis carries '
    'its quote and page; one you cannot quote is a question, not a code. List diagnoses only in "diagnoses", never in '
    '"codes".')
READER_POINTERS = (
    'Diagnosis pointers. Each code gives in "diagnosis_pointers" the lines of the diagnoses that support it (D1 for the '
    'first diagnosis of your list, D2 for the second, and so on), the primary first. Choose the diagnoses and each '
    'code\'s pointers from the documentation, never to meet a payer\'s coverage list.')
CHECKER_ICD = (
    "Also check the first coder's diagnoses against the document and the ICD-10-CM Official Guidelines for Coding and "
    'Reporting for outpatient and physician services, for the date of service. They are on lines of their own (D1, D2, '
    'and so on). For each listed diagnosis, decide whether you agree with its code and its status, and write one review '
    'for it that names its line. Agree with a listed diagnosis only when the treating provider states it for this '
    'encounter, with the specificity its code claims. Disagree when it is derived from test results, images, vital signs '
    f'or symptoms; coded as confirmed from uncertain wording {IV_H}; more specific than the document; missing a '
    'character the classification requires; taken from an interpreted report when this encounter\'s final report is '
    'not in the document; a sign or symptom integral to a confirmed diagnosis; a condition treated before that no '
    'longer exists; a coexisting or history '
    "condition that does not affect this encounter's care; or a complication or link the provider does not state. List "
    'each diagnosis the document supports that the first coder missed, with its quote and page. For each code line, '
    'give the diagnoses that support it, the primary first, naming listed or missed diagnoses: for a procedure, its '
    'reason or the confirmed postoperative diagnosis; for a screening visit, the screening code first. Disagree with a '
    'code line whose diagnosis pointers or primary are wrong. Review diagnoses only in "diagnosis_reviews" and list '
    'missed diagnoses only in "missed_diagnoses", never among the code reviews or the missed codes. A diagnosis you '
    'cannot quote is a question, not a code.')
CHECKER_POINTERS = (
    'Diagnosis pointers. Each review gives in "correct_diagnosis_pointers", and each missed code in '
    '"diagnosis_pointers", the lines of the diagnoses that support its code, the primary first, naming the first '
    "coder's diagnoses (D1, D2, and so on) or your missed diagnoses (E1, E2, and so on). Choose them from the "
    "documentation, never to meet a payer's coverage list.")
OFFICE = "Write for the physician's office."

# (release 2's sentence, what replaces it in its own place): the reader's text
READER_REPLACED = [
    ('Cite the document for each fact in that section.',
     'Then write one section per diagnosis you list, in the order of your "diagnoses" list, each starting with a line '
     'that holds exactly `DX D<n> <code>`: D1 for the first diagnosis, D2 for the second, and so on. Cite the document '
     'for each fact in a section.'),
    ('Write anything that is not about one listed code, such as an overview or documentation problems, before the '
     'first section or after that END line, and write no heading inside a section.',
     'Write anything that is not about one listed code or diagnosis, such as an overview or documentation problems, '
     'before the first section or after that END line, and write no heading inside a section.'),
    ('      "question_ids": ["the id of a question this code depends on"]',
     '      "question_ids": ["the id of a question this code depends on"],\n'
     '      "diagnosis_pointers": ["the line of a diagnosis that supports this code, the primary first"]'),
    ('  ],',
     '  ],\n'
     '  "diagnoses": [\n'
     '    {\n'
     '      "code": "ICD-10-CM code, with its dot",\n'
     '      "status": "ready | needs_answer | not_supported",\n'
     '      "reason": "one to three plain sentences",\n'
     '      "evidence": [{"quote": "exact words from the document", "page": 1}],\n'
     '      "question_ids": ["the id of a question this diagnosis depends on"]\n'
     '    }\n'
     '  ],'),
    ('A question that more than one code depends on is written once, and its "affects" names every line it concerns '
     '(L1 for the first code of your list, L2 for the second, and so on).',
     'A question that more than one code or diagnosis depends on is written once, and its "affects" names every line '
     'it concerns (L1 for the first code of your list, L2 for the second, D1 for the first diagnosis of your list, D2 '
     'for the second, and so on).'),
    ('Each code gives the ids of the questions it depends on in "question_ids", an empty list when it depends on none.',
     'Each code and each diagnosis gives the ids of the questions it depends on in "question_ids", an empty list when '
     'it depends on none.'),
    ('Never repeat a question on a code, and never write two questions that ask the same thing.',
     'Never repeat a question on a code or a diagnosis, and never write two questions that ask the same thing.'),
    ('List each code once.', 'List each code once. The same meanings hold for each diagnosis. List each diagnosis once.'),
]
# (a new paragraph, the opening words of release 2's paragraph it goes before; None: after the last one)
READER_INSERTED = [(READER_ICD, OFFICE), (READER_POINTERS, 'Status meanings.')]
CHECKER_REPLACED = [
    ('Cite the document for each fact in a section.',
     'Then write one section per diagnosis review, each starting with a line that holds exactly `DXREVIEW D<n> <code>` '
     'with the line and the code as the first coder listed them, and one section per missed diagnosis, each starting '
     'with a line that holds exactly `DXMISSED E<k> <code>`: E1 for the first diagnosis of your missed_diagnoses list, '
     'E2 for the second, and so on. Cite the document for each fact in a section.'),
    ('      "question_ids": ["the id of a question this line depends on"]',
     '      "question_ids": ["the id of a question this line depends on"],\n'
     '      "correct_diagnosis_pointers": ["the line of a diagnosis that supports this code, the primary first"]'),
    ('    {"code": "CPT code", "units": 1, "modifiers": [], "status": "ready | needs_answer", "reason": "...", '
     '"evidence": [{"quote": "...", "page": 1}], "question_ids": []}',
     '    {"code": "CPT code", "units": 1, "modifiers": [], "status": "ready | needs_answer", "reason": "...", '
     '"evidence": [{"quote": "...", "page": 1}], "question_ids": [], "diagnosis_pointers": []}'),
    ('  "questions": [{"id": "C1", "question": "plain question", "affects": ["L1"]}]',
     '  "diagnosis_reviews": [\n'
     '    {\n'
     '      "line": "the diagnosis line as listed by the first coder, for example D1",\n'
     '      "code": "the code on that line, as listed",\n'
     '      "verdict": "agree | disagree",\n'
     '      "correct_code": "the ICD-10-CM code you would report instead, with its dot, or the same code",\n'
     '      "correct_status": "ready | needs_answer | not_supported",\n'
     '      "reason": "one to three plain sentences",\n'
     '      "evidence": [{"quote": "exact words from the document", "page": 1}],\n'
     '      "question_ids": ["the id of a question this diagnosis depends on"]\n'
     '    }\n'
     '  ],\n'
     '  "missed_diagnoses": [\n'
     '    {"code": "ICD-10-CM code, with its dot", "status": "ready | needs_answer", "reason": "...", "evidence": '
     '[{"quote": "...", "page": 1}], "question_ids": []}\n'
     '  ],\n'
     '  "questions": [{"id": "C1", "question": "plain question", "affects": ["L1"]}]'),
    ('Write each new question once, in "questions", with an id: C1 for the first new question, C2 for the second, and '
     'so on; its "affects" names every line it concerns (L1, L2 and so on for the first coder\'s lines, M1, M2 and so '
     'on for your missed codes).',
     'Write each new question once, in "questions", with an id: C1 for the first new question, C2 for the second, and '
     'so on; its "affects" names every line it concerns (L1, L2 and so on for the first coder\'s lines, M1, M2 and so '
     'on for your missed codes, D1, D2 and so on for the first coder\'s diagnoses, E1, E2 and so on for your missed '
     'diagnoses).'),
    ('Each review and each missed code gives the ids of the questions its code depends on in "question_ids", the '
     'coding review\'s or your own, an empty list when it depends on none.',
     'Each review, each missed code, each diagnosis review and each missed diagnosis gives the ids of the questions its '
     'code depends on in "question_ids", the coding review\'s or your own, an empty list when it depends on none.'),
]
CHECKER_INSERTED = [(CHECKER_ICD, OFFICE), (CHECKER_POINTERS, None)]


def rebuilt(text, replaced, inserted, fail):
    """``text`` rebuilt: each pinned sentence (a piece of the splitter of tests/test_question_ids.py: the text cut at
    every line break and after every '.', '?' or '!' that spaces follow) replaced in its own place by its pinned
    replacement, then each new paragraph inserted before the paragraph that opens with its pinned words, or after the
    last one (None). A pinned sentence that is not in the text exactly once, or pinned words no one paragraph opens
    with, calls ``fail``."""
    pieces = SEPARATOR.split(text)
    for old, new in replaced:
        places = [index for index in range(0, len(pieces), 2) if pieces[index] == old]
        if len(places) != 1:
            fail(f'a replaced sentence is not in the text exactly once: {old!r}')
        pieces[places[0]] = new
    paragraphs = ''.join(pieces).split('\n\n')
    for paragraph, before in inserted:
        places = [len(paragraphs)] if before is None else [
            index for index, item in enumerate(paragraphs) if item.startswith(before)]
        if len(places) != 1:
            fail(f'no one paragraph opens with {before!r}')
        paragraphs.insert(places[0], paragraph)
    return '\n\n'.join(paragraphs)


def added_text(release_2_text, release_3_text):
    """The sentences of ``release_3_text`` that are not sentences of ``release_2_text``, joined."""
    old = set(SEPARATOR.split(release_2_text)[::2])
    return '\n'.join(part for part in SEPARATOR.split(release_3_text)[::2] if part not in old)


class FlagsOffTextsAreReleaseTwosTests(SimpleTestCase):
    """With ICD-10 off, every text the coder is given is release 2's (D-X-41)."""
    CONTEXTS = (
        {},
        {'service_date': '2026-11-02', 'insurance': 'medicare', 'answers': []},
        {'service_date': None, 'insurance': 'unknown', 'answers': [{'question': 'Was a biopsy taken?', 'answer': 'Yes.'}]},
        {'service_date': ' ', 'insurance': 'commercial', 'answers': [{'question': 'Q?', 'answer': 'A.'}, 'not a row']},
        # release 3's own keys, which release 2's practice context ignores (2.7): the ICD-10 mode a round is coded with
        {'service_date': '2026-10-01', 'insurance': 'medicaid', 'answers': [], 'icd10': 'checker'},
    )
    LISTING = {'lines': [{'line': 'L1', 'code': '45385', 'units': 1, 'modifiers': [], 'status': 'ready',
                          'question_ids': ['Q1']}],
               'questions': [{'id': 'Q1', 'question': 'Was a biopsy taken?', 'affects': ['L1']}]}

    def test_the_release_2_texts_and_values_are_release_2_s(self):
        old = release2.module('prompts')
        for name in ('READER_SYSTEM', 'CHECKER_SYSTEM', 'READER_MARK', 'CHECKER_MARK', 'MISSED_MARK', 'END_MARK',
                     '_OFFICE', 'INSURANCE_WORDS', 'LISTING_KEYS'):
            with self.subTest(name=name):
                self.assertEqual(getattr(prompts, name), getattr(old, name))
        for context in self.CONTEXTS:
            with self.subTest(context=context):
                self.assertEqual(prompts.practice_context(context), old.practice_context(context))
                self.assertEqual(prompts.reader_instruction(context), old.reader_instruction(context))
                self.assertEqual(prompts.checker_instruction(context, self.LISTING),
                                 old.checker_instruction(context, self.LISTING))

    def test_the_oracle_is_release_2_s_blob_and_never_skipped(self):
        self.assertEqual(release2.git_blob_id(release2.source('prompts.py').encode('utf-8')), release2.BLOBS['prompts.py'])
        self.assertIn('READER_SYSTEM', vars(release2.module('prompts')))
        self.assertNotIn('READER_SYSTEM_DX', vars(release2.module('prompts')))  # the oracle is release 2's, not today's


class DiagnosisTextsAreReleaseTwosRebuiltTests(SimpleTestCase):
    maxDiff = None  # a failing whole-text check shows the whole difference

    def test_the_readers_text_is_release_2_s_with_exactly_its_icd10_parts(self):
        self.assertEqual(rebuilt(prompts.READER_SYSTEM, READER_REPLACED, READER_INSERTED, self.fail),
                         prompts.READER_SYSTEM_DX)

    def test_the_checkers_text_is_release_2_s_with_exactly_its_icd10_parts(self):
        self.assertEqual(rebuilt(prompts.CHECKER_SYSTEM, CHECKER_REPLACED, CHECKER_INSERTED, self.fail),
                         prompts.CHECKER_SYSTEM_DX)

    def test_the_rebuild_refuses_a_sentence_that_is_not_there_once(self):
        # control: the rebuild cannot pass by quietly skipping a pinned sentence (a silent no-op replace)
        with self.assertRaises(self.failureException):
            rebuilt('One. Two.', [('Three.', 'Drei.')], [], self.fail)
        with self.assertRaises(self.failureException):
            rebuilt('One. One.', [('One.', 'Uno.')], [], self.fail)
        with self.assertRaises(self.failureException):
            rebuilt('One.\n\nTwo.', [], [('New.', 'Nowhere.')], self.fail)
        self.assertEqual(rebuilt('One. Two.\n\nThree.', [('Two.', 'Deux.')], [('New.', 'Three.'), ('End.', None)],
                                 self.fail), 'One. Deux.\n\nNew.\n\nThree.\n\nEnd.')


class DiagnosisTextRuleTests(SimpleTestCase):
    def test_uncertain_wording_is_the_guidelines_class_and_never_the_exposed_slot_phrases(self):
        for name in ('READER_SYSTEM_DX', 'CHECKER_SYSTEM_DX'):
            text = getattr(prompts, name)
            with self.subTest(name=name):
                self.assertEqual(text.count(IV_H), 1)
                for phrase in EXPOSED_HEDGES:
                    self.assertNotIn(phrase, text.lower(), phrase)

    def test_no_example_names_an_icd10cm_code(self):
        # a code candidate: a capital letter, then two capital letters or digits, optionally a dot and one to four more,
        # holding a digit (CPT, END and JSON are words, not codes); line labels such as D1 are two characters
        candidate = re.compile(r'(?<![A-Za-z0-9])[A-Z][A-Z0-9]{2}(?:\.?[A-Z0-9]{1,4})?(?![A-Za-z0-9])')
        for name in ('READER_SYSTEM_DX', 'CHECKER_SYSTEM_DX'):
            text = getattr(prompts, name)
            with self.subTest(name=name):
                self.assertEqual([token for token in candidate.findall(text) if any(c.isdigit() for c in token)], [])
                self.assertNotIn('Z86', text)
        # control: the same reader finds a code where one is written
        self.assertEqual(candidate.findall('a K21.00 here, Z1211 there, CPT and D1 not'), ['K21.00', 'Z1211', 'CPT'])

    def test_every_added_sentence_keeps_the_office_rule(self):
        for old, new in ((prompts.READER_SYSTEM, prompts.READER_SYSTEM_DX),
                         (prompts.CHECKER_SYSTEM, prompts.CHECKER_SYSTEM_DX)):
            added = added_text(old, new)
            self.assertGreater(len(added), 1000)  # the check reads the new paragraphs, not an empty string
            for word in ('artificial', 'intelligence', ' model', 'software', 'vendor', ' AI', 'Claude', 'Fable',
                         'Anthropic', 'algorithm', 'machine'):
                with self.subTest(word=word):
                    self.assertNotIn(word, added)

    def test_the_markers_and_listing_keys(self):
        self.assertEqual((prompts.DX_MARK, prompts.DX_REVIEW_MARK, prompts.DX_MISSED_MARK), ('DX', 'DXREVIEW', 'DXMISSED'))
        self.assertEqual(prompts.LISTING_KEYS_DX, prompts.LISTING_KEYS + ('diagnosis_pointers',))
        self.assertEqual(prompts.DIAGNOSIS_LISTING_KEYS, ('line', 'code', 'status', 'question_ids'))
        self.assertIn('`DX D<n> <code>`', prompts.READER_SYSTEM_DX)
        self.assertIn('`DXREVIEW D<n> <code>`', prompts.CHECKER_SYSTEM_DX)
        self.assertIn('`DXMISSED E<k> <code>`', prompts.CHECKER_SYSTEM_DX)
        for name in ('READER_SYSTEM', 'CHECKER_SYSTEM'):  # release 2's texts teach none of it
            with self.subTest(name=name):
                for word in ('DX', 'diagnos', 'ICD'):
                    self.assertNotIn(word, getattr(prompts, name))


class DiagnosisCheckerInstructionTests(SimpleTestCase):
    CONTEXT = {'service_date': '2026-10-03', 'insurance': 'medicare', 'answers': [], 'icd10': 'on'}
    LISTING = {'lines': [{'line': 'L1', 'code': '45385', 'units': 1, 'modifiers': [], 'status': 'ready',
                          'question_ids': [], 'diagnosis_pointers': ['D1']}],
               'diagnoses': [{'line': 'D1', 'code': 'K63.5', 'status': 'ready', 'question_ids': []}],
               'questions': [{'id': 'Q1', 'question': 'Was a biopsy taken?', 'affects': ['L1']}]}

    def expected(self, facts_part):
        return ("The first coder's list for this document (JSON):\n" + json.dumps(self.LISTING['lines'], indent=1)
                + "\n\nThe first coder's diagnoses (JSON):\n" + json.dumps(self.LISTING['diagnoses'], indent=1)
                + facts_part + "\n\nThe first coder's questions (JSON):\n"
                + json.dumps(self.LISTING['questions'], indent=1)
                + f'\n\n{prompts.practice_context(self.CONTEXT)}\n\nCheck it against the document.')

    def test_the_diagnoses_follow_the_lines_and_the_facts_only_when_given(self):
        self.assertEqual(prompts.checker_instruction_dx(self.CONTEXT, self.LISTING), self.expected(''))
        self.assertEqual(prompts.checker_instruction_dx(self.CONTEXT, self.LISTING, ''), self.expected(''))
        facts = 'Official ICD-10-CM facts (synthetic):\nD1 K63.5: a synthetic fact.'
        self.assertEqual(prompts.checker_instruction_dx(self.CONTEXT, self.LISTING, facts),
                         self.expected(f'\n\n{facts}'))

    def test_release_2_s_checker_text_is_its_own(self):
        # the DX text is a different function: release 2's never carries diagnoses or facts
        listing = {key: value for key, value in self.LISTING.items() if key != 'diagnoses'}
        text = prompts.checker_instruction(self.CONTEXT, listing)
        self.assertNotIn("The first coder's diagnoses", text)
        self.assertEqual(text, release2.module('prompts').checker_instruction(self.CONTEXT, listing))
