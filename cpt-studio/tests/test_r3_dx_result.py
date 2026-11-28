"""Release 3, R3-7 (lane C; D430): reading diagnoses and pointers (studio.fable.result with ``diagnoses=True``).

The parser probes as they read (F4, D-F-41): K63.5 in "codes" still makes the answer Unreadable, Z1211 in "codes" is a
ready code line, a D-labelled review in "reviews" is unplaced and sends every code line to review - and a DX quote no
longer lands on a code line. Then every rule of R3-7: the diagnosis shape and the dotless reading wherever a diagnosis
code is named; a diagnosis never makes an answer Unreadable; the D and E rows; the agree rule; an unplaced diagnosis
review reaching every D and E line and never a code line, a code review never a D or E line (D-X-52); pointers kept
exactly as written (D-F-32); questions naming D and E lines; the diagnosis sections' citations. Each class names the
mutant it exists to catch (PROOFS.md). Synthetic answers only; the codes are test values, never coding advice."""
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
    """C-2 and C-3: the DX markers start and end sections; prose naming no label ends nothing; a quote is filed under a
    D or E line only when its marker's code is that line's."""

    def filed(self, sections, diagnoses=(f.diagnosis('K63.5'), f.diagnosis('Z12.11'))):
        reader = f.reader_result([f.code('45385')], diagnoses=list(diagnoses))
        message = r.dx_reader_message(reader, sections=sections)
        return {key: [item['text'] for item in value]
                for key, value in result.citations(message, f.message([]), diagnoses=True).items()}

    def cited(self, quote):
        return f.text_block('A sentence.', [f.page_cite(quote, 1)])

    def test_diagnosis_prose_ends_nothing_and_a_label_line_ends_the_section(self):
        self.assertEqual(self.filed([f.text_block('\nDX D1 K63.5\n'), self.cited('first'),
                                     f.text_block('\nDiagnosis: polyp\n'), self.cited('second'),
                                     f.text_block('\nDX: polyp, see the impression\n'), self.cited('third'),
                                     f.text_block('\nEND\n')]),
                         {'D1': ['first', 'second', 'third']})
        for line in ('dx d2 z12.11', 'DX D2 Z12.11 (screening)', 'Diagnosis D2: Z12.11', '**DX D2 Z12.11**',
                     '1. DX D2 Z12.11', 'REVIEW D2 Z12.11', 'DXREVIEW', 'dx l1 45385', 'LINE E1',
                     # refutation round 1, C-r1-dataloss-0: emphasis on the marker word alone, around its mark
                     '**DX** D2 Z12.11', '*DX* D2 Z12.11', '`DX` D2 Z12.11', '__DX__ D2 Z12.11', '**Dx**: D2 Z12.11',
                     '*dxmissed* E1 K57.30', '**Diagnosis** D2: Z12.11'):
            with self.subTest(line=line):
                self.assertEqual(self.filed([f.text_block('\nDX D1 K63.5\n'), self.cited('first'),
                                             f.text_block(f'\n{line}\n'), self.cited('after')]),
                                 {'D1': ['first'], '_document': ['after']})

    def test_a_line_naming_a_code_and_no_label_ends_nothing(self):
        # refutation round 1, C-r1-falsegreen-1: a label's number never goes on as a dotted code, so a line naming a
        # diagnosis code after a marker word ends no section - whatever the code's letter, in a code section or a
        # diagnosis one: the quote after it stays where release 2 files it (R3-7 ends a section at a label only)
        for line in ('DX: D12.5, benign neoplasm of the sigmoid colon', 'Diagnosis: D12.5 (tubular adenoma)',
                     'Dx - E11.9 type 2 diabetes', 'DX: M17.11, osteoarthritis of the knee', 'dx l40.0 psoriasis',
                     'Review: D12.5 supports medical necessity', 'DX: K63.5, the sigmoid polyp',
                     '**DX**: polyp of the sigmoid'):
            with self.subTest(line=line):
                self.assertEqual(self.filed([f.text_block('\nLINE L1 45385\n'), self.cited('code quote'),
                                             f.text_block(f'\n{line}\n'), self.cited('after')]),
                                 {'L1': ['code quote', 'after']})
                self.assertEqual(self.filed([f.text_block('\nDX D1 K63.5\n'), self.cited('first'),
                                             f.text_block(f'\n{line}\n'), self.cited('after')]),
                                 {'D1': ['first', 'after']})

    def test_a_dx_quote_after_a_code_section_never_falls_to_the_code_line(self):
        for line in ('dx d1 k63.5', 'DX D1 K63.5', 'Dx D1 K63.5',
                     # refutation round 1, C-r1-dataloss-0: the polyp quote stayed on L1, the CPT line 45385
                     '**DX** D1 K63.5', '`DX` D1 K63.5', '__Dx__: D1 K63.5'):
            with self.subTest(line=line):
                found = self.filed([f.text_block('\nLINE L1 45385\n'), self.cited('code quote'),
                                    f.text_block(f'\n{line}\n'), self.cited('diagnosis quote')])
                self.assertEqual(found['L1'], ['code quote'])
                self.assertNotIn('diagnosis quote', found['L1'])

    def test_a_diagnosis_quote_never_falls_to_the_diagnosis_section_before_it(self):
        # refutation round 1, C-r1-dataloss-0, end to end on the reading: the diverticula quote after "**DX** D2 K57.30"
        # was filed under D1 (K63.5); it now goes to the document, never to another line
        found = self.filed([f.text_block('\nLINE L1 45385\n'), self.cited('removed by cold snare'),
                            f.text_block('\nDX D1 K63.5\n'), self.cited('6 mm sessile polyp'),
                            f.text_block('\n**DX** D2 K57.30\n'), self.cited('scattered sigmoid diverticula'),
                            f.text_block('\nEND\n')], diagnoses=(f.diagnosis('K63.5'), f.diagnosis('K57.30')))
        self.assertEqual(found, {'L1': ['removed by cold snare'], 'D1': ['6 mm sessile polyp'],
                                 '_document': ['scattered sigmoid diverticula']})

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
