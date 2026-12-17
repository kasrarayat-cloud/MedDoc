"""Ruling R1 (the owner's D960; the anesthesia build's S2, its plan's sections 4 and 5): the reader's and the checker's
anesthesia texts, READER_SYSTEM_ANES and CHECKER_SYSTEM_ANES (studio/fable/prompts.py).

- Each is the matching DX text rebuilt by checked replacement, rebuilt here again from the DX text with the plan's own
  words - A1-A8 and the base-units sentence, written below as literals taken from the plan, character for character -
  and the checker's checks, pinned here as words: equal, so every DX sentence the plan does not name is kept in its
  place, and nothing else was added.
- The shared sentences the plan names are replaced, never added to: the reader's document sentence by A1; _ASK's
  release sentence by A5 (so there are never two opposite orders), principle 7.4.11 staying _ASK's first sentence; _CLAIM
  by A7; and the reader's "List each code once." by A5's last sentence, the once-for-each-provider order - taken out of
  the status meanings, so no text holds both.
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

# The plan's words (BUILD-PLAN-v1.md, section 4), character for character
A1 = ('You will receive one document as the original file: an anesthesia record, sometimes with the note of the '
      'procedure it was for. Code only from the anesthesia record: the anesthetic, its times and its provider. A '
      'procedure note alone, or a record of sedation given by the doctor doing the procedure, is not one: list no '
      'anesthesia code from it, and say in documentation_problems what is missing.')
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
      'office answers. When two anesthesia providers each bill the anesthetic, list the code once for each, on '
      'lines of their own.')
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

# the checker's checks - A1-A6 rewritten as checks, then the plan's base-units sentence - and its A8, pinned as words
CHECKS = (
    "Agree with an anesthesia code only when the anesthesia record supports it: the anesthetic, its times and its "
    "provider; a procedure note alone, or a record of sedation given by the doctor doing the procedure, supports none. "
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
    "it, or that it depends on the payer. Disagree with a line that reads from the record who personally performed, "
    "directed or supervised the anesthesia, the most cases directed at once across all patients and payers, or whether "
    "every condition of medical direction was met, and with a line that depends on them and is ready before the office "
    "answers; when two anesthesia providers each bill the anesthetic, the code is listed once for each, on lines of "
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
# principle 7.4.11, "output a question, not a default": _ASK's first sentence, kept
ASK_FIRST = ("If a code, its units or modifiers, a diagnosis, or whether to bill a service depends on a fact the note "
             "leaves missing, unclear or contradictory, on the doctor's own judgment, or on a payer or practice rule "
             "you don't know, ask the doctor's office in plain words; don't decide it yourself.")
# the block's fields and values (the plan's section 5), written out here so the module's tuples are checked against them
FIELDS = ['kind', 'provider', 'add_on_to', 'date', 'segments', 'minutes', 'physical_status', 'mode', 'procedure']
SHAPE = {'kind': 'time | no_time | qualifying | separate',
         'provider': 'anesthesiologist | crna | aa | resident | student | not_documented',
         'add_on_to': 'L<n> or null', 'date': 'YYYY-MM-DD or null', 'segments': [{'start': 'HH:MM', 'stop': 'HH:MM'}],
         'minutes': 'whole number or null', 'physical_status': 'as written, or null',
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
# the two texts anesthesia@1 sends, pinned: a change to either is a change of mode (anesthesia@2, ruling R1)
ANESTHESIA_TEXTS = {
    'READER_SYSTEM_ANES': 'b32549beafb32f055c1f14e448d782923b60b41226a725fb99727d9dc112bd02',
    'CHECKER_SYSTEM_ANES': '8cfdf1230e8429aef82f1ebd0017fe6bd427eef6d3646f27040b68c982d5ba15',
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


def ask_anes() -> str:
    return rebuilt(prompts._ASK, [(RELEASE_SENTENCE, A5)])


def shape_line(key: str) -> str:
    return f'"{key}": {json.dumps(SHAPE)}'


def reader_rebuilt() -> str:
    return rebuilt(prompts.READER_SYSTEM_DX, [
        (DOCUMENT_SENTENCE, A1),
        (prompts._ASK, ask_anes()),
        (prompts._CLAIM, A7),
        (f'\n\n{prompts._INTERPRETATION}\n\n', f'\n\n{prompts._INTERPRETATION}\n\n{A2} {A3} {A4} {A6}\n\n'),
        ('"diagnosis_pointers": ["the line of a diagnosis that supports this code, the primary first"]\n    }',
         '"diagnosis_pointers": ["the line of a diagnosis that supports this code, the primary first"],\n'
         f'      {shape_line("anesthesia")}\n    }}'),
        ('\n}\n\nQuestions.', f'\n}}\n\n{A8}\n\nQuestions.'),
        (f' {ONCE_SENTENCE}', ''),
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
        for name, text in (('A1', A1), ('A2', A2), ('A3', A3), ('A4', A4), ('A5', A5), ('A6', A6), ('A7', A7),
                           ('A8', A8)):
            with self.subTest(part=name):
                self.assertEqual(prompts.READER_SYSTEM_ANES.count(text), 1)
                self.assertEqual(getattr(prompts, f'_{name}'), text)
        # the checker reads A5 and A7 as the reader does (the shared constants), and the base-units sentence alone
        for text, count in ((A5, 1), (A7, 1), (BASE_UNITS, 1), (A1, 0), (A2, 0), (A3, 0), (A4, 0), (A6, 0), (A8, 0)):
            with self.subTest(checker=text[:40]):
                self.assertEqual(prompts.CHECKER_SYSTEM_ANES.count(text), count)
        self.assertNotIn(BASE_UNITS, prompts.READER_SYSTEM_ANES)  # the reader is never told base units (settlement c)

    def test_the_named_sentences_are_replaced_never_added_to(self):
        for text in (prompts.READER_SYSTEM_ANES, prompts.CHECKER_SYSTEM_ANES):
            with self.subTest(text=text[:40]):
                self.assertNotIn(RELEASE_SENTENCE, text)
                self.assertNotIn(CLAIM_START, text)
                self.assertNotIn('Leave out a service the clinician performed', text)  # all of _CLAIM, A7's place
                self.assertNotIn(ONCE_SENTENCE, text)  # the once-for-each-provider order (A5) alone
        self.assertNotIn('(a procedure report or visit note)', prompts.READER_SYSTEM_ANES)
        self.assertIn('List each diagnosis once.', prompts.READER_SYSTEM_ANES)  # the diagnoses' order stays
        # A5 stands where the release sentence stood: between the ask and what not to ask
        for text in (prompts.READER_SYSTEM_ANES, prompts.CHECKER_SYSTEM_ANES):
            self.assertIn(f"don't decide it yourself. {A5} Don't ask about what the code set", text)

    def test_principle_7_4_11_stays_the_ask_sentence_s_first(self):
        self.assertTrue(prompts._ASK.startswith(ASK_FIRST))
        self.assertTrue(prompts._ASK_ANES.startswith(ASK_FIRST))
        for text in (prompts.READER_SYSTEM_ANES, prompts.CHECKER_SYSTEM_ANES):
            self.assertEqual(text.count(prompts._ASK_ANES), 1)
            self.assertEqual(text.count(ASK_FIRST), 1)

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
        self.assertEqual(' | '.join(prompts.ANESTHESIA_PROVIDERS), SHAPE['provider'])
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
        and the shape's values."""
        return {'checks': CHECKS.replace(BASE_UNITS, ''), 'A8 checks': A8_CHECKS, 'shape': json.dumps(SHAPE)}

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
        for name, text in (('A1', A1), ('A2', A2), ('A3', A3), ('A4', A4), ('A5', A5), ('A6', A6), ('A7', A7),
                           ('A8', A8), ('base units', BASE_UNITS)):
            with self.subTest(part=name):
                self.assertEqual(MODIFIER_WORD.findall(text), [])
                self.assertEqual(CODE_WORD.findall(text), [])
                examples = [words for words in EXAMPLE_WORDS if words in text]
                self.assertEqual(examples, ['such as'] if name == 'A3' else [])
