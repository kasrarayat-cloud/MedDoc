"""Release 3, F3 (replay parity; R3-7, R3-19): every answer without a diagnosis section reads exactly as release 2 reads
it - codes, questions, problems, citations, the checker's listing and the console's lists - under release 3's
studio/fable/result.py, both as a round coded with ICD-10 off reads it (``diagnoses`` False: release 2's reading, with
no exception) and as one coded with ICD-10 on would (``diagnoses`` True: an empty diagnosis list, the empty pointer lists
of the checker's listing, and one pinned difference - a line naming a D or E label after a marker word, or a line label
after DX, ends a section, as END does for release 2, so a misfiled diagnosis review's quote ("REVIEW D1 ...", D-F-41's
shape) goes to the document instead of the code line before it: checked exactly, by giving the oracle the same message
with such lines written as END). The oracle is release 2's own result.py, pinned by its blob (tests/support/release2.py),
never skipped.

The corpus here is every recorded answer of the test support (tests.support.rounds' and tests.test_coding_job's pairs,
tests.test_request_identity's release-1 pair) crossed with each other and with crafted answers that exercise the reading's
edges (question ids, inline question objects, unmatched, unplaced and D-labelled reviews, odd units, modifiers and
reasons), each sent as both test builders write it and inside crafted sections holding the lines release 3's wider end
rule must leave alone ("Diagnosis: polyp", "DX: polyp", headings, rules, fences, END). The suite-wide corpus - every
answer the whole test suite routes through the reader - is harvested once after the hold (lane C's AFTER-HOLD.md) and
its count of differences recorded; this module is the gate that stays. Synthetic text only."""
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
READERS = {'rounds.READER': r.READER, 'coding_job.READER': test_coding_job.READER,
           'identity.RELEASE_1_READER': identity.RELEASE_1_READER, 'READER_IDS': READER_IDS}
CHECKERS = {'rounds.CHECKER': r.CHECKER, 'coding_job.CHECKER': test_coding_job.CHECKER,
            'identity.RELEASE_1_CHECKER': identity.RELEASE_1_CHECKER, 'CHECKER_EDGES': CHECKER_EDGES}
# lines release 3's end rule must not take for a section's end (each names no D or E label) - among them, after a marker
# word, a diagnosis code: dotted and dotless with a letter no label has (an end rule widened to any letter takes them),
# and dotted with a label's letter (a rule that reads a code's start as a label takes them; refutation round 1,
# C-r1-falsegreen-1)
LEFT_ALONE = ('Diagnosis: polyp', 'DX: sigmoid polyp, see the impression', 'Dx of a polyp', 'The diagnosis is K63.5.',
              'ICD-10-CM is not coded in this answer.', 'D1 vitamin is not relevant here.',
              'DX: K63.5, the sigmoid polyp', 'DX: Z1211, encounter for screening',
              'DX: D12.5, benign neoplasm of the sigmoid colon', 'Diagnosis: D12.5 (tubular adenoma)',
              'Dx - E11.9 type 2 diabetes', 'DX: M17.11, osteoarthritis of the knee', '**DX**: polyp of the sigmoid')
# lines release 2 already takes for a section's end, which must end it the same way in both modes
ENDING = ('# Heading', '**Summary**', '---', 'Line 2 45380', 'END', '```')


def crafted_reader_message(reader):
    """A reader answer whose sections hold every LEFT_ALONE line and, after them, the ENDING lines in turn."""
    blocks = [f.text_block('I read the whole note.\n')]
    for number, item in enumerate(reader.get('codes', []), start=1):
        blocks.append(f.text_block(f"\nLINE L{number} {item['code']}\n"))
        blocks.append(f.text_block('First fact.', [f.page_cite('removed by cold snare', 1)]))
        for line in LEFT_ALONE:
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
        for prose in LEFT_ALONE:
            blocks.append(f.text_block(f'\n{prose}\n'))
            blocks.append(f.text_block('Checked.', [f.page_cite(f'review {prose[:10]}', 2)]))
    blocks.append(f.text_block(f.fenced(checker)))
    return f.message(blocks)


def ended(message):
    """(``message`` with each line release 3's diagnosis reading takes for a section's end - result._DX_MARKER_LIKE: a
    D or E label after a marker word, a line label after DX - written as END, the lines rewritten). Release 2's reading
    of the rewritten message is what release 3's reading with ICD-10 on must give: the wider end rule is the one
    difference, and it only ever ends a section (a quote then goes to the document, never to another line). This
    transform reads the same regex it stands for, so it cannot see a widened rule by itself: the test asserts the lines
    it rewrites against a fixed set (MAY_END), which sees a widened rule only on the corpus's own lines - LEFT_ALONE is
    there for that, and holds the code-naming lines a widened rule would take first."""
    taken, blocks = [], []
    for block in message['content']:
        if block.get('type') == 'text' and isinstance(block.get('text'), str):
            lines = block['text'].split('\n')
            rewritten = ['END' if result._DX_MARKER_LIKE.match(line) else line for line in lines]
            taken += [old for old, new in zip(lines, rewritten) if old != new]
            block = {**block, 'text': '\n'.join(rewritten)}
        blocks.append(block)
    return {**message, 'content': blocks}, taken


# the only lines of the corpus the wider rule may take for a section's end: CHECKER_EDGES' D-labelled review, filed in
# "reviews" (its REVIEW marker, as the two builders and the crafted sections write it)
MAY_END = {'REVIEW D1 K63.5'}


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
        cases, filed_under_lines, rewritten, untouched, differs = corpus(), 0, 0, 0, 0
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
                self.assertEqual(with_dx, expected)
                cited = old.citations(reader_message, checker_message)
                self.assertEqual(result.citations(reader_message, checker_message), cited)  # ICD-10 off: release 2's
                (ended_reader, in_reader), (ended_checker, in_checker) = ended(reader_message), ended(checker_message)
                cited_dx = result.citations(reader_message, checker_message, diagnoses=True)
                self.assertEqual(cited_dx, old.citations(ended_reader, ended_checker))  # ICD-10 on: those lines ended
                self.assertLessEqual(set(in_reader + in_checker), MAY_END)  # never a LEFT_ALONE line, never another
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
                self.assertEqual(dx_listing['questions'], listed['questions'])
                self.assertEqual([line.pop('diagnosis_pointers') for line in dx_listing['lines']],
                                 [[] for _ in listed['lines']])
                self.assertEqual(dx_listing['lines'], listed['lines'])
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
        # both arms ran: answers the wider rule leaves exactly as release 2 reads them, and answers holding a line it
        # ends (the D-labelled review filed in "reviews", D-F-41's shape) - counted as lines rewritten; and the pinned
        # difference shows: in some answers ICD-10 on files a quote where release 2 does not, because the REVIEW D1
        # line follows a section release 2 leaves open (refutation round 1, C-r1-falsegreen-1: lines rewritten alone
        # could not fail for that, when every taken line sat in a section release 2 had already ended)
        self.assertGreater(untouched, 0)
        self.assertGreater(rewritten, 0)
        self.assertGreater(differs, 0)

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
