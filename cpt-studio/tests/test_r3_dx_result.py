"""Release 3, R3-7 (lane C; D430): reading diagnoses and pointers (studio.fable.result with ``diagnoses=True``).

The parser probes as they read (F4, D-F-41): K63.5 in "codes" still makes the answer Unreadable, Z1211 in "codes" is a
ready code line, a D-labelled review in "reviews" is unplaced and sends every code line to review - and a DX quote no
longer lands on a code line. Then every rule of R3-7: the diagnosis shape and the dotless reading wherever a diagnosis
code is named; a diagnosis never makes an answer Unreadable; the D and E rows; the agree rule; an unplaced diagnosis
review reaching every D and E line and never a code line, a code review never a D or E line (D-X-52); pointers kept
exactly as written (D-F-32); questions naming D and E lines; the diagnosis sections' citations - and D-X-83, the
reader failing closed: one planted case per normalization, each leaving the round's diagnosis sections unread
(SectionsFailClosedTests) - and the lead's D-X-134 on such a round: a D line the reader ruled not_supported stays
not_supported where the reader's own reply read exactly and is what an exact read makes it where it did not (its
repair, refutation clinical-0), every other D and E line goes to a person (UnreadSectionsKeepTheReadersRulingTests).
Each class names the mutant it exists to catch (PROOFS.md). Synthetic answers only; the codes are test values, never
coding advice."""
import json

from django.test import SimpleTestCase

from studio import customer
from studio.fable import result
from tests.support import coding as f
from tests.support import release2
from tests.support import rounds as r


def read(reader, checker):
    """combine(diagnoses=True) of two parsed answers, read from their messages as studio.jobs reads them."""
    return result.combine(result.read_reader(r.dx_reader_message(reader)),
                          result.read_checker(r.dx_checker_message(checker)), diagnoses=True)


def rows_by_line(combined):
    return {row['line']: row for row in combined['codes'] + combined['diagnoses']}


def codes_only(checker):
    """A checker answer that agrees with one reader line, L1 45385."""
    return f.checker_result([r.review('L1', '45385')], **checker)


def round_3_shapes(word, label, code):
    """Refutation round 3 (the CHECK of round 2; D-X-83's normalizations built out): the marker ``word label code``
    in each shape the findings name - a list number of another script, list letters in parts, long or with another
    mark, emphasis inside the word, markup, a compatibility form or an invisible character, another line break inside
    the line, a hyphen inside the word, the word written longer, and "diagnosis" with a label's number alone - each of
    which read as prose and let the quote after it fall to the line before; and two the repair found by the same
    rule: a dash of another script inside the word, and a character reference before it. Synthetic lines only."""
    head, tail = word[:1], word[1:]
    longer = {'DX': 'DXS', 'DXREVIEW': 'DXREV', 'DXMISSED': 'DXMISS'}.get(word, word + 'S')
    written = {'DX': 'Diagnosis', 'DXREVIEW': 'Diagnosis review', 'DXMISSED': 'Diagnosis missed'}.get(word, word)
    return (f'\u2460 {word} {label} {code}', f'\u2475 {word} {label} {code}', f'\u00b9 {word} {label} {code}',
            f'\u2161. {word} {label} {code}', f'\u00bd {word} {label} {code}', f'2\u00ba {word} {label} {code}',
            f'(a)(i) {word} {label} {code}', f'a.i. {word} {label} {code}', f'a) i) {word} {label} {code}',
            f'I. A. {word} {label} {code}', f'1.a.i. {word} {label} {code}', f'xviii. {word} {label} {code}',
            f'b- {word} {label} {code}', f'b: {word} {label} {code}', f'\u03b1) {word} {label} {code}',
            f'\u00e0) {word} {label} {code}',
            f'**{head}**{tail} {label} {code}', f'{head}*{tail}* {label} {code}', f'{head}_{tail}_ {label} {code}',
            f'<b>{word} {label} {code}</b>', f'<li>{word} {label} {code}</li>',
            f'<strong>{word}</strong> {label} {code}', f'\\textbf{{{word}}} {label} {code}',
            ''.join(chr(ord(char) + 0xFEE0) for char in word) + f' {label} {code}',
            ''.join(chr(0x1D400 + ord(char) - ord('A')) for char in word) + f' {label} {code}',
            f'{head}\u200b{tail} {label} {code}', f'{head}\u2060{tail} {label} {code}',
            f'{head}\u00ad{tail} {label} {code}', ''.join(char + '\u0332' for char in word) + f' {label} {code}',
            f'The finding is described.\u2028{word} {label} {code}',
            f'The finding is described.\r{word} {label} {code}',
            f'The finding is described.\x85{word} {label} {code}',
            f'{head}-{tail} {label} {code}', f'{longer} {label} {code}', f'{written} {label} {code}',
            f'Diagnosis {label[1:]}: {code}', f'{head}\u2010{tail} {label} {code}', f'&nbsp;{word} {label} {code}')


class ParserProbeTests(SimpleTestCase):
    """F4: the three probe cases of the coder area (coder-scratch/tools/probe_result.py), pinned as they read."""

    def test_a_dotted_icd_code_inside_codes_still_makes_the_answer_unreadable(self):
        for diagnoses in (False, True):
            with self.subTest(diagnoses=diagnoses), self.assertRaises(result.Unreadable):
                reader = result.read_reader(r.dx_reader_message(f.reader_result([f.code('45380'), f.code('K63.5')])))
                result.combine(reader, f.checker_result([]), diagnoses=diagnoses)

    def test_a_dotless_icd_code_of_hcpcs_shape_inside_codes_is_a_ready_code_line(self):
        reader = f.reader_result([f.code('45380'), f.code('Z1211')], diagnoses=[])
        combined = read(reader, f.checker_result([r.review('L1', '45380'), r.review('L2', 'Z1211')]))
        self.assertEqual([(row['line'], row['code'], row['status']) for row in combined['codes']],
                         [('L1', '45380', 'ready'), ('L2', 'Z1211', 'ready')])
        self.assertEqual(combined['diagnoses'], [])
        self.assertEqual(result.icd_reading('Z1211'), 'Z12.11')  # what studio.jobs asks the official list about
        self.assertIsNone(result.icd_reading('45380'))

    def test_a_diagnosis_review_filed_in_reviews_sends_every_code_line_to_review_and_no_diagnosis_line(self):
        reader = f.reader_result([f.code('45380'), f.code('45385')], diagnoses=[f.diagnosis('K63.5')])
        checker = f.checker_result([r.review('L1', '45380'), r.review('L2', '45385'),
                                    {**f.review('K63.5', 'agree'), 'line': 'D1'}],
                                   diagnosis_reviews=[f.dx_review('D1', 'K63.5')])
        found = rows_by_line(read(reader, checker))
        self.assertEqual((found['L1']['status'], found['L2']['status']), ('needs_review', 'needs_review'))
        self.assertEqual((found['L1']['second_check']['unplaced'], found['L2']['second_check']['unplaced']), (1, 1))
        self.assertEqual(found['D1']['status'], 'ready')  # a code review never reaches a diagnosis line (D-X-52)

    def test_a_dx_quote_never_lands_on_the_code_line_before_it(self):
        reader = f.reader_result([f.code('45380')], diagnoses=[f.diagnosis('K63.5')])
        message = r.dx_reader_message(reader, end=False)
        filed = result.citations(message, f.message([]), diagnoses=True)
        self.assertEqual([item['text'] for item in filed['L1']], ['removed by cold snare'])
        # refutation round 3: with no END after its last diagnosis section the reply is no exact one (what follows
        # that section could be an overview's), so its quote goes to the document - never to L1; with END, D1's
        self.assertNotIn('D1', filed)
        self.assertEqual([item['text'] for item in filed['_document']], [f.DX_QUOTE])
        ended = result.citations(r.dx_reader_message(reader), f.message([]), diagnoses=True)
        self.assertEqual([item['text'] for item in ended['L1']], ['removed by cold snare'])
        self.assertEqual([item['text'] for item in ended['D1']], [f.DX_QUOTE])
        # release 2's reading, kept for a round coded with ICD-10 off, files it under the code line (the probe): pinned
        self.assertEqual([item['text'] for item in result.citations(message, f.message([]))['L1']],
                         ['removed by cold snare', f.DX_QUOTE])


class DotlessReadingTests(SimpleTestCase):
    """C-4: a dotless diagnosis code is read dotted wherever a diagnosis code is named (validate-coding risk 2)."""

    def test_the_shape_and_the_dotless_reading(self):
        for written, read_as in (('K635', 'K63.5'), ('K63.5', 'K63.5'), ('Z1211', 'Z12.11'), ('K2100', 'K21.00'),
                                 ('K21', 'K21'), ('S72001A', 'S72.001A'), ('QA00', 'QA0.0'), ('K6A1', 'K6A.1'),
                                 ('J4B', 'J4B'), ('k63.5', 'k63.5'), (' K63.5', ' K63.5'), ('K63.', 'K63.'),
                                 ('K63.12345', 'K63.12345'), ('K63.5 (polyp)', 'K63.5 (polyp)'), ('45380', '45380')):
            with self.subTest(written=written):
                self.assertEqual(result.diagnosis_code(written), read_as)
        for blank in ('', '   ', None, 5, ['K63.5'], {'code': 'K63.5'}):
            with self.subTest(blank=blank):
                self.assertIsNone(result.diagnosis_code(blank))

    def test_every_place_a_diagnosis_code_is_named_reads_it_dotted(self):
        reader = f.reader_result([f.pointed(f.code('45385'), 'D1')], diagnoses=[f.diagnosis('K635')],
                                 questions=[{'id': 'Q1', 'question': 'Is the polyp confirmed?', 'affects': ['K635']}])
        checker = codes_only({'diagnosis_reviews': [f.dx_review('D1', 'K635', correct_code='K6350')],
                              'missed_diagnoses': [f.diagnosis('K5730')]})
        combined = read(reader, checker)
        found = rows_by_line(combined)
        self.assertEqual(found['D1']['code'], 'K63.5')  # the list
        # the review's dotless code placed it on D1, and it agreed; release 3.2 (D-R32-1 (a)) holds D1 all the same: the
        # reader's Q1 names it by its dotless code, and the review's correct_code is another code
        self.assertEqual((found['D1']['second_check']['reviews'], found['D1']['second_check']['agrees']), (1, True))
        self.assertEqual((found['D1']['status'], found['D1']['studio_reason']),
                         ('needs_review', result.HELD_WHILE_AGREEING))
        self.assertEqual(found['D1']['second_check']['correct_code'], 'K63.50')  # the review's correct_code
        self.assertEqual(found['E1']['code'], 'K57.30')  # the missed diagnosis
        self.assertEqual([question['lines'] for question in combined['questions']], [['D1']])  # the affects
        # the markers: a dotless marker files under its dotted line, and the reverse
        for json_code, marker_code in (('K63.5', 'K635'), ('K635', 'K63.5')):
            with self.subTest(json_code=json_code, marker_code=marker_code):
                message = r.dx_reader_message(f.reader_result([], diagnoses=[f.diagnosis(json_code)]), sections=[
                    f.text_block(f'\nDX D1 {marker_code}\n'), f.text_block('A polyp.', [f.page_cite(f.DX_QUOTE, 1)]),
                    f.text_block('\nEND\n')])
                filed = result.citations(message, f.message([]), diagnoses=True)
                self.assertEqual([item['text'] for item in filed.get('D1', [])], [f.DX_QUOTE])


class NeverUnreadableTests(SimpleTestCase):
    """C-5: no diagnosis item makes the answer Unreadable; one that cannot be read is kept as its JSON text in the
    round's problems, keeping its place (D-F-6)."""

    def test_a_broken_diagnosis_item_is_kept_in_the_problems_and_the_next_keeps_its_label(self):
        broken = ['K63.5', 42, None, {'status': 'ready'}, {'code': ''}, {'code': 7}, ['K63.5']]
        reader = f.reader_result([f.code('45385')], diagnoses=[*broken, f.diagnosis('K57.30')], problems=['Unsigned.'])
        combined = read(reader, codes_only({'diagnosis_reviews': [f.dx_review('D8', 'K57.30')]}))
        self.assertEqual(combined['problems'], ['Unsigned.', *[json.dumps(item, ensure_ascii=False) for item in broken]])
        self.assertEqual([(row['line'], row['code'], row['status']) for row in combined['diagnoses']],
                         [('D8', 'K57.30', 'ready')])  # its place in the list: its marker and pointers name D8

    def test_no_shape_of_the_lists_or_their_fields_makes_the_answer_unreadable(self):
        for diagnoses in ({'code': 'K63.5', 'status': 'ready'}, 'K63.5', 17, True):
            with self.subTest(diagnoses=diagnoses):
                reader = {**f.reader_result([f.code('45385')]), 'diagnoses': diagnoses}
                combined = result.combine(result.read_reader(f.reader_message(reader)), codes_only({}), diagnoses=True)
                self.assertEqual(combined['codes'][0]['status'], 'ready')
        odd = {'code': 'K63.5', 'status': 'maybe', 'reason': {'why': 'listed'}, 'question': 99,
               'question_ids': 'Q9', 'evidence': 'not a list'}
        reader = f.reader_result([f.code('45385')], diagnoses=[odd])
        # the single value is written into the answer itself: checker_result() makes a list of what it is given, which
        # turns a text into its letters - the shape under test never reached the reading
        checker = {**codes_only({'diagnosis_reviews': [{'line': 'D1', 'code': 'K63.5', 'verdict': 'agree',
                                                        'reason': ['agreed,', 'as listed'], 'question': {'x': 1}}]}),
                   'missed_diagnoses': 'K57.30'}
        combined = result.combine(result.read_reader(f.reader_message(reader)),
                                  result.read_checker(f.checker_message(checker)), diagnoses=True)
        (row,) = combined['diagnoses']
        self.assertEqual((row['code'], row['listed_status'], row['status']), ('K63.5', 'maybe', 'needs_review'))
        self.assertEqual(row['reason'], '{"why": "listed"}')
        self.assertEqual(row['evidence'], [])
        self.assertEqual(row['second_check']['reason'], 'agreed, as listed')
        # a missed diagnosis that is no object, kept: a single value read as a list of one (never its letters)
        self.assertEqual(combined['problems'], ['"K57.30"'])


class CombinationTests(SimpleTestCase):
    """C-6: a reader diagnosis keeps its status only when every review of it says exactly agree (at least one)."""

    def status_of(self, reviews, listed='ready'):
        reader = f.reader_result([f.code('45385')], diagnoses=[f.diagnosis('K63.5', listed)])
        return rows_by_line(read(reader, codes_only({'diagnosis_reviews': reviews})))['D1']['status']

    def test_the_agree_rule(self):
        agree, disagree = f.dx_review('D1', 'K63.5', 'agree'), f.dx_review('D1', 'K63.5', 'disagree')
        for reviews, expected in (([], 'needs_review'), ([agree], 'ready'), ([agree, agree], 'ready'),
                                  ([agree, disagree], 'needs_review'), ([disagree, agree], 'needs_review'),
                                  ([{**agree, 'verdict': 'Agree'}], 'needs_review'),
                                  ([{**agree, 'verdict': 'agree '}], 'needs_review'),
                                  ([{**agree, 'verdict': None}], 'needs_review')):
            with self.subTest(verdicts=[review['verdict'] for review in reviews]):
                self.assertEqual(self.status_of(reviews), expected)
        self.assertEqual(self.status_of([agree], listed='needs_answer'), 'needs_answer')
        # release 3.2 (D-R32-1 (b)): an agreeing review keeps a not_supported line so when it agrees it is not supported;
        # one that gives the line ready for its very code - f.dx_review's default status - sends it to a person
        self.assertEqual(self.status_of([f.dx_review('D1', 'K63.5', status='not_supported')], listed='not_supported'),
                         'not_supported')
        self.assertEqual(self.status_of([agree], listed='not_supported'), 'needs_review')

    def test_every_missed_diagnosis_is_needs_review_and_both_reasons_are_kept(self):
        reader = f.reader_result([f.code('45385')], diagnoses=[f.diagnosis('K63.5', reason='The reader read it.')])
        found = rows_by_line(read(reader, codes_only({
            'diagnosis_reviews': [f.dx_review('D1', 'K63.5', 'disagree', reason='The check disagrees.')],
            'missed_diagnoses': [f.diagnosis('K57.30', 'ready')]})))
        self.assertEqual((found['D1']['status'], found['D1']['reason'], found['D1']['second_check']['reason']),
                         ('needs_review', 'The reader read it.', 'The check disagrees.'))
        self.assertEqual((found['E1']['status'], found['E1']['listed_by'], found['E1']['second_check']),
                         ('needs_review', 'checker', None))


class UnplacedReachTests(SimpleTestCase):
    """C-7 and its mirror (D-X-52): an unplaced diagnosis review reaches every D and E line and never a code line; a
    code review never reaches a D or E line."""

    def test_an_unplaced_diagnosis_review_reaches_every_d_line_and_no_code_line(self):
        reader = f.reader_result([f.code('45385'), f.code('45380')],
                                 diagnoses=[f.diagnosis('K63.5'), f.diagnosis('Z12.11')])
        placed = [f.dx_review('D1', 'K63.5'), f.dx_review('D2', 'Z12.11')]
        checker = f.checker_result([r.review('L1', '45385'), r.review('L2', '45380')], diagnosis_reviews=placed)
        for unplaced in (f.dx_review('D3', 'K57.30'), f.dx_review('D1', 'K57.30'), f.dx_review('L1', '45385'),
                         {**f.dx_review('D1'), 'line': None}, {'verdict': 'agree'}, 'not an object'):
            with self.subTest(unplaced=unplaced):
                found = rows_by_line(read(reader, {**checker, 'diagnosis_reviews': placed + [unplaced]}))
                self.assertEqual((found['D1']['status'], found['D2']['status']), ('needs_review', 'needs_review'))
                self.assertEqual(found['D1']['second_check']['unplaced'], 1)
                self.assertEqual((found['L1']['status'], found['L2']['status']), ('ready', 'ready'))
                self.assertEqual(found['L1']['second_check']['unplaced'], 0)
        found = rows_by_line(read(reader, checker))  # control: placed alone, everything keeps its status
        self.assertEqual([found[line]['status'] for line in ('L1', 'L2', 'D1', 'D2')], ['ready'] * 4)

    def test_a_code_review_placed_nowhere_never_reaches_a_diagnosis_line(self):
        reader = f.reader_result([f.code('45385')], diagnoses=[f.diagnosis('K63.5')])
        checker = f.checker_result([r.review('L1', '45385'), f.review('99999', 'disagree')],
                                   diagnosis_reviews=[f.dx_review('D1', 'K63.5')])
        found = rows_by_line(read(reader, checker))
        self.assertEqual((found['L1']['status'], found['D1']['status']), ('needs_review', 'ready'))

    def test_the_unplaced_diagnosis_reviews_are_listed_as_the_combination_placed_them(self):
        reader = f.reader_result([f.code('45385')], diagnoses=[f.diagnosis('K63.5')])
        reviews = [f.dx_review('D1', 'K635'), f.dx_review('D2', 'K63.5', reason='No such line.'), 7]
        combined = read(reader, codes_only({'diagnosis_reviews': reviews}))
        listed = result.unplaced_diagnosis_reviews(combined['diagnoses'], {'diagnosis_reviews': reviews})
        self.assertEqual([(item['number'], item['reason']) for item in listed], [(2, 'No such line.'), (3, None)])


class PointerTests(SimpleTestCase):
    """C-8: pointers kept exactly as written - the reader's on an L row, the checker's on an M row and beside the
    reader's on an L row's second check - one naming no diagnosis kept and listed; nothing chooses (D-F-32)."""

    def test_pointers_are_kept_as_written_and_resolved_by_one_reading(self):
        written = ['D2', 'd1', ' E1 ', 'D9', 3, 'K63.5']
        reader = f.reader_result([f.pointed(f.code('45385'), *written), f.code('45380')],
                                 diagnoses=[f.diagnosis('K63.5'), f.diagnosis('Z12.11')])
        checker = f.checker_result(
            [{**r.review('L1', '45385'), 'correct_diagnosis_pointers': 'E1'}, r.review('L2', '45380')],
            missed=[{**r.missed('45378'), 'diagnosis_pointers': ['E1', 'D2']}],
            diagnosis_reviews=[f.dx_review('D1', 'K63.5'), f.dx_review('D2', 'Z12.11')],
            missed_diagnoses=[f.diagnosis('K57.30')])
        combined = read(reader, checker)
        found = rows_by_line(combined)
        self.assertEqual(found['L1']['diagnosis_pointers'], written)  # order, case, spaces and the odd ones, as written
        # the review's correct_diagnosis_pointers, on the line's second check as its diagnosis_pointers (the key lanes U
        # and M read): a single value, as written
        self.assertEqual(found['L1']['second_check']['diagnosis_pointers'], 'E1')
        self.assertNotIn('correct_diagnosis_pointers', found['L1']['second_check'])
        self.assertNotIn('diagnosis_pointers', found['L2'])  # none written, none stored
        self.assertNotIn('diagnosis_pointers', found['L2']['second_check'])
        self.assertEqual(found['M1']['diagnosis_pointers'], ['E1', 'D2'])
        self.assertEqual(result.resolve_pointers(found['L1']['diagnosis_pointers'], combined['diagnoses']),
                         [('D2', 'D2'), ('d1', 'D1'), (' E1 ', 'E1'), ('D9', None), (3, None), ('K63.5', None)])
        self.assertEqual(result.resolve_pointers('E1', combined['diagnoses']), [('E1', 'E1')])
        self.assertEqual(result.resolve_pointers(None, combined['diagnoses']), [])
        self.assertEqual(result.dangling_pointers(combined['codes'], combined['diagnoses']),
                         [{'item': 'L1', 'whose': 'reader', 'pointer': 'D9'},
                          {'item': 'L1', 'whose': 'reader', 'pointer': 3},
                          {'item': 'L1', 'whose': 'reader', 'pointer': 'K63.5'}])

    def test_the_k21_0_header_and_its_child_added_by_the_check(self):
        # the build critic's case (R3-7): the reader lists a header, the check disagrees, adds the valid child and points
        # the procedure to it - both readings are kept, nothing replaces the reader's pointer
        reader = f.reader_result([f.pointed(f.code('43239'), 'D1')], diagnoses=[f.diagnosis('K21.0')])
        checker = f.checker_result([{**r.review('L1', '43239'), 'correct_diagnosis_pointers': ['E1']}],
                                   diagnosis_reviews=[f.dx_review('D1', 'K21.0', 'disagree', correct_code='K21.00')],
                                   missed_diagnoses=[f.diagnosis('K21.00')])
        combined = read(reader, checker)
        found = rows_by_line(combined)
        self.assertEqual([(row['line'], row['code'], row['status']) for row in combined['diagnoses']],
                         [('D1', 'K21.0', 'needs_review'), ('E1', 'K21.00', 'needs_review')])
        self.assertEqual((found['L1']['diagnosis_pointers'], found['L1']['second_check']['diagnosis_pointers']),
                         (['D1'], ['E1']))
        self.assertEqual(found['L1']['status'], 'ready')  # a pointer changes no code line's status
        self.assertEqual(found['D1']['second_check']['correct_code'], 'K21.00')

    def test_a_second_check_pointer_naming_no_diagnosis_is_kept_and_listed(self):
        # the pointers an L row's second check keeps (its review's correct_diagnosis_pointers) are read by the one
        # reading too: one naming no line is kept as written and listed for the console as the second check's
        reader = f.reader_result([f.pointed(f.code('45385'), 'D1')], diagnoses=[f.diagnosis('K63.5')])
        checker = f.checker_result([{**r.review('L1', '45385'), 'correct_diagnosis_pointers': ['D1', 'D7']}],
                                   diagnosis_reviews=[f.dx_review('D1', 'K63.5')])
        combined = read(reader, checker)
        self.assertEqual(rows_by_line(combined)['L1']['second_check']['diagnosis_pointers'], ['D1', 'D7'])
        self.assertEqual(result.dangling_pointers(combined['codes'], combined['diagnoses']),
                         [{'item': 'L1', 'whose': 'second check', 'pointer': 'D7'}])

    def test_with_two_reviews_of_a_line_its_second_check_keeps_the_shown_reviews_pointers(self):
        # refutation round 1, C-r1-falsegreen-3 (D-F-32): the review the second check shows (_shown_review) gives its
        # pointers, never another review of the line - the disagreeing one after an agreeing one, the first of two when
        # it disagrees, and none when the shown one wrote none
        reader = f.reader_result([f.pointed(f.code('45385'), 'D1')],
                                 diagnoses=[f.diagnosis('K63.5'), f.diagnosis('Z12.11')])
        agree = {**r.review('L1', '45385'), 'correct_diagnosis_pointers': ['D1']}
        bare = r.review('L1', '45385', 'disagree', reason='The screening is the primary.')
        disagree = {**bare, 'correct_diagnosis_pointers': ['D2']}
        for reviews, pointers in (([agree, disagree], ['D2']), ([disagree, agree], ['D2']), ([agree, bare], None)):
            with self.subTest(verdicts=[item['verdict'] for item in reviews], pointers=pointers):
                checker = f.checker_result(reviews, diagnosis_reviews=[f.dx_review('D1', 'K63.5'),
                                                                       f.dx_review('D2', 'Z12.11')])
                check = rows_by_line(read(reader, checker))['L1']['second_check']
                self.assertEqual((check['verdict'], check['reason'], check['reviews']),
                                 ('disagree', 'The screening is the primary.', 2))
                if pointers is None:
                    self.assertNotIn('diagnosis_pointers', check)
                else:
                    self.assertEqual(check['diagnosis_pointers'], pointers)


class ConsoleListTests(SimpleTestCase):
    """Refutation round 1, C-r1-dataloss-2 and C-r1-routing-4: the operator console's lists - dangling_references and
    shared_ids - read a round coded with ICD-10 on as its combination reads it (``diagnoses``, the round's own mode): an
    id a diagnosis line or a diagnosis review defines names a question, so a reference to it is never listed, and what
    a D line, a diagnosis review or an E line names that is no question is listed. Without ``diagnoses`` (a round coded
    with ICD-10 off, whose combination never reads those parts) the lists are release 2's: tests/test_r3_dx_parity holds
    them to release 2's pinned copy, so the cases here pin the difference both ways."""

    def test_an_id_a_diagnosis_line_defines_names_a_question_and_a_reference_to_it_is_never_listed(self):
        # D1 defines P7 on itself; the check's review of L1 names it ('p7': ids compare with case aside) - the
        # combination makes one question of it, naming the diagnosis line and the code line the review is about
        reader = f.reader_result([f.code('45385')], diagnoses=[
            {**f.diagnosis('K635'), 'question': {'id': 'P7', 'question': 'Did pathology confirm the colon polyp?'}}])
        checker = f.checker_result([{**r.review('L1', '45385'), 'question_ids': ['p7']}],
                                   diagnosis_reviews=[f.dx_review('D1', 'K63.5')])
        self.assertEqual([(question['text'], question['lines']) for question in read(reader, checker)['questions']],
                         [('Did pathology confirm the colon polyp?', ['L1', 'D1'])])
        self.assertEqual(result.dangling_references(reader, checker, diagnoses=True), [])
        self.assertEqual(result.dangling_references(reader, checker),  # ICD-10 off: D1 is never read, P7 names nothing
                         [{'item': 'review 1', 'code': '45385', 'reference': 'p7'}])
        # the reader's own L1 naming an id its D1 defines inside its question_ids
        reader = f.reader_result([{**f.code('45385'), 'question_ids': ['P8']}], diagnoses=[
            {**f.diagnosis('K63.5'), 'question_ids': [{'id': 'P8', 'question': 'Was it removed whole?'}]}])
        checker = f.checker_result([r.review('L1', '45385')], diagnosis_reviews=[f.dx_review('D1', 'K63.5')])
        self.assertEqual(rows_by_line(read(reader, checker))['L1']['question'], 'Was it removed whole?')
        self.assertEqual(result.dangling_references(reader, checker, diagnoses=True), [])
        self.assertEqual(result.dangling_references(reader, checker),
                         [{'item': 'L1', 'code': '45385', 'reference': 'P8'}])

    def test_what_diagnosis_lines_and_reviews_name_that_is_no_question_is_listed(self):
        # D1 names an id nothing defines and an item in no id's shape, and writes its question in a shape no line's
        # question has (kept for the console, never Unreadable: the page then asks CPT Studio's own question about it);
        # a diagnosis review and E1 name ids nothing defines; L1 too - the only one release 2's reading lists
        odd = {'text': 'Was the polyp sent to pathology?'}
        reader = f.reader_result([{**f.code('45385'), 'question_ids': ['X1']}], diagnoses=[
            {**f.diagnosis('K63.5', 'needs_answer', question_ids=['X2', {'not': 'a question'}]), 'question': odd}])
        checker = f.checker_result([r.review('L1', '45385')],
                                   diagnosis_reviews=[f.dx_review('D1', 'K63.5', status='needs_answer',
                                                                  question_ids=['X3'])],
                                   missed_diagnoses=[f.diagnosis('K57.30', question_ids=['X4'])])
        combined = read(reader, checker)
        self.assertIsNone(rows_by_line(combined)['D1']['question'])
        self.assertEqual([(question['text'], question['lines']) for question in combined['questions']],
                         [(result.UNASKED_QUESTION.format(code='K63.5'), ['D1'])])
        self.assertEqual(result.dangling_references(reader, checker, diagnoses=True),
                         [{'item': 'L1', 'code': '45385', 'reference': 'X1'},
                          {'item': 'D1', 'code': 'K63.5', 'reference': 'X2'},
                          {'item': 'D1', 'code': 'K63.5', 'reference': odd},
                          {'item': 'D1', 'code': 'K63.5', 'reference': {'not': 'a question'}},
                          {'item': 'diagnosis review 1', 'code': 'K63.5', 'reference': 'X3'},
                          {'item': 'E1', 'code': 'K57.30', 'reference': 'X4'}])
        self.assertEqual(result.dangling_references(reader, checker),
                         [{'item': 'L1', 'code': '45385', 'reference': 'X1'}])

    def test_a_checker_reference_to_an_id_only_a_diagnosis_review_defines_is_never_listed(self):
        reader = f.reader_result([f.code('45385')], diagnoses=[f.diagnosis('K63.5')])
        checker = f.checker_result(
            [r.review('L1', '45385')], missed=[{**r.missed('45378'), 'question_ids': ['R7']}],
            diagnosis_reviews=[{**f.dx_review('D1', 'K63.5'),
                                'question_ids': [{'id': 'R7', 'question': 'Was the cecum reached?'}]}])
        self.assertEqual(rows_by_line(read(reader, checker))['M1']['question'], 'Was the cecum reached?')
        self.assertEqual(result.dangling_references(reader, checker, diagnoses=True), [])
        self.assertEqual(result.dangling_references(reader, checker),
                         [{'item': 'M1', 'code': '45378', 'reference': 'R7'}])

    def test_shared_ids_count_the_ids_diagnosis_lines_and_reviews_define(self):
        reader = f.reader_result([f.code('45385')], diagnoses=[
            {**f.diagnosis('K63.5'), 'question': {'id': 'S1', 'question': 'Is the polyp confirmed?'}}])
        checker = f.checker_result([r.review('L1', '45385')], diagnosis_reviews=[
            {**f.dx_review('D1', 'K63.5'), 'question': {'id': 's1', 'question': 'Is the polyp confirmed?'}}])
        self.assertEqual(result.shared_ids(reader, checker, diagnoses=True), ['S1'])
        self.assertEqual(result.shared_ids(reader, checker), [])  # ICD-10 off: neither answer defines it there


class QuestionTests(SimpleTestCase):
    def test_questions_name_d_and_e_lines_and_an_unasked_diagnosis_gets_studios_question(self):
        reader = f.reader_result(
            [f.code('45385')],
            diagnoses=[f.diagnosis('K63.5', 'needs_answer', question_ids=['Q1']), f.diagnosis('Z12.11', 'needs_answer')],
            questions=[{'id': 'Q1', 'question': 'Is the polyp confirmed by pathology?', 'affects': ['D1']}])
        checker = codes_only({'diagnosis_reviews': [f.dx_review('D1', 'K63.5', status='needs_answer'),
                                                    f.dx_review('D2', 'Z12.11', status='needs_answer')],
                              'missed_diagnoses': [f.diagnosis('K57.30', 'needs_answer', question_ids=['C1'])],
                              'questions': [{'id': 'C1', 'question': 'Is diverticulosis stated?', 'affects': ['E1']}]})
        combined = read(reader, checker)
        found = rows_by_line(combined)
        self.assertEqual([(question['text'], question['lines'], question['codes'], question['source'])
                          for question in combined['questions']],
                         [('Is the polyp confirmed by pathology?', ['D1'], ['K63.5'], 'reader'),
                          ('Is diverticulosis stated?', ['E1'], ['K57.30'], 'checker'),
                          (result.UNASKED_QUESTION.format(code='Z12.11'), ['D2'], ['Z12.11'], 'studio')])
        self.assertEqual(found['D1']['question'], 'Is the polyp confirmed by pathology?')
        self.assertEqual((found['D1']['status'], found['D2']['status']), ('needs_answer', 'needs_answer'))


class DiagnosisCitationTests(SimpleTestCase):
    """C-2 and C-3: the DX markers start and end sections; a quote is filed under a D or E line only when its marker's
    code is that line's; prose led by no section's word ends nothing. D-X-83 (refutation round 2): a marker-like line
    that is no marker ends its section, and the round's diagnosis sections are then unread - nothing of the round is
    filed under a D or E line, the quotes of its exact diagnosis sections included (no partial filing)."""

    def filed(self, sections, diagnoses=(f.diagnosis('K63.5'), f.diagnosis('Z12.11'))):
        reader = f.reader_result([f.code('45385')], diagnoses=list(diagnoses))
        message = r.dx_reader_message(reader, sections=sections)
        return {key: [item['text'] for item in value]
                for key, value in result.citations(message, f.message([]), diagnoses=True).items()}

    def cited(self, quote):
        return f.text_block('A sentence.', [f.page_cite(quote, 1)])

    def test_diagnosis_prose_ends_nothing_and_a_label_line_ends_the_section(self):
        # prose led by no section's word ends nothing, and the round's sections read exactly
        self.assertEqual(self.filed([f.text_block('\nDX D1 K63.5\n'), self.cited('first'),
                                     f.text_block('\nDiagnosis: polyp\n'), self.cited('second'),
                                     f.text_block('\nThe diagnosis is a sigmoid polyp.\n'), self.cited('third'),
                                     f.text_block('\nEND\n')]),
                         {'D1': ['first', 'second', 'third']})
        # a line led by a section's word that is no marker ends the section - and leaves the round's diagnosis
        # sections unread (D-X-83): D1's own quote goes to the document with the one after it, never partly filed
        for line in ('dx d2 z12.11', 'DX D2 Z12.11 (screening)', 'Diagnosis D2: Z12.11', '**DX D2 Z12.11**',
                     '1. DX D2 Z12.11', 'REVIEW D2 Z12.11', 'DXREVIEW', 'dx l1 45385', 'LINE E1',
                     'DX: polyp, see the impression',
                     # refutation round 1, C-r1-dataloss-0: emphasis on the marker word alone, around its mark
                     '**DX** D2 Z12.11', '*DX* D2 Z12.11', '`DX` D2 Z12.11', '__DX__ D2 Z12.11', '**Dx**: D2 Z12.11',
                     '*dxmissed* E1 K57.30', '**Diagnosis** D2: Z12.11',
                     # refutation round 2, C-r2-repairs-3 and C-r2-clinical-2: emphasis after the mark, and labels of
                     # two digits ("diagnosis" and a label is R3-7's own end rule, kept: its gap and its number)
                     'DX: **D2** Z12.11', '**DX** D10 Z12.11', '**DX:** D2 Z12.11', '*Diagnosis:* D2: Z12.11',
                     '**Dx -** D2 Z12.11', '__DX:__ D2 Z12.11', '`DX:` D2 Z12.11', '~~DX:~~ D2 Z12.11',
                     '**Diagnosis** D10: Z12.11', 'Diagnosis D10: Z12.11', '__Diagnosis:__ D2 Z12.11',
                     '`Diagnosis:` D2 Z12.11', '~~Diagnosis~~ D2 Z12.11'):
            with self.subTest(line=line):
                # END after the section (refutation round 3): the round is unread by the line, not by a missing END
                self.assertEqual(self.filed([f.text_block('\nDX D1 K63.5\n'), self.cited('first'),
                                             f.text_block(f'\n{line}\n'), self.cited('after'),
                                             f.text_block('\nEND\n')]),
                                 {'_document': ['first', 'after']})

    def test_a_line_naming_a_code_ends_its_section_exactly_when_a_section_s_word_leads_it(self):
        # refutation round 1, C-r1-falsegreen-1, and round 2, C-r2-repairs-0, read by D-X-83. A line led by
        # "diagnosis" naming a code - a letter whose digits go on as a code: dotted, a carcinoid's D3A, a gout's M1A -
        # names no label: it ends nothing, the quote after it stays where release 2 files it, the sections read
        for line in ('Diagnosis: D12.5 (tubular adenoma)', 'Diagnosis - D3A.020 benign carcinoid of the appendix',
                     'Diagnosis: D3A.026 confirmed on pathology', '**Diagnosis:** D3A.026 benign carcinoid tumor',
                     'Diagnosis E11.9 type 2 diabetes', 'Diagnosis: M1A.0710, chronic gout of the right ankle',
                     'Diagnosis: E1A.1 is not a code', 'The diagnosis is K63.5.'):
            with self.subTest(line=line):
                self.assertEqual(self.filed([f.text_block('\nLINE L1 45385\n'), self.cited('code quote'),
                                             f.text_block(f'\n{line}\n'), self.cited('after')]),
                                 {'L1': ['code quote', 'after']})
                self.assertEqual(self.filed([f.text_block('\nDX D1 K63.5\n'), self.cited('first'),
                                             f.text_block(f'\n{line}\n'), self.cited('after'),
                                             f.text_block('\nEND\n')]),
                                 {'D1': ['first', 'after']})
        # one led by a section's word is marker-like whatever follows the word - a label, a code of any letter, or
        # none: it ends its section (the quote after it is never the code line's) and the round's diagnosis sections
        # are unread (D-X-83; the claim that such a line "ends nothing" is withdrawn)
        for line in ('DX: D12.5, benign neoplasm of the sigmoid colon', 'Dx - E11.9 type 2 diabetes',
                     'DX: M17.11, osteoarthritis of the knee', 'dx l40.0 psoriasis',
                     'Review: D12.5 supports medical necessity', 'DX: K63.5, the sigmoid polyp',
                     '**DX**: polyp of the sigmoid', 'DX: D3A.026, benign carcinoid tumor of the rectum, per pathology',
                     'Dx - D3A.025 carcinoid of the sigmoid colon', 'Review: D3A.026 supports the excision',
                     'dx: d3a.026 carcinoid', 'DX: M1A.0710, chronic gout of the right ankle',
                     'DX: M8008XA, osteoporosis with a current fracture', 'DX: D3A026, carcinoid', 'DX K63.5',
                     'Missed diagnosis E1 (K21.00)'):
            with self.subTest(line=line):
                self.assertEqual(self.filed([f.text_block('\nLINE L1 45385\n'), self.cited('code quote'),
                                             f.text_block(f'\n{line}\n'), self.cited('after')]),
                                 {'L1': ['code quote'], '_document': ['after']})
                self.assertEqual(self.filed([f.text_block('\nDX D1 K63.5\n'), self.cited('first'),
                                             f.text_block(f'\n{line}\n'), self.cited('after'),
                                             f.text_block('\nEND\n')]),
                                 {'_document': ['first', 'after']})

    def test_a_dx_quote_after_a_code_section_never_falls_to_the_code_line(self):
        for line in ('dx d1 k63.5', 'DX D1 K63.5', 'Dx D1 K63.5',
                     # refutation round 1, C-r1-dataloss-0: the polyp quote stayed on L1, the CPT line 45385
                     '**DX** D1 K63.5', '`DX` D1 K63.5', '__Dx__: D1 K63.5',
                     # refutation round 2, C-r2-clinical-0: a bullet, a dash, an arrow, a letter, a number, a bracket or
                     # a table mark before the marker word, and the separators after it
                     '• DX D1 K63.5', '– DX D1 K63.5', '— DX D1 K63.5', '▪ DX D1 K63.5', '● DX D1 K63.5',
                     '‣ DX D1 K63.5', '◦ DX D1 K63.5', '→ DX D1 K63.5', '· DX D1 K63.5', 'a) DX D1 K63.5',
                     '(a) DX D1 K63.5', 'i. DX D1 K63.5', 'A. DX D1 K63.5', '[1] DX D1 K63.5', '| DX D1 | K63.5 |',
                     '• **DX D1 K63.5**', '• Diagnosis D1: K63.5', '• REVIEW D1 K63.5', 'DX (D1) K63.5',
                     'DX – D1 K63.5', 'DX [D1] K63.5', 'DX, D1 K63.5', 'DX = D1 K63.5', 'Diagnosis (D1): K63.5',
                     'DX: D1 K63.5',
                     # refutation round 3 (the CHECK of round 2): list numbers of another script, list letters in
                     # parts, long or with another mark, emphasis inside the word, markup, compatibility forms and
                     # invisible characters, another line break, a hyphen inside the word, the word written longer, and
                     # "diagnosis" with a label's number alone - each put the polyp quote on L1, the round read exact
                     *round_3_shapes('DX', 'D1', 'K63.5')):
            with self.subTest(line=line):
                # END after the diagnosis section (refutation round 3): the exact marker files under D1
                found = self.filed([f.text_block('\nLINE L1 45385\n'), self.cited('code quote'),
                                    f.text_block(f'\n{line}\n'), self.cited('diagnosis quote'),
                                    f.text_block('\nEND\n')])
                self.assertEqual(found['L1'], ['code quote'])
                self.assertNotIn('diagnosis quote', found['L1'])
                # the exact marker files its quote under D1; any other form files nothing under a D line (D-X-83)
                self.assertEqual(found.get('D1'), ['diagnosis quote'] if line == 'DX D1 K63.5' else None)

    def test_a_diagnosis_quote_never_falls_to_the_diagnosis_section_before_it(self):
        # refutation round 1, C-r1-dataloss-0, end to end on the reading: the diverticula quote after "**DX** D2 K57.30"
        # was filed under D1 (K63.5); it goes to the document, never to another line - and so does D1's own quote now,
        # the round's diagnosis sections being unread (D-X-83); refutation round 2, C-r2-clinical-0: the same lines
        # with a bullet, a dash or a letter in front; refutation round 3: every shape the CHECK of round 2 found
        for line in ('**DX** D2 K57.30', '• DX D2 K57.30', '– DX D2 K57.30', 'a) DX D2 K57.30',
                     *round_3_shapes('DX', 'D2', 'K57.30')):
            with self.subTest(line=line):
                found = self.filed([f.text_block('\nLINE L1 45385\n'), self.cited('removed by cold snare'),
                                    f.text_block('\nDX D1 K63.5\n'), self.cited('6 mm sessile polyp'),
                                    f.text_block(f'\n{line}\n'), self.cited('scattered sigmoid diverticula'),
                                    f.text_block('\nEND\n')], diagnoses=(f.diagnosis('K63.5'), f.diagnosis('K57.30')))
                self.assertEqual(found, {'L1': ['removed by cold snare'],
                                         '_document': ['6 mm sessile polyp', 'scattered sigmoid diverticula']})
        # the checker's variant (C-r2-clinical-0): a bulleted DXREVIEW and DXMISSED never file under the code line, and
        # leave the whole round unread - the reader's exact D1 section files nothing either
        reader = f.reader_result([f.code('43239')], diagnoses=[f.diagnosis('K21.9')])
        checker = f.checker_result([r.review('L1', '43239')], diagnosis_reviews=[f.dx_review('D1', 'K21.9')],
                                   missed_diagnoses=[f.diagnosis('K29.70')])
        checker_message = r.dx_checker_message(checker, sections=[
            f.text_block('\nREVIEW L1 43239\n'), self.cited('biopsies were obtained'),
            f.text_block('\n• DXREVIEW D1 K21.9\n'), self.cited('long-standing reflux'),
            f.text_block('\n• DXMISSED E1 K29.70\n'), self.cited('erythematous gastropathy'), f.text_block('\nEND\n')])
        cited = result.citations(r.dx_reader_message(reader), checker_message, diagnoses=True)
        filed = {key: [item['text'] for item in value] for key, value in cited.items()}
        self.assertEqual(filed, {'L1': ['removed by cold snare', 'biopsies were obtained'],
                                 '_document': [f.DX_QUOTE, 'long-standing reflux', 'erythematous gastropathy']})
        # refutation round 3's medium: the checker's words joined by a hyphen, in any case - read as prose, the round
        # read as exact, and both passages went to the CPT line 43239, or the gastropathy passage to D1 K21.9 after
        # an exact DXREVIEW (D1 kept ready) - and every round-3 shape of the two markers: the whole round unread
        pairs = [('DX-REVIEW D1 K21.9', 'DX-MISSED E1 K29.70'), ('Dx-Review D1 K21.9', 'dx-missed e1 k29.70'),
                 ('DXREVIEW D1 K21.9', 'DX-MISSED E1 K29.70'), ('DX-REVIEW D1 K21.9', 'DXMISSED E1 K29.70')]
        pairs += [(line, 'DXMISSED E1 K29.70') for line in round_3_shapes('DXREVIEW', 'D1', 'K21.9')]
        pairs += [('DXREVIEW D1 K21.9', line) for line in round_3_shapes('DXMISSED', 'E1', 'K29.70')]
        for review_line, missed_line in pairs:
            with self.subTest(review=review_line, missed=missed_line):
                checker_message = r.dx_checker_message(checker, sections=[
                    f.text_block('\nREVIEW L1 43239\n'), self.cited('biopsies were obtained'),
                    f.text_block(f'\n{review_line}\n'), self.cited('long-standing reflux'),
                    f.text_block(f'\n{missed_line}\n'), self.cited('erythematous gastropathy'),
                    f.text_block('\nEND\n')])
                self.assertFalse(result.diagnosis_sections_read(r.dx_reader_message(reader), checker_message))
                cited = result.citations(r.dx_reader_message(reader), checker_message, diagnoses=True)
                filed = {key: [item['text'] for item in value] for key, value in cited.items()}
                self.assertEqual(filed, {'L1': ['removed by cold snare', 'biopsies were obtained'],
                                         '_document': [f.DX_QUOTE, 'long-standing reflux', 'erythematous gastropathy']})

    def test_a_marker_naming_another_code_or_another_answers_marker_files_nothing_under_a_line(self):
        self.assertEqual(self.filed([f.text_block('\nDX D1 K57.30\n'), self.cited('wrong code')]),
                         {'_document': ['wrong code']})
        self.assertEqual(self.filed([f.text_block('\nDXREVIEW D1 K63.5\n'), self.cited('checker marker')]),
                         {'_document': ['checker marker']})
        self.assertEqual(self.filed([f.text_block('\nDX E1 K63.5\n'), self.cited('wrong letter')]),
                         {'_document': ['wrong letter']})

    def test_the_checker_files_its_diagnosis_sections_under_d_and_e_lines(self):
        reader = f.reader_result([f.code('45385')], diagnoses=[f.diagnosis('K63.5')])
        checker = codes_only({'diagnosis_reviews': [f.dx_review('D1', 'K63.5')],
                              'missed_diagnoses': [f.diagnosis('K57.30')]})
        filed = result.citations(r.dx_reader_message(reader), r.dx_checker_message(checker), diagnoses=True)
        self.assertEqual([(item['text'], item['source']) for item in filed['D1']],
                         [(f.DX_QUOTE, 'reader'), (f.DX_QUOTE, 'checker')])
        self.assertEqual([(item['text'], item['page'], item['source']) for item in filed['E1']],
                         [(f.DX_QUOTE, 2, 'checker')])


class SectionsFailClosedTests(SimpleTestCase):
    """D-X-83 (the lead's decisions-7; refutation round 2): the diagnosis section reader fails closed. One planted case
    per normalization the rule reads - emphasis, a bullet, a number, a letter, letter case, a missing label letter (lane
    A's "missing q"), surrounding punctuation, a word jammed to its label, a repeated marker and one out of order -
    each leaves the round's diagnosis sections unread (diagnosis_sections_read): nothing is filed under a D or E line,
    its exact sections' quotes included (no partial filing), and combine, told so, sends every D and E line to
    needs_review with SECTIONS_UNREAD but a D line the reader ruled not_supported, which, with that reason, keeps its
    status where the reader's own reply read exactly and is what an exact read makes it where it did not (the lead's
    D-X-134 and its repair, clinical-0: no fixture here lists one; UnreadSectionsKeepTheReadersRulingTests pins it).
    The mutants that restore partial filing, and one per normalization, are in PROOFS.md (round 2)."""

    READER = f.reader_result([f.code('45385')], diagnoses=[f.diagnosis('K63.5'), f.diagnosis('Z12.11')])
    CHECKER = f.checker_result([r.review('L1', '45385')],
                               diagnosis_reviews=[f.dx_review('D1', 'K63.5'), f.dx_review('D2', 'Z12.11')],
                               missed_diagnoses=[f.diagnosis('K57.30'), f.diagnosis('K21.9')])
    EXACT = ('LINE L1 45385', 'DX D1 K63.5', 'DX D2 Z12.11', 'END')
    EXACT_CHECKER = ('REVIEW L1 45385', 'DXREVIEW D1 K63.5', 'DXREVIEW D2 Z12.11', 'DXMISSED E1 K57.30',
                     'DXMISSED E2 K21.9', 'END')

    def blocks(self, lines):
        """Each line, then a quote of its own: 'after <the line>'."""
        out = []
        for line in lines:
            out += [f.text_block(f'\n{line}\n'), f.text_block('A sentence.', [f.page_cite(f'after {line}', 1)])]
        return out

    def reader_message(self, lines=EXACT):
        return r.dx_reader_message(self.READER, sections=self.blocks(lines))

    def checker_message(self, lines=EXACT_CHECKER):
        return r.dx_checker_message(self.CHECKER, sections=self.blocks(lines))

    def filed(self, reader_message, checker_message):
        return {key: [item['text'] for item in value]
                for key, value in result.citations(reader_message, checker_message, diagnoses=True).items()}

    def assert_unread(self, reader_message, checker_message):
        self.assertFalse(result.diagnosis_sections_read(reader_message, checker_message))
        filed = self.filed(reader_message, checker_message)
        self.assertEqual([key for key in filed if key[0] in 'DE'], [])  # nothing under a D or E line
        # the code line keeps its own sections' quotes (twice when its marker is repeated), and no other
        self.assertEqual(set(filed['L1']), {'after LINE L1 45385', 'after REVIEW L1 45385'})
        return filed

    def test_the_exact_answers_read_and_file_under_their_lines(self):
        # the control: both answers exactly in the instructions' form and order
        self.assertTrue(result.diagnosis_sections_read(self.reader_message(), self.checker_message()))
        self.assertEqual(self.filed(self.reader_message(), self.checker_message()),
                         {'L1': ['after LINE L1 45385', 'after REVIEW L1 45385'],
                          'D1': ['after DX D1 K63.5', 'after DXREVIEW D1 K63.5'],
                          'D2': ['after DX D2 Z12.11', 'after DXREVIEW D2 Z12.11'],
                          'E1': ['after DXMISSED E1 K57.30'], 'E2': ['after DXMISSED E2 K21.9'],
                          '_document': ['after END', 'after END']})
        # a marker after a run of '#' and one space, trailing spaces, a dotless code, END with white space around it:
        # the exact forms release 2 and R3-7 read
        lines = ('## LINE L1 45385', 'DX D1 K635  ', '# DX D2 Z12.11', '  END ')
        self.assertTrue(result.diagnosis_sections_read(self.reader_message(lines), self.checker_message()))

    def test_one_planted_case_per_normalization_leaves_the_sections_unread(self):
        cases = {'emphasis': ('**DX D2 Z12.11**', '__DX__ D2 Z12.11', '*Diagnosis* D2: Z12.11'),
                 'bullet': ('• DX D2 Z12.11', '- DX D2 Z12.11', '– DX D2 Z12.11', '| DX D2 | Z12.11 |'),
                 'number': ('1. DX D2 Z12.11', '2) DX D2 Z12.11', '[3] DX D2 Z12.11'),
                 'letter': ('a) DX D2 Z12.11', '(b) DX D2 Z12.11', 'iv. DX D2 Z12.11', 'A. DX D2 Z12.11'),
                 'case': ('dx d2 z12.11', 'Dx D2 Z12.11', 'DX D2 z12.11', 'Line L1 45385', 'end'),
                 'missing label letter': ('DX 2 Z12.11', 'DX Z12.11', 'DXREVIEW 1 K63.5'),
                 'surrounding punctuation': ('DX: D2 Z12.11', 'DX D2 Z12.11.', '(DX D2 Z12.11)', 'END.'),
                 'jammed': ('DXD2 Z12.11', 'DX-D2 Z12.11', 'DX2 Z12.11', 'LINEL1 45385'),
                 "another answer's marker": ('DXREVIEW D2 Z12.11', 'DXMISSED E1 K57.30', 'REVIEW L1 45385'),
                 'a section word and prose': ('Review of systems is negative.', 'End of the analysis.',
                                              'Missed nothing on the second read.'),
                 # refutation round 3 (the CHECK of round 2): the normalizations built out - a list number of another
                 # script, list letters in parts, long or with another mark, emphasis inside the word, markup - and
                 # the shapes outside them that filed a passage under another line with the round read as exact
                 'list number of another script': ('\u2460 DX D2 Z12.11', '\u2475 DX D2 Z12.11',
                                                   '\u00b9 DX D2 Z12.11', '\u2161. DX D2 Z12.11',
                                                   '\u00bd DX D2 Z12.11', '2\u00ba DX D2 Z12.11'),
                 'list letters in parts, long or with another mark': (
                     '(a)(i) DX D2 Z12.11', 'a.i. DX D2 Z12.11', 'a) i) DX D2 Z12.11', 'I. A. DX D2 Z12.11',
                     '1.a.i. DX D2 Z12.11', 'xviii. DX D2 Z12.11', 'b- DX D2 Z12.11', 'b: DX D2 Z12.11',
                     '\u03b1) DX D2 Z12.11', '\u00e0) DX D2 Z12.11'),
                 'emphasis inside the word': ('**D**X D2 Z12.11', 'D*X* D2 Z12.11', 'D_X_ D2 Z12.11',
                                              '~~D~~X D2 Z12.11'),
                 'markup': ('<b>DX D2 Z12.11</b>', '<li>DX D2 Z12.11</li>', '<strong>DX</strong> D2 Z12.11',
                            '\\textbf{DX} D2 Z12.11', '&nbsp;DX D2 Z12.11', '<br>DX D2 Z12.11'),
                 'a compatibility form or an invisible character': (
                     '\uff24\uff38 D2 Z12.11', '\U0001d403\U0001d417 D2 Z12.11', 'D\u200bX D2 Z12.11',
                     'D\u2060X D2 Z12.11', 'D\u00adX D2 Z12.11', 'D\u0332X\u0332 D2 Z12.11'),
                 'another line break inside the line': ('The finding is described.\u2028DX D2 Z12.11',
                                                        'The finding is described.\rDX D2 Z12.11',
                                                        'The finding is described.\x85DX D2 Z12.11'),
                 'a hyphen joining the word': ('D-X D2 Z12.11', 'DX-REVIEW D2 Z12.11', 'DX-MISSED E1 K57.30',
                                               'D\u2010X D2 Z12.11', 'D\u2013X D2 Z12.11', 'DX\u2011REVIEW D2 Z12.11'),
                 'the word written longer or out': ('DXS D2 Z12.11', 'DXREV D2 Z12.11', 'DXMISS E1 K57.30',
                                                    'Diagnosis review D2 Z12.11', 'Diagnosis missed E1 K57.30'),
                 'a missing label letter after "diagnosis"': ('Diagnosis 2: Z12.11', '**Diagnosis** 2 Z12.11')}
        for normalization, lines in cases.items():
            for line in lines:
                with self.subTest(normalization=normalization, line=line):
                    filed = self.assert_unread(
                        self.reader_message(('LINE L1 45385', 'DX D1 K63.5', line, 'DX D2 Z12.11', 'END')),
                        self.checker_message())
                    self.assertIn(f'after {line}', filed['_document'])  # the planted line's own quote: the document

    def test_a_repeated_or_out_of_order_marker_leaves_the_sections_unread(self):
        readers = {'a diagnosis section repeated': ('LINE L1 45385', 'DX D1 K63.5', 'DX D1 K63.5', 'DX D2 Z12.11',
                                                    'END'),
                   'diagnosis sections out of order': ('LINE L1 45385', 'DX D2 Z12.11', 'DX D1 K63.5', 'END'),
                   'a code section after a diagnosis section': ('DX D1 K63.5', 'LINE L1 45385', 'DX D2 Z12.11', 'END'),
                   'a code section repeated': ('LINE L1 45385', 'LINE L1 45385', 'DX D1 K63.5', 'DX D2 Z12.11', 'END'),
                   'END twice': ('LINE L1 45385', 'DX D1 K63.5', 'DX D2 Z12.11', 'END', 'END'),
                   'a section after END': ('LINE L1 45385', 'DX D1 K63.5', 'END', 'DX D2 Z12.11')}
        for name, lines in readers.items():
            with self.subTest(reader=name):
                self.assert_unread(self.reader_message(lines), self.checker_message())
        checkers = {'a diagnosis review repeated': ('REVIEW L1 45385', 'DXREVIEW D1 K63.5', 'DXREVIEW D1 K63.5',
                                                    'DXREVIEW D2 Z12.11', 'DXMISSED E1 K57.30', 'END'),
                    'missed diagnoses out of order': ('REVIEW L1 45385', 'DXREVIEW D1 K63.5', 'DXMISSED E2 K21.9',
                                                      'DXMISSED E1 K57.30', 'END'),
                    'a diagnosis review before a code review': ('DXREVIEW D1 K63.5', 'REVIEW L1 45385',
                                                                'DXREVIEW D2 Z12.11', 'END'),
                    'a missed code after a diagnosis review': ('REVIEW L1 45385', 'DXREVIEW D1 K63.5',
                                                               'MISSED M1 45378', 'END'),
                    'a missed diagnosis before a diagnosis review': ('REVIEW L1 45385', 'DXMISSED E1 K57.30',
                                                                     'DXREVIEW D1 K63.5', 'END'),
                    # refutation round 3: a code review may come in any order (the instructions give the reviews
                    # none), so this case reads as unread because L2 is no line this reader lists
                    'a code review of a line not listed': ('REVIEW L2 45380', 'REVIEW L1 45385', 'DXREVIEW D1 K63.5',
                                                           'END'),
                    'a code review repeated': ('REVIEW L1 45385', 'REVIEW L1 45385', 'DXREVIEW D1 K63.5', 'END')}
        for name, lines in checkers.items():
            with self.subTest(checker=name):
                self.assert_unread(self.reader_message(), self.checker_message(lines))

    def test_the_checker_s_words_joined_by_a_hyphen_leave_the_sections_unread(self):
        # refutation round 3's medium: "DX-REVIEW" and "DX-MISSED" in place of the exact markers (a hyphen joins words:
        # they read DXREVIEW and DXMISSED) - before, the round read as exact and the quote after each was filed under
        # the diagnosis line before it (D1, D2), or the code line
        for exact, joined in (('DXREVIEW D2 Z12.11', 'DX-REVIEW D2 Z12.11'),
                              ('DXMISSED E1 K57.30', 'DX-MISSED E1 K57.30'),
                              ('DXREVIEW D2 Z12.11', 'Dx-Review D2 Z12.11'),
                              ('DXMISSED E1 K57.30', 'dx-missed e1 k57.30'),
                              ('DXREVIEW D2 Z12.11', 'DX-REVIEW-D2 Z12.11'),
                              ('DXREVIEW D1 K63.5', 'DX-REVIEW D1 K63.5')):
            lines = tuple(joined if line == exact else line for line in self.EXACT_CHECKER)
            self.assertIn(joined, lines)
            with self.subTest(line=joined):
                filed = self.assert_unread(self.reader_message(), self.checker_message(lines))
                self.assertIn(f'after {joined}', filed['_document'])

    def test_a_last_diagnosis_section_ends_with_end_written_exactly(self):
        # refutation round 3: END once and last, exactly. Written otherwise as the last marker-like line ("end": a
        # mutant reading END in any case survived round 2's tests, where the order rule unread the round first), or
        # missing after the last diagnosis section ("END-OF-SECTIONS" is a hyphen-joined word, prose; or no END at
        # all), the passage after that section could be an overview's: the round's diagnosis sections are unread
        for last in ('end', 'End', 'END.', '**END**', '# END', 'End of the analysis.', 'END-OF-SECTIONS',
                     'END-OF-ANALYSIS', 'The note is not signed.', None):
            reader_lines = ('LINE L1 45385', 'DX D1 K63.5', 'DX D2 Z12.11') + ((last,) if last else ())
            checker_lines = self.EXACT_CHECKER[:-1] + ((last,) if last else ())
            with self.subTest(answer='reader', last=last):
                self.assert_unread(self.reader_message(reader_lines), self.checker_message())
            with self.subTest(answer='checker', last=last):
                self.assert_unread(self.reader_message(), self.checker_message(checker_lines))
        # the controls: END exactly (white space aside) reads; and an answer whose last section is a code section reads
        # without END, as release 2 reads it - nothing after a code section can reach a D or E line
        self.assertTrue(result.diagnosis_sections_read(
            self.reader_message(('LINE L1 45385', 'DX D1 K63.5', 'DX D2 Z12.11', ' END ')), self.checker_message()))
        reader_message = self.reader_message(('LINE L1 45385',))
        checker_message = r.dx_checker_message(self.CHECKER, sections=self.blocks(('REVIEW L1 45385',)))
        self.assertTrue(result.diagnosis_sections_read(reader_message, checker_message))
        self.assertEqual(self.filed(reader_message, checker_message),
                         {'L1': ['after LINE L1 45385', 'after REVIEW L1 45385']})

    def test_the_checker_s_reviews_read_in_any_order_and_never_twice(self):
        # refutation round 3, an over-trigger of round 2 narrowed where it could misfile nothing: the instructions ask
        # the checker one review per listed line and give the reviews no order, and each section is filed under its
        # own marker's line - so its REVIEW and its DXREVIEW sections may come in any order, never twice. Every order
        # the instructions give stands: the reader's sections in its lists' order, the checker's missed codes and
        # missed diagnoses in theirs, code sections before diagnosis sections, END once and last
        reader = f.reader_result([f.code('45385'), f.code('45380')],
                                 diagnoses=[f.diagnosis('K63.5'), f.diagnosis('Z12.11')])
        checker = f.checker_result([r.review('L1', '45385'), r.review('L2', '45380')],
                                   missed=[r.missed('45378'), r.missed('43239')],
                                   diagnosis_reviews=[f.dx_review('D1', 'K63.5'), f.dx_review('D2', 'Z12.11')],
                                   missed_diagnoses=[f.diagnosis('K57.30'), f.diagnosis('K21.9')])
        reader_lines = ('LINE L1 45385', 'LINE L2 45380', 'DX D1 K63.5', 'DX D2 Z12.11', 'END')
        any_order = ('REVIEW L2 45380', 'REVIEW L1 45385', 'MISSED M1 45378', 'MISSED M2 43239', 'DXREVIEW D2 Z12.11',
                     'DXREVIEW D1 K63.5', 'DXMISSED E1 K57.30', 'DXMISSED E2 K21.9', 'END')
        reader_message = r.dx_reader_message(reader, sections=self.blocks(reader_lines))

        def checker_message(lines):
            return r.dx_checker_message(checker, sections=self.blocks(lines))

        self.assertTrue(result.diagnosis_sections_read(reader_message, checker_message(any_order)))
        self.assertEqual(self.filed(reader_message, checker_message(any_order)),
                         {'L1': ['after LINE L1 45385', 'after REVIEW L1 45385'],
                          'L2': ['after LINE L2 45380', 'after REVIEW L2 45380'],
                          'D1': ['after DX D1 K63.5', 'after DXREVIEW D1 K63.5'],
                          'D2': ['after DX D2 Z12.11', 'after DXREVIEW D2 Z12.11'],
                          'M1': ['after MISSED M1 45378'], 'M2': ['after MISSED M2 43239'],
                          'E1': ['after DXMISSED E1 K57.30'], 'E2': ['after DXMISSED E2 K21.9'],
                          '_document': ['after END', 'after END']})
        twice_or_out_of_order = {
            'a review repeated': ('REVIEW L2 45380', 'REVIEW L1 45385', 'REVIEW L2 45380', 'DXREVIEW D1 K63.5', 'END'),
            'a diagnosis review repeated': ('REVIEW L1 45385', 'DXREVIEW D2 Z12.11', 'DXREVIEW D1 K63.5',
                                            'DXREVIEW D2 Z12.11', 'END'),
            'missed codes out of order': ('REVIEW L1 45385', 'MISSED M2 43239', 'MISSED M1 45378', 'END'),
            'missed diagnoses out of order': ('REVIEW L1 45385', 'DXMISSED E2 K21.9', 'DXMISSED E1 K57.30', 'END'),
            'a review after a diagnosis review': ('REVIEW L1 45385', 'DXREVIEW D1 K63.5', 'REVIEW L2 45380', 'END')}
        for name, lines in twice_or_out_of_order.items():
            with self.subTest(checker=name):
                self.assertFalse(result.diagnosis_sections_read(reader_message, checker_message(lines)))
                self.assertEqual([key for key in self.filed(reader_message, checker_message(lines)) if key[0] in 'DE'],
                                 [])
        for name, lines in {'code sections out of order': ('LINE L2 45380', 'LINE L1 45385', 'DX D1 K63.5', 'END'),
                            'diagnosis sections out of order': ('LINE L1 45385', 'DX D2 Z12.11', 'DX D1 K63.5',
                                                                'END')}.items():
            with self.subTest(reader=name):
                self.assertFalse(result.diagnosis_sections_read(
                    r.dx_reader_message(reader, sections=self.blocks(lines)), checker_message(any_order)))

    def test_d_x_83_s_price_prose_led_by_a_section_s_word_leaves_the_round_unread_wherever_it_stands(self):
        # recorded, refutation round 3 (an over-trigger round 2 introduced, kept as D-X-83's price: a line is
        # marker-like by its first word after the normalizations, and prose led by a section's word cannot be told
        # from a misshapen marker without reading its meaning - D358): such a line anywhere before the final answer -
        # in a code section, as a table's header, in the preamble, in the overview after END - leaves the round's
        # diagnosis sections unread, and in a section it ends the section, so the code line's quote after it goes to
        # the document; nothing is ever filed under another line by it
        for line in ('Review of the pathology report:', 'Dx: tubular adenoma per pathology',
                     'Line 2 is supported because the biopsy was separate.', '| Line | Code | Status |',
                     '| DX | Description |', 'Review complete.', 'Missed codes: none.', 'End of report.',
                     'Line placement was confirmed.', 'Diagnosis: 2 polyps were removed.'):
            with self.subTest(where='in a code section', line=line):
                filed = self.assert_unread(
                    self.reader_message(('LINE L1 45385', line, 'DX D1 K63.5', 'DX D2 Z12.11', 'END')),
                    self.checker_message())
                self.assertIn(f'after {line}', filed['_document'])
            with self.subTest(where='in the preamble', line=line):
                self.assert_unread(self.reader_message((line,) + self.EXACT), self.checker_message())
            with self.subTest(where='after END', line=line):
                self.assert_unread(self.reader_message(self.EXACT + (line,)), self.checker_message())

    def test_the_marker_fold_is_a_name_of_its_own_and_the_question_fold_is_unchanged(self):
        # refutation round 3's repair first defined its fold as a second result._folded, which replaced the
        # question fold every caller of that name reads (the round's questions here; lane A's answers.py): two
        # questions differing only in case or white space would no longer be one. Each fold keeps its own name
        self.assertEqual(result._folded(' What  IS\tthe size? '), 'what is the size?')
        self.assertEqual(result._folded('What  is the size?'), result._folded('what is the size?'))
        self.assertEqual(result._section_folded('**D**X-RE\u00adVIEW &nbsp;D1'), 'DXREVIEW D1')
        self.assertIsNot(result._folded, result._section_folded)

    def test_a_marker_naming_another_line_or_code_leaves_the_sections_unread(self):
        # the instructions write each marker with its line and that line's code as listed: in the exact form, in
        # order, but naming another code or no listed line, a marker is no exact marker
        readers = {'a diagnosis with another code': ('LINE L1 45385', 'DX D1 K63.5', 'DX D2 K57.30', 'END'),
                   'a diagnosis line not listed': ('LINE L1 45385', 'DX D1 K63.5', 'DX D3 Z12.11', 'END'),
                   'a code line with another code': ('LINE L1 45380', 'DX D1 K63.5', 'DX D2 Z12.11', 'END'),
                   'a code line not listed': ('LINE L1 45385', 'LINE L2 45380', 'DX D1 K63.5', 'END')}
        checkers = {'a diagnosis review naming another code': ('REVIEW L1 45385', 'DXREVIEW D1 Z12.11',
                                                               'DXREVIEW D2 Z12.11', 'END'),
                    'a missed diagnosis not listed': ('REVIEW L1 45385', 'DXREVIEW D1 K63.5', 'DXMISSED E3 K57.30',
                                                      'END'),
                    'a code review naming another code': ('REVIEW L1 45380', 'DXREVIEW D1 K63.5', 'END')}
        cases = [(name, self.reader_message(lines), self.checker_message()) for name, lines in readers.items()]
        cases += [(name, self.reader_message(), self.checker_message(lines)) for name, lines in checkers.items()]
        for name, reader_message, checker_message in cases:
            with self.subTest(case=name):
                self.assertFalse(result.diagnosis_sections_read(reader_message, checker_message))
                self.assertEqual([key for key in self.filed(reader_message, checker_message) if key[0] in 'DE'], [])

    def test_the_checker_s_unread_sections_leave_the_whole_round_unread(self):
        # no partial filing across the round: the reader's exact D1 and D2 sections file nothing either
        filed = self.assert_unread(self.reader_message(), self.checker_message(
            ('REVIEW L1 45385', '• DXREVIEW D1 K63.5', 'DXREVIEW D2 Z12.11', 'DXMISSED E1 K57.30', 'END')))
        self.assertIn('after DX D1 K63.5', filed['_document'])
        self.assertIn('after DX D2 Z12.11', filed['_document'])

    def test_prose_led_by_no_section_s_word_keeps_the_sections_read(self):
        prose = ('Diagnosis: polyp', 'The diagnosis is K63.5.', 'Diagnosis: D3A.026 confirmed on pathology',
                 'Diagnosis - D3A.020 benign carcinoid', 'Diagnosis E11.9 type 2 diabetes',
                 'Diagnoses: polyp and diverticula', 'End-stage renal disease is not documented.',
                 'Endoscopy reached the cecum.', 'Reviewed with the attending.', 'Lines of the report are numbered.',
                 'Line-by-line reading of the note.', 'DXA scan is not part of this visit.', 'Missing pathology.',
                 'Next, DX D2 Z12.11 is listed.', 'Step 2: the polyp.', 'Ending the analysis here.', 'Endnote.',
                 'I read the whole note.', 'D1 vitamin is not relevant here.',
                 # refutation round 3: what the widened rule must leave alone - hyphen-joined words that are no
                 # section's word, short words before a period, letters of another script, markup around prose, a
                 # count with no "diagnosis" before it, a code after "diagnosis" in any markup
                 'Review-of-systems negative.', 'DX-reviewed by the attending.', 'End-to-end anastomosis was patent.',
                 'X-ray review is not part of this visit.', 'e.g. the polyp was removed whole.',
                 'Dr. Lee reviewed the pathology.', '\u03b1-fetoprotein was normal.',
                 'M\u00e9n\u00e9trier disease is not suggested.',
                 '<b>Impression</b>: two polyps.', '*Note*: the prep was adequate.', 'Diagnoses 1 and 2 are listed.',
                 '**Diagnosis:** D3A.026 benign carcinoid tumor', 'ICD-10-CM is not coded here.',
                 'The finding is described.\u2028The polyp was removed.',
                 # a letter and a hyphen before a word is one word, as the fold reads a hyphen - never a list letter
                 'A-line placement was confirmed.', '- A-line placed for monitoring.', 'A\u2010line was in place.',
                 'B-cell markers were not sent.', 'Re-review of the slides is not documented.')
        lines = ('LINE L1 45385', 'DX D1 K63.5', *prose, 'DX D2 Z12.11', 'END')
        self.assertTrue(result.diagnosis_sections_read(self.reader_message(lines), self.checker_message()))
        self.assertEqual(self.filed(self.reader_message(lines), self.checker_message())['D1'],
                         ['after DX D1 K63.5', *[f'after {line}' for line in prose], 'after DXREVIEW D1 K63.5'])

    def test_every_line_before_the_final_answer_is_read_and_none_after_its_start(self):
        # prose after END is read too - END is no licence: a marker-like line there leaves the sections unread...
        overview = ('LINE L1 45385', 'DX D1 K63.5', 'DX D2 Z12.11', 'END', 'The note is not signed.')
        self.assertTrue(result.diagnosis_sections_read(self.reader_message(overview), self.checker_message()))
        self.assert_unread(self.reader_message(overview + ('Review of the note is complete.',)), self.checker_message())
        # ... while the final answer's own lines are never read: its JSON writes "line": "L1", "line": "D1" in every
        # checker answer, each line of it marker-like, and the exact answers read
        text = result.message_text(self.checker_message())
        final = text[result.final_answer(text)[1]:].split('\n')
        written = [line for line in final if line.strip() == '"line": "D1",']
        self.assertEqual(len(written), 1)
        self.assertTrue(result._SECTION_LIKE.match(written[0]))
        self.assertTrue(result.diagnosis_sections_read(self.reader_message(), self.checker_message()))

    def test_combine_sends_every_diagnosis_line_to_review_when_the_sections_are_unread(self):
        read = result.combine(r.READER_DX, r.CHECKER_DX, diagnoses=True)
        unread = result.combine(r.READER_DX, r.CHECKER_DX, diagnoses=True, sections_read=False)
        self.assertEqual([(row['line'], row['status']) for row in read['diagnoses']],
                         [('D1', 'ready'), ('D2', 'needs_review'), ('E1', 'needs_review')])
        self.assertFalse(any('studio_reason' in row for row in read['diagnoses']))
        # (read with get: a combine that never adds the reason fails here by assertion, not by a KeyError - round 3)
        self.assertEqual([(row['line'], row['status'], row.get('studio_reason')) for row in unread['diagnoses']],
                         [(line, 'needs_review', result.SECTIONS_UNREAD) for line in ('D1', 'D2', 'E1')])
        self.assertEqual(result.SECTIONS_UNREAD, "The reply's diagnosis sections could not be read exactly.")
        # nothing else moves: the codes, questions and problems; each line's reason, listed status and second check
        self.assertEqual({key: value for key, value in unread.items() if key != 'diagnoses'},
                         {key: value for key, value in read.items() if key != 'diagnoses'})
        self.assertEqual([{key: value for key, value in row.items() if key not in ('status', 'studio_reason')}
                          for row in unread['diagnoses']],
                         [{key: value for key, value in row.items() if key != 'status'} for row in read['diagnoses']])
        self.assertEqual(unread['diagnoses'][0]['reason'], 'The visit is a screening colonoscopy.')
        # a round coded with ICD-10 off has no diagnosis line to send: release 2's combination either way
        self.assertEqual(result.combine(r.READER_DX, r.CHECKER_DX, sections_read=False),
                         result.combine(r.READER_DX, r.CHECKER_DX))


class UnreadSectionsKeepTheReadersRulingTests(SimpleTestCase):
    """The lead's D-X-134 (decisions-27, after run 2's stop at P3's short document, round 1; synthetic replies of the
    stop's shape, in general terms only). One prose line in the checker's CPT reviews, led by the diagnosis section's
    word and a D label, is marker-like and no exact marker, so the round's diagnosis sections are unread - D-X-83's
    detector, unchanged - and combine sent EVERY D and E line to needs_review, two lines both reads had ruled
    not_supported among them: the page offered them for review and the scorer counted them as suggested. Now the read
    that cannot be read contributes nothing and each line's state comes from what remains: a D line the reader ruled
    not_supported stays not_supported, whatever the second check says, when the reader's own reply read exactly; when
    the reader's reply is the one that cannot be read, that ruling is the unread read's and the line is what an exact
    read makes it (refutation clinical-0: never less review than the same replies read exactly); a line the reader
    proposes, a status not exactly one the instructions allow, and every line the checker added go to needs_review;
    every D and E line carries SECTIONS_UNREAD, nothing is filed under one, and the codes, questions and problems are
    those the round reads either way. A round read exactly is combined as before, and with ICD-10 off the combination
    is release 2's whatever ``sections_read`` says. The mutants are in laneCF/PROOFS.md and laneCF/REPAIR.md.
    Synthetic codes, never coding advice."""

    READER = f.reader_result(
        [f.code('45385'), f.code('43251', 'not_supported', reason='No snare was used in the upper tract.')],
        diagnoses=[f.diagnosis('K63.5', reason='A polyp of the colon is stated.'),
                   f.diagnosis('K57.30', 'not_supported', reason='No diverticula are described.'),
                   f.diagnosis('Z86.010', 'not_supported', reason='No earlier polyp is stated.')])
    CHECKER = f.checker_result(
        [r.review('L1', '45385'), r.review('L2', '43251', status='not_supported')],
        diagnosis_reviews=[f.dx_review('D1', 'K63.5'), f.dx_review('D2', 'K57.30', status='not_supported'),
                           f.dx_review('D3', 'Z86.010', status='not_supported')],
        missed_diagnoses=[f.diagnosis('K21.9', reason='Reflux is stated in the history.')])
    # the stop's shape, in general terms: a prose line inside a CPT review led by the diagnosis section's word - DX, or
    # "diagnosis" written out - and a D label
    PROSE = ('Diagnosis D2 is not documented as a current condition.', 'DX D3 is ruled out by the reader too.',
             'Diagnosis D2 and D3 were both ruled out above.')
    UNREAD = [('D1', 'needs_review', result.SECTIONS_UNREAD), ('D2', 'not_supported', result.SECTIONS_UNREAD),
              ('D3', 'not_supported', result.SECTIONS_UNREAD), ('E1', 'needs_review', result.SECTIONS_UNREAD)]

    @staticmethod
    def checker_message(checker, prose=None):
        """The checker's reply: its CPT reviews (REVIEW L1, REVIEW L2) with ``prose`` inside the first, then its exact
        diagnosis sections (a DXREVIEW per diagnosis review, a DXMISSED per missed diagnosis) and END, each citing."""
        blocks = [f.text_block('\nREVIEW L1 45385\n'), f.text_block('A.', [f.page_cite('cold snare', 2)])]
        if prose is not None:
            blocks += [f.text_block(f'\n{prose}\n'), f.text_block('B.', [f.page_cite('a ruled-out finding', 2)])]
        blocks += [f.text_block('\nREVIEW L2 43251\n'), f.text_block('C.', [f.page_cite('no snare', 2)])]
        for item in checker.get('diagnosis_reviews', []):
            blocks += [f.text_block(f"\nDXREVIEW {item['line']} {item['code']}\n"),
                       f.text_block('D.', [f.page_cite(f.DX_QUOTE, 2)])]
        for number, item in enumerate(checker.get('missed_diagnoses', []), start=1):
            blocks += [f.text_block(f"\nDXMISSED E{number} {item['code']}\n"),
                       f.text_block('E.', [f.page_cite('reflux symptoms', 2)])]
        return r.dx_checker_message(checker, sections=blocks + [f.text_block('\nEND\n')])

    @staticmethod
    def combined(reader_message, checker_message, **kwargs):
        """combine as studio.jobs calls it: the two replies read, and told whether their diagnosis sections read
        exactly and whether the reader's own did."""
        return result.combine(result.read_reader(reader_message), result.read_checker(checker_message),
                              sections_read=result.diagnosis_sections_read(reader_message, checker_message),
                              reader_read=result.reader_sections_read(reader_message), **kwargs)

    @staticmethod
    def sections(lines):
        """Each of ``lines`` on a line of its own, each but END then a quote of its own: 'after <the line>'."""
        out = []
        for line in lines:
            out.append(f.text_block(f'\n{line}\n'))
            if line != 'END':
                out.append(f.text_block('A sentence.', [f.page_cite(f'after {line}', 1)]))
        return out

    @staticmethod
    def statuses(combined):
        return [(row['line'], row['status'], row.get('studio_reason')) for row in combined['diagnoses']]

    def test_the_stop_s_shape_keeps_the_lines_both_reads_ruled_out_not_supported(self):
        reader_message = r.dx_reader_message(self.READER)
        # the control: the same replies without such a line read exactly, and combine as before
        self.assertTrue(result.diagnosis_sections_read(reader_message, self.checker_message(self.CHECKER)))
        exact = self.combined(reader_message, self.checker_message(self.CHECKER), diagnoses=True)
        self.assertEqual(self.statuses(exact), [('D1', 'ready', None), ('D2', 'not_supported', None),
                                                ('D3', 'not_supported', None), ('E1', 'needs_review', None)])
        old = release2.module('result')
        for prose in self.PROSE:
            checker_message = self.checker_message(self.CHECKER, prose)
            with self.subTest(prose=prose):
                # the detector is not loosened: a marker-like line still leaves the round's diagnosis sections unread
                self.assertFalse(result.diagnosis_sections_read(reader_message, checker_message))
                unread = self.combined(reader_message, checker_message, diagnoses=True)
                # the line the reader proposed goes to a person, the two it ruled out stay so, the checker's E1 goes to
                # a person; each with CPT Studio's reason (read with get: a combine that drops it fails by assertion)
                self.assertEqual(self.statuses(unread), self.UNREAD)
                # no partial filing: nothing under a D or E line; the code lines keep their own sections' quotes
                cited = result.citations(reader_message, checker_message, diagnoses=True)
                self.assertEqual([key for key in cited if key[0] in 'DE'], [])
                self.assertIn('cold snare', [item['text'] for item in cited['L1']])
                # nothing else moves: the codes - L2, the reader's not_supported code line, is not_supported either way
                # (code lines have no such path) -, the questions and the problems, and each line's other fields
                self.assertEqual([(row['line'], row['status']) for row in unread['codes']],
                                 [('L1', 'ready'), ('L2', 'not_supported')])
                self.assertEqual({key: value for key, value in unread.items() if key != 'diagnoses'},
                                 {key: value for key, value in exact.items() if key != 'diagnoses'})
                self.assertEqual([{key: value for key, value in row.items() if key not in ('status', 'studio_reason')}
                                  for row in unread['diagnoses']],
                                 [{key: value for key, value in row.items() if key != 'status'}
                                  for row in exact['diagnoses']])
                # with ICD-10 off, release 2's combination whatever sections_read says (the oracle: release 2's own)
                flags_off = self.combined(reader_message, checker_message)
                self.assertNotIn('diagnoses', flags_off)
                self.assertEqual(flags_off, old.combine(old.read_reader(reader_message),
                                                        old.read_checker(checker_message)))

    def test_a_line_the_reader_ruled_not_supported_stays_so_whatever_the_unread_check_says(self):
        # the checker can only hold or demote a line, and nothing offers a code no read supports: unread - the checker's
        # reply the one unread, as in the stop, so the reader's read exactly (reader_read) - no view of the second check
        # moves D2 off not_supported, and its second check is kept as read; read exactly, each view is combined as
        # before - only an agreement, with no diagnosis review unplaced, holds not_supported
        reader = f.reader_result([f.code('45385')], diagnoses=[f.diagnosis('K63.5'),
                                                                f.diagnosis('K57.30', 'not_supported')])
        views = {'agree': [f.dx_review('D2', 'K57.30', status='not_supported')],
                 'disagree': [f.dx_review('D2', 'K57.30', 'disagree', reason='Diverticula are described.')],
                 'no clear verdict': [f.dx_review('D2', 'K57.30', 'Agree', status='not_supported')],
                 'no review': [],
                 'an unplaced review besides': [f.dx_review('D2', 'K57.30', status='not_supported'),
                                                f.dx_review('D9', 'K92.1', 'disagree')],
                 'a review naming another code': [f.dx_review('D2', 'K57.31', status='not_supported')]}
        for view, reviews in views.items():
            checker = codes_only({'diagnosis_reviews': [f.dx_review('D1', 'K63.5'), *reviews]})
            parsed = (result.read_reader(r.dx_reader_message(reader)),
                      result.read_checker(r.dx_checker_message(checker)))
            with self.subTest(view=view):
                read = result.combine(*parsed, diagnoses=True)
                unread = result.combine(*parsed, diagnoses=True, sections_read=False, reader_read=True)
                self.assertEqual(read['diagnoses'][1]['status'], 'not_supported' if view == 'agree' else 'needs_review')
                self.assertEqual(self.statuses(unread), [('D1', 'needs_review', result.SECTIONS_UNREAD),
                                                         ('D2', 'not_supported', result.SECTIONS_UNREAD)])
                self.assertEqual(unread['diagnoses'][1]['second_check'], read['diagnoses'][1]['second_check'])

    def test_every_other_line_of_an_unread_round_goes_to_a_person(self):
        # fail-closed, as D-X-83 had it: a line the reader proposes (ready, needs_answer), one whose status is not
        # exactly one the instructions allow or that has none, and every line the checker added - one it wrote
        # not_supported or needs_answer too - goes to needs_review; only the reader's own not_supported line keeps its
        # status (the reader's reply read exactly, reader_read, as in the stop). Not exactly the status: written
        # folded (D4, D5), none (D6), padded (D7), as a list of one (D8), or a status the reader is not given (D9) -
        # refutation falsegreen-0: each mutant loosening "exactly" now meets a row it moves
        no_status = {key: value for key, value in f.diagnosis('K57.33').items() if key != 'status'}
        reader = f.reader_result([f.code('45385')], questions=[
            {'id': 'q1', 'question': 'Are diverticula described anywhere?', 'affects': []}], diagnoses=[
            f.diagnosis('K63.5'), f.diagnosis('K62.1', 'needs_answer'),
            f.diagnosis('K57.30', 'not_supported', question_ids=['q1']),
            f.diagnosis('K57.31', 'Not_Supported'), f.diagnosis('K57.32', 'not supported'), no_status,
            f.diagnosis('K57.90', 'not_supported '), f.diagnosis('K57.91', ['not_supported']),
            f.diagnosis('K57.92', 'needs_review')])
        checker = codes_only({
            'diagnosis_reviews': [f.dx_review(f'D{number}', item['code'], status=item.get('status') or 'ready')
                                  for number, item in enumerate(reader['diagnoses'], start=1)],
            'missed_diagnoses': [f.diagnosis('K21.9'), f.diagnosis('K29.70', 'not_supported'),
                                 f.diagnosis('K29.50', 'needs_answer')]})
        parsed = result.read_reader(r.dx_reader_message(reader)), result.read_checker(r.dx_checker_message(checker))
        unread = result.combine(*parsed, diagnoses=True, sections_read=False, reader_read=True)
        self.assertEqual([(row['line'], row['listed_status'], row['status'], row.get('studio_reason'))
                          for row in unread['diagnoses']],
                         [('D1', 'ready', 'needs_review', result.SECTIONS_UNREAD),
                          ('D2', 'needs_answer', 'needs_review', result.SECTIONS_UNREAD),
                          ('D3', 'not_supported', 'not_supported', result.SECTIONS_UNREAD),
                          ('D4', 'Not_Supported', 'needs_review', result.SECTIONS_UNREAD),
                          ('D5', 'not supported', 'needs_review', result.SECTIONS_UNREAD),
                          ('D6', None, 'needs_review', result.SECTIONS_UNREAD),
                          ('D7', 'not_supported ', 'needs_review', result.SECTIONS_UNREAD),
                          ('D8', ['not_supported'], 'needs_review', result.SECTIONS_UNREAD),
                          ('D9', 'needs_review', 'needs_review', result.SECTIONS_UNREAD),
                          ('E1', 'ready', 'needs_review', result.SECTIONS_UNREAD),
                          ('E2', 'not_supported', 'needs_review', result.SECTIONS_UNREAD),
                          ('E3', 'needs_answer', 'needs_review', result.SECTIONS_UNREAD)])
        # and read exactly, the same answers combine as before: each agreed line keeps the reader's status where the
        # instructions allow it, the checker's lines go to a person, and no line carries CPT Studio's reason
        read = result.combine(*parsed, diagnoses=True)
        self.assertEqual([(row['line'], row['status'], row.get('studio_reason')) for row in read['diagnoses']],
                         [('D1', 'ready', None), ('D2', 'needs_answer', None), ('D3', 'not_supported', None),
                          ('D4', 'needs_review', None), ('D5', 'needs_review', None), ('D6', 'needs_review', None),
                          ('D7', 'needs_review', None), ('D8', 'needs_review', None), ('D9', 'needs_review', None),
                          ('E1', 'needs_review', None), ('E2', 'needs_review', None), ('E3', 'needs_review', None)])
        # nothing else moves, on rows where it can fail (refutation falsegreen-1): D2 (needs_answer, agreed) holds CPT
        # Studio's question in either read - the questions are made from the statuses as read - and D3, kept
        # not_supported, shows the question it names
        self.assertEqual([(question['lines'], question['source']) for question in read['questions']],
                         [(['D3'], 'reader'), (['D2'], 'studio')])
        self.assertEqual(read['diagnoses'][2]['question'], 'Are diverticula described anywhere?')
        self.assertEqual({key: value for key, value in unread.items() if key != 'diagnoses'},
                         {key: value for key, value in read.items() if key != 'diagnoses'})
        self.assertEqual([{key: value for key, value in row.items() if key not in ('status', 'studio_reason')}
                          for row in unread['diagnoses']],
                         [{key: value for key, value in row.items() if key != 'status'} for row in read['diagnoses']])

    # the reader's reply in the instructions' form, and four replies of it the round cannot read exactly, each by one
    # line: prose led by "diagnosis" and a label number, prose led by "Dx", a D2 marker naming another code than its
    # line's, and one of D-X-83's normalizations
    READER_LINES = ('LINE L1 45385', 'LINE L2 43251', 'DX D1 K63.5', 'DX D2 K57.30', 'DX D3 Z86.010', 'END')
    READER_UNREAD = {
        'a prose line led by "diagnosis" and a label number': (
            'LINE L1 45385', 'LINE L2 43251', 'DX D1 K63.5', 'DX D2 K57.30',
            'Diagnosis 2 is not documented: no diverticula are described.', 'DX D3 Z86.010', 'END'),
        'a prose line led by "Dx"': (
            'LINE L1 45385', 'LINE L2 43251', 'DX D1 K63.5', 'Dx: the polyp is the only finding.', 'DX D2 K57.30',
            'DX D3 Z86.010', 'END'),
        "a marker naming another code than its line's": (
            'LINE L1 45385', 'LINE L2 43251', 'DX D1 K63.5', 'DX D2 K57.31', 'DX D3 Z86.010', 'END'),
        'emphasis': ('LINE L1 45385', 'LINE L2 43251', 'DX D1 K63.5', '**DX D2 K57.30**', 'DX D3 Z86.010', 'END')}

    def test_a_ruling_out_in_the_reader_s_own_unread_reply_never_gives_less_review_than_an_exact_read(self):
        # refutation clinical-0 (the adversarial pass over D-X-134): when the READER's reply is the one that cannot be
        # read exactly, its ruling is the unread read's - what remains is the checker's exact read - so a line the
        # reader ruled not_supported is what the round read exactly makes it: not_supported where the exact second check
        # agrees, a person's decision where it disagrees, says nothing or an unplaced review reaches it. Before, the
        # unread reply's ruling held the line not_supported over the exact disagreement: less review than the same
        # replies written exactly, and than d860c7778. The checker's reply the unread one (the stop's shape): D-X-134 as
        # ruled, the reader's exact ruling stands whatever the check says. Both unread: what the exact read makes it
        views = {'agree': [f.dx_review('D2', 'K57.30', status='not_supported')],
                 'disagree': [f.dx_review('D2', 'K57.30', 'disagree', reason='Diverticulosis is stated.')],
                 'no review': [],
                 'an unplaced review besides': [f.dx_review('D2', 'K57.30', status='not_supported'),
                                                f.dx_review('D9', 'K92.1', 'disagree')]}
        # (D1, D2, D3) as the round read exactly combines them, per view; E1, the checker's, is needs_review in all
        read_exactly = {'agree': ('ready', 'not_supported', 'not_supported'),
                        'disagree': ('ready', 'needs_review', 'not_supported'),
                        'no review': ('ready', 'needs_review', 'not_supported'),
                        'an unplaced review besides': ('needs_review', 'needs_review', 'needs_review')}
        unread_reason = result.SECTIONS_UNREAD
        exact_reader = r.dx_reader_message(self.READER, sections=self.sections(self.READER_LINES))
        for view, d2_reviews in views.items():
            checker = f.checker_result(
                [r.review('L1', '45385'), r.review('L2', '43251', status='not_supported')],
                diagnosis_reviews=[f.dx_review('D1', 'K63.5'), *d2_reviews,
                                   f.dx_review('D3', 'Z86.010', status='not_supported')],
                missed_diagnoses=[f.diagnosis('K21.9', reason='Reflux is stated in the history.')])
            # the checker marks each listed line it reviews, as the instructions write each marker (the D9 review names
            # no listed line and has no section), so its reply reads exactly; then the stop's prose in its first review
            lines = ('REVIEW L1 45385', 'REVIEW L2 43251', 'DXREVIEW D1 K63.5',
                     *(('DXREVIEW D2 K57.30',) if d2_reviews else ()), 'DXREVIEW D3 Z86.010', 'DXMISSED E1 K21.9',
                     'END')
            exact_checker = r.dx_checker_message(checker, sections=self.sections(lines))
            unread_checker = r.dx_checker_message(checker,
                                                  sections=self.sections(lines[:1] + self.PROSE[:1] + lines[1:]))
            d1, d2, d3 = read_exactly[view]
            read = self.combined(exact_reader, exact_checker, diagnoses=True)
            with self.subTest(view=view, unread='neither reply (the control)'):
                self.assertTrue(result.reader_sections_read(exact_reader))
                self.assertTrue(result.diagnosis_sections_read(exact_reader, exact_checker))
                self.assertEqual(self.statuses(read), [('D1', d1, None), ('D2', d2, None), ('D3', d3, None),
                                                       ('E1', 'needs_review', None)])
            with self.subTest(view=view, unread="the checker's reply, the stop's shape"):
                self.assertTrue(result.reader_sections_read(exact_reader))
                self.assertFalse(result.diagnosis_sections_read(exact_reader, unread_checker))
                self.assertEqual(self.statuses(self.combined(exact_reader, unread_checker, diagnoses=True)),
                                 self.UNREAD)
            for shape, reader_lines in self.READER_UNREAD.items():
                reader_message = r.dx_reader_message(self.READER, sections=self.sections(reader_lines))
                for unread, checker_message in (("the reader's reply", exact_checker),
                                                ('both replies', unread_checker)):
                    with self.subTest(view=view, unread=unread, shape=shape):
                        self.assertFalse(result.reader_sections_read(reader_message))
                        self.assertFalse(result.diagnosis_sections_read(reader_message, checker_message))
                        combined = self.combined(reader_message, checker_message, diagnoses=True)
                        # the reader's not_supported lines as the exact read has them; every other line to a person;
                        # each with CPT Studio's reason (read with get: a combine that drops it fails by assertion)
                        self.assertEqual(self.statuses(combined),
                                         [('D1', 'needs_review', unread_reason), ('D2', d2, unread_reason),
                                          ('D3', d3, unread_reason), ('E1', 'needs_review', unread_reason)])
                        # nothing else moves: codes, questions, problems; each line's second check as read
                        self.assertEqual({key: value for key, value in combined.items() if key != 'diagnoses'},
                                         {key: value for key, value in read.items() if key != 'diagnoses'})
                        self.assertEqual([row['second_check'] for row in combined['diagnoses']],
                                         [row['second_check'] for row in read['diagnoses']])
                        # no partial filing
                        cited = result.citations(reader_message, checker_message, diagnoses=True)
                        self.assertEqual([key for key in cited if key[0] in 'DE'], [])
                        # combine told nothing of the reader's own reply takes no ruling of it as read (fail-closed)
                        parsed = result.read_reader(reader_message), result.read_checker(checker_message)
                        self.assertEqual(result.combine(*parsed, diagnoses=True, sections_read=False), combined)


class ListingTests(SimpleTestCase):
    def test_the_checker_is_given_the_pointers_and_the_diagnoses_only_with_icd10_on(self):
        reader = f.reader_result(
            [f.pointed(f.code('45385'), 'D1'), f.code('45380', question='Separate site?')],
            diagnoses=[f.diagnosis('K635', question_ids=['Q1']),
                       {**f.diagnosis('Z12.11'), 'question': {'id': 'Q7', 'question': 'Was it a screening?'}}],
            questions=[{'id': 'Q1', 'question': 'Confirmed?', 'affects': ['D1']}])
        listed = result.listing(reader, diagnoses=True)
        self.assertEqual([line['diagnosis_pointers'] for line in listed['lines']], [['D1'], []])
        self.assertEqual(listed['diagnoses'], [{'line': 'D1', 'code': 'K63.5', 'status': 'ready', 'question_ids': ['Q1']},
                                               {'line': 'D2', 'code': 'Z12.11', 'status': 'ready',
                                                'question_ids': ['Q7']}])
        self.assertEqual([(item['id'], item['affects']) for item in listed['questions']], [('Q1', ['D1']),
                                                                                             ('Q7', ['D2'])])
        self.assertEqual(listed['problems'], [])  # release 3.2 (D-R32-T3 (b)): the reader wrote none
        plain = result.listing(reader)
        self.assertNotIn('diagnoses', plain)
        self.assertNotIn('problems', plain)
        self.assertEqual([sorted(line) for line in plain['lines']],
                         [sorted(('line', 'code', 'units', 'modifiers', 'status', 'question_ids')),
                          sorted(('line', 'code', 'units', 'modifiers', 'status', 'question_ids', 'question'))])

    def test_the_reader_diagnoses_before_the_checker_is_asked(self):
        reader = f.reader_result([f.code('45385')], diagnoses=['broken', f.diagnosis('K635'), f.diagnosis('k63.5')])
        self.assertEqual([(row['line'], row['code']) for row in result.reader_diagnoses(reader)],
                         [('D2', 'K63.5'), ('D3', 'k63.5')])
        self.assertTrue(all('asked' not in row and 'refs' not in row for row in result.reader_diagnoses(reader)))


# --- release 3.2, fix 1 (D-R32-1; FIX-PLAN.json fix 1): Fable's own hold signals reach the line ------------------------

def hold_reader(codes, diagnoses=(), questions=()):
    """A reader answer with ICD-10 on: ``codes``, ``diagnoses`` (a ready K63.5 when none is given) and ``questions``."""
    return f.reader_result(list(codes), diagnoses=list(diagnoses) or [f.diagnosis('K63.5')], questions=list(questions))


def hold_checker(reviews, dx_reviews=None, questions=(), **extra):
    """A checker answer with ICD-10 on: ``reviews``, ``dx_reviews`` (an agreeing review of D1 K63.5 when none is given)
    and ``questions``."""
    return f.checker_result(list(reviews), diagnosis_reviews=list(dx_reviews if dx_reviews is not None
                                                                     else [f.dx_review('D1', 'K63.5')]),
                            questions=list(questions), **extra)


def both_modes(reader, checker):
    """(combine with ICD-10 on, combine with ICD-10 off) of the two answers, read from their messages as studio.jobs
    reads them."""
    parsed = (result.read_reader(r.dx_reader_message(reader)), result.read_checker(r.dx_checker_message(checker)))
    return result.combine(*parsed, diagnoses=True), result.combine(*parsed)


class AskedAboutTests(SimpleTestCase):
    """D-R32-5 (b) as amended by the final fix's refutation (the lead's D519): asked_about gives the lines the reader
    listed that combine's asks() holds, in the round's order, read by combine's own code - and studio.jobs adopts no
    correction on them. Pinned against the hold itself: in a round whose every line the reader lists ready and every
    review agrees exactly, asked_about is exactly the lines held with CPT Studio's sentence, for each way the round
    asks about a line, and not one the hold does not hold; it lists a line the round asks about whatever its status
    (asks() reads what asks, never the status); and combine's own dict is unchanged - no key added, nothing stored
    (the parity with release 2 stands, D-X-41)."""

    QUESTION = 'Which polyp was sent in the separate jar?'

    def test_asked_about_is_every_line_the_hold_holds(self):
        q = {'id': 'Q1', 'question': self.QUESTION}
        agreed = [f.dx_review('D1', 'K63.5'), f.dx_review('D2', 'K57.30')]
        cases = (
            ('nothing asks', {}, {}, []),
            ("the reader's question naming L1", {'questions': [{**q, 'affects': ['L1']}]}, {}, ['L1']),
            ("the checker's question naming D2", {}, {'questions': [{**q, 'id': 'C1', 'affects': ['D2']}]}, ['D2']),
            ('a question naming the code D1 carries', {'questions': [{**q, 'affects': ['K63.5']}]}, {}, ['D1']),
            ("the reader's question naming no line", {'questions': [{**q, 'affects': []}]}, {}, ['L1', 'D1', 'D2']),
            ("the checker's question naming no line, named by nothing", {},
             {'questions': [{**q, 'id': 'C1', 'affects': []}]}, ['L1', 'D1', 'D2']),
            ("D1's own id naming no question", {'diagnoses': [f.diagnosis('K63.5', question_ids=['Q9']),
                                                              f.diagnosis('K57.30')]}, {}, ['D1']),
            ("L1's own question text", {'codes': [f.pointed(f.code('45385', question=self.QUESTION), 'D1', 'D2')]}, {},
             ['L1']),
            ("a review of D2 writing a question on itself", {},
             {'dx_reviews': [agreed[0], {**agreed[1], 'question': self.QUESTION}]}, ['D2']),
            # and not a line the hold does not hold: the checker's question naming no line that only a code review
            # placed nowhere names holds no line by itself (D-R32-1 (a), round 2; D-X-52) - L1 goes to a person for
            # that review, unheld, and no D line is asked about
            ("the checker's question naming no line, named only by a code review placed nowhere", {},
             {'reviews': [{**r.review('L9', '99999', 'disagree'), 'question_ids': ['C1']}],
              'questions': [{**q, 'id': 'C1', 'affects': ['99999']}]}, []))
        for name, reader_parts, checker_parts, want in cases:
            with self.subTest(round=name):
                reader = hold_reader(reader_parts.get('codes', [f.pointed(f.code('45385'), 'D1', 'D2')]),
                                     reader_parts.get('diagnoses', [f.diagnosis('K63.5'), f.diagnosis('K57.30')]),
                                     questions=reader_parts.get('questions', ()))
                checker = hold_checker([r.review('L1'), *checker_parts.get('reviews', ())],
                                       checker_parts.get('dx_reviews', agreed),
                                       questions=checker_parts.get('questions', ()))
                on, off = both_modes(reader, checker)
                held = [row['line'] for row in on['codes'] + on['diagnoses']
                        if row.get('studio_reason') == result.HELD_WHILE_AGREEING]
                parsed = (result.read_reader(r.dx_reader_message(reader)),
                          result.read_checker(r.dx_checker_message(checker)))
                self.assertEqual((result.asked_about(*parsed), held), (want, want))
                self.assertEqual((set(on), set(off)), ({'codes', 'questions', 'problems', 'diagnoses'},
                                                       {'codes', 'questions', 'problems'}))  # combine's dict as it was

    def test_a_line_the_round_asks_about_is_listed_whatever_its_status(self):
        # D1 disputed (its review disagrees: needs_review, not held) and named by the reader's question: listed
        reader = hold_reader([f.pointed(f.code('45385'), 'D1', 'D2')], [f.diagnosis('K63.5'), f.diagnosis('K57.30')],
                             questions=[{'id': 'Q1', 'question': self.QUESTION, 'affects': ['D1']}])
        checker = hold_checker([r.review('L1')], [f.dx_review('D1', 'K63.5', 'disagree', correct_code='K63.4'),
                                                 f.dx_review('D2', 'K57.30')])
        on, _off = both_modes(reader, checker)
        parsed = (result.read_reader(r.dx_reader_message(reader)), result.read_checker(r.dx_checker_message(checker)))
        self.assertEqual(result.asked_about(*parsed), ['D1'])
        self.assertEqual((rows_by_line(on)['D1']['status'], rows_by_line(on)['D1'].get('studio_reason')),
                         ('needs_review', None))


class HoldSignalTests(SimpleTestCase):
    """D-R32-1 (a), (b) and (e): in a round coded with ICD-10 on, a ready code or diagnosis line goes to a person when a
    review of it states another correct_code, correct_units, correct_modifiers or correct_status, or a question of the
    round names it, with CPT Studio's sentence; a not_supported line goes to a person when an agreeing review gives
    ready or needs_answer for that very code. Each case first fails on release 3 (main 2b480faea), where every such line
    kept the reader's status; with ICD-10 off each reads as release 2's. The mutants it exists to catch (BUILD.md;
    refutation round 2, L-r2-2-5 and L-r2-2-9): correct_status ignored, the question naming ignored, units not given
    read as the check's or as one, the oversized-digits guard removed."""

    def assert_held(self, row, off_row=None, listed='ready'):
        self.assertEqual(row['status'], 'needs_review')
        self.assertEqual(row.get('studio_reason'), result.HELD_WHILE_AGREEING)
        self.assertIs(row['second_check']['agrees'], True)  # the second check's own verdict, kept as written
        if off_row is not None:  # release 2's reading of the same answers: the reader's status, no CPT Studio sentence
            self.assertEqual(off_row['status'], listed)
            self.assertNotIn('studio_reason', off_row)

    def test_an_agreeing_review_stating_another_field_holds_a_ready_line(self):
        changes = (('status needs_answer', {'correct_status': 'needs_answer'}),
                   ('status not_supported', {'correct_status': 'not_supported'}),
                   ('a modifier added', {'correct_modifiers': ['59']}),
                   ('other units', {'correct_units': 2}),
                   ('units written as other digits', {'correct_units': '3'}),
                   ('another code', {'correct_code': '45380'}),
                   # an item in no shape a line reads, alone: were it skipped, the review would read [] - the line's
                   # own modifiers - and agree exactly (refutation round 1, L-r1-2-8)
                   ('a modifier in no shape a line reads', {'correct_modifiers': [{'x': 1}]}),
                   # the strict side of the lossless readings (L-r1-2-9): a status is read exactly, units as an integer
                   # or digits only - each other form is another value, so it can only hold
                   ('the status in another letter case', {'correct_status': 'Ready'}),
                   ('the status with white space', {'correct_status': ' ready'}),
                   ('units with white space around the digits', {'correct_units': ' 1'}),
                   ('units as a boolean', {'correct_units': True}),
                   ('units as a decimal', {'correct_units': 1.0}),
                   # digits more than an integer may be read from (Python's 4300-digit limit): another value, so the
                   # line holds - and the round never fails on it (refutation round 2, L-r2-2-9)
                   ('units in more digits than an integer may be read from', {'correct_units': '1' * 5000}))
        for name, change in changes:
            with self.subTest(change=name):
                on, off = both_modes(hold_reader([f.code('45385')]), hold_checker([{**r.review('L1'), **change}]))
                self.assert_held(on['codes'][0], off['codes'][0])
        # modifiers compare as a multiset: one listed twice, against a line listing it once, is another value
        on, off = both_modes(hold_reader([f.code('45385', modifiers=['59'])]),
                             hold_checker([{**r.review('L1'), 'correct_modifiers': ['59', '59']}]))
        self.assert_held(on['codes'][0], off['codes'][0])
        # with the needs_answer status, the checker's own question about the line holds it too
        on, off = both_modes(hold_reader([f.code('45385')]),
                             hold_checker([{**r.review('L1'), 'correct_status': 'needs_answer', 'question_ids': ['C1']}],
                                          questions=[{'id': 'C1', 'question': 'Which site?', 'affects': ['L1']}]))
        self.assert_held(on['codes'][0], off['codes'][0])
        self.assertEqual(on['codes'][0]['second_check']['question'], 'Which site?')
        self.assertEqual([question['lines'] for question in on['questions']], [['L1']])

    def test_two_agreeing_reviews_one_contrary_show_the_contrary_one(self):
        # the second check shows the first review that is not an exact agreement (D-R32-1 (d)): with every verdict
        # agree, the first agreeing review that states a contrary field - and nothing raises StopIteration
        for order in ((r.review('L1', reason='Exact.'), {**r.review('L1', reason='Two units.'), 'correct_units': 2}),
                      ({**r.review('L1', reason='Two units.'), 'correct_units': 2}, r.review('L1', reason='Exact.'))):
            with self.subTest(first=order[0]['reason']):
                on, off = both_modes(hold_reader([f.code('45385')]), hold_checker(list(order)))
                row = on['codes'][0]
                self.assertEqual((row['status'], row['second_check']['reason'], row['second_check']['correct_units'],
                                  row['second_check']['reviews']), ('needs_review', 'Two units.', 2, 2))
                self.assertEqual(off['codes'][0]['second_check']['reason'], order[0]['reason'])  # release 2's: the first
        # and a diagnosis line's, through its own call (_combined_diagnoses): the review naming another code, in either
        # order (refutation round 1, L-r1-2-10)
        exact = f.dx_review('D1', 'K63.5', reason='Exact.')
        other = f.dx_review('D1', 'K63.5', reason='Another code.', correct_code='K63.9')
        for order in ((exact, other), (other, exact)):
            with self.subTest(diagnosis_first=order[0]['reason']):
                on, _off = both_modes(hold_reader([f.code('45385')]), hold_checker([r.review('L1')], list(order)))
                row = rows_by_line(on)['D1']
                self.assertEqual((row['status'], row['second_check']['reason'], row['second_check']['correct_code'],
                                  row['second_check']['reviews']), ('needs_review', 'Another code.', 'K63.9', 2))

    def test_a_modifier_on_a_line_whose_modifiers_were_not_given_holds_it(self):
        bare = {**f.code('45385'), 'modifiers': None}  # none given: a modifier the check lists is another
        on, off = both_modes(hold_reader([bare]), hold_checker([{**r.review('L1'), 'correct_modifiers': ['59']}]))
        self.assert_held(on['codes'][0], off['codes'][0])

    def test_units_on_a_line_whose_units_were_not_given_hold_it(self):
        # none given: units the check lists are another value - 1 too, never read as the line's own - and a value in no
        # shape units are read in can only hold (refutation round 2, L-r2-2-5)
        bare = {**f.code('45385'), 'units': None}
        for units in (1, 'one'):
            with self.subTest(correct_units=units):
                on, off = both_modes(hold_reader([bare]), hold_checker([{**r.review('L1'), 'correct_units': units}]))
                self.assert_held(on['codes'][0], off['codes'][0])

    def test_a_question_naming_a_ready_line_holds_it(self):
        cases = (
            ('its own question_ids', [{**f.code('45385'), 'question_ids': ['Q1']}],
             [{'id': 'Q1', 'question': 'Was it removed whole?', 'affects': []}], [r.review('L1')], []),
            ("a checker question's affects", [f.code('45385')], [], [r.review('L1')],
             [{'id': 'C1', 'question': 'Was it removed whole?', 'affects': ['L1']}]),
            ("an agreeing review's question_ids", [f.code('45385')], [],
             [{**r.review('L1'), 'question_ids': ['C1']}],
             [{'id': 'C1', 'question': 'Was it removed whole?', 'affects': []}]),
            ("a reader question's affects, by the line's code", [f.code('45385')],
             [{'id': 'Q1', 'question': 'Was it removed whole?', 'affects': ['45385']}], [r.review('L1')], []))
        for name, codes, questions, reviews, checker_questions in cases:
            with self.subTest(naming=name):
                on, off = both_modes(hold_reader(codes, questions=questions),
                                     hold_checker(reviews, questions=checker_questions))
                self.assert_held(on['codes'][0], off['codes'][0])
                self.assertEqual([question['lines'] for question in on['questions']], [['L1']])

    def test_a_review_s_own_question_holds_its_ready_line(self):
        # D-R32-1 (a) as amended by refutation round 1 (L-r1-0-4): a review that belongs to a ready line and writes a
        # question, or a reference to one, on itself holds the line - its own text, a question object without an id, an
        # id naming no question, an item of question_ids naming nothing. Each is asked only as before (a review's own
        # question without an id by the needs_answer fallback alone), so this round asks none of them
        asked = (('its own question text', {'question': 'Was the polyp retrieved?'}),
                 ('a question object without an id', {'question_ids': [{'question': 'Was the polyp retrieved?'}]}),
                 ('an id naming no question', {'question_ids': ['C1']}),
                 ('an item of question_ids naming nothing', {'question_ids': [{'text': 'Was the polyp retrieved?'}]}))
        for name, change in asked:
            with self.subTest(line='L1', review=name):
                on, off = both_modes(hold_reader([f.code('45385')]), hold_checker([{**r.review('L1'), **change}]))
                self.assert_held(on['codes'][0], off['codes'][0])
                self.assertEqual(on['questions'], [])
        for name, change in asked + (('a question in a shape no question has', {'question': 5}),):
            with self.subTest(line='D1', review=name):
                on, _off = both_modes(hold_reader([f.code('45385')]),
                                      hold_checker([r.review('L1')], [{**f.dx_review('D1', 'K63.5'), **change}]))
                found = rows_by_line(on)
                self.assert_held(found['D1'])
                self.assertEqual(found['L1']['status'], 'ready')  # a diagnosis's signal never holds a code line
        # controls: a review naming nothing - an empty list, a null or blank item, blank text - holds nothing
        for name, change in (('no question', {}), ('an empty list', {'question_ids': []}),
                             ('a null item', {'question_ids': [None]}), ('a blank id', {'question_ids': ['']}),
                             ('blank text', {'question': ' '})):
            with self.subTest(control=name):
                on, _off = both_modes(hold_reader([f.code('45385')]), hold_checker([{**r.review('L1'), **change}]))
                self.assertEqual(on['codes'][0]['status'], 'ready')
                self.assertNotIn('studio_reason', on['codes'][0])

    def test_a_line_s_own_reference_naming_no_question_holds_it(self):
        # D-R32-1 (a) as amended by refutation round 2 (L-r2-0-0): the reader's instructions give a code's and a
        # diagnosis's question_ids as the ids of the questions it depends on, as the checker's give a review's - so a
        # ready line whose own reference names no question (an id naming none, an item of question_ids naming nothing,
        # a diagnosis's question in a shape no question has) goes to a person, as the same reference on its review does
        # (L-r1-0-4). Nothing new is asked: a question the reader wrote with no id still names no line
        plain = 'Was the polyp retrieved?'
        # a question naming no line holds every ready line (the merged fix's refutation round 1, F-r1-0-2), so beside
        # one the line's own reference is not what holds it: the plain-text case shows only that the id names no such
        # question. Where the round's question names D1, L1's own reference alone holds it, and the control below -
        # the same round, L1 writing no reference - keeps L1 ready (round 2, F-r2-0-2 and F-r2-1-0: the case whose
        # question the id does not carry asked about no line, so F-r1-0-2's rule held L1 there whatever its reference)
        about_d1 = {'id': 'Q-1', 'question': plain, 'affects': ['D1']}
        cases = (('an id naming no question', {'question_ids': ['Q1']}, ()),
                 ('an id naming no question, the question written as plain text', {'question_ids': ['Q1']}, (plain,)),
                 ('an id the question does not carry', {'question_ids': ['Q1']}, (about_d1,)),
                 ('an integer id naming no question', {'question_ids': [7]}, ()),
                 ('an id written alone, not in a list', {'question_ids': 'Q1'}, ()),
                 ('an item of question_ids naming nothing', {'question_ids': [{'text': plain}]}, ()),
                 ('an item of question_ids naming nothing, the question naming D1', {'question_ids': [{'text': plain}]},
                  (about_d1,)))
        for name, change, questions in cases:
            with self.subTest(line='L1', own=name):
                on, off = both_modes(hold_reader([{**f.code('45385'), **change}], questions=questions),
                                     hold_checker([r.review('L1')]))
                self.assert_held(on['codes'][0], off['codes'][0])
                named = [question['affects'] if isinstance(question, dict) else [] for question in questions]
                self.assertEqual([question['lines'] for question in on['questions']], named)
        on, _off = both_modes(hold_reader([f.code('45385')], questions=(about_d1,)), hold_checker([r.review('L1')]))
        self.assertEqual([question['lines'] for question in on['questions']], [['D1']])
        self.assertEqual((on['codes'][0]['status'], on['codes'][0].get('studio_reason')), ('ready', None))
        for name, change in (('an id naming no question', {'question_ids': ['Q1']}),
                             ('an item of question_ids naming nothing', {'question_ids': [{'text': plain}]}),
                             ('a question in a shape no question has', {'question': 5})):
            with self.subTest(line='D1', own=name):
                on, _off = both_modes(hold_reader([f.code('45385')], [{**f.diagnosis('K63.5'), **change}]),
                                      hold_checker([r.review('L1')]))
                found = rows_by_line(on)
                self.assert_held(found['D1'])
                self.assertEqual(found['L1']['status'], 'ready')  # a diagnosis's own reference never holds a code line
        # controls: a line whose question_ids name nothing - written empty, a null or a blank item, null - holds nothing
        for name, change in (('an empty list', {'question_ids': []}), ('a null item', {'question_ids': [None]}),
                             ('a blank id', {'question_ids': ['']}), ('null', {'question_ids': None})):
            for line in ('L1', 'D1'):
                with self.subTest(control=name, line=line):
                    codes = [{**f.code('45385'), **change}] if line == 'L1' else [f.code('45385')]
                    diagnoses = [{**f.diagnosis('K63.5'), **change}] if line == 'D1' else []
                    on, _off = both_modes(hold_reader(codes, diagnoses), hold_checker([r.review('L1')]))
                    row = rows_by_line(on)[line]
                    self.assertEqual((row['status'], row.get('studio_reason')), ('ready', None))

    def test_a_ready_diagnosis_line_holds_on_the_same_signals(self):
        cases = (('another correct_code', [f.dx_review('D1', 'K63.5', correct_code='K63.50')], [], []),
                 # the status alone, no question naming the line: its own signal (refutation round 1, L-r1-2-4)
                 ('correct_status needs_answer, no question naming it',
                  [f.dx_review('D1', 'K63.5', status='needs_answer')], [], []),
                 ('correct_status needs_answer and C1 affecting it',
                  [{**f.dx_review('D1', 'K63.5', status='needs_answer'), 'question_ids': ['C1']}], [],
                  [{'id': 'C1', 'question': 'Is the polyp confirmed?', 'affects': ['D1']}]),
                 ('a question naming it alone', [f.dx_review('D1', 'K63.5')],
                  [{'id': 'Q1', 'question': 'Is the polyp confirmed?', 'affects': ['D1']}], []))
        for name, dx_reviews, questions, checker_questions in cases:
            with self.subTest(case=name):
                on, _off = both_modes(hold_reader([f.code('45385')], questions=questions),
                                      hold_checker([r.review('L1')], dx_reviews, questions=checker_questions))
                found = rows_by_line(on)
                self.assert_held(found['D1'])
                self.assertEqual(found['L1']['status'], 'ready')  # a diagnosis's signal never holds a code line

    def test_a_not_supported_line_an_agreeing_review_supports_goes_to_a_person(self):
        for name, change in (('ready, the same code', {'correct_status': 'ready'}),
                             ('needs_answer, no code written', {'correct_status': 'needs_answer', 'correct_code': None}),
                             ('ready, the same code with its book mark', {'correct_status': 'ready',
                                                                          'correct_code': '+45385'})):
            with self.subTest(change=name):
                on, off = both_modes(hold_reader([f.code('45385', 'not_supported', units=0)]),
                                     hold_checker([{**r.review('L1', status='not_supported'), **change}]))
                self.assert_held(on['codes'][0], off['codes'][0], listed='not_supported')
        on, _off = both_modes(hold_reader([f.code('45385')], [f.diagnosis('K63.5', 'not_supported')]),
                              hold_checker([r.review('L1')], [f.dx_review('D1', 'K63.5', status='ready')]))
        self.assert_held(rows_by_line(on)['D1'])


class HoldSignalMirrorTests(SimpleTestCase):
    """D-R32-1's mirrors - what stays as release 3 read it: a contrary correct_code alone never moves a not_supported
    line (the doc-gxpaw5un shape: no read supports the code listed); a field written in an equivalent form, or not
    written, holds nothing; needs_answer, M and E lines are untouched; a pointer-only difference under agree keeps a
    line ready (test_the_k21_0_header_and_its_child_added_by_the_check, unchanged). The mutants it exists to catch
    (BUILD.md; refutation round 2, L-r2-2-3 and L-r2-2-6): the blanket form (any differing field moves any line), every
    ready line held, a question holding a not_supported line, a D line release 2's rule holds shown as (a) holds it."""

    def test_a_contrary_code_alone_never_moves_a_not_supported_line(self):
        for status in ('not_supported', 'ready', 'needs_answer'):
            with self.subTest(correct_status=status):
                on, _off = both_modes(
                    hold_reader([f.code('45385')], [f.diagnosis('K63.5', 'not_supported')]),
                    hold_checker([r.review('L1')], [f.dx_review('D1', 'K63.5', status=status, correct_code='K63.9')]))
                self.assertEqual(rows_by_line(on)['D1']['status'], 'not_supported')
                self.assertNotIn('studio_reason', rows_by_line(on)['D1'])
                on, _off = both_modes(hold_reader([f.code('45385', 'not_supported', units=0)]),
                                      hold_checker([{**r.review('L1', status=status), 'correct_code': '45380'}]))
                self.assertEqual(on['codes'][0]['status'], 'not_supported')

    def test_a_question_naming_a_not_supported_line_never_moves_it(self):
        # D-R32-1 (a) holds a line the reader lists ready that a question names, or a review of it asks; a not_supported
        # line moves only by (b) - an agreeing review giving ready or needs_answer for that very code. Each naming (a)
        # reads - the line's own question_ids, a reader's or the checker's question's affects, an agreeing review's
        # question_ids or its own question text - leaves a not_supported line not_supported, with no CPT Studio
        # sentence, as release 2 reads it (refutation round 2, L-r2-2-3: no test put a question on a not_supported code
        # line, so holding one passed every test and moved three of acc120's stored lines)
        line = f.code('45385', 'not_supported', units=0)
        agrees = {**r.review('L1', status='not_supported'), 'correct_units': 0}
        asked = {'id': 'Q1', 'question': 'Was it removed whole?', 'affects': []}
        cases = (('its own question_ids', [{**line, 'question_ids': ['Q1']}], [asked], [agrees], []),
                 ("a reader question's affects", [line], [{**asked, 'affects': ['L1']}], [agrees], []),
                 ("a checker question's affects", [line], [], [agrees], [{**asked, 'id': 'C1', 'affects': ['L1']}]),
                 ("an agreeing review's question_ids", [line], [], [{**agrees, 'question_ids': ['C1']}],
                  [{**asked, 'id': 'C1'}]),
                 ("an agreeing review's own question text", [line], [],
                  [{**agrees, 'question': 'Was it removed whole?'}], []))
        for name, codes, questions, reviews, checker_questions in cases:
            with self.subTest(naming=name):
                on, off = both_modes(hold_reader(codes, questions=questions),
                                     hold_checker(reviews, questions=checker_questions))
                self.assertEqual((on['codes'][0]['status'], on['codes'][0].get('studio_reason')),
                                 ('not_supported', None))
                self.assertEqual(on['codes'], off['codes'])  # release 2's reading of the same answers
        # and a diagnosis line the reader lists not_supported, its own question_ids naming Q1 (until now held only by
        # release 3's test_every_other_line_of_an_unread_round_goes_to_a_person, which predates D-R32-1)
        ruled_out = f.diagnosis('K63.5', 'not_supported', question_ids=['Q1'])
        on, _off = both_modes(hold_reader([f.code('45385')], [ruled_out], questions=[asked]),
                              hold_checker([r.review('L1')], [f.dx_review('D1', 'K63.5', status='not_supported')]))
        row = rows_by_line(on)['D1']
        self.assertEqual((row['status'], row.get('studio_reason')), ('not_supported', None))
        self.assertEqual([question['lines'] for question in on['questions']], [['D1']])

    def test_an_equivalent_or_unwritten_field_keeps_a_ready_line_ready(self):
        line = f.code('45385', modifiers=['XS', '59'])
        same = (('modifiers in another order and case, blank items and white space',
                 {'correct_modifiers': ['59 ', 'xs', ' ']}),
                ('an integer modifier', {'correct_modifiers': [59, 'XS']}),
                ("the code with the book's mark and white space", {'correct_code': ' +45385 '}),
                ('the code as an integer', {'correct_code': 45385}),  # its decimal string (L-r1-2-9)
                ('units as digits', {'correct_units': '1'}), ('null units', {'correct_units': None}),
                ('blank units', {'correct_units': ' '}), ('no status', {'correct_status': None}),
                ('a blank code', {'correct_code': ''}), ('null modifiers', {'correct_modifiers': None}))
        for name, change in same:
            with self.subTest(field=name):
                review = {**r.review('L1'), 'correct_modifiers': ['XS', '59'], **change}
                on, _off = both_modes(hold_reader([line]), hold_checker([review]))
                self.assertEqual(on['codes'][0]['status'], 'ready')
                self.assertNotIn('studio_reason', on['codes'][0])
        absent = {key: value for key, value in r.review('L1').items()
                  if key not in ('correct_code', 'correct_units', 'correct_modifiers', 'correct_status')}
        on, _off = both_modes(hold_reader([f.code('45385')]), hold_checker([absent]))
        self.assertEqual(on['codes'][0]['status'], 'ready')
        # a HCPCS code in another letter case, with white space around it, is the same code
        on, _off = both_modes(hold_reader([f.code('G0121')]),
                              hold_checker([{**r.review('L1', 'G0121'), 'correct_code': ' g0121 '}]))
        self.assertEqual(on['codes'][0]['status'], 'ready')
        # a line whose modifiers were not given has none: an empty list agrees with it
        bare = {**f.code('45385'), 'modifiers': None}
        on, _off = both_modes(hold_reader([bare]), hold_checker([r.review('L1')]))
        self.assertEqual(on['codes'][0]['status'], 'ready')
        # a diagnosis review's correct_code written dotless is the line's own code, read dotted (L-r1-2-9)
        on, _off = both_modes(hold_reader([f.code('45385')]),
                              hold_checker([r.review('L1')], [f.dx_review('D1', 'K63.5', correct_code='K635')]))
        row = rows_by_line(on)['D1']
        self.assertEqual((row['status'], row.get('studio_reason')), ('ready', None))

    def test_needs_answer_m_and_e_lines_are_untouched(self):
        reader = hold_reader([f.code('45380', 'needs_answer', question='Was a biopsy taken?')],
                             [f.diagnosis('K63.5', 'needs_answer', question_ids=['Q1'])],
                             questions=[{'id': 'Q1', 'question': 'Is it confirmed?', 'affects': ['D1']}])
        checker = hold_checker([{**r.review('L1', '45380', status='needs_answer'), 'correct_units': 3}],
                               [{**f.dx_review('D1', 'K63.5', status='ready'), 'correct_code': 'K63.9'}],
                               missed=[r.missed('45378')], missed_diagnoses=[f.diagnosis('K57.30')])
        on, off = both_modes(reader, checker)
        found = rows_by_line(on)
        self.assertEqual([(line, found[line]['status']) for line in ('L1', 'M1', 'D1', 'E1')],
                         [('L1', 'needs_answer'), ('M1', 'needs_review'), ('D1', 'needs_answer'),
                          ('E1', 'needs_review')])
        self.assertFalse(any('studio_reason' in row for row in found.values()))
        self.assertEqual(on['codes'], off['codes'])
        # and with an exact agreement placed first on L1 and on D1, each second check shows it, as release 3 shows it:
        # D-R32-1 (d) reads only a line (a) or (b) holds (refutation round 1, L-r1-1-0)
        checker = hold_checker([r.review('L1', '45380', status='needs_answer', reason='Exact.'),
                                {**r.review('L1', '45380', status='needs_answer'), 'correct_units': 3}],
                               [f.dx_review('D1', 'K63.5', status='needs_answer', reason='Exact.'),
                                {**f.dx_review('D1', 'K63.5', status='ready'), 'correct_code': 'K63.9'}],
                               missed=[r.missed('45378')], missed_diagnoses=[f.diagnosis('K57.30')])
        on, off = both_modes(reader, checker)
        found = rows_by_line(on)
        self.assertEqual([(line, found[line]['status'], found[line]['second_check']['reason'])
                          for line in ('L1', 'D1')], [('L1', 'needs_answer', 'Exact.'), ('D1', 'needs_answer', 'Exact.')])
        self.assertEqual(on['codes'], off['codes'])

    def test_a_line_d_r32_1_does_not_hold_shows_the_review_release_3_shows(self):
        # D-R32-1 (d) as amended by refutation round 1 (L-r1-1-0): the second check shows the first agreeing review that
        # states a contrary field only on a line (a) or (b) holds; every other line shows the first review, as release 3
        # does - a not_supported line (b) does not move, a ready line release 2's rule already holds, their D lines
        exact = {**r.review('L1', status='not_supported', reason='Reason A.'), 'correct_units': 0}
        other = {**exact, 'reason': 'Reason B.', 'correct_code': '45380'}
        cases = (
            ('a not_supported line (b) leaves', [f.code('45385', 'not_supported', units=0)], [exact, other],
             'not_supported'),
            ('a ready line an unmatched review already holds', [f.code('45385')],
             [r.review('L1', reason='Reason A.'), {**r.review('L1', reason='Reason B.'), 'correct_units': 2},
              f.review('45385', reason='Unmatched.')], 'needs_review'))
        for name, codes, reviews, status in cases:
            with self.subTest(line=name):
                on, off = both_modes(hold_reader(codes), hold_checker(reviews))
                row = on['codes'][0]
                self.assertEqual((row['status'], row['second_check']['reason']), (status, 'Reason A.'))
                self.assertEqual(on['codes'], off['codes'])  # release 2's reading of the same answers
        on, _off = both_modes(hold_reader([f.code('45385')], [f.diagnosis('K63.5', 'not_supported')]),
                              hold_checker([r.review('L1')], [
                                  f.dx_review('D1', 'K63.5', status='not_supported', reason='Reason A.'),
                                  f.dx_review('D1', 'K63.5', status='not_supported', reason='Reason B.',
                                              correct_code='K63.4')]))
        row = rows_by_line(on)['D1']
        self.assertEqual((row['status'], row['second_check']['reason'], row['second_check']['correct_code']),
                         ('not_supported', 'Reason A.', 'K63.5'))
        # and a D line release 2's rule already holds - a diagnosis review naming no line (D9) is unplaced - whose
        # agreeing reviews state another code, or give a not_supported line ready: neither (a) nor (b) holds it, so it
        # shows its first review and carries no CPT Studio sentence (refutation round 2, L-r2-2-6)
        for listed, contrary in (('ready', {'correct_code': 'K63.9'}), ('not_supported', {'correct_status': 'ready'})):
            with self.subTest(diagnosis=listed):
                first = f.dx_review('D1', 'K63.5', status=listed, reason='Reason A.')
                on, _off = both_modes(hold_reader([f.code('45385')], [f.diagnosis('K63.5', listed)]),
                                      hold_checker([r.review('L1')], [first, {**first, 'reason': 'Reason B.', **contrary},
                                                                      f.dx_review('D9', 'K63.5')]))
                row = rows_by_line(on)['D1']
                self.assertEqual((row['status'], row['second_check']['reason'], row.get('studio_reason')),
                                 ('needs_review', 'Reason A.', None))

    def test_a_question_naming_only_another_line_leaves_a_ready_line_ready(self):
        on, _off = both_modes(hold_reader([f.code('45385'), f.code('45380', 'needs_answer')]),
                              hold_checker([r.review('L1'), r.review('L2', '45380', status='needs_answer')],
                                           questions=[{'id': 'C1', 'question': 'Was a biopsy taken?',
                                                       'affects': ['L2']}]))
        self.assertEqual([(row['line'], row['status']) for row in on['codes']],
                         [('L1', 'ready'), ('L2', 'needs_answer')])

    def test_a_pointer_only_difference_under_agree_keeps_a_ready_line(self):
        on, _off = both_modes(hold_reader([f.pointed(f.code('45385'), 'D1')]),
                              hold_checker([{**r.review('L1'), 'correct_diagnosis_pointers': ['D1', 'E1']}],
                                           missed_diagnoses=[f.diagnosis('K57.30')]))
        self.assertEqual(on['codes'][0]['status'], 'ready')
        self.assertNotIn('studio_reason', on['codes'][0])


class UnnamedQuestionHoldTests(SimpleTestCase):
    """D-R32-1 (a) as amended by the merged fix's refutation round 1 (F-r1-0-2): a question of the round that names no
    line - none of its affects naming a line of the round, no line or review naming it by an id or writing it on
    itself, so its stored lines are empty - holds every line the reader listed ready, code and diagnosis lines alike,
    with CPT Studio's sentence: nothing says which line it concerns, as a review placed nowhere reaches every line.
    Fails first on the merged fix F (0c8106d69), where such a question held no line (acc120's doc-3rqpn2ts round 1:
    every line read "Ready for approval" while the question that settled D3's code was open). Nothing new is asked;
    needs_answer and not_supported lines, the missed lines and every round coded with ICD-10 off are as before, and
    D-R32-6 releases none of the held lines. As amended by round 2 (F-r2-0-0): a question a review names by an id, or
    writes on itself with one, is not such a question even when its stored lines are empty - they are when that review
    is placed nowhere, which adds no line - so it holds no line by itself, and the review holds what D-X-52 lets it
    reach: never a code line for a diagnosis review, never a D line for a code review (fails first on 813e11707, which
    held them with CPT Studio's sentence beside exact agreements; F-r2-1-2's pin, written to that reading). As amended
    by the final fix's refutation (the lead's D519): a question the reader writes that names no line holds every ready
    line whatever review names it - the exception above is any other question's (fails first on d6a87b0cb, which held
    no line beside the reader's question once a review placed nowhere named it)."""

    QUESTION = 'Which polyp was sent in the separate jar?'

    def assert_held(self, row):
        self.assertEqual((row['status'], row.get('studio_reason')), ('needs_review', result.HELD_WHILE_AGREEING))
        self.assertIs(row['second_check']['agrees'], True)  # the second check's own verdict, kept as written

    def test_a_reader_that_asks_naming_no_line_and_leaves_every_line_ready(self):
        # doc-3rqpn2ts round 1's shape in synthetic codes: two code lines and five diagnoses listed ready, one code line
        # not_supported, and one reader question with an empty affects; the check agrees with every line exactly and
        # asks nothing - every ready line goes to a person, the not_supported line stays as listed
        diagnoses = ('K63.5', 'K57.30', 'K64.8', 'D12.5', 'Z86.010')
        on, off = both_modes(
            hold_reader([f.code('45385'), f.code('45380'), f.code('43239', 'not_supported')],
                        [f.diagnosis(code) for code in diagnoses],
                        questions=[{'id': 'Q1', 'question': self.QUESTION, 'affects': []}]),
            hold_checker([r.review('L1'), r.review('L2', '45380'), r.review('L3', '43239', status='not_supported')],
                         [f.dx_review(f'D{number}', code) for number, code in enumerate(diagnoses, start=1)]))
        self.assertEqual([(question['text'], question['lines']) for question in on['questions']],
                         [(self.QUESTION, [])])  # asked as written, naming no line
        found = rows_by_line(on)
        for line in ('L1', 'L2', 'D1', 'D2', 'D3', 'D4', 'D5'):
            with self.subTest(line=line):
                self.assert_held(found[line])
        self.assertEqual((found['L3']['status'], found['L3'].get('studio_reason')), ('not_supported', None))
        # release 2's reading of the same answers: the reader's statuses, no CPT Studio sentence
        self.assertEqual([(row['status'], row.get('studio_reason')) for row in off['codes']],
                         [('ready', None), ('ready', None), ('not_supported', None)])

    def test_every_way_a_question_names_no_line_holds_the_ready_lines(self):
        cases = (('a reader question whose affects is empty', [{'id': 'Q1', 'question': self.QUESTION, 'affects': []}],
                  []),
                 ('a reader question with no affects', [{'id': 'Q1', 'question': self.QUESTION}], []),
                 ('a reader question written as plain text', [self.QUESTION], []),
                 ('a checker question whose affects is empty', [],
                  [{'id': 'C1', 'question': self.QUESTION, 'affects': []}]),
                 ('a question naming a label no line has', [{'id': 'Q1', 'question': self.QUESTION, 'affects': ['D9']}],
                  []),
                 ('a question naming a code no line carries', [],
                  [{'id': 'C1', 'question': self.QUESTION, 'affects': ['45380']}]))
        for name, questions, checker_questions in cases:
            with self.subTest(question=name):
                on, off = both_modes(
                    hold_reader([f.code('45385'), f.code('43239')], [f.diagnosis('K63.5'), f.diagnosis('K57.30')],
                                questions=questions),
                    hold_checker([r.review('L1'), r.review('L2', '43239')],
                                 [f.dx_review('D1', 'K63.5'), f.dx_review('D2', 'K57.30')],
                                 questions=checker_questions))
                self.assertEqual([question['lines'] for question in on['questions']], [[]])
                found = rows_by_line(on)
                for line in ('L1', 'L2', 'D1', 'D2'):
                    self.assert_held(found[line])
                self.assertEqual([(row['status'], row.get('studio_reason')) for row in off['codes']],
                                 [('ready', None), ('ready', None)])

    def test_a_question_a_review_placed_nowhere_names_holds_no_line_of_the_other_kind(self):
        # D-R32-1 (a) as amended by the merged fix's refutation round 2 (F-r2-0-0; F-r2-1-2's pin): a review placed
        # nowhere - a diagnosis review naming D2 with another code, or D9, a line the round does not have; a code
        # review naming L9 99999 - that names the checker's C1 by its id (C1's affects naming a code no line carries),
        # or writes C1 on itself, in its "question" or its question_ids. The question is asked as written, naming no
        # line; the review reaches what D-X-52 lets it reach - every D line for a diagnosis review and no code line,
        # every code line for a code review and no D line - and nothing else moves: each round reads, in both modes,
        # as the same round without the question. 813e11707 held L1 (the mirror: D1 and D2), each an exact agreement,
        # with CPT Studio's sentence
        reader = hold_reader([f.pointed(f.code('45385'), 'D1', 'D2')], [f.diagnosis('K63.5'), f.diagnosis('K57.30')])
        agreed = [f.dx_review('D1', 'K63.5'), f.dx_review('D2', 'K57.30')]
        on_itself = {'id': 'C1', 'question': self.QUESTION}

        def statuses(combined):
            return [(row['line'], row['status'], row.get('studio_reason'))
                    for row in combined['codes'] + combined.get('diagnoses', [])]

        rounds = []
        for where, stray in (('naming D2 with another code', f.dx_review('D2', 'K57.31', 'disagree',
                                                                         correct_code='K57.31')),
                             ('naming D9, a line the round does not have', f.dx_review('D9', 'K63.5'))):
            def dx_round(review, questions=()):
                return hold_checker([r.review('L1')], agreed + [review], questions=questions)
            rounds += [(f'a diagnosis review {where}, {how}', 'diagnosis', dx_round(stray), dx_round(*asked))
                       for how, asked in (
                           ('its question_ids naming C1', ({**stray, 'question_ids': ['C1']},
                                                           [{**on_itself, 'affects': ['K57.31']}])),
                           ('C1 written in its "question"', ({**stray, 'question': on_itself},)),
                           ('C1 written in its question_ids', ({**stray, 'question_ids': [on_itself]},)))]
        stray = r.review('L9', '99999', 'disagree')

        def code_round(review, questions=()):
            return hold_checker([r.review('L1'), review], agreed, questions=questions)
        rounds += [(f'a code review naming L9 99999, {how}', 'code', code_round(stray), code_round(*asked))
                   for how, asked in (
                       ('its question_ids naming C1', ({**stray, 'question_ids': ['C1']},
                                                       [{**on_itself, 'affects': ['99999']}])),
                       ('C1 written in its "question"', ({**stray, 'question': on_itself},)),
                       ('C1 written in its question_ids', ({**stray, 'question_ids': [on_itself]},)))]
        reach = {'diagnosis': [('L1', 'ready', None), ('D1', 'needs_review', None), ('D2', 'needs_review', None)],
                 'code': [('L1', 'needs_review', None), ('D1', 'ready', None), ('D2', 'ready', None)]}
        for name, kind, control, checker in rounds:
            with self.subTest(review=name):
                on, off = both_modes(reader, checker)
                control_on, control_off = both_modes(reader, control)
                self.assertEqual([(item['text'], item['lines'], item['source']) for item in on['questions']],
                                 [(self.QUESTION, [], 'checker')])  # asked as written, naming no line
                self.assertEqual(statuses(on), reach[kind])
                self.assertEqual((statuses(on), statuses(off)), (statuses(control_on), statuses(control_off)))
        # the controls: a question nothing names still holds every ready line beside such a review - the checker's C1,
        # named by no review, and the reader's question naming no line beside a review that writes its own C1
        stray = f.dx_review('D2', 'K57.31', 'disagree', correct_code='K57.31')
        jar = {'id': 'Q1', 'question': 'Which jar held the polyp?', 'affects': []}
        for name, questions, checker in (
                ("the checker's C1 named by no review", (),
                 hold_checker([r.review('L1')], agreed + [stray], questions=[{**on_itself, 'affects': ['K57.31']}])),
                ("the reader's question naming no line, beside the review's own C1", [jar],
                 hold_checker([r.review('L1')], agreed + [{**stray, 'question': on_itself}]))):
            with self.subTest(control=name):
                on, _off = both_modes(hold_reader([f.pointed(f.code('45385'), 'D1', 'D2')],
                                                  [f.diagnosis('K63.5'), f.diagnosis('K57.30')], questions=questions),
                                      checker)
                self.assert_held(rows_by_line(on)['L1'])
        # and the reader's question naming no line that such a review also names by its id: L1 held. Moved, in the
        # open, by the final fix's refutation (the lead's D519: D-R32-1 (a) amended again - a question the reader writes
        # that names no line holds every ready line, whatever review names it); round 2's words read it as named by a
        # review, holding no line by itself, and this pin held L1 ready, as before round 1
        on, _off = both_modes(hold_reader([f.pointed(f.code('45385'), 'D1', 'D2')],
                                          [f.diagnosis('K63.5'), f.diagnosis('K57.30')], questions=[jar]),
                              hold_checker([r.review('L1')], agreed + [{**stray, 'question_ids': ['Q1']}]))
        self.assertEqual([item['lines'] for item in on['questions']], [[]])
        self.assertEqual(statuses(on), [('L1', 'needs_review', result.HELD_WHILE_AGREEING)] + reach['diagnosis'][1:])

    def test_the_reader_s_question_naming_no_line_holds_every_ready_line_whatever_review_names_it(self):
        # D-R32-1 (a) as amended by the final fix's refutation (the lead's D519; round 2's proposed words): a question
        # the reader writes that names no line holds every line it listed ready, whatever review names it - a review
        # placed nowhere naming it by its id (round 2's mixed shape), writing its text on itself with an id of its own
        # (one question: the texts are the same, case and spacing folded), or naming an id both answers carry (the
        # checker's q1 about D2, the reader's Q1 about no line); and the mirror, a code review placed nowhere naming
        # it, or writing it on itself, holds every ready D line. d6a87b0cb held none of them: each line ready beside an
        # exact agreement. The question is asked as written, naming no line; a line already sent to a person by the
        # review placed nowhere is as it was; with ICD-10 off each round reads as release 2's
        jar = {'id': 'Q1', 'question': 'Which jar held the polyp?', 'affects': []}
        reader = hold_reader([f.pointed(f.code('45385'), 'D1', 'D2')], [f.diagnosis('K63.5'), f.diagnosis('K57.30')],
                             questions=[jar])
        agreed = [f.dx_review('D1', 'K63.5'), f.dx_review('D2', 'K57.30')]
        stray_dx = f.dx_review('D2', 'K57.31', 'disagree', correct_code='K57.31')
        stray_code = r.review('L9', '99999', 'disagree')
        bleeding = {'id': 'q1', 'question': 'Was the diverticulum bleeding?', 'affects': ['D2']}
        own = {'id': 'C7', 'question': jar['question']}
        held, sent = ('needs_review', result.HELD_WHILE_AGREEING), ('needs_review', None)
        asked = [(jar['question'], [], 'reader')]
        cases = (
            ('a diagnosis review placed nowhere naming it by its id',
             hold_checker([r.review('L1')], agreed + [{**stray_dx, 'question_ids': ['Q1']}]),
             {'L1': held, 'D1': sent, 'D2': sent}, asked, 'ready'),
            ('a diagnosis review placed nowhere writing its text on itself with an id of its own',
             hold_checker([r.review('L1')], agreed + [{**stray_dx, 'question': own}]),
             {'L1': held, 'D1': sent, 'D2': sent}, asked, 'ready'),
            ('a diagnosis review placed nowhere naming an id both answers carry',
             hold_checker([r.review('L1')], agreed + [{**stray_dx, 'question_ids': ['q1']}], questions=[bleeding]),
             {'L1': held, 'D1': sent, 'D2': sent}, asked + [(bleeding['question'], ['D2'], 'checker')], 'ready'),
            ('a code review placed nowhere naming it by its id',
             hold_checker([r.review('L1'), {**stray_code, 'question_ids': ['Q1']}], agreed),
             {'L1': sent, 'D1': held, 'D2': held}, asked, 'needs_review'),
            ('a code review placed nowhere writing its text on itself with an id of its own',
             hold_checker([r.review('L1'), {**stray_code, 'question': own}], agreed),
             {'L1': sent, 'D1': held, 'D2': held}, asked, 'needs_review'))
        for name, checker, want, questions, off_status in cases:
            with self.subTest(review=name):
                on, off = both_modes(reader, checker)
                self.assertEqual([(item['text'], item['lines'], item['source']) for item in on['questions']],
                                 questions)  # asked as written, the reader's naming no line
                found = rows_by_line(on)
                self.assertEqual({line: (found[line]['status'], found[line].get('studio_reason')) for line in want},
                                 want)
                self.assertEqual([(row['status'], row.get('studio_reason')) for row in off['codes']],
                                 [(off_status, None)])

    def test_one_dispute_one_hold_releases_no_line_while_such_a_question_is_open(self):
        # the reader's question, and the checker's (the merged fix's refutation round 2, F-r2-1-1: with the reader's
        # alone, a release that read only the reader's questions naming no line passed)
        for whose, ident in (('questions', 'Q1'), ('checker_questions', 'C1')):
            with self.subTest(question=whose):
                question = {'id': ident, 'question': self.QUESTION, 'affects': []}
                found = rows_by_line(dispute(**{whose: [question]}))
                self.assertEqual((found['L1']['status'], found['L1'].get('studio_reason')), ('needs_review', None))
                self.assert_held(found['D1'])
                self.assertEqual(found['D2']['status'], 'needs_review')
                # the control: the same round with the question naming the disputed D2 releases L1, as D-R32-6 does
                found = rows_by_line(dispute(**{whose: [{**question, 'affects': ['D2']}]}))
                self.assertEqual((found['L1']['status'], found['D1']['status'], found['D2']['status']),
                                 ('ready', 'ready', 'needs_review'))

    def test_lines_not_ready_and_the_missed_lines_are_untouched(self):
        on, _off = both_modes(
            hold_reader([f.code('45385'), f.code('43239', 'needs_answer'), f.code('45380', 'not_supported')],
                        [f.diagnosis('K63.5', 'not_supported')],
                        questions=[{'id': 'Q1', 'question': self.QUESTION, 'affects': []}]),
            hold_checker([r.review('L1'), r.review('L2', '43239', status='needs_answer'),
                          r.review('L3', '45380', status='not_supported')],
                         [f.dx_review('D1', 'K63.5', status='not_supported')],
                         missed=[r.missed('45378')], missed_diagnoses=[f.diagnosis('K21.9')]))
        found = rows_by_line(on)
        self.assert_held(found['L1'])
        self.assertEqual([(line, found[line]['status'], found[line].get('studio_reason'))
                          for line in ('L2', 'L3', 'D1', 'M1', 'E1')],
                         [('L2', 'needs_answer', None), ('L3', 'not_supported', None), ('D1', 'not_supported', None),
                          ('M1', 'needs_review', None), ('E1', 'needs_review', None)])

    def test_the_control_a_round_whose_every_question_names_a_line_holds_only_those(self):
        on, _off = both_modes(
            hold_reader([f.code('45385'), f.code('43239')], [f.diagnosis('K63.5')],
                        questions=[{'id': 'Q1', 'question': self.QUESTION, 'affects': ['L2']}]),
            hold_checker([r.review('L1'), r.review('L2', '43239')]))
        found = rows_by_line(on)
        self.assertEqual([(line, found[line]['status']) for line in ('L1', 'L2', 'D1')],
                         [('L1', 'ready'), ('L2', 'needs_review'), ('D1', 'ready')])


class HoldSignalCensusTests(SimpleTestCase):
    """D-R32-1's census: each correct_* field in {absent, null, equal, equal after a lossless reading, other}, crossed
    with the verdict {agree, disagree, no clear verdict} and the status listed {ready, needs_answer, not_supported}, one
    field written at a time: the line moves exactly where (a) and (b) say, and nowhere with ICD-10 off."""

    LINE = {'code': '45385', 'units': 1, 'modifiers': ['XS']}
    FORMS = {'correct_code': {'equal': '45385', 'lossless': ' +45385', 'other': '45380'},
             'correct_units': {'equal': 1, 'lossless': '1', 'other': 2},
             'correct_modifiers': {'equal': ['XS'], 'lossless': ['xs ', ''], 'other': ['59']},
             'correct_status': {'equal': None, 'lossless': None, 'other': None}}  # the status's forms depend on the line

    @staticmethod
    def expected(listed, verdict, field, form, value):
        """D-R32-1 written out: release 2's rule, then (a) for a ready line and (b) for a not_supported one."""
        if verdict != 'agree':
            return 'needs_review'
        if listed == 'ready':
            return 'needs_review' if form == 'other' else 'ready'
        if listed == 'not_supported':
            return 'needs_review' if field == 'correct_status' and value in ('ready', 'needs_answer') else listed
        return listed

    def test_a_line_moves_exactly_where_the_rule_says(self):
        moved = 0
        for listed in ('ready', 'needs_answer', 'not_supported'):
            statuses = {'equal': listed, 'lossless': listed,
                        'other': {'ready': 'needs_answer', 'needs_answer': 'ready', 'not_supported': 'ready'}[listed]}
            for verdict in ('agree', 'disagree', 'Agree'):
                for field, forms in self.FORMS.items():
                    for form in ('absent', 'null', 'equal', 'lossless', 'other'):
                        value = statuses.get(form) if field == 'correct_status' else forms.get(form)
                        review = {key: item for key, item in r.review('L1', verdict=verdict).items()
                                  if key not in self.FORMS}
                        if form != 'absent':
                            review[field] = value
                        code = {**f.code('45385', listed, modifiers=self.LINE['modifiers'])}
                        on, off = both_modes(hold_reader([code]), hold_checker([review]))
                        want = self.expected(listed, verdict, field, form, value)
                        with self.subTest(listed=listed, verdict=verdict, field=field, form=form):
                            self.assertEqual(on['codes'][0]['status'], want)
                            self.assertEqual(off['codes'][0]['status'],
                                             listed if verdict == 'agree' else 'needs_review')
                            moved += on['codes'][0]['status'] != off['codes'][0]['status']
        self.assertEqual(moved, 4 + 1)  # (a): the 'other' form of each of the four fields on a ready line, with agree;
        #                                (b): correct_status ready on a not_supported line, with agree


class HeldCheckOnThePageTests(SimpleTestCase):
    """D-R32-1 (e): the page never shows "agrees" beside "Needs your review" for a line CPT Studio holds - it shows CPT
    Studio's sentence, then the review's own reason (customer.check_json); a line whose check agrees exactly, a
    disagreement and a line with no review read as before."""

    def test_the_held_line_shows_cpt_studio_s_sentence_in_place_of_agrees(self):
        on, _off = both_modes(hold_reader([f.code('45385')]),
                              hold_checker([{**r.review('L1', reason='Agreed.'), 'correct_units': 2}]))
        self.assertEqual(customer.check_json(on['codes'][0]),
                         {'agrees': None, 'reason': f'{result.HELD_WHILE_AGREEING} Agreed.'})
        on, _off = both_modes(hold_reader([f.code('45385')]),
                              hold_checker([r.review('L1')], [f.dx_review('D1', 'K63.5', correct_code='K63.50',
                                                                          reason='Agreed.')]))
        self.assertEqual(customer.check_json(rows_by_line(on)['D1']),
                         {'agrees': None, 'reason': f'{result.HELD_WHILE_AGREEING} Agreed.'})
        # the diagnosis's own reason on the page - and so in both PDFs and record.json - stays the reader's: the
        # sentence is shown once, by its second check (result.reason_shown_first; refutation round 1, L-r1-2-10)
        page = customer.diagnosis_json(rows_by_line(on)['D1'], {}, None, False, 'A', None, 'title')
        self.assertEqual(page['reason'], 'The provider states it.')
        # CPT Studio's reasons shown before a diagnosis's own: the list's, never SECTIONS_UNREAD (stored, not shown:
        # D-X-83, D-X-134) nor HELD_WHILE_AGREEING (its second check shows it) - L-r1-2-6
        corrected = result.LIST_CORRECTED.format(listed='K63.5')
        for reason, shown in ((result.SECTIONS_UNREAD, None), (result.HELD_WHILE_AGREEING, None), (corrected, corrected)):
            self.assertEqual(result.reason_shown_first({'line': 'D1', 'reason': 'Stated.', 'studio_reason': reason}),
                             shown)
        # controls, as release 3 shows them
        on, _off = both_modes(hold_reader([f.code('45385'), f.code('45380')]),
                              hold_checker([r.review('L1', reason='Agreed.'),
                                            r.review('L2', '45380', 'disagree', reason='No biopsy.')]))
        self.assertEqual([customer.check_json(row) for row in on['codes']],
                         [{'agrees': True, 'reason': 'Agreed.'}, {'agrees': False, 'reason': 'No biopsy.'}])


# --- release 3.2, fix 6 (D-R32-6; FIX-PLAN.json fix 6): one dispute, one hold -------------------------------------------

def dispute(line_review=None, *, reader_pointers=('D1', 'D2'), check_pointers=('D1',), dx_reviews=None,
            diagnoses=None, missed_diagnoses=(), questions=(), checker_questions=(), extra_reviews=(),
            listed='ready', icd10=True, sections_read=True, code='45385', line_fields=None):
    """A round coded with ICD-10 on: L1 ``code`` (``listed``) pointing at ``reader_pointers``; D1 K63.5 and D2 K57.30 the
    reader's diagnoses; L1's review (``line_review``: by default it disagrees, every correct_* field equal to the line,
    its pointers ``check_pointers``) and ``extra_reviews``; D1's review agrees and D2's disagrees (``dx_reviews``);
    ``missed_diagnoses``, the reader's ``questions`` and the checker's ``checker_questions``; ``line_fields`` written
    on L1 too. combine of the two answers as studio.jobs
    reads them, with ``icd10`` and ``sections_read``."""
    line = f.code(code, listed, units=0 if listed == 'not_supported' else 1)
    if reader_pointers is not None:
        line = f.pointed(line, *reader_pointers)
    line = {**line, **(line_fields or {})}
    review = line_review if line_review is not None else r.review('L1', verdict='disagree', status=listed,
                                                                 reason='Diverticulosis is not stated.')
    if check_pointers is not None and 'correct_diagnosis_pointers' not in review:
        review = {**review, 'correct_diagnosis_pointers': list(check_pointers)}
    if listed == 'not_supported' and line_review is None:
        review = {**review, 'correct_units': 0}
    reader = f.reader_result([line], diagnoses=list(diagnoses if diagnoses is not None
                                                     else [f.diagnosis('K63.5'), f.diagnosis('K57.30')]),
                             questions=list(questions))
    checker = f.checker_result([review, *extra_reviews], diagnosis_reviews=list(
        dx_reviews if dx_reviews is not None else [f.dx_review('D1', 'K63.5'),
                                                   f.dx_review('D2', 'K57.30', 'disagree', reason='Not stated.')]),
                               missed_diagnoses=list(missed_diagnoses), questions=list(checker_questions))
    parsed = (result.read_reader(r.dx_reader_message(reader)), result.read_checker(r.dx_checker_message(checker)))
    if not icd10:
        return result.combine(*parsed)
    return result.combine(*parsed, diagnoses=True, sections_read=sections_read, reader_read=True)


class OneDisputeOneHoldTests(SimpleTestCase):
    """D-R32-6: in a round coded with ICD-10 on whose diagnosis sections read exactly, with no unplaced diagnosis review,
    a ready code line held only by a disagreement that changes no correct field and whose pointers differ only by
    diagnoses the same check disputes is ready again - one dispute, one hold; the disputed diagnosis stays with a
    person, and the line's second check keeps the disagreement and its pointers as written. Each case first fails on
    release 3 (main 2b480faea), where such a line was held. The mutant it exists to catch (BUILD.md): the release
    removed."""

    def test_a_line_whose_only_dispute_is_a_diagnosis_the_check_disputes_is_ready(self):
        found = rows_by_line(dispute())
        self.assertEqual(found['L1']['status'], 'ready')  # release 3: needs_review
        self.assertEqual((found['D1']['status'], found['D2']['status']), ('ready', 'needs_review'))
        check = found['L1']['second_check']
        self.assertEqual((check['agrees'], check['verdict'], check['reason'], check['diagnosis_pointers']),
                         (False, 'disagree', 'Diverticulosis is not stated.', ['D1']))
        self.assertEqual(found['L1']['diagnosis_pointers'], ['D1', 'D2'])  # the reader's pointers as written
        self.assertNotIn('studio_reason', found['L1'])
        # release 2's reading of the same answers holds it, and nothing of D-R32-6 runs with ICD-10 off
        self.assertEqual(dispute(icd10=False)['codes'][0]['status'], 'needs_review')
        # a carried disagreement beside an exact agreement of the same line is released too: each review of it is the
        # one or the other (refutation round 1, L-r1-2-0's other direction)
        self.assertEqual(rows_by_line(dispute(extra_reviews=[r.review('L1')]))['L1']['status'], 'ready')
        # and a line whose own question_ids name nothing - written empty, a null or a blank item - is released too: a
        # reference the line writes is what holds it (refutation round 2, L-r2-0-0's controls)
        for ids in ([], [None], ['']):
            with self.subTest(question_ids=ids):
                self.assertEqual(rows_by_line(dispute(line_fields={'question_ids': ids}))['L1']['status'], 'ready')

    def test_the_header_and_its_child_with_the_line_review_disagreeing_is_ready(self):
        # test_the_k21_0_header_and_its_child_added_by_the_check's round, the line's review set to disagree
        combined = dispute({**r.review('L1', '43239', 'disagree'), 'correct_diagnosis_pointers': ['E1']},
                           reader_pointers=('D1',), diagnoses=[f.diagnosis('K21.0')],
                           dx_reviews=[f.dx_review('D1', 'K21.0', 'disagree', correct_code='K21.00')],
                           missed_diagnoses=[f.diagnosis('K21.00')], code='43239')
        self.assertEqual((combined['codes'][0]['code'], combined['codes'][0]['status']), ('43239', 'ready'))
        self.assertEqual([(row['line'], row['status']) for row in combined['diagnoses']],
                         [('D1', 'needs_review'), ('E1', 'needs_review')])

    def test_a_reader_primary_the_check_disputes_moves_with_its_diagnosis(self):
        dx_reviews = [f.dx_review('D1', 'K63.5', 'disagree'), f.dx_review('D2', 'K57.30')]
        for check_pointers, missed in ((('D2',), ()), (('E1', 'D2'), [f.diagnosis('K63.9')])):
            with self.subTest(check_pointers=check_pointers):
                combined = dispute(check_pointers=check_pointers, dx_reviews=dx_reviews, missed_diagnoses=missed)
                self.assertEqual(combined['codes'][0]['status'], 'ready')

    def test_a_disputed_line_one_list_leaves_out_is_carried_wherever_it_stands(self):
        # the controls of D-R32-6 as amended (refutation round 1, L-r1-0-1): a disputed line only one list names - left
        # out by the check, or added by it - is carried wherever it stands, the rest equal in order
        three = [f.diagnosis('K63.5'), f.diagnosis('K57.30'), f.diagnosis('Z12.11')]
        dx_reviews = [f.dx_review('D1', 'K63.5'), f.dx_review('D2', 'K57.30', 'disagree'), f.dx_review('D3', 'Z12.11')]
        for reader_pointers, check_pointers in ((('D1', 'D2', 'D3'), ('D1', 'D3')), (('D1', 'D3'), ('D1', 'D2', 'D3'))):
            with self.subTest(reader=reader_pointers, check=check_pointers):
                found = rows_by_line(dispute(reader_pointers=reader_pointers, check_pointers=check_pointers,
                                             diagnoses=three, dx_reviews=dx_reviews))
                self.assertEqual((found['L1']['status'], found['D2']['status']), ('ready', 'needs_review'))

    def test_a_diagnosis_disputed_by_an_agreeing_review_that_states_another_code_carries_the_line(self):
        # "disputed" is D-R32-1's exact agreement, not the verdict alone: D2's one review says agree but writes another
        # correct_code, so D-R32-1 holds D2 - the dispute's one hold - and L1, whose only dispute is D2, is ready
        # (refutation round 1, L-r1-2-11: the mutant reading "disputed" from the verdict alone holds L1)
        found = rows_by_line(dispute(dx_reviews=[f.dx_review('D1', 'K63.5'),
                                                 f.dx_review('D2', 'K57.30', correct_code='K57.31')]))
        self.assertEqual((found['L1']['status'], found['D1']['status'], found['D2']['status']),
                         ('ready', 'ready', 'needs_review'))  # release 3, and "disputed" read from the verdict: L1 held
        self.assertEqual(found['D2']['studio_reason'], result.HELD_WHILE_AGREEING)


class OneDisputeOneHoldMirrorTests(SimpleTestCase):
    """D-R32-6's mirrors - every hold it must leave alone: a pointer change the disputes do not carry, any other field
    changed, a disagreement that changes nothing, a pointer naming no diagnosis (an E label the reader wrote among
    them), an unclear verdict, another review's dispute or its agreement stating another field, an unplaced diagnosis
    review, unread sections, an undisputed diagnosis with no review, no pointers written (absent, null, or the reader's
    written empty), a question naming the line or a reference the line or a review of it writes (D-R32-1), an unmatched
    review, an unplaced code review, a line the reader did not list ready, and ICD-10 off. Each case's round is one the
    rule it pins alone decides. The mutants it exists to catch (BUILD.md; refutation round 1, L-r1-2-0 to L-r1-2-3;
    round 2, L-r2-2-1, L-r2-2-2 and L-r2-0-1): any pointer-only disagreement released, the primary clause dropped, an
    agreeing review counted as exact on its verdict alone, the unplaced code review's guard dropped, the check's
    unwritten pointers read as none, the dangling-pointer hold removed, an empty reader list carried, a repeated
    pointer collapsed, an E label the reader wrote read as the check's added line."""

    def test_every_hold_it_does_not_carry_stays(self):
        agreed = [f.dx_review('D1', 'K63.5'), f.dx_review('D2', 'K57.30')]
        base = r.review('L1', verdict='disagree', reason='Diverticulosis is not stated.')
        three = [f.diagnosis('K63.5'), f.diagnosis('K57.30'), f.diagnosis('Z12.11')]
        cases = {
            'a primary swapped between two agreed diagnoses': dict(check_pointers=('D2', 'D1'), dx_reviews=agreed),
            'a pointer dropped from an agreed diagnosis': dict(check_pointers=('D1',), dx_reviews=agreed),
            "the checker's primary on a disputed line": dict(check_pointers=('D2', 'D1')),
            "the checker's primary on an added line": dict(check_pointers=('E1', 'D1'),
                                                          missed_diagnoses=[f.diagnosis('K63.9')]),
            'another correct_code': dict(line_review={**base, 'correct_code': '45380'}),
            'other units': dict(line_review={**base, 'correct_units': 2}),
            'another modifier': dict(line_review={**base, 'correct_modifiers': ['59']}),
            'another correct_status': dict(line_review={**base, 'correct_status': 'needs_answer'}),
            'a correct field not written': dict(line_review={key: value for key, value in base.items()
                                                             if key != 'correct_units'}),
            'a disagreement identical to the line': dict(check_pointers=('D1', 'D2')),
            # a pointer one list repeats is a difference no dispute carries: "equal, in order" reads each list as
            # written, so a repeat collapsed would release the line (refutation round 2, L-r2-2-2)
            'a pointer the reader repeats, nothing disputed': dict(reader_pointers=('D1', 'D1'), dx_reviews=agreed),
            'a pointer the check repeats, nothing disputed': dict(
                reader_pointers=('D1',), check_pointers=('D1', 'D1'), dx_reviews=agreed),
            # a pointer naming no diagnosis in both lists, the rest of the round within the rule: only that hold decides
            'a pointer naming no diagnosis': dict(reader_pointers=('D1', 'D9', 'D2'), check_pointers=('D1', 'D9')),
            # the reader's pointers name only its own D lines: it is given D labels alone and answers before the check
            # lists any E line, so an E label it writes named no diagnosis - as "D9" names none - and is never read as
            # the check's added diagnosis, which every E line disputes (D-R32-6 as amended by refutation round 2,
            # L-r2-0-1: the line was released ready with a pointer neither read chose)
            "an E label the reader wrote, the check's E1 beside it": dict(
                reader_pointers=('D1', 'E1'), diagnoses=[f.diagnosis('K63.5')], dx_reviews=[f.dx_review('D1', 'K63.5')],
                missed_diagnoses=[f.diagnosis('Z86.010')]),
            'an E label the reader wrote, in another letter case': dict(
                reader_pointers=('D1', 'e1'), diagnoses=[f.diagnosis('K63.5')], dx_reviews=[f.dx_review('D1', 'K63.5')],
                missed_diagnoses=[f.diagnosis('Z86.010')]),
            'an E label the reader wrote as its primary': dict(
                reader_pointers=('E1', 'D1'), diagnoses=[f.diagnosis('K63.5')], dx_reviews=[f.dx_review('D1', 'K63.5')],
                missed_diagnoses=[f.diagnosis('Z86.010')]),
            'an unclear verdict': dict(line_review={**base, 'verdict': 'Disagree'}),
            'a second review disagreeing on modifiers': dict(extra_reviews=[{
                **r.review('L1', verdict='disagree'), 'correct_modifiers': ['59'], 'correct_diagnosis_pointers': ['D1']}]),
            'a second review agreeing with other units': dict(extra_reviews=[{**r.review('L1'), 'correct_units': 2}]),
            'an unplaced diagnosis review': dict(dx_reviews=[f.dx_review('D1', 'K63.5'), f.dx_review(
                'D2', 'K57.30', 'disagree'), f.dx_review('D9', 'K21.9')]),
            'the sections unread': dict(sections_read=False),
            'a diagnosis held only for lacking a review': dict(dx_reviews=[f.dx_review('D1', 'K63.5')]),
            # the check's pointers unwritten, the reader's only pointer disputed: only that hold decides
            'no pointers written by the check': dict(check_pointers=None, reader_pointers=('D2',)),
            'null pointers written by the check': dict(
                line_review={**base, 'correct_diagnosis_pointers': None}, reader_pointers=('D2',)),
            'no pointers written by the reader': dict(reader_pointers=None),
            # the reader's list written empty, the check's naming only a line it disputes or one it adds: the lists
            # differ by disputes alone, but the reader names no primary to carry (refutation round 2, L-r2-2-1)
            'an empty pointer list written by the reader': dict(reader_pointers=(), check_pointers=('D2',)),
            'an empty pointer list written by the reader, the check adding a line': dict(
                reader_pointers=(), check_pointers=('E1',), missed_diagnoses=[f.diagnosis('K63.9')]),
            'a question naming the line': dict(questions=[{'id': 'Q1', 'question': 'Was it whole?', 'affects': ['L1']}]),
            'an unmatched review reaching the line': dict(extra_reviews=[{**r.review('L2', '45385')}]),
            'an unplaced code review': dict(extra_reviews=[r.review('L7', '99999')]),
            # a diagnosis a review disputes carries a hold only while a person must decide it (D-R32-6 as amended by
            # refutation round 1, L-r1-0-0): not one the combination leaves not_supported or needs_answer, nor one whose
            # code no decision can hold (studio.state counts it not_supported)
            'a disputed diagnosis the reader ruled not_supported': dict(
                diagnoses=[f.diagnosis('K63.5'), f.diagnosis('K57.30', 'not_supported')],
                dx_reviews=[f.dx_review('D1', 'K63.5'),
                            f.dx_review('D2', 'K57.30', status='not_supported', correct_code='K57.31')]),
            'a disputed diagnosis the reader ruled not_supported, its primary': dict(
                reader_pointers=('D2', 'D1'), diagnoses=[f.diagnosis('K63.5'), f.diagnosis('K57.30', 'not_supported')],
                dx_reviews=[f.dx_review('D1', 'K63.5'),
                            f.dx_review('D2', 'K57.30', status='not_supported', correct_code='K57.31')]),
            'a disputed diagnosis awaiting an answer': dict(
                diagnoses=[f.diagnosis('K63.5'), f.diagnosis('K57.30', 'needs_answer', question_ids=['Q1'])],
                dx_reviews=[f.dx_review('D1', 'K63.5'), f.dx_review('D2', 'K57.30', status='ready')],
                questions=[{'id': 'Q1', 'question': 'Is it confirmed?', 'affects': ['D2']}]),
            'a disputed diagnosis no decision can hold': dict(
                diagnoses=[f.diagnosis('K63.5'), f.diagnosis('ABCDEFGHIJ')],
                dx_reviews=[f.dx_review('D1', 'K63.5'), f.dx_review('D2', 'ABCDEFGHIJ', 'disagree')]),
            'an added diagnosis no decision can hold': dict(
                reader_pointers=('D1',), check_pointers=('D1', 'E1'), missed_diagnoses=[f.diagnosis('ABCDEFGHIJ')]),
            # a disputed line both lists name explains no difference in their order - its own dispute carries its
            # code, not the line's primary or sequence - and an empty pointer list of the check's says no listed
            # diagnosis supports the code (D-R32-6 as amended by refutation round 1, L-r1-0-1 and L-r1-0-3)
            'a primary swapped, the first diagnosis disputed for its code': dict(
                check_pointers=('D2', 'D1'),
                dx_reviews=[f.dx_review('D1', 'K63.5', 'disagree', correct_code='K63.4'), f.dx_review('D2', 'K57.30')]),
            'a primary swapped, the first diagnosis held for its status': dict(
                check_pointers=('D2', 'D1'),
                dx_reviews=[f.dx_review('D1', 'K63.5', status='needs_answer'), f.dx_review('D2', 'K57.30')]),
            'a disputed primary moved last': dict(
                reader_pointers=('D3', 'D1', 'D2'), check_pointers=('D1', 'D2', 'D3'), diagnoses=three,
                dx_reviews=[f.dx_review('D1', 'K63.5'), f.dx_review('D2', 'K57.30'),
                            f.dx_review('D3', 'Z12.11', 'disagree', correct_code='Z12.12')]),
            'a disputed secondary moved': dict(
                reader_pointers=('D1', 'D2', 'D3'), check_pointers=('D1', 'D3', 'D2'), diagnoses=three,
                dx_reviews=[f.dx_review('D1', 'K63.5'), f.dx_review('D2', 'K57.30', 'disagree'),
                            f.dx_review('D3', 'Z12.11')]),
            'an empty pointer list written by the check': dict(
                check_pointers=(), reader_pointers=('D1',), diagnoses=[f.diagnosis('K63.5')],
                dx_reviews=[f.dx_review('D1', 'K63.5', 'disagree')]),
            'an empty pointer list, both reader pointers disputed': dict(
                check_pointers=(), dx_reviews=[f.dx_review('D1', 'K63.5', 'disagree'),
                                               f.dx_review('D2', 'K57.30', 'disagree')]),
            # a line any review of which writes a question, or a reference to one, on itself is never released (D-R32-1
            # (a) and D-R32-6 as amended by refutation round 1, L-r1-0-2 and L-r1-0-4)
            "the carried review's own question": dict(line_review={**base, 'question': 'Was it whole?'}),
            "the carried review's question object without an id": dict(
                line_review={**base, 'question_ids': [{'question': 'Was it whole?'}]}),
            "the carried review's id naming no question": dict(line_review={**base, 'question_ids': ['C1']}),
            "the carried review's item naming nothing": dict(
                line_review={**base, 'question_ids': [{'text': 'Was it whole?'}]}),
            "an exact agreement's own question beside it": dict(
                extra_reviews=[{**r.review('L1'), 'question': 'Was it whole?'}]),
            # nor a line that itself writes a reference to a question, one naming no question among them (D-R32-1 (a)
            # and D-R32-6 as amended by refutation round 2, L-r2-0-0)
            "the line's own id naming no question": dict(line_fields={'question_ids': ['Q1']}),
            "the line's own item naming nothing": dict(line_fields={'question_ids': [{'text': 'Was it whole?'}]}),
            # and so in a round whose one question names the disputed D2 - a question that alone releases L1
            # (UnnamedQuestionHoldTests' control) - the line's own reference still keeps it (the merged fix's refutation
            # round 2, F-r2-1-0: with every other case of the line's own reference asking nothing, a release that read
            # those references only in a round that asks nothing passed)
            "the line's own id naming no question, the round asking about D2": dict(
                line_fields={'question_ids': ['Q1']},
                questions=[{'id': 'Q-1', 'question': 'Was it whole?', 'affects': ['D2']}]),
            "the line's own item naming nothing, the round asking about D2": dict(
                line_fields={'question_ids': [{'text': 'Was it whole?'}]},
                questions=[{'id': 'Q-1', 'question': 'Was it whole?', 'affects': ['D2']}]),
            'a line the reader listed needs_answer': dict(listed='needs_answer'),
            'a line the reader listed not_supported': dict(listed='not_supported'),
            'ICD-10 off': dict(icd10=False)}
        for name, kwargs in cases.items():
            with self.subTest(case=name):
                self.assertEqual(dispute(**kwargs)['codes'][0]['status'], 'needs_review')
        # the control - the same round within the rule, ready - is OneDisputeOneHoldTests' first test
