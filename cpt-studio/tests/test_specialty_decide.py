"""D572 (the build specification 8.1): the specialty check's agreement rule, studio.fable.specialty.decide - pure, no
database. Two reads that agree decide; two that cannot answer stop for a person; any other pair asks the referee, whose
answer settles it only when it is sure and sides with one of the two - by its class for a pass, by its verdict for a
stop, and a stop only on its own verified words. Read A and the referee count "other" or "mixed" only with verified
words; read B, which has no citations, never needs them. The whole table is held against an oracle written out here by
hand, not computed by the rule under test. Synthetic values only."""
import itertools

from django.test import SimpleTestCase

from studio.fable import specialty as fs

GI, ORTHO, NEURO, VEIN = 'gastroenterology', 'orthopedic-surgery', 'neurosurgery', 'vascular-surgery-vein'
WORDS = 'right total knee arthroplasty, cemented'
REFEREE_WORDS = 'medial meniscus tear on the magnetic resonance image'


def read(verdict, *, practice=None, other=None, quote=None, page=None, quote_ok=False, sure=None, run='run'):
    return fs.Read(run=run, verdict=verdict, practice_slug=practice, other_slug=other, quote=quote, page=page,
                   quote_ok=quote_ok, sure=sure)


# the six kinds of read the oracle crosses: O ours, V other with verified words, N other with none, M mixed with
# verified words, U unsure, X missing
KINDS = {
    'O': read('ours', practice=GI),
    'V': read('other', other=ORTHO, quote=WORDS, page=2, quote_ok=True),
    'N': read('other', other=ORTHO, quote=WORDS, page=2),
    'M': read('mixed', practice=GI, other=ORTHO, quote=WORDS, page=3, quote_ok=True),
    'U': read('unsure'),
    'X': fs.Read.missing(None, fs.SHAPE),
}
# the six referees: none asked, ours and sure, other with verified words and sure, unsure, other but not sure, missing
REFEREES = {
    '-': None,
    'CO': read('ours', practice=GI, sure=True),
    'CV': read('other', other=NEURO, quote=REFEREE_WORDS, page=4, quote_ok=True, sure=True),
    'CU': read('unsure', sure=True),
    'CF': read('other', other=NEURO, quote=REFEREE_WORDS, page=4, quote_ok=True, sure=False),
    'CX': fs.Read.missing(None, fs.UNKNOWN_RUN),
}
# The oracle, written by hand. FIRST: A's kind (rows) against B's (columns O V N M U X) before any referee - 'pass',
# 'other', 'mixed', 'unsure', 'no_answer' (unsure with no answer at all) or 'ref' (the referee decides).
COLUMNS = 'OVNMUX'
FIRST = {
    'O': ('pass', 'ref', 'ref', 'ref', 'ref', 'ref'),
    'V': ('ref', 'other', 'other', 'other', 'ref', 'ref'),
    'N': ('ref', 'ref', 'ref', 'ref', 'unsure', 'unsure'),
    'M': ('ref', 'other', 'other', 'mixed', 'ref', 'ref'),
    'U': ('ref', 'ref', 'ref', 'ref', 'unsure', 'unsure'),
    'X': ('ref', 'ref', 'ref', 'ref', 'unsure', 'no_answer'),
}
# For each 'ref' cell, by hand: with a sure referee saying ours ('p' pass, 'u' unsure), then with a sure referee saying
# other on its own verified words ('o' stop, 'u' unsure). Every other referee leaves every 'ref' cell unsure.
SIDED = {('O', 'V'): 'po', ('O', 'N'): 'po', ('O', 'M'): 'po', ('O', 'U'): 'pu', ('O', 'X'): 'pu',
         ('V', 'O'): 'po', ('V', 'U'): 'uo', ('V', 'X'): 'uo',
         ('N', 'O'): 'po', ('N', 'V'): 'uo', ('N', 'N'): 'uo', ('N', 'M'): 'uo',
         ('M', 'O'): 'po', ('M', 'U'): 'uo', ('M', 'X'): 'uo',
         ('U', 'O'): 'pu', ('U', 'V'): 'uo', ('U', 'N'): 'uo', ('U', 'M'): 'uo',
         ('X', 'O'): 'pu', ('X', 'V'): 'uo', ('X', 'N'): 'uo', ('X', 'M'): 'uo'}


def outcome(decision) -> str:
    """A decision in the oracle's words."""
    if decision.needs_referee:
        return 'ref'
    if decision.outcome == fs.OURS:
        return 'pass'
    if decision.outcome == fs.UNSURE and decision.why == fs.NO_ANSWER:
        return 'no_answer'
    return decision.outcome


class AgreementTests(SimpleTestCase):
    def test_both_ours_pass_agreed(self):
        decision = fs.decide(read('ours', practice=GI), read('ours', practice=GI))
        self.assertEqual((decision.outcome, decision.settled_by, decision.specialty, decision.needs_referee),
                         (fs.OURS, fs.AGREED, GI, False))
        self.assertTrue(decision.passes)
        # two of the practice's specialties named apart: a pass, naming neither
        split = fs.decide(read('ours', practice=VEIN), read('ours', practice='bariatrics-weight-loss'))
        self.assertEqual((split.outcome, split.specialty), (fs.OURS, None))

    def test_both_other_with_verified_words_stop(self):
        decision = fs.decide(KINDS['V'], read('other', other=ORTHO))
        self.assertEqual((decision.outcome, decision.settled_by, decision.found, decision.quote, decision.page,
                          decision.needs_referee), (fs.OTHER, fs.AGREED, (ORTHO,), WORDS, 2, False))
        self.assertFalse(decision.passes)

    def test_both_mixed_stop_mixed(self):
        decision = fs.decide(KINDS['M'], read('mixed', practice=GI, other=ORTHO))
        self.assertEqual((decision.outcome, decision.settled_by, decision.quote, decision.page),
                         (fs.MIXED, fs.AGREED, WORDS, 3))

    def test_other_and_mixed_stop_other(self):
        for a, b in ((KINDS['V'], read('mixed', practice=GI, other=ORTHO)), (KINDS['M'], read('other', other=ORTHO))):
            with self.subTest(a=a.verdict, b=b.verdict):
                self.assertEqual(fs.decide(a, b).outcome, fs.OTHER)

    def test_a_other_without_verified_words_asks_the_referee(self):
        decision = fs.decide(KINDS['N'], read('other', other=ORTHO))
        self.assertTrue(decision.needs_referee)
        self.assertIsNone(decision.outcome)

    def test_both_unsure_or_missing_stop_unsure_without_a_referee(self):
        unanswered = {'unsure': KINDS['U'], 'missing': KINDS['X'], 'other without words': KINDS['N']}
        for (name_a, a), (name_b, b) in itertools.product(unanswered.items(), unanswered.items()):
            if name_b == 'other without words':
                continue  # read B needs no words: its "other" counts
            with self.subTest(a=name_a, b=name_b):
                decision = fs.decide(a, b)
                self.assertEqual((decision.outcome, decision.settled_by, decision.needs_referee),
                                 (fs.UNSURE, fs.NO_ONE, False))
                self.assertEqual(decision.why, fs.NO_ANSWER if name_a == name_b == 'missing' else '')

    def test_disagreement_asks_the_referee(self):
        for a, b in (('O', 'V'), ('O', 'U'), ('O', 'X'), ('V', 'O'), ('U', 'O'), ('X', 'O'), ('O', 'M')):
            with self.subTest(a=a, b=b):
                self.assertTrue(fs.decide(KINDS[a], KINDS[b]).needs_referee)

    def test_a_sure_referee_siding_settles(self):
        passed = fs.decide(KINDS['O'], KINDS['U'], read('ours', practice=GI, sure=True))
        self.assertEqual((passed.outcome, passed.settled_by, passed.specialty), (fs.OURS, fs.BY_REFEREE, GI))
        stopped = fs.decide(KINDS['O'], read('other', other=ORTHO), REFEREES['CV'])
        self.assertEqual((stopped.outcome, stopped.settled_by, stopped.quote, stopped.page, stopped.found),
                         (fs.OTHER, fs.BY_REFEREE, REFEREE_WORDS, 4, (NEURO, ORTHO)))
        mixed = fs.decide(KINDS['O'], read('mixed', practice=GI, other=ORTHO),
                          read('mixed', practice=GI, other=ORTHO, quote=REFEREE_WORDS, page=1, quote_ok=True, sure=True))
        self.assertEqual((mixed.outcome, mixed.found), (fs.MIXED, (ORTHO,)))

    def test_any_other_referee_answer_waits_for_a_person(self):
        cases = {'not sure': (KINDS['O'], read('other', other=ORTHO), REFEREES['CF']),
                 'unsure': (KINDS['O'], read('other', other=ORTHO), REFEREES['CU']),
                 'ours when neither said ours': (KINDS['N'], read('other', other=ORTHO), REFEREES['CO']),
                 'other unverified': (KINDS['O'], read('other', other=ORTHO),
                                      read('other', other=NEURO, quote=REFEREE_WORDS, sure=True)),
                 'other when neither said other': (KINDS['O'], KINDS['U'], REFEREES['CV']),
                 'missing': (KINDS['O'], read('other', other=ORTHO), REFEREES['CX'])}
        for name, (a, b, c) in cases.items():
            with self.subTest(referee=name):
                decision = fs.decide(a, b, c)
                self.assertEqual((decision.outcome, decision.settled_by, decision.needs_referee, decision.quote),
                                 (fs.UNSURE, fs.NO_ONE, False, None))

    def test_found_is_unique_capped_at_two_and_drops_none(self):
        two = fs.decide(KINDS['V'], read('other', other=NEURO))
        self.assertEqual(two.found, (ORTHO, NEURO))
        same = fs.decide(KINDS['V'], read('other', other=ORTHO))
        self.assertEqual(same.found, (ORTHO,))
        unnamed = fs.decide(read('other', other=fs.NONE, quote=WORDS, quote_ok=True), read('other', other=fs.NONE))
        self.assertEqual((unnamed.outcome, unnamed.found), (fs.OTHER, ()))
        capped = fs.decide(KINDS['O'], read('other', other=VEIN), read('other', other=ORTHO, quote=WORDS,
                                                                           quote_ok=True, sure=True))
        self.assertEqual(capped.found, (ORTHO, VEIN))
        self.assertEqual(len(fs.decide(KINDS['V'], read('other', other=NEURO), None).found), 2)

    def test_the_whole_table_against_an_oracle(self):
        checked = 0
        for (ka, a), (kb, b), (kc, c) in itertools.product(KINDS.items(), KINDS.items(), REFEREES.items()):
            first = FIRST[ka][COLUMNS.index(kb)]
            if first != 'ref':
                expected = first  # a referee is never read for a pair that settles
            elif kc == '-':
                expected = 'ref'
            elif kc == 'CO':
                expected = 'pass' if SIDED[(ka, kb)][0] == 'p' else 'unsure'
            elif kc == 'CV':
                expected = 'other' if SIDED[(ka, kb)][1] == 'o' else 'unsure'
            else:
                expected = 'unsure'
            with self.subTest(a=ka, b=kb, c=kc):
                decision = fs.decide(a, b, c)
                self.assertEqual(outcome(decision), expected)
                settled = {'pass': fs.AGREED, 'other': fs.AGREED, 'mixed': fs.AGREED}.get(first, fs.NO_ONE)
                if first == 'ref' and expected in ('pass', 'other'):
                    settled = fs.BY_REFEREE
                if expected != 'ref':
                    self.assertEqual(decision.settled_by, settled)
                if expected in ('other', 'mixed'):  # every stop that names another specialty shows verified words
                    self.assertTrue(decision.quote and decision.page)
            checked += 1
        self.assertEqual(checked, 6 * 6 * 6)
        self.assertEqual(sum(row.count('ref') for row in FIRST.values()), len(SIDED))
