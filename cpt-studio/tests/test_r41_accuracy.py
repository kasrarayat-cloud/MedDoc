"""Release 4.1, the accuracy follow-up's instruction fixes (D-R41-1 to D-R41-3; the lead's D564, from the review of the
owner's second accuracy test, on his "fix the class, not the document", D497 and D358), as the lead's D604 leaves them.

D-R41-1 (a line per site, the reader's "List each code once." replaced) and D-R41-2 (a procedure done on both sides, one
line with the bilateral modifier) are REVERTED for release 4.1 - D601's pre-decided fallback, after four rounds of
refutation each found an over-reach in their wording: OVR-1 and OVR-2 (the first refutation), SENT-1 (its second
round), R2C-1 (the re-check of the second repair), and the third repair's own named residual (different structures,
one on each side, read as one bilateral unit). They return only after a paid probe measures the live model on the shapes
those rounds found, with a sentence written against that evidence. RevertedSentencesTests: prompts.py holds neither
constant and no string of it holds their words; each DX text is main 3d74dea8's byte for byte (the 3.2 rebuild, by the
sha256 the live revisions since release 3.2's install send) with exactly D-R41-3's paragraph after the claim paragraph;
the reader's status paragraph is main's again ("List each code once."); release 2's texts keep it byte for byte; and no
version of either sentence, nor any of their words, reaches either read. RevertedShapesTests: the shapes the paid probe
must measure - unequal sites per side, plural descriptors, different structures one on each side, summed areas -
are sent neither sentence through the shipped job path, the round holding what the replayed reads wrote.

D-R41-3, an interpretation billed apart (LinesParagraphTests), stays: a radiological supervision and interpretation is
billed apart from the procedure only when the document states what the images showed - one constant of
studio/fable/prompts.py, a paragraph of its own in both DX texts after the claim paragraph, naming no modifier, code or
example and asking nothing (D511's lesson), in neither of release 2's texts (D-X-41); no code reads it (D358). The
review's GI-227: such a line billed ready on "images interpreted by me" with no findings; GI-209, held for want of an
interpretation, the model. Against release 3.2's texts the DX texts gain exactly that sentence and lose nothing
(OnlyRelease41SentencesTests).

The review's cases replayed (ReviewCasesTests): each through the shipped job path with a fake coder answering what the
live round's reads answered (synthetic answers in this module's words - never the owner's documents), with the settings
live runs - ICD10 'checker', the answer step off, every category: GI-227's reads are sent D-R41-3's sentence;
ORT-230's, ORT-216's and NEU-227's are sent main's texts again, neither reverted sentence - the state release 4.1
accepts until paid evidence - and every round holds what the replayed answers say: no code splits, merges, adds a
modifier or holds a line for these classes. The rule beyond the review's documents (GeneralRuleTests): rounds of every category, payer and
ICD-10 mode, other members of each class, are sent D-R41-3 and neither reverted sentence; a round coded with ICD-10 off
release 2's texts.

Failing first: on 7fa60f273 (the third repair's head) every test of RevertedSentencesTests and RevertedShapesTests,
and each replay's absence check, fails - its texts carry both sentences. Synthetic data only; nothing reaches the
network.

The section-word sentence (2026-12-19; the lead's D1129) joined both DX texts after release 4.1: this module's claims
about what release 4.1 changed are held on release 4.1's own texts (release_41: the 4.1 rebuild, by its sha256 - main
2a9ff087's), and the sentence's own rules are tests/test_section_words.py's."""
import hashlib
import re
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase, override_settings

from studio import models
from studio.fable import prompts
from tests import test_r3_dx_job as dxjob
from tests.support import coding as f
from tests.support import rounds as r
from tests.test_r3_dx_prompts import (CHECKER_INSERTED, CHECKER_INSERTED_R41, CHECKER_REPLACED,
                                      CHECKER_SYSTEM_DX_R32_SHA256, CHECKER_SYSTEM_DX_R41_SHA256, CLAIM, INTERPRETATION,
                                      LINES_R41, READER_INSERTED, READER_INSERTED_R41, READER_REPLACED,
                                      READER_SYSTEM_DX_R32_SHA256, READER_SYSTEM_DX_R41_SHA256, READER_SYSTEM_SHA256,
                                      STATUS_ONCE, codes_or_digits, literals_holding, names_in, rebuilt, sentences)

# the settings the live site runs since release 3.2's install (ops/install.py: ICD10 'checker', AUTO_ANSWER 'off',
# FEATURE_SPECIALTIES ('all',)); CMS_FACTS as release 4 installs it, off (its switch-on changes no text)
LIVE = override_settings(ICD10='checker', AUTO_ANSWER='off', FEATURE_SPECIALTIES=('all',), CMS_FACTS='off')
EXAMPLE_WORDS = ('for example', 'e.g.', 'such as', 'like ')
CONSTANTS = {'_INTERPRETATION': INTERPRETATION}
# the lead's D604: the two reverted sentences, every version prompts.py sent on this branch - the build's (73ede8cab),
# the first repair's narrowed site sentence, the second's (D597) and the third's (D601) bilateral ones; none may reach
# either read
REVERTED = {
    '_SITES': (
        "List each code once, but when a code is done at more than one site and a modifier names each site, list it "
        "once per site, with that site's modifier and its own units: a line's modifiers apply to every unit on it.",
        "List each code once, but when one unit of a code covers one site and the code is done at more than one site, "
        "a modifier naming each site, list it once per site, with that site's modifier and its own units: a line's "
        "modifiers apply to every unit on it. A code whose unit can cover several sites, counting an area, a length or "
        "a quantity summed across them, stays one line, and a procedure done on both sides whose code takes the "
        "bilateral modifier is listed as said above."),
    '_BILATERAL': (
        "A procedure done on both sides whose code takes the bilateral modifier, an add-on code too, is one line with "
        "that modifier unless the practice has said its payer wants a line per side; a unit never stands for a side.",
        "A procedure done on both sides whose code takes the bilateral modifier, an add-on code too, is one line with "
        "that modifier unless the practice has said its payer wants a line per side; a unit never stands for a side. "
        "Each unit of that line is one site done on both sides, the same site on each, so it never has more units than "
        "such sites, and a site done on one side only is a line of its own with the modifier naming its site or side.",
        "A procedure done on both sides whose code takes the bilateral modifier, an add-on code too, is one line with "
        "that modifier unless the practice has said its payer wants a line per side; a unit never stands for a side. "
        "Its units count what the code counts, each one done on both sides (the structures one unit covers on a side "
        "count as one), and what is done on one side only, beyond what pairs with the other side, is its own line with "
        "the modifier naming its side or site."),
}
REVERTED_SENTENCES = tuple(part for versions in REVERTED.values() for version in versions
                           for part in sentences(version))
# their words, which main's DX texts never held (checked in each text, and in no string of prompts.py)
REVERTED_WORDS = ('List each code once, but', 'once per site', 'a unit never stands', 'what the code counts',
                  'site done on both sides', 'beyond what pairs', 'bilateral', 'both sides', 'per site',
                  'modifier naming')
LITERAL_WORDS = REVERTED_WORDS[:6]  # (the module docstring names the reverted classes, so not the shorter words)


def constant(name):
    """prompts.py's module-level ``name``, or None where it has none."""
    return vars(prompts).get(name)


def release_32(name):
    """Release 3.2's DX text ``name`` - main 3d74dea8's, what the live revisions since release 3.2's install send -
    rebuilt from release 2's with release 3.2's parts (tests/test_r3_dx_prompts.py)."""
    parts = {'READER_SYSTEM_DX': (prompts.READER_SYSTEM, READER_REPLACED, READER_INSERTED),
             'CHECKER_SYSTEM_DX': (prompts.CHECKER_SYSTEM, CHECKER_REPLACED, CHECKER_INSERTED)}[name]
    return rebuilt(*parts, AssertionError)


def release_41(name):
    """Release 4.1's DX text ``name`` - main 2a9ff087's, what the live revisions since release 4.1's install send -
    rebuilt from release 2's with release 4.1's parts (tests/test_r3_dx_prompts.py) and checked by its sha256. Today's
    texts are it with the section-word sentence (2026-12-19, tests/test_section_words.py), so this module's claims
    about what release 4.1 changed are held on release 4.1's own texts."""
    parts, sha256 = {'READER_SYSTEM_DX': ((prompts.READER_SYSTEM, READER_REPLACED, READER_INSERTED_R41),
                                          READER_SYSTEM_DX_R41_SHA256),
                     'CHECKER_SYSTEM_DX': ((prompts.CHECKER_SYSTEM, CHECKER_REPLACED, CHECKER_INSERTED_R41),
                                           CHECKER_SYSTEM_DX_R41_SHA256)}[name]
    text = rebuilt(*parts, AssertionError)
    if hashlib.sha256(text.encode('utf-8')).hexdigest() != sha256:
        raise AssertionError(f'the 4.1 rebuild of {name} is not release 4.1\'s text')
    return text


class RevertedSentencesTests(SimpleTestCase):
    """The lead's D604 (D601's fallback): D-R41-1 and D-R41-2 out of release 4.1 - each DX text is main's, byte for
    byte, with exactly D-R41-3's paragraph."""

    def test_prompts_holds_neither_constant_and_no_string_of_it_holds_their_words(self):
        for name in ('_SITES', '_BILATERAL'):
            with self.subTest(name=name):
                self.assertIsNone(constant(name))
                for text in ('READER_SYSTEM_DX', 'CHECKER_SYSTEM_DX'):
                    self.assertNotIn(name, names_in(text))
        for words in LITERAL_WORDS:
            with self.subTest(words=words):
                self.assertEqual(literals_holding(words), 0)

    def test_each_dx_text_is_main_s_byte_for_byte_with_exactly_the_interpretation_paragraph(self):
        # (the section-word sentence, 2026-12-19: held on release 4.1's texts - the 4.1 rebuild, by its sha256 - moved on
        # purpose from today's texts, which carry that sentence too: tests/test_section_words.py)
        for name, sha256 in (('READER_SYSTEM_DX', READER_SYSTEM_DX_R32_SHA256),
                             ('CHECKER_SYSTEM_DX', CHECKER_SYSTEM_DX_R32_SHA256)):
            main = release_32(name)
            text = release_41(name)
            with self.subTest(name=name):
                self.assertEqual(hashlib.sha256(main.encode('utf-8')).hexdigest(), sha256)  # main 3d74dea8's text
                self.assertEqual(main.count(f'\n\n{CLAIM}\n\n'), 1)
                self.assertEqual(text, main.replace(f'\n\n{CLAIM}\n\n', f'\n\n{CLAIM}\n\n{INTERPRETATION}\n\n', 1))
                # and the other way round: the paragraph taken out, what is left is main's text, byte for byte
                self.assertEqual(text.count(f'\n\n{INTERPRETATION}'), 1)
                left = text.replace(f'\n\n{INTERPRETATION}', '', 1)
                self.assertEqual(hashlib.sha256(left.encode('utf-8')).hexdigest(), sha256)
                self.assertEqual(len(text) - len(main), len(INTERPRETATION) + 2)

    def test_the_reader_lists_each_code_once_as_main_does(self):
        old = [part for part in release_32('READER_SYSTEM_DX').split('\n\n') if part.startswith('Status meanings.')]
        new = [part for part in prompts.READER_SYSTEM_DX.split('\n\n') if part.startswith('Status meanings.')]
        self.assertEqual(len(old), 1)
        self.assertEqual(new, old)
        self.assertTrue(new[0].endswith(f'{STATUS_ONCE} The same meanings hold for each diagnosis. '
                                        'List each diagnosis once.'))
        self.assertIn(STATUS_ONCE, sentences(prompts.READER_SYSTEM_DX))

    def test_release_2_s_texts_keep_list_each_code_once_byte_for_byte(self):
        self.assertEqual(hashlib.sha256(prompts.READER_SYSTEM.encode('utf-8')).hexdigest(), READER_SYSTEM_SHA256)
        self.assertTrue(prompts.READER_SYSTEM.endswith(f'with the reason. {STATUS_ONCE}'))
        for name in ('READER_SYSTEM', 'CHECKER_SYSTEM'):
            with self.subTest(name=name):
                for words in REVERTED_WORDS:
                    self.assertNotIn(words, getattr(prompts, name))

    def test_no_version_of_either_sentence_nor_any_of_their_words_reaches_either_read(self):
        self.assertEqual(len(REVERTED_SENTENCES), 8)  # control: every version's sentences are counted
        for name in ('READER_SYSTEM_DX', 'CHECKER_SYSTEM_DX'):
            text = getattr(prompts, name)
            with self.subTest(name=name):
                for part in REVERTED_SENTENCES:
                    self.assertNotIn(part, text)
                for words in REVERTED_WORDS:
                    self.assertNotIn(words, text)


class LinesParagraphTests(SimpleTestCase):
    """D-R41-3: one constant, a paragraph of its own in both DX texts after the claim paragraph and before the ICD-10-CM
    one, in neither of release 2's (D-R41-2's sentence shared the paragraph until the lead's D604 reverted it)."""

    def test_the_constants_are_the_decided_sentences(self):
        self.assertEqual(constant('_INTERPRETATION'), INTERPRETATION)
        self.assertEqual(LINES_R41, INTERPRETATION)  # the paragraph is the sentence alone

    def test_both_dx_texts_take_them_from_their_constants_and_no_copy(self):
        for name in ('READER_SYSTEM_DX', 'CHECKER_SYSTEM_DX'):
            with self.subTest(name=name):
                self.assertIn('_INTERPRETATION', names_in(name))
                self.assertEqual(getattr(prompts, name).count(INTERPRETATION), 1)
        self.assertEqual(literals_holding('supervision and interpretation apart'), 1)

    def test_a_paragraph_of_their_own_after_the_claim_paragraph_before_the_icd10_paragraph(self):
        for name, after in (('READER_SYSTEM_DX', 'Also code the diagnoses for this encounter in '),
                            ('CHECKER_SYSTEM_DX', "Also check the first coder's diagnoses against ")):
            paragraphs = getattr(prompts, name).split('\n\n')
            with self.subTest(name=name):
                self.assertEqual(paragraphs.count(LINES_R41), 1)
                at = paragraphs.index(LINES_R41)
                self.assertEqual(paragraphs[at - 1], CLAIM)
                self.assertTrue(paragraphs[at + 1].startswith(after))

    def test_release_2_s_texts_hold_none_of_it(self):
        for name in ('READER_SYSTEM', 'CHECKER_SYSTEM'):
            with self.subTest(name=name):
                for words in ('bilateral', 'a unit never stands', 'supervision and interpretation', 'images showed'):
                    self.assertNotIn(words, getattr(prompts, name))

    def test_the_interpretation_sentence_s_reach_and_limits(self):
        found = constant('_INTERPRETATION') or ''
        for words in ('radiological supervision and interpretation', 'apart from the procedure',
                      'only when the document states what the images showed'):
            with self.subTest(words=words):
                self.assertIn(words, found)
        self.assertNotIn('guidance', found)  # imaging guidance is no supervision and interpretation: untouched

    def test_they_name_no_code_hold_no_digit_give_no_example_and_ask_nothing(self):
        found = constant('_INTERPRETATION') or ''
        self.assertTrue(found)
        self.assertEqual(codes_or_digits(found), [])
        self.assertEqual(len(sentences(found)), 1)
        for words in EXAMPLE_WORDS + (' ask', 'question'):
            with self.subTest(words=words):
                self.assertNotIn(words, found.lower())


class OnlyRelease41SentencesTests(SimpleTestCase):
    """Against release 3.2's texts (main's - the 3.2 rebuild, by its sha256: what live sends since release 3.2's
    install), each DX text gains exactly D-R41-3's sentence and loses nothing (the lead's D604: the reader's "List each
    code once." is back, the site and bilateral sentences out)."""

    def test_each_text_gains_release_4_1_s_sentences_and_loses_only_what_they_replace(self):
        # (the section-word sentence, 2026-12-19: release 4.1's texts are the 4.1 rebuild, by its sha256 - moved on
        # purpose from today's texts, which gain that sentence too: tests/test_section_words.py)
        for name, sha256, gained, lost in (
                ('READER_SYSTEM_DX', READER_SYSTEM_DX_R32_SHA256, [INTERPRETATION], []),
                ('CHECKER_SYSTEM_DX', CHECKER_SYSTEM_DX_R32_SHA256, [INTERPRETATION], [])):
            text_32 = release_32(name)
            old, new = sentences(text_32), sentences(release_41(name))
            with self.subTest(name=name):
                self.assertEqual(hashlib.sha256(text_32.encode('utf-8')).hexdigest(), sha256)
                self.assertEqual([part for part in new if part not in old], gained)
                self.assertEqual([part for part in old if part not in new], lost)
                self.assertEqual(len(new) - len(old), len(gained) - len(lost))  # nothing else added or doubled


def synthetic_code(code, status='ready', *, units=1, modifiers=(), pointers=('D1',), reason='The note documents it.'):
    """One code as a read writes it with ICD-10 on: synthetic, the shape of a live round's line, never coding advice."""
    return f.pointed(f.code(code, status, units=units, modifiers=modifiers, reason=reason), *pointers)


def synthetic_review(line, code, verdict='agree', *, status='ready', units=1, modifiers=(), reason='Supported.'):
    """A checker's review of line ``line`` with its own correct units and modifiers (a review that disagrees states
    them)."""
    return {**r.review(line, code, verdict, status=status, reason=reason), 'correct_units': units,
            'correct_modifiers': list(modifiers), 'correct_diagnosis_pointers': ['D1']}


def synthetic_missed(code, *, units=1, modifiers=(), reason='Documented, and listed on its own line.'):
    return {**r.missed(code, units=units, modifiers=modifiers, reason=reason), 'diagnosis_pointers': ['D1']}


# The review's cases (D564; the review's verdicts, /home/claude/cpt-acc2-20261201/cpt-review/), each as its live round's
# reads answered it: (category, insurance, the reader's codes, the checker's reviews and missed codes, the round's lines
# as live stored them - line, code, modifiers, units, status). Synthetic answers in this module's words.
REVIEW_CASES = {
    'ORT-230: two toes merged on one line': (
        f.ORTHOPEDICS, 'commercial',
        [synthetic_code('28285', units=2, modifiers=('T6', 'T7')), synthetic_code('28234', 'not_supported')],
        [synthetic_review('L1', '28285', 'disagree', modifiers=('T6',)),
         synthetic_review('L2', '28234', status='not_supported')],
        [synthetic_missed('28285', modifiers=('T7',))],
        [('L1', '28285', ['T6', 'T7'], 2, 'needs_review'), ('L2', '28234', [], 1, 'not_supported'),
         ('M1', '28285', ['T7'], 1, 'needs_review')]),
    'ORT-216: two fingers merged on one line': (
        f.ORTHOPEDICS, 'commercial',
        [synthetic_code('26055', units=2, modifiers=('F7', 'F8'))],
        [synthetic_review('L1', '26055', 'disagree', modifiers=('F7',))],
        [synthetic_missed('26055', modifiers=('F8',))],
        [('L1', '26055', ['F7', 'F8'], 2, 'needs_review'), ('M1', '26055', ['F8'], 1, 'needs_review')]),
    'NEU-227: an add-on code done on both sides billed as two units': (
        f.NEUROSURGERY, 'commercial',
        [synthetic_code('64483', modifiers=('50',)), synthetic_code('64484', units=2),
         synthetic_code('77003', 'not_supported')],
        [synthetic_review('L1', '64483', modifiers=('50',)), synthetic_review('L2', '64484', units=2),
         synthetic_review('L3', '77003', status='not_supported')],
        [],
        [('L1', '64483', ['50'], 1, 'ready'), ('L2', '64484', [], 2, 'ready'), ('L3', '77003', [], 1, 'not_supported')]),
    'GI-227: a supervision and interpretation billed with no findings': (
        f.GI, 'medicare',
        [synthetic_code('45347'), synthetic_code('74360', modifiers=('26',)), synthetic_code('45389', 'not_supported'),
         synthetic_code('45340', 'not_supported')],
        [synthetic_review('L1', '45347'), synthetic_review('L2', '74360', modifiers=('26',)),
         synthetic_review('L3', '45389', status='not_supported'), synthetic_review('L4', '45340', status='not_supported')],
        [],
        [('L1', '45347', [], 1, 'ready'), ('L2', '74360', ['26'], 1, 'ready'), ('L3', '45389', [], 1, 'not_supported'),
         ('L4', '45340', [], 1, 'not_supported')]),
}
# which sentence each case's class is sent: D-R41-3's for GI-227; none for ORT-230, ORT-216 (D-R41-1's class) and
# NEU-227 (D-R41-2's), whose sentences the lead's D604 reverted - their reads are sent main's texts again
CASE_SENTENCES = {'ORT-230': (), 'ORT-216': (), 'NEU-227': (), 'GI-227': ('_INTERPRETATION',)}


class RoundCase(dxjob.DiagnosisJobCase):
    """dxjob's job path - the shipped worker with the fake coder, the official lists stood in for - in a practice of any
    category, the date and payer given."""

    def round_of(self, slug, insurance, reader, checker):
        """Round 1 of a new document in a new practice of category ``slug``, uploaded and started by one of its members
        (dxjob's code() starts it as self.user)."""
        ws = f.workspace(f'Practice {slug} {models.Workspace.objects.count()}', slug=slug)
        self.user = f.member(ws)
        enc = f.encounter(ws, self.user, service_date='2026-10-05', insurance=insurance)
        return self.code(enc, f.upload(enc, self.user), reader, checker)

    def assert_reverted_absent(self, *systems):
        """No version of a reverted sentence, nor any of their words, in any of ``systems`` (the lead's D604)."""
        for system in systems:
            for part in REVERTED_SENTENCES + REVERTED_WORDS:
                self.assertNotIn(part, system)

    def assert_told(self, fake, names):
        """The reader and the checker are sent the DX texts, each name's sentence in both once, as its constant has it;
        neither read is sent a reverted sentence or its words; and the reader is told "List each code once." as main
        tells it."""
        (reader_role, reader_system, _), (checker_role, checker_system, _) = self.texts(fake)
        self.assertEqual((reader_role, checker_role), ('reader', 'checker'))
        self.assertEqual((reader_system, checker_system), dxjob.TOLD)
        reader_system, checker_system = reader_system[-1]['text'], checker_system[-1]['text']  # after the sheet
        for name in names:
            sentence = CONSTANTS[name]
            with self.subTest(sentence=name):
                self.assertEqual(constant(name), sentence)
                self.assertEqual(reader_system.count(sentence), 1)
                self.assertEqual(checker_system.count(sentence), 1)
        self.assert_reverted_absent(reader_system, checker_system)
        self.assertIn(STATUS_ONCE, sentences(reader_system))

    def lines(self, round_):
        return [(row['line'], row['code'], row['modifiers'], row['units'], row['status']) for row in round_.codes]


class ReviewCasesTests(RoundCase):
    """The review's four cases, replayed: what the reads are told - D-R41-3's sentence for GI-227, main's texts again
    for the three whose classes the lead's D604 reverted - and what the round holds of the replayed answers."""

    def test_each_review_case_s_reads_are_told_what_release_4_1_sends_and_the_round_holds_what_they_answered(self):
        for case, (slug, insurance, codes, reviews, missed, live_lines) in REVIEW_CASES.items():
            reader = f.reader_result(codes, diagnoses=[f.diagnosis('Z00.00', 'ready')])
            checker = f.checker_result(reviews, missed=missed, diagnosis_reviews=[f.dx_review('D1', 'Z00.00')])
            with self.subTest(case=case), LIVE:
                round_, fake = self.round_of(slug, insurance, reader, checker)
                self.assertEqual(round_.state, models.CodingRound.DONE)
                self.assertEqual(round_.context['icd10'], 'checker')
                self.assert_told(fake, CASE_SENTENCES[case.split(':')[0]])
                # the coder unchanged otherwise (D358): the round holds what the replayed reads answered, as live did
                self.assertEqual(self.lines(round_), live_lines)


# Other members of each class (beyond the review's documents): (category, insurance, ICD-10 mode, the reader's codes)
BEYOND = {
    'fingers': (f.ORTHOPEDICS, 'medicare', 'checker', [synthetic_code('26055', units=2, modifiers=('F2', 'F3'))]),
    'toes': (f.ORTHOPEDICS, 'medicaid', 'on', [synthetic_code('28285', units=3, modifiers=('TA', 'T1', 'T2'))]),
    # (REPAIR-1, OVR-1: 'eyelids' was 15823 on E1 and E3 - both upper eyelids, a bilateral procedure, not a member of
    # the site class; it stays here as what it is - and since the lead's D604 it is told neither reverted sentence)
    'both upper eyelids': (f.SYNTHETIC_CATEGORY, 'commercial', 'checker', [synthetic_code('15823', modifiers=('50',))]),
    'coronary arteries': (f.SYNTHETIC_CATEGORY, None, 'on', [synthetic_code('92928', units=2, modifiers=('LD', 'RC'))]),
    'a bilateral primary': (f.ORTHOPEDICS, 'commercial', 'checker', [synthetic_code('20610', units=2)]),
    'a bilateral primary and add-on': (f.NEUROSURGERY, 'medicare', 'on',
                                       [synthetic_code('64493', modifiers=('50',)), synthetic_code('64494', units=2)]),
    'an interpretation with its findings': (f.GI, 'commercial', 'checker',
                                            [synthetic_code('43264'), synthetic_code('74328', modifiers=('26',))]),
    'an intraoperative cholangiogram': (f.GI, None, 'on',
                                       [synthetic_code('47562'), synthetic_code('74300', modifiers=('26',))]),
}


class GeneralRuleTests(RoundCase):
    """The rule beyond the review's documents: every round coded with ICD-10 on - every category, payer and mode, any
    member of each class - is sent D-R41-3's sentence and neither reverted one (the lead's D604); a round coded with
    ICD-10 off none."""

    def test_every_member_of_each_class_in_every_category_payer_and_mode_is_told_the_same_sentences(self):
        for case, (slug, insurance, mode, codes) in BEYOND.items():
            reader = f.reader_result(codes, diagnoses=[f.diagnosis('Z00.00', 'ready')])
            checker = f.checker_result([synthetic_review(f'L{n}', item['code'], units=item['units'],
                                                         modifiers=item['modifiers'])
                                        for n, item in enumerate(codes, start=1)],
                                       diagnosis_reviews=[f.dx_review('D1', 'Z00.00')])
            with self.subTest(case=case), override_settings(ICD10=mode, AUTO_ANSWER='off', FEATURE_SPECIALTIES=('all',)):
                round_, fake = self.round_of(slug, insurance, reader, checker)
                self.assertEqual(round_.context['icd10'], mode)
                self.assert_told(fake, ('_INTERPRETATION',))
                # no code acts on the class: each line stays as the replayed reads wrote it
                self.assertEqual([(row['code'], row['modifiers'], row['units']) for row in round_.codes],
                                 [(item['code'], item['modifiers'], item['units']) for item in codes])

    def test_a_round_coded_with_icd10_off_is_sent_release_2_s_texts_with_none_of_them(self):
        # out of the features' scope (a scope of slugs not naming the practice's category) and with the switch off
        for slug, values in ((f.ORTHOPEDICS, {'ICD10': 'checker', 'FEATURE_SPECIALTIES': ('gastroenterology',)}),
                             (f.GI, {'ICD10': 'off', 'FEATURE_SPECIALTIES': ('all',)})):
            with self.subTest(slug=slug, values=values), override_settings(AUTO_ANSWER='off', **values):
                round_, fake = self.round_of(slug, 'commercial', r.READER, r.CHECKER)
                self.assertNotIn('icd10', round_.context)
                systems = [request.params['system'] for _, request in fake.calls]
                self.assertEqual(systems, [prompts.READER_SYSTEM, prompts.CHECKER_SYSTEM])
                for system in systems:
                    for sentence in CONSTANTS.values():
                        self.assertNotIn(sentence, system)
                self.assertIn(STATUS_ONCE, sentences(systems[0]))
                self.assert_reverted_absent(*systems)



# The lead's D604: the shapes the four rounds found, which a paid probe of the live model must measure before classes 1
# and 2 return (beside the review's ORT-230, ORT-216 and NEU-227, replayed above): (category, insurance, the replayed
# reads' lines - one plausible answer each, synthetic, never coding advice -, what the round must hold). Each is sent
# main's texts with D-R41-3's paragraph alone.
SHAPES = {
    'unequal sites per side: the left 2nd and 3rd toes and the right 2nd toe': (
        f.ORTHOPEDICS, 'medicare',
        [synthetic_code('28285', modifiers=('T1',)), synthetic_code('28285', modifiers=('T2',)),
         synthetic_code('28285', modifiers=('T6',))],
        [('28285', ['T1'], 1), ('28285', ['T2'], 1), ('28285', ['T6'], 1)]),
    'unequal sites per side: the right middle and ring fingers\' tendon sheaths and the left middle\'s': (
        f.ORTHOPEDICS, 'commercial',
        [synthetic_code('20550', modifiers=('F7',)), synthetic_code('20550', modifiers=('F8',)),
         synthetic_code('20550', modifiers=('F2',))],
        [('20550', ['F7'], 1), ('20550', ['F8'], 1), ('20550', ['F2'], 1)]),
    'unequal sites per side: three puncta, two on the right': (
        f.SYNTHETIC_CATEGORY, 'medicare',
        [synthetic_code('68761', modifiers=('E4',)), synthetic_code('68761', modifiers=('E2',)),
         synthetic_code('68761', modifiers=('E3',))],
        [('68761', ['E4'], 1), ('68761', ['E2'], 1), ('68761', ['E3'], 1)]),
    'unequal levels: an additional level on both sides and another on the right alone': (
        f.NEUROSURGERY, 'commercial',
        [synthetic_code('64483', modifiers=('50',)), synthetic_code('64484', modifiers=('50',)),
         synthetic_code('64484', modifiers=('RT',))],
        [('64483', ['50'], 1), ('64484', ['50'], 1), ('64484', ['RT'], 1)]),
    "plural descriptor: plantar common digital nerves, the left foot's 2nd and 3rd spaces and the right foot's 3rd": (
        f.ORTHOPEDICS, 'commercial', [synthetic_code('64455', modifiers=('50',))], [('64455', ['50'], 1)]),
    'plural descriptor: genicular nerve branches of both knees, three on each': (
        f.ORTHOPEDICS, 'commercial', [synthetic_code('64454', modifiers=('50',))], [('64454', ['50'], 1)]),
    'plural descriptor: the first vein treated in each leg, a different vein on each': (
        f.SYNTHETIC_CATEGORY, 'medicare', [synthetic_code('36475', modifiers=('50',))], [('36475', ['50'], 1)]),
    'plural descriptor: neck muscles of one side, two on each side, different on each': (
        f.NEUROSURGERY, 'commercial', [synthetic_code('64616', modifiers=('50',))], [('64616', ['50'], 1)]),
    'plural descriptor: facet joint nerves at four levels on both sides, the third and any additional levels': (
        f.NEUROSURGERY, 'commercial',
        [synthetic_code('64493', modifiers=('50',)), synthetic_code('64494', modifiers=('50',)),
         synthetic_code('64495', modifiers=('50',))],
        [('64493', ['50'], 1), ('64494', ['50'], 1), ('64495', ['50'], 1)]),
    'different structures, one on each side: the right middle finger\'s tendon sheath and the left ring finger\'s': (
        f.ORTHOPEDICS, 'commercial',
        [synthetic_code('20550', modifiers=('F7',)), synthetic_code('20550', modifiers=('F3',))],
        [('20550', ['F7'], 1), ('20550', ['F3'], 1)]),
    'summed areas: debridement of two leg ulcers of one depth': (
        f.SYNTHETIC_CATEGORY, 'medicare', [synthetic_code('11042')], [('11042', [], 1)]),
}


class RevertedShapesTests(RoundCase):
    """The lead's D604: every shape the four rounds found is sent main's texts with D-R41-3's paragraph alone - neither
    reverted sentence, nor its words - and the round holds what the replayed reads wrote, all ready: no code acts on
    these classes (D358). What the live model writes for them is the paid probe's to measure."""

    def test_the_shapes_for_the_paid_probe_are_sent_neither_sentence_and_kept_as_replayed(self):
        for case, (slug, insurance, codes, held) in SHAPES.items():
            reader = f.reader_result(codes, diagnoses=[f.diagnosis('Z00.00', 'ready')])
            checker = f.checker_result([synthetic_review(f'L{n}', item['code'], units=item['units'],
                                                         modifiers=item['modifiers'])
                                        for n, item in enumerate(codes, start=1)],
                                       diagnosis_reviews=[f.dx_review('D1', 'Z00.00')])
            with self.subTest(case=case), LIVE:
                round_, fake = self.round_of(slug, insurance, reader, checker)
                self.assertEqual(round_.state, models.CodingRound.DONE)
                self.assert_told(fake, ('_INTERPRETATION',))
                self.assertEqual([(row['code'], row['modifiers'], row['units']) for row in round_.codes],
                                 [(code, list(modifiers), units) for code, modifiers, units in held])
                self.assertEqual({row['status'] for row in round_.codes}, {'ready'})


class NoCodeReadsThemTests(SimpleTestCase):
    """D358: D-R41-3's sentence is an instruction alone - no module but prompts.py names its constant or holds its
    words, so nothing acts on a line for it; and the reverted sentences' names and words are in no module, prompts.py
    included (the lead's D604)."""

    def test_no_module_but_prompts_names_the_constants_or_holds_their_words(self):
        root = Path(settings.BASE_DIR)
        found = []
        for path in sorted(list((root / 'studio').rglob('*.py')) + list((root / 'cptstudio').rglob('*.py'))):
            text = path.read_text(encoding='utf-8')
            needles = ('_SITES', '_BILATERAL', 'once per site', 'a unit never stands')
            if path != root / 'studio' / 'fable' / 'prompts.py':
                needles += ('_INTERPRETATION', 'what the images showed')
            for needle in needles:
                if re.search(re.escape(needle), text):
                    found.append((str(path.relative_to(root)), needle))
        self.assertEqual(found, [])
        # control: the reading finds the kept one where it is
        source = (root / 'studio' / 'fable' / 'prompts.py').read_text(encoding='utf-8')
        self.assertIn('_INTERPRETATION', source)
        self.assertIn('what the images showed', source)
