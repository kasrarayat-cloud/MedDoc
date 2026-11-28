"""Release 3, R3-7 (lane C; D430): reading diagnoses and pointers (studio.fable.result with ``diagnoses=True``).

The parser probes as they read (F4, D-F-41): K63.5 in "codes" still makes the answer Unreadable, Z1211 in "codes" is a
ready code line, a D-labelled review in "reviews" is unplaced and sends every code line to review - and a DX quote no
longer lands on a code line. Then every rule of R3-7: the diagnosis shape and the dotless reading wherever a diagnosis
code is named; a diagnosis never makes an answer Unreadable; the D and E rows; the agree rule; an unplaced diagnosis
review reaching every D and E line and never a code line, a code review never a D or E line (D-X-52); pointers kept
exactly as written (D-F-32); questions naming D and E lines; the diagnosis sections' citations - and D-X-83, the
reader failing closed: one planted case per normalization, each leaving the round's diagnosis sections unread
(SectionsFailClosedTests). Each class names the mutant it exists to catch (PROOFS.md). Synthetic answers only; the
codes are test values, never coding advice."""
import json

from django.test import SimpleTestCase

from studio.fable import result
from tests.support import coding as f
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
        self.assertEqual([item['text'] for item in filed['D1']], [f.DX_QUOTE])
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
        self.assertEqual(found['D1']['status'], 'ready')  # the review's dotless code placed it on D1, and it agreed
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
        self.assertEqual(self.status_of([agree], listed='not_supported'), 'not_supported')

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
                self.assertEqual(self.filed([f.text_block('\nDX D1 K63.5\n'), self.cited('first'),
                                             f.text_block(f'\n{line}\n'), self.cited('after')]),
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
                                             f.text_block(f'\n{line}\n'), self.cited('after')]),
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
                                             f.text_block(f'\n{line}\n'), self.cited('after')]),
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
                     'DX: D1 K63.5'):
            with self.subTest(line=line):
                found = self.filed([f.text_block('\nLINE L1 45385\n'), self.cited('code quote'),
                                    f.text_block(f'\n{line}\n'), self.cited('diagnosis quote')])
                self.assertEqual(found['L1'], ['code quote'])
                self.assertNotIn('diagnosis quote', found['L1'])
                # the exact marker files its quote under D1; any other form files nothing under a D line (D-X-83)
                self.assertEqual(found.get('D1'), ['diagnosis quote'] if line == 'DX D1 K63.5' else None)

    def test_a_diagnosis_quote_never_falls_to_the_diagnosis_section_before_it(self):
        # refutation round 1, C-r1-dataloss-0, end to end on the reading: the diverticula quote after "**DX** D2 K57.30"
        # was filed under D1 (K63.5); it goes to the document, never to another line - and so does D1's own quote now,
        # the round's diagnosis sections being unread (D-X-83); refutation round 2, C-r2-clinical-0: the same lines
        # with a bullet, a dash or a letter in front
        for line in ('**DX** D2 K57.30', '• DX D2 K57.30', '– DX D2 K57.30', 'a) DX D2 K57.30'):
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
    needs_review with SECTIONS_UNREAD. The mutants that restore partial filing, and one per normalization, are in
    PROOFS.md (round 2)."""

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
                                              'Missed nothing on the second read.')}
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
                    'code reviews out of order': ('REVIEW L2 45380', 'REVIEW L1 45385', 'DXREVIEW D1 K63.5', 'END'),
                    'a code review repeated': ('REVIEW L1 45385', 'REVIEW L1 45385', 'DXREVIEW D1 K63.5', 'END')}
        for name, lines in checkers.items():
            with self.subTest(checker=name):
                self.assert_unread(self.reader_message(), self.checker_message(lines))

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
                 'Diagnosis - D3A.020 benign carcinoid', 'Diagnosis E11.9 type 2 diabetes', 'Diagnosis 2: K57.30',
                 'Diagnoses: polyp and diverticula', 'End-stage renal disease is not documented.',
                 'Endoscopy reached the cecum.', 'Reviewed with the attending.', 'Lines of the report are numbered.',
                 'Line-by-line reading of the note.', 'DXA scan is not part of this visit.', 'Missing pathology.',
                 'Next, DX D2 Z12.11 is listed.', 'Step 2: the polyp.', 'Ending the analysis here.', 'Endnote.',
                 'I read the whole note.', 'D1 vitamin is not relevant here.')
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
        self.assertEqual([(row['line'], row['status'], row['studio_reason']) for row in unread['diagnoses']],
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
        plain = result.listing(reader)
        self.assertNotIn('diagnoses', plain)
        self.assertEqual([sorted(line) for line in plain['lines']],
                         [sorted(('line', 'code', 'units', 'modifiers', 'status', 'question_ids')),
                          sorted(('line', 'code', 'units', 'modifiers', 'status', 'question_ids', 'question'))])

    def test_the_reader_diagnoses_before_the_checker_is_asked(self):
        reader = f.reader_result([f.code('45385')], diagnoses=['broken', f.diagnosis('K635'), f.diagnosis('k63.5')])
        self.assertEqual([(row['line'], row['code']) for row in result.reader_diagnoses(reader)],
                         [('D2', 'K63.5'), ('D3', 'k63.5')])
        self.assertTrue(all('asked' not in row and 'refs' not in row for row in result.reader_diagnoses(reader)))
