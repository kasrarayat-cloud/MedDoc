"""Ruling R1 (the owner's D960; the anesthesia build's S2, its plan's sections 4 and 5): the reader's and the checker's
anesthesia texts, READER_SYSTEM_ANES and CHECKER_SYSTEM_ANES (studio/fable/prompts.py).

- Each is the matching DX text rebuilt by checked replacement, rebuilt here again from the DX text with the plan's own
  words - A1-A8 and the base-units sentence, written below as literals taken from the plan, character for character, but
  A1 and A5 as S2's clinical refutation amended them - and the checker's checks, pinned here as words: equal, so every
  DX sentence the plan does not name is kept in its place, and nothing else was added.
- The shared sentences the plan names are replaced, never added to: the reader's document sentence by A1; _ASK's
  release sentence by A5 (so there are never two opposite orders), principle 7.4.11 staying _ASK's first sentence; _CLAIM
  by A7; and the reader's "List each code once." by one sentence carrying the exception for two anesthesia providers
  who each bill the anesthetic, which A5 no longer says (the lead's decision on S2's own deviation: no rule said twice).
- S2's clinical refutation, each by checked replacement (RefutationRepairTests, one test a repair): the reader's
  needs_answer meaning carries A5's exception for the direction facts, the reader's A5 ending at its question - one
  order, said once (S2-CLIN-2); a block's provider is the role of the clinician the line is for, as the record names
  them, the checker disputing a pricing modifier that rests on direction facts the office has not answered and never a
  role the record names, the assistant's value written out (S2-CLIN-3, the lead's D1055); minutes a number in both
  shapes (S2-CLIN-4); A1 scoped to the anesthesia code and its details, the diagnosis rules as they were (S2-CLIN-5);
  the reader's document_kind with no example (the DX reader's keeps it). The texts stay 'anesthesia@1': no paid read
  had been sent.
- The DX texts, release 2's and every shared constant are byte for byte what they were (their sha256 as measured on the
  tree before this step, 4bb5a39a), so every other round's requests are as before (tests/test_request_identity.py pins
  the requests themselves); the two new texts are pinned by their sha256.
- Every anchor is found exactly once, checked at import: prompts.py's own source with an anchor taken out, or doubled,
  fails its import loudly - executed afresh here, never this process's module.
- The output contract is written into each text's own JSON shape, which is JSON: each reader code and each missed code
  carries "anesthesia", each review "correct_anesthesia", with exactly the section's fields and values.
- House style: no sentence this step wrote names a modifier, a code or an example; the plan's A3 holds its own "such
  as", the plan's word.

Synthetic: nothing is sent. The texts are read as the coder is sent them.
"""
import hashlib
import importlib.util
import json
import re
import types
from pathlib import Path

from django.test import SimpleTestCase

from studio.fable import prompts

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'studio' / 'fable' / 'prompts.py'

# The plan's words (BUILD-PLAN-v1.md, section 4), character for character - but A1 and A5 as S2's clinical refutation
# amended them by the lead's decisions: A1's second sentence scoped to the anesthesia code and its details (S2-CLIN-5),
# its provider the role of the clinician the line is for, as the record names them (S2-CLIN-3, D1055); A5 without its
# last sentence (no rule said twice), and the reader's without its needs-answer clause (S2-CLIN-2)
A1 = ('You will receive one document as the original file: an anesthesia record, sometimes with the note of the '
      'procedure it was for. Take the anesthesia code and its details only from the anesthesia record: the '
      'anesthetic, its times and the role of the clinician each line is for, as the record names them. A procedure '
      'note alone, or a record of sedation given by the doctor doing the procedure, is not one: list no anesthesia '
      'code from it, and say in documentation_problems what is missing.')
A2 = ('Choose the anesthesia code from the procedure done and where, by the code descriptors: the specific code '
      "first, a body region's not-otherwise-specified code before the general unlisted one. One anesthetic gets "
      'one anesthesia code, and an add-on only with its primary. When several procedures shared one anesthetic, '
      'list every code you considered: the one the rules choose as the line, each other as not_supported, naming '
      'its procedure.')
A3 = ('Read each anesthesia time exactly as written; never construct or round one, or take it from another event '
      'such as the end of surgery or arrival in recovery. Anesthesia time is the sum of the continuous segments '
      'the record documents, each with its own start and stop; a gap is not counted. A missing, unclear or '
      'inconsistent time, or an unexplained gap, is a question.')
A4 = ('Report physical status and emergency status only as the anesthesia provider wrote them; never derive them '
      'from diagnoses, the hour or the kind of procedure. Report a qualifying circumstance only when the record '
      "documents what it needs, on a line of its own. Say in the reason whether this claim's payer pays it, or "
      'that it depends on the payer.')
A5 = ("Once the office has nothing to add, decide it yourself and don't ask it again, except who personally "
      'performed, directed or supervised the anesthesia, the most cases directed at once across all patients and '
      'payers, and whether every condition of medical direction was met: never read these from the record, even '
      'when it seems to say; ask them in one question, and a line that depends on them needs an answer until the '
      'office answers.')
A5_READER = ("Once the office has nothing to add, decide it yourself and don't ask it again, except who personally "
             'performed, directed or supervised the anesthesia, the most cases directed at once across all patients '
             'and payers, and whether every condition of medical direction was met: never read these from the record, '
             'even when it seems to say; ask them in one question.')
A6 = ('Report a block, catheter, line or echocardiogram apart from the anesthesia only for the purpose the record '
      'documents and as the anesthetic mode allows; one that is part of the anesthetic or its monitoring is not '
      'reported. When its purpose, who placed it, whether the surgeon asked for it or whether the anesthetic '
      'depended on it is not written, ask.')
A7 = ("Bill what each anesthesia provider did, on that provider's own line, as the coding rules say, never by "
      'what a code pays. When the insurance is not given, ask the payer before final modifiers. Name in each '
      "reason the rule you rely on and its year, and say when it is one payer's or contractor's.")
A8 = ('On a line paid by anesthesia time, give its minutes in its anesthesia details and leave units null. Write '
      'modifiers in claim order: the pricing modifier first, then informational ones, physical status last. Begin '
      "no analysis line with a section marker's word unless it is the marker.")
BASE_UNITS = ("For a Medicare claim the facts may give CMS's base units for codes on the lines: check that one "
              'anesthetic carries the listed code with the highest, and say which you compared; base units are '
              "never a line's units.")

# the checker's checks - A1-A6 rewritten as checks, then the plan's base-units sentence - and its A8, pinned as words;
# the agree sentence and the direction facts' sentence as S2-CLIN-3 (D1055) amended them
CHECKS = (
    "Agree with an anesthesia code only when the anesthesia record supports it and its details: the anesthetic, its "
    "times and the role of the clinician the line is for, as the record names them; a procedure note alone, or a record "
    "of sedation given by the doctor doing the procedure, supports none. "
    "Disagree with an anesthesia code not chosen from the procedure done and where, by the code descriptors: the "
    "specific code first, a body region's not-otherwise-specified code before the general unlisted one. Disagree when "
    "one anesthetic carries more than one anesthesia code, or an add-on is listed without its primary; when several "
    "procedures shared one anesthetic, the line is the code the rules choose, and each other code considered is "
    "not_supported. Disagree with a time not read exactly as written - one constructed, rounded or taken from another "
    "event - and with minutes that are not the sum of the continuous segments the record documents, each with its own "
    "start and stop, a gap not counted; a missing, unclear or inconsistent time, or an unexplained gap, is a question. "
    "Disagree with a physical status or an emergency status other than as the anesthesia provider wrote it, or derived "
    "from diagnoses, the hour or the kind of procedure, and with a qualifying circumstance reported without the record "
    "documenting what it needs, or not on a line of its own; such a line's reason says whether this claim's payer pays "
    "it, or that it depends on the payer. Disagree with a pricing modifier that rests on facts the office has not "
    "answered - who personally performed, directed or supervised the anesthesia, the most cases directed at once across "
    "all patients and payers, or whether every condition of medical direction was met - and with a line that depends on "
    "them and is ready before the office answers, never with the role of the clinician a line is for, as the record "
    "names them; when two anesthesia providers each bill the anesthetic, the code is listed once for each, on lines of "
    "their own. Disagree with a block, catheter, line or echocardiogram reported apart from the anesthesia for a "
    "purpose the record does not document or that the anesthetic mode does not allow, and with one that is part of the "
    "anesthetic or its monitoring; when its purpose, who placed it, whether the surgeon asked for it or whether the "
    f"anesthetic depended on it is not written, it is a question. {BASE_UNITS}")
A8_CHECKS = ("On a line paid by anesthesia time, its minutes belong in its anesthesia details and its units are null: "
             "disagree with a line that gives them otherwise, and write your reviews and missed codes the same way. "
             "Disagree with modifiers not in claim order: the pricing modifier first, then informational ones, physical "
             "status last. Begin no analysis line with a section marker's word unless it is the marker.")
# the DX sentences the plan names (its section 4), as the DX texts hold them
DOCUMENT_SENTENCE = 'You will receive one document (a procedure report or visit note) as the original file.'
RELEASE_SENTENCE = "Once the office has nothing to add, decide it yourself; don't ask it again."
CLAIM_START = 'Bill what this clinician did'
ONCE_SENTENCE = 'List each code once.'
# S2's clinical refutation, the reader's sentences in place of the DX reader's: its needs_answer meaning carrying A5's
# exception (S2-CLIN-2; the DX meaning from its release on, and the anesthesia reader's), the one sentence that lists
# each code once with the two-provider exception (the lead's decision on S2's own deviation), and its document_kind
# with no example (the DX shape's, and the anesthesia reader's)
NEEDS_ANSWER_DX = ('"needs_answer": the code depends on a fact the document does not settle, until the office has '
                   'nothing to add; the questions its "question_ids" name say what.')
NEEDS_ANSWER_ANES = ('"needs_answer": the code depends on a fact the document does not settle, until the office has '
                     'nothing to add - or, for who personally performed, directed or supervised the anesthesia, the '
                     'most cases directed at once and whether every condition of medical direction was met, until the '
                     'office answers them; the questions its "question_ids" name say what.')
ONCE_ANES = ('List each code once, except that when two anesthesia providers each bill the anesthetic, its anesthesia '
             'code is listed once for each, on lines of their own.')
DOCUMENT_KIND_DX = "short description, for example 'EGD and colonoscopy procedure report'"
DOCUMENT_KIND_ANES = 'short description of the document'
# the direction facts' order A5's clause gave, which the reader's status meanings now carry
A5_ORDER = ', and a line that depends on them needs an answer until the office answers.'
# the block's provider: the role of the clinician the line is for, as the record names them (S2-CLIN-3, D1055)
PROVIDER_ROLE = 'the role of the clinician this line is for, as the record names them'
PROVIDER_VALUES = 'anesthesiologist | crna | anesthesiologist_assistant | resident | student | not_documented'
# principle 7.4.11, "output a question, not a default": _ASK's first sentence, kept
ASK_FIRST = ("If a code, its units or modifiers, a diagnosis, or whether to bill a service depends on a fact the note "
             "leaves missing, unclear or contradictory, on the doctor's own judgment, or on a payer or practice rule "
             "you don't know, ask the doctor's office in plain words; don't decide it yourself.")
# the block's fields and values (the plan's section 5), written out here so the module's tuples are checked against them
FIELDS = ['kind', 'provider', 'add_on_to', 'date', 'segments', 'minutes', 'physical_status', 'mode', 'procedure']
SHAPE = {'kind': 'time | no_time | qualifying | separate',
         'provider': f'{PROVIDER_ROLE}: {PROVIDER_VALUES}',
         'add_on_to': 'L<n> or null', 'date': 'YYYY-MM-DD or null', 'segments': [{'start': 'HH:MM', 'stop': 'HH:MM'}],
         'minutes': 1, 'physical_status': 'as written, or null',
         'mode': 'general | spinal | epidural | peripheral_block | mac | other | not_documented',
         'procedure': {'quote': 'exact words from the document', 'page': 1}}
# sha256 of the texts and constants that must not move, as measured on the tree before this step (4bb5a39a)
UNCHANGED = {
    'READER_SYSTEM': '0ad356332c71c5dfabe3f0abe66cf852e258c2a3fa3c52e858aa43748e6a90d2',
    'CHECKER_SYSTEM': 'cdad57a0e6b460ae30fb83a83da8fc87ddd994a135ceb0ec0f62e23a5349185a',
    'READER_SYSTEM_DX': '24468e84c6940b75f47f425b50b5a1eeef44daec8340e30aa4fa4e410cd7be5a',
    'CHECKER_SYSTEM_DX': '835cc714d9a98cf76bf24048f59effbe5d7e477e88ef213aae2f337f6e417fd1',
    '_ASK': '4fb37189e48c29056b8dd679853f6ded5b471fb3e901b640e28b6649e1afbac8',
    '_CLAIM': '75f724ee45485bf27c524397c3a4eb0ec785f6dff55b9a0d3c5dc86e4e699b9e',
    '_OFFICE': '7806a166e4ebf15cbf921880172fb3a85a69266e3075afb3597626ec7b8869c2',
    '_DIAGNOSIS': 'e38e14cf1e1300dc9fe391dbba805069649775e3264e2ea8843abced313b0fea',
    '_LINK': '8243f5df361d0a3badbda2f22b0b3fe951b4e5277b9a62e7d7f71a2b03607bf0',
    '_INTERPRETATION': '5b82913f336a28581cb9661bdfc6d35197aef7ab294da17c6ee3907eae4ed0c1',
}
# the two texts anesthesia@1 sends, pinned: a change to either once a paid read has been sent is a change of mode
# (anesthesia@2, ruling R1). Re-pinned on purpose by S2's clinical refutation, before any paid read (they were b32549be
# and 8cfdf123), so they stay anesthesia@1
ANESTHESIA_TEXTS = {
    'READER_SYSTEM_ANES': '66a867ebdac489a0e0db95af7908682dbb913c6f27e307a08c3086f3f59a1ec5',
    'CHECKER_SYSTEM_ANES': '0277f5594722fab79fbf557f5b9e1e2ebe657f029ce6dc49eab34cef4c12129a',
}
# a modifier as a claim writes it (two capitals or a capital and a digit), a CPT code's shape, and an example's words
MODIFIER_WORD = re.compile(r'(?<![A-Za-z0-9])(?:[A-Z]{2}|[A-Z][0-9]|[0-9][A-Z])(?![A-Za-z0-9])')
CODE_WORD = re.compile(r'(?<![A-Za-z0-9])(?:[0-9]{4}[0-9FTU]|[A-Z][0-9]{4})(?![A-Za-z0-9])')
EXAMPLE_WORDS = ('for example', 'such as', 'e.g.', 'for instance', 'like ')


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def rebuilt(text: str, swaps) -> str:
    """``text`` with each (anchor, replacement) applied, each anchor asserted to be there exactly once."""
    for anchor, replacement in swaps:
        assert text.count(anchor) == 1, (anchor[:60], text.count(anchor))
        text = text.replace(anchor, replacement, 1)
    return text


def ask_anes(a5=A5) -> str:
    return rebuilt(prompts._ASK, [(RELEASE_SENTENCE, a5)])


def shape_line(key: str) -> str:
    return f'"{key}": {json.dumps(SHAPE)}'


def reader_rebuilt() -> str:
    return rebuilt(prompts.READER_SYSTEM_DX, [
        (DOCUMENT_SENTENCE, A1),
        (prompts._ASK, ask_anes(A5_READER)),
        (prompts._CLAIM, A7),
        (f'\n\n{prompts._INTERPRETATION}\n\n', f'\n\n{prompts._INTERPRETATION}\n\n{A2} {A3} {A4} {A6}\n\n'),
        (f'"document_kind": "{DOCUMENT_KIND_DX}"', f'"document_kind": "{DOCUMENT_KIND_ANES}"'),
        ('"diagnosis_pointers": ["the line of a diagnosis that supports this code, the primary first"]\n    }',
         '"diagnosis_pointers": ["the line of a diagnosis that supports this code, the primary first"],\n'
         f'      {shape_line("anesthesia")}\n    }}'),
        ('\n}\n\nQuestions.', f'\n}}\n\n{A8}\n\nQuestions.'),
        (NEEDS_ANSWER_DX, NEEDS_ANSWER_ANES),
        (ONCE_SENTENCE, ONCE_ANES),
    ])


def checker_rebuilt() -> str:
    return rebuilt(prompts.CHECKER_SYSTEM_DX, [
        (prompts._ASK, ask_anes()),
        (prompts._CLAIM, A7),
        (f'\n\n{prompts._INTERPRETATION}\n\n', f'\n\n{prompts._INTERPRETATION}\n\n{CHECKS}\n\n'),
        ('"correct_diagnosis_pointers": ["the line of a diagnosis that supports this code, the primary first"]\n    }',
         '"correct_diagnosis_pointers": ["the line of a diagnosis that supports this code, the primary first"],\n'
         f'      {shape_line("correct_anesthesia")}\n    }}'),
        ('"diagnosis_pointers": []}', f'"diagnosis_pointers": [], {shape_line("anesthesia")}}}'),
        ('\n}\n\nQuestions.', f'\n}}\n\n{A8_CHECKS}\n\nQuestions.'),
    ])


def shape_of(text: str) -> dict:
    """The JSON shape a text gives, read as JSON: from 'Use this shape:' to the paragraph after it."""
    start = text.index('Use this shape:\n\n') + len('Use this shape:\n\n')
    return json.loads(text[start:text.index('\n}\n\n', start) + 2])


def built_from(source: str):
    """prompts.py's ``source`` executed afresh as a module of its own (never this process's studio.fable.prompts)."""
    module = types.ModuleType('prompts_afresh')
    exec(compile(source, str(SOURCE), 'exec'), module.__dict__)  # noqa: S102 - the module's own source, edited
    return module


class TheTextsAreTheDxTextsRebuiltTests(SimpleTestCase):
    def test_the_reader_s_text_is_the_dx_reader_s_with_exactly_the_plan_s_parts(self):
        self.assertEqual(prompts.READER_SYSTEM_ANES, reader_rebuilt())

    def test_the_checker_s_text_is_the_dx_checker_s_with_exactly_its_checks(self):
        self.assertEqual(prompts.CHECKER_SYSTEM_ANES, checker_rebuilt())

    def test_the_plan_s_words_are_in_each_text_once(self):
        for name, text in (('A1', A1), ('A2', A2), ('A3', A3), ('A4', A4), ('A5', A5_READER), ('A6', A6), ('A7', A7),
                           ('A8', A8)):
            with self.subTest(part=name):
                self.assertEqual(prompts.READER_SYSTEM_ANES.count(text), 1)
        for name, text in (('A1', A1), ('A2', A2), ('A3', A3), ('A4', A4), ('A5', A5), ('A6', A6), ('A7', A7),
                           ('A8', A8)):
            with self.subTest(constant=name):
                self.assertEqual(getattr(prompts, f'_{name}'), text)
        # the checker reads A5 and A7 as the reader does (the shared constants) - A5 with the clause the reader's status
        # meanings carry instead (S2-CLIN-2) - and the base-units sentence alone
        for text, count in ((A5, 1), (A7, 1), (BASE_UNITS, 1), (A1, 0), (A2, 0), (A3, 0), (A4, 0), (A6, 0), (A8, 0),
                            (A5_READER, 0)):
            with self.subTest(checker=text[:40]):
                self.assertEqual(prompts.CHECKER_SYSTEM_ANES.count(text), count)
        self.assertEqual(prompts.READER_SYSTEM_ANES.count(A5), 0)
        self.assertNotIn(BASE_UNITS, prompts.READER_SYSTEM_ANES)  # the reader is never told base units (settlement c)

    def test_the_named_sentences_are_replaced_never_added_to(self):
        for text in (prompts.READER_SYSTEM_ANES, prompts.CHECKER_SYSTEM_ANES):
            with self.subTest(text=text[:40]):
                self.assertNotIn(RELEASE_SENTENCE, text)
                self.assertNotIn(CLAIM_START, text)
                self.assertNotIn('Leave out a service the clinician performed', text)  # all of _CLAIM, A7's place
                self.assertNotIn(ONCE_SENTENCE, text)  # the reader's carries the two-provider exception (ONCE_ANES)
        self.assertNotIn('(a procedure report or visit note)', prompts.READER_SYSTEM_ANES)
        self.assertIn('List each diagnosis once.', prompts.READER_SYSTEM_ANES)  # the diagnoses' order stays
        # A5 stands where the release sentence stood: between the ask and what not to ask - the reader's ending at its
        # question
        for text, a5 in ((prompts.READER_SYSTEM_ANES, A5_READER), (prompts.CHECKER_SYSTEM_ANES, A5)):
            self.assertIn(f"don't decide it yourself. {a5} Don't ask about what the code set", text)

    def test_principle_7_4_11_stays_the_ask_sentence_s_first(self):
        self.assertTrue(prompts._ASK.startswith(ASK_FIRST))
        self.assertTrue(prompts._ASK_ANES.startswith(ASK_FIRST))
        for text, a5 in ((prompts.READER_SYSTEM_ANES, A5_READER), (prompts.CHECKER_SYSTEM_ANES, A5)):
            self.assertTrue(ask_anes(a5).startswith(ASK_FIRST))
            self.assertEqual(text.count(ask_anes(a5)), 1)
            self.assertEqual(text.count(ASK_FIRST), 1)
        self.assertEqual(prompts._ASK_ANES, ask_anes())

    def test_the_new_paragraphs_stand_in_their_places(self):
        reader, checker = prompts.READER_SYSTEM_ANES, prompts.CHECKER_SYSTEM_ANES
        for text, paragraph in ((reader, f'{A2} {A3} {A4} {A6}'), (checker, CHECKS)):
            parts = text.split('\n\n')
            at = parts.index(paragraph)
            self.assertEqual(parts[at - 1], prompts._INTERPRETATION)
            self.assertTrue(parts[at + 1].startswith('Also '))  # the ICD-10-CM paragraph
            self.assertEqual(parts[at - 2], A7)
        for text, paragraph, after in ((reader, A8, 'Questions. Write every question once'),
                                       (checker, A8_CHECKS, "Questions. The first coder's questions are given")):
            parts = text.split('\n\n')
            at = parts.index(paragraph)
            self.assertTrue(parts[at - 1].endswith('\n}'))  # right after the JSON shape
            self.assertTrue(parts[at + 1].startswith(after))


class UnchangedTests(SimpleTestCase):
    def test_the_dx_texts_release_2_s_and_the_shared_constants_are_as_they_were(self):
        for name, digest in UNCHANGED.items():
            with self.subTest(name=name):
                self.assertEqual(sha256(getattr(prompts, name)), digest)

    def test_the_two_texts_are_pinned(self):
        for name, digest in ANESTHESIA_TEXTS.items():
            with self.subTest(name=name):
                self.assertEqual(sha256(getattr(prompts, name)), digest)

    def test_no_other_text_holds_any_of_it(self):
        # D-X-41: release 2's and the DX texts carry no anesthesia word
        for name in ('READER_SYSTEM', 'CHECKER_SYSTEM', 'READER_SYSTEM_DX', 'CHECKER_SYSTEM_DX'):
            with self.subTest(name=name):
                self.assertNotIn('anesthe', getattr(prompts, name).casefold())

    def test_the_listing_keys(self):
        self.assertEqual(prompts.LISTING_KEYS_ANES, prompts.LISTING_KEYS_DX + ('anesthesia',))
        self.assertEqual(prompts.LISTING_KEYS_DX, prompts.LISTING_KEYS + ('diagnosis_pointers',))


class AnchorsAreCheckedAtImportTests(SimpleTestCase):
    def test_anchored_refuses_an_anchor_found_other_than_once(self):
        self.assertEqual(prompts.anchored('a b c', [('b', 'B'), ('c', 'C')]), 'a B C')
        for text, anchor, found in (('a c', 'b', 0), ('a b b', 'b', 2)):
            with self.subTest(text=text), self.assertRaises(AssertionError) as caught:
                prompts.anchored(text, [(anchor, 'B')])
            self.assertIn(f'found {found} times, not once', str(caught.exception))
        # a later anchor is read in the text as the earlier swaps left it
        with self.assertRaises(AssertionError):
            prompts.anchored('a b', [('b', 'c c'), ('c', 'd')])

    def test_the_module_imports_as_it_is(self):
        module = built_from(SOURCE.read_text(encoding='utf-8'))
        self.assertEqual((module.READER_SYSTEM_ANES, module.CHECKER_SYSTEM_ANES),
                         (prompts.READER_SYSTEM_ANES, prompts.CHECKER_SYSTEM_ANES))

    def test_a_dx_text_that_loses_or_repeats_an_anchor_fails_the_import(self):
        source = SOURCE.read_text(encoding='utf-8')

        def edited(literal, old, new):  # ``old`` replaced once in the source of the DX text ``literal``, which runs to
            # the next assignment at the start of a line
            start = source.index(f'\n{literal} = """')
            end = re.compile(r'^[A-Z_]+ = ', re.M).search(source, start + 2).start()
            at = source.index(old, start)
            self.assertLess(at, end)
            return source[:at] + new + source[at + len(old):]
        cases = {
            # the reader's document sentence, rewritten: its anchor lost
            'the document sentence lost': ('READER_SYSTEM_DX', '(a procedure report or visit note)',
                                           '(a procedure report)'),
            # "List each code once." doubled in the reader's status meanings
            'the once sentence doubled': ('READER_SYSTEM_DX', 'List each code once.',
                                          'List each code once. List each code once.'),
            # the checker's missed code without its pointers' anchor
            'the missed code anchor lost': ('CHECKER_SYSTEM_DX', '"diagnosis_pointers": []}', '"diagnosis_pointers": [ ]}'),
            # the claim paragraph written twice in the checker
            'the checker\'s claim doubled': ('CHECKER_SYSTEM_DX', '""" + _CLAIM + """',
                                              '""" + _CLAIM + """\n\n""" + _CLAIM + """'),
            # S2's clinical refutation's anchors in the reader: the needs_answer meaning's end, rewritten (S2-CLIN-2),
            # and the document_kind example, written twice
            'the needs_answer meaning\'s end lost': ('READER_SYSTEM_DX', 'nothing to add; the questions',
                                                     'nothing to add: the questions'),
            'the document_kind example doubled': (
                'READER_SYSTEM_DX', '"document_kind": "short description, for example \'EGD and colonoscopy procedure '
                                    'report\'",',
                '"document_kind": "short description, for example \'EGD and colonoscopy procedure report\'", "kind": '
                '"short description, for example \'EGD and colonoscopy procedure report\'",'),
        }
        for name, (literal, old, new) in cases.items():
            with self.subTest(case=name):
                changed = edited(literal, old, new)
                self.assertNotEqual(changed, source)
                with self.assertRaises(AssertionError) as caught:
                    built_from(changed)
                self.assertIn('the anesthesia texts are built on', str(caught.exception))


class OutputContractTests(SimpleTestCase):
    def test_the_contract_s_values_are_the_plan_s(self):
        self.assertEqual(list(prompts.ANESTHESIA_FIELDS), FIELDS)
        self.assertEqual(' | '.join(prompts.ANESTHESIA_KINDS), SHAPE['kind'])
        self.assertEqual(f'{PROVIDER_ROLE}: ' + ' | '.join(prompts.ANESTHESIA_PROVIDERS), SHAPE['provider'])
        self.assertEqual(' | '.join(prompts.ANESTHETIC_MODES), SHAPE['mode'])
        self.assertEqual((prompts.ANESTHESIA_BLOCK, prompts.CORRECT_ANESTHESIA), ('anesthesia', 'correct_anesthesia'))

    def test_each_reader_code_carries_the_block_in_its_shape(self):
        shape = shape_of(prompts.READER_SYSTEM_ANES)
        (code,) = shape['codes']
        self.assertEqual(list(code['anesthesia']), FIELDS)
        self.assertEqual(code['anesthesia'], SHAPE)
        # and the DX reader's shape is its own, with no block
        self.assertNotIn('anesthesia', shape_of(prompts.READER_SYSTEM_DX)['codes'][0])
        self.assertEqual({key: value for key, value in code.items() if key != 'anesthesia'},
                         shape_of(prompts.READER_SYSTEM_DX)['codes'][0])

    def test_each_review_carries_correct_anesthesia_and_each_missed_code_the_block(self):
        shape = shape_of(prompts.CHECKER_SYSTEM_ANES)
        (review,), (missed,) = shape['reviews'], shape['missed_codes']
        self.assertEqual(review['correct_anesthesia'], SHAPE)
        self.assertEqual(missed['anesthesia'], SHAPE)
        self.assertNotIn('anesthesia', review)
        self.assertNotIn('correct_anesthesia', missed)
        dx = shape_of(prompts.CHECKER_SYSTEM_DX)
        self.assertEqual({key: value for key, value in review.items() if key != 'correct_anesthesia'}, dx['reviews'][0])
        self.assertEqual({key: value for key, value in missed.items() if key != 'anesthesia'}, dx['missed_codes'][0])
        for key in ('diagnosis_reviews', 'missed_diagnoses', 'questions'):
            self.assertEqual(shape[key], dx[key])


class HouseStyleTests(SimpleTestCase):
    def new_words(self) -> dict:
        """What this step wrote in its own words: the checker's checks (but the plan's base-units sentence), its A8,
        and the shape's values; and the sentences S2's clinical refutation wrote in the reader."""
        return {'checks': CHECKS.replace(BASE_UNITS, ''), 'A8 checks': A8_CHECKS, 'shape': json.dumps(SHAPE),
                'needs_answer': NEEDS_ANSWER_ANES, 'once': ONCE_ANES, 'document_kind': DOCUMENT_KIND_ANES}

    def test_no_sentence_this_step_wrote_names_a_modifier_a_code_or_an_example(self):
        for name, text in self.new_words().items():
            with self.subTest(part=name):
                # the shape's two-capital words are its formats' (HH:MM, YYYY-MM-DD), never a modifier
                self.assertEqual(set(MODIFIER_WORD.findall(text)) - ({'HH', 'MM', 'DD'} if name == 'shape' else set()),
                                 set())
                self.assertEqual(CODE_WORD.findall(text), [])
                for words in EXAMPLE_WORDS:
                    self.assertNotIn(words, text)

    def test_the_plan_s_words_name_no_modifier_or_code_and_a3_alone_gives_an_example(self):
        for name, text in (('A1', A1), ('A2', A2), ('A3', A3), ('A4', A4), ('A5', A5), ('A5 reader', A5_READER),
                           ('A6', A6), ('A7', A7), ('A8', A8), ('base units', BASE_UNITS)):
            with self.subTest(part=name):
                self.assertEqual(MODIFIER_WORD.findall(text), [])
                self.assertEqual(CODE_WORD.findall(text), [])
                examples = [words for words in EXAMPLE_WORDS if words in text]
                self.assertEqual(examples, ['such as'] if name == 'A3' else [])


def block_shapes(text: str) -> list:
    """Each anesthesia block a text's JSON shape gives: the reader's code's, or the checker's review's correct_anesthesia
    and its missed code's anesthesia."""
    shape = shape_of(text)
    if 'codes' in shape:
        return [shape['codes'][0]['anesthesia']]
    return [shape['reviews'][0]['correct_anesthesia'], shape['missed_codes'][0]['anesthesia']]


class RefutationRepairTests(SimpleTestCase):
    """S2's clinical refutation, one test a repair, each on the texts as sent: each fails on S2's texts (the fails-before
    run) and on the mutation that puts its defect back."""

    def test_s2_clin_2_the_reader_gives_the_direction_facts_order_once_in_its_status_meanings(self):
        reader, checker = prompts.READER_SYSTEM_ANES, prompts.CHECKER_SYSTEM_ANES
        # the needs_answer meaning carries A5's exception, in the status meanings' paragraph, after ready's
        self.assertEqual(reader.count(NEEDS_ANSWER_ANES), 1)
        self.assertNotIn(NEEDS_ANSWER_DX, reader)
        (paragraph,) = [part for part in reader.split('\n\n') if part.startswith('Status meanings. ')]
        self.assertIn(f'and a human coder can approve it. {NEEDS_ANSWER_ANES} "not_supported": ', paragraph)
        # said once: the reader's A5 ends at its question, so no other sentence orders a line's status for them
        self.assertEqual(reader.count('until the office answers'), 1)
        self.assertNotIn(A5_ORDER, reader)
        self.assertIn("ask them in one question. Don't ask about what the code set", reader)
        # in the reader alone: the DX reader's meaning as it was, and the checker - no status meanings - keeps A5's clause
        self.assertEqual(prompts.READER_SYSTEM_DX.count(NEEDS_ANSWER_DX), 1)
        self.assertNotIn('Status meanings.', checker)
        self.assertEqual(checker.count(A5_ORDER), 1)

    def test_s2_clin_3_the_provider_is_the_role_the_record_names_and_no_sentence_forbids_it(self):
        reader, checker = prompts.READER_SYSTEM_ANES, prompts.CHECKER_SYSTEM_ANES
        # A1 and the checker's agree sentence: the role of the clinician the line is for, as the record names them
        self.assertIn('the anesthetic, its times and the role of the clinician each line is for, as the record names '
                      'them.', reader)
        self.assertIn('Agree with an anesthesia code only when the anesthesia record supports it and its details: the '
                      'anesthetic, its times and the role of the clinician the line is for, as the record names them;',
                      checker)
        # the checker disputes a pricing modifier resting on the direction facts the office has not answered, never a
        # role the record names; no sentence calls reading a provider from the record a fault
        self.assertIn('Disagree with a pricing modifier that rests on facts the office has not answered - who '
                      'personally performed, directed or supervised the anesthesia, the most cases directed at once '
                      'across all patients and payers, or whether every condition of medical direction was met - and '
                      'with a line that depends on them and is ready before the office answers, never with the role of '
                      'the clinician a line is for, as the record names them;', checker)
        for text in (reader, checker):
            with self.subTest(text=text[:40]):
                self.assertNotIn('reads from the record who personally performed', text)
                self.assertNotIn('its provider', text)
                # the direction facts stay the office's answers, never read from the record (ruling R3 (e))
                self.assertEqual(text.count('never read these from the record, even when it seems to say'), 1)
                # each shape's provider: that role, its values the contract's, the assistant's written out
                for block in block_shapes(text):
                    self.assertEqual(block['provider'], f'{PROVIDER_ROLE}: {PROVIDER_VALUES}')
                self.assertEqual(re.findall(r'(?<![A-Za-z_])aa(?![A-Za-z_])', text), [])
        self.assertEqual(prompts.ANESTHESIA_PROVIDERS, tuple(PROVIDER_VALUES.split(' | ')))

    def test_s2_clin_4_both_shapes_give_minutes_as_a_number(self):
        for text in (prompts.READER_SYSTEM_ANES, prompts.CHECKER_SYSTEM_ANES):
            with self.subTest(text=text[:40]):
                for block in block_shapes(text):
                    self.assertIs(type(block['minutes']), int)  # unquoted, as the DX shape writes "units": 1
                    self.assertEqual(block['minutes'], shape_of(prompts.READER_SYSTEM_DX)['codes'][0]['units'])
                self.assertNotIn('"minutes": "', text)

    def test_s2_clin_5_a1_takes_the_anesthesia_code_and_its_details_alone_from_the_record(self):
        reader = prompts.READER_SYSTEM_ANES
        self.assertIn('Take the anesthesia code and its details only from the anesthesia record: ', reader)
        self.assertNotIn('Code only from the anesthesia record', reader)
        # the diagnosis rules stay as they are: each text's ICD-10-CM paragraph is its DX text's, the first-listed rule
        # among them
        for text, dx in ((reader, prompts.READER_SYSTEM_DX), (prompts.CHECKER_SYSTEM_ANES, prompts.CHECKER_SYSTEM_DX)):
            with self.subTest(text=text[:40]):
                (paragraph,) = [part for part in text.split('\n\n') if part.startswith('Also ')]
                self.assertEqual([part for part in dx.split('\n\n') if part.startswith('Also ')], [paragraph])
                self.assertEqual(paragraph.count('for a procedure, its reason, or the confirmed postoperative diagnosis '
                                                 'when it differs'), 1)

    def test_one_sentence_lists_each_code_once_with_the_two_provider_exception(self):
        # the lead's decision on S2's own deviation: one sentence carries both, where the DX reader's "List each code
        # once." stands, and A5 no longer says it - no rule said twice, in either text
        reader, checker = prompts.READER_SYSTEM_ANES, prompts.CHECKER_SYSTEM_ANES
        self.assertEqual(reader.count(ONCE_ANES), 1)
        self.assertIn(f'list only close calls, with the reason. {ONCE_ANES} The same meanings hold for each diagnosis.',
                      reader)
        self.assertEqual(reader.count('once for each'), 1)
        self.assertEqual(checker.count('once for each'), 1)  # its checks' own
        for text in (reader, checker):
            self.assertNotIn('When two anesthesia providers each bill the anesthetic', text)

    def test_the_reader_s_document_kind_gives_no_example(self):
        reader = prompts.READER_SYSTEM_ANES
        self.assertEqual(shape_of(reader)['document_kind'], DOCUMENT_KIND_ANES)
        self.assertNotIn('EGD', reader)
        self.assertNotIn('for example', reader)
        self.assertEqual(shape_of(prompts.READER_SYSTEM_DX)['document_kind'], DOCUMENT_KIND_DX)  # the DX reader's stays
