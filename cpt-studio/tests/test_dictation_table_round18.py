"""THE TWO CARD SENTENCES B6p ADDED, TRUE OF EVERY INPUT (lane B's B6q: the lead's D918 under D912's stopping rule;
refute-r18/WORDS-FINDINGS.txt - round 18's R18-WORDS-2 and R18-WORDS-1, with their verifiers' inputs). Made-up words
only; pure - nothing is sent anywhere, every answer a fixture.

- Q1 (R18-WORDS-2): when a failing source's two readings are the same words and its labels point at them in MORE THAN ONE
  line of the dictation - they straddle a line break, whatever line it names - the card says so ('same_lines'), never
  that its labels point at them "in another line of your dictation than the one it names" (false of the words inside the
  line it names, and of words in two lines). Labels whose words all lie in ONE line other than the one it names keep
  'same_other_line' byte for byte. The cell's card, the fact flag's detail and the aside card read the one sentence.
- Q2 (R18-WORDS-1): a VALID correction one of whose kept copies' labels fail links none of them (all or nothing), and its
  card's "The words it kept instead: ..." names EVERY kept copy, in the writer's order - a copy whose labels are valid by
  its words, one whose labels fail by its two readings - exactly as its aside card names the same kept_as when the
  entry's own labels fail. Both copies valid (linked), a single failing copy, a single valid copy: as before."""
from __future__ import annotations

from django.test import SimpleTestCase

from tests import dictation_answer_walk as aw
from tests import dictation_table_support as tables
from tests.test_dictation_table_check_exact import at, cell_texts
from tests.test_dictation_table_round16 import (GROUPED, KEEP_OWN, ROW2, answer, both, card, cell, draft, junction, n2,
                                                no_labels, proximal, src)
from tests.test_dictation_table_round17 import ASIDE_DETAIL, ASIDE_TAIL, KEEP_ASIDE, SC_TEXTS, asides

# R18-WORDS-2's realistic neighbour (its verifier's T3, T4, T7): the recogniser split row 2's diameter '5 millimeters.'
# across S3 and S4
SPLIT = ('Venous duplex of the right leg for reflux.',
         'The common femoral and femoral veins are compressible with no reflux.',
         'Diameters, great saphenous vein at the junction 6 millimeters, proximal thigh 5',
         'millimeters. Reflux, junction .5 seconds, proximal thigh 5 seconds.',
         'Reflux in the great saphenous vein.')
# the same split with a line of ONE word between: '5' ends S3, 'millimeters.' is all of S4, 'Reflux,' begins S5
THREE = ('Venous duplex of the right leg for reflux.',
         'The common femoral and femoral veins are compressible with no reflux.',
         'Diameters, great saphenous vein at the junction 6 millimeters, proximal thigh 5',
         'millimeters.',
         'Reflux, junction .5 seconds, proximal thigh 5 seconds.',
         'Reflux in the great saphenous vein.')
DIAMETER2 = 'Superficial veins, row 2, Diameter'
NOT_FOUND_CHOICES = [KEEP_OWN, 'Type it as it should read', 'Delete it']
# this test's own wording of a same-words reading (the lead's D912 P2 (ii); B6q's Q1)
LINES = 'its labels point at them in more than one line of your dictation, and it names only one'
OTHER_LINE = 'its labels point at them in another line of your dictation than the one it names'
STRICT = ('W1', 'W2', 'W3', 'W4', 'W5', 'GUARD', 'DEAD', 'LABEL_AMBIGUOUS', 'UNREAD', 'DRAFT_UNREADABLE', 'TRUNCATED')


def same(quoted, where):
    return f"the writer's labels and its words name the same words, '{quoted}', but {where}"


def said(texts):
    """[(segment label, word)] of ``texts`` in transcript order - this test's own reading."""
    return [(f'S{number}', token) for number, text in enumerate(texts, 1) for token in text.split()]


def edges(texts, segment):
    """(first, last) position of ``segment``'s words."""
    own = [position for position, (label, _) in enumerate(said(texts)) if label == segment]
    return own[0], own[-1]


def on(texts, segment, positions):
    """A source naming ``segment`` whose labels are those of ``positions`` and whose words are the words said there - the
    same words, wherever they lie."""
    words = said(texts)
    return {'segment': segment, 'tags': [tables.label(p) for p in positions],
            'words': ' '.join(words[p][1] for p in positions)}


def lines_of(texts, positions):
    return [said(texts)[p][0] for p in positions]


def across(texts, before=1, after=1):
    """The last ``before`` words of S3 and the first ``after`` of S4."""
    _, last = edges(texts, 'S3')
    first, _ = edges(texts, 'S4')
    return list(range(last - before + 1, last + 1)) + list(range(first, first + after))


def grouped_rows(texts, failing):
    """Row 1 valid; row 2's Reflux cell cites ``failing`` alone (the verifier's T1, T2, T5, T6)."""
    return [junction(texts, [cell('reflux', src(texts, 'S4', '.5 seconds,'))]), proximal(texts, [cell('reflux', failing)])]


def split_rows(texts, *diameter, reflux_segment='S4'):
    """Row 1 valid; row 2's Diameter cell cites ``diameter`` (the verifier's T3, T4, T7)."""
    return [[cell('vein', src(texts, 'S3', 'great saphenous vein at the junction')),
             cell('diameter', src(texts, 'S3', '6 millimeters,')),
             cell('reflux', src(texts, reflux_segment, '.5 seconds,'))],
            [cell('vein', src(texts, 'S3', 'proximal thigh')), cell('diameter', *diameter),
             cell('reflux', src(texts, reflux_segment, '5 seconds.'))]]


def walked(test, drafts):
    for made in drafts:
        with test.subTest(draft=made.case['name']):
            result = aw.walk(made, cap=400)
            bad = {code: count for code, count in result['tally'].items() if code.startswith(STRICT)}
            test.assertEqual(bad, {}, result['examples'])
            test.assertGreater(result['tally']['presses'], 0)


class Q1TheSameWordsCardSaysWhereTrulyTests(SimpleTestCase):
    """R18-WORDS-2: at f41247e17 _same_kind gave 'same_other_line' when ANY label lay outside the line the source names,
    and its sentence said the labels point at THEM - all the words - in another line than the one it names: false when
    the labels straddle a line break. Now labels whose words lie in more than one line say so, whatever line it names;
    labels whose words lie in one other line keep their sentence."""
    maxDiff = None

    def cards(self, name, texts, rows, place):
        written = draft(name, texts, answer(texts, rows)).evaluate()
        self.assertTrue(written.readable, written.reason)
        return written, [(label, choices) for label, _, choices in n2(written) if label.startswith(place)]

    def test_r18_words_2_labels_straddling_the_line_it_names_say_more_than_one_line(self):
        """The verifier's T1, T2 (GROUPED: 'millimeters.' ends S3, 'Reflux,' begins S4; the source names either line)
        and T5 (three words, two inside the line it names)."""
        g = GROUPED
        for name, positions, names in (('T1 names S4', across(g), 'S4'), ('T2 names S3', across(g), 'S3'),
                                       ('T5 two of three in S4', across(g, after=2), 'S4')):
            with self.subTest(case=name):
                failing = on(g, names, positions)
                lines = lines_of(g, positions)
                self.assertIn(names, lines, 'some of its labels ARE in the line it names')
                self.assertGreater(len(set(lines)), 1, 'and some are not: they straddle a line break')
                written, found = self.cards(name, g, grouped_rows(g, failing), ROW2)
                self.assertEqual(found, [(card(ROW2, same(failing['words'], LINES)), NOT_FOUND_CHOICES)])
                self.assertEqual(cell_texts(written, 'reflux'), ['.5 seconds,', ''], 'the cell prints nothing')
                self.assertFalse(written.can_sign())
        self.assertEqual(on(g, 'S4', across(g))['words'], 'millimeters. Reflux,')
        self.assertEqual(on(g, 'S4', across(g, after=2))['words'], 'millimeters. Reflux, junction')

    def test_r18_words_2_a_value_the_recogniser_split_across_two_lines_cited_as_one_source(self):
        """The verifier's T3 and T4: '5 millimeters.' split across S3 and S4, cited as ONE source naming either line."""
        s = SPLIT
        for names in ('S3', 'S4'):
            with self.subTest(names=names):
                failing = on(s, names, across(s))
                self.assertEqual(failing['words'], '5 millimeters.')
                self.assertEqual(lines_of(s, across(s)), ['S3', 'S4'])
                written, found = self.cards(f'T split names {names}', s, split_rows(s, failing), DIAMETER2)
                self.assertEqual(found, [(card(DIAMETER2, same('5 millimeters.', LINES)), NOT_FOUND_CHOICES)])
                self.assertEqual(cell_texts(written, 'diameter'), ['6 millimeters,', ''])

    def test_labels_in_two_lines_neither_the_one_it_names_say_more_than_one_line(self):
        """A neighbour: the labels straddle S3 and S4 and the source names a third line - 'in another line' (one line)
        was not true of words in two."""
        for texts, place, rows in ((GROUPED, ROW2, lambda failing: grouped_rows(GROUPED, failing)),
                                   (SPLIT, DIAMETER2, lambda failing: split_rows(SPLIT, failing))):
            with self.subTest(place=place):
                failing = on(texts, 'S5', across(texts))
                self.assertNotIn('S5', lines_of(texts, across(texts)))
                _, found = self.cards(f'two lines names S5 {place}', texts, rows(failing), place)
                self.assertEqual(found, [(card(place, same(failing['words'], LINES)), NOT_FOUND_CHOICES)])

    def test_labels_in_three_lines_say_more_than_one_line(self):
        """A neighbour: '5' ends S3, 'millimeters.' is all of S4, 'Reflux,' begins S5 - the source naming S4."""
        t = THREE
        _, last = edges(t, 'S3')
        positions = [last, last + 1, last + 2]
        self.assertEqual(lines_of(t, positions), ['S3', 'S4', 'S5'])
        failing = on(t, 'S4', positions)
        self.assertEqual(failing['words'], '5 millimeters. Reflux,')
        _, found = self.cards('three lines', t, split_rows(t, failing, reflux_segment='S5'), DIAMETER2)
        self.assertEqual(found, [(card(DIAMETER2, same('5 millimeters. Reflux,', LINES)), NOT_FOUND_CHOICES)])

    def test_control_labels_in_one_other_line_keep_their_sentence_byte_for_byte(self):
        """The verifier's T6: both labels in S3, the source names S4 - 'same_other_line', exactly as at f41247e17."""
        g = GROUPED
        positions = at(g, 'S3', '5 millimeters.')
        failing = on(g, 'S4', positions)
        self.assertEqual(lines_of(g, positions), ['S3', 'S3'])
        _, found = self.cards('T6 one other line', g, grouped_rows(g, failing), ROW2)
        self.assertEqual(found, [(
            "Superficial veins, row 2, Reflux: the writer's labels and its words name the same words, '5 millimeters.', "
            "but its labels point at them in another line of your dictation than the one it names. Nothing prints here "
            "until you answer.", NOT_FOUND_CHOICES)])
        self.assertEqual(found[0][0], card(ROW2, same('5 millimeters.', OTHER_LINE)))

    def test_control_the_split_value_cited_as_two_valid_sources_prints_and_asks_nothing(self):
        """The verifier's T7."""
        s = SPLIT
        first, last = across(s)
        written, found = self.cards('T7 two valid', s, split_rows(s, on(s, 'S3', [first]), on(s, 'S4', [last])),
                                    DIAMETER2)
        self.assertEqual(found, [])
        self.assertEqual(n2(written), [])
        self.assertEqual(cell_texts(written, 'diameter'), ['6 millimeters,', '5 millimeters.'])

    def rows(self):
        g = GROUPED
        return [junction(g, [cell('reflux', src(g, 'S4', '.5 seconds,'))]),
                proximal(g, [cell('reflux', src(g, 'S4', '5 seconds.'))])]

    def test_the_fact_flags_detail_reads_the_same_sentence(self):
        """The verifier's T8: a fact cited by the straddling source."""
        g = GROUPED
        raw = answer(g, self.rows())
        raw['facts'] = [dict(fact, status='dictated', missing='', sources=[on(g, 'S4', across(g))])
                        if fact['fact'] == 'reflux_times' else fact for fact in raw['facts']]
        written = draft('T8 fact', g, raw).evaluate()
        item = next(item for item in written.review()['items'] if item['id'] == 'fact:reflux_times:')
        self.assertEqual(item['detail'], "The writer's labels and its words disagree: "
                                         + same('millimeters. Reflux,', LINES))

    def test_the_aside_card_reads_the_same_sentence(self):
        """The verifier's T9: a filler set aside by the straddling source - its aside card."""
        g = GROUPED
        entry = dict(on(g, 'S4', across(g)), why='filler', kept_as=[])
        written = draft('T9 aside', g, answer(g, self.rows(), set_aside=[entry])).evaluate()
        writer = written.answer['set_aside'][0]['id']
        self.assertEqual(asides(written), [(
            f'aside:{writer}', f"Filler, set aside by the writer: {same('millimeters. Reflux,', LINES)}. {ASIDE_TAIL}",
            ASIDE_DETAIL, [('keep_aside', KEEP_ASIDE, {'op': 'keep_aside', 'entry': writer})])])

    def test_the_strict_walk_judges_every_answer_of_these_drafts(self):
        """B6j's strict walk with B6m's W5: every answer changes only what it names, no item closes unless an act names
        it, no dead state."""
        g, s = GROUPED, SPLIT
        walked(self, [draft('walk T1', g, answer(g, grouped_rows(g, on(g, 'S4', across(g))))),
                      draft('walk T4', s, answer(s, split_rows(s, on(s, 'S4', across(s))))),
                      draft('walk two lines', g, answer(g, grouped_rows(g, on(g, 'S5', across(g)))))])


# --- Q2 (R18-WORDS-1): the verifier's K1-K4, A1 and controls; SC_TEXTS' S4: Reflux,(32) junction(33) 5(34) seconds,(35)
# no,(36) .5(37) seconds,(38) proximal(39) thigh(40) 5(41) seconds.(42) ---------------------------------------------
S = SC_TEXTS
NO = at(S, 'S4', 'no,')[0]
PROXIMAL = at(S, 'S4', 'proximal')[0]
VALID_P5 = src(S, 'S4', '.5')
VALID_SECONDS = src(S, 'S4', 'seconds,', 2)
VALID_WHOLE = src(S, 'S4', '.5 seconds,')
FAIL_ON_NO = src(S, 'S4', 'seconds,', 2, tags=[tables.label(NO)])                # labels on 'no,', words 'seconds,'
FAIL_NOT_LABEL = src(S, 'S4', 'seconds,', 2, tags=['zz'])                         # a label not of this dictation
FAIL_ON_PROXIMAL = src(S, 'S4', 'seconds,', 2, tags=[tables.label(PROXIMAL)])    # labels on 'proximal'
SINGLE_FAIL = src(S, 'S4', '.5 seconds,', words='5 seconds,')                    # labels right, the quote slipped
KEPT = 'The words it kept instead: {kept}.'
SC_ROWS = [junction(S, [cell('reflux', src(S, 'S4', '.5 seconds,'))]),
           proximal(S, [cell('reflux', src(S, 'S4', '5 seconds.'))])]
SHIFTED = [tables.label(p + 1) for p in at(S, 'S4', '5 seconds, no,')]  # the entry's own labels shifted +1: they fail


def correction(kept_as, tags=None):
    """The self-correction '5 seconds, no,' (its labels ``tags``; None: valid) and its kept copies ``kept_as``."""
    return dict(src(S, 'S4', '5 seconds, no,', tags=tags), why='self_correction', kept_as=list(kept_as))


class Q2TheKeptReadingsNameEveryKeptCopyTests(SimpleTestCase):
    """R18-WORDS-1: at f41247e17 a valid correction's card named only its kept copies whose labels fail, while a
    correction links its kept copies all or nothing - so with one valid copy and one failing, nothing linked and "The
    words it kept instead: ..." read as the whole list while the valid copy's words were named nowhere as kept; and the
    aside card (_kept_said) named the same kept_as whole. Now both cards name every kept copy alike."""
    maxDiff = None

    def evaluated(self, name, entry):
        written = draft(name, S, answer(S, SC_ROWS, set_aside=[entry])).evaluate()
        self.assertTrue(written.readable, written.reason)
        return written

    def card_of(self, written):
        """(kept_readings of its entry items, [(list, words, kept_as_words, choices)] of its entries)."""
        writer = written.answer['set_aside'][0]['id']
        mine = {f'entry:{each.id}' for each in written.entries if each.writer_id == writer}
        readings = [item.get('kept_readings') for item in written.open if item['id'] in mine]
        review = written.review()
        entries = [(where, each['words'], each['kept_as_words'], [c['label'] for c in each['choices']])
                   for where in ('not_in_note', 'used_and_set_aside') for each in review[where]
                   if each['words'] == '5 seconds, no,']
        return readings, entries

    def test_r18_words_1_one_valid_copy_and_one_failing_both_named_in_the_writers_order(self):
        """The verifier's K1-K4."""
        cases = {
            'K1': ([VALID_P5, FAIL_ON_NO], "'.5'; " + both('no,', 'seconds,')),
            'K2 reversed': ([FAIL_ON_NO, VALID_P5], both('no,', 'seconds,') + "; '.5'"),
            'K3 not a label': ([VALID_P5, FAIL_NOT_LABEL], "'.5'; " + no_labels('seconds,')),
            'K4 the whole value and a stray': ([VALID_WHOLE, FAIL_ON_PROXIMAL],
                                               "'.5 seconds,'; " + both('proximal', 'seconds,')),
        }
        for name, (kept_as, kept) in cases.items():
            with self.subTest(case=name):
                written = self.evaluated(name, correction(kept_as))
                readings, entries = self.card_of(written)
                self.assertEqual(readings, [KEPT.format(kept=kept)])
                # nothing else moves: nothing linked (all or nothing), its one answer, what prints, no aside card
                self.assertEqual(entries, [('not_in_note', '5 seconds, no,', '', ['Leave it out'])])
                self.assertEqual(cell_texts(written, 'reflux'), ['.5 seconds,', '5 seconds.'])
                self.assertEqual(asides(written), [])

    def test_r18_words_1_its_card_and_the_aside_card_say_the_same_of_the_same_kept_as(self):
        """The verifier's A1: the entry itself failing (its labels shifted +1), kept as K1 - its aside card's words kept
        instead are, word for word, the valid entry's card's."""
        valid = self.evaluated('A1 valid', correction([VALID_P5, FAIL_ON_NO]))
        failing = self.evaluated('A1 failing', correction([VALID_P5, FAIL_ON_NO], tags=SHIFTED))
        [(_, label, detail, choices)] = asides(failing)
        kept = KEPT.format(kept="'.5'; " + both('no,', 'seconds,'))
        self.assertEqual(detail, ASIDE_DETAIL + ' ' + kept)
        self.assertEqual(self.card_of(valid)[0], [kept])
        self.assertEqual(label, f"Self-correction, set aside by the writer: {both('seconds, no, .5', '5 seconds, no,')}. "
                                f"{ASIDE_TAIL}")
        self.assertEqual(len(choices), 1)

    def test_control_both_copies_valid_are_linked_and_name_no_readings(self):
        written = self.evaluated('C1 both valid', correction([VALID_P5, VALID_SECONDS]))
        readings, entries = self.card_of(written)
        self.assertEqual(readings, [None])
        self.assertEqual(entries, [('not_in_note', '5 seconds, no,', '.5 seconds,', ['Keep the printed one'])])

    def test_control_a_single_valid_copy_is_linked(self):
        written = self.evaluated('C3 one valid', correction([VALID_WHOLE]))
        readings, entries = self.card_of(written)
        self.assertEqual(readings, [None])
        self.assertEqual(entries, [('not_in_note', '5 seconds, no,', '.5 seconds,', ['Keep the printed one'])])

    def test_control_failing_copies_alone_are_named_by_their_readings_as_before(self):
        cases = {
            'C2 one failing': ([SINGLE_FAIL], both('.5 seconds,', '5 seconds,')),
            'two failing': ([FAIL_ON_NO, FAIL_NOT_LABEL], both('no,', 'seconds,') + '; ' + no_labels('seconds,')),
        }
        for name, (kept_as, kept) in cases.items():
            with self.subTest(case=name):
                written = self.evaluated(name, correction(kept_as))
                readings, entries = self.card_of(written)
                self.assertEqual(readings, [KEPT.format(kept=kept)])
                self.assertEqual(entries, [('not_in_note', '5 seconds, no,', '', ['Leave it out'])])

    def test_the_strict_walk_judges_every_answer_of_these_drafts(self):
        walked(self, [draft('walk K1', S, answer(S, SC_ROWS, set_aside=[correction([VALID_P5, FAIL_ON_NO])])),
                      draft('walk K4', S, answer(S, SC_ROWS, set_aside=[correction([VALID_WHOLE, FAIL_ON_PROXIMAL])])),
                      draft('walk A1', S, answer(S, SC_ROWS, set_aside=[correction([VALID_P5, FAIL_ON_NO],
                                                                                   tags=SHIFTED)]))])
