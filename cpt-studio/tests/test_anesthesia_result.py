"""Ruling R1 (the owner's D960; the anesthesia build's S2, its plan's section 5): reading a line's anesthesia block
(studio/fable/result.py) - in an anesthesia round alone, and leniently.

- anesthesia_block: the block as written, every field present (an absent field that may be null read as null) when it
  holds exactly the plan's fields, each in its values; None for anything else - a missing field that may not be null, a
  key outside the fields, a value outside its values, no object. S2's clinical refutation: minutes written as ASCII
  digits alone read as their whole number, as a JSON integer does, and anything else written as text still reads as no
  block (S2-CLIN-4); the assistant's provider value is written out, 'aa' no longer one (S2-CLIN-3).
- combine with ``anesthesia``: each code row - the reader's lines and the checker's missed codes - carries its block. A
  missing or unreadable block holds a ready line (to needs_review) and keeps every other status - S2's clinical
  refutation, S2-CLIN-1: a needs_answer line stays needs_answer and a not_supported line not_supported, so the
  encounter's state and the decisions a member may record are those of a block that reads (S2's test that pinned every
  status to needs_review is replaced on purpose) -, gives the line CPT Studio's own reason, keeps what was written in the
  round's problems, never makes the answer Unreadable and changes nothing else of the line. A time line's minutes stay in
  the block and its units as written: nothing moves minutes into units (the plan's settlement a).
- listing with ``anesthesia``: each line carries its block as the reader wrote it, and the checker's user text holds it
  escaped on its own lines' JSON.
- Without ``anesthesia`` (every other round) a block is never read: combine's rows and the listing are what they were
  for the same answers with no block in them.
- The section-word cost (the plan's section 9): an analysis line led by a section's word - an anesthesia end time
  written as "End: 10:11" - leaves the round's diagnosis sections unread, which is why A8 tells the coder to begin no
  analysis line with one.
- S2's second clinical refutation (the lead's Clarification 2). Waiting stays waiting (R2-CLIN-1, R2-CLIN-2; the lens's
  combine probes a and b, kept as regression tests with their controls): in an anesthesia round a line the reader listed
  needs_answer stays needs_answer whatever its reviews say, so does a line a review that belongs to it marks
  correct_status needs_answer, and a missed code the checker listed needs_answer is needs_answer - each with its second
  check as read, the encounter awaiting the answer and no decision allowed on it; a round that asked the office nothing
  holds them for a person, with CPT Studio's reason DIRECTION_UNASKED. Every other round sends them to a person as
  release 2 does (S2's test that a disputed line goes to a person stands for every non-anesthesia round, beside its
  anesthesia counterpart). And no provider value is a trainee's: 'resident' and 'student' read as no block (R2-CLIN-3).
  Where a test of S2's first repair met these decisions it is amended on purpose, each place saying so.
- S2's third clinical re-attack (the lead's D1057; the rulings' Clarification 3). Read as a DX round (R3-CLIN-3;
  ReadAsADxRoundTests: the lens's combine probe S5 and its control kept as regression tests, then a generated corpus):
  waiting stays waiting changes nothing else - in an anesthesia round the diagnoses, every line that is not waiting
  and every question of the reader's or the checker's come out exactly as in a DX round given the same reads, a
  review carrying its own question text included, so the D519 hold of a reader's question naming no line holds what
  it holds there; only the waiting lines' statuses and reasons differ, a waiting line no question names asked about
  by CPT Studio's own question; asked_about and combine read the round alike. The never-asked hold only before any
  office answer (R3-CLIN-4; AnsweredRoundTests: the lens's combine probe S2): combine's ``answered`` - whether the
  office had answered anything when the round was made - lets DIRECTION_UNASKED hold a round's waiting lines only when
  it had not (round 1); in an answered round a waiting line that names no question waits on CPT Studio's own question
  exactly as in a DX round, the encounter awaiting the answer.
- S2's fourth repair (the lead's decisions after the third repair's re-attack). R4-CLIN-1
  (ReviewQuestionOfAWaitingLineTests: the lens's probes U1-U3, their control C1 and its round asking only about the
  diagnosis, kept as regression tests): a waiting line is a needs_answer row, so the DX round's fallback applies to it -
  the question its own review writes on itself with no id, when no question names the line, is asked about it as a
  question of the checker's naming that waiting line alone, after the DX round's questions, and the never-asked hold
  counts it as asked; a text the DX round asks already is never folded into that question (R3-CLIN-3 stands).
  ReadAsADxRoundTests' reading is amended on purpose to allow those questions, and no other. R4-CLIN-2
  (TheNeverAskedHoldDropsOnlyItsOwnLinesQuestionsTests: the lens's P1 and p5 kept as regression tests): the never-asked
  hold drops only the questions about the waiting lines it holds, so a diagnosis SECTIONS_UNREAD moved off needs_answer
  keeps the question the DX round asks about it; ReadAsADxRoundTests' corpus is read with its diagnosis sections read
  exactly and not, and the reader's answer read exactly and not (extended on purpose). R4-CLIN-3 (TheTimeLineFloorTests:
  the lens's P2 kept as a regression test; the build plan's S5 floor, brought forward): in a round made before any
  office answer, a time line - the kind its own block declares, never its code - that the DX reading leaves ready or
  needs_review waits for the office whatever its reviews say: on a question that names it, else on CPT Studio's own,
  and in a round that asked nothing it goes to a person with DIRECTION_UNASKED; an unread block keeps its own rule, a
  not_supported line stays, an answered round is read as before. The tests that held such a line ready, or sent it to
  a person, in round 1 are amended on purpose, each place saying so; ReadAsADxRoundTests counts it among the waiting
  lines.
- S2's fifth repair (the lead's D1072; the rulings' Clarification 4). R5-CLIN-1 (NearMissTimeBlockTests: the lens's
  three shapes kept as regression tests, each near miss beside its control; TheTimeLineFloorTests): the floor reads the
  kind from the block as written - an object whose "kind" is exactly 'time' - whether or not the rest of the block
  reads, so a near miss that declares a time line waits exactly as the same line with a block that reads, the unread
  block's reason (unless the line carries one already) and problem beside it; a block that cannot be read at all -
  none, no object, an object with no kind that is exactly that word - keeps the unread block's rule. The tests that
  read such a near miss in round 1 by the unread block's rule are amended on purpose - read as an answered round, round
  1 beside it -, each place saying so; ReadAsADxRoundTests' own reading of the waiting lines reads the written kind.
- S2's sixth repair (the lead's D1088; the rulings' Clarification 5). R6-CLIN-1 and R6-CLIN-2 (SectionWordCostTests,
  extended): the sixth re-attack's insertion lines - "Diagnosis" with a section's word before its label, a section's
  word after a short abbreviation and its period or a Roman numeral and its colon - each leave the diagnoses unread,
  the reader unchanged; the texts now forbid each by a principle, not a list of forms
  (tests/test_anesthesia_prompts.py, SixthRepairTests), and the lens's two controls, labels the reader takes for no
  marker, read exactly. R6-CLIN-3 (CptStudiosOwnQuestionIsItsOwnTests: the lens's T2 and T4 kept as regression tests):
  CPT Studio's own question for a waiting line no question names is always its own question, naming only that line -
  never folded into a question with the same words, the reader's, the checker's, the DX round's or another waiting
  line's, and none folded into it -, so every question of the reader's or the checker's names what it names in the
  DX round of the same reads; every other question merges as before, the DX reading's own fallback question among
  them. AnsweredRoundTests' round whose three waiting lines share one code, and WaitingStaysWaitingTests' control
  whose three do, are amended on purpose: three questions in CPT Studio's words, one a line, where each pinned one
  naming all three.
- S2's seventh repair (the lead's D1093; the rulings' Clarification 6). R7-CLIN-1 (SectionWordCostTests, extended):
  the seventh re-attack's insertion lines - full sentences begun with a longer word that begins with a section's
  word, a line label after it - each leave the diagnoses unread, the reader unchanged; the texts now forbid each by
  the fifth repair's longer-word clause put back (tests/test_anesthesia_prompts.py, SeventhRepairTests), and the
  lens's two controls, full sentences begun with an ordinary word, read exactly. R7-CLIN-2 (the byte-identity
  lens's R7BI-1) with R6-CLIN-3 (CptStudiosOwnQuestionsMergeOnlyWithEachOtherTests: the lens's two-provider 00812
  case and the R7-CLIN-3 shape kept as regression tests; the sixth re-attack's T2 and T4 stand in
  CptStudiosOwnQuestionIsItsOwnTests): CPT Studio's own questions merge only with each other - two waiting lines
  of one code are named by one question in CPT Studio's words, as before the sixth repair, since the page and
  the next round show a question's words and codes, never its lines -, and never with a question of the reader's
  or the checker's, in either direction; the DX round's fallback merges as before (Clarification 3), its
  question for lines the reader itself lists needs_answer the DX round's. The tests that pinned one question a
  line for waiting lines of one code - CptStudiosOwnQuestionIsItsOwnTests' T4 round 1 and its two time lines,
  AnsweredRoundTests' round whose three waiting lines share one code, WaitingStaysWaitingTests' control whose
  three do - are amended on purpose: one question naming them, as each pinned before the sixth repair.
- S2's eighth repair (the lead's D1096; the rulings' Clarification 7). In an anesthesia round a final answer that lacks
  a key its form requires is read as that part unread, never as nothing there (MissingKeyTests): each key of the form
  taken out in turn, of the reader's answer and the checker's, in round 1 and in the answered round, fails the round
  closed toward a person - a gap in the diagnosis part reads the diagnoses as unread sections do, and any gap sends
  every ready line to needs_review with CPT Studio's reason, no other status moved, the gap in the problems -; the same
  key present with an empty list, or null, reads as before; and every other round reads as before. A block that lacks
  a field, or a procedure its page, no longer reads (AnesthesiaBlockTests amended on purpose). Every test written
  before the repair combines its answers as the form requires them - combine(), each answer given every key it leaves
  out as present and empty (tests.support.coding.formed), which reads as its absence was read - amended on purpose in
  that one place.
- S2's ninth repair (the lead's D1103; the rulings' Clarification 8). R9-1 (GapNeverErasesAReadableReviewTests: the
  ninth re-attack's probes F1, F1b and F1c kept as regression tests, each with each of its five cuts, in round 1 and in
  the answered round): a gap never makes a readable review disappear - a gap of the checker's alone in its diagnosis
  part, in a round whose sections read exactly, leaves a reader's not_supported diagnosis that a complete, placed
  review of the checker disputes with a person, needs_review with approve and reject, as in the complete answer; where
  the sections could not be read exactly D-X-134 reads the round as before. MissingKeyTests' fixture gains the reader's
  not_supported lines a complete review disputes (L4, L5, D3, D4), and its check compares every line, cut by cut and
  round by round, with the complete answer - never less review, the one exception R9-3 (Clarification 8's third
  bullet, asserted reached) -; its form_reads pins and the eighth repair's motivating diagnosis keys amended on
  purpose.
  R9-4 (BlockKeyTests: the probe W2 kept; each line's block key taken out in turn in MissingKeyTests): each line's
  block key is required - a block written under another key, or left out, is a gap, named in place of its 'as written'
  line -, while null and a block present that cannot be read read as before; tests.support.coding.formed gives a block
  key left out as null, as its absence was read until then, so every test written before reads what it read (amended
  on purpose in that one place).
  R9-5 (ListRequiredTests: the probe X kept): a value that is neither a list nor null where the form gives a list of
  objects is a gap where it stands, never walked as a list of one.
- S2's tenth repair (the lead's D1105; the rulings' Clarification 9). R10-1 (SectionsReadPastTheGapsTests: the tenth
  re-attack's probe kept, its cuts with F1 and F1b, round 1 and the answered round): in an anesthesia round whether the
  diagnosis sections (and the reader's own) were read exactly is read past the gaps - a marker naming a line a named
  gap took away is the gap's, never an unplaced marker (result.round_reads, gap_lines) -, so a reply written as a coder
  writes it, every section under its own marker for the complete answer, whose final answer leaves out, renames or
  writes as no list its missed diagnoses or missed codes, or leaves out or renames E1's code, reads as Clarification 8
  says: D2 to a person, no line less review than the complete answer; a marker no gap took, repeated or out of order
  still leaves the sections unread (D-X-83, D-X-134 as before); the citations take the same reading. MissingKeyTests'
  check that each key taken out fails the round closed toward a person also reads each cut through studio.jobs'
  reading, its replies written for the complete answers (extended on purpose), so the suite sees this class.
  R10-2 (ShapeGapTests: the tenth re-attack's scalar and strings probes kept): every value present in a shape the form
  does not give its key is a named gap, as a missing key is - a code, a status or modifiers written in another shape,
  a list of words written as one value, a line's block as no object -, the round held; what a review states so written
  states nothing, never another value, so the round reads as the same answer with that key left out; null still
  nothing there. CombineTests' unread block written as no object is amended on purpose: the gap named after its line's
  'as written' one.
- S2's eleventh repair (the lead's D1108; the rulings' Clarification 10). R11-1 (ABrokenListLosesItsPlacesTests: the
  eleventh re-attack's repro and shift probes kept, with F1's and F1b's two and three missed diagnoses and the rich
  five-diagnosis fixture, round 1 and the answered round): a list a gap broke has lost its places from the first item
  the gap took on - a reply's markers, written for the complete answer, naming that item's line or a later one (past
  the list's end, or there with another code) that no line places are the gap's, so D2 (rich: D3 and D4) goes to a
  person as the complete answer gives it; a marker before the item, or one a line places, reads as before; the
  reader's diagnoses broken the same ways place no review and file no quote on another line's code; the missed codes
  so broken cannot be shown, as before.
  R11-2 (AnItemOfAListOfWordsInAnotherShapeTests: the eleventh re-attack's silent probe kept): an item of a list of
  words that is not text - an object, a list, a number, true or false, or null - is a named gap where it stands
  (GAP_TEXT), the round held, what reads of it read as before; every list of words of either form so written in turn
  (or, where a reader cannot show such an item, the answer Unreadable as before); text, blank text among it, no gap.
  ReviewQuestionOfAWaitingLineTests' U2 - a question object written in a review's question_ids - is amended on
  purpose: a named gap now, the round held beside the question it still asks.
  R11-3 (ABlockValueInAnotherShapeTests: the silent probe's minutes written as "27" kept): the values inside a line's
  anesthesia block are checked against the shapes the form gives them - minutes written as digits a named gap, still
  stored as their number, no line left ready; each block field left out a named gap (it named none: the block read as
  no block, the unread block's rule alone), each value in another shape a gap where it stands, the block keeping its
  own reading; null where allowed, an extra key and a value of the right shape outside its values no gap. Amended on
  purpose where they pinned no gap: CombineTests' minutes written as digits (renamed: the gap named, the round held,
  the minutes still 27) and its unread blocks' minutes written with a unit, BlockKeyTests' block leaving out its kind
  (renamed: a named gap now), and the near misses' minutes with a unit (WaitingStaysWaitingTests,
  TheTimeLineFloorTests, NearMissTimeBlockTests) - each its gap after its 'as written' line.
- The anesthesia build's S5 (the plan's sections 5 and 6; the lead's D1119). Item 3 (OrderedModifiersTests): in an
  anesthesia round a review's correct_modifiers is compared with its line's in order, so the same modifiers in another
  order hold a ready line (D-R32-1, HELD_WHILE_AGREEING), in round 1 and in the answered round, a time line of round 1
  left to the floor as before; the DX round of the same answers compares them as a multiset and keeps the line ready.
  Item 1 (BlockChecksTests): each line's block is checked - a segment that does not stop after it starts, segments
  that overlap, are out of order or pass midnight twice (one crossing allowed), minutes that are not the sum of their
  segments or have none, a time line's units and missing minutes, another line's minutes, a date that is not the round's
  date of service - each holding a ready line with its sentence, several in order, and moving no other status; the line
  otherwise as the same answers' DX reading gives it; an unread block the unread block's rule's alone; every other round
  reads none of it. A segment written before an earlier one reads as the next morning when the whole fits in a day (a
  known limit, pinned). CrossLineChecksTests: across the lines the round has not ruled not_supported, one primary time
  line per provider, an add-on naming a listed primary (none, itself or another add-on, a line ruled not_supported, a
  line whose block does not read: each held) and one code on two providers' time lines with equal minutes; a waiting
  line counts and stays waiting; the line's own sentences first. WaitingStaysWaitingTests' answered round, whose ready
  time line shares its provider with two waiting primary time lines, is amended on purpose: held (TWO_PRIMARIES).
  Item 2 (StatedReviewTests): a review placed on a line whose correct_anesthesia states other minutes, segments, kind,
  provider or add_on_to holds a ready line, naming the fields in the form's order, after the block's own sentences; one
  that is no object, or a field in a value its reading cannot read, can only hold; left out, null or blank - or null
  where the form gives no null - it states nothing, and null minutes or add_on_to state no minutes or no primary; the
  other four fields are not read; every other status and round, and a line whose own block does not read, as before.
- S8's repair (the lead's D1176, the rulings' Clarification 11; the refutation's probes kept as regression tests, run as
  studio.jobs reads a round). DirectionPricedLineFloorTests (L4-1): the floor holds every line whose own modifiers carry
  a pricing modifier resting on the direction facts - a no_time line, a supervision line, an add-on - whatever its
  block; the tests whose lines carry one on a block that does not read, or in a round a gap holds, are amended on
  purpose (round 1 holds them waiting), each keeping what it tested for a line carrying none.
  AnswersReleaseOnlyWhatTheyAnswerTests (L1-CLIN-1, L4-2): in an answered round such a line, or a time line, is
  released only when every question of the previous round that concerns it has an answer (prior_round), else it waits
  with DIRECTION_UNANSWERED. InformationalModifiersInAnyOrderTests (L4-4): the first and the last modifier in place,
  those between in any order. NoPrimaryFromACandidateBothReadsLeaveTests (L4-5): a candidate both reads leave not
  supported counts as no primary.

Synthetic answers only: the codes, times and roles are test values for the shape, never coding advice.
"""
import itertools
import json
import sys
from datetime import date
from types import SimpleNamespace

from django.test import SimpleTestCase

from studio import decisions, state
from studio.fable import prompts
from studio.fable import result
from tests.support import coding as f
from tests.support import rounds as r

TIME = '00812'  # synthetic test values in the code shape, never coding advice
CANDIDATE, BLOCK, QUALIFYING, MISSED = '00811', '64488', '99100', '01996'
DX = [f.diagnosis('Z12.11', 'ready', reason='The visit is a screening colonoscopy.')]
# the direction facts' question a line waits on (ruling R3 (e)): synthetic words
DIRECTION = ('Who personally performed, directed or supervised the anesthesia, the most cases directed at once, and was '
             'every condition of medical direction met?')
# blocks no revision reads: none written, null, minutes with a unit, a key outside the fields, no object, a mode outside
# its values
UNREAD_BLOCKS = (('missing', None), ('null', 'null'), ('minutes with a unit', {**f.anesthesia(), 'minutes': '27 min'}),
                 ('a key outside the fields', {**f.anesthesia(), 'time_units': 1.8}), ('no object', 'MAC 08:02-08:29'),
                 ('a mode outside its values', f.anesthesia(mode='MAC')))


def coded(code, status, block=None, *, units=None, modifiers=(), question=None):
    """A reader's code line carrying ``block`` (f.anesthesia() by default; a time line's units null, as A8 says)."""
    return f.anesthetized(f.code(code, status, units=units, modifiers=modifiers, question=question), block)


def agreeing(label, item):
    """A review that belongs to ``label`` and states exactly the line's own code, units, modifiers and status."""
    return {**r.review(label, item['code'], 'agree', status=item['status']), 'correct_units': item['units'],
            'correct_modifiers': list(item['modifiers'])}


def round_of(items, *, missed=()):
    """(reader, checker): ``items`` as the reader's lines, each agreed to exactly by a review, ``missed`` the checker's
    missed codes; the diagnoses agreed too."""
    reader = f.reader_result(items, diagnoses=DX)
    checker = f.checker_result([agreeing(f'L{number}', item) for number, item in enumerate(items, start=1)],
                               missed=list(missed), diagnosis_reviews=[f.dx_review('D1', 'Z12.11')])
    return reader, checker


def stripped(answer, key='codes'):
    """``answer`` with no "anesthesia" on its lines (the reader's codes, or the checker's missed codes)."""
    return {**answer, key: [{name: value for name, value in item.items() if name != 'anesthesia'}
                            for item in answer.get(key) or ()]}


def without(row, *keys):
    """``row`` without ``keys`` - and, where 'anesthesia' is one of them, without its second check's anesthesia details
    too: the anesthesia build's S6 keeps the review's stated details there (combine; amended on purpose - every
    comparison that sets a round's own block aside sets the second check's aside with it, and SecondCheckDetailsTests
    reads them)."""
    out = {key: value for key, value in row.items() if key not in keys}
    if 'anesthesia' in keys and isinstance(out.get('second_check'), dict):
        out['second_check'] = {key: value for key, value in out['second_check'].items() if key != 'anesthesia'}
    return out


def carrying(line, block):
    """``line`` carrying ``block`` as UNREAD_BLOCKS names it: None writes no block at all, 'null' a JSON null."""
    if block is None:
        return line
    return {**line, 'anesthesia': None if block == 'null' else block}


def combine(reader, checker, **kwargs):
    """result.combine of ``reader`` and ``checker`` as the anesthesia form requires them (S2's eighth repair, the lead's
    D1096; amended on purpose): each given every key it leaves out as present and empty (tests.support.coding.formed),
    which reads as its absence was read before, so every test written before the repair reads what it read; the keys
    left out are read in MissingKeyTests, through result.combine itself."""
    return result.combine(f.formed(reader, 'reader'), f.formed(checker, 'checker'), **kwargs)


def derived(combined):
    """The encounter's state a round of ``combined``'s rows gives, with no decision recorded (studio.state.derive)."""
    return state.derive(SimpleNamespace(state='done', failure_kind='', codes=combined['codes'],
                                        diagnoses=combined['diagnoses']), current={})


class AnesthesiaBlockTests(SimpleTestCase):
    def test_a_block_of_the_plan_s_fields_and_values_reads_as_written(self):
        written = f.anesthesia()
        read = result.anesthesia_block(written)
        self.assertEqual(read, written)
        self.assertEqual(list(read), list(prompts.ANESTHESIA_FIELDS))
        self.assertIsNot(read, written)  # a fresh object: the row never shares the answer's
        self.assertIsNot(read['segments'], written['segments'])
        for kind in prompts.ANESTHESIA_KINDS:
            for provider in prompts.ANESTHESIA_PROVIDERS:
                for mode in prompts.ANESTHETIC_MODES:
                    with self.subTest(kind=kind, provider=provider, mode=mode):
                        block = f.anesthesia(kind, provider=provider, mode=mode)
                        self.assertEqual(result.anesthesia_block(block), block)
        # every value the plan's section 5 allows besides: null where a field may be null, no segments, a later page
        for block in (f.anesthesia(add_on_to='L1'), f.anesthesia(add_on_to='L12'), f.anesthesia(date=None),
                      f.anesthesia(segments=()), f.anesthesia(segments=(('23:40', '00:10'), ('00:15', '01:02'))),
                      f.anesthesia(minutes=None), f.anesthesia(minutes=0), f.anesthesia(physical_status=None),
                      f.anesthesia(physical_status='ASA 3E'), f.anesthesia(procedure=None), f.anesthesia(page=12),
                      {**f.anesthesia(), 'procedure': {'quote': 'colonoscopy', 'page': None}},
                      f.anesthesia(date='2028-02-29')):  # S2's eighth repair (the lead's D1096; amended on purpose): a
                      # procedure without its page reads no more (test_an_absent_field_is_no_block)
            with self.subTest(block=block):
                read = result.anesthesia_block(block)
                self.assertIsNotNone(read)
                self.assertEqual(read['procedure'], block['procedure'] if block['procedure'] is None
                                 else {'quote': block['procedure']['quote'], 'page': block['procedure'].get('page')})

    def test_an_absent_field_is_no_block(self):
        # S2's eighth repair (the lead's D1096, the rulings' Clarification 7; amended on purpose - this test was
        # test_a_field_that_may_be_null_reads_as_null_when_absent): a field the form gives is never read as null when it
        # is absent - a block that lacks one is unread, its line held as any unread block's is (CombineTests); written
        # as null where it may be, it reads as null
        for field in ('add_on_to', 'date', 'minutes', 'physical_status', 'procedure'):
            with self.subTest(field=field):
                self.assertIsNone(result.anesthesia_block(without(f.anesthesia(), field)))
                self.assertEqual(result.anesthesia_block({**f.anesthesia(), field: None}),
                                 {**f.anesthesia(), field: None})
        bare = {'kind': 'no_time', 'provider': 'anesthesiologist', 'segments': [], 'mode': 'not_documented'}
        self.assertIsNone(result.anesthesia_block(bare))
        nulls = {**bare, 'add_on_to': None, 'date': None, 'minutes': None, 'physical_status': None, 'procedure': None}
        self.assertEqual(result.anesthesia_block(nulls), nulls)
        # and a procedure that lacks its page
        self.assertIsNone(result.anesthesia_block({**f.anesthesia(), 'procedure': {'quote': 'colonoscopy'}}))
        page_null = {**f.anesthesia(), 'procedure': {'quote': 'colonoscopy', 'page': None}}
        self.assertEqual(result.anesthesia_block(page_null), page_null)
        # read in a round: the line whose block lacks its minutes is held for a person, as with any unread block
        for answered in (False, True):
            with self.subTest(answered=answered):
                line = coded(QUALIFYING, 'ready', without(f.anesthesia('qualifying', segments=()), 'minutes'), units=1)
                reader, checker = round_of([line])
                (row,) = combine(reader, checker, diagnoses=True, anesthesia=True, answered=answered)['codes']
                self.assertEqual((row['status'], row['studio_reason'], row['anesthesia']),
                                 ('needs_review', result.ANESTHESIA_UNREAD, None))

    def test_anything_else_is_no_block(self):
        for field in ('kind', 'provider', 'segments', 'mode'):  # may not be null: missing, or null
            with self.subTest(missing=field):
                self.assertIsNone(result.anesthesia_block(without(f.anesthesia(), field)))
                self.assertIsNone(result.anesthesia_block({**f.anesthesia(), field: None}))
        outside = {
            'kind': ('Time', 'time ', 'anesthesia', 'units', 7, True, ['time']),
            # R2-CLIN-3: no line is ever for a trainee, so a trainee's role is no value
            'provider': ('CRNA', 'nurse', 'anesthesiologist assistant', 'anesthesiologist-assistant', 'aa', 'AA', '',
                         None, 'resident', 'student', 'Resident', 'trainee'),
            'mode': ('MAC', 'regional', 'block', ''),
            'add_on_to': ('l1', 'L0', 'L01', 'M1', 'D1', '1', 1, ' L1', 'L1 ', ['L1'], ''),
            'date': ('2026-02-30', '2026-1-5', '2026-13-01', '05/10/2026', '20261005', '2026-10-05T08:02', 20261005,
                     '', '２０２６-10-05'),
            'segments': ('08:02-08:29', {'start': '08:02', 'stop': '08:29'}, [['08:02', '08:29']],
                         [{'start': '8:02', 'stop': '08:29'}], [{'start': '08:02', 'stop': '24:00'}],
                         [{'start': '08:60', 'stop': '09:00'}], [{'start': '08:02'}],
                         [{'start': '08:02', 'stop': '08:29', 'minutes': 27}], [{'start': 802, 'stop': 829}],
                         [{'start': '08:02:00', 'stop': '08:29'}], [None]),
            # minutes as text other than ASCII digits alone: a sign, a decimal point, a unit, a space, a line break, a
            # separator, an exponent, a base, other scripts' digits (S2-CLIN-4)
            'minutes': (-1, 27.0, True, [27], 27.5, '-1', '+27', '27.0', '27 min', ' 27', '27 ', '27\n', '', '2_7',
                        '1,000', '1e3', '0x1B', '\uff12\uff17', '\u0662\u0667', '\u00b2'),
            'physical_status': ('', '  ', 2, ['P2'], {'class': 2}),
            'procedure': ('colonoscopy', {'quote': ''}, {'quote': '   ', 'page': 1}, {'page': 1},
                          {'quote': 'colonoscopy', 'page': 0}, {'quote': 'colonoscopy', 'page': '1'},
                          {'quote': 'colonoscopy', 'page': 1, 'line': 3}, {'quote': 7, 'page': 1}, ['colonoscopy']),
        }
        for field, values in outside.items():
            for value in values:
                with self.subTest(field=field, value=value):
                    self.assertIsNone(result.anesthesia_block({**f.anesthesia(), field: value}))
        self.assertIsNone(result.anesthesia_block({**f.anesthesia(), 'time_units': 1.8}))  # a key outside the fields
        self.assertIsNone(result.anesthesia_block({**f.anesthesia(), 'base_units': 3}))
        for value in (None, [], [f.anesthesia()], 'time', 27, True, json.dumps(f.anesthesia())):
            with self.subTest(value=value):
                self.assertIsNone(result.anesthesia_block(value))

    def test_minutes_written_as_ascii_digits_read_as_their_whole_number(self):
        # S2's clinical refutation, S2-CLIN-4: the texts' shape showed minutes as text while the reader took a JSON
        # integer alone - now a whole number reads either way, and is stored as an integer
        for written, stored in (('27', 27), ('0', 0), ('027', 27), ('480', 480), (27, 27), (0, 0), (None, None)):
            with self.subTest(minutes=written):
                read = result.anesthesia_block({**f.anesthesia(), 'minutes': written})
                self.assertEqual(read, {**f.anesthesia(), 'minutes': stored})
                self.assertIs(type(read['minutes']), type(stored))
                self.assertEqual(list(read), list(prompts.ANESTHESIA_FIELDS))
        # S2's eighth repair (the lead's D1096; amended on purpose): absent, minutes are no longer read as null - the
        # block is unread (test_an_absent_field_is_no_block)
        self.assertIsNone(result.anesthesia_block(without(f.anesthesia(), 'minutes')))

    def test_a_digit_string_the_interpreter_cannot_convert_is_no_block_and_raises_nothing(self):
        limit = sys.get_int_max_str_digits()
        if not limit:
            self.skipTest('this interpreter converts digit strings of any length')
        self.assertIsNone(result.anesthesia_block({**f.anesthesia(), 'minutes': '9' * (limit + 1)}))
        self.assertEqual(result.anesthesia_block({**f.anesthesia(), 'minutes': '1' + '0' * (limit - 1)})['minutes'],
                         10 ** (limit - 1))

    def test_the_assistant_s_value_is_written_out(self):
        # S2's clinical refutation, S2-CLIN-3: the provider is the role of the clinician the line is for, as the record
        # names them; the assistant's value no longer reads like a modifier's letters
        self.assertIn('anesthesiologist_assistant', prompts.ANESTHESIA_PROVIDERS)
        self.assertNotIn('aa', prompts.ANESTHESIA_PROVIDERS)
        block = f.anesthesia(provider='anesthesiologist_assistant')
        self.assertEqual(result.anesthesia_block(block), block)
        self.assertIsNone(result.anesthesia_block(f.anesthesia(provider='aa')))

    def test_no_provider_value_is_a_trainee_s_and_a_line_written_for_one_goes_to_a_person(self):
        # S2's second clinical refutation, R2-CLIN-3 (the lead's Clarification 2): no line is ever for a trainee - a
        # trainee's part is the office's answer - so the values are the four roles a line can be for, and a block naming
        # a trainee does not read: its ready line is held for a person, a waiting line keeps waiting
        self.assertEqual(prompts.ANESTHESIA_PROVIDERS,
                         ('anesthesiologist', 'crna', 'anesthesiologist_assistant', 'not_documented'))
        for provider in ('resident', 'student'):
            with self.subTest(provider=provider):
                self.assertIsNone(result.anesthesia_block(f.anesthesia(provider=provider)))
                ready = coded(TIME, 'ready', f.anesthesia(provider=provider))
                waiting = coded(CANDIDATE, 'needs_answer', f.anesthesia(provider=provider), question=DIRECTION)
                reader, checker = round_of([ready, waiting])
                # read as an answered round; in round 1 the ready line's block, as written, declares a time line, so it
                # waits for the office as a block that reads does - the round asks, so on CPT Studio's own question
                # (S2's fifth repair, R5-CLIN-1; amended on purpose: this test read round 1, where it went to a person)
                for answered, first in ((True, ('needs_review', result.ANESTHESIA_UNREAD, None)),
                                        (False, ('needs_answer', result.ANESTHESIA_UNREAD, None))):
                    rows = combine(reader, checker, diagnoses=True, anesthesia=True, answered=answered)['codes']
                    self.assertEqual([(row['status'], row['studio_reason'], row['anesthesia']) for row in rows],
                                     [first, ('needs_answer', result.ANESTHESIA_UNREAD, None)])


class CombineTests(SimpleTestCase):
    def test_each_code_row_carries_its_block_and_is_otherwise_as_it_was(self):
        items = [coded(TIME, 'ready', modifiers=['QX', 'QS', 'P2']),
                 coded(CANDIDATE, 'not_supported', f.anesthesia(provider='crna')),
                 coded(BLOCK, 'needs_answer', f.anesthesia('separate', segments=(), minutes=None, mode='general'),
                       units=1, question='Was the block placed for postoperative pain at the surgeon\'s request?'),
                 coded(QUALIFYING, 'ready', f.anesthesia('qualifying', segments=(), minutes=None, procedure=None),
                       units=1)]
        missed = [f.anesthetized(r.missed(MISSED, 'needs_answer', units=None),
                                 f.anesthesia('no_time', segments=(), minutes=None, provider='anesthesiologist'))]
        reader, checker = round_of(items, missed=missed)
        # read as an answered round: S2's fourth repair's floor (R4-CLIN-3) applies only before any office answer, and
        # round 1's reading is below (amended on purpose)
        combined = combine(reader, checker, diagnoses=True, anesthesia=True, answered=True)
        plain = combine(stripped(reader), stripped(checker, 'missed_codes'), diagnoses=True)
        self.assertEqual([row['line'] for row in combined['codes']], ['L1', 'L2', 'L3', 'L4', 'M1'])
        for row, item in zip(combined['codes'], items + missed):
            with self.subTest(line=row['line']):
                self.assertEqual(row['anesthesia'], item['anesthesia'])
                self.assertIsNot(row['anesthesia'], item['anesthesia'])
                self.assertNotIn('studio_reason', row)
        # nothing else moved: the rows without their blocks, the questions, the problems and the diagnoses are those of
        # the same answers with no block in them, read as every other round reads them - but the missed code the checker
        # listed needs_answer, which waits (S2's second clinical refutation, R2-CLIN-2; amended on purpose: S2's test
        # held it to release 2's needs_review) and, no question naming it, is asked about by CPT Studio's own question,
        # after the round's others
        self.assertEqual([without(row, 'anesthesia') for row in combined['codes']],
                         plain['codes'][:4] + [{**plain['codes'][4], 'status': 'needs_answer'}])
        self.assertEqual([row['status'] for row in combined['codes']],
                         ['ready', 'not_supported', 'needs_answer', 'ready', 'needs_answer'])
        self.assertEqual(plain['codes'][4]['status'], 'needs_review')
        self.assertEqual(combined['questions'], plain['questions'] + [
            {'id': f'q{len(plain["questions"]) + 1}', 'text': result.UNASKED_QUESTION.format(code=MISSED),
             'lines': ['M1'], 'codes': [MISSED], 'source': 'studio'}])
        for key in ('problems', 'diagnoses'):
            self.assertEqual(combined[key], plain[key])
        # round 1 (S2's fourth repair, R4-CLIN-3): L1, a time line listed ready, waits for the office too - no question
        # names it, so on CPT Studio's own question, before M1's -; the qualifying line, a block of no time, stays ready
        first = combine(reader, checker, diagnoses=True, anesthesia=True)
        self.assertEqual([without(row, 'anesthesia') for row in first['codes']],
                         [{**plain['codes'][0], 'status': 'needs_answer'}] + plain['codes'][1:4]
                         + [{**plain['codes'][4], 'status': 'needs_answer'}])
        self.assertEqual([(q['text'], q['lines'], q['source']) for q in first['questions']],
                         [(q['text'], q['lines'], q['source']) for q in plain['questions']]
                         + [(result.UNASKED_QUESTION.format(code=TIME), ['L1'], 'studio'),
                            (result.UNASKED_QUESTION.format(code=MISSED), ['M1'], 'studio')])
        self.assertEqual([row['anesthesia'] for row in first['codes']], [item['anesthesia'] for item in items + missed])

    def test_a_missing_or_unreadable_block_holds_a_ready_line_and_keeps_every_other_status(self):
        # S2's clinical refutation, S2-CLIN-1 (S2's test here pinned all three statuses to needs_review - the promotion -
        # and is replaced on purpose): a hold only moves a line toward a person. A ready line goes to needs_review; a
        # needs_answer line keeps waiting on its question and a not_supported line stays not_supported - each with CPT
        # Studio's reason and what was written kept in the problems, as a held line has them
        for name, block in UNREAD_BLOCKS:
            for status, shown in (('ready', 'needs_review'), ('needs_answer', 'needs_answer'),
                                  ('not_supported', 'not_supported')):
                with self.subTest(block=name, status=status):
                    # the waiting line asks the office its question (S2's second clinical refutation: a round that asked
                    # the office nothing holds it for a person instead - WaitingStaysWaitingTests; amended on purpose)
                    line = carrying(f.code(TIME, status, units=None, modifiers=['QZ'], reason='A synthetic reason.',
                                           question=DIRECTION if status == 'needs_answer' else None), block)
                    good = coded(CANDIDATE, 'not_supported')
                    reader, checker = round_of([line, good])
                    # read as an answered round (S2's fifth repair, R5-CLIN-1; amended on purpose - round 1, read
                    # below, floors a ready line whose block, as written, declares a time line)
                    combined = combine(reader, checker, diagnoses=True, anesthesia=True, answered=True)
                    plain = combine(stripped(reader), checker, diagnoses=True)
                    row, other = combined['codes']
                    self.assertEqual((row['status'], row['studio_reason'], row['anesthesia']),
                                     (shown, result.ANESTHESIA_UNREAD, None))
                    # the line is otherwise exactly as it was: code, units, modifiers, reason, quotes, its question,
                    # its second check
                    self.assertEqual(without(row, 'status', 'studio_reason', 'anesthesia'),
                                     without(plain['codes'][0], 'status'))
                    self.assertEqual(plain['codes'][0]['status'], status)
                    self.assertEqual((other['status'], other['anesthesia']), ('not_supported', good['anesthesia']))
                    written = json.dumps(line.get('anesthesia'), ensure_ascii=False)
                    # S2's tenth repair, R10-2 (amended on purpose): a block written as no object is in a shape the
                    # form does not give it, a named gap after the line's 'as written' one - the unread block's rule
                    # beside it, the round held as any gap holds it; S2's eleventh repair, R11-3 (the lead's D1108;
                    # amended on purpose): and minutes written with a unit are text where the form gives a whole
                    # number, a named gap where they stand
                    shape = ([result.GAP_OBJECT.format(answer="coding review's", where='codes item 1, anesthesia')]
                             if line.get('anesthesia') is not None and not isinstance(line['anesthesia'], dict)
                             else [result.GAP_NUMBER.format(answer="coding review's",
                                                            where='codes item 1, anesthesia, minutes')]
                             if name == 'minutes with a unit' else [])
                    self.assertEqual(combined['problems'], plain['problems'] + [f'L1 {TIME} anesthesia details as '
                                                                                  f'written: {written}'] + shape)
                    # round 1: a ready line whose block, as written, declares a time line waits for the office as one
                    # that reads does - here, the round asking nothing, a person decides it, with DIRECTION_UNASKED -;
                    # every other line, and every block that declares no time line, is read as above. S8's repair,
                    # L4-1 (the lead's D1176 (2); amended on purpose): the line's own QZ rests on the direction facts,
                    # so round 1's floor holds every ready one whatever its block
                    first = combine(reader, checker, diagnoses=True, anesthesia=True)
                    timed = status == 'ready'
                    self.assertEqual((first['codes'][0]['status'], first['codes'][0]['studio_reason']),
                                     ('needs_review', result.DIRECTION_UNASKED) if timed
                                     else (shown, result.ANESTHESIA_UNREAD))
                    self.assertEqual((first['codes'][0]['anesthesia'], first['problems']), (None, combined['problems']))

    @staticmethod
    def disputed(status, block, *, asked):
        """(reader, checker): one line of ``status`` carrying ``block`` (as UNREAD_BLOCKS names it), its one review
        disagreeing - stating the line's own status -, the round asking the office the direction question about it when
        ``asked``, else nothing."""
        line = carrying(f.code(TIME, status, units=None, reason='A synthetic reason.'), block)
        questions = [{'id': 'Q1', 'question': DIRECTION, 'affects': ['L1']}] if asked else []
        reader = f.reader_result([line], diagnoses=DX, questions=questions)
        checker = f.checker_result([{**r.review('L1', TIME, 'disagree', status=status), 'correct_units': None,
                                     'correct_modifiers': []}], diagnosis_reviews=[f.dx_review('D1', 'Z12.11')])
        return reader, checker

    def test_a_line_the_second_check_disputes_goes_to_a_person_in_every_other_round(self):
        # release 2's rule (S2's test, kept for every round that is not an anesthesia round - release 2's own and a DX
        # round alike, whatever the lines carry): a line a review of which disagrees goes to a person, whatever its
        # status, the round asking the office or not
        for diagnoses in (False, True):
            for status in ('ready', 'needs_answer', 'not_supported'):
                for asked in (True, False):
                    for name, block in (('a block that reads', f.anesthesia()), *UNREAD_BLOCKS):
                        with self.subTest(diagnoses=diagnoses, status=status, asked=asked, block=name):
                            reader, checker = self.disputed(status, block, asked=asked)
                            (row,) = combine(reader, checker, diagnoses=diagnoses)['codes']
                            self.assertEqual((row['status'], row['second_check']['verdict']),
                                             ('needs_review', 'disagree'))
                            self.assertNotIn('studio_reason', row)
                            self.assertNotIn('anesthesia', row)

    def test_its_anesthesia_counterpart_a_disputed_line_goes_to_a_person_and_a_waiting_one_waits(self):
        # S2's second clinical refutation, R2-CLIN-1 (S2's test pinned a disputed needs_answer line of an anesthesia
        # round to needs_review - a line a member could approve before the office answered; amended on purpose): a
        # disputed ready or not_supported line goes to a person as in every other round, an unread block's reason beside
        # its second check; a disputed line waiting for the office's answer keeps waiting while the round asks the
        # office, its disagreement beside it, and goes to a person with DIRECTION_UNASKED when the round asked nothing
        for status in ('ready', 'needs_answer', 'not_supported'):
            for asked in (True, False):
                for name, block in (('a block that reads', f.anesthesia()), *UNREAD_BLOCKS):
                    with self.subTest(status=status, asked=asked, block=name):
                        reader, checker = self.disputed(status, block, asked=asked)
                        (row,) = combine(reader, checker, diagnoses=True, anesthesia=True)['codes']
                        unread = result.ANESTHESIA_UNREAD if name != 'a block that reads' else None
                        # S2's fifth repair, R5-CLIN-1 (amended on purpose): the floor reads the kind as the block is
                        # written, whether or not the rest of it reads
                        timed = isinstance(block, dict) and block.get('kind') == 'time'
                        if status != 'needs_answer' and not timed:
                            expected = ('needs_review', unread)
                        else:  # S2's fourth repair, R4-CLIN-3 (amended on purpose): a disputed ready or not_supported
                            # time line waits in round 1, as the waiting line does - its block read or, R5-CLIN-1, a
                            # near miss that declares a time line, its unread block's reason beside it
                            expected = ('needs_answer', unread) if asked else ('needs_review', result.DIRECTION_UNASKED)
                        self.assertEqual((row['status'], row.get('studio_reason')), expected)
                        self.assertEqual((row['second_check']['agrees'], row['second_check']['verdict'],
                                          row['second_check']['correct_status']), (False, 'disagree', status))
                        self.assertEqual(row['anesthesia'], f.anesthesia() if unread is None else None)
                        if expected[0] == 'needs_answer':
                            self.assertEqual(decisions.allowed_actions(row, None, True), [])
                        if status != 'needs_answer':  # an answered round: the disputed line goes to a person, as before
                            (later,) = combine(reader, checker, diagnoses=True, anesthesia=True,
                                                      answered=True)['codes']
                            self.assertEqual((later['status'], later.get('studio_reason')), ('needs_review', unread))

    def test_the_encounter_s_state_and_the_decisions_allowed_are_those_of_a_block_that_reads(self):
        # S2-CLIN-1 where it did its harm: a line waiting on the direction question (a pricing modifier written before
        # the office answered) and a candidate both reads ruled not_supported (A2) - with an unread block the encounter
        # still awaits the office's answer, and neither line can be approved or rejected; a ready line alone is held
        questions = [{'id': 'Q1', 'question': DIRECTION, 'affects': ['L1']}]
        for name, block in UNREAD_BLOCKS:
            with self.subTest(block=name):
                waiting = {**f.code(TIME, 'needs_answer', units=None, modifiers=['QK', 'P2']), 'question_ids': ['Q1']}
                candidate = f.code(CANDIDATE, 'not_supported', units=None)
                lines = {'read': [f.anesthetized(waiting), f.anesthetized(candidate)],
                         'unread': [carrying(waiting, block), carrying(candidate, block)]}
                found = {}
                for kind, items in lines.items():
                    reader = f.reader_result(items, diagnoses=DX, questions=questions)
                    checker = f.checker_result([agreeing(f'L{number}', item) for number, item in enumerate(items, 1)],
                                               diagnosis_reviews=[f.dx_review('D1', 'Z12.11')])
                    combined = combine(reader, checker, diagnoses=True, anesthesia=True)
                    found[kind] = (derived(combined), [(row['line'], row['status']) for row in combined['codes']],
                                   [decisions.allowed_actions(row, None, True) for row in combined['codes']])
                self.assertEqual(found['unread'], found['read'])
                self.assertEqual(found['read'], (state.AWAITING_ANSWER,
                                                 [('L1', 'needs_answer'), ('L2', 'not_supported')], [[], []]))
        # the control: a ready line with an unread block is held, so it is decided by a person, not left ready - read as
        # an answered round, where a ready time line whose block reads stays ready (S2's fourth repair, R4-CLIN-3: in
        # round 1, which here asked the office nothing, it goes to a person too, with DIRECTION_UNASKED; amended on
        # purpose)
        ready = [f.anesthetized(f.code(TIME, 'ready', units=None)), carrying(f.code(CANDIDATE, 'ready', units=None), None)]
        reader, checker = round_of(ready)
        combined = combine(reader, checker, diagnoses=True, anesthesia=True, answered=True)
        self.assertEqual([row['status'] for row in combined['codes']], ['ready', 'needs_review'])
        self.assertEqual(derived(combined), state.NEEDS_REVIEW)
        first = combine(reader, checker, diagnoses=True, anesthesia=True)
        self.assertEqual([(row['status'], row['studio_reason']) for row in first['codes']],
                         [('needs_review', result.DIRECTION_UNASKED), ('needs_review', result.ANESTHESIA_UNREAD)])
        self.assertEqual(derived(first), state.NEEDS_REVIEW)

    def test_a_missed_code_s_block_is_read_the_same_way(self):
        good = f.anesthetized(r.missed(MISSED, units=None), f.anesthesia('no_time', segments=(), minutes=None))
        bad = f.anesthetized(r.missed(BLOCK, units=1), {**f.anesthesia('separate'), 'kind': 'block'})
        reader, checker = round_of([coded(TIME, 'ready')], missed=[good, bad, r.missed(QUALIFYING, units=1)])
        combined = combine(reader, checker, diagnoses=True, anesthesia=True)
        rows = {row['line']: row for row in combined['codes']}
        self.assertEqual((rows['M1']['anesthesia'], rows['M1']['status']), (good['anesthesia'], 'needs_review'))
        self.assertNotIn('studio_reason', rows['M1'])
        for label in ('M2', 'M3'):
            self.assertEqual((rows[label]['anesthesia'], rows[label]['status'], rows[label]['studio_reason']),
                             (None, 'needs_review', result.ANESTHESIA_UNREAD))
        self.assertEqual(combined['problems'][-2:],
                         [f'M2 {BLOCK} anesthesia details as written: '
                          + json.dumps(bad['anesthesia'], ensure_ascii=False),
                          f'M3 {QUALIFYING} anesthesia details as written: null'])

    def test_a_block_never_makes_an_answer_unreadable(self):
        junk = [coded(TIME, 'ready', 'MAC'), coded(CANDIDATE, 'ready', [1, 2]), coded(BLOCK, 'ready', 27)]
        reader_message = r.dx_reader_message(f.reader_result(junk, diagnoses=DX))
        reader = result.read_reader(reader_message)  # no Unreadable
        self.assertEqual([item['anesthesia'] for item in reader['codes']], ['MAC', [1, 2], 27])
        checker_message = r.dx_checker_message(f.checker_result(
            [{**agreeing('L1', junk[0]), 'correct_anesthesia': 'whatever it says'}],
            missed=[f.anesthetized(r.missed(MISSED), {'kind': None})], diagnosis_reviews=[f.dx_review('D1', 'Z12.11')]))
        checker = result.read_checker(checker_message)  # no Unreadable either
        combined = combine(reader, checker, diagnoses=True, anesthesia=True)
        self.assertEqual([row['status'] for row in combined['codes']], ['needs_review'] * 4)
        self.assertEqual([row['studio_reason'] for row in combined['codes']], [result.ANESTHESIA_UNREAD] * 4)

    def test_a_time_line_keeps_its_minutes_in_its_block_and_its_units_as_written(self):
        # settlement a: minutes in the block, units null - and nothing moves minutes into units, or computes time units
        for units, block in ((None, f.anesthesia(minutes=27)), (27, f.anesthesia(minutes=27)),
                             (None, f.anesthesia(minutes=None)), (2, f.anesthesia(minutes=27))):
            with self.subTest(units=units, minutes=block['minutes']):
                reader, checker = round_of([coded(TIME, 'ready', block, units=units)])
                (row,) = combine(reader, checker, diagnoses=True, anesthesia=True)['codes']
                self.assertEqual((row['units'], row['anesthesia']['minutes']), (units, block['minutes']))
                self.assertNotIn('time_units', row)
                self.assertNotIn('time_units', row['anesthesia'])

    def test_minutes_written_as_digits_reach_the_row_as_a_number_with_their_gap_named(self):
        # S2-CLIN-4: the block reads, and the row keeps the minutes as an integer; the checker is listed the block
        # exactly as the reader wrote it. S2's eleventh repair, R11-3 (the lead's D1108, the rulings' Clarification 10;
        # amended on purpose - this test held nothing, the ready line left ready): minutes written as digits are text
        # where the form gives a whole number, a named gap - still stored as their number, the round held, the line
        # with CPT Studio's reason
        line = coded(TIME, 'ready', {**f.anesthesia(), 'minutes': '27'})
        reader, checker = round_of([line])
        gap = result.GAP_NUMBER.format(answer="coding review's", where='codes item 1, anesthesia, minutes')
        # read as an answered round: in round 1 a ready time line waits for the office's answer - here, the round
        # asking nothing, a person (S2's fourth repair, R4-CLIN-3; amended on purpose) - its minutes read the same
        combined = combine(reader, checker, diagnoses=True, anesthesia=True, answered=True)
        (row,) = combined['codes']
        self.assertEqual((row['status'], row['anesthesia']['minutes'], row['units']), ('needs_review', 27, None))
        self.assertEqual((row['studio_reason'], combined['problems'][-1]), (result.ANSWER_PART_UNREAD, gap))
        self.assertFalse([text for text in combined['problems'] if 'details as written' in text])  # the block read
        (first,) = combine(reader, checker, diagnoses=True, anesthesia=True)['codes']
        self.assertEqual((first['status'], first['studio_reason'], first['anesthesia']['minutes']),
                         ('needs_review', result.DIRECTION_UNASKED, 27))
        listed = result.listing(reader, diagnoses=True, anesthesia=True)
        self.assertEqual(listed['lines'][0]['anesthesia']['minutes'], '27')

    def test_a_line_another_rule_held_keeps_that_rule_s_reason(self):
        # D-R32-1 holds a ready line its review states other units of, with HELD_WHILE_AGREEING, which the page reads as
        # the line's second check: a bad block holds it too, and the problems say so - the sentence is not replaced
        line = coded(TIME, 'ready', {**f.anesthesia(), 'minutes': -5})
        reader = f.reader_result([line], diagnoses=DX)
        checker = f.checker_result([{**agreeing('L1', line), 'correct_units': 2}],
                                   diagnosis_reviews=[f.dx_review('D1', 'Z12.11')])
        # read as an answered round (S2's fifth repair, R5-CLIN-1; amended on purpose: round 1 is read below)
        (row,) = combine(reader, checker, diagnoses=True, anesthesia=True, answered=True)['codes']
        self.assertEqual((row['status'], row['studio_reason'], row['anesthesia']),
                         ('needs_review', result.HELD_WHILE_AGREEING, None))
        self.assertIn(f'L1 {TIME} anesthesia details as written: ',
                      combine(reader, checker, diagnoses=True, anesthesia=True, answered=True)['problems'][-1])
        # round 1: the block, as written, declares a time line, so the line waits for the office exactly as the same
        # line with a block that reads - here, the round asking nothing, a person decides it with DIRECTION_UNASKED in
        # place of the hold's sentence -, its unread block kept in the problems
        reads = coded(TIME, 'ready')
        control = combine(f.reader_result([reads], diagnoses=DX),
                                 f.checker_result([{**agreeing('L1', reads), 'correct_units': 2}],
                                                  diagnosis_reviews=[f.dx_review('D1', 'Z12.11')]),
                                 diagnoses=True, anesthesia=True)['codes'][0]
        first = combine(reader, checker, diagnoses=True, anesthesia=True)
        self.assertEqual([(first['codes'][0]['status'], first['codes'][0]['studio_reason']),
                          (control['status'], control['studio_reason'])],
                         [('needs_review', result.DIRECTION_UNASKED)] * 2)
        self.assertIn(f'L1 {TIME} anesthesia details as written: ', first['problems'][-1])

    def test_without_anesthesia_a_block_is_never_read(self):
        # every other round: combine's rows, questions, problems and diagnoses are those of the same answers with no
        # block, whatever the lines carry - a good block, a bad one, none
        items = [coded(TIME, 'ready'), coded(CANDIDATE, 'not_supported', 'junk'), f.code(BLOCK, 'ready')]
        missed = [f.anesthetized(r.missed(MISSED, units=None), {'kind': 'x'})]
        reader, checker = round_of(items, missed=missed)
        for diagnoses in (True, False):
            with self.subTest(diagnoses=diagnoses):
                read = combine(reader, checker, diagnoses=diagnoses)
                self.assertEqual(read, combine(stripped(reader), stripped(checker, 'missed_codes'),
                                                      diagnoses=diagnoses))
                self.assertFalse(any('anesthesia' in row for row in read['codes']))
        self.assertEqual(result.asked_about(reader, checker), result.asked_about(stripped(reader), checker))


class WaitingStaysWaitingTests(SimpleTestCase):
    """S2's second clinical refutation, R2-CLIN-1 and R2-CLIN-2 (the lead's Clarification 2, "waiting stays waiting"):
    the lens's combine probes (verify-r2-clinical/test_probe_r2_combine.py, tests a and b) kept as regression tests with
    their controls, and the decision around them. Round 1 as ruling R3 (e) makes it: each time line waits on the
    direction question with the pricing modifier written first (A8). In an anesthesia round a waiting line waits
    whatever the second check says - its disagreement kept beside it -, the encounter awaits the office's answer and no
    decision can be recorded on it; every other round reads the same answers as release 2 does, sending them to a
    person."""

    QUESTIONS = [{'id': 'Q1', 'question': DIRECTION, 'affects': ['L1', 'L2']}]

    @staticmethod
    def waiting(provider, modifiers, status='needs_answer', question_ids=('Q1',)):
        """A round-1 time line of ``status`` (waiting on the direction question by default), its block readable."""
        return {'code': TIME, 'units': None, 'modifiers': list(modifiers), 'status': status, 'reason': 'Synthetic.',
                'evidence': [{'quote': 'removed by cold snare', 'page': 1}], 'question_ids': list(question_ids),
                'diagnosis_pointers': ['D1'], 'anesthesia': f.anesthesia(provider=provider)}

    @staticmethod
    def review(label, line, verdict, modifiers, *, status='needs_answer'):
        """A review of ``label`` stating ``status`` and ``modifiers``, naming Q1 - the pricing modifier disputed as
        CHECKER_SYSTEM_ANES orders when ``modifiers`` leaves it out."""
        return {**r.review(label, TIME, verdict, status=status,
                           reason='The pricing modifier rests on facts the office has not answered.'),
                'correct_units': None, 'correct_modifiers': list(modifiers), 'correct_diagnosis_pointers': ['D1'],
                'question_ids': ['Q1'], 'correct_anesthesia': line['anesthesia']}

    def outcome(self, lines, reviews, missed=(), questions=None, *, anesthesia=True):
        """(combine's dict, the encounter's state with no decision) of the round's two answers."""
        reader = f.reader_result(lines, diagnoses=DX, questions=self.QUESTIONS if questions is None else questions)
        checker = f.checker_result(reviews, missed=list(missed), diagnosis_reviews=[f.dx_review('D1', 'Z12.11')])
        combined = combine(reader, checker, diagnoses=True, anesthesia=anesthesia)
        return combined, derived(combined)

    def test_a_two_providers_lines_each_pricing_modifier_disputed_keep_waiting(self):
        # the lens's probe a (case 1's shape): two providers each bill the anesthetic, each line waiting on Q1 with its
        # pricing modifier; the checker disputes each pricing modifier, as its text orders - the control: it agrees
        lines = [self.waiting('anesthesiologist', ['QY', 'QS', 'P2']), self.waiting('crna', ['QX', 'QS', 'P2'])]
        for verdict in ('agree', 'disagree'):
            with self.subTest(checker=verdict):
                said = [line['modifiers'] if verdict == 'agree' else line['modifiers'][1:] for line in lines]
                reviews = [self.review(f'L{number}', line, verdict, modifiers)
                           for number, (line, modifiers) in enumerate(zip(lines, said), start=1)]
                combined, state_ = self.outcome(lines, reviews)
                rows = combined['codes']
                self.assertEqual([row['status'] for row in rows], ['needs_answer', 'needs_answer'])
                self.assertEqual(state_, state.AWAITING_ANSWER)
                self.assertEqual([decisions.allowed_actions(row, None, True) for row in rows], [[], []])
                # the lines as written, the second check as read: the disagreement kept beside each line
                self.assertEqual([row['modifiers'] for row in rows], [line['modifiers'] for line in lines])
                self.assertEqual([(row['second_check']['agrees'], row['second_check']['verdict'],
                                   row['second_check']['correct_modifiers']) for row in rows],
                                 [(verdict == 'agree', verdict, modifiers) for modifiers in said])
                self.assertEqual([(q['text'], q['lines']) for q in combined['questions']], [(DIRECTION, ['L1', 'L2'])])
                self.assertFalse(any('studio_reason' in row for row in rows))
                # every other round: release 2's rule - the disputed lines go to a person, the agreed ones wait
                plain, plain_state = self.outcome(lines, reviews, anesthesia=False)
                self.assertEqual([row['status'] for row in plain['codes']],
                                 ['needs_answer' if verdict == 'agree' else 'needs_review'] * 2)
                self.assertEqual(plain_state, state.AWAITING_ANSWER if verdict == 'agree' else state.NEEDS_REVIEW)

    def test_b_the_second_provider_s_line_the_checker_adds_waits_on_the_same_question(self):
        # the lens's probe b: the checker agrees with the reader's line and lists the second provider's line as a missed
        # code, needs_answer on the same question (Q1) - stored needs_answer, its question ids kept: Q1 names it; the
        # control: the same missed code listed ready goes to a person, as every missed code does
        lines = [self.waiting('anesthesiologist', ['QK', 'P2'])]
        reviews = [self.review('L1', lines[0], 'agree', lines[0]['modifiers'])]

        def missed_code(status):
            return {**r.missed(TIME, status, units=None, modifiers=['QX', 'P2'], reason='Synthetic.'),
                    'question_ids': ['Q1'], 'diagnosis_pointers': ['D1'], 'anesthesia': f.anesthesia(provider='crna')}
        # S2's fourth repair, R4-CLIN-3 (amended on purpose): the same missed code listed ready is a time line, so in
        # round 1 it waits too - on the question its ids name -, and goes to a person only in an answered round
        for status, answered, shown in (('needs_answer', False, 'needs_answer'), ('ready', False, 'needs_answer'),
                                        ('needs_answer', True, 'needs_answer'), ('ready', True, 'needs_review')):
            with self.subTest(missed=status, answered=answered):
                reader = f.reader_result(lines, diagnoses=DX, questions=self.QUESTIONS)
                checker = f.checker_result(reviews, missed=[missed_code(status)],
                                           diagnosis_reviews=[f.dx_review('D1', 'Z12.11')])
                combined = combine(reader, checker, diagnoses=True, anesthesia=True, answered=answered)
                state_ = derived(combined)
                rows = {row['line']: row for row in combined['codes']}
                self.assertEqual([(label, row['status']) for label, row in rows.items()],
                                 [('L1', 'needs_answer'), ('M1', shown)])
                self.assertEqual(rows['M1']['modifiers'], ['QX', 'P2'])
                self.assertEqual((rows['M1']['listed_by'], rows['M1']['listed_status'], rows['M1']['second_check']),
                                 ('checker', status, None))
                self.assertEqual(rows['M1']['question'], DIRECTION)
                self.assertEqual([(q['text'], q['lines']) for q in combined['questions']],
                                 [(DIRECTION, ['L1', 'M1'])])
                self.assertEqual(decisions.allowed_actions(rows['M1'], None, True),
                                 [] if shown == 'needs_answer' else ['approve', 'reject'])
                self.assertEqual(state_, state.AWAITING_ANSWER)
        # every other round: release 2's rule - every missed code is needs_review, the waiting one too
        plain, _state = self.outcome(lines, reviews, [missed_code('needs_answer')], anesthesia=False)
        self.assertEqual([row['status'] for row in plain['codes']], ['needs_answer', 'needs_review'])

    def test_a_line_a_review_marks_needs_answer_waits_whatever_the_reader_listed(self):
        # the second half of R2-CLIN-1: a ready or not_supported line a review that belongs to it marks correct_status
        # needs_answer waits - agreeing or not -, its second check the review that says so
        for listed in ('ready', 'not_supported'):
            for verdict in ('agree', 'disagree'):
                with self.subTest(listed=listed, verdict=verdict):
                    line = self.waiting('crna', ['QZ', 'P2'], status=listed, question_ids=())
                    combined, state_ = self.outcome([line], [self.review('L1', line, verdict, ['QZ', 'P2'])])
                    (row,) = combined['codes']
                    self.assertEqual(row['status'], 'needs_answer')
                    self.assertEqual((row['second_check']['verdict'], row['second_check']['correct_status']),
                                     (verdict, 'needs_answer'))
                    self.assertNotIn('studio_reason', row)
                    self.assertEqual(state_, state.AWAITING_ANSWER)
                    self.assertEqual(decisions.allowed_actions(row, None, True), [])
                    (plain,) = self.outcome([line], [self.review('L1', line, verdict, ['QZ', 'P2'])],
                                            anesthesia=False)[0]['codes']
                    self.assertEqual(plain['status'], 'needs_review')
        # the control: a review stating any other status sends the disputed line to a person, as in every round - once
        # the office has answered: in round 1 the disputed line is a time line the DX reading leaves needs_review, so it
        # waits for the office (S2's fourth repair, R4-CLIN-3; amended on purpose)
        line = self.waiting('crna', ['QZ', 'P2'], status='ready', question_ids=())
        for status in ('ready', 'not_supported', 'Needs_answer', ' needs_answer'):
            with self.subTest(review_status=status):
                reader = f.reader_result([line], diagnoses=DX, questions=self.QUESTIONS)
                checker = f.checker_result([self.review('L1', line, 'disagree', ['QZ'], status=status)],
                                           diagnosis_reviews=[f.dx_review('D1', 'Z12.11')])
                (later,) = combine(reader, checker, diagnoses=True, anesthesia=True, answered=True)['codes']
                self.assertEqual(later['status'], 'needs_review')
                (row,) = combine(reader, checker, diagnoses=True, anesthesia=True)['codes']
                self.assertEqual((row['status'], row.get('studio_reason')), ('needs_answer', None))

    def test_reviews_that_reach_a_waiting_line_from_elsewhere_never_make_it_decidable(self):
        # an unmatched review naming its code, and one placed nowhere, send release 2's line to a person; the line
        # waiting for the office's answer in an anesthesia round keeps waiting, both counted on its second check
        line = self.waiting('crna', ['QK', 'P2'])
        own = self.review('L1', line, 'agree', line['modifiers'])
        for name, stray in (('unmatched by its code', {**own, 'line': 'L7'}),
                            ('placed nowhere', {**own, 'line': 'L7', 'code': '00999'})):
            with self.subTest(review=name):
                combined, state_ = self.outcome([line], [own, stray])
                (row,) = combined['codes']
                self.assertEqual(row['status'], 'needs_answer')
                self.assertEqual(row['second_check']['unmatched'] + row['second_check']['unplaced'], 1)
                self.assertEqual(state_, state.AWAITING_ANSWER)
                (plain,) = self.outcome([line], [own, stray], anesthesia=False)[0]['codes']
                self.assertEqual(plain['status'], 'needs_review')

    def test_a_round_that_asked_the_office_nothing_holds_its_waiting_lines_for_a_person(self):
        # Clarification 2: a round that asked the office nothing - no question of the reader's or the checker's - holds
        # every waiting line for a person, with CPT Studio's reason, and asks nothing about them - L3, a ready time line
        # agreed to, among them (S2's fourth repair, R4-CLIN-3; amended on purpose: it stayed ready) -, and a waiting
        # diagnosis keeps CPT Studio's own question, as in every round
        lines = [self.waiting('anesthesiologist', ['QK', 'P2'], question_ids=()),
                 self.waiting('crna', ['QZ', 'P2'], status='ready', question_ids=()),
                 self.waiting('crna', ['P2'], status='ready', question_ids=())]
        reviews = [self.review('L1', lines[0], 'disagree', ['P2']),
                   self.review('L2', lines[1], 'agree', ['QZ', 'P2']),
                   {**self.review('L3', lines[2], 'agree', ['P2'], status='ready'), 'question_ids': []}]
        reviews = [{**review, 'question_ids': []} for review in reviews]
        missed = {**r.missed(TIME, 'needs_answer', units=None, modifiers=['QX', 'P2'], reason='Synthetic.'),
                  'question_ids': [], 'diagnosis_pointers': ['D1'], 'anesthesia': f.anesthesia()}
        combined, state_ = self.outcome(lines, reviews, [missed], questions=[])
        self.assertEqual([(row['line'], row['status'], row.get('studio_reason')) for row in combined['codes']],
                         [('L1', 'needs_review', result.DIRECTION_UNASKED),
                          ('L2', 'needs_review', result.DIRECTION_UNASKED),
                          ('L3', 'needs_review', result.DIRECTION_UNASKED),
                          ('M1', 'needs_review', result.DIRECTION_UNASKED)])
        self.assertEqual(combined['questions'], [])
        self.assertEqual(state_, state.NEEDS_REVIEW)
        self.assertEqual([decisions.allowed_actions(row, None, True) for row in combined['codes']],
                         [['approve', 'reject']] * 4)
        self.assertEqual([row['question'] for row in combined['codes']], [None] * 4)
        # the lines as written, each second check as read
        self.assertEqual([row['modifiers'] for row in combined['codes']],
                         [['QK', 'P2'], ['QZ', 'P2'], ['P2'], ['QX', 'P2']])
        self.assertEqual(combined['codes'][0]['second_check']['verdict'], 'disagree')
        # the control: the same answers, the round asking the office one question - every waiting line waits, L3 among
        # them (R4-CLIN-3), those no question names - L2, L3 and M1, one code - asked about by one CPT Studio question
        # naming the three (S2's seventh repair, R7-CLIN-2, the lead's D1093: CPT Studio's own questions merge only
        # with each other; amended on purpose again - the sixth repair asked each its own question in the same words)
        combined, state_ = self.outcome(lines, reviews, [missed],
                                        questions=[{'id': 'Q1', 'question': DIRECTION, 'affects': ['L1']}])
        self.assertEqual([(row['line'], row['status'], row.get('studio_reason')) for row in combined['codes']],
                         [('L1', 'needs_answer', None), ('L2', 'needs_answer', None), ('L3', 'needs_answer', None),
                          ('M1', 'needs_answer', None)])
        self.assertEqual([(q['text'], q['lines'], q['source']) for q in combined['questions']],
                         [(DIRECTION, ['L1'], 'reader'),
                          (result.UNASKED_QUESTION.format(code=TIME), ['L2', 'L3', 'M1'], 'studio')])
        self.assertEqual(state_, state.AWAITING_ANSWER)
        # a question the checker alone asked is the round's question too
        checker_asks = [{**reviews[0], 'question_ids': ['C1']}] + reviews[1:]
        reader = f.reader_result(lines, diagnoses=DX, questions=[])
        checker = f.checker_result(checker_asks, missed=[missed], questions=[
            {'id': 'C1', 'question': DIRECTION, 'affects': ['L1']}], diagnosis_reviews=[f.dx_review('D1', 'Z12.11')])
        rows = combine(reader, checker, diagnoses=True, anesthesia=True)['codes']
        self.assertEqual([row['status'] for row in rows], ['needs_answer'] * 4)
        # an answered round: the waiting rule leaves the ready line agreed to ready, every other waits - and S5's check
        # across the lines holds it (amended on purpose: it stayed ready): L2 and M1, waiting, are primary time lines of
        # its provider too, and one provider has one
        rows = combine(reader, checker, diagnoses=True, anesthesia=True, answered=True)['codes']
        self.assertEqual([row['status'] for row in rows],
                         ['needs_answer', 'needs_answer', 'needs_review', 'needs_answer'])
        self.assertEqual(rows[2]['studio_reason'], result.TWO_PRIMARIES.format(others='L2 and M1', provider='crna'))
        self.assertEqual([row.get('studio_reason') for row in rows[:2] + rows[3:]], [None] * 3)
        # every other round: release 2's rule, the round asking or not
        plain, _state = self.outcome(lines, reviews, [missed], questions=[], anesthesia=False)
        self.assertEqual([(row['status'], row.get('studio_reason')) for row in plain['codes']],
                         [('needs_review', None), ('needs_review', result.HELD_WHILE_AGREEING), ('ready', None),
                          ('needs_review', None)])
        self.assertEqual(plain['questions'], [])

    def test_a_round_that_asked_nothing_keeps_a_waiting_diagnosis_s_own_question(self):
        # the diagnoses are the other categories' own (Clarification 2): a needs_answer diagnosis no question names gets
        # CPT Studio's own question in every round, and the waiting code lines of an anesthesia round that asked nothing
        # still go to a person
        line = self.waiting('crna', ['QK', 'P2'], question_ids=())
        reader = f.reader_result([line], diagnoses=[f.diagnosis('K63.5', 'needs_answer', reason='Synthetic.')],
                                 questions=[])
        checker = f.checker_result([{**self.review('L1', line, 'agree', line['modifiers']), 'question_ids': []}],
                                   diagnosis_reviews=[f.dx_review('D1', 'K63.5', status='needs_answer')])
        combined = combine(reader, checker, diagnoses=True, anesthesia=True)
        plain = combine(reader, checker, diagnoses=True)
        self.assertEqual([(row['status'], row.get('studio_reason')) for row in combined['codes']],
                         [('needs_review', result.DIRECTION_UNASKED)])
        self.assertEqual([row['status'] for row in combined['diagnoses']], ['needs_answer'])
        self.assertEqual([(q['text'], q['lines'], q['source']) for q in combined['questions']],
                         [(result.UNASKED_QUESTION.format(code='K63.5'), ['D1'], 'studio')])
        self.assertEqual(combined['diagnoses'], plain['diagnoses'])
        self.assertEqual(derived(combined), state.AWAITING_ANSWER)
        # every other round: the waiting code line agreed to waits, CPT Studio's question about each
        self.assertEqual([row['status'] for row in plain['codes']], ['needs_answer'])
        self.assertEqual([q['lines'] for q in plain['questions']], [['L1'], ['D1']])

    def test_the_reason_stays_beside_an_unread_block_which_the_problems_keep(self):
        # a waiting line whose block cannot be read, in a round that asked nothing: held for a person, the reason the
        # first CPT Studio gives it, the block's words kept in the problems - S2's eleventh repair, R11-3 (the lead's
        # D1108; amended on purpose): its minutes written with a unit are text where the form gives a whole number, a
        # named gap after them
        line = {**self.waiting('crna', ['QK', 'P2'], question_ids=()),
                'anesthesia': {**f.anesthesia(), 'minutes': '27 min'}}
        combined, _state = self.outcome([line], [{**self.review('L1', line, 'agree', line['modifiers']),
                                                  'question_ids': []}], questions=[])
        (row,) = combined['codes']
        self.assertEqual((row['status'], row['studio_reason'], row['anesthesia']),
                         ('needs_review', result.DIRECTION_UNASKED, None))
        self.assertEqual(combined['problems'][-2:], [
            f'L1 {TIME} anesthesia details as written: ' + json.dumps(line['anesthesia'], ensure_ascii=False),
            result.GAP_NUMBER.format(answer="coding review's", where='codes item 1, anesthesia, minutes')])


class ReadAsADxRoundTests(SimpleTestCase):
    """S2's third clinical re-attack, R3-CLIN-3 (the lead's D1057; the rulings' Clarification 3): waiting stays waiting
    changes nothing else. In an anesthesia round the diagnoses, every line that is not waiting and every question of
    the reader's or the checker's come out exactly as in a DX round given the same reads - a review carrying its own
    question text included -; only the waiting lines' statuses and reasons differ, a waiting line no question names
    asked about by CPT Studio's own question; asked_about and combine read the round alike. The lens's combine probe S5
    (verify-r3-clinical/test_probe_r3_combine.py) and its control kept as regression tests, then a generated corpus
    read both ways. S2's fourth repair, R4-CLIN-1 (amended on purpose): a waiting line is a needs_answer row, so after
    the DX round's questions come the questions its own reviews wrote on themselves that the DX round does not ask -
    every question the DX round asks is still its own, never folded into (ReviewQuestionOfAWaitingLineTests). Synthetic
    values in the code shape, never coding advice."""

    @staticmethod
    def line(code, status, kind='time', question=None, question_ids=()):
        """A reader line - or, given to the checker, a missed code - of ``kind``, its block readable."""
        timed = kind == 'time'
        return {'code': code, 'units': None if timed else 1, 'modifiers': ['QK', 'P2'] if timed else ['P2'],
                'status': status, 'reason': 'Synthetic.', 'evidence': [{'quote': 'removed by cold snare', 'page': 1}],
                'question': question, 'question_ids': list(question_ids), 'diagnosis_pointers': ['D1'],
                'anesthesia': f.anesthesia(kind=kind, minutes=27 if timed else None,
                                           segments=(('08:02', '08:29'),) if timed else ())}

    @staticmethod
    def review(label, item, verdict, *, status=None, question=None, question_ids=()):
        """A review of ``label`` stating the line's own units and modifiers, ``status`` (the line's own by default) and,
        when given, its own question text."""
        return {**r.review(label, item['code'], verdict, status=status or item['status'], question=question),
                'correct_units': item['units'], 'correct_modifiers': list(item['modifiers']),
                'correct_diagnosis_pointers': ['D1'], 'question_ids': list(question_ids)}

    @staticmethod
    def waiting_of(reader, checker, dx=None, answered=False):
        """The waiting lines by Clarification 2's rule, read here apart from combine: a reader line listed
        needs_answer or whose own review (its line and its code) states needs_answer, and a missed code listed
        needs_answer - and (S2's fourth repair, R4-CLIN-3), in a round made before any office answer, each code line
        whose block declares a time line that the DX round of the same reads (``dx``) leaves ready or needs_review -
        the kind read as the block is written, whether or not the rest of it reads (S2's fifth repair, R5-CLIN-1;
        amended on purpose: it read the block as anesthesia_block reads it - the corpus's blocks all read)."""
        floor = set()
        if dx is not None and not answered:
            written = [item.get('anesthesia') for item in reader.get('codes') or ()]
            written += [item.get('anesthesia') for item in checker.get('missed_codes') or ()]
            for row, block in zip(dx['codes'], written):
                if (isinstance(block, dict) and block.get('kind') == 'time'
                        and row['status'] in ('ready', 'needs_review')):
                    floor.add(row['line'])
        reviews = [item for item in checker.get('reviews') or () if isinstance(item, dict)]
        out = set()
        for number, item in enumerate(reader.get('codes') or (), start=1):
            own = [review for review in reviews if review.get('line') == f'L{number}' and review.get('code') == item['code']]
            if item['status'] == 'needs_answer' or any(review.get('correct_status') == 'needs_answer' for review in own):
                out.add(f'L{number}')
        return floor | out | {f'M{number}' for number, item in enumerate(checker.get('missed_codes') or (), start=1)
                              if item['status'] == 'needs_answer'}

    @staticmethod
    def own_texts(reader, checker, label):
        """The question texts, folded, that the reviews belonging to reader line ``label`` (its line and its code)
        write on themselves: in "question", or as a question object in their question_ids."""
        number = int(label[1:]) if label.startswith('L') else 0
        items = reader.get('codes') or ()
        if not 0 < number <= len(items):
            return set()
        out = set()
        for review in checker.get('reviews') or ():
            if review.get('line') != label or review.get('code') != items[number - 1]['code']:
                continue
            if isinstance(review.get('question'), str):
                out.add(result._folded(review['question']))
            out |= {result._folded(entry['question']) for entry in review.get('question_ids') or ()
                    if isinstance(entry, dict) and isinstance(entry.get('question'), str)}
        return out

    def assert_read_as_a_dx_round(self, reader, checker, answered=False, sections_read=True, reader_read=False):
        """The anesthesia round's combination - made after an office answer when ``answered`` (R3-CLIN-4), its
        diagnosis sections read exactly or not (``sections_read``, ``reader_read``: studio.jobs passes both; S2's fourth
        repair, R4-CLIN-2) - is the DX round's of the same reads but for the waiting lines' statuses and reasons, CPT
        Studio's own questions about them, and the questions their own reviews wrote on themselves that the DX round
        does not ask (R4-CLIN-1): (the anesthesia round's, the DX round's, the waiting lines)."""
        reads = {'sections_read': sections_read, 'reader_read': reader_read}
        anes = combine(reader, checker, diagnoses=True, anesthesia=True, answered=answered, **reads)
        dx = combine(reader, checker, diagnoses=True, **reads)
        waiting = self.waiting_of(reader, checker, dx, answered)
        self.assertEqual((anes['diagnoses'], anes['problems']), (dx['diagnoses'], dx['problems']))
        self.assertEqual([row['line'] for row in anes['codes']], [row['line'] for row in dx['codes']])
        for mine, theirs in zip(anes['codes'], dx['codes']):
            if mine['line'] in waiting:  # its status and reason alone differ
                self.assertEqual(without(mine, 'anesthesia', 'status', 'studio_reason'),
                                 without(theirs, 'status', 'studio_reason'))
                self.assertIn((mine['status'], mine.get('studio_reason')),
                              (('needs_answer', None),) if answered
                              else (('needs_answer', None), ('needs_review', result.DIRECTION_UNASKED)))
            else:
                self.assertEqual(without(mine, 'anesthesia'), theirs)
        # every question of the reader's or the checker's is the DX round's - its id, text, lines and codes, in order -
        # and CPT Studio's own questions about no waiting line are the DX round's too (their ids aside: a round that
        # asked nothing reads its questions again without the lines it holds for a person, which renumbers them)
        def coders(out):
            return [question for question in out['questions'] if question['source'] != 'studio']

        def apart(out):
            return [without(question, 'id') for question in out['questions']
                    if question['source'] == 'studio' and not set(question['lines']) & waiting]
        # S2's fourth repair, R4-CLIN-1 (amended on purpose: the third repair held the coders' questions equal): after
        # the DX round's questions come those the waiting lines' own reviews wrote on themselves that the DX round does
        # not ask - each the checker's, naming waiting lines alone, its text none of the DX round's and one a review
        # that belongs to each line it names wrote on itself
        dx_coders = coders(dx)
        self.assertEqual(coders(anes)[:len(dx_coders)], dx_coders)
        dx_texts = {result._folded(question['text']) for question in dx['questions']}
        for question in coders(anes)[len(dx_coders):]:
            self.assertEqual(question['source'], 'checker')
            self.assertTrue(question['lines'])
            self.assertLessEqual(set(question['lines']), waiting)
            self.assertNotIn(result._folded(question['text']), dx_texts)
            for label in question['lines']:
                self.assertIn(result._folded(question['text']), self.own_texts(reader, checker, label))
        self.assertEqual(apart(anes), apart(dx))
        # no line waits on nothing: each needs_answer line is named by a question the office can answer
        for row in anes['codes'] + anes['diagnoses']:
            if row['status'] == 'needs_answer':
                self.assertTrue(any(row['line'] in question['lines'] for question in anes['questions']), row['line'])
        # asked_about - what studio.jobs gives the official list - is the lines the anesthesia round's hold read as asked
        self.assertEqual(result._combination(reader, checker, diagnoses=True, anesthesia=True, answered=answered,
                                             **reads)[1], result.asked_about(reader, checker))
        return anes, dx, waiting

    def s5(self, review_question):
        """The lens's probe S5: the reader asks the direction question naming no line, L1 waits on it and L2 is a
        ready block line; the checker disputes L1, writing ``review_question`` on its review (the same words, or
        None), and agrees with L2. Release 3.2 (D519): a question the reader writes that names no line holds every
        ready line."""
        waiting = self.line(TIME, 'needs_answer')
        ready = self.line(BLOCK, 'ready', kind='separate')
        reader = f.reader_result([waiting, ready], diagnoses=[f.diagnosis('Z12.11', 'ready')],
                                 questions=[{'id': 'Q1', 'question': DIRECTION}])
        checker = f.checker_result([self.review('L1', waiting, 'disagree', status='needs_answer',
                                                question=review_question),
                                    self.review('L2', ready, 'agree')],
                                   diagnosis_reviews=[f.dx_review('D1', 'Z12.11')])
        return reader, checker

    def test_s5_a_review_s_own_question_moves_no_question_and_no_hold(self):
        # the lens's probe S5: the waiting rule asked the disputing review's own text about L1, which folded into the
        # reader's question and made it name L1 - so it no longer named no line, and D519's hold let L2 and the
        # diagnosis stay ready where a DX round of the same reads holds them for a person
        reader, checker = self.s5(DIRECTION)
        anes, dx, waiting = self.assert_read_as_a_dx_round(reader, checker)
        self.assertEqual(waiting, {'L1'})
        self.assertEqual([(row['line'], row['status'], row.get('studio_reason')) for row in anes['codes'] + anes['diagnoses']],
                         [('L1', 'needs_answer', None), ('L2', 'needs_review', result.HELD_WHILE_AGREEING),
                          ('D1', 'needs_review', result.HELD_WHILE_AGREEING)])
        self.assertEqual([(row['line'], row['status']) for row in dx['codes'] + dx['diagnoses']],
                         [('L1', 'needs_review'), ('L2', 'needs_review'), ('D1', 'needs_review')])
        # the reader's question names no line, as in the DX round; L1 waits on CPT Studio's own, after it
        self.assertEqual([(q['text'], q['lines'], q['source']) for q in anes['questions']],
                         [(DIRECTION, [], 'reader'), (result.UNASKED_QUESTION.format(code=TIME), ['L1'], 'studio')])
        self.assertEqual([(q['text'], q['lines'], q['source']) for q in dx['questions']], [(DIRECTION, [], 'reader')])
        self.assertEqual(anes['codes'][0]['second_check']['question'], DIRECTION)  # shown beside the line, as read
        self.assertEqual(result.asked_about(reader, checker), ['L1', 'L2', 'D1'])
        self.assertEqual(derived(anes), state.AWAITING_ANSWER)
        self.assertEqual([decisions.allowed_actions(row, None, True) for row in anes['codes']],
                         [[], ['approve', 'reject']])

    def test_s5_control_without_the_review_s_own_question(self):
        reader, checker = self.s5(None)
        anes, _dx, _waiting = self.assert_read_as_a_dx_round(reader, checker)
        self.assertEqual([(row['line'], row['status']) for row in anes['codes'] + anes['diagnoses']],
                         [('L1', 'needs_answer'), ('L2', 'needs_review'), ('D1', 'needs_review')])

    # the generated corpus: L1's review, the round's questions, a missed code, a stray review and the diagnosis, each
    # of every kind, over one or two reader lines
    REVIEW_KINDS = {  # L1's review: (verdict, the status it states - None the line's own -, its own question)
        'none': None, 'agree': ('agree', None, None), 'disagree': ('disagree', None, None),
        'agree needs_answer': ('agree', 'needs_answer', None), 'disagree needs_answer': ('disagree', 'needs_answer', None),
        'agree, the question': ('agree', None, DIRECTION), 'disagree, the question': ('disagree', 'needs_answer', DIRECTION),
        'disagree, another question': ('disagree', None, 'Who placed the block?')}
    QUESTION_KINDS = ('none', 'top L1', 'top no line', 'on the line', 'ids Q1', 'checker C1')
    MISSED_KINDS = ('none', 'ready', 'needs_answer', 'needs_answer Q1')
    EXTRA_KINDS = ('none', 'unmatched', 'unplaced')

    def corpus(self):
        statuses = [(status,) for status in ('ready', 'needs_answer', 'not_supported')]
        statuses += [(status, 'ready') for status in ('ready', 'needs_answer', 'not_supported')]
        statuses += [('ready', 'needs_answer')]
        for lines, kind, asked, missed, extra, dx in itertools.product(statuses, self.REVIEW_KINDS, self.QUESTION_KINDS,
                                                                    self.MISSED_KINDS, self.EXTRA_KINDS,
                                                                    ('ready', 'waiting')):
            items = [self.line((TIME, BLOCK)[number], status, ('time', 'separate')[number],
                               question=DIRECTION if asked == 'on the line' and number == 0 else None,
                               question_ids=['Q1'] if asked == 'ids Q1' and number == 0 else ())
                     for number, status in enumerate(lines)]
            questions = {'top L1': [{'id': 'Q1', 'question': DIRECTION, 'affects': ['L1']}],
                         'ids Q1': [{'id': 'Q1', 'question': DIRECTION}],
                         'top no line': [{'id': 'Q1', 'question': DIRECTION}]}.get(asked, [])
            spec = self.REVIEW_KINDS[kind]
            reviews = [] if spec is None else [self.review('L1', items[0], spec[0], status=spec[1], question=spec[2])]
            reviews += [self.review(f'L{number}', item, 'agree') for number, item in enumerate(items[1:], start=2)]
            if extra != 'none':
                reviews.append({**self.review('L9', items[0], 'agree'), 'code': TIME if extra == 'unmatched' else '00999'})
            checker_questions = []
            if asked == 'checker C1' and reviews:
                reviews[0] = {**reviews[0], 'question_ids': ['C1']}
                checker_questions = [{'id': 'C1', 'question': DIRECTION, 'affects': ['L1']}]
            missed_codes = [] if missed == 'none' else [
                self.line(MISSED, 'ready' if missed == 'ready' else 'needs_answer', 'no_time',
                          question_ids=['Q1'] if missed == 'needs_answer Q1' else ())]
            diagnosis = (f.diagnosis('Z12.11', 'ready') if dx == 'ready' else f.diagnosis('K63.5', 'needs_answer'))
            reader = f.reader_result(items, diagnoses=[diagnosis], questions=questions)
            checker = f.checker_result(reviews, missed=missed_codes, questions=checker_questions,
                                       diagnosis_reviews=[f.dx_review('D1', diagnosis['code'], status=diagnosis['status'])])
            yield (lines, kind, asked, missed, extra, dx), reader, checker

    def test_every_round_of_the_corpus_is_read_as_a_dx_round_but_for_its_waiting_lines(self):
        # each round read as made before any office answer and, R3-CLIN-4, as an answered round - and (S2's fourth
        # repair, R4-CLIN-2; extended on purpose: the lens's probe 6 read the corpus with the defaults only) each with
        # its diagnosis sections read exactly or not, the reader's answer read exactly or not, as studio.jobs passes them
        cases = moved = 0
        for spec, reader, checker in self.corpus():
            cases += 1
            for answered, sections_read, reader_read in itertools.product((False, True), repeat=3):
                with self.subTest(spec=spec, answered=answered, sections_read=sections_read, reader_read=reader_read):
                    anes, dx, waiting = self.assert_read_as_a_dx_round(reader, checker, answered, sections_read,
                                                                       reader_read)
                    if not answered and sections_read and not reader_read:  # combine's defaults, as before
                        moved += any(without(mine, 'anesthesia') != theirs
                                     for mine, theirs in zip(anes['codes'], dx['codes']))
        # the corpus reaches the rule: rounds where a waiting line differs from the DX round's, and many where none does
        self.assertEqual(cases, 7 * len(self.REVIEW_KINDS) * len(self.QUESTION_KINDS) * len(self.MISSED_KINDS)
                         * len(self.EXTRA_KINDS) * 2)
        self.assertGreater(moved, cases // 4)
        self.assertLess(moved, cases)


class AnsweredRoundTests(SimpleTestCase):
    """S2's third clinical re-attack, R3-CLIN-4 (the lead's D1057; the rulings' Clarification 3): the never-asked hold
    applies only in a round made before the office answered anything (round 1; combine's ``answered`` False). In an
    answered round a waiting line that names no question waits on CPT Studio's own question exactly as in a DX round,
    the encounter awaiting the answer and no decision allowed on it. The lens's combine probe S2
    (verify-r3-clinical/test_probe_r3_combine.py) kept as a regression test, with the round-1 control. Synthetic values
    in the code shape, never coding advice."""

    line, review = staticmethod(ReadAsADxRoundTests.line), staticmethod(ReadAsADxRoundTests.review)

    def answered_round(self):
        """Round 2, the office having answered round 1's direction question: the reader still lists the time line
        needs_answer on round 1's question id and writes no question again; the checker agrees."""
        waiting = self.line(TIME, 'needs_answer', question_ids=['Q1'])
        reader = f.reader_result([waiting], diagnoses=[f.diagnosis('Z12.11', 'ready')], questions=[])
        checker = f.checker_result([self.review('L1', waiting, 'agree', question_ids=['Q1'])],
                                   diagnosis_reviews=[f.dx_review('D1', 'Z12.11')])
        return reader, checker

    def test_s2_the_answered_round_s_waiting_line_waits_on_cpt_studio_s_own_question_as_in_a_dx_round(self):
        reader, checker = self.answered_round()
        anes = combine(reader, checker, diagnoses=True, anesthesia=True, answered=True)
        dx = combine(reader, checker, diagnoses=True)
        # the lens's probe S2: DIRECTION_UNASKED released the line both reads keep waiting, the round having asked the
        # office nothing again - it waits, exactly as in the DX round of the same reads
        self.assertEqual([without(row, 'anesthesia') for row in anes['codes']], dx['codes'])
        self.assertEqual((anes['questions'], anes['diagnoses']), (dx['questions'], dx['diagnoses']))
        (row,) = anes['codes']
        self.assertEqual((row['status'], row.get('studio_reason')), ('needs_answer', None))
        self.assertEqual([(q['text'], q['lines'], q['source']) for q in anes['questions']],
                         [(result.UNASKED_QUESTION.format(code=TIME), ['L1'], 'studio')])
        self.assertEqual(derived(anes), state.AWAITING_ANSWER)
        self.assertEqual(decisions.allowed_actions(row, None, True), [])
        # the control, round 1's reading of the same answers (no office answer yet): held for a person, as before
        (held,) = combine(reader, checker, diagnoses=True, anesthesia=True)['codes']
        self.assertEqual((held['status'], held['studio_reason']), ('needs_review', result.DIRECTION_UNASKED))

    def test_an_answered_round_holds_no_waiting_line_for_a_person_whatever_it_asked(self):
        # WaitingStaysWaitingTests' round that asked nothing, made after an office answer: every waiting line waits - the
        # disputed one, the one a review says needs an answer, the missed code -, on one CPT Studio question about the
        # code they share, naming the three (S2's seventh repair, R7-CLIN-2, the lead's D1093: CPT Studio's own
        # questions merge only with each other; amended on purpose again - the sixth repair asked each its own question
        # in the same words); the ready line stays ready
        lines = [self.line(TIME, 'needs_answer'), self.line(TIME, 'ready'), self.line(BLOCK, 'ready', kind='separate')]
        reviews = [self.review('L1', lines[0], 'disagree', status='needs_answer'),
                   self.review('L2', lines[1], 'agree', status='needs_answer'), self.review('L3', lines[2], 'agree')]
        missed = self.line(TIME, 'needs_answer')
        reader = f.reader_result(lines, diagnoses=[f.diagnosis('Z12.11', 'ready')], questions=[])
        checker = f.checker_result(reviews, missed=[missed], diagnosis_reviews=[f.dx_review('D1', 'Z12.11')])
        for answered, expected, reason in ((True, 'needs_answer', None),
                                           (False, 'needs_review', result.DIRECTION_UNASKED)):
            with self.subTest(answered=answered):
                combined = combine(reader, checker, diagnoses=True, anesthesia=True, answered=answered)
                self.assertEqual([(row['line'], row['status'], row.get('studio_reason')) for row in combined['codes']],
                                 [('L1', expected, reason), ('L2', expected, reason), ('L3', 'ready', None),
                                  ('M1', expected, reason)])
                self.assertEqual([(q['text'], q['lines'], q['source']) for q in combined['questions']],
                                 [(result.UNASKED_QUESTION.format(code=TIME), ['L1', 'L2', 'M1'], 'studio')]
                                 if answered else [])
                self.assertEqual(derived(combined), state.AWAITING_ANSWER if answered else state.NEEDS_REVIEW)
                self.assertEqual([decisions.allowed_actions(row, None, True) for row in combined['codes']],
                                 [[], [], ['approve', 'reject'], []] if answered else [['approve', 'reject']] * 4)

    def test_answered_is_read_only_in_an_anesthesia_round(self):
        # every other round's combination is as before, whatever ``answered`` says
        reader, checker = self.answered_round()
        for diagnoses in (False, True):
            with self.subTest(diagnoses=diagnoses):
                self.assertEqual(combine(reader, checker, diagnoses=diagnoses, answered=True),
                                 combine(reader, checker, diagnoses=diagnoses))


class ReviewQuestionOfAWaitingLineTests(SimpleTestCase):
    """S2's fourth repair, R4-CLIN-1 (the lead's decision after the third repair's re-attack): a waiting line is a
    needs_answer row, so the DX round's fallback applies to it - when no question names it by its affects or a line's
    own "question" text, the question its review writes on itself with no id is asked about it, as a question of the
    checker's naming that waiting line alone, after the DX round's questions, and the never-asked hold counts it as
    asked. The third repair's reorder had lost it: the line went to a person with DIRECTION_UNASKED and no question the
    office could answer. The lens's probes U1-U3 and their control C1 (verify-r4-clinical/test_probe_r4_unasked.py) and
    its round asking the office only about the diagnosis (test_probe_r4_unasked_elif.py) kept as regression tests: the
    line waits, the office can answer it, no decision can be recorded on it. Every line that is not waiting, every
    question the DX round asks and every hold stay the DX round's (ReadAsADxRoundTests). Synthetic values in the code
    shape, never coding advice."""

    ASKED = ("Who personally performed, directed or supervised the anesthesia, the most cases directed at once across all "
             "patients and payers, whether every condition of medical direction was met, and any trainee's part?")

    @staticmethod
    def line(status, *, provider='anesthesiologist', question_ids=()):
        """A round-1 time line of ``status``, its pricing modifier written before the office answered, its block
        readable."""
        return {'code': TIME, 'units': None, 'modifiers': ['QK', 'P2'], 'status': status, 'reason': 'Synthetic.',
                'evidence': [{'quote': 'removed by cold snare', 'page': 1}], 'question': None,
                'question_ids': list(question_ids), 'diagnosis_pointers': ['D1'],
                'anesthesia': f.anesthesia(provider=provider)}

    @staticmethod
    def review(label, item, verdict, *, status, question=None, question_ids=()):
        """A review of ``label`` stating ``status`` and the line's own modifiers, writing ``question`` on itself."""
        return {**r.review(label, TIME, verdict, status=status, question=question), 'correct_units': None,
                'correct_modifiers': list(item['modifiers']), 'correct_diagnosis_pointers': ['D1'],
                'question_ids': list(question_ids)}

    def round_of(self, items, reviews, *, questions=(), checker_questions=(), diagnosis=None):
        diagnosis = diagnosis or f.diagnosis('Z12.11', 'ready')
        reader = f.reader_result(items, diagnoses=[diagnosis], questions=list(questions))
        checker = f.checker_result(reviews, questions=list(checker_questions), diagnosis_reviews=[
            f.dx_review('D1', diagnosis['code'], status=diagnosis['status'],
                        question_ids=list(diagnosis.get('question_ids') or ()))])
        return reader, checker

    def cases(self):
        """The lens's probes U1-U3: (name, reader, checker), the reader asking the office nothing."""
        waiting, ready = self.line('needs_answer'), self.line('ready')
        yield 'U1 a disputing review, its own question text', *self.round_of(
            [waiting], [self.review('L1', waiting, 'disagree', status='needs_answer', question=self.ASKED)])
        yield 'U2 a disputing review, a question object without an id in its question_ids', *self.round_of(
            [waiting], [self.review('L1', waiting, 'disagree', status='needs_answer',
                                    question_ids=[{'question': self.ASKED}])])
        yield 'U3 a ready line, an agreeing review stating needs_answer, its own question text', *self.round_of(
            [ready], [self.review('L1', ready, 'agree', status='needs_answer', question=self.ASKED)])

    def test_u1_to_u3_the_second_check_s_question_on_the_waiting_line_s_review_is_asked_and_the_line_waits(self):
        for name, reader, checker in self.cases():
            # S2's eleventh repair, R11-2 (the lead's D1108; amended on purpose): U2's question object written in its
            # question_ids is an item of a list of words that is not text, a named gap - the round held, CPT Studio's
            # reason on the line and the ready diagnosis to a person, the gap named last; what reads of it reads as
            # before: its question asked about the waiting line, which waits
            gap = name.startswith('U2')
            for answered in (False, True):  # round 1, and an answered round alike
                with self.subTest(case=name, answered=answered):
                    combined = combine(reader, checker, diagnoses=True, anesthesia=True, answered=answered)
                    (row,) = combined['codes']
                    self.assertEqual((row['status'], row.get('studio_reason')),
                                     ('needs_answer', result.ANSWER_PART_UNREAD if gap else None))
                    if gap:
                        self.assertEqual(combined['problems'][-1], result.GAP_TEXT.format(
                            answer="second check's", where='reviews item 1, question_ids item 1'))
                    self.assertEqual(combined['questions'], [{'id': 'q1', 'text': self.ASKED, 'lines': ['L1'],
                                                              'codes': [TIME], 'source': 'checker'}])
                    self.assertEqual(derived(combined), state.AWAITING_ANSWER)
                    self.assertEqual(decisions.allowed_actions(row, None, True), [])
                    # the line and its second check as read: the review's question shown beside it, as before
                    self.assertEqual(row['second_check']['question'], self.ASKED)
                    self.assertEqual(row['modifiers'], ['QK', 'P2'])
                    # the DX round of the same reads: the disputed line goes to a person, no question asked - a waiting
                    # line differs only in its status, and in the question that makes it answerable
                    dx = combine(reader, checker, diagnoses=True)
                    self.assertEqual(dx['codes'][0]['status'], 'needs_review')
                    self.assertEqual(dx['questions'], [])
                    self.assertEqual(without(row, 'anesthesia', 'status', 'studio_reason'),
                                     without(dx['codes'][0], 'status', 'studio_reason'))
                    held = [{**dx_row, 'status': 'needs_review', 'studio_reason': result.ANSWER_PART_UNREAD}
                            if dx_row['status'] == 'ready' else dx_row for dx_row in dx['diagnoses']]
                    self.assertEqual(combined['diagnoses'], held if gap else dx['diagnoses'])

    def test_c1_control_the_second_check_s_question_written_with_an_id_is_asked_as_before(self):
        waiting = self.line('needs_answer')
        reader, checker = self.round_of(
            [waiting], [self.review('L1', waiting, 'disagree', status='needs_answer', question_ids=['C1'])],
            checker_questions=[{'id': 'C1', 'question': self.ASKED, 'affects': ['L1']}])
        combined = combine(reader, checker, diagnoses=True, anesthesia=True)
        self.assertEqual([(row['status'], row.get('studio_reason')) for row in combined['codes']],
                         [('needs_answer', None)])
        self.assertEqual([(q['text'], q['lines'], q['source']) for q in combined['questions']],
                         [(self.ASKED, ['L1'], 'checker')])

    def test_a_round_asking_only_about_the_diagnosis_asks_the_review_s_question_about_the_waiting_line(self):
        # the lens's elif probe: the reader asks the office only whether the lesion was confirmed; the time line waits,
        # and its disputing review's question is asked about it - not CPT Studio's own question in its place
        waiting = self.line('needs_answer')
        diagnosis = f.diagnosis('K63.5', 'needs_answer', question_ids=['Q1'])
        reader, checker = self.round_of(
            [waiting], [self.review('L1', waiting, 'disagree', status='needs_answer', question=self.ASKED)],
            questions=[{'id': 'Q1', 'question': 'Was the lesion confirmed?', 'affects': ['D1']}], diagnosis=diagnosis)
        combined = combine(reader, checker, diagnoses=True, anesthesia=True)
        self.assertEqual([(row['line'], row['status']) for row in combined['codes'] + combined['diagnoses']],
                         [('L1', 'needs_answer'), ('D1', 'needs_answer')])
        self.assertEqual([(q['id'], q['text'], q['lines'], q['source']) for q in combined['questions']],
                         [('q1', 'Was the lesion confirmed?', ['D1'], 'reader'), ('q2', self.ASKED, ['L1'], 'checker')])

    def test_a_waiting_line_gets_what_the_dx_round_asks_about_the_same_line_needing_an_answer(self):
        # the lead's reading: a waiting line IS a needs_answer row. The same line, its review agreeing (a DX round keeps
        # it needs_answer and its fallback asks the review's question) or disputing (a DX round sends it to a person and
        # asks nothing): the anesthesia round asks exactly the DX round's question of the agreeing read, both ways
        waiting = self.line('needs_answer')
        agreeing = self.round_of([waiting], [self.review('L1', waiting, 'agree', status='needs_answer',
                                                         question=self.ASKED)])
        dx_asks = combine(*agreeing, diagnoses=True)['questions']
        self.assertEqual([(q['text'], q['lines'], q['source']) for q in dx_asks], [(self.ASKED, ['L1'], 'checker')])
        for verdict in ('agree', 'disagree'):
            with self.subTest(verdict=verdict):
                reader, checker = self.round_of([waiting], [self.review('L1', waiting, verdict, status='needs_answer',
                                                                        question=self.ASKED)])
                self.assertEqual(combine(reader, checker, diagnoses=True, anesthesia=True)['questions'], dx_asks)

    def test_two_waiting_lines_whose_reviews_write_the_same_words_are_asked_one_question(self):
        # case 1's shape: two providers each bill the anesthetic, each line waiting, the reader asking nothing; each
        # disputing review writes the same question on itself - one question naming both lines, as a question that more
        # than one line depends on is written once
        lines = [self.line('needs_answer'), self.line('needs_answer', provider='crna')]
        reader, checker = self.round_of(lines, [
            self.review(f'L{number}', item, 'disagree', status='needs_answer', question=self.ASKED)
            for number, item in enumerate(lines, start=1)])
        combined = combine(reader, checker, diagnoses=True, anesthesia=True)
        self.assertEqual([row['status'] for row in combined['codes']], ['needs_answer', 'needs_answer'])
        self.assertEqual([(q['text'], q['lines'], q['source']) for q in combined['questions']],
                         [(self.ASKED, ['L1', 'L2'], 'checker')])

    def test_a_waiting_line_a_question_names_by_its_affects_waits_on_it_alone(self):
        # as in a DX round: a line a question names by today's naming is not asked its reviews' questions too
        waiting = self.line('needs_answer')
        reader, checker = self.round_of(
            [waiting], [self.review('L1', waiting, 'disagree', status='needs_answer', question='Which provider?')],
            questions=[{'id': 'Q1', 'question': self.ASKED, 'affects': ['L1']}])
        combined = combine(reader, checker, diagnoses=True, anesthesia=True)
        self.assertEqual([(q['text'], q['lines'], q['source']) for q in combined['questions']],
                         [(self.ASKED, ['L1'], 'reader')])
        self.assertEqual(combined['codes'][0]['status'], 'needs_answer')

    def test_a_text_the_round_asks_already_is_never_folded_into_that_question(self):
        # R3-CLIN-3 stands (ReadAsADxRoundTests' S5): the reader asks the same words naming no line, so they are asked
        # already - the reader's question still names no line, as in the DX round, and the waiting line waits on CPT
        # Studio's own question, the round having asked the office something
        waiting = self.line('needs_answer')
        reader, checker = self.round_of(
            [waiting], [self.review('L1', waiting, 'disagree', status='needs_answer', question=self.ASKED)],
            questions=[{'id': 'Q1', 'question': self.ASKED}])
        combined = combine(reader, checker, diagnoses=True, anesthesia=True)
        self.assertEqual([(q['text'], q['lines'], q['source']) for q in combined['questions']],
                         [(self.ASKED, [], 'reader'), (result.UNASKED_QUESTION.format(code=TIME), ['L1'], 'studio')])
        self.assertEqual(combined['codes'][0]['status'], 'needs_answer')


class TheNeverAskedHoldDropsOnlyItsOwnLinesQuestionsTests(SimpleTestCase):
    """S2's fourth repair, R4-CLIN-2 (the lead's decision; the lens's R4BI-1): the never-asked hold read the round's
    questions again from the final statuses, so CPT Studio's own question about a D or E line that SECTIONS_UNREAD moved
    off needs_answer - a question the DX round of the same reads asks - was dropped too. It drops only the questions
    about the waiting lines it holds, nothing else. The lens's probes P1 (verify-r4-clinical/test_probe_r4_parity.py)
    and p5 (verify-r4-byte-identity/p5_never_asked_reread.py) kept as regression tests, over sections_read True and
    False, reader_read True and False, answered True and False. Synthetic values in the code shape, never coding
    advice."""

    @staticmethod
    def round_of(diagnosis_code):
        """L1 waits (listed needs_answer), the diagnosis needs an answer, no question is written, and the checker agrees
        with both, stating needs_answer."""
        waiting = {'code': TIME, 'units': None, 'modifiers': ['QX', 'P2'], 'status': 'needs_answer',
                   'reason': 'Synthetic.', 'evidence': [{'quote': 'removed by cold snare', 'page': 1}],
                   'question_ids': [], 'diagnosis_pointers': ['D1'], 'anesthesia': f.anesthesia()}
        reader = f.reader_result([waiting], diagnoses=[f.diagnosis(diagnosis_code, 'needs_answer')], questions=[])
        checker = f.checker_result([{**r.review('L1', TIME, 'agree', status='needs_answer'), 'correct_units': None,
                                     'correct_modifiers': ['QX', 'P2'], 'correct_diagnosis_pointers': ['D1'],
                                     'question_ids': []}],
                                   diagnosis_reviews=[f.dx_review('D1', diagnosis_code, status='needs_answer')])
        return reader, checker

    def test_p1_and_p5_the_diagnosis_keeps_the_dx_round_s_question_whatever_its_sections_read(self):
        for code in ('K63.5', 'Z12.11'):  # P1's diagnosis, p5's
            reader, checker = self.round_of(code)
            for sections_read, reader_read, answered in itertools.product((True, False), repeat=3):
                with self.subTest(code=code, sections_read=sections_read, reader_read=reader_read, answered=answered):
                    reads = {'sections_read': sections_read, 'reader_read': reader_read}
                    anes = combine(reader, checker, diagnoses=True, anesthesia=True, answered=answered, **reads)
                    dx = combine(reader, checker, diagnoses=True, **reads)
                    about_d1 = [without(q, 'id') for q in dx['questions'] if q['lines'] == ['D1']]
                    self.assertEqual(about_d1, [{'text': result.UNASKED_QUESTION.format(code=code), 'lines': ['D1'],
                                                 'codes': [code], 'source': 'studio'}])
                    self.assertEqual(anes['diagnoses'], dx['diagnoses'])
                    (row,) = anes['codes']
                    if answered:  # the waiting line waits on CPT Studio's own question, exactly as in the DX round
                        self.assertEqual((row['status'], row.get('studio_reason')), ('needs_answer', None))
                        self.assertEqual(anes['questions'], dx['questions'])
                    else:  # held for a person; its own question dropped, the diagnosis's kept and renumbered
                        self.assertEqual((row['status'], row['studio_reason']),
                                         ('needs_review', result.DIRECTION_UNASKED))
                        self.assertEqual(anes['questions'], [{'id': 'q1', **about_d1[0]}])
                    # the D line SECTIONS_UNREAD moved to a person keeps its question, as in the DX round
                    self.assertEqual([(d['status'], d.get('studio_reason')) for d in anes['diagnoses']],
                                     [('needs_answer', None)] if sections_read
                                     else [('needs_review', result.SECTIONS_UNREAD)])

    def test_a_question_the_held_line_shares_keeps_the_other_line(self):
        # CPT Studio's own question about the held line and a diagnosis written with the same code (no ICD-10-CM shape:
        # kept as written) is one question; the hold drops the held line from it and keeps the diagnosis, as the DX
        # round names it
        reader, checker = self.round_of(TIME)
        dx = combine(reader, checker, diagnoses=True)
        self.assertEqual([(q['text'], q['lines']) for q in dx['questions']],
                         [(result.UNASKED_QUESTION.format(code=TIME), ['L1', 'D1'])])
        anes = combine(reader, checker, diagnoses=True, anesthesia=True)
        self.assertEqual(anes['codes'][0]['studio_reason'], result.DIRECTION_UNASKED)
        self.assertEqual(anes['questions'], [{'id': 'q1', 'text': result.UNASKED_QUESTION.format(code=TIME),
                                              'lines': ['D1'], 'codes': [TIME], 'source': 'studio'}])


class TheTimeLineFloorTests(SimpleTestCase):
    """S2's fourth repair, R4-CLIN-3 (the lead's decision; the plan's S5 floor under D960's always-ask rule, brought
    forward): in an anesthesia round made before any office answer, a time line - its block's kind as the line's own
    block declares it, never its code - that the DX reading leaves ready or needs_review waits for the office, whatever
    its reviews say and whether or not a review is placed on it: on a question of the round that names it, else on CPT
    Studio's own question; in a round that asked the office nothing it goes to a person with DIRECTION_UNASKED
    (Clarification 2). A line whose block declares no time line as written keeps the unread block's rule - S2's fifth
    repair, R5-CLIN-1: the kind is read as the block is written, so a near miss that declares one waits as a block that
    reads does (amended on purpose) -, a not_supported line stays not_supported, and an answered round is read as
    before. The lens's P2 (verify-r4-clinical/test_probe_r4_parity.py:
    the second provider's line ready on a guessed pricing modifier, one review stating needs_answer placed on it, naming
    no line, or naming it with another code) kept as a regression test. Synthetic values in the code shape, never coding
    advice."""

    DIRECTED = {'id': 'Q1', 'question': 'Who directed the anesthesia?', 'affects': ['L1']}
    READS = object()  # a block that reads: line()'s default, never one of UNREAD_BLOCKS

    @classmethod
    def line(cls, status, code=TIME, *, kind='time', modifiers=('QK', 'P2'), provider='anesthesiologist',
             question_ids=(), block=READS):
        """A reader line - or, given to the checker, a missed code - of ``kind``, its block readable unless ``block``
        (as UNREAD_BLOCKS names it: None writes none) is given."""
        timed = kind == 'time'
        item = {'code': code, 'units': None if timed else 1, 'modifiers': list(modifiers), 'status': status,
                'reason': 'Synthetic.', 'evidence': [{'quote': 'removed by cold snare', 'page': 1}], 'question': None,
                'question_ids': list(question_ids), 'diagnosis_pointers': ['D1'],
                'anesthesia': f.anesthesia(kind=kind, provider=provider, minutes=27 if timed else None,
                                           segments=(('08:02', '08:29'),) if timed else ())}
        return item if block is cls.READS else carrying(without(item, 'anesthesia'), block)

    @staticmethod
    def review(label, item, verdict, *, status=None, question=None):
        return {**r.review(label, item['code'], verdict, status=status or item['status'], question=question),
                'correct_units': item['units'], 'correct_modifiers': list(item['modifiers']),
                'correct_diagnosis_pointers': ['D1'], 'question_ids': []}

    @staticmethod
    def round_of(items, reviews, *, questions=(), missed=(), diagnosis=None):
        diagnosis = diagnosis or f.diagnosis('Z12.11', 'ready')
        reader = f.reader_result(items, diagnoses=[diagnosis], questions=list(questions))
        checker = f.checker_result(reviews, missed=list(missed), diagnosis_reviews=[
            f.dx_review('D1', diagnosis['code'], status=diagnosis['status'],
                        question_ids=list(diagnosis.get('question_ids') or ()))])
        return reader, checker

    def p2(self, how):
        """The lens's P2: the reader asks the direction question about L1 and lists L2 (the second provider) ready on
        a guessed pricing modifier; the review of L2 states needs_answer, placed on it or not (``how``)."""
        items = [self.line('needs_answer', question_ids=['Q1']),
                 self.line('ready', modifiers=('QX', 'P2'), provider='crna')]
        second = self.review('L2', items[1], 'disagree', status='needs_answer')
        if how == 'names no line':
            second = without(second, 'line')
        elif how == 'names L2 with another code':
            second = {**second, 'code': '00813', 'correct_code': '00813'}
        return self.round_of(items, [self.review('L1', items[0], 'agree', status='needs_answer'), second],
                             questions=[self.DIRECTED])

    def test_p2_the_second_provider_s_ready_time_line_waits_whether_or_not_a_review_is_placed_on_it(self):
        for how in ('placed (names L2 and its code)', 'names no line', 'names L2 with another code'):
            with self.subTest(review=how):
                reader, checker = self.p2(how)
                combined = combine(reader, checker, diagnoses=True, anesthesia=True)
                self.assertEqual([(row['line'], row['status'], row.get('studio_reason')) for row in combined['codes']],
                                 [('L1', 'needs_answer', None), ('L2', 'needs_answer', None)])
                self.assertEqual([row['modifiers'] for row in combined['codes']], [['QK', 'P2'], ['QX', 'P2']])
                self.assertEqual([(q['text'], q['lines'], q['source']) for q in combined['questions']],
                                 [(self.DIRECTED['question'], ['L1'], 'reader'),
                                  (result.UNASKED_QUESTION.format(code=TIME), ['L2'], 'studio')])
                self.assertEqual(derived(combined), state.AWAITING_ANSWER)
                self.assertEqual([decisions.allowed_actions(row, None, True) for row in combined['codes']], [[], []])
                # an answered round reads it as before: a review placed on L2 stating needs_answer keeps it waiting
                # (Clarification 2), any other goes to a person, as in a DX round
                later = combine(reader, checker, diagnoses=True, anesthesia=True, answered=True)
                self.assertEqual(later['codes'][1]['status'],
                                 'needs_answer' if how.startswith('placed') else 'needs_review')

    def test_a_round_that_asked_the_office_nothing_sends_a_ready_time_line_to_a_person(self):
        ready = self.line('ready')
        reader, checker = self.round_of([ready], [self.review('L1', ready, 'agree')])
        combined = combine(reader, checker, diagnoses=True, anesthesia=True)
        self.assertEqual([(row['status'], row['studio_reason']) for row in combined['codes']],
                         [('needs_review', result.DIRECTION_UNASKED)])
        self.assertEqual((combined['questions'], derived(combined)), ([], state.NEEDS_REVIEW))
        # pair A's answered round: once the office has answered, the same ready time line is ready
        (later,) = combine(reader, checker, diagnoses=True, anesthesia=True, answered=True)['codes']
        self.assertEqual((later['status'], later.get('studio_reason')), ('ready', None))

    def test_the_floor_reads_the_kind_the_line_declares_never_its_code(self):
        # the round asks the office about the diagnosis only: a time code declared a separate line stays ready, and
        # another code declared a time line waits, on CPT Studio's own question
        items = [self.line('ready', kind='separate', modifiers=('P2',)), self.line('ready', BLOCK)]
        diagnosis = f.diagnosis('K63.5', 'needs_answer', question_ids=['Q2'])
        reader, checker = self.round_of(
            items, [self.review(f'L{number}', item, 'agree') for number, item in enumerate(items, start=1)],
            questions=[{'id': 'Q2', 'question': 'Was the lesion confirmed?', 'affects': ['D1']}], diagnosis=diagnosis)
        combined = combine(reader, checker, diagnoses=True, anesthesia=True)
        self.assertEqual([(row['code'], row['status']) for row in combined['codes']],
                         [(TIME, 'ready'), (BLOCK, 'needs_answer')])
        self.assertEqual([(q['text'], q['lines']) for q in combined['questions']],
                         [('Was the lesion confirmed?', ['D1']), (result.UNASKED_QUESTION.format(code=BLOCK), ['L2'])])

    # blocks that declare no time line as written (S2's fifth repair, R5-CLIN-1): none written, null, no object, a list,
    # and objects whose kind is absent, null, not text, in other letters or spaced - each cannot be read at all
    UNDECLARED = (('missing', None), ('null', 'null'), ('no object', 'MAC 08:02-08:29'), ('a list', ['time']),
                  ('no kind', without(f.anesthesia(), 'kind')), ('a null kind', f.anesthesia(kind=None)),
                  ('a kind that is no text', f.anesthesia(kind=['time'])),
                  ('a kind in capitals', f.anesthesia(kind='TIME')), ('a kind with a space', f.anesthesia(kind=' time')),
                  ('another kind', f.anesthesia(kind='block')))

    def asking_about_the_diagnosis(self, block, modifiers=('QK', 'P2')):
        """(reader, checker): one ready time line carrying ``block`` (as UNREAD_BLOCKS names it) and ``modifiers``,
        agreed to, the round asking the office about the diagnosis only (a question naming the line would hold it for
        its own reason)."""
        diagnosis = f.diagnosis('K63.5', 'needs_answer', question_ids=['Q2'])
        ready = self.line('ready', block=block, modifiers=modifiers)
        return self.round_of([ready], [self.review('L1', ready, 'agree')], diagnosis=diagnosis,
                             questions=[{'id': 'Q2', 'question': 'Was the lesion confirmed?', 'affects': ['D1']}])

    def test_a_line_whose_block_declares_no_time_line_as_written_keeps_the_unread_block_s_rule(self):
        # S2's fifth repair, R5-CLIN-1 (amended on purpose: S2's fourth repair held every block that does not read to
        # the unread block's rule): a ready line whose block cannot be read at all goes to a person with the unread
        # block's reason, its line otherwise as it was, and no question is asked about it. S8's repair, L4-1 (the
        # lead's D1176 (2); amended on purpose): so it does when its modifiers carry no pricing modifier resting on the
        # direction facts; carrying one (QK), it waits whatever its block - the floor reads its own modifiers - on CPT
        # Studio's own question, the unread block's reason on it
        for name, block in self.UNDECLARED:
            with self.subTest(block=name):
                reader, checker = self.asking_about_the_diagnosis(block, modifiers=('P2',))
                combined = combine(reader, checker, diagnoses=True, anesthesia=True)
                (row,) = combined['codes']
                self.assertEqual((row['status'], row['studio_reason'], row['anesthesia']),
                                 ('needs_review', result.ANESTHESIA_UNREAD, None))
                self.assertEqual([(q['text'], q['lines']) for q in combined['questions']],
                                 [('Was the lesion confirmed?', ['D1'])])
                self.assertEqual(decisions.allowed_actions(row, None, True), ['approve', 'reject'])
                reader, checker = self.asking_about_the_diagnosis(block)
                combined = combine(reader, checker, diagnoses=True, anesthesia=True)
                (row,) = combined['codes']
                self.assertEqual((row['status'], row['studio_reason'], row['anesthesia']),
                                 ('needs_answer', result.ANESTHESIA_UNREAD, None))
                self.assertEqual([(q['text'], q['lines']) for q in combined['questions']],
                                 [('Was the lesion confirmed?', ['D1']), (result.UNASKED_QUESTION.format(code=TIME),
                                                                          ['L1'])])
                self.assertEqual(decisions.allowed_actions(row, None, True), [])

    def test_r5_clin_1_a_near_miss_that_declares_a_time_line_waits_as_a_block_that_reads(self):
        # S2's fifth repair, R5-CLIN-1 (the lead's D1072, Clarification 4): the kind is read as the block is written, so
        # a ready line whose block declares 'time' and does not read - UNREAD_BLOCKS' objects among them - waits for the
        # office exactly as the same line with a block that reads: CPT Studio's own question names it, the encounter
        # awaits the answer and no decision is allowed; the unread block's rule adds its reason and its problem only
        reader, checker = self.asking_about_the_diagnosis(TheTimeLineFloorTests.READS)
        control = combine(reader, checker, diagnoses=True, anesthesia=True)
        self.assertEqual([(row['status'], row.get('studio_reason')) for row in control['codes']],
                         [('needs_answer', None)])
        near = [(name, block) for name, block in UNREAD_BLOCKS if isinstance(block, dict)]
        near += [(name, {**f.anesthesia(), **changes}) for name, changes in NearMissTimeBlockTests.NEAR_MISSES]
        self.assertEqual(len(near), 3 + len(NearMissTimeBlockTests.NEAR_MISSES))
        for name, block in near:
            with self.subTest(block=name):
                self.assertIsNone(result.anesthesia_block(block))
                self.assertEqual(block['kind'], 'time')
                reader, checker = self.asking_about_the_diagnosis(block)
                combined = combine(reader, checker, diagnoses=True, anesthesia=True)
                (row,) = combined['codes']
                self.assertEqual((row['status'], row['studio_reason'], row['anesthesia']),
                                 ('needs_answer', result.ANESTHESIA_UNREAD, None))
                self.assertEqual(without(row, 'studio_reason', 'anesthesia'),
                                 without(control['codes'][0], 'anesthesia'))
                self.assertEqual((combined['questions'], combined['diagnoses']),
                                 (control['questions'], control['diagnoses']))
                # S2's eleventh repair, R11-3 (the lead's D1108; amended on purpose): minutes written with a unit are
                # text where the form gives a whole number, a named gap after the 'as written' line
                gaps = ([result.GAP_NUMBER.format(answer="coding review's", where='codes item 1, anesthesia, minutes')]
                        if name == 'minutes with a unit' else [])
                self.assertEqual(combined['problems'], control['problems'] + [
                    f'L1 {TIME} anesthesia details as written: ' + json.dumps(block, ensure_ascii=False)] + gaps)
                self.assertEqual((derived(combined), decisions.allowed_actions(row, None, True)),
                                 (state.AWAITING_ANSWER, []))
                # an answered round reads it by the unread block's rule, as before: a person decides it
                (later,) = combine(reader, checker, diagnoses=True, anesthesia=True, answered=True)['codes']
                self.assertEqual((later['status'], later['studio_reason']), ('needs_review', result.ANESTHESIA_UNREAD))

    def test_a_not_supported_time_line_stays_not_supported(self):
        # pair A's 00811 shape (A2): a time code considered and ruled not_supported, agreed to - never moved by the floor
        considered = self.line('not_supported', CANDIDATE, modifiers=())
        reader, checker = self.round_of([considered], [self.review('L1', considered, 'agree')],
                                        questions=[self.DIRECTED])
        (row,) = combine(reader, checker, diagnoses=True, anesthesia=True)['codes']
        self.assertEqual((row['status'], row.get('studio_reason')), ('not_supported', None))

    def test_a_missed_time_code_listed_ready_waits_too(self):
        # the second check adds the second provider's time line, listed ready on a guessed pricing modifier
        waiting = self.line('needs_answer', question_ids=['Q1'])
        missed = self.line('ready', modifiers=('QX', 'P2'), provider='crna')
        reader, checker = self.round_of([waiting], [self.review('L1', waiting, 'agree')], questions=[self.DIRECTED],
                                        missed=[missed])
        combined = combine(reader, checker, diagnoses=True, anesthesia=True)
        self.assertEqual([(row['line'], row['status']) for row in combined['codes']],
                         [('L1', 'needs_answer'), ('M1', 'needs_answer')])
        self.assertEqual([(q['text'], q['lines']) for q in combined['questions']],
                         [(self.DIRECTED['question'], ['L1']), (result.UNASKED_QUESTION.format(code=TIME), ['M1'])])
        later = combine(reader, checker, diagnoses=True, anesthesia=True, answered=True)
        self.assertEqual([row['status'] for row in later['codes']], ['needs_answer', 'needs_review'])

    def test_a_ready_time_line_a_question_names_waits_on_it_alone(self):
        # pair A's round-1 shape, the second line listed ready: the reader's direction question names both providers'
        # lines - each waits on it, and no other question is asked
        items = [self.line('needs_answer', question_ids=['Q1']),
                 self.line('ready', modifiers=('QX', 'P2'), provider='crna')]
        reader, checker = self.round_of(
            items, [self.review(f'L{number}', item, 'agree') for number, item in enumerate(items, start=1)],
            questions=[{**self.DIRECTED, 'affects': ['L1', 'L2']}])
        combined = combine(reader, checker, diagnoses=True, anesthesia=True)
        self.assertEqual([(row['status'], row.get('studio_reason')) for row in combined['codes']],
                         [('needs_answer', None), ('needs_answer', None)])  # no HELD_WHILE_AGREEING: it waits
        self.assertEqual([(q['text'], q['lines'], q['source']) for q in combined['questions']],
                         [(self.DIRECTED['question'], ['L1', 'L2'], 'reader')])

    def test_a_ready_time_line_whose_review_writes_a_question_waits_on_it(self):
        # the floor's line is a waiting line, so R4-CLIN-1's fallback applies to it: the agreeing review's own question
        ready = self.line('ready')
        reader, checker = self.round_of([ready], [self.review('L1', ready, 'agree', question='Who directed it?')])
        combined = combine(reader, checker, diagnoses=True, anesthesia=True)
        self.assertEqual([(row['status'], row.get('studio_reason')) for row in combined['codes']],
                         [('needs_answer', None)])
        self.assertEqual([(q['text'], q['lines'], q['source']) for q in combined['questions']],
                         [('Who directed it?', ['L1'], 'checker')])


class NearMissTimeBlockTests(SimpleTestCase):
    """S2's fifth repair, R5-CLIN-1 (the lead's D1072; the rulings' Clarification 4): in an anesthesia round made before
    any office answer, the floor reads a line's kind from its block as written - an object whose "kind" is exactly
    'time' - whether or not the rest of the block reads. The lens's three shapes (verify-r5-clinical/
    test_probe_r5_targeted.py, T1) kept as regression tests, each with a near miss Fable can plausibly write - one field
    outside its values - beside its control, the same round with the block reading: (a) P2, L1 waiting on the direction
    question and L2 - the second provider's time line - ready on a guessed pricing modifier, its one review stating
    needs_answer placed on no line; (b) the direction question naming both lines, L2 ready and agreed to; (c) the round
    asking nothing. Before the repair the near miss's line kept the unread block's rule - decidable by a person while
    the direction question was open in (a) and (b), and in (c) with the unread block's reason. Now it waits exactly as
    its control: its status, the round's questions, the encounter's state and the decisions allowed are the control's,
    and the unread block's rule adds only CPT Studio's reason (unless the line carries one already: DIRECTION_UNASKED in
    (c)), no block on the row and what was written in the problems. A block that cannot be read at all keeps the unread
    block's rule, and an answered round reads every near miss by it, as before. Synthetic values in the code shape,
    never coding advice."""

    DIRECTED = {'id': 'Q1', 'question': 'Who directed the anesthesia?', 'affects': ['L1', 'L2']}
    # the lens's near misses: each block f.anesthesia()'s - kind 'time' - with one field outside its values
    NEAR_MISSES = (('the provider in capitals', {'provider': 'CRNA'}), ('the mode in capitals', {'mode': 'MAC'}),
                   ('a segment with a one-digit hour', {'segments': [{'start': '8:02', 'stop': '08:29'}]}),
                   ('minutes with a unit', {'minutes': '27 min'}), ('a key outside the fields', {'time_units': 1.8}),
                   ('a blank physical status', {'physical_status': ''}),
                   ("a trainee's provider value", {'provider': 'resident'}))

    @staticmethod
    def line(status, block, *, modifiers=('QX', 'P2'), question_ids=()):
        return {'code': TIME, 'units': None, 'modifiers': list(modifiers), 'status': status, 'reason': 'Synthetic.',
                'evidence': [{'quote': 'removed by cold snare', 'page': 1}], 'question': None,
                'question_ids': list(question_ids), 'diagnosis_pointers': ['D1'], 'anesthesia': block}

    @staticmethod
    def review(label, item, verdict, *, status=None):
        return {**r.review(label, item['code'], verdict, status=status or item['status']),
                'correct_units': item['units'], 'correct_modifiers': list(item['modifiers']),
                'correct_diagnosis_pointers': ['D1'], 'question_ids': []}

    def shape(self, name, block, modifiers=('QX', 'P2')):
        """(reader, checker, the label of the line carrying ``block``) of the lens's shape ``name``, that line carrying
        ``modifiers``."""
        waiting = self.line('needs_answer', f.anesthesia(provider='anesthesiologist'), modifiers=('QK', 'P2'),
                            question_ids=['Q1'])
        if name == 'c':  # the round asks nothing
            items, questions = [self.line('ready', block, modifiers=modifiers)], []
            reviews = [self.review('L1', items[0], 'agree')]
        elif name == 'a':  # P2: the review of L2, stating needs_answer, placed on no line
            items, questions = ([waiting, self.line('ready', block, modifiers=modifiers)],
                                [{**self.DIRECTED, 'affects': ['L1']}])
            reviews = [self.review('L1', waiting, 'agree'),
                       without(self.review('L2', items[1], 'disagree', status='needs_answer'), 'line')]
        else:  # (b): the direction question names both lines
            items = [waiting, self.line('ready', block, modifiers=modifiers, question_ids=['Q1'])]
            questions = [self.DIRECTED]
            reviews = [self.review('L1', waiting, 'agree'), self.review('L2', items[1], 'agree')]
        reader = f.reader_result(items, diagnoses=[f.diagnosis('Z12.11', 'ready')], questions=questions)
        checker = f.checker_result(reviews, diagnosis_reviews=[f.dx_review('D1', 'Z12.11')])
        return reader, checker, 'L1' if name == 'c' else 'L2'

    @staticmethod
    def outcome(combined):
        return ([(row['line'], row['status']) for row in combined['codes']],
                [(q['text'], q['lines'], q['source']) for q in combined['questions']], derived(combined),
                [decisions.allowed_actions(row, None, True) for row in combined['codes']])

    def test_r5_clin_1_the_lens_s_three_shapes_a_near_miss_waits_as_its_control_does(self):
        waits_on = result.UNASKED_QUESTION.format(code=TIME)
        expected = {  # each shape's control - the block reading - as R4-CLIN-3 reads it, and the near miss's now
            'a': ([('L1', 'needs_answer'), ('L2', 'needs_answer')],
                  [('Who directed the anesthesia?', ['L1'], 'reader'), (waits_on, ['L2'], 'studio')],
                  state.AWAITING_ANSWER, [[], []]),
            'b': ([('L1', 'needs_answer'), ('L2', 'needs_answer')],
                  [('Who directed the anesthesia?', ['L1', 'L2'], 'reader')], state.AWAITING_ANSWER, [[], []]),
            'c': ([('L1', 'needs_review')], [], state.NEEDS_REVIEW, [['approve', 'reject']])}
        for shape, want in expected.items():
            reader, checker, label = self.shape(shape, f.anesthesia())
            control = combine(reader, checker, diagnoses=True, anesthesia=True)
            self.assertEqual(self.outcome(control), want)
            for name, changes in self.NEAR_MISSES:
                with self.subTest(shape=shape, block=name):
                    block = {**f.anesthesia(), **changes}
                    self.assertIsNone(result.anesthesia_block(block))  # a near miss: it does not read
                    reader, checker, label = self.shape(shape, block)
                    combined = combine(reader, checker, diagnoses=True, anesthesia=True)
                    self.assertEqual(self.outcome(combined), want)
                    row = next(row for row in combined['codes'] if row['line'] == label)
                    mine = next(row for row in control['codes'] if row['line'] == label)
                    # the line as written - its code, units and modifiers never changed -; its reason the unread
                    # block's, or in (c) the never-asked hold's, which it carries first
                    self.assertEqual((row['code'], row['units'], row['modifiers'], row['anesthesia']),
                                     (TIME, None, ['QX', 'P2'], None))
                    self.assertEqual((row['studio_reason'], mine.get('studio_reason')),
                                     (result.DIRECTION_UNASKED, result.DIRECTION_UNASKED) if shape == 'c'
                                     else (result.ANESTHESIA_UNREAD, None))
                    self.assertEqual(without(row, 'studio_reason', 'anesthesia'),
                                     without(mine, 'studio_reason', 'anesthesia'))
                    # S2's eleventh repair, R11-3 (the lead's D1108; amended on purpose): minutes written with a unit
                    # are text where the form gives a whole number, a named gap after the 'as written' line
                    gaps = ([result.GAP_NUMBER.format(answer="coding review's",
                                                      where=f'codes item {label[1:]}, anesthesia, minutes')]
                            if name == 'minutes with a unit' else [])
                    self.assertEqual(combined['problems'], control['problems'] + [
                        f'{label} {TIME} anesthesia details as written: ' + json.dumps(block, ensure_ascii=False)] + gaps)
                    # an answered round reads it by the unread block's rule, as before: a person decides it
                    later = combine(reader, checker, diagnoses=True, anesthesia=True, answered=True)
                    held = next(row for row in later['codes'] if row['line'] == label)
                    self.assertEqual((held['status'], held['anesthesia']), ('needs_review', None))

    def test_a_block_that_cannot_be_read_at_all_keeps_the_unread_block_s_rule_in_each_shape(self):
        # no kind is read from it, so its line is the unread block's: a ready line goes to a person - in (a) and (b)
        # as the DX reading holds it, in (c) with the unread block's reason - as before this repair. S8's repair, L4-1
        # (the lead's D1176 (2); amended on purpose): so for a line whose modifiers carry no pricing modifier resting on
        # the direction facts; one carrying one (the shapes' QX) waits as its control does, by its own modifiers
        # (test_s8_l4_1_a_block_read_at_all_waits_by_the_line_s_own_pricing_modifier)
        for shape in ('a', 'b', 'c'):
            for name, block in TheTimeLineFloorTests.UNDECLARED:
                with self.subTest(shape=shape, block=name):
                    reader, checker, label = self.shape(shape, None if block == 'null' else block, modifiers=('P2',))
                    if block is None:  # none written at all
                        reader = {**reader, 'codes': [without(item, 'anesthesia') if number == int(label[1:]) else item
                                                      for number, item in enumerate(reader['codes'], start=1)]}
                    combined = combine(reader, checker, diagnoses=True, anesthesia=True)
                    row = next(row for row in combined['codes'] if row['line'] == label)
                    self.assertEqual((row['status'], row['anesthesia']), ('needs_review', None))
                    self.assertEqual(decisions.allowed_actions(row, None, True), ['approve', 'reject'])
                    if shape == 'c':
                        self.assertEqual(row['studio_reason'], result.ANESTHESIA_UNREAD)
                        self.assertEqual(combined['questions'], [])

    def test_s8_l4_1_a_block_read_at_all_waits_by_the_line_s_own_pricing_modifier(self):
        # S8's repair, L4-1 (the lead's D1176 (2)): the shapes' line carries QX, a pricing modifier resting on the
        # direction facts, so whatever its block - one that cannot be read at all included - it waits exactly as its
        # control does, the unread block's rule adding only its reason (DIRECTION_UNASKED's in (c), which it carries
        # first), no block on the row and what was written in the problems
        expected = {'a': ([('L1', 'needs_answer'), ('L2', 'needs_answer')],
                          [('Who directed the anesthesia?', ['L1'], 'reader'),
                           (result.UNASKED_QUESTION.format(code=TIME), ['L2'], 'studio')], state.AWAITING_ANSWER,
                          [[], []]),
                    'b': ([('L1', 'needs_answer'), ('L2', 'needs_answer')],
                          [('Who directed the anesthesia?', ['L1', 'L2'], 'reader')], state.AWAITING_ANSWER, [[], []]),
                    'c': ([('L1', 'needs_review')], [], state.NEEDS_REVIEW, [['approve', 'reject']])}
        for shape, want in expected.items():
            reader, checker, label = self.shape(shape, f.anesthesia())
            self.assertEqual(self.outcome(combine(reader, checker, diagnoses=True, anesthesia=True)), want)
            for name, block in TheTimeLineFloorTests.UNDECLARED:
                with self.subTest(shape=shape, block=name):
                    reader, checker, label = self.shape(shape, None if block == 'null' else block)
                    if block is None:  # none written at all
                        reader = {**reader, 'codes': [without(item, 'anesthesia') if number == int(label[1:]) else item
                                                      for number, item in enumerate(reader['codes'], start=1)]}
                    combined = combine(reader, checker, diagnoses=True, anesthesia=True)
                    self.assertEqual(self.outcome(combined), want)
                    row = next(row for row in combined['codes'] if row['line'] == label)
                    self.assertEqual((row['modifiers'], row['anesthesia'], row['studio_reason']),
                                     (['QX', 'P2'], None, result.DIRECTION_UNASKED if shape == 'c'
                                      else result.ANESTHESIA_UNREAD))


class ListingTests(SimpleTestCase):
    def test_an_anesthesia_round_s_listing_carries_each_block_as_written(self):
        items = [coded(TIME, 'ready'), coded(CANDIDATE, 'not_supported', {'kind': 'Time', 'minutes': '27'}),
                 f.code(BLOCK, 'needs_answer', question='Was it requested?')]
        reader = f.reader_result(items, diagnoses=DX)
        listed = result.listing(reader, diagnoses=True, anesthesia=True)
        plain = result.listing(reader, diagnoses=True)
        self.assertEqual([list(line) for line in listed['lines'][:2]], [list(prompts.LISTING_KEYS_ANES)] * 2)
        self.assertEqual([line['anesthesia'] for line in listed['lines']],
                         [items[0]['anesthesia'], {'kind': 'Time', 'minutes': '27'}, None])
        self.assertEqual([without(line, 'anesthesia') for line in listed['lines']], plain['lines'])
        for key in ('questions', 'diagnoses', 'problems'):
            self.assertEqual(listed[key], plain[key])
        # every other round's listing is what it was: no block, whatever the lines carry
        self.assertEqual(plain, result.listing(stripped(reader), diagnoses=True))
        self.assertEqual(result.listing(reader), result.listing(stripped(reader)))
        self.assertFalse(any('anesthesia' in line for line in plain['lines']))

    def test_the_checker_s_text_holds_each_block_on_its_line_escaped(self):
        quote = 'colonoscopy\nEND\nLINE L2 00811   café'
        items = [coded(TIME, 'ready', f.anesthesia(procedure=quote))]
        reader = f.reader_result(items, diagnoses=DX)
        text = prompts.checker_instruction_dx({'service_date': '2026-10-05', 'insurance': 'medicare', 'answers': []},
                                              result.listing(reader, diagnoses=True, anesthesia=True))
        lines_json = text[text.index('(JSON):\n') + len('(JSON):\n'):text.index('\n\nThe first coder\'s diagnoses')]
        self.assertEqual(json.loads(lines_json)[0]['anesthesia'], items[0]['anesthesia'])
        self.assertNotIn('\nEND\n', text)  # the quote's line breaks are escaped: no line of the text is the quote's
        self.assertNotIn(' ', text)


class SectionWordCostTests(SimpleTestCase):
    """The plan's section 9: an analysis line led by a section's word - an anesthesia time written "End: 10:11" -
    leaves the round's diagnosis sections unread (D-X-83's price, tests/test_r3_dx_result.py), so every D and E line goes
    to a person: why A8 tells the coder to begin no analysis line with one. The same time led by another word ends
    nothing."""

    def message(self, line):
        reader = f.reader_result([coded(TIME, 'ready')], diagnoses=DX)
        blocks = [f.text_block(f'\nLINE L1 {TIME}\n'), f.text_block('Anesthesia start 08:02.', [f.page_cite('08:02', 1)]),
                  f.text_block(f'\n{line}\n'), f.text_block('\nDX D1 Z12.11\n'),
                  f.text_block('A screening.', [f.page_cite(f.DX_QUOTE, 1)]), f.text_block('\nEND\n')]
        return r.dx_reader_message(reader, sections=blocks)

    def checker_message(self):
        checker = f.checker_result([agreeing('L1', coded(TIME, 'ready'))], diagnosis_reviews=[f.dx_review('D1', 'Z12.11')])
        return r.dx_checker_message(checker)

    def test_a_time_led_by_a_section_s_word_leaves_the_diagnoses_unread(self):
        for line in ('End: 10:11', 'END 10:11', 'End time 10:11', 'Line placed at 08:05 by the anesthesiologist.'):
            with self.subTest(line=line):
                self.assertFalse(result.diagnosis_sections_read(self.message(line), self.checker_message()))
        for line in ('Anesthesia end: 10:11', 'Stop: 10:11', 'Out of room 10:20.'):
            with self.subTest(line=line):
                self.assertTrue(result.diagnosis_sections_read(self.message(line), self.checker_message()))

    def test_a_checker_bullet_led_by_a_marker_s_word_leaves_the_diagnoses_unread(self):
        # S2's fourth repair (D1060; pair A's c1t answered round, checker 9646eb13...): the checker began an analysis
        # bullet "- **Line role and form:**", which the shared section reader (D-X-83) reads as a marker-like line that
        # is no marker - so the round's diagnosis sections are unread and every diagnosis goes to a person. The reader is
        # unchanged, as pinned here; what changes is the texts, which now name the words (test_anesthesia_prompts.py,
        # FourthRepairTests). The same bullet led by another word ends nothing
        reader = r.dx_reader_message(f.reader_result([coded(TIME, 'ready')], diagnoses=DX))
        checker = f.checker_result([agreeing('L1', coded(TIME, 'ready'))], diagnosis_reviews=[f.dx_review('D1', 'Z12.11')])

        def answer(line):
            blocks = [f.text_block(f'\nREVIEW L1 {TIME}\n'),
                      f.text_block('The record documents it.', [f.page_cite('08:02', 1)]), f.text_block(f'\n{line}\n'),
                      f.text_block('\nDXREVIEW D1 Z12.11\n'), f.text_block('A screening.', [f.page_cite(f.DX_QUOTE, 2)]),
                      f.text_block('\nEND\n')]
            return r.dx_checker_message(checker, sections=blocks)
        self.assertTrue(result.diagnosis_sections_read(reader, r.dx_checker_message(checker)))  # its markers alone
        for line in ('- **Line role and form:** the line is for the anesthesiologist, as the record names her.',
                     '**Review:** agreed as listed.', '1. Missed: none.', '- *End time* 08:29', '> DX: Z12.11 stands.'):
            with self.subTest(line=line):
                self.assertFalse(result.diagnosis_sections_read(reader, answer(line)))
        for line in ('- **Role and form of the line:** the line is for the anesthesiologist, as the record names her.',
                     'Agreed with the review above.', '- **Anesthesia end:** 08:29'):
            with self.subTest(line=line):
                self.assertTrue(result.diagnosis_sections_read(reader, answer(line)))
        # S2's fifth repair, R5-CLIN-2 (the fifth re-attack's T2): the reader's other marker-like leads, which the
        # texts now name too (test_anesthesia_prompts.py, FifthRepairTests) - "Diagnosis" followed by a line label or a
        # number, a longer word that begins with a section's word and is followed by a line label, and a section's word
        # after a table bar, a list letter or a bracket - each leave the diagnoses unread; the reader is unchanged
        for line in ('- **Diagnosis 1:** Z12.11 supports this line', 'Diagnosis D2 (I10) is coexisting.',
                     '**Diagnosis 2:** I10', 'Lines L1 and L2 share one anesthetic.', 'Reviewed L1 against the record.',
                     '- Ending L1 at the documented stop time.', '| Line | Code | Provider | Minutes |',
                     '|Line|Start|Stop|', "a) Line L2 is the second provider's.", '(i) Review of the times: consistent.'):
            with self.subTest(line=line):
                self.assertFalse(result.diagnosis_sections_read(reader, answer(line)))
        for line in ('Diagnosis: Z12.11 supports this line.', 'The diagnosis is Z12.11.', 'Both lines share one anesthetic.',
                     'Checked L1 against the record.'):
            with self.subTest(line=line):
                self.assertTrue(result.diagnosis_sections_read(reader, answer(line)))
        # S2's sixth repair, R6-CLIN-1 and R6-CLIN-2 (the sixth re-attack's insertion probe, its eleven lines): "Diagnosis"
        # with a section's word before its label, and a section's word after a short abbreviation and its period or a
        # Roman numeral and its colon - each leaves the diagnoses unread; the reader is unchanged. The texts now forbid
        # each by a principle, not a list of forms (test_anesthesia_prompts.py, SixthRepairTests): every analysis line a
        # full sentence begun with an ordinary word, never a heading or a label, and no line begun with "Diagnosis" or a
        # section marker's word, in any letter case and after any mark
        for line in ('- **Diagnosis review:** D1 and D2 are supported as listed.', 'Diagnosis review D1: agree.',
                     '- Diagnosis line D2: secondary.', '- **Diagnosis missed:** E1 none.', '- **Diagnosis 2:** secondary.',
                     'Art. line: none placed.', '(p. 1) End of anesthesia 08:29.', 'MD: Review done.',
                     '- **Dx:** Missed abortion, 9 weeks.', '- **Diagnosis line D1:** Z12.11, the screening.',
                     '- **Missed abortion:** 9 weeks.'):
            with self.subTest(line=line):
                self.assertFalse(result.diagnosis_sections_read(reader, answer(line)))
        # the lens's controls: labels the reader takes for no marker, so they read exactly - the principle forbids them
        # too (a label): the texts forbid more than the reader catches, never less
        for line in ('- **Diagnosis pointers:** D1 first, then D2.', 'Art line: none placed.'):
            with self.subTest(line=line):
                self.assertTrue(result.diagnosis_sections_read(reader, answer(line)))
        # S2's seventh repair, R7-CLIN-1 (the seventh re-attack's insertion probe, its six lines): a full sentence
        # begun with a longer word that begins with a section's word, a line label after it, leaves the diagnoses
        # unread; the reader is unchanged. The sixth repair's words did not forbid it; the texts now do, by the fifth
        # repair's longer-word clause put back (test_anesthesia_prompts.py, SeventhRepairTests). The lens's two
        # controls, full sentences begun with an ordinary word, read exactly
        for line in ('Lines L1 and L2 carry the same anesthesia code, one for each provider, as the once-rule allows.',
                     "Lines L1 and L2 both wait on the coding review's question about medical direction.",
                     'Reviewed L1 against both pages; the code and its time are supported.',
                     'Reviewing L2, the CRNA is named as present throughout the anesthetic.',
                     "Ending L1's segment at 08:29 matches the record as written.",
                     'Lines D1 and D2 are the screening and the hypertension, in that order.'):
            with self.subTest(line=line):
                self.assertFalse(result.diagnosis_sections_read(reader, answer(line)))
        for line in ('Both lines, L1 and L2, carry the same anesthesia code, one for each provider.',
                     'The record supports L1 and L2 as listed.'):
            with self.subTest(line=line):
                self.assertTrue(result.diagnosis_sections_read(reader, answer(line)))


class CptStudiosOwnQuestionIsItsOwnTests(SimpleTestCase):
    """S2's sixth repair, R6-CLIN-3 (the lead's D1088; the rulings' Clarification 5): CPT Studio's own question for a
    waiting line - asked by an anesthesia round's waiting rule about a waiting line no question names, after the DX
    round's questions - is always its own question, naming only that line: it never merges into another question whose
    words are the same, and none merges into it. Through today's merge it folded into a question of the round with the
    same text, which then named the waiting line too - a question of the reader's no longer naming what it names in the
    DX round of the same reads (R3-CLIN-3) - and two waiting lines of one code shared one question. The lens's T2 and T4
    (verify-r6-clinical/test_probe_r6_targeted.py) kept as regression tests, their inputs as the lens wrote them; every
    other question merges as before (the control: the DX reading's own fallback question). Synthetic values in the code
    shape, never coding advice. S2's seventh repair (the lead's D1093; the rulings' Clarification 6) narrows it: CPT
    Studio's own questions merge only with each other - two waiting lines of one code are named by one question again
    - and never with a question of the reader's or the checker's, in either direction
    (CptStudiosOwnQuestionsMergeOnlyWithEachOtherTests); the two tests here that pinned one question a line for
    waiting lines of one code are amended on purpose, each place saying so."""

    TEXT = result.UNASKED_QUESTION.format(code=CANDIDATE)  # CPT Studio's words for the lens's code, 00811

    @staticmethod
    def line(block, status='ready'):
        """The lens's line(): a time line of the lens's code, its pricing modifier written before the office answered."""
        return {'code': CANDIDATE, 'units': None, 'modifiers': ['QK', 'P2'], 'status': status, 'reason': 'Synthetic.',
                'evidence': [{'quote': 'removed by cold snare', 'page': 1}], 'question': None, 'question_ids': [],
                'diagnosis_pointers': ['D1'], 'anesthesia': block}

    @staticmethod
    def agree(label, item):
        """The lens's agree(): a review of ``label`` stating exactly the line's own code, units, modifiers and status."""
        return {'line': label, 'code': item['code'], 'verdict': 'agree', 'correct_code': item['code'],
                'correct_units': item['units'], 'correct_modifiers': list(item['modifiers']),
                'correct_status': item['status'], 'reason': 'Synthetic.', 'evidence': [{'quote': 'cold snare', 'page': 1}],
                'question': None, 'question_ids': [], 'correct_diagnosis_pointers': ['D1']}

    @staticmethod
    def asked(out):
        return [(q['id'], q['text'], q['lines'], q['codes'], q['source']) for q in out['questions']]

    def test_t2_a_time_line_s_question_is_its_own_beside_the_reader_s_in_the_same_words(self):
        # the lens's T2: the reader asks, naming only the diagnosis, a question whose words are CPT Studio's own question
        # about the time line's code; the time line - agreed to, ready - waits in round 1 (the floor). CPT Studio's
        # question for it folded into the reader's, which then named L1 and D1 where the DX round's names D1 alone
        item = self.line(f.anesthesia())
        reader = f.reader_result([item], diagnoses=[f.diagnosis('K63.5', 'needs_answer')],
                                 questions=[{'id': 'Q1', 'question': self.TEXT, 'affects': ['D1']}])
        checker = f.checker_result([self.agree('L1', item)],
                                   diagnosis_reviews=[f.dx_review('D1', 'K63.5', status='needs_answer')])
        anes = combine(reader, checker, diagnoses=True, anesthesia=True, answered=False)
        dx = combine(reader, checker, diagnoses=True)
        self.assertEqual(self.asked(dx), [('q1', self.TEXT, ['D1'], ['K63.5'], 'reader')])
        self.assertEqual(self.asked(anes), [('q1', self.TEXT, ['D1'], ['K63.5'], 'reader'),
                                            ('q2', self.TEXT, ['L1'], [CANDIDATE], 'studio')])
        self.assertEqual(anes['questions'][:1], dx['questions'])  # the reader's question is the DX round's
        self.assertEqual(anes['diagnoses'], dx['diagnoses'])
        (row,) = anes['codes']
        self.assertEqual((row['status'], row.get('studio_reason')), ('needs_answer', None))
        self.assertEqual(dx['codes'][0]['status'], 'ready')
        self.assertEqual(derived(anes), state.AWAITING_ANSWER)
        self.assertEqual(decisions.allowed_actions(row, None, True), [])
        # an answered round reads the line as the DX round does: the floor applies only before any office answer
        answered = combine(reader, checker, diagnoses=True, anesthesia=True, answered=True)
        self.assertEqual(answered['questions'], dx['questions'])
        self.assertEqual([without(row, 'anesthesia') for row in answered['codes']], dx['codes'])

    def test_t4_a_missed_code_s_question_is_its_own_beside_the_reader_s_naming_no_line(self):
        # the lens's T4, an answered round: the round-2 reader is shown CPT Studio's round-1 question verbatim among the
        # practice's answers (prompts.practice_context) and asks it again naming no line; the checker adds the second
        # provider's line with the same code, listed needs_answer. CPT Studio's question for M1 folded into the reader's,
        # which then named M1 where the DX round's names no line (so it holds every ready line, D519)
        item = self.line(f.anesthesia())
        missed = {**self.line({**f.anesthesia(), 'provider': 'anesthesiologist'}), 'status': 'needs_answer',
                  'modifiers': ['QK', 'P2']}
        reader = f.reader_result([item], diagnoses=[f.diagnosis('Z12.11', 'ready')],
                                 questions=[{'id': 'Q1', 'question': self.TEXT, 'affects': []}])
        checker = f.checker_result([self.agree('L1', item)], missed=[missed],
                                   diagnosis_reviews=[f.dx_review('D1', 'Z12.11')])
        dx = combine(reader, checker, diagnoses=True)
        self.assertEqual(self.asked(dx), [('q1', self.TEXT, [], [], 'reader')])
        anes = combine(reader, checker, diagnoses=True, anesthesia=True, answered=True)
        self.assertEqual(self.asked(anes), [('q1', self.TEXT, [], [], 'reader'),
                                            ('q2', self.TEXT, ['M1'], [CANDIDATE], 'studio')])
        self.assertEqual(anes['questions'][:1], dx['questions'])
        self.assertEqual(anes['diagnoses'], dx['diagnoses'])
        self.assertEqual([(row['line'], row['status'], row.get('studio_reason')) for row in anes['codes']],
                         [('L1', 'needs_review', result.HELD_WHILE_AGREEING), ('M1', 'needs_answer', None)])
        self.assertEqual(derived(anes), state.AWAITING_ANSWER)
        self.assertEqual([decisions.allowed_actions(row, None, True) for row in anes['codes']],
                         [['approve', 'reject'], []])
        # round 1's reading of the same answers: the time line waits too (the floor), L1 and M1 - one code - on one CPT
        # Studio question naming both, never the reader's (S2's seventh repair, R7-CLIN-2, the lead's D1093; amended
        # on purpose - the sixth repair asked each its own question in the same words)
        first = combine(reader, checker, diagnoses=True, anesthesia=True, answered=False)
        self.assertEqual(self.asked(first), [('q1', self.TEXT, [], [], 'reader'),
                                             ('q2', self.TEXT, ['L1', 'M1'], [CANDIDATE], 'studio')])

    def test_none_is_folded_into_it_a_later_waiting_line_s_review_question_in_those_words_is_its_own(self):
        # round 1: two time lines of one code, both agreed to; L2's review writes CPT Studio's words for that code on
        # itself. L1 waits on CPT Studio's own question; L2's review's question is asked about L2 alone, as the
        # checker's (R4-CLIN-1), never folded into L1's - both had named one question, CPT Studio's
        first, second = self.line(f.anesthesia()), self.line({**f.anesthesia(), 'provider': 'anesthesiologist'})
        reader = f.reader_result([first, second], diagnoses=[f.diagnosis('Z12.11', 'ready')])
        checker = f.checker_result([self.agree('L1', first), {**self.agree('L2', second), 'question': self.TEXT}],
                                   diagnosis_reviews=[f.dx_review('D1', 'Z12.11')])
        anes = combine(reader, checker, diagnoses=True, anesthesia=True)
        self.assertEqual(self.asked(anes), [('q1', self.TEXT, ['L1'], [CANDIDATE], 'studio'),
                                            ('q2', self.TEXT, ['L2'], [CANDIDATE], 'checker')])
        self.assertEqual([(row['line'], row['status'], row.get('studio_reason')) for row in anes['codes']],
                         [('L1', 'needs_answer', None), ('L2', 'needs_answer', None)])
        self.assertEqual(derived(anes), state.AWAITING_ANSWER)

    def test_two_waiting_lines_of_one_code_are_asked_one_question_naming_both(self):
        # round 1, the reader asking the office only about the diagnosis: two time lines of one code wait (the floor),
        # on one CPT Studio question naming both - the page and the next round show a question's words and codes,
        # never its lines (S2's seventh repair, R7-CLIN-2, the lead's D1093; amended on purpose, and renamed: the
        # sixth repair asked each its own question in the same words, and the test was named for that)
        first, second = self.line(f.anesthesia()), self.line({**f.anesthesia(), 'provider': 'anesthesiologist'})
        reader = f.reader_result([first, second], diagnoses=[f.diagnosis('K63.5', 'needs_answer', question_ids=['Q1'])],
                                 questions=[{'id': 'Q1', 'question': 'Was the lesion confirmed?', 'affects': ['D1']}])
        checker = f.checker_result([self.agree('L1', first), self.agree('L2', second)],
                                   diagnosis_reviews=[f.dx_review('D1', 'K63.5', status='needs_answer')])
        anes = combine(reader, checker, diagnoses=True, anesthesia=True)
        dx = combine(reader, checker, diagnoses=True)
        self.assertEqual(self.asked(anes), [('q1', 'Was the lesion confirmed?', ['D1'], ['K63.5'], 'reader'),
                                            ('q2', self.TEXT, ['L1', 'L2'], [CANDIDATE], 'studio')])
        self.assertEqual(anes['questions'][:1], dx['questions'])
        self.assertEqual([row['status'] for row in anes['codes']], ['needs_answer', 'needs_answer'])

    def test_control_every_other_question_merges_as_before_the_dx_reading_s_own_fallback_among_them(self):
        # a line the reader lists needs_answer, agreed to, that no question names gets CPT Studio's question in the DX
        # reading itself (the DX round's fallback, release 2's merge): folded into the reader's question in its words,
        # which then names the line and the diagnosis - in the DX round and in the anesthesia round alike, round 1 and
        # answered: that question is the DX round's (R3-CLIN-3), never the waiting rule's, so it is left as it was
        waiting = self.line(f.anesthesia(), status='needs_answer')
        reader = f.reader_result([waiting], diagnoses=[f.diagnosis('K63.5', 'needs_answer')],
                                 questions=[{'id': 'Q1', 'question': self.TEXT, 'affects': ['D1']}])
        checker = f.checker_result([self.agree('L1', waiting)],
                                   diagnosis_reviews=[f.dx_review('D1', 'K63.5', status='needs_answer')])
        dx = combine(reader, checker, diagnoses=True)
        self.assertEqual(self.asked(dx), [('q1', self.TEXT, ['L1', 'D1'], [CANDIDATE, 'K63.5'], 'reader')])
        for answered in (False, True):
            with self.subTest(answered=answered):
                anes = combine(reader, checker, diagnoses=True, anesthesia=True, answered=answered)
                self.assertEqual(anes['questions'], dx['questions'])
                self.assertEqual([(row['line'], row['status']) for row in anes['codes']], [('L1', 'needs_answer')])
        # and without anesthesia the waiting rule is never read, ``answered`` with it: the DX round's reading, and
        # release 2's, which folds CPT Studio's question for L1 into the reader's question in its words
        self.assertEqual(combine(reader, checker, diagnoses=True, answered=True), dx)
        release_2 = combine(reader, checker, diagnoses=False)
        self.assertEqual([(q['text'], q['lines'], q['source']) for q in release_2['questions']],
                         [(self.TEXT, ['L1'], 'reader')])


class CptStudiosOwnQuestionsMergeOnlyWithEachOtherTests(SimpleTestCase):
    """S2's seventh repair, R7-CLIN-2 (the byte-identity lens's R7BI-1) with R6-CLIN-3 (the lead's D1093; the rulings'
    Clarification 6): CPT Studio's own questions merge only with each other. The sixth repair asked CPT Studio's own
    question about each waiting line as a question of its own, so the two time lines of one code that two anesthesia
    providers each bill were asked two questions in the same words about the same code; the page shows a question's
    words and the codes of its lines, never its lines, and the next round is told each answer under its question's
    words (prompts.practice_context), so the office's two answers could not be told apart (the seventh re-attack: pair
    A's c1t round 1, its two 00812 lines listed ready). They are named by one question again, as before the sixth
    repair. CPT Studio's own question never merges into a question of the reader's or the checker's, and none of theirs
    merges into one of CPT Studio's (R6-CLIN-3; the lens's T2 and T4 in CptStudiosOwnQuestionIsItsOwnTests). The DX
    round's fallback merges as before (Clarification 3): the seventh re-attack's R7-CLIN-3 shape - both lines listed
    needs_answer by the reader - is the DX round's, one question naming both; and the waiting rule's question merges
    into the fallback's when it stands as CPT Studio's own in the same words. Synthetic values in the code shape, never
    coding advice."""

    WORDS = result.UNASKED_QUESTION.format(code=TIME)  # CPT Studio's words for the lens's code, 00812
    agree = staticmethod(CptStudiosOwnQuestionIsItsOwnTests.agree)
    asked = staticmethod(CptStudiosOwnQuestionIsItsOwnTests.asked)

    @staticmethod
    def provider_line(provider, modifiers, status):
        """A time line of the lens's code for one anesthesia provider, its pricing modifier written before the office
        answered, with no question id (pair A's c1t round 1, as the lens varied it)."""
        return {'code': TIME, 'units': None, 'modifiers': list(modifiers), 'status': status, 'reason': 'Synthetic.',
                'evidence': [{'quote': 'removed by cold snare', 'page': 1}], 'question': None, 'question_ids': [],
                'diagnosis_pointers': ['D1'], 'anesthesia': f.anesthesia(provider=provider)}

    def two_providers(self, first, second, *, questions=None, diagnoses=None):
        """The lens's shape: the anesthesiologist's 00812 line (QK) listed ``first`` and the nurse anesthetist's (QX)
        listed ``second``, the procedure's other code considered and not_supported, the reader's direction question
        naming no line (``questions`` in its place when given), and every review agreeing exactly, with no id."""
        lines = [self.provider_line('anesthesiologist', ['QK', 'QS', 'P2'], first),
                 self.provider_line('crna', ['QX', 'QS', 'P2'], second),
                 {**self.provider_line('anesthesiologist', [], 'not_supported'), 'code': CANDIDATE}]
        asked = [{'id': 'Q1', 'question': DIRECTION, 'affects': []}] if questions is None else questions
        reader = f.reader_result(lines, diagnoses=DX if diagnoses is None else diagnoses, questions=asked)
        checker = f.checker_result([self.agree(f'L{number}', item) for number, item in enumerate(lines, start=1)],
                                   diagnosis_reviews=[f.dx_review(f'D{number}', item['code'], status=item['status'])
                                                      for number, item in enumerate(reader['diagnoses'], start=1)])
        return reader, checker

    def assertToldApart(self, out):
        """No two of the round's questions show the same words about the same codes: what the page shows of each."""
        shown = [(question['text'], tuple(question['codes'])) for question in out['questions']]
        self.assertEqual(len(set(shown)), len(shown))

    def test_r7_clin_2_the_lens_s_two_providers_lines_are_asked_one_question_naming_both(self):
        # the lens's two-provider 00812 case: both time lines listed ready wait in round 1 (the floor) and no question
        # names them, so CPT Studio asks about them - one question naming L1 and L2, as before the sixth repair, where
        # the sixth repair asked two in the same words about the same code
        reader, checker = self.two_providers('ready', 'ready')
        anes = combine(reader, checker, diagnoses=True, anesthesia=True, answered=False)
        dx = combine(reader, checker, diagnoses=True)
        self.assertEqual([(row['line'], row['status'], row.get('studio_reason')) for row in anes['codes']],
                         [('L1', 'needs_answer', None), ('L2', 'needs_answer', None), ('L3', 'not_supported', None)])
        self.assertEqual(self.asked(anes), [('q1', DIRECTION, [], [], 'reader'),
                                            ('q2', self.WORDS, ['L1', 'L2'], [TIME], 'studio')])
        self.assertEqual(anes['questions'][:1], dx['questions'])  # the reader's question is the DX round's
        self.assertToldApart(anes)
        self.assertEqual(anes['diagnoses'], dx['diagnoses'])
        self.assertEqual(derived(anes), state.AWAITING_ANSWER)
        self.assertEqual([decisions.allowed_actions(row, None, True) for row in anes['codes'][:2]], [[], []])
        # an answered round reads both lines as the DX round does: the floor applies only before any office answer
        answered = combine(reader, checker, diagnoses=True, anesthesia=True, answered=True)
        self.assertEqual(answered['questions'], dx['questions'])

    def test_r7_clin_3_lines_the_reader_lists_needs_answer_are_asked_as_the_dx_round_asks(self):
        # the seventh re-attack's R7-CLIN-3 shape: the same two lines listed needs_answer by the reader and named by no
        # question - the DX round's own fallback asks CPT Studio's question about them, one question naming both
        # (release 2's merge), and the anesthesia round's questions are exactly the DX round's, round 1 and answered:
        # that merge stays the DX round's (Clarification 3), and the waiting rule asks nothing more
        reader, checker = self.two_providers('needs_answer', 'needs_answer')
        dx = combine(reader, checker, diagnoses=True)
        self.assertEqual(self.asked(dx), [('q1', DIRECTION, [], [], 'reader'),
                                          ('q2', self.WORDS, ['L1', 'L2'], [TIME], 'studio')])
        for answered in (False, True):
            with self.subTest(answered=answered):
                anes = combine(reader, checker, diagnoses=True, anesthesia=True, answered=answered)
                self.assertEqual(anes['questions'], dx['questions'])
                self.assertEqual([(row['line'], row['status']) for row in anes['codes']],
                                 [('L1', 'needs_answer'), ('L2', 'needs_answer'), ('L3', 'not_supported')])

    def test_a_time_line_s_question_merges_into_cpt_studio_s_own_question_the_dx_round_asks_in_its_words(self):
        # one line listed needs_answer - the DX round's fallback asks CPT Studio's question about it - and the other
        # provider's line of the same code listed ready, a time line that waits in round 1 (the floor): two waiting
        # lines of one code, named by one question in CPT Studio's words - the fallback's, standing as CPT Studio's own,
        # which then names both. The sixth repair asked a second question in the same words about the same code
        reader, checker = self.two_providers('needs_answer', 'ready')
        dx = combine(reader, checker, diagnoses=True)
        self.assertEqual(self.asked(dx), [('q1', DIRECTION, [], [], 'reader'),
                                          ('q2', self.WORDS, ['L1'], [TIME], 'studio')])
        anes = combine(reader, checker, diagnoses=True, anesthesia=True, answered=False)
        self.assertEqual(self.asked(anes), [('q1', DIRECTION, [], [], 'reader'),
                                            ('q2', self.WORDS, ['L1', 'L2'], [TIME], 'studio')])
        self.assertToldApart(anes)
        self.assertEqual([row['status'] for row in anes['codes']], ['needs_answer', 'needs_answer', 'not_supported'])
        # answered: the ready line does not wait, and the round's questions are the DX round's
        answered = combine(reader, checker, diagnoses=True, anesthesia=True, answered=True)
        self.assertEqual(answered['questions'], dx['questions'])

    def test_neither_direction_beside_the_reader_s_question_in_cpt_studio_s_words(self):
        # the sixth re-attack's T2 with the second provider's line: the reader asks, naming only the diagnosis, a
        # question in CPT Studio's words for the time lines' code; both time lines wait in round 1 (the floor), on one
        # CPT Studio question naming both - never folded into the reader's, which names D1 alone as in the DX round
        diagnosis = f.diagnosis('K63.5', 'needs_answer')
        reader, checker = self.two_providers('ready', 'ready', diagnoses=[diagnosis],
                                             questions=[{'id': 'Q1', 'question': self.WORDS, 'affects': ['D1']}])
        dx = combine(reader, checker, diagnoses=True)
        self.assertEqual(self.asked(dx), [('q1', self.WORDS, ['D1'], ['K63.5'], 'reader')])
        anes = combine(reader, checker, diagnoses=True, anesthesia=True, answered=False)
        self.assertEqual(self.asked(anes), [('q1', self.WORDS, ['D1'], ['K63.5'], 'reader'),
                                            ('q2', self.WORDS, ['L1', 'L2'], [TIME], 'studio')])
        self.assertEqual(anes['questions'][:1], dx['questions'])
        self.assertEqual(anes['diagnoses'], dx['diagnoses'])
        self.assertToldApart(anes)

    def test_neither_direction_a_review_s_own_question_in_cpt_studio_s_words_stays_the_checker_s(self):
        # the other direction, L1's review writing CPT Studio's words for the code on itself with no id: that question
        # is the checker's, asked about L1 alone (R4-CLIN-1); L2, waiting and named by no question, gets CPT Studio's
        # own, never folded into the checker's (R6-CLIN-3) - two questions in the same words about the same code, the
        # second check having written CPT Studio's own words: a known limit of the ruled separation
        # (CptStudiosOwnQuestionIsItsOwnTests holds the mirror, CPT Studio's question asked first)
        reader, checker = self.two_providers('ready', 'ready', questions=[])
        checker['reviews'][0] = {**checker['reviews'][0], 'question': self.WORDS}
        anes = combine(reader, checker, diagnoses=True, anesthesia=True, answered=False)
        self.assertEqual(self.asked(anes), [('q1', self.WORDS, ['L1'], [TIME], 'checker'),
                                            ('q2', self.WORDS, ['L2'], [TIME], 'studio')])
        self.assertEqual([row['status'] for row in anes['codes']], ['needs_answer', 'needs_answer', 'not_supported'])
        self.assertEqual(derived(anes), state.AWAITING_ANSWER)


class MissingKeyTests(SimpleTestCase):
    """S2's eighth repair (the lead's D1096; the rulings' Clarification 7): in an anesthesia round a final answer that
    lacks a key its form requires is read as that part unread, never as nothing there. A round whose two answers carry
    every key of the form (the anesthesia texts' own JSON shapes, read here from the texts) - a waiting time line L1, a
    ready line L2 agreed exactly, a not_supported L3, a missed code M1; D1 ready, D2 not_supported, a missed diagnosis
    E1; a question of each coder's - is read exactly as before. Each key taken out in turn, of the reader's answer and
    of the checker's, at every level, in round 1 and in the answered round: a key without which an answer cannot be
    shown fails the round as before (Unreadable); every other leaves no line ready - every ready line, code or
    diagnosis, goes to needs_review, and no line moves away from a person -, each code line carries CPT Studio's own
    reason, the gap is named in the problems, and a gap in the diagnosis part reads the diagnoses as unread sections do.
    The same key present with an empty list, or null, reads as before; and a DX round of the same answers reads none of
    it. Synthetic values in the code shape, never coding advice.

    S2's ninth repair (the lead's D1103; the rulings' Clarification 8), amended on purpose. The fixture gains a reader's
    not_supported line of each kind that a complete review of the checker disputes - L4 and D3, whose reviews disagree
    and state correct_status ready; L5 and D4, whose reviews agree and state correct_status ready (D-R32-1 (b)) - so
    the check that no line moves away from a person compares every line, cut by cut and round by round, with its status
    in the COMPLETE answer: never less review than it, the one exception Clarification 8's third bullet - a
    not_supported line whose only sign of support was the key left out (R9-3: L5's and D4's correct_status, each
    asserted reached). The ninth re-attack's R9-1 - a gap of the checker's alone in its diagnosis part kept D3
    not_supported though its complete review disputed it - is one of the moves it refuses. Each line's block key is
    taken out in turn too (R9-4: a gap, named in place of an 'as written' line; the block's own reading keeps what it
    holds)."""

    EVIDENCE = [{'quote': 'removed by cold snare', 'page': 1}]
    PAYER = 'Which payer is billed for the nerve block?'
    # S2's ninth repair: the disputed not_supported lines' codes - synthetic values in the code shape
    DISAGREED, STATED_READY = '00813', '01922'

    @classmethod
    def answers(cls):
        """(reader, checker): every key the anesthesia form requires, every list it gives holding an item."""
        def line(code, status, block, *, units=None, modifiers=(), question_ids=(), pointers=('D1',)):
            return {'code': code, 'units': units, 'modifiers': list(modifiers), 'status': status,
                    'reason': 'Synthetic.', 'evidence': [dict(item) for item in cls.EVIDENCE],
                    'question_ids': list(question_ids), 'diagnosis_pointers': list(pointers), 'anesthesia': block}

        def review(label, item, question_ids=()):
            return {'line': label, 'code': item['code'], 'verdict': 'agree', 'correct_code': item['code'],
                    'correct_units': item['units'], 'correct_modifiers': list(item['modifiers']),
                    'correct_status': item['status'], 'reason': 'Synthetic.',
                    'evidence': [dict(entry) for entry in cls.EVIDENCE], 'question_ids': list(question_ids),
                    'correct_diagnosis_pointers': list(item['diagnosis_pointers']),
                    'correct_anesthesia': item['anesthesia']}

        def diagnosis(code, status):
            return {'code': code, 'status': status, 'reason': 'Synthetic.',
                    'evidence': [{'quote': f.DX_QUOTE, 'page': 1}], 'question_ids': []}

        def dx_review(label, code, verdict, correct_status, listed):
            return {**diagnosis(code, listed), 'line': label, 'verdict': verdict, 'correct_code': code,
                    'correct_status': correct_status}

        no_time = f.anesthesia('no_time', segments=(), minutes=None)
        codes = [line(TIME, 'needs_answer', f.anesthesia(provider='anesthesiologist'), modifiers=['QK', 'P2'],
                      question_ids=['Q1']),
                 line(QUALIFYING, 'ready', f.anesthesia('qualifying', segments=(), minutes=None, procedure=None),
                      units=1),
                 line(CANDIDATE, 'not_supported', f.anesthesia(provider='anesthesiologist'), pointers=()),
                 # S2's ninth repair (amended on purpose): two not_supported lines a complete review disputes
                 line(cls.DISAGREED, 'not_supported', no_time, pointers=()),
                 line(cls.STATED_READY, 'not_supported', no_time, pointers=())]
        reader = {'document_kind': 'synthetic anesthesia record', 'services_found': ['anesthesia for a colonoscopy'],
                  'codes': codes, 'diagnoses': [diagnosis('Z12.11', 'ready'), diagnosis('K63.5', 'not_supported'),
                                                diagnosis('D12.5', 'not_supported'), diagnosis('I10', 'not_supported')],
                  'documentation_problems': ['The record is not signed.'],
                  'questions': [{'id': 'Q1', 'question': DIRECTION, 'affects': ['L1']}]}
        missed = line(BLOCK, 'ready', f.anesthesia('separate', segments=(), minutes=None, mode='peripheral_block'),
                      units=1, question_ids=['C1'])
        checker = {'reviews': [review('L1', codes[0], ['Q1']), review('L2', codes[1]), review('L3', codes[2]),
                               {**review('L4', codes[3]), 'verdict': 'disagree', 'correct_status': 'ready'},
                               {**review('L5', codes[4]), 'correct_status': 'ready'}],
                   'missed_codes': [missed],
                   'diagnosis_reviews': [dx_review('D1', 'Z12.11', 'agree', 'ready', 'ready'),
                                         dx_review('D2', 'K63.5', 'agree', 'not_supported', 'not_supported'),
                                         dx_review('D3', 'D12.5', 'disagree', 'ready', 'ready'),
                                         dx_review('D4', 'I10', 'agree', 'ready', 'ready')],
                   'missed_diagnoses': [diagnosis('K57.30', 'ready')],
                   'questions': [{'id': 'C1', 'question': cls.PAYER, 'affects': ['L3', 'M1']}]}
        return reader, checker

    # each line's status in the complete answer, in round 1 and in the answered round alike: L4 and D3 disputed, L5 and
    # D4 held for the readiness their reviews state (D-R32-1 (b))
    COMPLETE = {'L1': 'needs_answer', 'L2': 'ready', 'L3': 'not_supported', 'L4': 'needs_review',
                'L5': 'needs_review', 'M1': 'needs_review', 'D1': 'ready', 'D2': 'not_supported',
                'D3': 'needs_review', 'D4': 'needs_review', 'E1': 'needs_review'}
    # never less review than the complete answer: toward a person or the office's answer, never away (in round 1 a time
    # line the DX reading sends to a person waits on the office instead - the floor, R4-CLIN-3 -, whatever the gap)
    TOWARD = {'ready': {'needs_review', 'needs_answer'}, 'needs_review': {'needs_review', 'needs_answer'},
              'needs_answer': {'needs_answer', 'needs_review'},
              'not_supported': {'not_supported', 'needs_review', 'needs_answer'}}

    @classmethod
    def only_sign(cls, reader, checker):
        """{(answer, path...): label} - S2's ninth repair, Clarification 8's third bullet (R9-3, a known limit): the cuts
        that take out the one sign of support of a not_supported line, the correct_status ready its agreeing review
        states (L5's and D4's), after which the line stays not_supported."""
        reviews = {item['line']: number for number, item in enumerate(checker['reviews'])}
        dx_reviews = {item['line']: number for number, item in enumerate(checker['diagnosis_reviews'])}
        return {('checker', 'reviews', reviews['L5'], 'correct_status'): 'L5',
                ('checker', 'diagnosis_reviews', dx_reviews['D4'], 'correct_status'): 'D4'}

    @staticmethod
    def form(role):
        """The JSON form the anesthesia text of ``role`` gives its final answer, read from the text as
        tests/test_anesthesia_prompts.py reads it."""
        text = prompts.READER_SYSTEM_ANES if role == 'reader' else prompts.CHECKER_SYSTEM_ANES
        start = text.index('Use this shape:\n\n') + len('Use this shape:\n\n')
        return json.loads(text[start:text.index('\n}\n\n', start) + 2])

    # the form's keys no reader reads; and each line's anesthesia block key, required like any other (S2's ninth
    # repair, R9-4; amended on purpose - it was left out with them) while what it holds keeps the block's own reading
    # (AnesthesiaBlockTests) and is not walked here - S2's eleventh repair (R11-3) walks it in result.form_gaps, each
    # field left out or written in another shape a gap, read in ABlockValueInAnotherShapeTests
    LEFT_OUT = ('document_kind', 'services_found', 'correct_anesthesia')
    OWN = ('anesthesia',)
    # the keys without which an answer cannot be shown: the round fails, as before (the answer is Unreadable)
    UNREADABLE = {('reader', 'codes'), ('reader', 'codes', 'code'), ('reader', 'codes', 'status'),
                  ('reader', 'questions', 'question'), ('checker', 'reviews'), ('checker', 'reviews', 'code'),
                  ('checker', 'missed_codes', 'code'), ('checker', 'missed_codes', 'status'),
                  ('checker', 'questions', 'question')}

    @classmethod
    def paths(cls, role, answer):
        """Every place a key of the form stands in ``answer``: (its path of keys and list places, the key's own form,
        the form's keys from the answer's top down), each key's first item of a list taken, the rest alike."""
        out = []

        def walk(form, value, path, keys):
            if isinstance(form, dict) and isinstance(value, dict):
                for key, shape in form.items():
                    if key in cls.LEFT_OUT or key not in value:
                        continue
                    out.append((path + (key,), shape, keys + (key,)))
                    if key not in cls.OWN:
                        walk(shape, value[key], path + (key,), keys + (key,))
            elif isinstance(form, list) and form and isinstance(form[0], dict) and isinstance(value, list):
                for number, item in enumerate(value):
                    walk(form[0], item, path + (number,), keys)
        walk(cls.form(role), answer, (), (role,))
        return out

    @staticmethod
    def without(answer, path):
        """A copy of ``answer`` with the key at ``path`` taken out."""
        copy = json.loads(json.dumps(answer))
        place = copy
        for step in path[:-1]:
            place = place[step]
        del place[path[-1]]
        return copy

    @staticmethod
    def set_at(answer, path, value):
        copy = json.loads(json.dumps(answer))
        place = copy
        for step in path[:-1]:
            place = place[step]
        place[path[-1]] = value
        return copy

    @staticmethod
    def statuses(combined):
        return {row['line']: row['status'] for row in combined['codes'] + combined['diagnoses']}

    @staticmethod
    def jobs_reads(reader, checker, cut_reader, cut_checker):
        """S2's tenth repair, R10-1: (sections_read, reader_read) as studio.jobs reads an anesthesia round
        (result.round_reads) whose two replies are written as a coder writes them - every section under its own marker
        for the COMPLETE answers ``reader`` and ``checker`` -, their final answers ``cut_reader`` and ``cut_checker``."""
        reader_message, checker_message = written_whole(reader, checker, cut_reader, cut_checker)
        return result.round_reads(reader_message, checker_message, result.read_reader(reader_message),
                                  result.read_checker(checker_message), anesthesia=True)

    def test_the_complete_round_reads_as_before_and_has_no_gap(self):
        reader, checker = self.answers()
        self.assertEqual(result.form_gaps(reader, checker), [])
        # the form read here and the one result.py reads are the same, and each answer carries every key of it
        self.assertEqual(result.ANESTHESIA_FORMS, {'reader': self.form('reader'), 'checker': self.form('checker')})
        self.assertEqual(f.formed(reader, 'reader'), reader)
        self.assertEqual(f.formed(checker, 'checker'), checker)
        for answered in (False, True):
            with self.subTest(answered=answered):
                combined = result.combine(reader, checker, diagnoses=True, anesthesia=True, answered=answered,
                                          sections_read=True, reader_read=True)
                # S2's ninth repair (amended on purpose): the disputed not_supported lines L4, L5, D3 and D4 to a
                # person, L5 and D4 with D-R32-1's sentence
                self.assertEqual(self.statuses(combined), self.COMPLETE)
                self.assertEqual([row.get('studio_reason') for row in combined['codes']],
                                 [None] * 4 + [result.HELD_WHILE_AGREEING, None])
                self.assertEqual([(row['line'], row.get('studio_reason')) for row in combined['diagnoses']],
                                 [('D1', None), ('D2', None), ('D3', None), ('D4', result.HELD_WHILE_AGREEING),
                                  ('E1', None)])
                self.assertEqual(combined['problems'], ['The record is not signed.'])
                self.assertEqual([(question['text'], question['lines'], question['source'])
                                  for question in combined['questions']],
                                 [(DIRECTION, ['L1'], 'reader'), (self.PAYER, ['L3', 'M1'], 'checker')])
                self.assertEqual(derived(combined), state.AWAITING_ANSWER)

    def test_each_key_taken_out_in_turn_fails_the_round_closed_toward_a_person(self):
        reader, checker = self.answers()
        # S2's ninth repair (amended on purpose): each line is compared with its status in the COMPLETE answer of the
        # same round - it compared every round with round 1's
        before = {answered: self.statuses(result.combine(reader, checker, diagnoses=True, anesthesia=True,
                                                         answered=answered, sections_read=True, reader_read=True))
                  for answered in (False, True)}
        self.assertEqual(before, {False: self.COMPLETE, True: self.COMPLETE})
        # S2's tenth repair, R10-1 (extended on purpose): the round is also read as studio.jobs reads it - its two
        # replies written as a coder writes them, every section under its own marker for the COMPLETE answers
        # (written_whole), then the final answers as cut -, whose reading round_reads gives; the complete replies read
        # exactly, and so does every cut, past its gap
        self.assertEqual(self.jobs_reads(reader, checker, reader, checker), (True, True))
        only_sign, limits = self.only_sign(reader, checker), set()
        seen = set()
        for role, answer in (('reader', reader), ('checker', checker)):
            for path, _shape, keys in self.paths(role, answer):
                seen.add(keys)
                cut = self.without(answer, path)
                pair = (cut, checker) if role == 'reader' else (reader, cut)
                if keys in self.UNREADABLE:
                    with self.subTest(path=(role, *path)), self.assertRaises(result.Unreadable):
                        result.read_reader(pair[0]) if role == 'reader' else result.read_checker(pair[1])
                    continue
                (gap,) = result.form_gaps(*pair)
                self.assertEqual((gap.answer, gap.part), (role, path[0]))
                self.assertIn(f'has no "{path[-1]}"', gap.text)
                diagnosis_part = path[0] in ('diagnoses', 'diagnosis_reviews', 'missed_diagnoses')
                # S2's tenth repair, R10-1: studio.jobs' reading of the cut - a marker naming a line the gap took away
                # is the gap's - is the sections read exactly, folded as form_reads folds them (checked apart, so the
                # check below reads the cut through that reading whatever it is)
                jobs_reads = self.jobs_reads(reader, checker, *pair)
                with self.subTest(path=(role, *path), reading='jobs, the reads'):
                    self.assertEqual(jobs_reads, result.form_reads(*pair, True, True))
                # S2's ninth repair, R9-4: a line's block key taken out - the line's own block unread, no 'as written'
                # line kept for it (it wrote nothing), the gap named in its place
                block_of = None
                if path[-1] == 'anesthesia':
                    block_of = f"{'L' if role == 'reader' else 'M'}{path[1] + 1}"
                for answered, (reading, reads) in itertools.product((False, True),
                                                                    (('given', (True, True)), ('jobs', jobs_reads))):
                    with self.subTest(path=(role, *path), answered=answered, reading=reading):
                        combined = result.combine(*pair, diagnoses=True, anesthesia=True, answered=answered,
                                                  sections_read=reads[0], reader_read=reads[1])
                        now = self.statuses(combined)
                        self.assertNotIn('ready', now.values())  # no line a member could approve as it stands
                        for label, status in now.items():  # and none given less review than the complete answer
                            if label not in before[answered]:
                                continue
                            if status in self.TOWARD[before[answered][label]]:
                                continue
                            # the one exception, Clarification 8's third bullet (R9-3, a known limit): the not_supported
                            # line whose only sign of support was the key taken out stays not_supported
                            self.assertEqual((only_sign.get((role, *path)), status, before[answered][label]),
                                             (label, 'not_supported', 'needs_review'), label)
                            limits.add((label, answered))
                        self.assertEqual(now.get('L2'), 'needs_review')  # the line that was ready
                        for row in combined['codes']:
                            self.assertIsNotNone(row.get('studio_reason'), row['line'])
                        # CPT Studio's reason for the gap, unless a rule beside it held the line first with its
                        # own: D-R32-1's, when what was left out makes a review state another value of it - or, its own
                        # block key taken out (R9-4), the unread block's
                        self.assertIn(combined['codes'][1]['studio_reason'],
                                      (result.ANSWER_PART_UNREAD, result.HELD_WHILE_AGREEING)
                                      + ((result.ANESTHESIA_UNREAD,) if block_of == 'L2' else ()))
                        self.assertEqual(combined['problems'][-1], gap.text)
                        self.assertEqual(sum(text == gap.text for text in combined['problems']), 1)
                        if block_of is not None:
                            row = next(row for row in combined['codes'] if row['line'] == block_of)
                            self.assertIsNone(row['anesthesia'])
                            self.assertEqual([text for text in combined['problems'] if 'details as written' in text],
                                             [])
                        if diagnosis_part:  # the diagnoses read as unread sections are
                            self.assertTrue(all(row['studio_reason'] == result.SECTIONS_UNREAD
                                                for row in combined['diagnoses']))
                        else:  # the diagnoses read in full: only the ready one moved, with CPT Studio's reason
                            self.assertEqual([(row['line'], row['status'], row.get('studio_reason'))
                                              for row in combined['diagnoses']],
                                             [('D1', 'needs_review', result.ANSWER_PART_UNREAD),
                                              ('D2', 'not_supported', None), ('D3', 'needs_review', None),
                                              ('D4', 'needs_review', result.HELD_WHILE_AGREEING),
                                              ('E1', 'needs_review', None)])
                        self.assertIn(derived(combined), (state.AWAITING_ANSWER, state.NEEDS_REVIEW))
        # every key of both forms was taken out somewhere: none of them goes unread - each line's block key among them
        expected = {('reader',) + keys for keys in self.form_keys(self.form('reader'))} | {
            ('checker',) + keys for keys in self.form_keys(self.form('checker'))}
        self.assertEqual(seen, expected)
        self.assertTrue({('reader', 'codes', 'anesthesia'), ('checker', 'missed_codes', 'anesthesia')} <= seen)
        # and the one exception was met where it stands, and nowhere else: it never passes vacuously
        self.assertEqual(limits, {('L5', False), ('L5', True), ('D4', False), ('D4', True)})

    @classmethod
    def form_keys(cls, form, keys=()):
        out = set()
        if isinstance(form, dict):
            for key, shape in form.items():
                if key not in cls.LEFT_OUT:
                    out.add(keys + (key,))
                    if key not in cls.OWN:
                        out |= cls.form_keys(shape, keys + (key,))
        elif isinstance(form, list) and form and isinstance(form[0], dict):
            out |= cls.form_keys(form[0], keys)
        return out

    def test_the_motivating_keys_taken_out_hold_the_round_and_present_empty_read_as_before(self):
        # the eighth re-attack's case: a model renaming "missed_codes", "missed_diagnoses" or a diagnosis key to obey
        # the principle read literally drops what it carries; present and empty, each reads as before - nothing there
        reader, checker = self.answers()
        for role, key in (('checker', 'missed_codes'), ('checker', 'missed_diagnoses'),
                          ('checker', 'diagnosis_reviews'), ('reader', 'diagnoses')):
            answer = checker if role == 'checker' else reader
            for written in ('absent', [], None):
                with self.subTest(key=key, written=written):
                    changed = (self.without(answer, (key,)) if written == 'absent'
                               else self.set_at(answer, (key,), written))
                    pair = (changed, checker) if role == 'reader' else (reader, changed)
                    for answered in (False, True):
                        combined = result.combine(*pair, diagnoses=True, anesthesia=True, answered=answered,
                                                  sections_read=True, reader_read=True)
                        rows = {row['line']: row for row in combined['codes'] + combined['diagnoses']}
                        if written == 'absent':
                            self.assertEqual((rows['L2']['status'], rows['L2']['studio_reason']),
                                             ('needs_review', result.ANSWER_PART_UNREAD))
                            self.assertEqual(combined['problems'][-1], result.GAP_KEY.format(
                                answer="second check's" if role == 'checker' else "coding review's", key=key,
                                where=''))
                            if key == 'missed_codes':  # the code part: the diagnoses read in full, the ready one held
                                self.assertEqual([(row['line'], row['status'], row.get('studio_reason'))
                                                  for row in combined['diagnoses']],
                                                 [('D1', 'needs_review', result.ANSWER_PART_UNREAD),
                                                  ('D2', 'not_supported', None), ('D3', 'needs_review', None),
                                                  ('D4', 'needs_review', result.HELD_WHILE_AGREEING),
                                                  ('E1', 'needs_review', None)])
                            else:  # the diagnosis part: read as unread sections are
                                self.assertTrue(combined['diagnoses'])
                                self.assertTrue(all(row['status'] != 'ready'
                                                    and row['studio_reason'] == result.SECTIONS_UNREAD
                                                    for row in combined['diagnoses']))
                                # S2's ninth repair, R9-1 (amended on purpose): a gap of the checker's alone erases
                                # none of its reviews that read - each D line no less review than the complete reading
                                # of what is there gives it: the disputed D3 and the held D4 to a person, and with no
                                # diagnosis review at all every D line, as release 3 reads no review (the eighth repair
                                # kept every not_supported one not_supported here)
                                self.assertEqual({label: rows[label]['status'] for label in rows if label[0] in 'DE'}, {
                                    'missed_diagnoses': {'D1': 'needs_review', 'D2': 'not_supported',
                                                         'D3': 'needs_review', 'D4': 'needs_review'},
                                    'diagnosis_reviews': {'D1': 'needs_review', 'D2': 'needs_review',
                                                          'D3': 'needs_review', 'D4': 'needs_review',
                                                          'E1': 'needs_review'},
                                    'diagnoses': {'E1': 'needs_review'}}[key])
                        else:  # present: nothing there, read as before
                            self.assertEqual(result.form_gaps(*pair), [])
                            self.assertEqual((rows['L2']['status'], rows['L2'].get('studio_reason')), ('ready', None))
                            self.assertEqual(combined['problems'], ['The record is not signed.'])
                            self.assertNotIn(result.ANSWER_PART_UNREAD,
                                             [row.get('studio_reason') for row in rows.values()])
                            self.assertEqual({label: rows[label]['status'] for label in rows if label[0] in 'DE'}, {
                                'missed_codes': {'D1': 'ready', 'D2': 'not_supported', 'D3': 'needs_review',
                                                 'D4': 'needs_review', 'E1': 'needs_review'},
                                'missed_diagnoses': {'D1': 'ready', 'D2': 'not_supported', 'D3': 'needs_review',
                                                     'D4': 'needs_review'},
                                # no review of a diagnosis: neither kept (release 3's reading of no review)
                                'diagnosis_reviews': {'D1': 'needs_review', 'D2': 'needs_review',
                                                      'D3': 'needs_review', 'D4': 'needs_review',
                                                      'E1': 'needs_review'},
                                'diagnoses': {'E1': 'needs_review'}}[key])
                            self.assertEqual('M1' in rows, key != 'missed_codes')

    def test_a_present_empty_list_reads_as_before_at_every_level(self):
        # each key whose form is a list, written as an empty list where the complete round holds items: no gap, no
        # line held for one, nothing named in the problems - read as the same answer formed with that key absent was
        # read before the repair (tests.support.coding.formed gives an absent key exactly that value)
        reader, checker = self.answers()
        for role, answer in (('reader', reader), ('checker', checker)):
            for path, shape, keys in self.paths(role, answer):
                if not isinstance(shape, list) or keys in self.UNREADABLE:
                    continue
                emptied = self.set_at(answer, path, [])
                pair = (emptied, checker) if role == 'reader' else (reader, emptied)
                cut = self.without(answer, path)
                formed = (f.formed(cut, 'reader'), checker) if role == 'reader' else (reader, f.formed(cut, 'checker'))
                with self.subTest(path=(role, *path)):
                    self.assertEqual(result.form_gaps(*pair), [])
                    self.assertEqual(formed, pair)
                    for answered in (False, True):
                        combined = result.combine(*pair, diagnoses=True, anesthesia=True, answered=answered,
                                                  sections_read=True, reader_read=True)
                        reasons = [row.get('studio_reason') for row in combined['codes'] + combined['diagnoses']]
                        self.assertNotIn(result.ANSWER_PART_UNREAD, reasons)
                        self.assertEqual(combined['problems'][:1], ['The record is not signed.'] if path != (
                            'documentation_problems',) else [])
                        self.assertFalse(any(text.startswith('The ') and 'final answer as written' in text
                                             for text in combined['problems']))

    def test_a_dx_round_of_the_same_answers_reads_none_of_it(self):
        # every other round reads as before: with no ``anesthesia`` no gap is read - no line held for one, no reason of
        # it, nothing named in the problems - whatever key the answers leave out
        reader, checker = self.answers()
        for role, answer in (('reader', reader), ('checker', checker)):
            for path, _shape, keys in self.paths(role, answer):
                if keys in self.UNREADABLE:
                    continue
                cut = self.without(answer, path)
                pair = (cut, checker) if role == 'reader' else (reader, cut)
                with self.subTest(path=(role, *path)):
                    for kwargs in ({'diagnoses': True}, {'diagnoses': True, 'answered': True}, {}):
                        combined = result.combine(*pair, **kwargs)
                        rows = combined['codes'] + combined.get('diagnoses', [])
                        self.assertNotIn(result.ANSWER_PART_UNREAD, [row.get('studio_reason') for row in rows])
                        self.assertFalse(any('final answer as written' in text for text in combined['problems']))

    def test_the_gaps_are_named_by_the_answer_and_the_place(self):
        reader, checker = self.answers()
        cut = self.without(reader, ('codes', 1, 'diagnosis_pointers'))
        cut = self.without(cut, ('codes', 0, 'evidence', 0, 'page'))
        lost = self.set_at(checker, ('questions',), ['Which payer is billed?'])  # an item that is no object
        lost = self.without(lost, ('missed_diagnoses',))
        self.assertEqual([(gap.answer, gap.part, gap.text) for gap in result.form_gaps(cut, lost)], [
            ('reader', 'codes', 'The coding review\'s final answer as written has no "page" in codes item 1, '
                                'evidence item 1.'),
            ('reader', 'codes', 'The coding review\'s final answer as written has no "diagnosis_pointers" in codes '
                                'item 2.'),
            ('checker', 'missed_diagnoses', 'The second check\'s final answer as written has no "missed_diagnoses".'),
            ('checker', 'questions', 'The second check\'s final answer as written has no object at questions item 1.')])
        # form_reads: a gap in the diagnosis part is read as unread sections; the reader's ruling stands alone only
        # where the round's sections could not be read exactly and the gap is not the reader's (D-X-134, as before) -
        # a gap of the checker's alone in a round whose sections read exactly erases none of its reviews that read, so
        # the reader's ruling does not stand alone there (S2's ninth repair, R9-1; amended on purpose: it was True);
        # any other gap leaves both reads as given
        self.assertEqual(result.form_reads(cut, lost, True, True), (False, False))
        self.assertEqual(result.form_reads(cut, lost, False, True), (False, True))
        self.assertEqual(result.form_reads(cut, lost, True, False), (False, False))
        self.assertEqual(result.form_reads(cut, lost, False, False), (False, False))
        reader_gap = self.without(reader, ('diagnoses', 0, 'reason'))
        self.assertEqual(result.form_reads(reader_gap, checker, True, True), (False, False))
        self.assertEqual(result.form_reads(reader_gap, checker, False, True), (False, False))
        self.assertEqual(result.form_reads(cut, checker, True, True), (True, True))
        self.assertEqual(result.form_reads(reader, checker, True, False), (True, False))
        # given back what it gives, it gives the same: studio.jobs reads it, and combine reads the same gaps again
        for pair in ((cut, lost), (reader_gap, checker), (reader_gap, lost), (cut, checker)):
            for reads in itertools.product((True, False), repeat=2):
                once = result.form_reads(*pair, *reads)
                self.assertEqual(result.form_reads(*pair, *once), once, reads)


# S2's ninth repair (the lead's D1103; the rulings' Clarification 8): the ninth re-attack's answers
# (verify-r9/test_r9_probe.py), read here and through the job path (tests/test_anesthesia_mode.py) - synthetic values in
# the code shape, never coding advice
DISPUTES = ('F1', 'F1b', 'F1c')


def disputed_diagnosis_round(dispute):
    """(reader, checker) carrying every key of the anesthesia forms: L1 a time line the reader lists ready, asking the
    direction question Q1 (in round 1 it waits, the floor), L2 a qualifying line ready, L3 not_supported; D1 ready, D2
    not_supported; E1 a missed diagnosis. D2's diagnosis review by ``dispute``: 'F1' it disagrees and states
    correct_status ready; 'F1b' it agrees and states correct_status ready (D-R32-1 (b)); 'F1c' it agrees exactly, and
    a diagnosis review naming D9 - no line - is placed nowhere and holds every D line; None it agrees exactly, the
    check confirming D2 not_supported. In the complete answer each dispute sends D2 to a person."""
    def line(code, status, block, *, units=None, modifiers=(), question_ids=(), pointers=('D1',)):
        return {'code': code, 'units': units, 'modifiers': list(modifiers), 'status': status, 'reason': 'Synthetic.',
                'evidence': [{'quote': 'removed by cold snare', 'page': 1}], 'question_ids': list(question_ids),
                'diagnosis_pointers': list(pointers), 'anesthesia': block}

    def review(label, item, question_ids=()):
        return {'line': label, 'code': item['code'], 'verdict': 'agree', 'correct_code': item['code'],
                'correct_units': item['units'], 'correct_modifiers': list(item['modifiers']),
                'correct_status': item['status'], 'reason': 'Synthetic.',
                'evidence': [{'quote': 'removed by cold snare', 'page': 1}], 'question_ids': list(question_ids),
                'correct_diagnosis_pointers': list(item['diagnosis_pointers']),
                'correct_anesthesia': item['anesthesia']}

    def diagnosis(code, status):
        return {'code': code, 'status': status, 'reason': 'Synthetic.', 'evidence': [{'quote': f.DX_QUOTE, 'page': 1}],
                'question_ids': []}

    def dx_review(label, code, verdict, correct_status):
        return {**diagnosis(code, correct_status), 'line': label, 'verdict': verdict, 'correct_code': code,
                'correct_status': correct_status}

    codes = [line(TIME, 'ready', f.anesthesia(provider='anesthesiologist'), modifiers=['QK', 'P2'],
                  question_ids=['Q1']),
             line(QUALIFYING, 'ready', f.anesthesia('qualifying', segments=(), minutes=None, procedure=None), units=1),
             line(CANDIDATE, 'not_supported', f.anesthesia(provider='anesthesiologist'), pointers=())]
    reader = {'document_kind': 'synthetic anesthesia record', 'services_found': ['anesthesia for a colonoscopy'],
              'codes': codes, 'diagnoses': [diagnosis('Z12.11', 'ready'), diagnosis('K63.5', 'not_supported')],
              'documentation_problems': ['The record is not signed.'],
              'questions': [{'id': 'Q1', 'question': DIRECTION, 'affects': ['L1']}]}
    d2 = {'F1': ('disagree', 'ready'), 'F1b': ('agree', 'ready'), 'F1c': ('agree', 'not_supported'),
          None: ('agree', 'not_supported')}[dispute]
    reviews = [dx_review('D1', 'Z12.11', 'agree', 'ready'), dx_review('D2', 'K63.5', *d2)]
    if dispute == 'F1c':
        reviews.append(dx_review('D9', 'K59.00', 'agree', 'ready'))
    checker = {'reviews': [review('L1', codes[0], ['Q1']), review('L2', codes[1]), review('L3', codes[2])],
               'missed_codes': [], 'diagnosis_reviews': reviews, 'missed_diagnoses': [diagnosis('K57.30', 'ready')],
               'questions': []}
    return reader, checker


def disputed_diagnosis_cuts(checker):
    """{name: ``checker`` with one key of its diagnosis part left out} - the ninth re-attack's five cuts: the missed
    diagnosis's reason, its quote's page, D1's review's question ids, the missed-diagnoses list renamed, D2's own
    review's evidence. Copies: ``checker`` is never changed."""
    def without(path):
        out = json.loads(json.dumps(checker))
        place = out
        for step in path[:-1]:
            place = place[step]
        del place[path[-1]]
        return out
    renamed = json.loads(json.dumps(checker))
    renamed['missed_dx'] = renamed.pop('missed_diagnoses')
    return {'E1 reason left out': without(('missed_diagnoses', 0, 'reason')),
            'E1 quote page left out': without(('missed_diagnoses', 0, 'evidence', 0, 'page')),
            'D1 review question_ids left out': without(('diagnosis_reviews', 0, 'question_ids')),
            'missed_diagnoses renamed': renamed,
            'D2 review evidence left out': without(('diagnosis_reviews', 1, 'evidence'))}


# S2's tenth repair (the lead's D1105; the rulings' Clarification 9): the tenth re-attack's replies
# (verify-r10/test_r10_sections.py, test_r10_job.py), read here and through the job path (tests/test_anesthesia_mode.py)
# - synthetic values in the code shape, never coding advice
def with_missed_code(checker):
    """A copy of ``checker`` listing a missed code M1 - a nerve block on a line of its own, its block one that reads -
    so that its reply carries a MISSED M1 section."""
    out = json.loads(json.dumps(checker))
    out['missed_codes'] = [{'code': BLOCK, 'units': 1, 'modifiers': [], 'status': 'ready', 'reason': 'Synthetic.',
                            'evidence': [{'quote': 'removed by cold snare', 'page': 1}], 'question_ids': [],
                            'diagnosis_pointers': ['D1'],
                            'anesthesia': f.anesthesia('separate', segments=(), minutes=None,
                                                       mode='peripheral_block')}]
    return out


def marker_cuts(checker):
    """{name: a copy of ``checker`` cut so that a section marker its reply writes for the complete answer names a line
    the cut took away} - the tenth re-attack's cuts: the missed diagnoses renamed, left out, written as text or as a
    number; E1's code left out or renamed; and, where ``checker`` lists a missed code, the missed codes renamed or left
    out. ``checker`` is never changed."""
    def cut(change):
        out = json.loads(json.dumps(checker))
        change(out)
        return out

    out = {'missed_diagnoses renamed': cut(lambda c: c.update(missed_dx=c.pop('missed_diagnoses'))),
           'missed_diagnoses left out': cut(lambda c: c.pop('missed_diagnoses')),
           'missed_diagnoses written as text': cut(lambda c: c.update(missed_diagnoses='K57.30')),
           'missed_diagnoses written as a number': cut(lambda c: c.update(missed_diagnoses=5730)),
           'E1 code left out': cut(lambda c: c['missed_diagnoses'][0].pop('code')),
           'E1 code renamed': cut(lambda c: c['missed_diagnoses'][0].update(
               icd10_code=c['missed_diagnoses'][0].pop('code')))}
    if checker.get('missed_codes'):
        out['missed_codes renamed'] = cut(lambda c: c.update(omitted_codes=c.pop('missed_codes')))
        out['missed_codes left out'] = cut(lambda c: c.pop('missed_codes'))
    return out


MARKER_CUTS = ('missed_diagnoses renamed', 'missed_diagnoses left out', 'missed_diagnoses written as text',
               'missed_diagnoses written as a number', 'E1 code left out', 'E1 code renamed', 'missed_codes renamed',
               'missed_codes left out')


def written_whole(reader, checker, cut_reader=None, cut_checker=None):
    """(the reader's message, the checker's message) written as a coder writes a reply: its analysis sections for the
    COMPLETE answers ``reader`` and ``checker`` - each line's section under its own marker, as tests.support.rounds
    writes them and pair A's kept replies show -, then its final answer as cut (``cut_reader``, ``cut_checker``; the
    complete one when none is given)."""
    reader_message = r.dx_reader_message(reader if cut_reader is None else cut_reader,
                                         sections=r.dx_reader_message(reader)['content'][1:-1])
    checker_message = r.dx_checker_message(checker if cut_checker is None else cut_checker,
                                           sections=r.dx_checker_message(checker)['content'][1:-1])
    return reader_message, checker_message


class GapNeverErasesAReadableReviewTests(SimpleTestCase):
    """S2's ninth repair, R9-1 (the lead's D1103; the rulings' Clarification 8): a gap never makes a readable review
    disappear. The ninth re-attack's probes F1, F1b and F1c (verify-r9/test_r9_probe.py, test_r9_extra.py) kept as
    regression tests: a reader's not_supported diagnosis D2 that a complete, placed review of the checker disputes - it
    disagrees and states correct_status ready (F1); it agrees and states correct_status ready, D-R32-1 (b) (F1b); every
    D line held through a diagnosis review placed nowhere (F1c) - goes to a person, needs_review with approve and
    reject, in round 1 and in the answered round, whichever of the re-attack's five keys of the checker's diagnosis part
    is left out, exactly as in the complete answer and in a DX round of the same answers (as at b1ba3739); read through
    combine as studio.jobs reads it (form_reads first) and given the sections' reads alone, alike; no line given less
    review than the complete answer gives it. Where the sections themselves could not be read exactly, D-X-134 reads
    the round as before - nothing offers a code no read supports (Clarification 8's third bullet). The job path is
    tests/test_anesthesia_mode.py's GapNeverErasesAReadableReviewThroughTheJobTests. Synthetic values in the code
    shape, never coding advice."""

    @staticmethod
    def read(reader, checker, *, answered, folded=True, sections_read=True, reader_read=True):
        """combine of an anesthesia round's two answers - ``folded``: as studio.jobs reads them, form_reads first;
        else given the sections' reads alone, combine reading the same gaps itself."""
        if folded:
            sections_read, reader_read = result.form_reads(reader, checker, sections_read, reader_read)
        return result.combine(reader, checker, diagnoses=True, sections_read=sections_read, reader_read=reader_read,
                              anesthesia=True, answered=answered)

    @staticmethod
    def rows(combined):
        return {row['line']: row for row in combined['codes'] + combined['diagnoses']}

    def test_f1_f1b_f1c_the_disputed_diagnosis_goes_to_a_person_whichever_key_of_the_check_is_left_out(self):
        for dispute in DISPUTES:
            reader, checker = disputed_diagnosis_round(dispute)
            self.assertEqual(result.form_gaps(reader, checker), [])
            cuts = disputed_diagnosis_cuts(checker)
            for answered in (False, True):
                complete = self.rows(self.read(reader, checker, answered=answered))
                self.assertEqual((complete['D2']['status'], decisions.allowed_actions(complete['D2'], None, True)),
                                 ('needs_review', ['approve', 'reject']))
                for name, cut in cuts.items():
                    with self.subTest(dispute=dispute, cut=name, answered=answered):
                        gaps = result.form_gaps(reader, cut)
                        self.assertTrue(gaps)
                        self.assertTrue(all(gap.answer == 'checker' and gap.part in ('diagnosis_reviews',
                                                                                     'missed_diagnoses')
                                            for gap in gaps))
                        combined = self.read(reader, cut, answered=answered)
                        self.assertEqual(combined, self.read(reader, cut, answered=answered, folded=False))
                        rows = self.rows(combined)
                        # the eighth repair kept D2 not_supported here, with no action a member could record
                        self.assertEqual((rows['D2']['status'], decisions.allowed_actions(rows['D2'], None, True)),
                                         ('needs_review', ['approve', 'reject']))
                        self.assertEqual(rows['D2']['status'],
                                         self.rows(result.combine(reader, cut, diagnoses=True))['D2']['status'])
                        # every line no less review than the complete answer gives it; none ready; the gaps named
                        for label, row in rows.items():
                            self.assertIn(row['status'], MissingKeyTests.TOWARD[complete[label]['status']], label)
                        self.assertNotIn('ready', [row['status'] for row in rows.values()])
                        self.assertEqual(combined['problems'][-len(gaps):], [gap.text for gap in gaps])
                        self.assertTrue(all(row['studio_reason'] == result.SECTIONS_UNREAD
                                            for row in combined['diagnoses']))

    def test_the_check_confirming_d2_not_supported_keeps_it_so_whichever_key_is_left_out(self):
        # the control: the complete, placed review agrees exactly - D2 stays not_supported, gap or none; nothing offers
        # a code no read supports
        reader, checker = disputed_diagnosis_round(None)
        for name, cut in (('complete', checker), *disputed_diagnosis_cuts(checker).items()):
            for answered in (False, True):
                with self.subTest(cut=name, answered=answered):
                    rows = self.rows(self.read(reader, cut, answered=answered))
                    self.assertEqual((rows['D2']['status'], decisions.allowed_actions(rows['D2'], None, True)),
                                     ('not_supported', []))

    def test_where_the_sections_could_not_be_read_d_x_134_reads_the_round_as_before(self):
        # the sections themselves unread: the reader's own read exactly, its ruling stands - D2 not_supported, gap or
        # none, whatever the check says (D-X-134 as before; Clarification 8's third bullet) -; the reader's the one
        # unread, D2 is what the round reads (needs_review, the dispute counting)
        for dispute in DISPUTES:
            reader, checker = disputed_diagnosis_round(dispute)
            for name, cut in (('complete', checker), *disputed_diagnosis_cuts(checker).items()):
                for answered in (False, True):
                    with self.subTest(dispute=dispute, cut=name, answered=answered):
                        for folded in (True, False):
                            rows = self.rows(self.read(reader, cut, answered=answered, folded=folded,
                                                       sections_read=False, reader_read=True))
                            self.assertEqual(rows['D2']['status'], 'not_supported')
                            rows = self.rows(self.read(reader, cut, answered=answered, folded=folded,
                                                       sections_read=False, reader_read=False))
                            self.assertEqual(rows['D2']['status'], 'needs_review')

    def test_a_gap_of_the_reader_s_reads_as_the_eighth_repair_built_it(self):
        # the reader's diagnosis part with a gap: the reader's ruling is the unread read's, so D2 is what the round
        # reads - as built (D-X-134's branch for a read that is not exact), whatever reads it was given
        for dispute in (*DISPUTES, None):
            reader, checker = disputed_diagnosis_round(dispute)
            cut = json.loads(json.dumps(reader))
            del cut['diagnoses'][1]['reason']
            for reads in itertools.product((True, False), repeat=2):
                self.assertEqual(result.form_reads(cut, checker, *reads), (False, False))
            rows = self.rows(self.read(cut, checker, answered=False))
            self.assertEqual(rows['D2']['status'], 'not_supported' if dispute is None else 'needs_review', dispute)


class BlockKeyTests(SimpleTestCase):
    """S2's ninth repair, R9-4 (the lead's D1103; the rulings' Clarification 8): in an anesthesia round each line's
    anesthesia block key is required like every other key of the form - present, null still no block. The ninth
    re-attack's probe W2 (verify-r9/test_r9_probe.py) kept as a regression test: a time line's block written under
    another key, or left out - and a missed code's - is a gap, named in the problems in place of an 'as written: null'
    line for that line (it wrote nothing), the round-wide hold of Clarification 7 applying - no line ready, and the
    time line, whose waiting would rest on the key left out, to a person (R9-2, a known limit) -; a block present as
    null reads as before (no gap, the unread block's rule and its 'as written: null' line), and so does a block present
    that cannot be read, its kind written under another key (S2-CLIN-1, its 'as written' line); a DX round reads none of
    it. Synthetic values in the code shape, never coding advice."""

    MISSED_BLOCK = {'code': BLOCK, 'units': 1, 'modifiers': [], 'status': 'ready', 'reason': 'Synthetic.',
                    'evidence': [{'quote': 'removed by cold snare', 'page': 1}], 'question_ids': [],
                    'diagnosis_pointers': [], 'anesthesia': f.anesthesia('separate', segments=(), minutes=None,
                                                                         mode='peripheral_block')}

    @staticmethod
    def rows(combined):
        return {row['line']: row for row in combined['codes'] + combined['diagnoses']}

    @staticmethod
    def changed(answer, change):
        out = json.loads(json.dumps(answer))
        change(out)
        return out

    def test_w2_a_time_line_s_block_written_under_another_key_or_left_out_is_a_named_gap(self):
        reader, checker = disputed_diagnosis_round(None)
        gap = result.GAP_KEY.format(answer="coding review's", key='anesthesia', where=' in codes item 1')
        renamed = self.changed(reader, lambda out: out['codes'][0].update(
            anesthesia_details=out['codes'][0].pop('anesthesia')))
        left_out = self.changed(reader, lambda out: out['codes'][0].pop('anesthesia'))
        for answered in (False, True):
            complete = self.rows(result.combine(reader, checker, diagnoses=True, anesthesia=True, answered=answered,
                                                sections_read=True, reader_read=True))
            self.assertEqual(complete['L1']['status'], 'needs_review' if answered else 'needs_answer')
            self.assertEqual(complete['L2']['status'], 'ready')
            for name, cut in (('renamed', renamed), ('left out', left_out)):
                with self.subTest(cut=name, answered=answered):
                    found = [(item.answer, item.part, item.text) for item in result.form_gaps(cut, checker)]
                    self.assertEqual(found, [('reader', 'codes', gap)])
                    combined = result.combine(cut, checker, diagnoses=True, anesthesia=True, answered=answered,
                                              sections_read=True, reader_read=True)
                    rows = self.rows(combined)
                    # what was read: the gap named, no 'as written: null' line for a line that wrote nothing
                    self.assertEqual(combined['problems'], ['The record is not signed.', gap])
                    # S8's repair, L4-1 (the lead's D1176 (2); amended on purpose): in round 1 L1's own QK rests on
                    # the direction facts, so the floor holds it waiting whatever its block key - R9-2's known limit
                    # (its waiting resting on the key left out) closed for a line carrying a pricing modifier
                    self.assertEqual((rows['L1']['status'], rows['L1']['studio_reason'], rows['L1']['anesthesia']),
                                     ('needs_review', result.HELD_WHILE_AGREEING, None) if answered
                                     else ('needs_answer', result.ANESTHESIA_UNREAD, None))
                    # the round held: no line ready, the ready one with CPT Studio's reason for the gap
                    self.assertNotIn('ready', [row['status'] for row in rows.values()])
                    self.assertEqual((rows['L2']['status'], rows['L2']['studio_reason']),
                                     ('needs_review', result.ANSWER_PART_UNREAD))
                    # a DX round of the same answers reads none of it
                    dx = result.combine(cut, checker, diagnoses=True, answered=answered)
                    self.assertFalse([text for text in dx['problems'] if 'final answer as written' in text])
                    self.assertEqual(self.rows(dx)['L2']['status'], 'ready')

    def test_a_missed_code_s_block_left_out_is_a_named_gap(self):
        reader, base = disputed_diagnosis_round(None)
        checker = {**base, 'missed_codes': [self.MISSED_BLOCK]}
        cut = self.changed(checker, lambda out: out['missed_codes'][0].pop('anesthesia'))
        gap = result.GAP_KEY.format(answer="second check's", key='anesthesia', where=' in missed_codes item 1')
        self.assertEqual(result.form_gaps(reader, checker), [])
        self.assertEqual([(found.answer, found.part, found.text) for found in result.form_gaps(reader, cut)],
                         [('checker', 'missed_codes', gap)])
        for answered in (False, True):
            with self.subTest(answered=answered):
                combined = result.combine(reader, cut, diagnoses=True, anesthesia=True, answered=answered,
                                          sections_read=True, reader_read=True)
                rows = self.rows(combined)
                self.assertEqual(combined['problems'], ['The record is not signed.', gap])
                self.assertEqual((rows['M1']['status'], rows['M1']['studio_reason'], rows['M1']['anesthesia']),
                                 ('needs_review', result.ANESTHESIA_UNREAD, None))
                self.assertNotIn('ready', [row['status'] for row in rows.values()])

    def test_a_block_present_as_null_reads_as_before_and_one_leaving_out_its_kind_is_a_named_gap(self):
        # S2's eleventh repair, R11-3 (the lead's D1108, the rulings' Clarification 10; amended on purpose - this test
        # read both blocks as before, no gap and no hold): a block written with its kind under another key leaves its
        # "kind" field out, and a block field left out is a named gap now (Clarification 7) - the round held beside the
        # unread block's rule; null is no block, as before
        reader, checker = disputed_diagnosis_round(None)
        renamed_kind = {key if key != 'kind' else 'type': value
                        for key, value in reader['codes'][0]['anesthesia'].items()}
        for name, value in (('null', None), ('its kind under another key', renamed_kind)):
            cut = self.changed(reader, lambda out: out['codes'][0].update(anesthesia=value))
            gaps = [] if value is None else [result.GAP_KEY.format(answer="coding review's", key='kind',
                                                                   where=' in codes item 1, anesthesia')]
            self.assertEqual([found.text for found in result.form_gaps(cut, checker)], gaps)
            for answered in (False, True):
                with self.subTest(block=name, answered=answered):
                    combined = result.combine(cut, checker, diagnoses=True, anesthesia=True, answered=answered,
                                              sections_read=True, reader_read=True)
                    rows = self.rows(combined)
                    # the unread block's rule (S2-CLIN-1), its line kept as written - and its gap beside it, holding
                    # the round, where the block leaves its kind out
                    self.assertEqual(combined['problems'], [
                        'The record is not signed.',
                        f'L1 {TIME} anesthesia details as written: {json.dumps(value, ensure_ascii=False)}'] + gaps)
                    # S8's repair, L4-1 (the lead's D1176 (2); amended on purpose): in round 1 L1's own QK rests on
                    # the direction facts, so the floor holds it waiting whatever its block
                    self.assertEqual((rows['L1']['status'], rows['L1']['anesthesia']),
                                     ('needs_review' if answered else 'needs_answer', None))
                    self.assertEqual((rows['L2']['status'], rows['L2'].get('studio_reason')),
                                     ('needs_review', result.ANSWER_PART_UNREAD) if gaps else ('ready', None))


class ListRequiredTests(SimpleTestCase):
    """S2's ninth repair, R9-5 (the lead's D1103; the rulings' Clarification 8): in an anesthesia round a value that is
    neither a list nor null where the form gives a list of objects is a gap of its own (GAP_LIST), named where it
    stands and never walked as a list of one. The ninth re-attack's probe X (verify-r9/test_r9_probe.py) kept as a
    regression test - a line's quote list written as a single object, which _evidence reads as no quote at all, was
    read by the gap walk as a list of one: no gap, the line ready with its quote dropped -; then each place of either
    form that gives a list of objects, its value written as a single object in turn: one gap, at that place, the round
    held, a gap of the diagnosis part read as unread sections are; what the readers make of such a value is what
    form_gaps says (a single diagnosis, diagnosis review or question read as a list of one, a single quote as none, the
    codes, reviews or missed codes Unreadable); null there reads as before, and a DX round reads none of it. Synthetic
    values in the code shape, never coding advice."""

    @staticmethod
    def place(path):
        """``path`` as a gap names it: "codes item 2, evidence"."""
        parts = []
        for step in path:
            if isinstance(step, int):
                parts[-1] = f'{parts[-1]} item {step + 1}'
            else:
                parts.append(step)
        return ', '.join(parts)

    @staticmethod
    def at(answer, path):
        for step in path:
            answer = answer[step]
        return answer

    def test_x_a_quote_list_written_as_one_object_is_a_named_gap(self):
        reader, checker = disputed_diagnosis_round(None)
        quote = {'quote': 'qualifying circumstance documented', 'page': 2}
        single = MissingKeyTests.set_at(reader, ('codes', 1, 'evidence'), quote)
        listed = MissingKeyTests.set_at(reader, ('codes', 1, 'evidence'), [quote])
        gap = result.GAP_LIST.format(answer="coding review's", where='codes item 2, evidence')
        self.assertEqual([(found.answer, found.part, found.text) for found in result.form_gaps(single, checker)],
                         [('reader', 'codes', gap)])
        self.assertEqual(result.form_gaps(listed, checker), [])
        for answered in (False, True):
            with self.subTest(answered=answered):
                combined = result.combine(single, checker, diagnoses=True, anesthesia=True, answered=answered,
                                          sections_read=True, reader_read=True)
                (row,) = [row for row in combined['codes'] if row['line'] == 'L2']
                # read as no quote at all (_evidence), and so named, the line no longer ready
                self.assertEqual((row['evidence'], row['status'], row['studio_reason']),
                                 ([], 'needs_review', result.ANSWER_PART_UNREAD))
                self.assertEqual(combined['problems'][-1], gap)
                self.assertNotIn('ready', [row['status'] for row in combined['codes'] + combined['diagnoses']])
                # written as a list it reads as before: the quote kept, the line ready
                (kept,) = [row for row in result.combine(listed, checker, diagnoses=True, anesthesia=True,
                                                         answered=answered, sections_read=True,
                                                         reader_read=True)['codes'] if row['line'] == 'L2']
                self.assertEqual((kept['evidence'], kept['status']), ([quote], 'ready'))

    def test_each_list_of_objects_written_as_one_object_is_a_gap_where_it_stands(self):
        reader, checker = MissingKeyTests.answers()
        reached = set()
        for role, answer in (('reader', reader), ('checker', checker)):
            for path, shape, keys in MissingKeyTests.paths(role, answer):
                if not (isinstance(shape, list) and shape and isinstance(shape[0], dict)):
                    continue
                reached.add((role, keys[-1]))
                single = MissingKeyTests.set_at(answer, path, self.at(answer, path)[0])
                nulled = MissingKeyTests.set_at(answer, path, None)
                pair = (single, checker) if role == 'reader' else (reader, single)
                with self.subTest(path=(role, *path)):
                    gap = result.GAP_LIST.format(answer="coding review's" if role == 'reader' else "second check's",
                                                 where=self.place(path))
                    self.assertEqual([(found.answer, found.part, found.text) for found in result.form_gaps(*pair)],
                                     [(role, path[0], gap)])
                    self.assertEqual(result.form_gaps(*((nulled, checker) if role == 'reader' else (reader, nulled))),
                                     [])
                    if path in (('codes',), ('reviews',), ('missed_codes',)):
                        # the readers' own reading: the answer cannot be shown (read_reader, read_checker)
                        with self.assertRaises(result.Unreadable):
                            result.read_reader(single) if role == 'reader' else result.read_checker(single)
                        continue
                    for answered in (False, True):
                        combined = result.combine(*pair, diagnoses=True, anesthesia=True, answered=answered,
                                                  sections_read=True, reader_read=True)
                        rows = {row['line']: row for row in combined['codes'] + combined['diagnoses']}
                        self.assertNotIn('ready', [row['status'] for row in rows.values()])
                        self.assertEqual(combined['problems'][-1], gap)
                        if path[0] in ('diagnoses', 'diagnosis_reviews', 'missed_diagnoses'):
                            self.assertTrue(all(row['studio_reason'] == result.SECTIONS_UNREAD
                                                for row in combined['diagnoses']))
                        # what the readers make of it, as form_gaps says: a quote as none, a diagnosis or a question
                        # as a list of one
                        if path[-1] == 'evidence' and path[0] in ('codes', 'missed_codes', 'diagnoses',
                                                                   'missed_diagnoses'):
                            letter = {'codes': 'L', 'missed_codes': 'M', 'diagnoses': 'D', 'missed_diagnoses': 'E'}
                            self.assertEqual(rows[f'{letter[path[0]]}{path[1] + 1}']['evidence'], [])
                        elif path in (('diagnoses',), ('missed_diagnoses',)):
                            letter = 'D' if path == ('diagnoses',) else 'E'
                            self.assertEqual(sorted(label for label in rows if label[0] == letter), [f'{letter}1'])
                        elif path == ('questions',):
                            self.assertIn(self.at(answer, path)[0]['question'],
                                          [question['text'] for question in combined['questions']])
                    # a DX round of the same answers reads none of it
                    dx = result.combine(*pair, diagnoses=True)
                    self.assertFalse([text for text in dx['problems'] if 'final answer as written' in text])
        # every list of objects of both forms was reached: a line's quotes, each diagnosis list, both questions lists
        self.assertEqual(reached, {('reader', 'codes'), ('reader', 'evidence'), ('reader', 'diagnoses'),
                                   ('reader', 'questions'), ('checker', 'reviews'), ('checker', 'evidence'),
                                   ('checker', 'missed_codes'), ('checker', 'diagnosis_reviews'),
                                   ('checker', 'missed_diagnoses'), ('checker', 'questions')})


class SectionsReadPastTheGapsTests(SimpleTestCase):
    """S2's tenth repair, R10-1 (the lead's D1105; the rulings' Clarification 9): in an anesthesia round whether the
    diagnosis sections (and the reader's own) were read exactly is read past the gaps. The tenth re-attack's probe
    (verify-r10/test_r10_sections.py) kept as a regression test: a checker's reply written as a coder writes it - every
    review, missed code and missed diagnosis under its own marker, for the COMPLETE answer (written_whole) - whose final
    answer renames, leaves out or writes as no list its missed diagnoses or its missed codes, or leaves out or renames
    E1's code, names in its analysis a line the gap took away. That marker is the gap's, never an unplaced marker
    (gap_lines, _taken_place), so the sections read exactly past it (round_reads: studio.jobs' reading) and a gap of the
    checker's alone reads as Clarification 8 says: D2, a reader's not_supported diagnosis that a complete, placed review
    disputes (F1, F1b), goes to a person with approve and reject, in round 1 and in the answered round, no line given
    less review than the complete answer gives it; the citations take the same reading. A marker naming a line no gap
    took, one repeated or one out of the instructions' order still leaves the sections unread (D-X-83; D-X-134 keeps D2
    not_supported, as before), and so does a list present and empty or null, or an E1 whose code is null or another
    code; a DX round of the same replies reads them as before. Synthetic values in the code shape, never coding
    advice."""

    @staticmethod
    def read(reader_message, checker_message, *, answered):
        """The round as studio.jobs reads an anesthesia round (round_reads, then combine): (combined, its reads)."""
        reader, checker = result.read_reader(reader_message), result.read_checker(checker_message)
        reads = result.round_reads(reader_message, checker_message, reader, checker, anesthesia=True)
        return result.combine(reader, checker, diagnoses=True, sections_read=reads[0], reader_read=reads[1],
                              anesthesia=True, answered=answered), reads

    @staticmethod
    def rows(combined):
        return {row['line']: row for row in combined['codes'] + combined['diagnoses']}

    @staticmethod
    def sections(checker):
        """The checker's analysis blocks as tests.support.rounds writes them for ``checker`` (its complete answer)."""
        return list(r.dx_checker_message(checker)['content'][1:-1])

    @staticmethod
    def place_of(blocks, marker):
        return next(number for number, block in enumerate(blocks) if block['text'].strip() == marker)

    def test_r10_1_a_marker_of_a_line_the_gap_took_is_the_gap_s_and_d2_goes_to_a_person(self):
        seen = set()
        for dispute in ('F1', 'F1b'):
            reader, base = disputed_diagnosis_round(dispute)
            for checker in (base, with_missed_code(base)):
                for answered in (False, True):
                    complete, reads = self.read(*written_whole(reader, checker), answered=answered)
                    self.assertEqual(reads, (True, True))
                    whole = self.rows(complete)
                    self.assertEqual((whole['D2']['status'], decisions.allowed_actions(whole['D2'], None, True)),
                                     ('needs_review', ['approve', 'reject']))
                    for name, cut in marker_cuts(checker).items():
                        with self.subTest(dispute=dispute, missed_code=bool(checker.get('missed_codes')), cut=name,
                                          answered=answered):
                            seen.add(name)
                            reader_message, checker_message = written_whole(reader, checker, cut_checker=cut)
                            parsed = result.read_reader(reader_message), result.read_checker(checker_message)
                            taken = result.gap_lines(*parsed)
                            # the class the tenth re-attack found: the reply's own marker names the line the gap took,
                            # so read without the gaps its sections cannot be read exactly - the ninth repair's reading
                            self.assertIs(result.diagnosis_sections_read(reader_message, checker_message), False)
                            self.assertIs(result.diagnosis_sections_read(reader_message, checker_message, taken=taken),
                                          True)
                            self.assertIs(result.reader_sections_read(reader_message, taken=taken), True)
                            gaps = result.form_gaps(*parsed)
                            self.assertTrue(gaps)
                            self.assertTrue(all(gap.answer == 'checker' for gap in gaps))
                            diagnosis_part = any(gap.part in ('diagnoses', 'diagnosis_reviews', 'missed_diagnoses')
                                                 for gap in gaps)
                            combined, reads = self.read(reader_message, checker_message, answered=answered)
                            # a gap in the diagnosis part read as Clarification 8 says (form_reads); one in the code
                            # part leaves the diagnoses read in full
                            self.assertEqual(reads, (False, False) if diagnosis_part else (True, True))
                            rows = self.rows(combined)
                            # the ninth repair kept D2 not_supported here, with no action a member could record
                            self.assertEqual((rows['D2']['status'], decisions.allowed_actions(rows['D2'], None, True)),
                                             ('needs_review', ['approve', 'reject']))
                            for label, row in rows.items():  # no line less review than the complete answer gives it
                                if label in whole:
                                    self.assertIn(row['status'], MissingKeyTests.TOWARD[whole[label]['status']], label)
                            self.assertNotIn('ready', [row['status'] for row in rows.values()])
                            self.assertEqual(combined['problems'][-len(gaps):], [gap.text for gap in gaps])
                            # a DX round of the same replies reads them as before: the marker unplaced, the sections
                            # unread (the round's own reading, never past a gap)
                            self.assertEqual(result.round_reads(reader_message, checker_message, *parsed,
                                                                anesthesia=False),
                                             (False, result.reader_sections_read(reader_message)))
        self.assertEqual(seen, set(MARKER_CUTS))

    def test_gap_lines_takes_only_what_a_named_gap_took(self):
        reader, base = disputed_diagnosis_round('F1')
        checker = with_missed_code(base)
        nothing = result.GapLines(frozenset(), frozenset())
        self.assertEqual(result.gap_lines(reader, checker), nothing)
        expected = {'missed_diagnoses renamed': ('E', None), 'missed_diagnoses left out': ('E', None),
                    'missed_diagnoses written as text': ('E', None), 'missed_diagnoses written as a number': ('E', None),
                    'E1 code left out': (None, 'E1'), 'E1 code renamed': (None, 'E1'),
                    'missed_codes renamed': ('M', None), 'missed_codes left out': ('M', None)}
        for name, cut in marker_cuts(checker).items():
            with self.subTest(cut=name):
                letter, label = expected[name]
                taken = result.gap_lines(reader, cut)
                self.assertEqual(taken, result.GapLines(frozenset({letter} - {None}), frozenset({label} - {None})))
                # each taken where a gap is named: the whole list's, or that item's
                where = {'E': 'missed_diagnoses', 'M': 'missed_codes'}.get(letter)
                texts = [gap.text for gap in result.form_gaps(reader, cut)]
                if where is not None:
                    self.assertTrue(any(text in (result.GAP_KEY.format(answer="second check's", key=where, where=''),
                                                 result.GAP_LIST.format(answer="second check's", where=where))
                                        for text in texts), texts)
                else:
                    self.assertIn(result.GAP_KEY.format(answer="second check's", key='code',
                                                        where=' in missed_diagnoses item 1'), texts)
                self.assertTrue(taken.takes(label or f'{letter}1'))
                self.assertFalse(taken.takes('D1') or taken.takes('L1'))
        # the reader's diagnoses by the same rules: its list left out or written as no list, an item that is no object,
        # an item whose code is left out
        for change, want in (
                (lambda answer: answer.pop('diagnoses'), result.GapLines(frozenset('D'), frozenset())),
                (lambda answer: answer.update(diagnoses='K63.5'), result.GapLines(frozenset('D'), frozenset())),
                (lambda answer: answer['diagnoses'].__setitem__(1, 'K63.5'), result.GapLines(frozenset(),
                                                                                             frozenset({'D2'}))),
                (lambda answer: answer['diagnoses'][1].pop('code'), result.GapLines(frozenset(), frozenset({'D2'})))):
            changed = json.loads(json.dumps(reader))
            change(changed)
            self.assertEqual(result.gap_lines(changed, checker), want)
        # no gap takes nothing: a list present and empty or null, a code written as null or naming another code
        for change in (lambda answer: answer.update(missed_diagnoses=[]),
                       lambda answer: answer.update(missed_diagnoses=None),
                       lambda answer: answer.update(missed_codes=[]), lambda answer: answer.update(missed_codes=None),
                       lambda answer: answer['missed_diagnoses'][0].update(code=None),
                       lambda answer: answer['missed_diagnoses'][0].update(code='K59.00')):
            changed = json.loads(json.dumps(checker))
            change(changed)
            self.assertEqual(result.form_gaps(reader, changed), [])
            self.assertEqual(result.gap_lines(reader, changed), nothing)

    def test_a_marker_no_gap_took_still_leaves_the_sections_unread_as_before(self):
        reader, base = disputed_diagnosis_round('F1')
        checker = with_missed_code(base)
        renamed = marker_cuts(checker)['missed_diagnoses renamed']
        blocks = self.sections(checker)
        at_e1 = self.place_of(blocks, 'DXMISSED E1 K57.30')
        at_d1 = self.place_of(blocks, 'DXREVIEW D1 Z12.11')
        quote = blocks[at_e1 + 1]
        cases = {
            # the gap's own marker beside a marker naming a line no gap took (D7 is no listed line)
            'a marker no gap took': (renamed, blocks[:at_e1] + [f.text_block('\nDXREVIEW D7 K63.5\n'), quote]
                                     + blocks[at_e1:]),
            # the gap's marker written twice, or before the diagnosis reviews (out of the instructions' order)
            "the gap's marker repeated": (renamed, blocks[:at_e1 + 2] + blocks[at_e1:at_e1 + 2] + blocks[at_e1 + 2:]),
            "the gap's marker out of order": (renamed, blocks[:at_d1] + blocks[at_e1:at_e1 + 2] + blocks[at_d1:at_e1]
                                              + blocks[at_e1 + 2:]),
        }
        # and no gap at all: the reply names E1, its final answer lists nothing there, or lists E1 with no code or
        # another code - no named gap took E1, so its marker stays unplaced
        for name, change in (('missed diagnoses present and empty', lambda c: c.update(missed_diagnoses=[])),
                             ('missed diagnoses null', lambda c: c.update(missed_diagnoses=None)),
                             ("E1's code null", lambda c: c['missed_diagnoses'][0].update(code=None)),
                             ('E1 listed with another code', lambda c: c['missed_diagnoses'][0].update(code='K59.00'))):
            changed = json.loads(json.dumps(checker))
            change(changed)
            cases[name] = (changed, blocks)
        for name, (final, sections) in cases.items():
            for answered in (False, True):
                with self.subTest(case=name, answered=answered):
                    reader_message = r.dx_reader_message(reader)
                    checker_message = r.dx_checker_message(final, sections=sections)
                    parsed = result.read_reader(reader_message), result.read_checker(checker_message)
                    self.assertIs(result.diagnosis_sections_read(reader_message, checker_message,
                                                                 taken=result.gap_lines(*parsed)), False)
                    combined, reads = self.read(reader_message, checker_message, answered=answered)
                    self.assertEqual(reads, (False, True))  # D-X-134: the reader's own read exactly, its ruling stands
                    rows = self.rows(combined)
                    self.assertEqual((rows['D2']['status'], decisions.allowed_actions(rows['D2'], None, True)),
                                     ('not_supported', []))
                    self.assertTrue(all(row['studio_reason'] == result.SECTIONS_UNREAD for row in combined['diagnoses']))

    def test_the_citations_take_the_same_reading(self):
        reader, base = disputed_diagnosis_round('F1')
        checker = with_missed_code(base)
        complete = result.citations(*written_whole(reader, checker), diagnoses=True)
        self.assertTrue({'D1', 'D2', 'E1', 'M1'} <= set(complete))
        for name, cut in marker_cuts(checker).items():
            with self.subTest(cut=name):
                reader_message, checker_message = written_whole(reader, checker, cut_checker=cut)
                parsed = result.read_reader(reader_message), result.read_checker(checker_message)
                reads = result.round_reads(reader_message, checker_message, *parsed, anesthesia=True)
                cited = result.citations(reader_message, checker_message, diagnoses=True, form_read=reads[0],
                                         taken=result.gap_lines(*parsed))
                if name.startswith('missed_codes'):
                    # the code part's gap: the diagnosis sections read exactly past it, every D and E quote filed as in
                    # the complete answer, the taken M1's section citing under the document; nothing lost
                    self.assertEqual({key: value for key, value in cited.items() if key[0] in 'DE'},
                                     {key: value for key, value in complete.items() if key[0] in 'DE'})
                    self.assertNotIn('M1', cited)
                    self.assertEqual(cited[result.DOCUMENT_KEY][-len(complete['M1']):], complete['M1'])
                else:  # a gap in the diagnosis part: no quote under a D or E line, as the eighth repair built it
                    self.assertEqual([key for key in cited if key[0] in 'DE'], [])
                self.assertEqual(sorted(json.dumps(item, sort_keys=True) for items in cited.values() for item in items),
                                 sorted(json.dumps(item, sort_keys=True) for items in complete.values()
                                        for item in items))
                # read without the gaps - the ninth repair's citations - no D or E quote was filed even there
                self.assertEqual([key for key in result.citations(reader_message, checker_message, diagnoses=True,
                                                                  form_read=reads[0]) if key[0] in 'DE'], [])


class ShapeGapTests(SimpleTestCase):
    """S2's tenth repair, R10-2 (the lead's D1105; the rulings' Clarification 9): in an anesthesia round every value
    present in a shape the form does not give its key is a named gap, as a missing key is - the round-wide hold of
    Clarification 7 applying -, and null still means nothing there. The tenth re-attack's probes kept as regression
    tests (verify-r10/test_r10_scalar.py, test_r10_strings.py): L5's review - it agrees and states correct_status ready
    of L5's very code (D-R32-1 (b)) - with its correct_code written as ["01922"], {"value": "01922"} or 1922 (an
    anesthesia code's leading zero cannot be written in a number), its correct_status as a list or an object, D4's
    diagnosis review alike; L2's review with its correct_modifiers written as "QK"; and the strings probe's other
    lists of words written as one value. Each is a named gap, no line ready; what a review states so written states
    nothing, as the key left out does - never another value -, so L5 and D4 go to a person where the correct code is
    so written (as with it left out) and stay not_supported where the correct status is (Clarification 8's third
    bullet, as with it left out). Then every value of either form, written in each other shape in turn: one gap where
    it stands, the round held, no line less review than the complete answer (the one exception that third bullet), the
    round's statuses those of the same answer with that key left out; null there no gap; a DX round reads none of it.
    Synthetic values in the code shape, never coding advice."""

    @staticmethod
    def place(path):
        return ListRequiredTests.place(path)

    @staticmethod
    def read(reader, checker, *, answered, jobs=False):
        """combine of an anesthesia round's two answers - read with its sections read exactly, or with ``jobs`` as
        studio.jobs reads it (round_reads), its replies written for the complete answers (written_whole)."""
        reads = (True, True)
        if jobs:
            whole_reader, whole_checker = MissingKeyTests.answers()
            reads = MissingKeyTests.jobs_reads(whole_reader, whole_checker, reader, checker)
        return result.combine(reader, checker, diagnoses=True, anesthesia=True, answered=answered,
                              sections_read=reads[0], reader_read=reads[1])

    def assert_held(self, combined, gaps, l2='needs_review'):
        """No line a member could approve as it stands, each code line with a reason, the gaps named last; L2 ``l2``
        (S8's repair, L4-1; amended on purpose: carrying QK, round 1's floor holds it waiting, and a gap moves no
        waiting line)."""
        rows = MissingKeyTests.statuses(combined)
        self.assertNotIn('ready', rows.values())
        self.assertEqual((rows['L2'], rows['D1']), (l2, 'needs_review'))  # the two ready lines, held
        self.assertTrue(all(row.get('studio_reason') for row in combined['codes']))
        self.assertEqual(combined['problems'][-len(gaps):], [gap.text for gap in gaps])

    def test_r10_2_the_lens_s_scalars_are_named_gaps_read_as_the_key_left_out(self):
        reader, checker = MissingKeyTests.answers()
        number = next(index for index, item in enumerate(checker['reviews']) if item['line'] == 'L5')
        dx_number = next(index for index, item in enumerate(checker['diagnosis_reviews']) if item['line'] == 'D4')
        code, dx_code = checker['reviews'][number]['correct_code'], checker['diagnosis_reviews'][dx_number]['correct_code']
        self.assertEqual((code, checker['reviews'][number]['correct_status']), (MissingKeyTests.STATED_READY, 'ready'))
        cases = {'correct_code as a list': ('correct_code', [code], [dx_code]),
                 'correct_code as an object': ('correct_code', {'value': code}, {'value': dx_code}),
                 'correct_code as a number': ('correct_code', int(code), None),
                 'correct_status as a list': ('correct_status', ['ready'], ['ready']),
                 'correct_status as an object': ('correct_status', {'value': 'ready'}, {'value': 'ready'})}
        for name, (key, written, dx_written) in cases.items():
            cut = MissingKeyTests.set_at(checker, ('reviews', number, key), written)
            left_out = MissingKeyTests.without(checker, ('reviews', number, key))
            where = [f'reviews item {number + 1}, {key}']
            if dx_written is not None:
                cut = MissingKeyTests.set_at(cut, ('diagnosis_reviews', dx_number, key), dx_written)
                left_out = MissingKeyTests.without(left_out, ('diagnosis_reviews', dx_number, key))
                where.append(f'diagnosis_reviews item {dx_number + 1}, {key}')
            gaps = result.form_gaps(reader, cut)
            self.assertEqual([(gap.answer, gap.text) for gap in gaps],
                             [('checker', result.GAP_TEXT.format(answer="second check's", where=place))
                              for place in where], name)
            for answered, jobs in itertools.product((False, True), repeat=2):
                with self.subTest(case=name, answered=answered, jobs=jobs):
                    combined = self.read(reader, cut, answered=answered, jobs=jobs)
                    self.assert_held(combined, gaps)
                    rows = {row['line']: row for row in combined['codes'] + combined['diagnoses']}
                    # read as the key left out: never another value
                    self.assertEqual(MissingKeyTests.statuses(combined),
                                     MissingKeyTests.statuses(self.read(reader, left_out, answered=answered, jobs=jobs)))
                    if key == 'correct_code':  # D-R32-1 (b) stands: one read supports that very code - to a person
                        self.assertEqual((rows['L5']['status'], decisions.allowed_actions(rows['L5'], None, True)),
                                         ('needs_review', ['approve', 'reject']))
                        self.assertEqual(rows['D4']['status'], 'needs_review')
                    else:  # the only sign of support so written: Clarification 8's third bullet, as with it left out
                        self.assertEqual((rows['L5']['status'], rows['D4']['status']),
                                         ('not_supported', 'not_supported'))
            # a DX round of the same answers reads none of it: no gap, L2 ready as before
            dx = result.combine(reader, cut, diagnoses=True, sections_read=True, reader_read=True)
            self.assertFalse([text for text in dx['problems'] if 'final answer as written' in text])
            self.assertEqual(MissingKeyTests.statuses(dx)['L2'], 'ready')

    def test_r10_2_the_lens_s_lists_of_words_written_as_one_value_are_named_gaps(self):
        reader, checker = MissingKeyTests.answers()
        number = next(index for index, item in enumerate(checker['reviews']) if item['line'] == 'L2')
        base = MissingKeyTests.set_at(checker, ('reviews', number, 'correct_modifiers'), ['QK'])
        reader_base = MissingKeyTests.set_at(reader, ('codes', 1, 'modifiers'), ['QK'])
        self.assertEqual(result.form_gaps(reader_base, base), [])
        whole = self.read(reader_base, base, answered=True)
        self.assertEqual(MissingKeyTests.statuses(whole)['L2'], 'ready')
        cases = (('checker', ('reviews', number, 'correct_modifiers'), 'QK'),
                 ('checker', ('reviews', number, 'correct_diagnosis_pointers'), 'D1'),
                 ('checker', ('reviews', number, 'question_ids'), 'C1'),
                 ('reader', ('codes', 1, 'diagnosis_pointers'), 'D1'), ('reader', ('codes', 1, 'question_ids'), 'Q9'),
                 ('reader', ('documentation_problems',), 'The record is not signed.'))
        for role, path, written in cases:
            pair = ((MissingKeyTests.set_at(reader_base, path, written), base) if role == 'reader'
                    else (reader_base, MissingKeyTests.set_at(base, path, written)))
            gaps = result.form_gaps(*pair)
            self.assertEqual([(gap.answer, gap.part, gap.text) for gap in gaps],
                             [(role, path[0], result.GAP_LIST.format(
                                 answer="coding review's" if role == 'reader' else "second check's",
                                 where=self.place(path)))])
            for answered in (False, True):
                with self.subTest(path=(role, *path), answered=answered):
                    self.assert_held(self.read(*pair, answered=answered), gaps,
                                     l2='needs_review' if answered else 'needs_answer')  # S8's repair, L4-1
            dx = result.combine(*pair, diagnoses=True, sections_read=True, reader_read=True)
            self.assertFalse([text for text in dx['problems'] if 'final answer as written' in text])

    @staticmethod
    def other_shapes(shape, value):
        """[(name, a value of ``value``'s key in a shape the form does not give it)] for the form's ``shape``."""
        if isinstance(shape, list) and shape and isinstance(shape[0], dict):
            return [('text', 'x'), ('a number', 7)]
        if isinstance(shape, list):
            return [('one value', value[0] if value else 'x'), ('a number', 7), ('an object', {'items': value})]
        if isinstance(shape, dict):  # a line's block
            return [('text', 'MAC 08:02-08:29'), ('a list', [value]), ('a number', 27)]
        if type(shape) is int:
            return [('text of digits', '1'), ('a list', [1]), ('a fraction', 1.5), ('a boolean', True)]
        return [('a list', [value]), ('an object', {'value': value}), ('a number', 1922), ('a boolean', True)]

    def test_every_value_of_either_form_in_another_shape_is_a_gap_where_it_stands(self):
        reader, checker = MissingKeyTests.answers()
        complete = {answered: MissingKeyTests.statuses(self.read(reader, checker, answered=answered))
                    for answered in (False, True)}
        reached, limits = set(), set()
        third_bullet = {('checker', 'reviews', 4, 'correct_status'): 'L5',
                        ('checker', 'diagnosis_reviews', 3, 'correct_status'): 'D4'}
        self.assertEqual({key: label for key, label in third_bullet.items()},
                         MissingKeyTests.only_sign(reader, checker))
        for role, answer in (('reader', reader), ('checker', checker)):
            for path, shape, keys in MissingKeyTests.paths(role, answer):
                value = ListRequiredTests.at(answer, path)
                for name, written in self.other_shapes(shape, value):
                    changed = MissingKeyTests.set_at(answer, path, written)
                    pair = (changed, checker) if role == 'reader' else (reader, changed)
                    with self.subTest(path=(role, *path), shape=name):
                        try:  # each final answer alone, as the readers read it
                            result.read_reader(f.message([f.text_block(f.fenced(pair[0]))]))
                            result.read_checker(f.message([f.text_block(f.fenced(pair[1]))]))
                        except result.Unreadable:  # the answer cannot be shown: the round fails, as before
                            reached.add((role, keys, 'Unreadable'))
                            continue
                        reached.add((role, keys, 'gap'))
                        (gap,) = result.form_gaps(*pair)
                        kind = (result.GAP_LIST if isinstance(shape, list) else result.GAP_OBJECT
                                if isinstance(shape, dict) else result.GAP_NUMBER if type(shape) is int
                                else result.GAP_TEXT)
                        self.assertEqual((gap.answer, gap.part, gap.text),
                                         (role, path[0], kind.format(
                                             answer="coding review's" if role == 'reader' else "second check's",
                                             where=self.place(path))))
                        left_out = MissingKeyTests.without(answer, path)
                        gone = (left_out, checker) if role == 'reader' else (reader, left_out)
                        for answered in (False, True):
                            combined = self.read(*pair, answered=answered)
                            now = MissingKeyTests.statuses(combined)
                            self.assertNotIn('ready', now.values())
                            self.assertTrue(all(row.get('studio_reason') for row in combined['codes']))
                            self.assertEqual(combined['problems'][-1], gap.text)
                            # as a missing key is: the round's statuses those of the same answer with the key left out
                            self.assertEqual(now, MissingKeyTests.statuses(self.read(*gone, answered=answered)))
                            for label, status in now.items():  # and never less review than the complete answer
                                if label not in complete[answered] or status in MissingKeyTests.TOWARD[
                                        complete[answered][label]]:
                                    continue
                                self.assertEqual((third_bullet.get((role, *path)), status), (label, 'not_supported'))
                                limits.add((label, name))
                        # null there: nothing there, no gap (but where the answer cannot be shown without it)
                        nulled = MissingKeyTests.set_at(answer, path, None)
                        self.assertEqual(result.form_gaps(*((nulled, checker) if role == 'reader'
                                                            else (reader, nulled))), [])
                        # a DX round of the same answers reads none of it
                        dx = result.combine(*pair, diagnoses=True)
                        self.assertFalse([text for text in dx['problems'] if 'final answer as written' in text])
        # every key of both forms reached, each either a gap or an answer that cannot be shown; the third bullet met
        # where it stands, and nowhere else
        self.assertEqual({(role, keys) for role, keys, _how in reached},
                         {(role, keys) for role, answer in (('reader', reader), ('checker', checker))
                          for _path, _shape, keys in MissingKeyTests.paths(role, answer)})
        self.assertEqual({label for label, _name in limits}, {'L5', 'D4'})
        self.assertTrue(all(name in ('a list', 'an object', 'a number', 'a boolean') for _label, name in limits))

    def test_a_line_s_block_written_as_no_object_is_a_gap_beside_the_unread_block_s_rule(self):
        reader, checker = disputed_diagnosis_round(None)
        gap = result.GAP_OBJECT.format(answer="coding review's", where='codes item 2, anesthesia')
        for written in ('MAC 08:02-08:29', [f.anesthesia()], 27):
            changed = MissingKeyTests.set_at(reader, ('codes', 1, 'anesthesia'), written)
            self.assertEqual([found.text for found in result.form_gaps(changed, checker)], [gap])
            for answered in (False, True):
                with self.subTest(written=written, answered=answered):
                    combined = result.combine(changed, checker, diagnoses=True, anesthesia=True, answered=answered,
                                              sections_read=True, reader_read=True)
                    rows = {row['line']: row for row in combined['codes'] + combined['diagnoses']}
                    # the unread block's rule, its 'as written' line kept (the line wrote something), and the gap
                    self.assertEqual((rows['L2']['status'], rows['L2']['studio_reason'], rows['L2']['anesthesia']),
                                     ('needs_review', result.ANESTHESIA_UNREAD, None))
                    self.assertEqual(combined['problems'][-2:], [
                        f'L2 {QUALIFYING} anesthesia details as written: {json.dumps(written, ensure_ascii=False)}',
                        gap])
                    self.assertNotIn('ready', [row['status'] for row in rows.values()])
        # null and an object read as before: no gap
        for written in (None, {**f.anesthesia(), 'kind': 'block'}):
            self.assertEqual(result.form_gaps(MissingKeyTests.set_at(reader, ('codes', 1, 'anesthesia'), written),
                                              checker), [])


# S2's eleventh repair (the lead's D1108; the rulings' Clarification 10): the eleventh re-attack's answers
# (verify-r11/lens_common.py, test_r11_repro.py, test_r11_shift.py), read here and through the job path
# (tests/test_anesthesia_mode.py) - synthetic values in the code shape, never coding advice
MORE_MISSED = ('K62.1', 'K59.00')  # a second and a third missed diagnosis's codes (the first is K57.30)
# never less review than the complete answer: toward a person or the office's answer, never away (MissingKeyTests')
TOWARD = MissingKeyTests.TOWARD
BROKEN_LISTS = ('wrapped in one more list', 'one item whose code is the list of every code',
                'one text item naming every code', 'a leading item that is no object')


def with_missed_diagnoses(checker, count):
    """A copy of ``checker`` listing ``count`` missed diagnoses - its first (K57.30), then one of each MORE_MISSED code,
    each a copy of the first - so that its reply carries DXMISSED E1 .. E<count>."""
    out = json.loads(json.dumps(checker))
    first = out['missed_diagnoses'][0]
    out['missed_diagnoses'] = [first] + [{**json.loads(json.dumps(first)), 'code': code}
                                         for code in MORE_MISSED[:count - 1]]
    return out


def rich_round():
    """(reader, checker) - the eleventh re-attack's rich fixture (verify-r11/lens_common.rich): every key of both
    anesthesia forms, every list holding items - six code lines, five diagnoses, two missed codes and two missed
    diagnoses. L1 a time line ready (Q1, the direction question), L2 ready, L3 not_supported agreed, L4 not_supported
    disputed (disagree), L5 not_supported whose agreeing review states correct_status ready (D-R32-1 (b)), L6 the same
    code as L1 for the second provider (the once-rule), ready; D1 ready, D2 not_supported agreed, D3 not_supported
    disputed, D4 not_supported held (agree, correct_status ready), D5 needs_answer agreed; E1, E2. In the complete
    answer D3 and D4 go to a person and D2 stays not_supported."""
    def line(code, status, block, *, units=None, modifiers=(), question_ids=(), pointers=('D1',)):
        return {'code': code, 'units': units, 'modifiers': list(modifiers), 'status': status,
                'reason': 'Synthetic.', 'evidence': [{'quote': 'removed by cold snare', 'page': 1}],
                'question_ids': list(question_ids), 'diagnosis_pointers': list(pointers), 'anesthesia': block}

    def review(label, item, **over):
        return {'line': label, 'code': item['code'], 'verdict': 'agree', 'correct_code': item['code'],
                'correct_units': item['units'], 'correct_modifiers': list(item['modifiers']),
                'correct_status': item['status'], 'reason': 'Synthetic.',
                'evidence': [{'quote': 'removed by cold snare', 'page': 1}], 'question_ids': [],
                'correct_diagnosis_pointers': list(item['diagnosis_pointers']), 'correct_anesthesia': item['anesthesia'],
                **over}

    def diagnosis(code, status):
        return {'code': code, 'status': status, 'reason': 'Synthetic.',
                'evidence': [{'quote': f.DX_QUOTE, 'page': 1}], 'question_ids': []}

    def dx_review(label, code, verdict, correct_status, listed):
        return {**diagnosis(code, listed), 'line': label, 'verdict': verdict, 'correct_code': code,
                'correct_status': correct_status}

    no_time = f.anesthesia('no_time', segments=(), minutes=None)
    codes = [line(TIME, 'ready', f.anesthesia(provider='anesthesiologist'), modifiers=['QK', 'P2'],
                  question_ids=['Q1']),
             line(QUALIFYING, 'ready', f.anesthesia('qualifying', segments=(), minutes=None, procedure=None), units=1),
             line(CANDIDATE, 'not_supported', f.anesthesia(provider='anesthesiologist'), pointers=()),
             line('00813', 'not_supported', no_time, pointers=()),
             line('01922', 'not_supported', no_time, pointers=()),
             line(TIME, 'ready', f.anesthesia(provider='crna'), modifiers=['QX', 'P2'], question_ids=['Q1'])]
    reader = {'document_kind': 'synthetic anesthesia record', 'services_found': ['anesthesia for a colonoscopy'],
              'codes': codes,
              'diagnoses': [diagnosis('Z12.11', 'ready'), diagnosis('K63.5', 'not_supported'),
                            diagnosis('D12.5', 'not_supported'), diagnosis('I10', 'not_supported'),
                            diagnosis('K64.9', 'needs_answer')],
              'documentation_problems': ['The record is not signed.'],
              'questions': [{'id': 'Q1', 'question': DIRECTION, 'affects': ['L1', 'L6']},
                            {'id': 'Q2', 'question': 'Was the hemorrhoid documented by the surgeon?',
                             'affects': ['D5']}]}
    missed = [line(BLOCK, 'ready', f.anesthesia('separate', segments=(), minutes=None, mode='peripheral_block'),
                   units=1, question_ids=['C1']),
              line('64447', 'needs_answer', f.anesthesia('separate', segments=(), minutes=None,
                                                         mode='peripheral_block'), units=1, question_ids=['C1'])]
    checker = {'reviews': [review('L1', codes[0], question_ids=['Q1']), review('L2', codes[1]), review('L3', codes[2]),
                           review('L4', codes[3], verdict='disagree', correct_status='ready'),
                           review('L5', codes[4], correct_status='ready'),
                           review('L6', codes[5], question_ids=['Q1'])],
               'missed_codes': missed,
               'diagnosis_reviews': [dx_review('D1', 'Z12.11', 'agree', 'ready', 'ready'),
                                     dx_review('D2', 'K63.5', 'agree', 'not_supported', 'not_supported'),
                                     dx_review('D3', 'D12.5', 'disagree', 'ready', 'ready'),
                                     dx_review('D4', 'I10', 'agree', 'ready', 'ready'),
                                     dx_review('D5', 'K64.9', 'agree', 'needs_answer', 'needs_answer')],
               'missed_diagnoses': [diagnosis('K57.30', 'ready'), diagnosis('K62.1', 'ready')],
               'questions': [{'id': 'C1', 'question': 'Which payer is billed for the nerve block?',
                              'affects': ['L3', 'M1', 'M2']}]}
    return reader, checker


def broken_lists(answer, key):
    """{name: a copy of ``answer`` whose list ``key`` is written as the eleventh re-attack wrote it - a list a gap broke
    at its first item, every line it held still in it: wrapped in one more list ([[E1, E2]]); one item whose code is the
    list of every code; one text item naming every code; a leading item that is no object, every item one place later
    (BROKEN_LISTS, in that order). ``answer`` is never changed."""
    items = json.loads(json.dumps(answer[key]))
    codes = [item['code'] for item in items]

    def cut(value):
        out = json.loads(json.dumps(answer))
        out[key] = value
        return out
    return {BROKEN_LISTS[0]: cut([items]), BROKEN_LISTS[1]: cut([{**items[0], 'code': codes}]),
            BROKEN_LISTS[2]: cut([', '.join(codes)]), BROKEN_LISTS[3]: cut(['The lines below follow.'] + items)}


def broken_list_rounds():
    """[(name, reader, checker, the D lines a complete, placed review disputes)] - F1 and F1b, each with a missed code
    and two or three missed diagnoses, and the rich fixture: the rounds whose missed diagnoses are broken."""
    out = []
    for dispute in ('F1', 'F1b'):
        reader, base = disputed_diagnosis_round(dispute)
        for count in (2, 3):
            out.append((f'{dispute} with {count} missed diagnoses', reader,
                        with_missed_diagnoses(with_missed_code(base), count), ('D2',)))
    reader, checker = rich_round()
    out.append(('rich', reader, checker, ('D3', 'D4')))
    return out


class ABrokenListLosesItsPlacesTests(SimpleTestCase):
    """S2's eleventh repair, R11-1 (the lead's D1108; the rulings' Clarification 10): a list a gap broke has lost its
    places from the first item the gap took on. The eleventh re-attack's probes (verify-r11/test_r11_repro.py,
    test_r11_shift.py) kept as regression tests: F1 and F1b with two, and with three, missed diagnoses (E1 K57.30, E2
    K62.1, E3 K59.00) and the rich five-diagnosis fixture (rich_round), each checker's reply written as a coder writes
    it, every section under its own marker for the COMPLETE answer (written_whole), its final answer's missed
    diagnoses written as the four broken lists (broken_lists) - the item a gap took held every line, or pushed the
    later ones down a place, so the reply's markers name lines past the list's end, or lines that are there with
    another code. Each such marker is the gap's (GapLines.takes, _taken_place), the sections are read past it
    (round_reads), and a gap of the checker's alone reads as Clarification 8 says: D2 (F1, F1b) - D3 and D4 (rich) - to
    a person, approve and reject allowed, as the complete answer gives them, in round 1 and in the answered round, no
    line less review than the complete answer, none ready. A marker naming a line before the taken item that no line
    places still leaves the sections unread (D-X-134 as before), and one a line places reads as before. The reader's
    diagnoses broken the same ways: every diagnosis review still belongs only to the D line holding its code
    (_dx_place; one that does not is placed nowhere and reaches every D and E line, D-X-52), and no quote is filed under
    a line whose code its marker does not name, even with the round's sections read (_section_events). The missed codes
    broken the same ways cannot be shown - the answer is Unreadable, the round fails, as before. A DX round of the same
    replies reads them as before. Synthetic values in the code shape, never coding advice."""

    read = staticmethod(SectionsReadPastTheGapsTests.read)
    rows = staticmethod(SectionsReadPastTheGapsTests.rows)

    def test_r11_1_each_broken_list_d2_d3_d4_go_to_a_person_as_the_complete_answer_gives_them(self):
        seen = set()
        for name, reader, checker, disputed in broken_list_rounds():
            labels = [f'E{number}' for number in range(1, len(checker['missed_diagnoses']) + 1)]
            for answered in (False, True):
                complete, reads = self.read(*written_whole(reader, checker), answered=answered)
                self.assertEqual(reads, (True, True))
                whole = self.rows(complete)
                for label in disputed:
                    self.assertEqual((whole[label]['status'], decisions.allowed_actions(whole[label], None, True)),
                                     ('needs_review', ['approve', 'reject']), label)
                for form, cut in broken_lists(checker, 'missed_diagnoses').items():
                    with self.subTest(round=name, form=form, answered=answered):
                        seen.add(form)
                        reader_message, checker_message = written_whole(reader, checker, cut_checker=cut)
                        parsed = result.read_reader(reader_message), result.read_checker(checker_message)
                        # the gap takes E1, the item it broke, and with it every later line of the list
                        taken = result.gap_lines(*parsed)
                        self.assertEqual(taken, result.GapLines(frozenset(), frozenset({'E1'})))
                        self.assertTrue(all(taken.takes(label) for label in labels))
                        gaps = result.form_gaps(*parsed)
                        self.assertTrue(gaps)
                        self.assertTrue(all((gap.answer, gap.part) == ('checker', 'missed_diagnoses') for gap in gaps))
                        # the class the eleventh re-attack found: the reply's markers name lines past the list's end
                        # or lines that are there with another code - read without the gaps its sections cannot be
                        # read exactly, and read past them they are
                        self.assertIs(result.diagnosis_sections_read(reader_message, checker_message), False)
                        self.assertIs(result.diagnosis_sections_read(reader_message, checker_message, taken=taken),
                                      True)
                        self.assertIs(result.reader_sections_read(reader_message, taken=taken), True)
                        combined, reads = self.read(reader_message, checker_message, answered=answered)
                        self.assertEqual(reads, (False, False))  # a gap of the checker's alone: Clarification 8
                        rows = self.rows(combined)
                        for label in disputed:  # the tenth repair kept each not_supported, no action allowed
                            self.assertEqual((rows[label]['status'], decisions.allowed_actions(rows[label], None, True)),
                                             ('needs_review', ['approve', 'reject']), label)
                        for label, row in rows.items():  # no line less review than the complete answer gives it
                            if label in whole:
                                self.assertIn(row['status'], TOWARD[whole[label]['status']], label)
                        self.assertNotIn('ready', [row['status'] for row in rows.values()])
                        self.assertEqual(combined['problems'][-len(gaps):], [gap.text for gap in gaps])
                        # a DX round of the same replies reads them as before: its own reading, never past a gap
                        self.assertEqual(result.round_reads(reader_message, checker_message, *parsed,
                                                            anesthesia=False),
                                         (False, result.reader_sections_read(reader_message)))
        self.assertEqual(seen, set(BROKEN_LISTS))

    def test_gap_lines_takes_a_broken_list_from_the_first_item_it_took_on(self):
        reader, base = disputed_diagnosis_round('F1')
        checker = with_missed_diagnoses(with_missed_code(base), 3)
        # broken at its second item: E1, before it, is never taken; E2, E3 and every later line are
        at_two = json.loads(json.dumps(checker))
        at_two['missed_diagnoses'][1] = 'K62.1'
        taken = result.gap_lines(reader, at_two)
        self.assertEqual(taken, result.GapLines(frozenset(), frozenset({'E2'})))
        self.assertEqual([taken.takes(label) for label in ('E1', 'E2', 'E3', 'E4', 'E12')],
                         [False, True, True, True, True])
        self.assertFalse(any(taken.takes(label) for label in ('D1', 'D2', 'M1', 'L1')))
        # two items taken: from the first of them on
        two = json.loads(json.dumps(at_two))
        two['missed_diagnoses'][2]['code'] = ['K59.00']
        taken = result.gap_lines(reader, two)
        self.assertEqual(taken.labels, frozenset({'E2', 'E3'}))
        self.assertEqual([taken.takes(label) for label in ('E1', 'E2', 'E3', 'E4')], [False, True, True, True])
        # each list by its own letter: the reader's diagnoses broken at D2 take D2 on, never an E line
        reader_at_two = json.loads(json.dumps(reader))
        reader_at_two['diagnoses'][1]['code'] = ['K63.5']
        taken = result.gap_lines(reader_at_two, checker)
        self.assertEqual([taken.takes(label) for label in ('D1', 'D2', 'D3', 'E1', 'E3')],
                         [False, True, True, False, False])
        # a whole list taken takes every line of it, as before; no gap takes nothing
        self.assertTrue(all(result.gap_lines(reader, {**checker, 'missed_diagnoses': 'K57.30'}).takes(f'E{number}')
                            for number in (1, 2, 9)))
        self.assertEqual(result.gap_lines(reader, checker), result.GapLines(frozenset(), frozenset()))
        self.assertFalse(any(result.gap_lines(reader, checker).takes(label) for label in ('D1', 'E1', 'M1', 'L1')))

    def test_a_marker_before_the_taken_item_reads_as_before_and_one_a_line_places_too(self):
        reader, base = disputed_diagnosis_round('F1')
        checker = with_missed_diagnoses(with_missed_code(base), 3)
        at_two = json.loads(json.dumps(checker))
        at_two['missed_diagnoses'][1] = 'K62.1'  # broken at E2: E1 placed by E1, E2's marker the gap's, E3 by E3
        before = json.loads(json.dumps(at_two))
        before['missed_diagnoses'][0]['code'] = 'K64.9'  # and E1, before the break, listed with another code
        shifted = broken_lists(checker, 'missed_diagnoses')[BROKEN_LISTS[3]]
        cases = {
            'broken at E2, the reply written for the complete answer': (at_two, None, (False, False), 'needs_review'),
            # a marker naming a line before the taken item that no line places is no marker of the gap's: unplaced,
            # the sections unread, D-X-134 keeping D2 not_supported - as before
            'E1 before the break, listed with another code': (before, None, (False, True), 'not_supported'),
            # the reply written for the shifted answer itself: every marker one a line places - read as before
            'a leading item that is no object, the reply written for it': (shifted, shifted, (False, False),
                                                                          'needs_review'),
        }
        for name, (cut, written_for, want, d2) in cases.items():
            for answered in (False, True):
                with self.subTest(case=name, answered=answered):
                    reader_message = r.dx_reader_message(reader)
                    checker_message = r.dx_checker_message(cut, sections=r.dx_checker_message(
                        checker if written_for is None else written_for)['content'][1:-1])
                    combined, reads = self.read(reader_message, checker_message, answered=answered)
                    self.assertEqual(reads, want)
                    rows = self.rows(combined)
                    self.assertEqual(rows['D2']['status'], d2)
                    self.assertNotIn('ready', [row['status'] for row in rows.values()])

    def test_the_reader_s_diagnoses_broken_the_same_ways_place_no_review_or_quote_on_another_code(self):
        reader, base = disputed_diagnosis_round('F1')
        checker = with_missed_diagnoses(with_missed_code(base), 2)
        complete = result.citations(*written_whole(reader, checker), diagnoses=True)
        quotes = sorted(json.dumps(item, sort_keys=True) for items in complete.values() for item in items)
        seen = set()
        for form, cut in broken_lists(reader, 'diagnoses').items():
            with self.subTest(form=form):
                seen.add(form)
                reader_message, checker_message = written_whole(reader, checker, cut_reader=cut)
                parsed = result.read_reader(reader_message), result.read_checker(checker_message)
                taken = result.gap_lines(*parsed)
                self.assertTrue(all(taken.takes(label) for label in ('D1', 'D2', 'D3')))
                self.assertFalse(any(taken.takes(label) for label in ('E1', 'E2', 'M1')))
                # read past the gaps both replies read exactly; the reader's gap leaves the diagnoses unread
                self.assertIs(result.diagnosis_sections_read(reader_message, checker_message, taken=taken), True)
                self.assertEqual(result.round_reads(reader_message, checker_message, *parsed, anesthesia=True),
                                 (False, False))
                for answered in (False, True):
                    combined, _reads = self.read(reader_message, checker_message, answered=answered)
                    rows = self.rows(combined)
                    # each review belongs only to the D line holding its code; one that does not is placed nowhere
                    # and reaches every D and E line (D-X-52)
                    own = {label: [review for review in checker['diagnosis_reviews'] if review['line'] == label
                                   and review['code'] == row['code']] for label, row in rows.items() if label[0] == 'D'}
                    unplaced = len(checker['diagnosis_reviews']) - sum(len(found) for found in own.values())
                    self.assertGreater(unplaced, 0)
                    for label, found in own.items():
                        self.assertEqual((rows[label]['second_check']['reviews'],
                                          rows[label]['second_check']['unplaced']), (len(found), unplaced), label)
                    self.assertNotIn('ready', [row['status'] for row in rows.values()])
                # no quote filed under a line whose code its marker does not name - even with the round's sections
                # read (form_read True): a D or E line holds a quote only where a marker names it with its code
                cited = result.citations(reader_message, checker_message, diagnoses=True, form_read=True, taken=taken)
                self.assertEqual(sorted(key for key in cited if key[0] in 'DE'), ['E1', 'E2'])
                self.assertEqual(sorted(json.dumps(item, sort_keys=True) for items in cited.values() for item in items),
                                 quotes)
        self.assertEqual(seen, set(BROKEN_LISTS))

    def test_the_missed_codes_broken_the_same_ways_cannot_be_shown_as_before(self):
        reader, base = disputed_diagnosis_round('F1')
        checker = with_missed_code(base)
        checker['missed_codes'].append({**json.loads(json.dumps(checker['missed_codes'][0])), 'code': '64447'})
        for form, cut in broken_lists(checker, 'missed_codes').items():
            with self.subTest(form=form):
                _reader_message, checker_message = written_whole(reader, checker, cut_checker=cut)
                with self.assertRaises(result.Unreadable):  # the round fails, nothing guessed - as before
                    result.read_checker(checker_message)
                # were it read, its markers would be read past the break as a broken diagnoses list's are
                self.assertTrue(all(result.gap_lines(reader, cut).takes(label) for label in ('M1', 'M2', 'M3')))


def word_lists(form, value, path=()):
    """S2's eleventh repair, R11-2: [(path, the form's list)] - every list of words the anesthesia ``form`` gives that
    ``value`` holds (a list that is not a list of objects: line labels, question ids, modifiers, the documentation
    problems, a question's affects), the keys no reader reads and each line's block aside, at every level."""
    out = []
    if isinstance(form, dict) and isinstance(value, dict):
        for key, shape in form.items():
            if key in MissingKeyTests.LEFT_OUT or key in MissingKeyTests.OWN or key not in value:
                continue
            if isinstance(shape, list) and not (shape and isinstance(shape[0], dict)):
                if isinstance(value[key], list):
                    out.append((path + (key,), shape))
            else:
                out += word_lists(shape, value[key], path + (key,))
    elif isinstance(form, list) and form and isinstance(form[0], dict) and isinstance(value, list):
        for number, item in enumerate(value):
            out += word_lists(form[0], item, path + (number,))
    return out


NOT_TEXT = (('an object', {'line': 'D1'}), ('a list', ['D1']), ('a number', 1), ('true', True), ('null', None),
            ('a fraction', 1.5))


class AnItemOfAListOfWordsInAnotherShapeTests(SimpleTestCase):
    """S2's eleventh repair, R11-2 (the lead's D1108; the rulings' Clarification 10): "a value in a shape the form does
    not give it" is every value the form gives a shape, items included - an item of a list of words that is not text
    (an object, a list, a number, true or false, or null) is a named gap where it stands (GAP_TEXT), Clarification 7's
    round-wide hold applying; what reads of it still reads as before. The eleventh re-attack's probe
    (verify-r11/test_r11_silent.py) kept as a regression test: in the rich fixture's answered round, each reply written
    for the complete answer, L2's diagnosis_pointers written [{"line": "D1"}], [["D1"]], [true] or [1], L2's review's
    correct_diagnosis_pointers and M1's diagnosis_pointers [{"line": "D1"}], L2's question_ids [{"id": "Q9"}] and L2's
    review's correct_modifiers [{"modifier": "P2"}] - each was read with no gap named, L2 and D1 left ready -: each a
    named gap now, no line left ready, the row keeping what was written. Then every list of words of either form, its
    first item written in each shape that is not text in turn: one gap where it stands and the round held, or - where a
    reader cannot show such an item, a line's modifiers or a question's affects - the answer Unreadable, as before; text,
    blank text among it, no gap; a DX round reads none of it. Synthetic values in the code shape, never coding
    advice."""

    @staticmethod
    def read(reader, checker, cut_reader=None, cut_checker=None, *, answered=True):
        """The round as studio.jobs reads an anesthesia round (round_reads, then combine), its replies written for the
        complete answers ``reader`` and ``checker``, their final answers the cut ones."""
        reader_message, checker_message = written_whole(reader, checker, cut_reader, cut_checker)
        parsed = result.read_reader(reader_message), result.read_checker(checker_message)
        reads = result.round_reads(reader_message, checker_message, *parsed, anesthesia=True)
        return result.combine(*parsed, diagnoses=True, sections_read=reads[0], reader_read=reads[1], anesthesia=True,
                              answered=answered), parsed

    def test_r11_2_the_lens_s_silent_items_are_named_gaps_and_no_line_is_left_ready(self):
        reader, checker = rich_round()
        whole, _parsed = self.read(reader, checker)
        self.assertEqual(MissingKeyTests.statuses(whole)['L2'], 'ready')
        self.assertEqual(MissingKeyTests.statuses(whole)['D1'], 'ready')
        cases = (('reader', ('codes', 1, 'diagnosis_pointers'), [{'line': 'D1'}]),
                 ('reader', ('codes', 1, 'diagnosis_pointers'), [['D1']]),
                 ('reader', ('codes', 1, 'diagnosis_pointers'), [True]),
                 ('reader', ('codes', 1, 'diagnosis_pointers'), [1]),
                 ('checker', ('reviews', 1, 'correct_diagnosis_pointers'), [{'line': 'D1'}]),
                 ('checker', ('missed_codes', 0, 'diagnosis_pointers'), [{'line': 'D1'}]),
                 ('reader', ('codes', 1, 'question_ids'), [{'id': 'Q9'}]),
                 ('checker', ('reviews', 1, 'correct_modifiers'), [{'modifier': 'P2'}]))
        for role, path, written in cases:
            with self.subTest(path=(role, *path), written=written):
                cut = MissingKeyTests.set_at(reader if role == 'reader' else checker, path, written)
                combined, parsed = self.read(reader, checker, *((cut, None) if role == 'reader' else (None, cut)))
                place = f"{ListRequiredTests.place(path)} item 1"
                gap = result.GAP_TEXT.format(answer="coding review's" if role == 'reader' else "second check's",
                                             where=place)
                self.assertEqual([(found.answer, found.part, found.text) for found in result.form_gaps(*parsed)],
                                 [(role, path[0], gap)])
                rows = {row['line']: row for row in combined['codes'] + combined['diagnoses']}
                self.assertNotIn('ready', [row['status'] for row in rows.values()])  # L2 and D1 were left ready
                self.assertEqual(combined['problems'][-1], gap)
                for label, row in rows.items():  # never less review than the complete answer gives it
                    self.assertIn(row['status'], TOWARD[MissingKeyTests.statuses(whole)[label]], label)
                # what reads still reads as before: the row keeps what was written
                line = rows['M1' if path[0] == 'missed_codes' else f'L{path[1] + 1}']
                if path[-1] == 'diagnosis_pointers':
                    self.assertEqual(line['diagnosis_pointers'], written)
                elif path[-1] == 'correct_diagnosis_pointers':
                    self.assertEqual(line['second_check']['diagnosis_pointers'], written)
                # a DX round of the same answers reads none of it
                dx = result.combine(*parsed, diagnoses=True, sections_read=True, reader_read=True)
                self.assertFalse([text for text in dx['problems'] if 'final answer as written' in text])

    def test_every_list_of_words_an_item_in_another_shape_is_a_gap_where_it_stands(self):
        reader, checker = MissingKeyTests.answers()
        complete = {answered: MissingKeyTests.statuses(result.combine(
            reader, checker, diagnoses=True, anesthesia=True, answered=answered, sections_read=True, reader_read=True))
            for answered in (False, True)}
        reached = set()
        for role, answer in (('reader', reader), ('checker', checker)):
            places = word_lists(MissingKeyTests.form(role), answer)
            self.assertTrue(places, role)
            for path, _shape in places:
                listed = ListRequiredTests.at(answer, path)
                for name, written in NOT_TEXT:
                    # the list's first item so written (an empty list given that one item)
                    changed = MissingKeyTests.set_at(answer, path, [written] + list(listed[1:]))
                    pair = (changed, checker) if role == 'reader' else (reader, changed)
                    keys = tuple(step for step in path if isinstance(step, str))
                    with self.subTest(path=(role, *path), shape=name):
                        try:  # each final answer alone, as the readers read it
                            result.read_reader(f.message([f.text_block(f.fenced(pair[0]))]))
                            result.read_checker(f.message([f.text_block(f.fenced(pair[1]))]))
                        except result.Unreadable:  # the answer cannot be shown: the round fails, as before
                            reached.add((role, keys, 'Unreadable'))
                            continue
                        reached.add((role, keys, 'gap'))
                        (gap,) = result.form_gaps(*pair)
                        self.assertEqual((gap.answer, gap.part, gap.text), (role, path[0], result.GAP_TEXT.format(
                            answer="coding review's" if role == 'reader' else "second check's",
                            where=f'{ListRequiredTests.place(path)} item 1')))
                        for answered in (False, True):
                            combined = result.combine(*pair, diagnoses=True, anesthesia=True, answered=answered,
                                                      sections_read=True, reader_read=True)
                            now = MissingKeyTests.statuses(combined)
                            self.assertNotIn('ready', now.values())
                            self.assertTrue(all(row.get('studio_reason') for row in combined['codes']))
                            self.assertEqual(combined['problems'][-1], gap.text)
                            for label, status in now.items():
                                self.assertIn(status, TOWARD[complete[answered][label]], label)
                        # a DX round of the same answers reads none of it
                        dx = result.combine(*pair, diagnoses=True)
                        self.assertFalse([text for text in dx['problems'] if 'final answer as written' in text])
                # text - blank text among it - is no gap
                for written in ('x', '', ' '):
                    changed = MissingKeyTests.set_at(answer, path, [written] + list(listed[1:]))
                    self.assertEqual(result.form_gaps(*((changed, checker) if role == 'reader'
                                                        else (reader, changed))), [], (role, path, written))
        # every list of words of both forms reached, each item in another shape either a gap or an answer that cannot
        # be shown (a line's modifiers and a question's affects read only text and whole numbers there)
        found = {(role, keys) for role, keys, _how in reached}
        self.assertEqual(found, {('reader', ('codes', 'modifiers')), ('reader', ('codes', 'question_ids')),
                                 ('reader', ('codes', 'diagnosis_pointers')), ('reader', ('diagnoses', 'question_ids')),
                                 ('reader', ('documentation_problems',)), ('reader', ('questions', 'affects')),
                                 ('checker', ('reviews', 'correct_modifiers')), ('checker', ('reviews', 'question_ids')),
                                 ('checker', ('reviews', 'correct_diagnosis_pointers')),
                                 ('checker', ('missed_codes', 'modifiers')), ('checker', ('missed_codes', 'question_ids')),
                                 ('checker', ('missed_codes', 'diagnosis_pointers')),
                                 ('checker', ('diagnosis_reviews', 'question_ids')),
                                 ('checker', ('missed_diagnoses', 'question_ids')), ('checker', ('questions', 'affects'))})
        self.assertTrue({('reader', ('codes', 'modifiers'), 'gap'), ('reader', ('codes', 'modifiers'), 'Unreadable'),
                         ('reader', ('questions', 'affects'), 'Unreadable')} <= reached)


class ABlockValueInAnotherShapeTests(SimpleTestCase):
    """S2's eleventh repair, R11-3 (the lead's D1108; the rulings' Clarification 10): the values inside a line's
    anesthesia block are checked against the shapes the form gives them (result.anesthesia_block's docstring: kind,
    provider and mode text; segments a list of {start, stop} objects of text; add_on_to, date and physical_status text
    or null; minutes a whole number or null; procedure null or {quote: text, page: a whole number or null}). The
    eleventh re-attack's probe (verify-r11/test_r11_silent.py) kept as a regression test: L1's minutes written as "27"
    were stored as 27 with no gap named, L2 and D1 left ready - a named gap now (GAP_NUMBER), still stored as their
    number (S2-CLIN-4), no line left ready. A block FIELD left out was read as no block - the unread block's rule - but
    named no gap: it is a named gap now (GAP_KEY; Clarification 7), each field of a reader line's and a missed code's
    block, a segment's start and stop and a procedure's quote and page among them. Each value written in each other
    shape is a gap where it stands, the block keeping its own reading: one that does not read keeps the unread block's
    rule and its 'as written' line, the gap beside them. Null where the form allows it, an empty segments list and a
    key outside the fields are no gap (a block that does not read for an extra key or a value outside its values reads
    as before), and a DX round reads none of it. Synthetic values in the code shape, never coding advice."""

    # each value of L1's block (MissingKeyTests.answers: f.anesthesia(provider='anesthesiologist'), every field
    # written) in shapes the form does not give it, with the gap each is: (path under the block, the value, its kind)
    SHAPES = (
        (('kind',), ['time'], 'text'), (('kind',), {'value': 'time'}, 'text'), (('kind',), 7, 'text'),
        (('provider',), True, 'text'), (('provider',), ['crna'], 'text'), (('add_on_to',), 1, 'text'),
        (('add_on_to',), ['L1'], 'text'), (('date',), 20261005, 'text'), (('date',), {'value': '2026-10-05'}, 'text'),
        (('physical_status',), 2, 'text'), (('physical_status',), ['P2'], 'text'), (('mode',), False, 'text'),
        (('mode',), ['mac'], 'text'),
        (('minutes',), '27', 'number'), (('minutes',), 27.5, 'number'), (('minutes',), [27], 'number'),
        (('minutes',), True, 'number'), (('minutes',), {'value': 27}, 'number'),
        (('segments',), 'x', 'list'), (('segments',), {'start': '08:02', 'stop': '08:29'}, 'list'),
        (('segments',), 27, 'list'), (('segments', 0), None, 'object'), (('segments', 0), '08:02-08:29', 'object'),
        (('segments', 0, 'start'), 802, 'text'), (('segments', 0, 'stop'), ['08:29'], 'text'),
        (('procedure',), 'x', 'object'), (('procedure',), [], 'object'), (('procedure',), 1, 'object'),
        (('procedure', 'quote'), 7, 'text'), (('procedure', 'page'), '1', 'number'),
        (('procedure', 'page'), 1.0, 'number'))
    KINDS = {'text': result.GAP_TEXT, 'number': result.GAP_NUMBER, 'list': result.GAP_LIST,
             'object': result.GAP_OBJECT}

    @staticmethod
    def where(path):
        """``path`` (under L1's block) as a gap names it: "codes item 1, anesthesia, segments item 1, start"."""
        return ListRequiredTests.place(('codes', 0, 'anesthesia') + path)

    @staticmethod
    def rows(combined):
        return {row['line']: row for row in combined['codes'] + combined['diagnoses']}

    def assert_held(self, combined, gaps, complete):
        """No line left ready, each code line with a reason, the gaps named last, no line less review than the
        complete answer gives it."""
        rows = self.rows(combined)
        self.assertNotIn('ready', [row['status'] for row in rows.values()])
        self.assertTrue(all(row.get('studio_reason') for row in combined['codes']))
        self.assertEqual(combined['problems'][-len(gaps):], gaps)
        for label, row in rows.items():
            self.assertIn(row['status'], TOWARD[complete[label]], label)

    def test_r11_3_minutes_written_as_digits_are_a_named_gap_stored_as_their_number(self):
        reader, checker = rich_round()
        cut = MissingKeyTests.set_at(reader, ('codes', 0, 'anesthesia', 'minutes'), '27')
        gap = result.GAP_NUMBER.format(answer="coding review's", where='codes item 1, anesthesia, minutes')
        self.assertEqual([found.text for found in result.form_gaps(cut, checker)], [gap])
        for answered in (False, True):
            with self.subTest(answered=answered):
                complete, _parsed = AnItemOfAListOfWordsInAnotherShapeTests.read(reader, checker, answered=answered)
                combined, _parsed = AnItemOfAListOfWordsInAnotherShapeTests.read(reader, checker, cut,
                                                                                 answered=answered)
                rows = self.rows(combined)
                # S2-CLIN-4 stands: the block reads, its minutes stored as their number - its gap named beside it
                self.assertEqual(rows['L1']['anesthesia']['minutes'], 27)
                self.assertEqual(rows['L1']['anesthesia'], {**cut['codes'][0]['anesthesia'], 'minutes': 27})
                self.assertFalse([text for text in combined['problems'] if 'details as written' in text])
                self.assert_held(combined, [gap], MissingKeyTests.statuses(complete))
                self.assertEqual(MissingKeyTests.statuses(complete)['L2'], 'ready')  # left ready until now
        # a missed code's minutes alike
        missed = MissingKeyTests.set_at(checker, ('missed_codes', 0, 'anesthesia', 'minutes'), '1')
        self.assertEqual([found.text for found in result.form_gaps(reader, missed)], [result.GAP_NUMBER.format(
            answer="second check's", where='missed_codes item 1, anesthesia, minutes')])

    def test_a_block_field_left_out_is_a_named_gap_beside_the_unread_block_s_rule(self):
        reader, checker = MissingKeyTests.answers()
        complete = {answered: MissingKeyTests.statuses(result.combine(
            reader, checker, diagnoses=True, anesthesia=True, answered=answered, sections_read=True, reader_read=True))
            for answered in (False, True)}
        places = [('reader', ('codes', 0), field) for field in prompts.ANESTHESIA_FIELDS]
        places += [('reader', ('codes', 0, 'anesthesia', 'segments', 0), 'start'),
                   ('reader', ('codes', 0, 'anesthesia', 'segments', 0), 'stop'),
                   ('reader', ('codes', 0, 'anesthesia', 'procedure'), 'quote'),
                   ('reader', ('codes', 0, 'anesthesia', 'procedure'), 'page')]
        places += [('checker', ('missed_codes', 0), field) for field in prompts.ANESTHESIA_FIELDS]
        for role, at, field in places:
            within = at + ('anesthesia',) if len(at) == 2 else at
            answer = reader if role == 'reader' else checker
            cut = MissingKeyTests.without(answer, within + (field,))
            pair = (cut, checker) if role == 'reader' else (reader, cut)
            label = f"{'L' if role == 'reader' else 'M'}{at[1] + 1}"
            gap = result.GAP_KEY.format(answer="coding review's" if role == 'reader' else "second check's", key=field,
                                        where=f' in {ListRequiredTests.place(within)}')
            with self.subTest(role=role, field=within[3:] + (field,)):
                # as before, the block that lacks it does not read (Clarification 7); now the gap is named
                self.assertIsNone(result.anesthesia_block(ListRequiredTests.at(cut, at[:2])['anesthesia']))
                self.assertEqual([(found.answer, found.part, found.text) for found in result.form_gaps(*pair)],
                                 [(role, at[0], gap)])
                for answered in (False, True):
                    combined = result.combine(*pair, diagnoses=True, anesthesia=True, answered=answered,
                                              sections_read=True, reader_read=True)
                    row = self.rows(combined)[label]
                    self.assertEqual((row['anesthesia'], row['studio_reason']), (None, result.ANESTHESIA_UNREAD))
                    written = json.dumps(ListRequiredTests.at(cut, at[:2])['anesthesia'], ensure_ascii=False)
                    self.assertEqual(combined['problems'][-2:],
                                     [f"{label} {row['code']} anesthesia details as written: {written}", gap])
                    self.assert_held(combined, [gap], complete[answered])
                # a DX round reads none of it
                dx = result.combine(*pair, diagnoses=True)
                self.assertFalse([text for text in dx['problems'] if 'final answer as written' in text])

    def test_each_block_value_in_another_shape_is_a_gap_where_it_stands(self):
        reader, checker = MissingKeyTests.answers()
        complete = {answered: MissingKeyTests.statuses(result.combine(
            reader, checker, diagnoses=True, anesthesia=True, answered=answered, sections_read=True, reader_read=True))
            for answered in (False, True)}
        seen = set()
        for path, written, kind in self.SHAPES:
            cut = MissingKeyTests.set_at(reader, ('codes', 0, 'anesthesia') + path, written)
            gap = self.KINDS[kind].format(answer="coding review's", where=self.where(path))
            block = cut['codes'][0]['anesthesia']
            with self.subTest(path=path, written=written):
                seen.add(path[0])
                self.assertEqual([(found.answer, found.part, found.text) for found in result.form_gaps(cut, checker)],
                                 [('reader', 'codes', gap)])
                for answered in (False, True):
                    combined = result.combine(cut, checker, diagnoses=True, anesthesia=True, answered=answered,
                                              sections_read=True, reader_read=True)
                    row = self.rows(combined)['L1']
                    # the block keeps its own reading: it reads where it read (minutes written as digits), else the
                    # unread block's rule and its 'as written' line, the gap beside them
                    self.assertEqual(row['anesthesia'], result.anesthesia_block(block))
                    if row['anesthesia'] is None:
                        self.assertEqual(combined['problems'][-2:], [
                            f"L1 {TIME} anesthesia details as written: {json.dumps(block, ensure_ascii=False)}", gap])
                    self.assert_held(combined, [gap], complete[answered])
                dx = result.combine(cut, checker, diagnoses=True)
                self.assertFalse([text for text in dx['problems'] if 'final answer as written' in text])
        self.assertEqual(seen, set(prompts.ANESTHESIA_FIELDS))
        # minutes written as digits read: stored as their number, the gap named
        self.assertEqual(result.anesthesia_block({**f.anesthesia(), 'minutes': '27'})['minutes'], 27)
        # no gap: null where the form allows it, an empty segments list, a key outside the fields, a value outside its
        # values - each read by the block's own reading as before
        for path, written in ((('add_on_to',), None), (('date',), None), (('physical_status',), None),
                              (('minutes',), None), (('procedure',), None), (('procedure', 'page'), None),
                              (('segments',), []), (('kind',), None), (('time_units',), 1.8), (('mode',), 'MAC'),
                              (('minutes',), -1), (('provider',), 'resident'), (('segments', 0, 'start'), '8:02')):
            with self.subTest(no_gap=path, written=written):
                cut = MissingKeyTests.set_at(reader, ('codes', 0, 'anesthesia') + path, written)
                self.assertEqual(result.form_gaps(cut, checker), [])


class OrderedModifiersTests(SimpleTestCase):
    """The anesthesia build's S5, item 3 (the plan's section 5: in these rounds correct_modifiers is compared in order,
    not as a multiset): in an anesthesia round a review's correct_modifiers is compared with its line's modifiers in
    order - the claim's order, the pricing modifier first and physical status last (A8) - so the same modifiers in
    another order are other modifiers, and D-R32-1 holds a ready line an agreeing review states them of, as it holds one
    whose review states another modifier; each item read as before (letter case and white space aside, an integer as its
    decimal string, blank items removed). Every other round compares them as a multiset, as before. Synthetic values in
    the code shape, never coding advice."""

    LINE = {'code': TIME, 'units': None, 'modifiers': ['QZ', 'P2'], 'listed_status': 'ready'}

    @staticmethod
    def answers(line_modifiers, review_modifiers, kind='time'):
        """(reader, checker): one ready line of ``kind`` carrying ``line_modifiers``, agreed to by a review stating
        ``review_modifiers`` and every other field of it exactly."""
        block = f.anesthesia() if kind == 'time' else f.anesthesia(kind, segments=(), minutes=None)
        reader, checker = round_of([coded(TIME if kind == 'time' else BLOCK, 'ready', block,
                                          modifiers=line_modifiers)])
        checker['reviews'][0]['correct_modifiers'] = list(review_modifiers)
        return reader, checker

    def test_s5_said_compares_modifiers_in_order_given_ordered_and_as_a_multiset_without(self):
        for written, in_order, as_multiset in ((['QZ', 'P2'], True, True), (['P2', 'QZ'], False, True),
                                               ([' qz', 'P2 ', ''], True, True), (['QZ', 'P2', 'P2'], False, False),
                                               (['QZ'], False, False), (['QZ', 'P3'], False, False)):
            with self.subTest(written=written):
                review = {'correct_modifiers': written}
                self.assertIs(result._said(review, self.LINE, ('correct_modifiers',), ordered=True)[
                    'correct_modifiers'], in_order)
                self.assertIs(result._said(review, self.LINE, ('correct_modifiers',))['correct_modifiers'], as_multiset)
        # an integer item reads as its decimal string either way
        line = {**self.LINE, 'modifiers': ['QZ', '59']}
        self.assertIs(result._said({'correct_modifiers': ['QZ', 59]}, line, ('correct_modifiers',),
                                   ordered=True)['correct_modifiers'], True)
        self.assertIs(result._said({'correct_modifiers': [59, 'QZ']}, line, ('correct_modifiers',),
                                   ordered=True)['correct_modifiers'], False)

    def test_s5_the_same_modifiers_in_another_order_hold_a_ready_line_in_an_anesthesia_round_alone(self):
        reader, checker = self.answers(['QZ', 'P2'], ['P2', 'QZ'])
        held = combine(reader, checker, diagnoses=True, anesthesia=True, answered=True)
        (row,) = held['codes']
        self.assertEqual((row['status'], row['studio_reason']), ('needs_review', result.HELD_WHILE_AGREEING))
        self.assertEqual((row['second_check']['agrees'], row['second_check']['correct_modifiers']),
                         (True, ['P2', 'QZ']))
        self.assertEqual((row['code'], row['units'], row['modifiers']), (TIME, None, ['QZ', 'P2']))  # never changed
        self.assertEqual(derived(held), state.NEEDS_REVIEW)
        # every other round compares them as a multiset, as before: the DX round of the same answers keeps it ready
        dx = combine(stripped(reader), checker, diagnoses=True)
        self.assertEqual((dx['codes'][0]['status'], dx['codes'][0].get('studio_reason')), ('ready', None))
        self.assertEqual(without(row, 'status', 'studio_reason', 'anesthesia'),
                         without(dx['codes'][0], 'status', 'studio_reason', 'anesthesia'))
        # in claim order the same review agrees exactly: ready, as before
        reader, checker = self.answers(['QZ', 'P2'], ['QZ', 'P2'])
        (row,) = combine(reader, checker, diagnoses=True, anesthesia=True, answered=True)['codes']
        self.assertEqual((row['status'], row.get('studio_reason')), ('ready', None))

    def test_s5_round_1_s_ready_line_of_no_time_is_held_the_same_way_and_a_time_line_waits(self):
        reader, checker = self.answers(['XS', '59'], ['59', 'XS'], kind='separate')
        (row,) = combine(reader, checker, diagnoses=True, anesthesia=True)['codes']
        self.assertEqual((row['status'], row['studio_reason']), ('needs_review', result.HELD_WHILE_AGREEING))
        reader, checker = self.answers(['XS', '59'], ['XS', '59'], kind='separate')
        (row,) = combine(reader, checker, diagnoses=True, anesthesia=True)['codes']
        self.assertEqual((row['status'], row.get('studio_reason')), ('ready', None))
        # a time line of round 1 is the floor's whatever its review says, carrying no HELD_WHILE_AGREEING: this round
        # asked the office nothing, so it goes to a person with CPT Studio's never-asked reason, as S2 built it
        reader, checker = self.answers(['QZ', 'P2'], ['P2', 'QZ'])
        (row,) = combine(reader, checker, diagnoses=True, anesthesia=True)['codes']
        self.assertEqual((row['status'], row.get('studio_reason')), ('needs_review', result.DIRECTION_UNASKED))


class BlockChecksTests(SimpleTestCase):
    """The anesthesia build's S5, item 1 (the plan's section 6; the rulings' "Holds never change a line"): in an
    anesthesia round each line's block is checked - its times (each segment stops after it starts; the segments run
    forward within a day: in order, not overlapping, passing midnight once at most), its minutes against their segments,
    a time line's units and minutes, another line's minutes, and its date against the round's date of service. A ready
    line whose block fails a check goes to needs_review, CPT Studio's reason the checks' sentences in order; a line of
    any other status keeps it and every line keeps everything else - code, units, modifiers, block, reasons, quotes and
    second check, as the same answers read with no check. A block that cannot be read is the unread block's rule's
    alone, and every other round reads none of it. Synthetic values in the code shape, never coding advice."""

    DAY = date(2026, 10, 5)

    @staticmethod
    def block(kind='time', segments=(('08:02', '08:29'),), minutes=27, **fields):
        return f.anesthesia(kind, segments=segments, minutes=minutes, **fields)

    def row(self, block, *, status='ready', units=None, answered=True, service_date=DAY, verdict='agree'):
        """(the line's row, the same answers' row read with no check: a DX round's, its block beside it) of one line
        carrying ``block``, its review saying ``verdict``."""
        reader, checker = round_of([coded(TIME, status, block, units=units)])
        checker['reviews'][0]['verdict'] = verdict
        (row,) = combine(reader, checker, diagnoses=True, anesthesia=True, answered=answered,
                         service_date=service_date)['codes']
        (plain,) = combine(stripped(reader), checker, diagnoses=True)['codes']
        return row, plain

    def assert_held(self, block, *reasons, units=None, service_date=DAY):
        row, plain = self.row(block, units=units, service_date=service_date)
        self.assertEqual((row['status'], row['studio_reason']), ('needs_review', ' '.join(reasons)))
        self.assertEqual(plain['status'], 'ready')  # the DX round of the same answers keeps it ready
        self.assertEqual(without(row, 'status', 'studio_reason', 'anesthesia'), without(plain, 'status', 'anesthesia'))
        self.assertEqual(row['anesthesia'], result.anesthesia_block(block))  # the block as written, never changed

    def assert_ready(self, block, *, units=None, service_date=DAY):
        row, _plain = self.row(block, units=units, service_date=service_date)
        self.assertEqual((row['status'], row.get('studio_reason')), ('ready', None))

    def test_s5_a_segment_that_does_not_stop_after_it_starts_holds_a_ready_line(self):
        self.assert_held(self.block(segments=(('10:00', '10:00'),), minutes=0),
                         result.TIMES_STOP_AT_START.format(start='10:00', stop='10:00'))
        # only the first such segment is named; the others read as before
        self.assert_held(self.block(segments=(('10:00', '10:00'), ('10:30', '10:30'), ('11:00', '11:20')), minutes=20),
                         result.TIMES_STOP_AT_START.format(start='10:00', stop='10:00'))

    def test_s5_segments_out_of_order_or_overlapping_or_passing_midnight_twice_hold_a_ready_line(self):
        for name, segments, minutes in (
                ('overlap', (('09:00', '10:00'), ('09:30', '11:00')), 150),
                ('out of order', (('10:00', '11:00'), ('08:00', '10:30')), 210),
                ('a segment inside another', (('08:00', '12:00'), ('09:00', '10:00')), 300),
                ('midnight twice', (('20:00', '23:00'), ('01:00', '22:00'), ('01:00', '02:00')), 1320),
                ('a day or more', (('08:00', '20:00'), ('21:00', '08:30')), 1410)):
            with self.subTest(name):
                # the minutes are not checked against segments that do not run forward
                self.assert_held(self.block(segments=segments, minutes=minutes), result.TIMES_OUT_OF_ORDER)

    def test_s5_times_that_run_forward_hold_nothing_one_midnight_crossing_allowed(self):
        for name, segments, minutes in (
                ('one segment', (('08:02', '08:29'),), 27),
                ('two with a gap', (('07:40', '07:58'), ('08:35', '10:11')), 114),
                ('touching', (('08:00', '09:00'), ('09:00', '09:30')), 90),
                ('across midnight', (('23:00', '01:00'),), 120),
                ('midnight between two', (('22:00', '23:50'), ('00:10', '01:00')), 160),
                ('just under a day', (('08:00', '20:00'), ('21:00', '07:59')), 1379),
                # a known limit, recorded: the clock carries no day, so a segment written before an earlier one reads
                # as the next morning when the whole fits in a day - its minutes still checked against their sum
                ('listed before, read as the next morning', (('10:00', '11:00'), ('08:00', '09:00')), 120),
                ('none, and no minutes', (), None)):
            with self.subTest(name):
                kind = 'time' if minutes is not None else 'separate'
                self.assert_ready(self.block(kind, segments=segments, minutes=minutes))

    def test_s5_minutes_are_the_sum_of_their_segments(self):
        self.assert_held(self.block(segments=(('08:00', '08:20'),), minutes=30),
                         result.TIMES_NOT_THE_SUM.format(minutes=30, total=20))
        self.assert_held(self.block(segments=(('07:40', '07:58'), ('08:35', '10:11')), minutes=136),
                         result.TIMES_NOT_THE_SUM.format(minutes=136, total=114))  # the gap not counted
        self.assert_held(self.block(segments=(), minutes=27), result.TIMES_NO_SEGMENTS.format(minutes=27))
        self.assert_held(self.block(segments=(('23:50', '00:20'),), minutes=40),
                         result.TIMES_NOT_THE_SUM.format(minutes=40, total=30))  # read across midnight

    def test_s5_a_time_line_gives_no_units_and_when_ready_minutes(self):
        self.assert_held(self.block(), result.TIME_LINE_UNITS.format(units=2), units=2)
        self.assert_held(self.block(), result.TIME_LINE_UNITS.format(units=0), units=0)
        self.assert_held(self.block(segments=(), minutes=None), result.TIME_LINE_NO_MINUTES)
        # a waiting time line without minutes - the office asked when it ended, as pair B's c15h - is not moved
        row, _plain = self.row(self.block(segments=(), minutes=None), status='needs_answer')
        self.assertEqual((row['status'], row.get('studio_reason')), ('needs_answer', None))

    def test_s5_a_line_of_no_time_gives_no_minutes(self):
        for kind in ('no_time', 'qualifying', 'separate'):
            with self.subTest(kind=kind):
                self.assert_held(self.block(kind, segments=(('13:40', '13:55'),), minutes=15),
                                 result.OTHER_LINE_MINUTES.format(minutes=15), units=1)
                self.assert_ready(self.block(kind, segments=(('13:40', '13:55'),), minutes=None), units=1)
                self.assert_ready(self.block(kind, segments=(), minutes=None), units=1)

    def test_s5_the_block_s_date_is_the_round_s_date_of_service(self):
        self.assert_held(self.block(date='2026-10-04'),
                         result.DATE_NOT_THE_SERVICE_DATE.format(date='2026-10-04', service='2026-10-05'))
        self.assert_ready(self.block(date='2026-10-05'))
        # either unknown: nothing to compare
        self.assert_ready(self.block(date=None))
        self.assert_ready(self.block(date='2026-10-04'), service_date=None)

    def test_s5_a_line_failing_several_checks_carries_each_sentence_in_order(self):
        self.assert_held(self.block(segments=(('09:00', '10:00'), ('09:30', '11:00')), minutes=150, date='2026-10-04'),
                         result.TIMES_OUT_OF_ORDER, result.TIME_LINE_UNITS.format(units=3),
                         result.DATE_NOT_THE_SERVICE_DATE.format(date='2026-10-04', service='2026-10-05'), units=3)
        self.assert_held(self.block(segments=(('10:00', '10:00'), ('10:30', '11:00')), minutes=45),
                         result.TIMES_STOP_AT_START.format(start='10:00', stop='10:00'),
                         result.TIMES_NOT_THE_SUM.format(minutes=45, total=30))

    def test_s5_a_check_moves_a_ready_line_alone_and_changes_nothing_else(self):
        failing = self.block(segments=(('08:00', '08:20'),), minutes=30, date='2026-10-04')
        for status, verdict, expected in (('needs_answer', 'agree', 'needs_answer'),
                                          ('not_supported', 'agree', 'not_supported'),
                                          ('ready', 'disagree', 'needs_review')):
            with self.subTest(status=status, verdict=verdict):
                row, plain = self.row(failing, status=status, verdict=verdict)
                self.assertEqual((row['status'], row.get('studio_reason')), (expected, None))
                self.assertEqual(without(row, 'anesthesia'), without(plain, 'anesthesia'))
        # round 1: a time line is the floor's, as S2 built it - this round asked nothing, so a person decides it with
        # the never-asked reason -; a ready line of no time is checked as in the answered round
        row, _plain = self.row(failing, answered=False)
        self.assertEqual((row['status'], row['studio_reason']), ('needs_review', result.DIRECTION_UNASKED))
        row, _plain = self.row(self.block('separate', segments=(('13:40', '13:55'),), minutes=15), units=1,
                               answered=False)
        self.assertEqual((row['status'], row['studio_reason']),
                         ('needs_review', result.OTHER_LINE_MINUTES.format(minutes=15)))

    def test_s5_an_unread_block_is_the_unread_block_s_rule_alone_and_every_other_round_reads_none_of_it(self):
        unread = {**self.block(segments=(('08:00', '08:20'),), minutes=30), 'mode': 'MAC'}
        row, _plain = self.row(unread)
        self.assertEqual((row['status'], row['studio_reason'], row['anesthesia']),
                         ('needs_review', result.ANESTHESIA_UNREAD, None))
        reader, checker = round_of([coded(TIME, 'ready', self.block(segments=(('08:00', '08:20'),), minutes=30),
                                          units=2)])
        for kwargs in ({}, {'service_date': self.DAY}):
            with self.subTest(kwargs=kwargs):
                (row,) = combine(reader, checker, diagnoses=True, **kwargs)['codes']
                self.assertEqual((row['status'], row.get('studio_reason')), ('ready', None))


class CrossLineChecksTests(SimpleTestCase):
    """The anesthesia build's S5, item 1 (the plan's section 6, its last three checks): across an anesthesia round's
    lines - those it has not ruled not_supported, whose blocks read - one primary time line per provider, an add-on
    naming a listed primary, and one code on two providers' time lines with equal minutes. A ready line one of them
    holds goes to needs_review with CPT Studio's sentence naming the other lines; a line of any other status keeps it.
    Keyed on what the blocks declare - kind, provider, add_on_to, minutes - and the codes as the lines write them, never
    on a code family or a code list. Synthetic values in the code shape, never coding advice."""

    APPENDIX = '00840'  # synthetic test values in the code shape

    @staticmethod
    def time(provider='crna', *, minutes=93, segments=(('14:05', '15:38'),), add_on_to=None):
        return f.anesthesia(provider=provider, minutes=minutes, segments=segments, add_on_to=add_on_to)

    @staticmethod
    def qualifying(add_on_to):
        return f.anesthesia('qualifying', add_on_to=add_on_to, segments=(), minutes=None)

    def rows(self, *lines, missed=(), answered=True):
        """{label: (status, CPT Studio's reason)} of an answered round (by default) of ``lines`` - each (code,
        status, block) - agreed to exactly, and ``missed`` the checker's missed codes; the DX round of the same answers
        holding none of them."""
        reader, checker = round_of([coded(code, status, block) for code, status, block in lines], missed=list(missed))
        combined = combine(reader, checker, diagnoses=True, anesthesia=True, answered=answered)
        plain = combine(stripped(reader), stripped(checker, 'missed_codes'), diagnoses=True)
        self.assertFalse([row for row in plain['codes'] if 'studio_reason' in row])  # a DX round reads none of it
        return {row['line']: (row['status'], row.get('studio_reason')) for row in combined['codes']}

    def test_s5_one_primary_time_line_per_provider(self):
        found = self.rows((self.APPENDIX, 'ready', self.time()), ('01999', 'ready', self.time()))
        self.assertEqual(found, {'L1': ('needs_review', result.TWO_PRIMARIES.format(others='L2', provider='crna')),
                                 'L2': ('needs_review', result.TWO_PRIMARIES.format(others='L1', provider='crna'))})
        found = self.rows(*[(code, 'ready', self.time()) for code in (self.APPENDIX, '01999', '01402')])
        self.assertEqual(found['L1'],
                         ('needs_review', result.TWO_PRIMARIES.format(others='L2 and L3', provider='crna')))
        # two providers, an add-on of the same provider, and a line the round rules not_supported are no second primary
        for second in (('01999', 'ready', self.time('anesthesiologist')),
                       ('01953', 'ready', self.time(add_on_to='L1', minutes=30, segments=(('15:38', '16:08'),))),
                       ('00811', 'not_supported', f.anesthesia(provider='crna', segments=(), minutes=None))):
            with self.subTest(second=second[:2]):
                self.assertEqual(self.rows((self.APPENDIX, 'ready', self.time()), second)['L1'], ('ready', None))
        # a waiting line of the same provider counts, and stays waiting: the ready one goes to a person
        found = self.rows((self.APPENDIX, 'ready', self.time()), ('01999', 'needs_answer', self.time()))
        self.assertEqual(found, {'L1': ('needs_review', result.TWO_PRIMARIES.format(others='L2', provider='crna')),
                                 'L2': ('needs_answer', None)})

    def test_s5_an_add_on_names_a_listed_primary(self):
        primary = (self.APPENDIX, 'ready', self.time())
        self.assertEqual(self.rows(primary, ('99100', 'ready', self.qualifying('L1'))),
                         {'L1': ('ready', None), 'L2': ('ready', None)})
        for name, lines, text in (
                ('no such line', [primary, ('99100', 'ready', self.qualifying('L5'))], result.ADD_ON_NO_LINE),
                ('itself', [primary, ('99100', 'ready', self.qualifying('L2'))], result.ADD_ON_TO_AN_ADD_ON),
                ('an add-on', [primary, ('01953', 'ready', self.time(add_on_to='L1', minutes=30,
                                                                     segments=(('15:38', '16:08'),))),
                               ('99100', 'ready', self.qualifying('L2'))], result.ADD_ON_TO_AN_ADD_ON),
                ('not supported', [(self.APPENDIX, 'not_supported', self.time()),
                                   ('99100', 'ready', self.qualifying('L1'))], result.ADD_ON_TO_NOT_SUPPORTED),
                ('unread', [(self.APPENDIX, 'ready', {**self.time(), 'mode': 'MAC'}),
                            ('99100', 'ready', self.qualifying('L1'))], result.ADD_ON_TO_UNREAD)):
            with self.subTest(name):
                held = self.rows(*lines)
                label = f'L{len(lines)}'
                named = lines[-1][2]['add_on_to']
                self.assertEqual(held[label], ('needs_review', text.format(primary=named)))
        # a waiting add-on is not moved; a missed code naming a listed primary is read the same way, never ready
        held = self.rows(primary, ('99100', 'needs_answer', self.qualifying('L5')))
        self.assertEqual(held['L2'], ('needs_answer', None))
        missed = f.anesthetized(r.missed('99135', 'ready', units=None), self.qualifying('L5'))
        self.assertEqual(self.rows(primary, missed=[missed])['M1'][0], 'needs_review')

    def test_s5_one_code_on_two_providers_time_lines_has_equal_minutes(self):
        crna = (self.APPENDIX, 'ready', self.time())
        doctor = (self.APPENDIX, 'ready', self.time('anesthesiologist', minutes=90, segments=(('14:05', '15:35'),)))
        text = result.MINUTES_APART.format(code=self.APPENDIX, lines='L1, L2', minutes='93, 90')
        self.assertEqual(self.rows(crna, doctor), {'L1': ('needs_review', text), 'L2': ('needs_review', text)})
        self.assertEqual(self.rows(crna, (self.APPENDIX, 'ready', self.time('anesthesiologist'))),
                         {'L1': ('ready', None), 'L2': ('ready', None)})
        # a waiting line of the other provider counts and stays waiting; a line with no minutes differs too
        self.assertEqual(self.rows(crna, (self.APPENDIX, 'needs_answer', doctor[2]))['L1'], ('needs_review', text))
        none = (self.APPENDIX, 'needs_answer', self.time('anesthesiologist', minutes=None, segments=()))
        self.assertEqual(self.rows(crna, none)['L1'],
                         ('needs_review', result.MINUTES_APART.format(code=self.APPENDIX, lines='L1, L2',
                                                                      minutes='93, none')))
        # two codes, or one provider (the primary check's), are no such pair
        self.assertEqual(self.rows(crna, ('01999', 'ready', doctor[2]))['L1'], ('ready', None))

    def test_s5_the_cross_line_sentences_follow_the_line_s_own_and_round_1_s_time_lines_are_the_floor_s(self):
        found = self.rows((self.APPENDIX, 'ready', self.time(minutes=95)),
                          (self.APPENDIX, 'ready', self.time()))
        self.assertEqual(found['L1'], ('needs_review', ' '.join([
            result.TIMES_NOT_THE_SUM.format(minutes=95, total=93),
            result.TWO_PRIMARIES.format(others='L2', provider='crna')])))
        # round 1, asking nothing: the time lines are the floor's (DIRECTION_UNASKED); the qualifying line naming no
        # listed primary, ready, is held
        found = self.rows((self.APPENDIX, 'ready', self.time()), ('99100', 'ready', self.qualifying('L7')),
                          answered=False)
        self.assertEqual(found, {'L1': ('needs_review', result.DIRECTION_UNASKED),
                                 'L2': ('needs_review', result.ADD_ON_NO_LINE.format(primary='L7'))})


class StatedReviewTests(SimpleTestCase):
    """The anesthesia build's S5, item 2 (the plan's section 5: "a review that states different minutes, segments,
    kind, provider or add_on_to holds a ready line"): in an anesthesia round a review placed on a line whose
    correct_anesthesia states one of those five otherwise than the line's block (each read as the block's own reading
    reads it) holds a ready line - needs_review, CPT Studio's sentence naming the fields in the form's order -, and one
    that is no object can only hold; left out, null or blank it states nothing, as does a field it leaves out, writes
    blank, or writes null where the form gives the field no null; the other four fields are not read. Every other
    status, every other round, and a line whose own block does not read are as before. Synthetic values in the code
    shape, never coding advice."""

    def row(self, stated, *, status='ready', block=None, answered=True, verdict='agree', anesthesia=True,
            **review_fields):
        """The row of a one-line round whose line carries ``block`` (f.anesthesia() by default) and whose review, saying
        ``verdict``, states ``stated`` as its correct_anesthesia (left out for the sentinel 'absent')."""
        reader, checker = round_of([coded(TIME, status, block)])
        review = checker['reviews'][0]
        review.update(verdict=verdict, **review_fields)
        if stated != 'absent':
            review['correct_anesthesia'] = stated
        if not anesthesia:
            reader = stripped(reader)
        (row,) = combine(reader, checker, diagnoses=True, anesthesia=anesthesia, answered=answered)['codes']
        return row

    def assert_stated(self, stated, *names, **kwargs):
        row = self.row(stated, **kwargs)
        text = result.STATED_ANESTHESIA.format(fields=result._and(list(names))) if names else None
        self.assertEqual((row['status'], row.get('studio_reason')), ('needs_review', text) if text else ('ready', None))

    def test_s5_each_of_the_five_fields_stated_otherwise_holds_a_ready_line(self):
        block = f.anesthesia()
        for changes, name in (({'minutes': 25}, 'its minutes'),
                              ({'segments': [{'start': '08:02', 'stop': '08:25'}]}, 'its time segments'),
                              ({'kind': 'separate'}, 'its kind'),
                              ({'provider': 'anesthesiologist'}, 'its provider'),
                              ({'add_on_to': 'L1'}, 'the line it is an add-on to')):
            with self.subTest(changes=changes):
                self.assert_stated({**block, **changes}, name)
        self.assert_stated({**block, 'minutes': 25, 'provider': 'anesthesiologist', 'segments': []},
                           'its minutes', 'its time segments', 'its provider')
        # the stated details as the line's own, or differing only in a field the hold does not read: ready
        self.assert_stated(dict(block))
        self.assert_stated({**block, 'date': '2026-10-04', 'mode': 'general', 'physical_status': 'P3',
                            'procedure': None})
        self.assert_stated({**block, 'minutes': '27'})  # digits, read as the block reads them

    def test_s5_left_out_null_or_blank_states_nothing_and_null_states_no_minutes_or_no_primary(self):
        block = f.anesthesia()
        for stated in ('absent', None, '', '  ', {}):
            with self.subTest(stated=stated):
                self.assert_stated(stated)
        for field in ('kind', 'provider', 'segments'):
            with self.subTest(null=field):
                self.assert_stated({**block, field: None})
        for field in ('minutes', 'add_on_to', 'kind', 'provider'):
            with self.subTest(blank=field):
                self.assert_stated({**block, field: ' '})
        self.assert_stated({**block, 'minutes': None}, 'its minutes')  # the line gives 27: no minutes is other
        self.assert_stated({**block, 'add_on_to': None})  # the line is no add-on either
        # an add-on to L1 (its primary listed first): a review stating no primary is other; no minutes is its own
        add_on = f.anesthesia('qualifying', add_on_to='L1', segments=(), minutes=None)
        for stated, expected in (({**add_on, 'add_on_to': None}, 'the line it is an add-on to'),
                                 ({**add_on, 'minutes': None}, None)):
            reader, checker = round_of([coded(CANDIDATE, 'ready', f.anesthesia()), coded(QUALIFYING, 'ready', add_on)])
            checker['reviews'][1]['correct_anesthesia'] = stated
            rows = combine(reader, checker, diagnoses=True, anesthesia=True, answered=True)['codes']
            self.assertEqual([(row['status'], row.get('studio_reason')) for row in rows], [('ready', None), (
                ('needs_review', result.STATED_ANESTHESIA.format(fields=expected)) if expected else ('ready', None))])

    def test_s5_a_value_that_cannot_be_read_can_only_hold(self):
        block = f.anesthesia()
        for stated in ('same as listed', ['time'], 27, True):
            with self.subTest(stated=stated):
                row = self.row(stated)
                self.assertEqual((row['status'], row['studio_reason']),
                                 ('needs_review', result.STATED_ANESTHESIA_UNREAD))
        for changes, name in (({'minutes': 'twenty-seven'}, 'its minutes'), ({'minutes': -1}, 'its minutes'),
                              ({'minutes': 27.0}, 'its minutes'),
                              ({'segments': '08:02-08:29'}, 'its time segments'),
                              ({'segments': [{'start': '08:02', 'stop': None}]}, 'its time segments'),
                              ({'kind': 'Time'}, 'its kind'), ({'provider': 7}, 'its provider'),
                              ({'add_on_to': ['L1']}, 'the line it is an add-on to')):
            with self.subTest(changes=changes):
                self.assert_stated({**block, **changes}, name)

    def test_s5_only_a_ready_line_moves_and_nothing_else_of_it_changes(self):
        other = {**f.anesthesia(), 'minutes': 25}
        for status, verdict, expected in (('needs_answer', 'agree', 'needs_answer'),
                                          ('not_supported', 'agree', 'not_supported'),
                                          ('ready', 'disagree', 'needs_review')):
            with self.subTest(status=status, verdict=verdict):
                row = self.row(other, status=status, verdict=verdict)
                self.assertEqual((row['status'], row.get('studio_reason')), (expected, None))
        held, plain = self.row(other), self.row(other, anesthesia=False)
        self.assertEqual(plain['status'], 'ready')  # every other round reads none of it
        self.assertEqual(without(held, 'status', 'studio_reason', 'anesthesia'), without(plain, 'status'))
        self.assertEqual(held['anesthesia'], f.anesthesia())  # the line's own block, never the review's
        # kept on the second check, read whole as a line's block (the anesthesia build's S6, the surfaces' step;
        # amended on purpose: S5 copied nothing there)
        self.assertNotIn('correct_anesthesia', json.dumps(held['second_check']))
        self.assertEqual(held['second_check']['anesthesia'], result.anesthesia_block(other))
        # a line whose own block does not read is the unread block's rule's alone
        row = self.row(other, block={**f.anesthesia(), 'mode': 'MAC'})
        self.assertEqual((row['status'], row['studio_reason']), ('needs_review', result.ANESTHESIA_UNREAD))
        # round 1: a time line is the floor's, as S2 built it; a ready line of no time is held the same way
        row = self.row(other, answered=False)
        self.assertEqual((row['status'], row['studio_reason']), ('needs_review', result.DIRECTION_UNASKED))
        separate = f.anesthesia('separate', segments=(), minutes=None)
        row = self.row({**separate, 'provider': 'anesthesiologist'}, block=separate, answered=False)
        self.assertEqual((row['status'], row['studio_reason']),
                         ('needs_review', result.STATED_ANESTHESIA.format(fields='its provider')))

    def test_s5_the_block_s_own_sentences_come_first_and_a_review_placed_elsewhere_holds_nothing_here(self):
        block = f.anesthesia(date='2026-09-30')
        reader, checker = round_of([coded(TIME, 'ready', block)])
        checker['reviews'][0]['correct_anesthesia'] = {**block, 'minutes': 25}
        (row,) = combine(reader, checker, diagnoses=True, anesthesia=True, answered=True,
                         service_date=date(2026, 10, 5))['codes']
        self.assertEqual(row['studio_reason'], ' '.join([
            result.DATE_NOT_THE_SERVICE_DATE.format(date='2026-09-30', service='2026-10-05'),
            result.STATED_ANESTHESIA.format(fields='its minutes')]))
        # two lines: the review of L2 states other minutes of L2 alone; L1 stays ready
        items = [coded(TIME, 'ready', f.anesthesia()),
                 coded(CANDIDATE, 'ready', f.anesthesia(provider='anesthesiologist'))]
        reader, checker = round_of(items)
        checker['reviews'][1]['correct_anesthesia'] = {**items[1]['anesthesia'], 'minutes': 25}
        rows = combine(reader, checker, diagnoses=True, anesthesia=True, answered=True)['codes']
        self.assertEqual([(row['line'], row['status'], row.get('studio_reason')) for row in rows],
                         [('L1', 'ready', None),
                          ('L2', 'needs_review', result.STATED_ANESTHESIA.format(fields='its minutes'))])


# --- S8's repair (the lead's D1176; the rulings' Clarification 11) ----------------------------------------------------
# The refutation's probes (build/s8/passes/test_lens_l4_probe.py.kept: A1, A2, A3, A4, C, E and E2) kept as
# regression tests, each run as studio.jobs._code runs a round: the fake coder's two messages read (read_reader,
# read_checker), the sections read (round_reads with ``anesthesia``) and the two combined (combine with
# ``anesthesia``). Synthetic values in the code shape, never coding advice.
END_TIME = 'The record gives no anesthesia end time: at what time did anesthesia care end?'


def s8_line(code, status, block, *, units=None, modifiers=(), question_ids=()):
    """A reader line carrying ``block``, its pointer D1 and the question ids it names."""
    return {**f.anesthetized(f.code(code, status, units=units, modifiers=modifiers), block),
            'question_ids': list(question_ids), 'diagnosis_pointers': ['D1']}


def s8_agreeing(label, item):
    """A review placed on ``label`` stating exactly the line's own code, units, modifiers, status and block."""
    return {**r.review(label, item['code'], 'agree', status=item['status']), 'correct_units': item['units'],
            'correct_modifiers': list(item['modifiers']), 'correct_diagnosis_pointers': ['D1'],
            'question_ids': list(item.get('question_ids') or ()), 'correct_anesthesia': item['anesthesia']}


def s8_answers(items, *, questions=(), reviews=None, diagnosis=None):
    """(reader, checker) as the anesthesia form gives them: ``items`` the reader's lines asking ``questions``, each
    agreed to exactly unless ``reviews`` is given; D1 Z12.11 (or ``diagnosis``) agreed to."""
    diagnosis = diagnosis or f.diagnosis('Z12.11', 'ready', reason='The visit is a screening colonoscopy.')
    reader = f.reader_result(items, questions=list(questions), diagnoses=[diagnosis])
    checker = f.checker_result(reviews if reviews is not None else
                               [s8_agreeing(f'L{number}', item) for number, item in enumerate(items, start=1)],
                               diagnosis_reviews=[f.dx_review('D1', diagnosis['code'], status=diagnosis['status'],
                                                              question_ids=diagnosis['question_ids'])],
                               missed_diagnoses=[])
    return f.formed(reader, 'reader'), f.formed(checker, 'checker')


def s8_round(reader, checker, *, answered, prior=None, anesthesia=True, service_date=None):
    """studio.jobs._code's reading of one round, from the fake coder's two messages on; ``prior`` given to combine only
    when it is given (studio.jobs gives it to every answered anesthesia round)."""
    reader_message, checker_message = r.dx_reader_message(reader), r.dx_checker_message(checker)
    parsed_reader, parsed_checker = result.read_reader(reader_message), result.read_checker(checker_message)
    sections_read, reader_read = result.round_reads(reader_message, checker_message, parsed_reader, parsed_checker,
                                                    anesthesia=anesthesia)
    return result.combine(parsed_reader, parsed_checker, diagnoses=True, sections_read=sections_read,
                          reader_read=reader_read, anesthesia=anesthesia, answered=answered, service_date=service_date,
                          **({} if prior is None else {'prior': prior}))


def s8_rows(combined):
    return [(row['line'], row['status'], row.get('studio_reason')) for row in combined['codes']]


class DirectionPricedLineFloorTests(SimpleTestCase):
    """S8's repair, L4-1 (the lead's D1176 (2); the rulings' Clarification 11): the floor holds, besides a line whose
    block declares the kind time, every anesthesia line whose own modifiers carry a pricing modifier that depends on the
    direction facts - AA, AD, QK, QX, QY or QZ - whatever kind its block declares, read from the line's own modifiers
    (letter case, white space and the marks between two modifiers written as one text aside), never its code. Before
    the office answers, such a line waits - on a question that names it, else on CPT Studio's own - and in a round that
    asked the office nothing it goes to a person with DIRECTION_UNASKED, exactly as a time line does. The lens's probes
    A1 (01996 with AA), A2 (an AD supervision line) and A4 (the 01953 add-on) kept as regression tests."""

    NO_TIME = f.anesthesia('no_time', provider='anesthesiologist', segments=(), minutes=None, mode='epidural')

    def test_l4_1_a_no_time_line_whose_modifiers_rest_on_the_direction_facts_never_decides_before_the_office(self):
        item = s8_line('01996', 'ready', self.NO_TIME, units=1, modifiers=['AA'])
        reader, checker = s8_answers([item])
        got = s8_round(reader, checker, answered=False)
        self.assertEqual(s8_rows(got), [('L1', 'needs_review', result.DIRECTION_UNASKED)])
        self.assertEqual((got['questions'], derived(got)), ([], state.NEEDS_REVIEW))
        # the direction question asked about it: it waits on that question
        item = s8_line('01996', 'ready', self.NO_TIME, units=1, modifiers=['AA'], question_ids=['Q1'])
        reader, checker = s8_answers([item], questions=[{'id': 'Q1', 'question': DIRECTION, 'affects': ['L1']}])
        got = s8_round(reader, checker, answered=False)
        self.assertEqual(s8_rows(got), [('L1', 'needs_answer', None)])
        self.assertEqual([(q['text'], q['lines']) for q in got['questions']], [(DIRECTION, ['L1'])])
        self.assertEqual((derived(got), decisions.allowed_actions(got['codes'][0], None, True)),
                         (state.AWAITING_ANSWER, []))
        self.assertEqual((got['codes'][0]['modifiers'], got['codes'][0]['units']), (['AA'], 1))  # never changed

    def test_l4_1_a_supervision_line_waits_with_its_nurse_anesthetist_s_line(self):
        supervision = f.anesthesia('no_time', provider='anesthesiologist', segments=(), minutes=None, mode='general',
                                   physical_status='P3')
        crna = f.anesthesia('time', provider='crna', segments=(('13:10', '15:40'),), minutes=150, mode='general',
                            physical_status='P3')
        for affects in (['L2'], ['L1', 'L2']):
            with self.subTest(affects=affects):
                items = [s8_line('00537', 'ready', supervision, units=1, modifiers=['AD', 'P3']),
                         s8_line('00537', 'needs_answer', crna, modifiers=['QX', 'P3'], question_ids=['Q1'])]
                reader, checker = s8_answers(items, questions=[{'id': 'Q1', 'question': DIRECTION,
                                                                'affects': affects}])
                got = s8_round(reader, checker, answered=False)
                self.assertEqual(s8_rows(got), [('L1', 'needs_answer', None), ('L2', 'needs_answer', None)])
                self.assertEqual(derived(got), state.AWAITING_ANSWER)
                expected = [(DIRECTION, affects)] if affects == ['L1', 'L2'] else [
                    (DIRECTION, ['L2']), (result.UNASKED_QUESTION.format(code='00537'), ['L1'])]
                self.assertEqual([(q['text'], q['lines']) for q in got['questions']], expected)

    def test_l4_1_an_add_on_of_no_time_waits_as_its_time_primary_does(self):
        primary = f.anesthesia('time', provider='anesthesiologist', segments=(('10:00', '11:30'),), minutes=90,
                               mode='general', physical_status='P3')
        add_on = f.anesthesia('no_time', provider='anesthesiologist', add_on_to='L1', segments=(), minutes=None,
                              mode='general', physical_status='P3')
        for asked in (True, False):
            with self.subTest(asked=asked):
                items = [s8_line('01952', 'needs_answer' if asked else 'ready', primary, modifiers=['AA', 'P3'],
                                 question_ids=['Q1'] if asked else ()),
                         s8_line('01953', 'ready', add_on, units=2, modifiers=['AA', 'P3'])]
                questions = [{'id': 'Q1', 'question': DIRECTION, 'affects': ['L1']}] if asked else []
                reader, checker = s8_answers(items, questions=questions)
                got = s8_round(reader, checker, answered=False)
                self.assertEqual(s8_rows(got), [('L1', 'needs_answer', None), ('L2', 'needs_answer', None)] if asked
                                 else [('L1', 'needs_review', result.DIRECTION_UNASKED),
                                       ('L2', 'needs_review', result.DIRECTION_UNASKED)])

    def test_the_line_s_own_modifiers_alone_decide_it_and_every_other_line_is_read_as_before(self):
        diagnosis = f.diagnosis('K63.5', 'needs_answer', question_ids=['Q2'])
        asked = [{'id': 'Q2', 'question': 'Was the lesion confirmed?', 'affects': ['D1']}]
        for name, modifiers, waits in (('AA', ['AA'], True), ('aa, spaced', [' aa '], True),
                                       ('one text holding two', ['QZ-P2'], True), ('a list of QK', ['QK', 'P2'], True),
                                       ('QY', ['QY'], True), ('QX', ['QX'], True), ('AD', ['AD'], True),
                                       ('QZ', ['QZ'], True), ('physical status alone', ['P2'], False),
                                       ('informational alone', ['QS', 'G8'], False), ('none', [], False),
                                       ('a separate line\'s', ['59', 'RT'], False)):
            with self.subTest(modifiers=name):
                block = f.anesthesia('separate', segments=(), minutes=None, provider='anesthesiologist')
                item = s8_line(BLOCK, 'ready', block, units=1, modifiers=modifiers)
                reader, checker = s8_answers([item], questions=asked, diagnosis=diagnosis)
                got = s8_round(reader, checker, answered=False)
                self.assertEqual(s8_rows(got)[0][1], 'needs_answer' if waits else 'ready')
                # the same answers' DX round reads no block and no modifier for it
                dx = s8_round(reader, checker, answered=False, anesthesia=False)
                self.assertEqual(dx['codes'][0]['status'], 'ready')
        # a line ruled not_supported is never moved by the floor
        item = s8_line(CANDIDATE, 'not_supported', self.NO_TIME, units=1, modifiers=['AA'])
        reader, checker = s8_answers([item], questions=asked, diagnosis=diagnosis)
        self.assertEqual(s8_rows(s8_round(reader, checker, answered=False)), [('L1', 'not_supported', None)])


def s8_previous(items, *, questions=(), answers=(), diagnosis=None):
    """The previous round as studio.jobs reads it: round 1 of ``items`` asking ``questions`` combined as stored - its
    questions and code rows -, the office having answered the questions whose texts ``answers`` gives:
    result.prior_round of them. (prior, round 1's combination)."""
    reader, checker = s8_answers(items, questions=questions, diagnosis=diagnosis)
    first = s8_round(reader, checker, answered=False)
    return result.prior_round(first['questions'], first['codes'], list(answers)), first


class AnswersReleaseOnlyWhatTheyAnswerTests(SimpleTestCase):
    """S8's repair, L1-CLIN-1 and L4-2 (the lead's D1176 (1); the rulings' Clarification 11): in an answered round a
    line the floor holds is released only when every question of the previous round that named it - its label or its
    code there -, or that may have asked the direction facts its pricing modifier depends on - one naming no line, or a
    code line there whose own fields rest on them (a time or no_time block, a block that did not read, a pricing
    modifier) -, has an answer; else it waits, needs_answer, with CPT Studio's reason (DIRECTION_UNANSWERED) and a
    question naming it. Matched by the questions' ids and lines, never by their words: an answer is the answer to the
    question of its round it was given for (its round and the question as asked), and two questions of one round that
    cannot be told apart are answered only when both are. The lens's case A (the end time answered, the direction facts
    not) and case B (a diagnosis answered, the line held on CPT Studio's own question) kept as regression tests at the
    combination; tests/test_anesthesia_mode.py runs them through the job."""

    def time_line(self, status, *, modifiers=('QZ', 'P2'), question_ids=(), code=TIME):
        return s8_line(code, status, f.anesthesia(), modifiers=modifiers, question_ids=question_ids)

    def round_two(self, prior, *, items=None, questions=()):
        """Round 2's reads: the guessed pricing modifier listed ready, nothing asked, the checker agreeing."""
        reader, checker = s8_answers(items or [self.time_line('ready')], questions=questions)
        return s8_round(reader, checker, answered=True, prior=prior)

    def case_a(self, answers):
        return s8_previous([self.time_line('needs_answer', question_ids=['Q1', 'Q2'])],
                           questions=[{'id': 'Q1', 'question': DIRECTION, 'affects': ['L1']},
                                      {'id': 'Q2', 'question': END_TIME, 'affects': ['L1']}], answers=answers)

    def test_l1_clin_1_case_a_the_end_time_answered_and_the_direction_facts_not_keeps_the_line_waiting(self):
        prior, first = self.case_a([END_TIME])
        self.assertEqual([(q['id'], q['text']) for q in first['questions']], [('q1', DIRECTION), ('q2', END_TIME)])
        got = self.round_two(prior)
        self.assertEqual(s8_rows(got), [('L1', 'needs_answer', result.DIRECTION_UNANSWERED)])
        self.assertEqual([(q['text'], q['lines'], q['source']) for q in got['questions']],
                         [(result.UNASKED_QUESTION.format(code=TIME), ['L1'], 'studio')])
        self.assertEqual((derived(got), decisions.allowed_actions(got['codes'][0], None, True)),
                         (state.AWAITING_ANSWER, []))
        self.assertEqual(got['codes'][0]['modifiers'], ['QZ', 'P2'])  # never changed
        # every question answered: released, as the answered round read it before
        prior, _first = self.case_a([DIRECTION, END_TIME])
        self.assertEqual(s8_rows(self.round_two(prior)), [('L1', 'ready', None)])

    def test_l1_clin_1_case_b_a_diagnosis_answered_keeps_the_line_held_on_cpt_studio_s_own_question_waiting(self):
        diagnosis = f.diagnosis('K63.5', 'needs_answer', question_ids=['Q1'])
        dx_question = 'What was the reason for the procedure?'
        previous = dict(items=[self.time_line('ready')], diagnosis=diagnosis,
                        questions=[{'id': 'Q1', 'question': dx_question, 'affects': ['D1']}])
        prior, first = s8_previous(**previous, answers=[dx_question])
        self.assertEqual([(q['text'], q['lines'], q['source']) for q in first['questions']],
                         [(dx_question, ['D1'], 'reader'),
                          (result.UNASKED_QUESTION.format(code=TIME), ['L1'], 'studio')])
        self.assertEqual(s8_rows(self.round_two(prior)), [('L1', 'needs_answer', result.DIRECTION_UNANSWERED)])
        # CPT Studio's own question answered too: released; a diagnosis question alone never keeps it
        prior, _first = s8_previous(**previous, answers=[dx_question, result.UNASKED_QUESTION.format(code=TIME)])
        self.assertEqual(s8_rows(self.round_two(prior)), [('L1', 'ready', None)])
        prior, _first = s8_previous(**previous, answers=[result.UNASKED_QUESTION.format(code=TIME)])
        self.assertEqual(s8_rows(self.round_two(prior)), [('L1', 'ready', None)])

    def test_a_question_that_may_have_asked_the_direction_facts_keeps_every_line_resting_on_them(self):
        supervision = f.anesthesia('no_time', provider='anesthesiologist', segments=(), minutes=None, mode='general')
        crna = f.anesthesia(segments=(('13:10', '15:40'),), minutes=150, mode='general')
        items = [s8_line('00537', 'ready', supervision, units=1, modifiers=['AD', 'P3']),
                 s8_line('00537', 'needs_answer', crna, modifiers=['QX', 'P3'], question_ids=['Q1'])]
        questions = [{'id': 'Q1', 'question': DIRECTION, 'affects': ['L2']}]
        own = result.UNASKED_QUESTION.format(code='00537')
        # the office answered CPT Studio's own question about L1, never the direction question about L2
        prior, first = s8_previous(items, questions=questions, answers=[own])
        self.assertEqual([(q['text'], q['lines']) for q in first['questions']], [(DIRECTION, ['L2']), (own, ['L1'])])
        got = self.round_two(prior, items=[s8_line('00537', 'ready', supervision, units=1, modifiers=['AD', 'P3']),
                                           s8_line('00537', 'ready', crna, modifiers=['QX', 'P3'])])
        self.assertEqual(s8_rows(got), [('L1', 'needs_answer', result.DIRECTION_UNANSWERED),
                                        ('L2', 'needs_answer', result.DIRECTION_UNANSWERED)])
        prior, _first = s8_previous(items, questions=questions, answers=[own, DIRECTION])
        self.assertEqual([row[1] for row in s8_rows(self.round_two(prior, items=[
            s8_line('00537', 'ready', supervision, units=1, modifiers=['AD', 'P3']),
            s8_line('00537', 'ready', crna, modifiers=['QX', 'P3'])]))], ['ready', 'ready'])

    def test_a_question_about_another_line_the_direction_facts_rest_on_keeps_a_line_of_another_code(self):
        # the direction question names the primary alone (01952, a time line on AA); the add-on of no time (01953, its
        # own AA) is named by CPT Studio's own question only, which the office answered: the direction question, about
        # a line the direction facts rest on there, may have asked them for the add-on too - its code is another, so
        # only that reading keeps it (the surviving mutant M1c of S8's proof: the supervision case's lines share a code)
        primary = f.anesthesia(provider='anesthesiologist', segments=(('10:00', '11:30'),), minutes=90, mode='general')
        add_on = f.anesthesia('no_time', provider='anesthesiologist', add_on_to='L1', segments=(), minutes=None,
                              mode='general')
        items = [s8_line('01952', 'needs_answer', primary, modifiers=['AA', 'P3'], question_ids=['Q1']),
                 s8_line('01953', 'ready', add_on, units=2, modifiers=['AA', 'P3'])]
        own = result.UNASKED_QUESTION.format(code='01953')
        prior, first = s8_previous(items, questions=[{'id': 'Q1', 'question': DIRECTION, 'affects': ['L1']}],
                                   answers=[own])
        self.assertEqual([(q['text'], q['lines'], q['codes']) for q in first['questions']],
                         [(DIRECTION, ['L1'], ['01952']), (own, ['L2'], ['01953'])])
        self.assertEqual(prior.direction_lines, frozenset({'L1', 'L2'}))
        later = [s8_line('01952', 'needs_answer', primary, modifiers=['AA', 'P3'], question_ids=['Q1']),
                 s8_line('01953', 'ready', add_on, units=2, modifiers=['AA', 'P3'])]
        questions = [{'id': 'Q1', 'question': DIRECTION, 'affects': ['L1']}]
        self.assertEqual(s8_rows(self.round_two(prior, items=later, questions=questions)),
                         [('L1', 'needs_answer', None), ('L2', 'needs_answer', result.DIRECTION_UNANSWERED)])
        prior, _first = s8_previous(items, questions=[{'id': 'Q1', 'question': DIRECTION, 'affects': ['L1']}],
                                    answers=[own, DIRECTION])
        self.assertEqual(s8_rows(self.round_two(prior, items=later, questions=questions)),
                         [('L1', 'needs_answer', None), ('L2', 'ready', None)])

    def test_a_question_naming_no_line_keeps_it_and_one_about_a_line_of_no_direction_fact_does_not(self):
        block = f.anesthesia('separate', segments=(), minutes=None, provider='anesthesiologist', mode='general')
        items = [self.time_line('needs_answer', question_ids=['Q1']), s8_line(BLOCK, 'needs_answer', block, units=1)]
        payer = 'Which payer is this claim for?'
        purpose = 'Did the surgeon ask for the block for pain after surgery?'
        questions = [{'id': 'Q1', 'question': DIRECTION, 'affects': ['L1']},
                     {'id': 'Q2', 'question': payer, 'affects': []},
                     {'id': 'Q3', 'question': purpose, 'affects': ['L2']}]
        later = [self.time_line('ready'), s8_line(BLOCK, 'ready', block, units=1)]
        prior, first = s8_previous(items, questions=questions, answers=[DIRECTION, purpose])
        self.assertEqual([(q['text'], q['lines']) for q in first['questions']],
                         [(DIRECTION, ['L1']), (payer, []), (purpose, ['L2'])])
        self.assertEqual(s8_rows(self.round_two(prior, items=later)),
                         [('L1', 'needs_answer', result.DIRECTION_UNANSWERED), ('L2', 'ready', None)])
        prior, _first = s8_previous(items, questions=questions, answers=[DIRECTION, payer])
        self.assertEqual(s8_rows(self.round_two(prior, items=later)), [('L1', 'ready', None), ('L2', 'ready', None)])

    def test_a_line_is_matched_by_its_code_as_well_as_its_label_and_an_unreadable_previous_round_keeps_it(self):
        block = f.anesthesia('separate', segments=(), minutes=None, provider='anesthesiologist', mode='general')
        # round 1 listed the time code second, as a line of no direction fact (no time, no pricing modifier); round 2
        # lists it first: the question about it named L2 there, and only its code ties it to round 2's L1
        items = [s8_line(BLOCK, 'ready', block, units=1),
                 s8_line(TIME, 'needs_answer', block, units=1, question_ids=['Q1'])]
        prior, first = s8_previous(items, questions=[{'id': 'Q1', 'question': END_TIME, 'affects': ['L2']}])
        self.assertEqual([(q['text'], q['lines'], q['codes']) for q in first['questions']],
                         [(END_TIME, ['L2'], [TIME])])
        self.assertEqual(prior.direction_lines, frozenset())
        self.assertEqual(s8_rows(self.round_two(prior)), [('L1', 'needs_answer', result.DIRECTION_UNANSWERED)])
        prior, _first = s8_previous(items, questions=[{'id': 'Q1', 'question': END_TIME, 'affects': ['L2']}],
                                    answers=[END_TIME])
        self.assertEqual(s8_rows(self.round_two(prior)), [('L1', 'ready', None)])
        for questions, codes in ((None, None), ('not a list', []), (None, [])):
            with self.subTest(questions=questions):
                unknown = result.prior_round(questions, codes, [])
                self.assertEqual(s8_rows(self.round_two(unknown)),
                                 [('L1', 'needs_answer', result.DIRECTION_UNANSWERED)])

    def test_two_questions_that_cannot_be_told_apart_count_as_answered_only_when_both_are(self):
        same = 'What does the coding review need to know?'
        questions = [{'id': 'q1', 'text': same, 'lines': ['L1'], 'codes': [TIME], 'source': 'reader'},
                     {'id': 'q2', 'text': same, 'lines': ['D1'], 'codes': ['Z12.11'], 'source': 'studio'}]
        codes = [{'line': 'L1', 'code': TIME, 'modifiers': ['QZ', 'P2'], 'status': 'needs_answer',
                  'anesthesia': f.anesthesia()}]
        self.assertEqual([q.answered for q in result.prior_round(questions, codes, [same]).questions], [False, False])
        self.assertEqual(s8_rows(self.round_two(result.prior_round(questions, codes, [same]))),
                         [('L1', 'needs_answer', result.DIRECTION_UNANSWERED)])
        both = result.prior_round(questions, codes, [same, same])
        self.assertEqual([(q.id, q.answered) for q in both.questions], [('q1', True), ('q2', True)])
        self.assertEqual(s8_rows(self.round_two(both)), [('L1', 'ready', None)])
        # a question with a blank text was never shown, so never answerable: it keeps nothing
        blank = [{**questions[0], 'text': ' \ufeff '}]
        self.assertEqual(result.prior_round(blank, codes, []).questions, ())
        self.assertEqual(s8_rows(self.round_two(result.prior_round(blank, codes, []))), [('L1', 'ready', None)])

    def test_round_one_and_every_other_round_are_read_as_before(self):
        prior, _first = self.case_a([END_TIME])
        reader, checker = s8_answers([self.time_line('ready')])
        # round 1: the floor, as S2 built it - the prior is never read before the office answers
        self.assertEqual(s8_rows(s8_round(reader, checker, answered=False, prior=prior)),
                         [('L1', 'needs_review', result.DIRECTION_UNASKED)])
        # the same answers' DX round reads none of it
        dx = s8_round(reader, checker, answered=True, prior=prior, anesthesia=False)
        self.assertEqual(dx, s8_round(reader, checker, answered=True, anesthesia=False))
        self.assertEqual(s8_rows(dx), [('L1', 'ready', None)])
        # a line waiting by its own reads waits on its own question as before, and a not_supported line is never moved
        later = [self.time_line('needs_answer', question_ids=['Q1']),
                 self.time_line('not_supported', code=CANDIDATE, modifiers=())]
        got = self.round_two(prior, items=later, questions=[{'id': 'Q1', 'question': DIRECTION, 'affects': ['L1']}])
        self.assertEqual(s8_rows(got), [('L1', 'needs_answer', None), ('L2', 'not_supported', None)])


class InformationalModifiersInAnyOrderTests(SimpleTestCase):
    """S8's repair, L4-4 (the lead's D1176 (4); the rulings' Clarification 11): the texts order the pricing modifier
    first and the physical status last, and nothing between them, so in an anesthesia round two reads that give the same
    first and the same last modifier and the same modifiers between them in any order agree; another first or last
    modifier, or other modifiers between, still differ. The lens's probe C (dossier case 19's key, pair E) kept as a
    regression test."""

    LINE = {'code': '00811', 'units': None, 'modifiers': ['QZ', 'QS', 'PT', 'P2'], 'listed_status': 'ready'}

    def test_l4_4_said_reads_the_first_and_the_last_in_place_and_those_between_in_any_order(self):
        for written, agrees in ((['QZ', 'PT', 'QS', 'P2'], True), (['qz', ' PT', 'QS ', 'P2'], True),
                                (['QZ', 'QS', 'PT', 'P2'], True), (['QS', 'QZ', 'PT', 'P2'], False),
                                (['QZ', 'QS', 'P2', 'PT'], False), (['QZ', 'QS', 'QS', 'P2'], False),
                                (['QZ', 'QS', 'PT', 'PT', 'P2'], False), (['QZ', 'QS', 'P2'], False),
                                (['P2', 'QS', 'PT', 'QZ'], False)):
            with self.subTest(written=written):
                said = result._said({'correct_modifiers': written}, self.LINE, ('correct_modifiers',), ordered=True)
                self.assertIs(said['correct_modifiers'], agrees)

    def test_l4_4_case_19_s_key_both_orders_of_its_informational_modifiers_are_ready(self):
        for text in (prompts.READER_SYSTEM_ANES, prompts.CHECKER_SYSTEM_ANES):
            self.assertIn('the pricing modifier first, then informational ones, physical status last', text)
        block = f.anesthesia(segments=(('09:00', '09:31'),), minutes=31)
        item = s8_line('00811', 'ready', block, modifiers=['QZ', 'QS', 'PT', 'P2'])
        reader, checker = s8_answers([item])
        checker['reviews'][0]['correct_modifiers'] = ['QZ', 'PT', 'QS', 'P2']
        got = s8_round(reader, checker, answered=True)
        self.assertEqual(s8_rows(got), [('L1', 'ready', None)])
        self.assertEqual(got['codes'][0]['modifiers'], ['QZ', 'QS', 'PT', 'P2'])  # as the reader wrote them
        # the pricing modifier or the physical status in another place still holds it, as S5 built it
        for other in (['QS', 'QZ', 'PT', 'P2'], ['QZ', 'QS', 'P2', 'PT']):
            with self.subTest(review=other):
                checker['reviews'][0]['correct_modifiers'] = other
                self.assertEqual(s8_rows(s8_round(reader, checker, answered=True)),
                                 [('L1', 'needs_review', result.HELD_WHILE_AGREEING)])


class NoPrimaryFromACandidateBothReadsLeaveTests(SimpleTestCase):
    """S8's repair, L4-5 (the lead's D1176 (5); the rulings' Clarification 11): the one-primary-time-line check never
    counts a line the reader ruled not_supported that the second check also rules not_supported - an agreement stating
    no other status, or a review stating correct_status not_supported whatever its verdict - or leaves unreviewed (no
    review placed on it and none reaching it by its code). The candidate itself is read as before (a person decides an
    unreviewed or disputed one). A candidate the check says is supported, or disputes without a status, still counts.
    The lens's probes E and E2 (case 8's shape) kept as regression tests."""

    CHOSEN = f.anesthesia(provider='anesthesiologist', segments=(('12:00', '14:06'),), minutes=126, mode='general')

    def answers(self, edit=None):
        items = [s8_line('00790', 'ready', self.CHOSEN, modifiers=['AA', 'P2']),
                 s8_line('00731', 'not_supported', self.CHOSEN, modifiers=['AA', 'P2'])]
        reader, checker = s8_answers(items)
        if edit is not None:
            edit(checker['reviews'])
        return reader, checker

    def test_l4_5_an_unreviewed_candidate_or_one_whose_reason_alone_is_disputed_holds_no_primary(self):
        def unreviewed(reviews):
            del reviews[1]

        def reason_disputed(reviews):
            reviews[1].update(verdict='disagree', correct_status='not_supported',
                              reason='Not supported, but the comparison is by base units, not by time.')
        for name, edit in (('unreviewed', unreviewed), ('its reason alone disputed', reason_disputed)):
            with self.subTest(candidate=name):
                got = s8_round(*self.answers(edit), answered=True)
                self.assertEqual(s8_rows(got), [('L1', 'ready', None), ('L2', 'needs_review', None)])
                dx = s8_round(*self.answers(edit), answered=True, anesthesia=False)
                self.assertEqual([row['status'] for row in dx['codes']], ['ready', 'needs_review'])
        # the agreeing review keeps it not_supported, as before
        self.assertEqual(s8_rows(s8_round(*self.answers(), answered=True)),
                         [('L1', 'ready', None), ('L2', 'not_supported', None)])

    def test_a_candidate_the_check_supports_or_disputes_without_a_status_still_counts(self):
        def supported(reviews):
            reviews[1]['correct_status'] = 'ready'

        def disputed(reviews):
            reviews[1].update(verdict='disagree', correct_status=None)

        def reached(reviews):  # its review placed on no line, naming its code
            reviews[1]['line'] = None
        for name, edit in (('supported', supported), ('disputed with no status', disputed),
                           ('reached by its code', reached)):
            with self.subTest(candidate=name):
                (first, second) = s8_round(*self.answers(edit), answered=True)['codes']
                self.assertEqual((first['status'], second['status']), ('needs_review', 'needs_review'))
                self.assertIn(result.TWO_PRIMARIES.format(others='L2', provider='anesthesiologist'),
                              first['studio_reason'])
        # two lines both reads list ready are each held, as S5 built it
        items = [s8_line('00790', 'ready', self.CHOSEN, modifiers=['AA', 'P2']),
                 s8_line('00731', 'ready', self.CHOSEN, modifiers=['AA', 'P2'])]
        got = s8_round(*s8_answers(items), answered=True)
        self.assertEqual([row['status'] for row in got['codes']], ['needs_review', 'needs_review'])
