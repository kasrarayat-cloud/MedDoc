"""The section-word sentence (2026-12-19; the lead's D1129, after the anesthesia texts' D1060): the general DX texts
name the words the shared section reader takes for a section marker's, and tell both reads never to begin a line with
one.

The defect. The shared section reader (studio.fable.result, D-X-83) fails closed, and stays as strict as it is (by
decision: nothing here loosens it). It reads a line of an answer that begins with a section marker's word - in any
letter case, after any mark - as marker-like, and a marker-like line that is no marker of the answer's own leaves the
round's diagnosis sections unread: every D and E line goes to a person with SECTIONS_UNREAD. Eyes pair E1's checker
wrote "- **Diagnosis:** D1 is the reason for the surgery and is the primary pointer." (D1129: a right diagnosis held),
as anesthesia pair A's checker had written "- **Line role and form:** ..." (D1060). The general DX texts - the ones
every live category is sent - named no such word.

The fix (studio/fable/prompts.py, _MARKER_WORDS_SENTENCE): one sentence in both DX texts, right after the sentence that
forbids a heading inside a section, in the paragraph about the analysis: before the final JSON, no line, bullet, label
or heading begins with a section marker's word - the seven, read from the marker constants -, with a longer word that
begins with one of them, or with "Diagnosis" (the reader's DX written out), in any letter case, even after a dash, a
number, a list letter, a bullet, emphasis or any other mark, unless the line is that marker itself. In no other text:
release 2's texts stay byte for byte (D-X-41; a round coded with ICD-10 off is never read by the fail-closed reader),
and the answer step's and the specialty check's texts are their own.

- TheWordsAreTheReadersTests: the sentence names exactly the reader's words - result._SECTION_WORDS (built from the
  same marker constants) and the word of the reader's written-out branch, both read from result.py at test time - each
  once, in the order the texts introduce the markers, "Diagnosis" last; the list is written once, in no string of
  prompts.py; and each named word, leading a line in the shapes the kept sightings had, is one the reader takes for a
  marker, the same line led by an ordinary word one it does not.
- TheSentenceTests: its decided words, character for character; its parts; no code, digit or example - the marker word
  DX, which has a modifier's shape and is none, aside -, and no question.
- TheTextsTests: both DX texts hold it once, from its constant, right after the heading rule and before the final
  JSON's instruction; each is release 4.1's text (main 2a9ff087's, by its sha256) with exactly that sentence; release
  2's texts, the answer step's and the specialty check's hold none of it, and no module but prompts.py holds its words.
- TheRoundsAreToldItTests: through the shipped job path, a round coded with ICD-10 on or checker in every category
  (provision.SPECIALTIES read at run time, and the synthetic category) sends both reads the DX texts holding it; a round
  coded with ICD-10 off, or out of the features' scope, release 2's texts without it.
- TheReaderIsUnchangedTests: the two kept sightings still leave a round's diagnosis sections unread - the reader
  still fails closed on them; the text is what changes - and each, rewritten to obey the sentence, reads exactly
  (that each sighting is a line the sentence forbids, and its rewrite one it does not, is
  TheWordsAreTheReadersTests'). It holds the reader on those two lines only: a reader loosened elsewhere (the
  longer-word branch of result._SECTION_LIKE, for one) passes it, and is caught by TheWordsAreTheReadersTests
  and by result.py's blob pin (tests/test_request_identity.py).

Failing first: on main 2a9ff087's prompts.py (these tests in place) 15 of these 16 tests fail - the constant and the
sentence are absent -, as do tests/test_r3_dx_prompts.py's five that hold today's texts to the sentence;
TheReaderIsUnchangedTests passes there, as it must (the reader is the same). Each check here was killed by a mutation of
its own (the sentence out of either text, a word left out or one the reader does not take, the scope, the letter case,
the leads or the longer-word clause out, the sentence in release 2's text or after the JSON's instruction, the list
written as literals, its words in another module, another word of a text moved, an example added, the reader loosened),
each restored sha256-equal. Synthetic text only; nothing reaches the network.

The merge of main's release 4.7 into the anesthesia build (2026-12-20; the lead's D1180, on D1153's CLIN-2): an
anesthesia practice's round is sent the anesthesia texts (ruling R1), which are built on the DX texts and keep their
own principle (A8's, the rulings' Clarifications 4 to 7) - so they leave this sentence out, deliberately
(prompts._GENERAL_SECTION_WORDS, the sentence itself, kept to take it out of each). TheRoundsAreToldItTests holds an
anesthesia practice's rounds to those texts, its own principle once in each and this sentence in neither;
TheTextsTests names the anesthesia build's own constants that speak of a section marker's word
(ANESTHESIA_HOLDING), none holding this sentence, and its fifth repair's words (prompts._SECTION_LEADS_NAMED) as the
one other literal holding "a longer word that begins with one of them" - so a copy of this sentence anywhere still
fails here. Nothing else here moved: every DX text, release 2's, the reader and the constants are release 4.7's."""
import ast
import hashlib
import inspect
import re
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase, override_settings

from studio.fable import answers
from studio.fable import prompts
from studio.fable import result
from studio.fable import specialty
from tests import test_r3_dx_job as dxjob
from tests.support import coding as f
from tests.support import rounds as r
from tests.test_r3_dx_prompts import (CHECKER_INSERTED_R41, CHECKER_NO_HEADING, CHECKER_REPLACED,
                                      CHECKER_SYSTEM_DX_R41_SHA256, READER_INSERTED_R41, READER_NO_HEADING,
                                      READER_REPLACED, READER_SYSTEM_DX_R41_SHA256, READER_SYSTEM_SHA256,
                                      SECTION_WORDS, codes_or_digits, literals_holding, names_in, rebuilt)

DX_TEXTS = ('READER_SYSTEM_DX', 'CHECKER_SYSTEM_DX')
CHECKER_SYSTEM_SHA256 = 'cdad57a0e6b460ae30fb83a83da8fc87ddd994a135ceb0ec0f62e23a5349185a'  # release 2's, as sent
# the instruction that follows the sentence in both DX texts: the final JSON's
THEN_THE_JSON = ' Then end your reply with the final result as one JSON object in a ```json fenced block.'
# the merge of main's release 4.7 into the anesthesia build (the lead's D1180): the anesthesia build's texts and the
# pieces they are built from (studio/fable/prompts.py's anesthesia section), each naming the section markers' words in
# its own principle - A8's, the rulings' Clarifications 4 to 7 - and none holding this sentence
ANESTHESIA_HOLDING = ('CHECKER_SYSTEM_ANES', 'READER_SYSTEM_ANES', '_A8', '_A8_CHECKS', '_A8_CHECKS_SENT', '_A8_CHECKS_WORDS',
                      '_A8_CHECKS_WORDS_ANALYSIS', '_A8_CHECKS_WORDS_LED', '_A8_CHECKS_WORDS_LONGER',
                      '_A8_CHECKS_WORDS_PRINCIPLE', '_A8_SENT', '_A8_WORDS', '_A8_WORDS_ANALYSIS', '_A8_WORDS_LED',
                      '_A8_WORDS_LONGER', '_A8_WORDS_PRINCIPLE', '_SECTION_LEADS_NAMED', '_SECTION_PRINCIPLE',
                      '_SECTION_PRINCIPLE_ANALYSIS', '_SECTION_PRINCIPLE_LONGER', '_SECTION_WORD', '_SECTION_WORDS_LED',
                      '_SECTION_WORDS_NAMED')
# the kept sightings (synthetic probe documents): eyes pair E1's e1 checker (D1129) and anesthesia pair A's c1t answered
# round's checker (D1060) - each a line the reader takes for a marker that is no marker - and each rewritten to obey
SIGHTINGS = {
    'eyes e1 (D1129)': ('- **Diagnosis:** D1 is the reason for the surgery and is the primary pointer.',
                        '- The diagnosis D1 is the reason for the surgery and is the primary pointer.'),
    'anesthesia A c1t (D1060)': ('- **Line role and form:** the line is for the anesthesiologist, as the record '
                                 'names her.',
                                 "- The line's role and form: the line is for the anesthesiologist, as the record "
                                 'names her.'),
}
# a line's lead forms the sentence names ("even after a dash, a number, a list letter, a bullet, emphasis or any
# other mark"), each before the word, then the rest of a label: each is marker-like with a named word, never with an
# ordinary one
LEADS = ('{}', '- **{}:**', '* {} -', '1. {}:', 'a) {}:', '> _{}_:', '### {}')


def named_words(sentence):
    """The words ``sentence`` names: the list between "word - " and " -," (", " and " or " apart), then each word in
    double quotes after it."""
    found = re.search(r"section marker's word - (.*?) -, (.*)$", sentence)
    words = re.split(r', | or ', found.group(1))
    return words + re.findall(r'"([A-Za-z]+)"', found.group(2))


def readers_words():
    """The words the shared section reader takes for a section marker's, read from result.py itself: its section words
    (result._SECTION_WORDS) and the word of its written-out branch - every plain word its marker-like pattern spells
    in a case-insensitive group of its own - as written there."""
    spelled = re.findall(r'\(\?i:([A-Za-z]+)\)', result._SECTION_LIKE.pattern)
    return list(result._SECTION_WORDS) + spelled


# a list letter and its mark at the start of a line ("a)", "B.", "iv)", "(c)"), after any other marks
LIST_LETTER = re.compile(r'[^A-Za-z]*(?:[A-Za-z]{1,4}[.)\]]|(?:[A-Za-z]|[IVXLCDMivxlcdm]{2,8})[.):\]>])')
WORD = re.compile(r'[^A-Za-z]*([A-Za-z]+)')


def first_words(line):
    """The words a line begins with as the sentence reads it, the reader's fold applied (emphasis and markup out): its
    first word of ASCII letters after any marks, and - when that word is a list letter with its mark - the next one."""
    folded = result._section_folded(line)
    words = [found.group(1) for found in (WORD.match(folded),) if found]
    lead = LIST_LETTER.match(folded)
    if lead:
        words += [found.group(1) for found in (WORD.match(folded, lead.end()),) if found]
    return words


def forbidden_by_the_sentence(line):
    """Whether the sentence, read literally, forbids ``line``: a word it begins with (first_words) begins with one of
    the seven marker words, or is "Diagnosis", in any letter case."""
    return any(word.casefold().startswith(marker.casefold()) for word in first_words(line)
               for marker in prompts._MARKER_WORDS) or any(
        word.casefold() == prompts._MARKER_DIAGNOSIS.casefold() for word in first_words(line))


def code_literals_holding(words):
    """How many string literals of prompts.py's source hold ``words``, its module docstring (which describes the
    sentence) aside - adjacent literals joined, as Python joins them: one, the constant's own, when no text carries a
    copy of the sentence's words."""
    tree = ast.parse(inspect.getsource(prompts))
    docstring = tree.body[0].value if isinstance(tree.body[0], ast.Expr) else None
    return sum(isinstance(node, ast.Constant) and isinstance(node.value, str) and words in node.value
               and node is not docstring for node in ast.walk(tree))


def release_41(name):
    """Release 4.1's DX text ``name`` - main 2a9ff087's, what live sends since release 4.1's install - rebuilt from
    release 2's with release 4.1's parts (tests/test_r3_dx_prompts.py)."""
    parts = {'READER_SYSTEM_DX': (prompts.READER_SYSTEM, READER_REPLACED, READER_INSERTED_R41),
             'CHECKER_SYSTEM_DX': (prompts.CHECKER_SYSTEM, CHECKER_REPLACED, CHECKER_INSERTED_R41)}[name]
    return rebuilt(*parts, AssertionError)


class TheWordsAreTheReadersTests(SimpleTestCase):
    def test_the_sentence_names_exactly_the_reader_s_words_each_once(self):
        named = named_words(prompts._MARKER_WORDS_SENTENCE)
        readers = readers_words()
        self.assertEqual(len(readers), 8)  # seven section words and one written-out word: the reading reads them all
        self.assertEqual(sorted(word.casefold() for word in named), sorted(word.casefold() for word in readers))
        self.assertEqual(len(set(word.casefold() for word in named)), len(named))  # each once
        # release 2's narrower reading (citations' _MARKER_LIKE) names none the sentence does not
        self.assertLessEqual({'line', 'review', 'missed'}, {word.casefold() for word in named})

    def test_the_words_are_the_marker_constants_in_the_order_the_texts_introduce_them_and_diagnosis_last(self):
        self.assertEqual(prompts._MARKER_WORDS, (prompts.READER_MARK, prompts.DX_MARK, prompts.CHECKER_MARK,
                                                 prompts.MISSED_MARK, prompts.DX_REVIEW_MARK, prompts.DX_MISSED_MARK,
                                                 prompts.END_MARK))
        self.assertEqual(named_words(prompts._MARKER_WORDS_SENTENCE),
                         list(prompts._MARKER_WORDS) + [prompts._MARKER_DIAGNOSIS])
        self.assertEqual(set(prompts._MARKER_WORDS), set(result._SECTION_WORDS))  # one source: the same constants
        for text in DX_TEXTS:  # the order the markers appear in the texts' own marker formats
            places = [getattr(prompts, text).find(f'`{word} ') for word in prompts._MARKER_WORDS[:-1]]
            with self.subTest(text=text):
                self.assertEqual([place for place in places if place >= 0],
                                 sorted(place for place in places if place >= 0))

    def test_the_list_is_read_from_the_constants_and_written_nowhere_else(self):
        self.assertIn('_MARKER_WORDS', names_in('_MARKER_WORDS_SENTENCE'))
        self.assertIn('_MARKER_DIAGNOSIS', names_in('_MARKER_WORDS_SENTENCE'))
        self.assertEqual(names_in('_MARKER_WORDS'), ['READER_MARK', 'DX_MARK', 'CHECKER_MARK', 'MISSED_MARK',
                                                     'DX_REVIEW_MARK', 'DX_MISSED_MARK', 'END_MARK'])
        self.assertEqual(code_literals_holding('LINE, DX, REVIEW'), 0)
        self.assertEqual(code_literals_holding('DXREVIEW, DXMISSED'), 0)
        self.assertEqual(literals_holding('LINE, DX, REVIEW'), 0)  # the docstring writes no list either

    def test_each_named_word_leading_a_line_is_one_the_reader_takes_for_a_marker_and_an_ordinary_word_is_not(self):
        for word in named_words(prompts._MARKER_WORDS_SENTENCE):
            for spelled in (word, word.lower(), word.capitalize()):
                for lead in LEADS:
                    tail = ' D1 is the primary pointer.' if word == prompts._MARKER_DIAGNOSIS else ' role: as written.'
                    line = lead.format(spelled) + tail
                    with self.subTest(line=line):
                        self.assertIsNotNone(result._section_like_at(line))
                        self.assertTrue(forbidden_by_the_sentence(line))
                        ordinary = lead.format('Role') + tail
                        self.assertIsNone(result._section_like_at(ordinary))
                        self.assertFalse(forbidden_by_the_sentence(ordinary))

    def test_each_kept_sighting_is_a_line_the_sentence_forbids_and_its_rewrite_one_it_does_not(self):
        for name, (seen, obeying) in SIGHTINGS.items():
            with self.subTest(name=name):
                self.assertTrue(forbidden_by_the_sentence(seen))
                self.assertFalse(forbidden_by_the_sentence(obeying))

    def test_a_longer_word_that_begins_with_a_marker_word_is_named_and_the_reader_takes_it_with_a_label(self):
        # the reader's longer-word branch: such a word, then a line label - the sentence names the word whatever follows
        for line in ('Reviewed L1 against the note.', 'Lines L1 and L2 are one service.', '- **Ending** D1: none.',
                     'DXA L2 to L4 is read.', 'Ended L1 at the closure.'):
            with self.subTest(line=line):
                self.assertIsNotNone(result._section_like_at(line))
                self.assertTrue(forbidden_by_the_sentence(line))


class TheSentenceTests(SimpleTestCase):
    def test_the_constants_are_the_decided_words(self):
        self.assertEqual(prompts._MARKER_WORDS_SENTENCE, SECTION_WORDS)
        self.assertEqual(prompts._MARKER_DIAGNOSIS, 'Diagnosis')
        self.assertEqual(prompts._MARKER_WORDS, ('LINE', 'DX', 'REVIEW', 'MISSED', 'DXREVIEW', 'DXMISSED', 'END'))

    def test_its_parts(self):
        sentence = prompts._MARKER_WORDS_SENTENCE
        # its reach: every line before the final JSON - the overview and the lines after END too, which the reader
        # reads - and never the JSON's own keys ("missed_codes", "diagnoses", "diagnosis_reviews" ...)
        self.assertTrue(sentence.startswith('Before the final JSON, no line, bullet, label or heading may begin with '))
        for part in ("a section marker's word - LINE, DX, REVIEW, MISSED, DXREVIEW, DXMISSED or END -",
                     'with a longer word that begins with one of them', 'or with "Diagnosis"', 'in any letter case',
                     'even after a dash, a number, a list letter, a bullet, emphasis or any other mark',
                     'unless the line is that marker itself.'):
            with self.subTest(part=part):
                self.assertEqual(sentence.count(part), 1)
        self.assertEqual(len(re.findall(r'(?<=[.?!]) ', sentence)), 0)  # one sentence

    def test_it_names_no_code_holds_no_digit_gives_no_example_and_asks_nothing(self):
        sentence = prompts._MARKER_WORDS_SENTENCE
        self.assertEqual(codes_or_digits(sentence), [prompts.DX_MARK])  # the marker word DX: a modifier's shape, none
        for words in ('for example', 'e.g.', 'such as', 'like '):
            self.assertNotIn(words, sentence)
        self.assertNotIn('?', sentence)
        for word in ('ask', 'question'):
            self.assertNotIn(word, sentence.lower())


class TheTextsTests(SimpleTestCase):
    maxDiff = None

    def test_both_dx_texts_hold_it_once_from_its_constant_after_the_heading_rule_before_the_json(self):
        for name, no_heading in (('READER_SYSTEM_DX', READER_NO_HEADING), ('CHECKER_SYSTEM_DX', CHECKER_NO_HEADING)):
            text = getattr(prompts, name)
            with self.subTest(name=name):
                self.assertIn('_MARKER_WORDS_SENTENCE', names_in(name))
                self.assertEqual(text.count(prompts._MARKER_WORDS_SENTENCE), 1)
                self.assertEqual(text.count(f'{no_heading} {prompts._MARKER_WORDS_SENTENCE}{THEN_THE_JSON}'), 1)
                paragraph = [part for part in text.split('\n\n') if prompts._MARKER_WORDS_SENTENCE in part]
                self.assertEqual(len(paragraph), 1)
                self.assertTrue(paragraph[0].startswith('Write your analysis first, citing the document'))
                self.assertLess(text.index(prompts._MARKER_WORDS_SENTENCE), text.index('```json'))

    def test_each_dx_text_is_release_4_1_s_with_exactly_the_sentence(self):
        for name, no_heading, sha256 in (('READER_SYSTEM_DX', READER_NO_HEADING, READER_SYSTEM_DX_R41_SHA256),
                                         ('CHECKER_SYSTEM_DX', CHECKER_NO_HEADING, CHECKER_SYSTEM_DX_R41_SHA256)):
            text, main = getattr(prompts, name), release_41(name)
            with self.subTest(name=name):
                self.assertEqual(hashlib.sha256(main.encode('utf-8')).hexdigest(), sha256)  # main 2a9ff087's text
                self.assertEqual(main.count(no_heading), 1)
                self.assertEqual(text, main.replace(no_heading, f'{no_heading} {prompts._MARKER_WORDS_SENTENCE}', 1))
                # and the other way round: the sentence taken out, what is left is main's text, byte for byte
                left = text.replace(f' {prompts._MARKER_WORDS_SENTENCE}', '', 1)
                self.assertEqual(hashlib.sha256(left.encode('utf-8')).hexdigest(), sha256)
                self.assertEqual(len(text) - len(main), len(prompts._MARKER_WORDS_SENTENCE) + 1)

    def test_release_2_s_texts_the_answer_step_s_and_the_specialty_check_s_hold_none_of_it(self):
        self.assertEqual(hashlib.sha256(prompts.READER_SYSTEM.encode('utf-8')).hexdigest(), READER_SYSTEM_SHA256)
        self.assertEqual(hashlib.sha256(prompts.CHECKER_SYSTEM.encode('utf-8')).hexdigest(), CHECKER_SYSTEM_SHA256)
        texts = {name: value for module in (prompts, answers, specialty) for name, value in vars(module).items()
                 if isinstance(value, str) and not name.startswith('__')}
        holding = sorted(name for name, value in texts.items()
                         if "section marker's word" in value or 'a longer word that begins with one of them' in value)
        # the merge with the anesthesia build (the lead's D1180): its own holders besides, named, none holding this
        # sentence - and _GENERAL_SECTION_WORDS, the sentence itself, which the anesthesia texts are built without
        self.assertEqual(holding, sorted(['CHECKER_SYSTEM_DX', 'READER_SYSTEM_DX', '_MARKER_WORDS_SENTENCE',
                                          '_GENERAL_SECTION_WORDS', *ANESTHESIA_HOLDING]))
        self.assertEqual(prompts._GENERAL_SECTION_WORDS, f' {prompts._MARKER_WORDS_SENTENCE}')
        for name in ANESTHESIA_HOLDING:
            with self.subTest(name=name):
                self.assertNotIn(prompts._MARKER_WORDS_SENTENCE, texts[name])
        self.assertIn('READER_SYSTEM', texts)  # control: the reading reads release 2's texts and the others
        self.assertIn('FINDER_SYSTEM', texts)
        self.assertIn('SYSTEM_TEXT', texts)

    def test_no_module_but_prompts_holds_its_words_or_names_its_constants(self):
        # D358: an instruction alone - nothing reads a line for it. Every module of the apps (a credential module's
        # name aside: never opened here), read as text
        root = Path(settings.BASE_DIR)
        needles = ('_MARKER_WORDS', '_MARKER_DIAGNOSIS', "section marker's word",
                   'a longer word that begins with one of them')
        found, read = [], 0
        for folder in ('studio', 'cptstudio', 'dictation'):
            for path in sorted((root / folder).rglob('*.py')):
                if 'cred' in path.name.lower():
                    continue
                read += 1
                text = path.read_text(encoding='utf-8')
                found += [(str(path.relative_to(root)), needle) for needle in needles if needle in text]
        self.assertGreater(read, 50)
        self.assertEqual(sorted({where for where, _ in found}), ['studio/fable/prompts.py'])
        # the constant's, and - since the merge with the anesthesia build (the lead's D1180) - the anesthesia texts'
        # fifth repair's own words (prompts._SECTION_LEADS_NAMED), never a copy of this sentence
        self.assertEqual(code_literals_holding('a longer word that begins with one of them'), 2)
        anesthesia_s = 'a longer word that begins with one of them and is followed by a line label'
        self.assertEqual(code_literals_holding(anesthesia_s), 1)
        self.assertIn(anesthesia_s, prompts._SECTION_LEADS_NAMED)
        self.assertNotIn(anesthesia_s, prompts._MARKER_WORDS_SENTENCE)


class TheRoundsAreToldItTests(dxjob.DiagnosisJobCase):
    """The shipped job path (dxjob's: the worker with a fake coder, the official lists stood in for)."""

    def round_of(self, slug):
        ws = f.workspace(f'Practice {slug}', slug=slug)
        self.user = f.member(ws)
        enc = f.encounter(ws, self.user, service_date='2026-10-05', insurance='medicare')
        return enc, f.upload(enc, self.user)

    def test_a_round_coded_with_icd10_on_or_checker_in_every_category_sends_both_reads_the_sentence(self):
        from studio.management.commands import provision
        slugs = sorted(provision.SPECIALTIES) + [f.SYNTHETIC_CATEGORY]
        self.assertGreaterEqual(len(slugs), 7)
        self.assertIn(f.EYES, slugs)
        for slug in slugs:
            for mode in ('on', 'checker'):
                with self.subTest(slug=slug, mode=mode), override_settings(ICD10=mode, AUTO_ANSWER='off',
                                                                           FEATURE_SPECIALTIES=('all',)):
                    round_, fake = self.code(*self.round_of(slug))
                    self.assertEqual(round_.context['icd10'], mode)
                    (reader_role, reader_system, _), (checker_role, checker_system, _) = self.texts(fake)
                    self.assertEqual((reader_role, checker_role), ('reader', 'checker'))
                    pair = ((prompts.READER_SYSTEM_ANES, prompts.CHECKER_SYSTEM_ANES) if slug == f.ANESTHESIA
                            else (prompts.READER_SYSTEM_DX, prompts.CHECKER_SYSTEM_DX))
                    self.assertEqual([reader_system, checker_system],
                                     [f.year_system(text, '2026-10-05') for text in pair])
                    reader_system, checker_system = reader_system[-1]['text'], checker_system[-1]['text']
                    if slug == f.ANESTHESIA:
                        # ruling R1, and the merge of main's release 4.7 into the anesthesia build (the lead's D1180):
                        # the anesthesia texts, their own principle once in each and this sentence in neither
                        for system in (reader_system, checker_system):
                            self.assertEqual(system.count(prompts._MARKER_WORDS_SENTENCE), 0)
                            self.assertEqual(system.count(prompts._SECTION_PRINCIPLE_ANALYSIS), 1)
                        continue
                    self.assertEqual(reader_system.count(prompts._MARKER_WORDS_SENTENCE), 1)
                    self.assertEqual(checker_system.count(prompts._MARKER_WORDS_SENTENCE), 1)

    def test_a_round_coded_with_icd10_off_or_out_of_the_scope_is_sent_release_2_s_texts_without_it(self):
        for slug, values in ((f.EYES, {'ICD10': 'checker', 'FEATURE_SPECIALTIES': ('gastroenterology',)}),
                             (f.GI, {'ICD10': 'off', 'FEATURE_SPECIALTIES': ('all',)})):
            with self.subTest(slug=slug, values=values), override_settings(AUTO_ANSWER='off', **values):
                round_, fake = self.code(*self.round_of(slug), reader=r.READER, checker=r.CHECKER,
                                         reader_msg=r.reader_message(r.READER),
                                         checker_msg=r.checker_message(r.CHECKER))
                self.assertNotIn('icd10', round_.context)
                systems = [system for _, system, _ in self.texts(fake)]
                self.assertEqual(systems, [prompts.READER_SYSTEM, prompts.CHECKER_SYSTEM])
                for system in systems:
                    self.assertNotIn(prompts._MARKER_WORDS_SENTENCE, system)


class TheReaderIsUnchangedTests(SimpleTestCase):
    """The kept sightings still fail closed, and each, rewritten to obey the sentence, reads exactly: the reader is
    kept as strict as it is (D-X-83, by decision), and the sentence is what keeps a read from writing them. This
    holds the reader on the two sightings only - a reader loosened elsewhere (the longer-word branch of
    result._SECTION_LIKE, for one) passes here, and is caught by TheWordsAreTheReadersTests and by result.py's
    blob pin (tests/test_request_identity.py)."""

    @staticmethod
    def checker_with(line):
        """CHECKER_DX's answer as tests.support.rounds writes it, with ``line`` as an analysis line in its first section
        (after REVIEW L1's quote); None adds nothing."""
        message = r.dx_checker_message(r.CHECKER_DX)
        if line is not None:
            blocks = list(message['content'])
            assert blocks[1]['text'].startswith('\nREVIEW L1 '), blocks[1]['text']
            blocks.insert(3, f.text_block(f'\n{line}\n'))
            message = {**message, 'content': blocks}
        return message

    def test_each_sighting_leaves_the_round_unread_and_the_obeying_line_reads_exactly(self):
        reader = r.dx_reader_message(r.READER_DX)
        self.assertTrue(result.diagnosis_sections_read(reader, self.checker_with(None)))  # control: as built
        for name, (seen, obeying) in SIGHTINGS.items():
            with self.subTest(name=name):
                self.assertIsNotNone(result._section_like_at(seen))
                self.assertFalse(result.diagnosis_sections_read(reader, self.checker_with(seen)))
                self.assertIsNone(result._section_like_at(obeying))
                self.assertTrue(result.diagnosis_sections_read(reader, self.checker_with(obeying)))
