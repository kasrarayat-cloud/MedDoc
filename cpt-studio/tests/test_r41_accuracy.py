"""Release 4.1, the accuracy follow-up's instruction fixes (D-R41-1 to D-R41-3; the lead's D564, from the review of the
owner's second accuracy test, on his "fix the class, not the document", D497 and D358).

Three sentences, each one constant of studio/fable/prompts.py that the DX texts read and neither of release 2's
(D-X-41), each naming no modifier, code or example and asking nothing itself (D511's lesson), and no code reading any
of them - the coder is unchanged otherwise (D358):
- D-R41-1, a line per site (SitesSentenceTests): READER_SYSTEM_DX's "List each code once." becomes the principle that a
  code one unit of which covers one site, done at more than one site, a modifier naming each, is listed once per site
  with that site's modifier and its own units, since a line's modifiers apply to every unit on it. The review's
  ORT-230 and ORT-216: two digits merged on one line of two units carrying both digits' modifiers, the second check's
  line beside it, so approving both billed a digit twice. The checker, which disagreed with both, is not told it;
  READER_SYSTEM keeps the sentence byte for byte. Narrowed after the mandatory refutation (D-R41-1 as amended;
  NarrowedSitesTests, OVR-1 and OVR-2): a code whose unit can cover several sites (an area, a length or a quantity
  summed across them) stays one line, and a procedure done on both sides whose code takes the bilateral modifier is
  listed as D-R41-2 says - the sentence states that precedence, since the reader is sent both.
- D-R41-2, a procedure on both sides (LinesParagraphTests): one line with the bilateral modifier when the code takes
  it, an add-on code too, unless the practice has said its payer wants a line per side; a unit never stands for a
  side. The review's NEU-227: an add-on code done on both sides billed as two units with no side, by both reads.
  Amended by the lead's D597 (round 2 of the refutation; PairedSitesTests) and restated by his D601 (its re-check's
  R2C-1; CountedUnitsTests): its units count what the code counts, each one done on both sides, the structures one unit
  covers on a side counting as one, and what is done on one side only, beyond what pairs with the other side, is its
  own line - never units counted in sites.
- D-R41-3, an interpretation billed apart (LinesParagraphTests): a radiological supervision and interpretation is billed
  apart from the procedure only when the document states what the images showed. The review's GI-227: such a line
  billed ready on "images interpreted by me" with no findings; GI-209, held for want of an interpretation, the model.
Against release 3.2's texts the DX texts gain exactly these three sentences and lose exactly "List each code once."
(OnlyRelease41SentencesTests).

The review's cases replayed (ReviewCasesTests): each through the shipped job path with a fake coder answering what the
live round's reads answered (the lines' codes, modifiers, units and statuses, in synthetic answers of this module's own
words - never the owner's documents), with the settings live runs - ICD10 'checker', the answer step off, every
category. Each asserts what the reads are sent - the class's sentence in the very request, from its constant - and that
the round still holds what the replayed answers say: no code splits, merges, adds a modifier or holds a line for these
classes; only the instruction can change the reads' answers, which a paid re-check measures, never these tests. The
class's rule beyond the review's documents (GeneralRuleTests): rounds of every category, payer and ICD-10 mode, with
other members of each class - fingers, toes, eyelids and coronary arteries; a bilateral primary and add-on of other
procedures; a supervision and interpretation with its findings - are sent the same three sentences, and a round coded
with ICD-10 off release 2's texts with none of them.

Failing first: on 3d74dea8 (release 4's records, the texts live sends) every test here fails - the reads are sent no
such sentence. Synthetic data only; nothing reaches the network."""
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
from tests.test_r3_dx_prompts import (BILATERAL, CHECKER_INSERTED, CHECKER_REPLACED, CHECKER_SYSTEM_DX_R32_SHA256,
                                      CLAIM, INTERPRETATION, LINES_R41, READER_INSERTED, READER_REPLACED,
                                      READER_SYSTEM_DX_R32_SHA256, READER_SYSTEM_SHA256, SITES, STATUS_ONCE,
                                      codes_or_digits, literals_holding, names_in, rebuilt, sentences)

# the settings the live site runs since release 3.2's install (ops/install.py: ICD10 'checker', AUTO_ANSWER 'off',
# FEATURE_SPECIALTIES ('all',)); CMS_FACTS as release 4 installs it, off (its switch-on changes no text)
LIVE = override_settings(ICD10='checker', AUTO_ANSWER='off', FEATURE_SPECIALTIES=('all',), CMS_FACTS='off')
EXAMPLE_WORDS = ('for example', 'e.g.', 'such as', 'like ')
# the lead's D601 (the re-check of the second repair, R2C-1): the bilateral line's units count what the code counts -
# the words both reads must be sent, and D597's, which counted them in sites and must be sent to neither
COUNTED_WORDS = ('Its units count what the code counts, each one done on both sides',
                 '(the structures one unit covers on a side count as one)',
                 'what is done on one side only, beyond what pairs with the other side, is its own line with the '
                 'modifier naming its side or site')
SITE_COUNTING_WORDS = ('one site done on both sides', 'the same site on each', 'more units than such sites',
                       'a site done on one side only')
CONSTANTS = {'_SITES': SITES, '_BILATERAL': BILATERAL, '_INTERPRETATION': INTERPRETATION}


def constant(name):
    """prompts.py's module-level ``name``, or None where it has none (the base tree: a failure, never an error)."""
    return vars(prompts).get(name)


def release_32(name):
    """Release 3.2's DX text ``name``, rebuilt from release 2's with release 3.2's parts (tests/test_r3_dx_prompts.py)."""
    parts = {'READER_SYSTEM_DX': (prompts.READER_SYSTEM, READER_REPLACED, READER_INSERTED),
             'CHECKER_SYSTEM_DX': (prompts.CHECKER_SYSTEM, CHECKER_REPLACED, CHECKER_INSERTED)}[name]
    return rebuilt(*parts, AssertionError)


class SitesSentenceTests(SimpleTestCase):
    """D-R41-1: one constant, in READER_SYSTEM_DX's status paragraph in place of "List each code once.", nowhere else."""

    def test_the_constant_is_the_decided_sentence(self):
        self.assertEqual(constant('_SITES'), SITES)

    def test_the_reader_takes_it_from_the_one_constant_in_place_of_list_each_code_once(self):
        self.assertIn('_SITES', names_in('READER_SYSTEM_DX'))
        self.assertEqual(literals_holding('once per site, with that site'), 1)  # the constant's own, no copy
        self.assertEqual(prompts.READER_SYSTEM_DX.count(SITES), 1)
        self.assertNotIn(STATUS_ONCE, sentences(prompts.READER_SYSTEM_DX))
        # the status paragraph is release 3.2's with exactly that sentence replaced; its diagnosis sentences kept
        old = [part for part in release_32('READER_SYSTEM_DX').split('\n\n') if part.startswith('Status meanings.')]
        new = [part for part in prompts.READER_SYSTEM_DX.split('\n\n') if part.startswith('Status meanings.')]
        self.assertEqual(len(old), 1)
        self.assertEqual(new, [old[0].replace(f' {STATUS_ONCE} ', f' {SITES} ', 1)])
        self.assertTrue(new[0].endswith(f'{SITES} The same meanings hold for each diagnosis. List each diagnosis once.'))

    def test_the_checker_is_not_told_it(self):
        # the second check disagreed with both merged lines (ORT-230, ORT-216): its text is release 3.2's but for D-R41-2
        # and D-R41-3's paragraph
        self.assertNotIn('_SITES', names_in('CHECKER_SYSTEM_DX'))
        self.assertNotIn(SITES, prompts.CHECKER_SYSTEM_DX)
        self.assertNotIn('once per site', prompts.CHECKER_SYSTEM_DX)

    def test_release_2_s_texts_keep_list_each_code_once_byte_for_byte(self):
        self.assertEqual(hashlib.sha256(prompts.READER_SYSTEM.encode('utf-8')).hexdigest(), READER_SYSTEM_SHA256)
        self.assertTrue(prompts.READER_SYSTEM.endswith(f'with the reason. {STATUS_ONCE}'))
        for name in ('READER_SYSTEM', 'CHECKER_SYSTEM'):
            with self.subTest(name=name):
                self.assertNotIn('once per site', getattr(prompts, name))

    def test_it_states_the_principle_and_names_no_modifier_code_or_example(self):
        found = constant('_SITES') or ''
        for words in ('List each code once', 'when one unit of a code covers one site', 'more than one site, a modifier '
                      'naming each site', 'once per site', "with that site's modifier and its own units",
                      "a line's modifiers apply to every unit on it"):
            with self.subTest(words=words):
                self.assertIn(words, found)
        self.assertEqual(codes_or_digits(found), [])
        for words in EXAMPLE_WORDS + ('digit', 'finger', ' toe', 'eyelid', 'coronary', 'debridement', 'repair', ' ask'):
            with self.subTest(absent=words):
                self.assertNotIn(words, found.lower())
        # the principle, then what stays one line (D-R41-1 as amended): two sentences
        self.assertEqual(len(sentences(found)), 2)


class LinesParagraphTests(SimpleTestCase):
    """D-R41-2 and D-R41-3: two constants, a paragraph of their own in both DX texts after the claim paragraph and
    before the ICD-10-CM one, in neither of release 2's."""

    def test_the_constants_are_the_decided_sentences(self):
        self.assertEqual((constant('_BILATERAL'), constant('_INTERPRETATION')), (BILATERAL, INTERPRETATION))

    def test_both_dx_texts_take_them_from_their_constants_and_no_copy(self):
        for name in ('READER_SYSTEM_DX', 'CHECKER_SYSTEM_DX'):
            with self.subTest(name=name):
                self.assertTrue({'_BILATERAL', '_INTERPRETATION'} <= set(names_in(name)))
                self.assertEqual(getattr(prompts, name).count(BILATERAL), 1)
                self.assertEqual(getattr(prompts, name).count(INTERPRETATION), 1)
        self.assertEqual(literals_holding('a unit never stands'), 1)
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

    def test_the_bilateral_sentence_s_reach_and_limits(self):
        found = constant('_BILATERAL') or ''
        for words in ('done on both sides', 'whose code takes the bilateral modifier', 'an add-on code too',
                      'is one line with that modifier', 'unless the practice has said its payer wants a line per side',
                      'a unit never stands for a side',
                      # the lead's D597 as his D601 restates it: units count what the code counts
                      *COUNTED_WORDS):
            with self.subTest(words=words):
                self.assertIn(words, found)
        for words in SITE_COUNTING_WORDS:
            with self.subTest(gone=words):
                self.assertNotIn(words, found)

    def test_the_interpretation_sentence_s_reach_and_limits(self):
        found = constant('_INTERPRETATION') or ''
        for words in ('radiological supervision and interpretation', 'apart from the procedure',
                      'only when the document states what the images showed'):
            with self.subTest(words=words):
                self.assertIn(words, found)
        self.assertNotIn('guidance', found)  # imaging guidance is no supervision and interpretation: untouched

    def test_they_name_no_code_hold_no_digit_give_no_example_and_ask_nothing(self):
        for name, count in (('_BILATERAL', 2), ('_INTERPRETATION', 1)):  # (the bilateral sentence two since D597)
            found = constant(name) or ''
            with self.subTest(name=name):
                self.assertTrue(found)
                self.assertEqual(codes_or_digits(found), [])
                self.assertEqual(len(sentences(found)), count)
                for words in EXAMPLE_WORDS + (' ask', 'question'):
                    self.assertNotIn(words, found.lower())


class OnlyRelease41SentencesTests(SimpleTestCase):
    """Against release 3.2's texts (the 3.2 rebuild, by its sha256: what live sends since release 3.2's install), each
    DX text gains exactly release 4.1's sentences, in order, and loses exactly the one the reader's replaces."""

    def test_each_text_gains_release_4_1_s_sentences_and_loses_only_what_they_replace(self):
        for name, sha256, gained, lost in (
                # (the narrowed site sentence is two sentences, D-R41-1 as amended; the bilateral one two since the
                # lead's D597)
                ('READER_SYSTEM_DX', READER_SYSTEM_DX_R32_SHA256,
                 [*sentences(BILATERAL), INTERPRETATION, *sentences(SITES)], [STATUS_ONCE]),
                ('CHECKER_SYSTEM_DX', CHECKER_SYSTEM_DX_R32_SHA256, [*sentences(BILATERAL), INTERPRETATION], [])):
            text_32 = release_32(name)
            old, new = sentences(text_32), sentences(getattr(prompts, name))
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
# which sentence each case's class is: the reader's alone (D-R41-1) or both reads' (D-R41-2, D-R41-3)
CASE_SENTENCES = {'ORT-230': ('_SITES',), 'ORT-216': ('_SITES',), 'NEU-227': ('_BILATERAL',),
                  'GI-227': ('_INTERPRETATION',)}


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

    def assert_told(self, fake, names):
        """Each name's sentence is in the request the reader is sent and, but for _SITES, the checker's - once, as its
        constant has it (None on a tree that has none: a failure); and the reader is no longer told "List each code
        once." as a sentence of its own."""
        (reader_role, reader_system, _), (checker_role, checker_system, _) = self.texts(fake)
        self.assertEqual((reader_role, checker_role), ('reader', 'checker'))
        self.assertEqual((reader_system, checker_system), (prompts.READER_SYSTEM_DX, prompts.CHECKER_SYSTEM_DX))
        for name in names:
            sentence = CONSTANTS[name]
            with self.subTest(sentence=name):
                self.assertEqual(constant(name), sentence)
                self.assertEqual(reader_system.count(sentence), 1)
                self.assertEqual(checker_system.count(sentence), 0 if name == '_SITES' else 1)
        self.assertNotIn(STATUS_ONCE, sentences(reader_system))

    def lines(self, round_):
        return [(row['line'], row['code'], row['modifiers'], row['units'], row['status']) for row in round_.codes]


class ReviewCasesTests(RoundCase):
    """The review's four cases, replayed: what the reads are told, and what the round holds of the replayed answers."""

    def test_each_review_case_s_reads_are_told_its_class_s_sentence_and_the_round_holds_what_they_answered(self):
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
    # (REPAIR-1, OVR-1: 'eyelids' was 15823 on E1 and E3 - both upper eyelids, a bilateral procedure, which D-R41-2
    # governs, not a member of the site class; it stays here as what it is)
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
    """The class's rule beyond the review's documents: every round coded with ICD-10 on - every category, payer and
    mode, any member of each class - is told the same three sentences; a round coded with ICD-10 off none."""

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
                self.assert_told(fake, ('_SITES', '_BILATERAL', '_INTERPRETATION'))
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


# The refutation's OVR-1 and OVR-2 (wf_cd610696-393; its overreach lens's synthetic notes): (category, insurance, the
# replayed reader's lines as the narrowed sentence directs - one line each -, what the round must hold)
NARROWED = {
    'OVR-1: carpal tunnel release, both wrists (bilateral indicator 1)': (
        f.ORTHOPEDICS, 'medicare', [synthetic_code('64721', modifiers=('50',))], [('64721', ['50'], 1)]),
    'OVR-1: distal first metatarsal osteotomy, both great toes': (
        f.ORTHOPEDICS, 'commercial', [synthetic_code('28296', modifiers=('50',))], [('28296', ['50'], 1)]),
    'OVR-1: both upper eyelids': (
        f.SYNTHETIC_CATEGORY, 'medicare', [synthetic_code('15823', modifiers=('50',))], [('15823', ['50'], 1)]),
    'OVR-2: debridement of two leg ulcers of one depth, the area summed': (
        f.SYNTHETIC_CATEGORY, 'medicare', [synthetic_code('11042')], [('11042', [], 1)]),
    'OVR-2: a decompression on both sides of one segment (bilateral indicator 2)': (
        f.NEUROSURGERY, 'medicare', [synthetic_code('63047')], [('63047', [], 1)]),
    'the class itself: two toes of one foot, a line each': (
        f.ORTHOPEDICS, 'commercial', [synthetic_code('28285', modifiers=('T6',)), synthetic_code('28285', modifiers=('T7',))],
        [('28285', ['T6'], 1), ('28285', ['T7'], 1)]),
}


class NarrowedSitesTests(RoundCase):
    """D-R41-1 as amended (OVR-1, OVR-2): the site sentence never splits a procedure done on both sides that the
    bilateral sentence governs, nor a code whose units count an area, a length or a quantity summed across its sites -
    it says so itself, by principle (no code, modifier or example), so the reader, sent both sentences, is told which
    one governs; the checker, told the bilateral sentence alone, is still not told it."""

    def test_the_sentence_states_its_two_limits_and_yields_to_the_bilateral_sentence(self):
        found = constant('_SITES') or ''
        for words in ('when one unit of a code covers one site',
                      'A code whose unit can cover several sites, counting an area, a length or a quantity summed '
                      'across them, stays one line',
                      'a procedure done on both sides whose code takes the bilateral modifier is listed as said above'):
            with self.subTest(words=words):
                self.assertIn(words, found)
        # "as said above" is true where the reader reads it: the bilateral sentence's paragraph comes before it
        text = prompts.READER_SYSTEM_DX
        self.assertLess(text.index(BILATERAL), text.index(found) if found in text else -1)
        # the bilateral sentence is unchanged, and the checker is told it alone
        self.assertEqual(constant('_BILATERAL'), BILATERAL)
        self.assertNotIn(found, prompts.CHECKER_SYSTEM_DX)

    def test_the_refutation_s_cases_reads_are_told_it_and_the_round_holds_one_line_each(self):
        for case, (slug, insurance, codes, held) in NARROWED.items():
            reader = f.reader_result(codes, diagnoses=[f.diagnosis('Z00.00', 'ready')])
            checker = f.checker_result([synthetic_review(f'L{n}', item['code'], units=item['units'],
                                                         modifiers=item['modifiers'])
                                        for n, item in enumerate(codes, start=1)],
                                       diagnosis_reviews=[f.dx_review('D1', 'Z00.00')])
            with self.subTest(case=case), LIVE:
                round_, fake = self.round_of(slug, insurance, reader, checker)
                self.assertEqual(round_.state, models.CodingRound.DONE)
                (_, reader_system, _), (_, checker_system, _) = self.texts(fake)
                self.assertIn('A code whose unit can cover several sites', reader_system)
                self.assertIn('is listed as said above', reader_system)
                self.assertEqual(reader_system.count(BILATERAL), 1)
                self.assertEqual(checker_system.count(BILATERAL), 1)
                self.assertNotIn('A code whose unit can cover several sites', checker_system)
                # no code acts on the sentence (D358): the round holds the replayed lines, all ready
                self.assertEqual([(row['code'], row['modifiers'], row['units']) for row in round_.codes],
                                 [(code, list(modifiers), units) for code, modifiers, units in held])
                self.assertEqual({row['status'] for row in round_.codes}, {'ready'})


# Round 2 of the refutation, SENT-1, and the lead's D597 (D-R41-2 as amended): a code that takes the bilateral modifier
# done on both sides with unequal sites per side - the lens's shapes (its synthetic notes, refute-2/sentences) - and the
# controls that must stay right: (category, insurance, the replayed lines as the amended sentence directs them - one
# unit per pair of matching sites on the bilateral line, an unpaired site its own line with its modifier -, what the
# round must hold: code, modifiers, units)
PAIRED = {
    'hammertoe: the left 2nd and 3rd toes and the right 2nd toe (one pair, one toe alone)': (
        f.ORTHOPEDICS, 'medicare',
        [synthetic_code('28285', modifiers=('50',)), synthetic_code('28285', modifiers=('T2',))],
        [('28285', ['50'], 1), ('28285', ['T2'], 1)]),
    'tendon sheaths: the right middle and ring fingers and the left middle finger': (
        f.ORTHOPEDICS, 'commercial',
        [synthetic_code('20550', modifiers=('50',)), synthetic_code('20550', modifiers=('F8',))],
        [('20550', ['50'], 1), ('20550', ['F8'], 1)]),
    'puncta: the right lower, the left lower and the right upper': (
        f.SYNTHETIC_CATEGORY, 'medicare',
        [synthetic_code('68761', modifiers=('50',)), synthetic_code('68761', modifiers=('E3',))],
        [('68761', ['50'], 1), ('68761', ['E3'], 1)]),
    'an additional level on both sides and another on the right alone': (
        f.NEUROSURGERY, 'commercial',
        [synthetic_code('64483', modifiers=('50',)), synthetic_code('64484', modifiers=('50',)),
         synthetic_code('64484', modifiers=('RT',))],
        [('64483', ['50'], 1), ('64484', ['50'], 1), ('64484', ['RT'], 1)]),
    'control: NEU-227, a bilateral primary and its add-on at two levels on both sides': (
        f.NEUROSURGERY, 'commercial',
        [synthetic_code('64483', modifiers=('50',)), synthetic_code('64484', units=2, modifiers=('50',))],
        [('64483', ['50'], 1), ('64484', ['50'], 2)]),
    'control: equal pairs, the 2nd and 3rd toes of both feet': (
        f.ORTHOPEDICS, 'medicare', [synthetic_code('28285', units=2, modifiers=('50',))], [('28285', ['50'], 2)]),
}


class PairedSitesTests(RoundCase):
    """Round 2's SENT-1 and the lead's D597, as his D601 restates it: a line with the bilateral modifier counts what the
    code counts, each unit one of it done on both sides, and what is done on one side only, beyond what pairs with the
    other side, is its own line with the modifier naming its side or site - said by principle (no code, modifier name or
    example) in the bilateral sentence, which both reads are sent, so the checker gets the precedence the reader's site
    sentence yields to. D597's shapes stay as they were: one bilateral unit for each structure done on both sides, the
    rest each side's own line."""

    def test_the_bilateral_sentence_pairs_sites_in_both_texts_and_the_site_sentence_yields_to_it(self):
        found = constant('_BILATERAL') or ''
        for words in COUNTED_WORDS:
            with self.subTest(words=words):
                self.assertIn(words, found)
        for name in ('READER_SYSTEM_DX', 'CHECKER_SYSTEM_DX'):
            with self.subTest(text=name):
                self.assertEqual(getattr(prompts, name).count(found), 1)  # the checker is told what the reader is
        reader = prompts.READER_SYSTEM_DX
        sites = constant('_SITES') or ''
        self.assertIn('a procedure done on both sides whose code takes the bilateral modifier is listed as said above',
                      sites)
        self.assertLess(reader.index(found), reader.index(sites))  # "as said above" names this sentence
        self.assertEqual(codes_or_digits(found), [])

    def test_the_lens_s_shapes_and_the_controls_are_told_it_by_both_reads_and_kept_as_replayed(self):
        for case, (slug, insurance, codes, held) in PAIRED.items():
            reader = f.reader_result(codes, diagnoses=[f.diagnosis('Z00.00', 'ready')])
            checker = f.checker_result([synthetic_review(f'L{n}', item['code'], units=item['units'],
                                                         modifiers=item['modifiers'])
                                        for n, item in enumerate(codes, start=1)],
                                       diagnosis_reviews=[f.dx_review('D1', 'Z00.00')])
            with self.subTest(case=case), LIVE:
                round_, fake = self.round_of(slug, insurance, reader, checker)
                self.assertEqual(round_.state, models.CodingRound.DONE)
                (_, reader_system, _), (_, checker_system, _) = self.texts(fake)
                for system in (reader_system, checker_system):
                    for words in COUNTED_WORDS:
                        self.assertIn(words, system)
                # no code acts on the sentence (D358): the round holds the replayed lines, all ready
                self.assertEqual([(row['code'], row['modifiers'], row['units']) for row in round_.codes],
                                 [(code, list(modifiers), units) for code, modifiers, units in held])
                self.assertEqual({row['status'] for row in round_.codes}, {'ready'})


# The re-check of the second repair, R2C-1, and the lead's D601 (D-R41-2 as restated): a code that takes the bilateral
# modifier whose ONE unit covers several structures on a side, done on both sides with structures that differ or are
# unequal between the sides - the re-check's five shapes (its synthetic notes, recheck-2) - which D597's words split or
# multiplied: (category, insurance, the replayed lines as the restated sentence directs them - one bilateral line, its
# units what the code counts -, what the round must hold: code, modifiers, units)
COUNTED = {
    "plantar common digital nerves: the left foot's 2nd and 3rd spaces and the right foot's 3rd": (
        f.ORTHOPEDICS, 'commercial', [synthetic_code('64455', modifiers=('50',))], [('64455', ['50'], 1)]),
    'genicular nerve branches of both knees, three on each': (
        f.ORTHOPEDICS, 'commercial', [synthetic_code('64454', modifiers=('50',))], [('64454', ['50'], 1)]),
    'the first vein treated in each leg, a different vein on each': (
        f.SYNTHETIC_CATEGORY, 'medicare', [synthetic_code('36475', modifiers=('50',))], [('36475', ['50'], 1)]),
    'neck muscles of one side, two on each side, different on each': (
        f.NEUROSURGERY, 'commercial', [synthetic_code('64616', modifiers=('50',))], [('64616', ['50'], 1)]),
    'facet joint nerves at four levels on both sides: the third and any additional levels one unit': (
        f.NEUROSURGERY, 'commercial',
        [synthetic_code('64493', modifiers=('50',)), synthetic_code('64494', modifiers=('50',)),
         synthetic_code('64495', modifiers=('50',))],
        [('64493', ['50'], 1), ('64494', ['50'], 1), ('64495', ['50'], 1)]),
}


class CountedUnitsTests(RoundCase):
    """The re-check's R2C-1 and the lead's D601: the bilateral sentence counts a line's units as the code counts them -
    the structures one unit of the code covers on a side count as one, however many - never in sites, so a code whose one
    unit covers several structures on a side stays one bilateral line of one unit, nothing on one side beyond what pairs;
    by the principle D-R41-2 records (no code, modifier or example), the same text to both reads, the reader's site
    sentence still deferring to it. The replays are scripted reads: they hold what both reads are told and that the job
    path keeps the right lines, not what the live model writes (the paid re-check's)."""

    def test_the_bilateral_sentence_counts_what_the_code_counts_in_both_texts_and_no_longer_sites(self):
        found = constant('_BILATERAL') or ''
        self.assertEqual(found, BILATERAL)
        for words in COUNTED_WORDS:
            with self.subTest(words=words):
                self.assertIn(words, found)
        for name in ('READER_SYSTEM_DX', 'CHECKER_SYSTEM_DX'):
            text = getattr(prompts, name)
            with self.subTest(text=name):
                self.assertEqual(text.count(found), 1)  # both reads the same sentence, once
                for words in SITE_COUNTING_WORDS:
                    self.assertNotIn(words, text)
        sites = constant('_SITES') or ''
        self.assertEqual(sites, SITES)  # the site sentence unchanged, still deferring to the bilateral one
        self.assertIn('is listed as said above', sites)
        self.assertLess(prompts.READER_SYSTEM_DX.index(found), prompts.READER_SYSTEM_DX.index(sites))
        self.assertEqual(codes_or_digits(found), [])
        self.assertEqual(len(sentences(found)), 2)

    def test_the_recheck_s_shapes_are_told_it_by_both_reads_and_kept_one_bilateral_line_of_one_unit(self):
        for case, (slug, insurance, codes, held) in COUNTED.items():
            reader = f.reader_result(codes, diagnoses=[f.diagnosis('Z00.00', 'ready')])
            checker = f.checker_result([synthetic_review(f'L{n}', item['code'], units=item['units'],
                                                         modifiers=item['modifiers'])
                                        for n, item in enumerate(codes, start=1)],
                                       diagnosis_reviews=[f.dx_review('D1', 'Z00.00')])
            with self.subTest(case=case), LIVE:
                round_, fake = self.round_of(slug, insurance, reader, checker)
                self.assertEqual(round_.state, models.CodingRound.DONE)
                (_, reader_system, _), (_, checker_system, _) = self.texts(fake)
                for system in (reader_system, checker_system):
                    for words in COUNTED_WORDS:
                        self.assertIn(words, system)
                    for words in SITE_COUNTING_WORDS:
                        self.assertNotIn(words, system)
                # no code acts on the sentence (D358): the round holds the replayed lines, all ready
                self.assertEqual([(row['code'], row['modifiers'], row['units']) for row in round_.codes],
                                 [(code, list(modifiers), units) for code, modifiers, units in held])
                self.assertEqual({row['status'] for row in round_.codes}, {'ready'})


class NoCodeReadsThemTests(SimpleTestCase):
    """D358: the three sentences are instructions alone - no module but prompts.py names their constants or holds their
    words, so nothing acts on a line for them."""

    def test_no_module_but_prompts_names_the_constants_or_holds_their_words(self):
        root = Path(settings.BASE_DIR)
        found = []
        for path in sorted(list((root / 'studio').rglob('*.py')) + list((root / 'cptstudio').rglob('*.py'))):
            if path == root / 'studio' / 'fable' / 'prompts.py':
                continue
            text = path.read_text(encoding='utf-8')
            for needle in ('_SITES', '_BILATERAL', '_INTERPRETATION', 'once per site', 'a unit never stands',
                           'what the images showed'):
                if re.search(re.escape(needle), text):
                    found.append((str(path.relative_to(root)), needle))
        self.assertEqual(found, [])
        # control: the reading finds them where they are
        source = (root / 'studio' / 'fable' / 'prompts.py').read_text(encoding='utf-8')
        for needle in ('_SITES', '_BILATERAL', '_INTERPRETATION'):
            with self.subTest(control=needle):
                self.assertIn(needle, source)
