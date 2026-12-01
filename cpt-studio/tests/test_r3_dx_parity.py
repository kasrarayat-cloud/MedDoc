"""Release 3, F3 (replay parity; R3-7, R3-19): every answer without a diagnosis section reads exactly as release 2 reads
it - codes, questions, problems, citations, the checker's listing and the console's lists - under release 3's
studio/fable/result.py, both as a round coded with ICD-10 off reads it (``diagnoses`` False: release 2's reading, with
no exception) and as one coded with ICD-10 on would (``diagnoses`` True: an empty diagnosis list, the empty pointer lists
of the checker's listing, and one pinned difference - a marker-like line that is none of the answer's own markers ends
its section, as END does for release 2 (D-X-83: a line led by a section's word, LINE, REVIEW, MISSED, DX, DXREVIEW,
DXMISSED or END, after any list, emphasis or punctuation marks, or by "diagnosis" and a D or E label), so a misfiled
diagnosis review's quote ("REVIEW D1 ...", D-F-41's shape) and the quote after a line led by "DX" go to the document
instead of the code line before them: checked exactly, by giving the oracle the same message with such lines written
as END). Release 3.2 adds one declared difference to the checker's listing with ICD-10 on: the reader's
documentation problems (fix 2's second half, D-R32-T3 (b)), which must be exactly the problems release 2 shows for the
answer. The oracle is release 2's own result.py, pinned by its blob (tests/support/release2.py), never skipped.

The corpus here is every recorded answer of the test support (tests.support.rounds' and tests.test_coding_job's pairs,
tests.test_request_identity's release-1 pair) crossed with each other and with crafted answers that exercise the reading's
edges (question ids, inline question objects, unmatched, unplaced and D-labelled reviews, odd units, modifiers and
reasons), each sent as both test builders write it and inside crafted sections holding the lines release 3's wider end
rule must leave alone ("Diagnosis: polyp", "End-stage", headings, rules, fences, END) and the lines it ends ("DX:
polyp", "Review of systems"). The suite-wide corpus - every
answer the whole test suite routes through the reader - is harvested once after the hold (lane C's AFTER-HOLD.md) and
its count of differences recorded; this module is the gate that stays. Synthetic text only."""
import copy
import itertools

from django.test import SimpleTestCase

from studio.fable import result
from tests import test_coding_job
from tests import test_request_identity as identity
from tests.support import coding as f
from tests.support import rounds as r
from tests.support import release2

# crafted readers and checkers in release 2's shape (no diagnoses): the reading's edges
READER_IDS = f.reader_result(
    [{**f.code('45385'), 'question_ids': ['Q1', {'id': 'Q2', 'question': 'Which site?'}, 7, None, {'x': 1}]},
     {**f.code('45380', 'needs_answer'), 'question': {'id': 'Q3', 'question': 'Was a biopsy taken?'}},
     {**f.code('43239', 'not_supported', units='2', modifiers=[59, ' ', 'PT']), 'reason': ['Not', 'documented.']}],
    questions=[{'id': 'Q1', 'question': 'Was the polyp removed whole?', 'affects': ['L1', '45380']},
               {'question': 'An unnumbered question?', 'affects': 45385}, 'A plain-text question'],
    problems=['Unsigned.', {'problem': 'no date'}, 3])
# the D-labelled review filed in "reviews" (D-F-41's shape) comes straight after the review of L1, so its REVIEW D1 line
# follows a section release 2 leaves open: the pinned difference shows in this corpus (refutation round 1,
# C-r1-falsegreen-1 - after REVIEW L0 99999, a section release 2 already ends, it never could)
CHECKER_EDGES = f.checker_result(
    [r.review('L1', '45385', 'agree'), {**f.review('K63.5', 'agree'), 'line': 'D1'},
     r.review('L2', '45380', 'disagree', status='needs_answer'),
     f.review('43239', 'agree'), f.review('99999', 'disagree', reason='Placed nowhere.'),
     {**r.review('L3', '43239', 'Agree'), 'question_ids': ['Q1', 'C1']}],
    missed=[r.missed('45378', question={'id': 'C2', 'question': 'Was the cecum reached?'})],
    questions=[{'id': 'C1', 'question': 'Was the polyp removed whole?', 'affects': ['L1']},
               {'id': 'q1', 'question': 'A checker question sharing an id', 'affects': ['M1']}])
# a checker whose exact agreement with L1 writes its own question, with no id - D-R32-1 (a) as amended by refutation
# round 1 (L-r1-0-4) holds such a line - and an agreeing review of L3, which (b) reads on a not_supported L3; crossed
# with every reader, so the written-out ruling below is held to the amended rule (refutation round 2, L-r2-1-1)
CHECKER_ASKS = f.checker_result([r.review('L1', '45385', 'agree', question='Was it removed whole?'),
                                 r.review('L2', '45380', 'agree'), r.review('L3', '43239', 'agree')])
# a reader whose ready lines write on themselves only references that name no question - L1 an id naming none (its one
# question written as plain text, with no id), L3 an item of question_ids naming nothing - beside L2, whose
# question_ids name nothing at all: D-R32-1 (a) as amended by refutation round 2 (L-r2-0-0) holds L1 and L3 wherever
# release 2 keeps them ready, never L2 for its own references (CHECKER_ASKS' exact agreement with L2 was that control
# until the merged fix's refutation round 1, F-r1-0-2: the plain-text question names no line, so beside CHECKER_ASKS
# L2 is held for that; tests/test_r3_dx_result.py's controls keep L-r2-0-0's, in rounds that ask nothing)
READER_ASKS = f.reader_result(
    [{**f.code('45385'), 'question_ids': ['Q9']}, {**f.code('45380'), 'question_ids': [None, '']},
     {**f.code('43239'), 'question_ids': [{'text': 'Was a biopsy taken?'}]}],
    questions=['A plain-text question'])
# READER_ASKS' three lines with no question of the round at all (the merged fix's refutation round 1, F-r1-0-2): since
# a question naming no line holds every ready line, READER_ASKS' plain-text question holds all its lines, so round
# 2's case (L-r2-0-0) needs a reader that asks nothing - L1 and L3 held by their own references wherever release 2
# keeps them ready, never L2, whose question_ids name nothing (CHECKER_ASKS' exact agreement with L2 is that control)
READER_REFS = f.reader_result([dict(item) for item in READER_ASKS['codes']], questions=[])
READERS = {'rounds.READER': r.READER, 'coding_job.READER': test_coding_job.READER,
           'identity.RELEASE_1_READER': identity.RELEASE_1_READER, 'READER_IDS': READER_IDS, 'READER_ASKS': READER_ASKS,
           'READER_REFS': READER_REFS}
CHECKERS = {'rounds.CHECKER': r.CHECKER, 'coding_job.CHECKER': test_coding_job.CHECKER,
            'identity.RELEASE_1_CHECKER': identity.RELEASE_1_CHECKER, 'CHECKER_EDGES': CHECKER_EDGES,
            'CHECKER_ASKS': CHECKER_ASKS}
# lines release 3's reading must not take for a section's end: led by no section's word (D-X-83) - among them, after
# "diagnosis", a diagnosis code: dotted, and with a letter after its digits (a rule that reads a code's start as a label
# takes them: refutation rounds 1 and 2, C-r1-falsegreen-1, C-r2-repairs-0) - or by a word that only begins like one
LEFT_ALONE = ('Diagnosis: polyp', 'The diagnosis is K63.5.', 'ICD-10-CM is not coded in this answer.',
              'D1 vitamin is not relevant here.', 'Diagnosis: D12.5 (tubular adenoma)',
              'Diagnosis - D3A.020 benign carcinoid of the appendix', 'Diagnosis: E11.9 type 2 diabetes',
              'End-stage renal disease is not documented.', 'Endoscopy reached the cecum.',
              'Reviewed with the attending.', 'Line-by-line reading of the note.',
              'DXA scan is not part of this visit.',
              # refutation round 3: what the widened rule (the line folded, hyphens joining words, list letters in
              # parts, the word written longer) must leave alone
              'Review-of-systems negative.', 'DX-reviewed by the attending.', 'End-to-end anastomosis was patent.',
              'X-ray review is not part of this visit.', 'e.g. the polyp was removed whole.',
              '\u03b1-fetoprotein was normal.', '<b>Impression</b>: two polyps.', 'A-line placement was confirmed.')
# lines led by a section's word that are no marker (D-X-83: marker-like): with ICD-10 on each ends its section, as END
# does, whatever follows the word - a code of any letter, a label, prose; release 2 ends only some of them
MARKER_LED = ('DX: sigmoid polyp, see the impression', 'Dx of a polyp', 'DX: K63.5, the sigmoid polyp',
              'DX: Z1211, encounter for screening', 'DX: D12.5, benign neoplasm of the sigmoid colon',
              'Dx - E11.9 type 2 diabetes', 'DX: M17.11, osteoarthritis of the knee', '**DX**: polyp of the sigmoid',
              'DX: D3A.026, benign carcinoid tumor of the rectum', 'DX M1A.9XX0 chronic gout',
              'Review of systems is negative.', 'End of the analysis.', '• DX D1 K63.5',
              # refutation round 3: a hyphen joining the checker's words, a list number of another script, emphasis
              # inside the word, markup, the word written longer, a label's number after "diagnosis"
              'DX-REVIEW D1 K63.5', '\u2460 DX D1 K63.5', '**D**X D1 K63.5', '<b>DX D1 K63.5</b>', 'DXREV D1 K63.5',
              'Diagnosis 1: K63.5', 'D\u2010X D1 K63.5', '&nbsp;DX D1 K63.5')
# lines release 2 already takes for a section's end, which must end it the same way in both modes
ENDING = ('# Heading', '**Summary**', '---', 'Line 2 45380', 'END', '```')


def crafted_reader_message(reader):
    """A reader answer whose sections hold every LEFT_ALONE and MARKER_LED line and, after them, the ENDING lines in
    turn."""
    blocks = [f.text_block('I read the whole note.\n')]
    for number, item in enumerate(reader.get('codes', []), start=1):
        blocks.append(f.text_block(f"\nLINE L{number} {item['code']}\n"))
        blocks.append(f.text_block('First fact.', [f.page_cite('removed by cold snare', 1)]))
        for line in LEFT_ALONE + MARKER_LED:
            blocks.append(f.text_block(f'\n{line}\n'))
            blocks.append(f.text_block('A fact after it.', [f.page_cite(f'after {line[:12]}', 1)]))
        ending = ENDING[(number - 1) % len(ENDING)]
        blocks.append(f.text_block(f'\n{ending}\n'))
        blocks.append(f.text_block('A fact after an end.', [f.page_cite(f'after {ending}', 2)]))
    blocks.append(f.text_block(f.fenced(reader)))
    return f.message(blocks)


def crafted_checker_message(checker):
    blocks = [f.text_block('I read the whole note first.\n')]
    for item in checker.get('reviews', []):
        line = item.get('line') if isinstance(item.get('line'), str) else 'L0'
        blocks.append(f.text_block(f"\nREVIEW {line} {item['code']}\n"))
        for prose in LEFT_ALONE + MARKER_LED:
            blocks.append(f.text_block(f'\n{prose}\n'))
            blocks.append(f.text_block('Checked.', [f.page_cite(f'review {prose[:10]}', 2)]))
    blocks.append(f.text_block(f.fenced(checker)))
    return f.message(blocks)


def ended(message, role, codes):
    """(``message`` with each line release 3's reading with ICD-10 on takes for a section's end written as END - a
    marker-like line (result._section_like_at, D-X-83) that is none of the ``role``'s own exact markers for a line of
    ``codes`` (citations' line codes) nor END (result._place), before the final answer starts -, the lines
    rewritten). Release 2's reading of the rewritten message is what release 3's reading with ICD-10 on must give: the
    marker-like rule is the one difference, and it only ever ends a section (a quote then goes to the document, never
    to another line). This transform reads the same rule it stands for, so it cannot see a widened rule by itself: the
    test asserts the lines it rewrites against a fixed set (MAY_END), which sees a widened rule only on the corpus's
    own lines - LEFT_ALONE is there for that, and holds the lines led by no section's word that a widened rule would
    take first."""
    text = result.message_text(message)
    final = result.final_answer(text)
    limit = final[1] if final is not None else len(text)
    taken, blocks, offset = [], [], 0
    for block in message['content']:
        if block.get('type') == 'text' and isinstance(block.get('text'), str):
            lines, rewritten, at = block['text'].split('\n'), [], offset
            for line in lines:
                # the rule as the reader reads it (refutation round 3: the line as written and folded); a line
                # with another line break inside it would be ended where its marker-like part starts, not at its
                # start - the corpus holds none, and the transform says so rather than assume it
                assert not (at < limit and result._SECTION_BREAK.search(line)), repr(line)
                take = (at < limit and result._place(line, role, codes) is None
                        and result._section_like_at(line) is not None)
                rewritten.append('END' if take else line)
                at += len(line) + 1
            taken += [old for old, new in zip(lines, rewritten) if old != new]
            offset += len(block['text'])
            block = {**block, 'text': '\n'.join(rewritten)}
        blocks.append(block)
    return {**message, 'content': blocks}, taken


# the only lines of the corpus the marker-like rule may take for a section's end: CHECKER_EDGES' D-labelled review,
# filed in "reviews" (its REVIEW marker, as the two builders and the crafted sections write it), the MARKER_LED lines,
# the ENDING line led by "Line", the REVIEW markers the builders write for a review that names no line ("L0", no line:
# release 2 ends them too), and a checker's REVIEW marker naming a line the reader it is crossed with lists with another
# code, or not at all (D-X-83: no exact marker; release 2 files that section under no line either)
MAY_END = {'REVIEW D1 K63.5', *MARKER_LED, 'Line 2 45380', 'REVIEW L0 43239', 'REVIEW L0 99999', 'REVIEW L3 43239',
           'REVIEW L4 43251'}


# Release 3.2 (D-R32-1; FIX-PLAN.json fix 1): the ICD-10-on leg's one declared difference in the combination, written
# out here from the ruling over release 2's own output - never by calling the code it checks: a code line release 2
# keeps ready goes to a person when a question of the round names it (release 2's own question rows say which lines
# each names), a review that belongs to it states another correct_code, correct_units, correct_modifiers or
# correct_status, or - D-R32-1 (a) as amended by refutation round 1, L-r1-0-4 - a review that belongs to it writes a
# question, or a reference to one, on itself (its own text, a question object, any id, an item naming nothing), or -
# as amended by round 2, L-r2-0-0 - the line itself writes such a reference in its question_ids, or - as amended by
# the merged fix's refutation round 1, F-r1-0-2 - a question of the round names no line at all; a
# not_supported line release 2 keeps goes to a person when a review of it gives correct_status ready or needs_answer
# and no other code; each such line carries CPT Studio's sentence. The lines it moves are held to a fixed set
# (MAY_HOLD), so a wider rule shows on the corpus's own lines; the ICD-10-off leg stays release 2's exactly (refutation
# round 2, L-r2-1-1: the oracle had kept the build's rule, so it could not tell the amended one from a wider one).
def _stated(item, line):
    """The fields a review ``item`` (as written) states other than ``line`` (a stored row), read as D-R32-1 reads them,
    for the corpus's shapes: a value absent, null or blank states nothing."""
    other = []
    for field in ('correct_code', 'correct_units', 'correct_modifiers', 'correct_status'):
        value = item.get(field)
        if value is None or (isinstance(value, str) and not value.strip()):
            continue
        if field == 'correct_code':
            same = isinstance(value, str) and value.strip().lstrip('+#').upper() == line['code']
        elif field == 'correct_units':
            same = (value if type(value) is int else int(value) if isinstance(value, str) and value.isdigit()
                    else None) == line['units']
        elif field == 'correct_modifiers':
            def read(items):
                return sorted(str(item).strip().casefold() for item in items or () if str(item).strip())
            same = isinstance(value, list) and read(value) == read(line['modifiers'])
        else:
            same = value == line['listed_status']
        if not same:
            other.append(field)
    return other


def _writes(value):
    """Whether a question field's value (as written) is anything at all: not null, not blank."""
    return value is not None and not (isinstance(value, str) and not value.strip())


def _references(item):
    """Whether ``item`` (a line or a review, as written) writes anything in its question_ids - an id, or an item naming
    nothing - for the corpus's shapes (a line's own question text and question objects name it in release 2's rows)."""
    ids = item.get('question_ids')
    return any(_writes(entry) for entry in (ids if isinstance(ids, list) else [ids]))


def _asks(item):
    """Whether ``item`` (a review, as written) writes a question, or a reference to one, on itself - D-R32-1 (a) as
    amended by refutation round 1 (L-r1-0-4) - for the corpus's shapes: its "question", or any item of its
    question_ids, that is not null or blank."""
    return _writes(item.get('question')) or _references(item)


def held_by_fix_1(expected, reader, checker):
    """(release 2's combined ``expected`` with D-R32-1 applied to its code lines, the lines it moved; ``reader`` and
    ``checker``: the two answers as read)."""
    out = copy.deepcopy(expected)
    items = {f'L{number}': item for number, item in enumerate(reader.get('codes') or (), start=1)}
    named = {line for question in expected['questions'] for line in question['lines']}
    unnamed = any(not question['lines'] for question in expected['questions'])  # F-r1-0-2: it holds every line
    moved = []
    for row in out['codes']:
        if row['listed_by'] != 'reader' or row['status'] != row['listed_status']:
            continue  # release 2 already sends it to a person, or it is a missed code
        reviews = [item for item in checker.get('reviews') or ()
                   if isinstance(item.get('line'), str) and item['line'].strip().upper() == row['line']
                   and item['code'].strip().lstrip('+#').upper() == row['code']]
        if row['status'] == 'ready':
            contrary = [item for item in reviews if _stated(item, row)]
            if (not unnamed and row['line'] not in named and not contrary
                    and not any(_asks(item) for item in reviews)
                    and not _references(items[row['line']])):
                continue
            # the second check shows the first review stating another field: in this corpus the first that belongs
            assert not contrary or contrary[0] is reviews[0], row['line']
        elif row['status'] == 'not_supported':
            if not any(item.get('correct_status') in ('ready', 'needs_answer') and 'correct_code' not in _stated(item, row)
                       for item in reviews):
                continue
        else:
            continue
        row.update(status='needs_review', studio_reason=result.HELD_WHILE_AGREEING)
        moved.append(row['line'])
    return out, moved


# the only lines of the corpus D-R32-1 moves (case, line): READER_IDS' L1 names its own questions (Q1, and Q2 written
# inline), so with ICD-10 on it goes to a person wherever release 2 keeps it ready - beside the one checker that agrees
# with it exactly and places nothing elsewhere, in each builder's answers; and CHECKER_ASKS' exact agreement with L1,
# which writes its own question, holds every reader's L1 release 2 keeps ready - not coding_job.READER's, which its L3
# review, placed nowhere, already sends to a person - and its agreeing review of READER_IDS' not_supported L3 gives
# ready for that very code, (b) (refutation round 2, L-r2-1-1); and READER_ASKS' L1 and L3, held by their own
# references wherever release 2 keeps them ready - beside coding_job.CHECKER, L1 (its L2, ready, is held for the
# needs_answer status that checker gives it), and beside CHECKER_ASKS - never its L2, whose question_ids name nothing
# (refutation round 2, L-r2-0-0) - until the merged fix's refutation round 1 (F-r1-0-2): READER_ASKS' plain-text
# question names no line, so beside CHECKER_ASKS, which agrees with every line exactly, its L2 is held too; and
# READER_REFS' lines as READER_ASKS' were before that (L1 and L2 beside coding_job.CHECKER, L1 and L3 beside
# CHECKER_ASKS, never its L2); every other checker places a review nowhere for them, so release 2 holds their lines
MAY_HOLD = {(f'{case} ({builder})', line) for builder in ('coding', 'rounds', 'crafted')
            for case, line in (('READER_IDS x coding_job.CHECKER', 'L1'), ('rounds.READER x CHECKER_ASKS', 'L1'),
                               ('identity.RELEASE_1_READER x CHECKER_ASKS', 'L1'), ('READER_IDS x CHECKER_ASKS', 'L1'),
                               ('READER_IDS x CHECKER_ASKS', 'L3'), ('READER_ASKS x coding_job.CHECKER', 'L1'),
                               ('READER_ASKS x coding_job.CHECKER', 'L2'), ('READER_ASKS x CHECKER_ASKS', 'L1'),
                               ('READER_ASKS x CHECKER_ASKS', 'L3'), ('READER_ASKS x CHECKER_ASKS', 'L2'),
                               ('READER_REFS x coding_job.CHECKER', 'L1'), ('READER_REFS x coding_job.CHECKER', 'L2'),
                               ('READER_REFS x CHECKER_ASKS', 'L1'), ('READER_REFS x CHECKER_ASKS', 'L3'))}


def corpus():
    """[(name, reader message, checker message)]: every reader crossed with every checker, sent as each builder writes
    it and in the crafted sections."""
    out = []
    for (reader_name, reader), (checker_name, checker) in itertools.product(READERS.items(), CHECKERS.items()):
        name = f'{reader_name} x {checker_name}'
        out.append((f'{name} (coding)', f.reader_message(reader), f.checker_message(checker)))
        out.append((f'{name} (rounds)', r.reader_message(reader), r.checker_message(checker)))
        out.append((f'{name} (crafted)', crafted_reader_message(reader), crafted_checker_message(checker)))
    return out


class ReplayParityTests(SimpleTestCase):
    maxDiff = None

    def test_every_answer_without_a_diagnosis_section_reads_as_release_2_reads_it(self):
        old = release2.module('result')
        cases, filed_under_lines, rewritten, untouched, differs, taken = corpus(), 0, 0, 0, 0, set()
        held = set()
        problems_shown = 0  # answers whose declared difference (release 3.2's problems) is not empty
        self.assertEqual(len(cases), len(READERS) * len(CHECKERS) * 3)
        for name, reader_message, checker_message in cases:
            with self.subTest(case=name):
                old_reader, old_checker = old.read_reader(reader_message), old.read_checker(checker_message)
                reader, checker = result.read_reader(reader_message), result.read_checker(checker_message)
                self.assertEqual((reader, checker), (old_reader, old_checker))
                expected = old.combine(old_reader, old_checker)
                self.assertEqual(result.combine(reader, checker), expected)
                with_dx = result.combine(reader, checker, diagnoses=True)
                self.assertEqual(with_dx.pop('diagnoses'), [])
                expected_dx, moved = held_by_fix_1(expected, reader, checker)  # release 3.2: D-R32-1, declared
                self.assertEqual(with_dx, expected_dx)
                held |= {(name, line) for line in moved}
                cited = old.citations(reader_message, checker_message)
                self.assertEqual(result.citations(reader_message, checker_message), cited)  # ICD-10 off: release 2's
                reader_codes = result._line_codes(reader_message, 'reader', True)
                every_code = {**reader_codes, **result._line_codes(checker_message, 'checker', True)}
                (ended_reader, in_reader) = ended(reader_message, 'reader', reader_codes)
                (ended_checker, in_checker) = ended(checker_message, 'checker', every_code)
                cited_dx = result.citations(reader_message, checker_message, diagnoses=True)
                self.assertEqual(cited_dx, old.citations(ended_reader, ended_checker))  # ICD-10 on: those lines ended
                self.assertLessEqual(set(in_reader + in_checker), MAY_END)  # never a LEFT_ALONE line, never another
                taken |= set(in_reader + in_checker)
                differs += cited_dx != cited
                if in_reader + in_checker:
                    rewritten += len(in_reader + in_checker)
                else:
                    untouched += 1
                    self.assertEqual(result.citations(reader_message, checker_message, diagnoses=True), cited)
                filed_under_lines += sum(len(value) for key, value in cited.items() if key != '_document')
                listed = old.listing(old_reader)
                self.assertEqual(result.listing(reader), listed)
                dx_listing = result.listing(reader, diagnoses=True)
                self.assertEqual(dx_listing.pop('diagnoses'), [])
                # release 3.2, fix 2's second half (D-R32-T3 (b)), a declared difference: the checker of a round coded
                # with ICD-10 on is also given the reader's documentation problems - exactly those release 2 shows
                self.assertEqual(dx_listing.pop('problems'), expected['problems'])
                problems_shown += bool(expected['problems'])
                self.assertEqual(dx_listing['questions'], listed['questions'])
                self.assertEqual([line.pop('diagnosis_pointers') for line in dx_listing['lines']],
                                 [[] for _ in listed['lines']])
                self.assertEqual(dx_listing['lines'], listed['lines'])
                self.assertEqual(dx_listing, listed)  # the declared differences are the only ones
                self.assertEqual(result.unmatched_reviews(expected['codes'], checker),
                                 old.unmatched_reviews(expected['codes'], old_checker))
                self.assertEqual(result.dangling_references(reader, checker), old.dangling_references(reader, checker))
                self.assertEqual(result.shared_ids(reader, checker), old.shared_ids(reader, checker))
                # the console's lists read with a round's diagnoses (refutation round 1, C-r1-dataloss-2): an answer
                # with no diagnosis part reads as release 2 reads it there too
                self.assertEqual(result.dangling_references(reader, checker, diagnoses=True),
                                 old.dangling_references(reader, checker))
                self.assertEqual(result.shared_ids(reader, checker, diagnoses=True), old.shared_ids(reader, checker))
        self.assertGreater(filed_under_lines, 100)  # the citations compared are filed under lines, not all _document
        self.assertGreater(problems_shown, 0)  # the declared difference was compared where there are problems
        # both arms ran: answers the wider rule leaves exactly as release 2 reads them, and answers holding a line it
        # ends (the D-labelled review filed in "reviews", D-F-41's shape) - counted as lines rewritten; and the pinned
        # difference shows: in some answers ICD-10 on files a quote where release 2 does not, because the REVIEW D1
        # line follows a section release 2 leaves open (refutation round 1, C-r1-falsegreen-1: lines rewritten alone
        # could not fail for that, when every taken line sat in a section release 2 had already ended)
        self.assertGreater(untouched, 0)
        self.assertGreater(rewritten, 0)
        self.assertGreater(differs, 0)
        # and every MARKER_LED line was met and taken (D-X-83), so the fixed set holds no line the rule never saw
        self.assertEqual(taken & set(MARKER_LED), set(MARKER_LED))
        # release 3.2 (D-R32-1): the declared difference moved exactly the fixed set's lines, in each builder's answers
        self.assertEqual(held, MAY_HOLD)

    def test_the_comparison_sees_a_difference_where_there_is_one(self):
        # control: an answer WITH a diagnosis section reads differently with ICD-10 on - its quote leaves the code line
        old = release2.module('result')
        reader = f.reader_result([f.code('45380')], diagnoses=[f.diagnosis('K63.5')])
        message = r.dx_reader_message(reader, end=False)
        empty = f.message([])
        self.assertEqual(result.citations(message, empty), old.citations(message, empty))
        self.assertNotEqual(result.citations(message, empty, diagnoses=True), old.citations(message, empty))
        # and a line release 3 does end (a D label after DX) is one release 2 leaves alone: the rule is new, and narrow
        blocks = [f.text_block('\nLINE L1 45380\n'), f.text_block('a', [f.page_cite('first', 1)]),
                  f.text_block('\ndx d1 k63.5\n'), f.text_block('b', [f.page_cite('second', 1)]),
                  f.text_block(f.fenced(reader))]
        crafted = f.message(blocks)
        self.assertEqual(old.citations(crafted, empty)['L1'], result.citations(crafted, empty)['L1'])
        self.assertEqual([item['text'] for item in result.citations(crafted, empty, diagnoses=True)['L1']], ['first'])

    def test_the_oracle_is_release_2_s_reading(self):
        old = release2.module('result')
        self.assertFalse(hasattr(old, 'diagnosis_code'))  # release 2 has no diagnosis reading at all
        self.assertTrue(hasattr(result, 'diagnosis_code'))
        self.assertEqual(old.LISTING_KEYS, ('line', 'code', 'units', 'modifiers', 'status', 'question_ids'))
