"""D800 (3), the lead's, on the LOWs of lane B's combined refutation (refute-r3/RESULT.json).

- ACTS-R3-2: the Word file's own gate (dictation.render.note_docx.problems) scanned each part's RAW bytes for
  `w:instr="..."`, `instrText` and `fldChar`, and the note's own words are in those bytes - so a typed value holding one
  of them made every Sign fail 503 (release 4.2's, unchanged). The gate now reads each part's XML STRUCTURE: a field is
  an element (a complex field's w:fldChar or w:instrText, any namespace) or a w:fldSimple's w:instr attribute - never
  character data - so his typed words can never trip it (a typed "instrText" signs), and a real field but PAGE and
  NUMPAGES is still refused.
- AUTO-ORDER-1: read 2's order (dictation.note.pick.ordered) rotated by half the list kept the two halves' relative
  order, so the most similar types, adjacent in read 1, stayed adjacent in the same order in read 2. The lead's rule:
  a permutation where EVERY candidate moves and NO two candidates adjacent in read 1 stay adjacent in the same order.
  The permutation: read 1's list REVERSED; in an odd list the middle candidate, which reversal would leave in its
  place, moves two places on (after the next two). Every list of 2 to 60 meets both but a list of three, which no order
  of three can (the test enumerates all six): there read 2 lists [C, A, B] - every candidate moves, and A stays before B.
  An even list keeps no pair's relative order; an odd list of five or more keeps two pairs' (the least either rule
  allows: one pair kept is two adjacent candidates swapped back into their order). Today's smallest offered list is
  seven types.
- WT2-CASE-1: the banner and the Sign box said "(printed as X)" when the printed title differed from the picker title
  in capitals only (5 of the 27 types); they are now compared without case, on the server (review's Sign box
  `printed_as`) and on the page (typeName, tests/frontend/dictation.test.cjs).

Each test fails on 731cb2be9. Made-up words only; no provider call.
"""
import itertools

from django.test import SimpleTestCase

from dictation import library
from dictation.note import pick
from dictation.render import note_document, note_docx
from tests import dictation_support as ds
from tests import test_dictation_render as render
from tests import test_dictation_sign_path as sign_path
from tests.test_dictation_checks import FixedSession, fixed_answers

TOKENS = ('instrText', 'fldChar', 'w:instr="X"', 'see w:instrText and w:fldChar', '<w:fldSimple w:instr=" DATE "/>',
          'delInstrText', 'w:instr=" PAGE "')


class TheWordGateReadsStructureTests(render.RenderCase):
    """ACTS-R3-2: words the doctor typed - a sentence of the body, a typed header field, a table cell - that hold the
    names of Word's field markup make a Word file the writer's own gate passes, the words in it as text; a real field
    other than PAGE and NUMPAGES, a complex field, or an instruction attribute is still refused."""

    def test_a_typed_field_name_in_a_sentence_or_a_cell_is_text_and_the_file_is_made(self):
        for words in TOKENS:
            with self.subTest(words=words):
                body = [render.section('findings', 'Findings', [render.sentence(f'Five millimeters, {words}.')],
                                       shape='numbered')]
                data = note_docx.render(note_document.build(render.composition(sections=body), render.signature()))
                self.assertEqual(note_docx.problems(data), [])  # render raised WordRefused on a raw-byte scan
                self.assertIn(f'1.\tFive millimeters, {words}.', render.docx_read(data)['body'])
            with self.subTest(words=words, cell=True):
                data = note_docx.render(note_document.build(
                    render.composition(title=render.TABLE_TITLE, sections=render.table_body(markup=words)),
                    render.signature()))
                self.assertEqual(note_docx.problems(data), [])
                self.assertIn([words, 'three millimeters', 'with reflux.'],
                              [row for part in render.docx_body(data) if isinstance(part, list) for row in part])

    def test_a_real_field_but_page_and_numpages_is_still_refused(self):
        data = note_docx.render(note_document.build(render.composition(), render.signature()))
        self.assertEqual(note_docx.problems(data), [])
        document = 'word/document.xml'
        refused = {
            'a simple field DATE': rebuilt(data, 'word/footer2.xml', lambda raw: raw.replace(b' PAGE ', b' DATE ', 1)),
            'a complex field': rebuilt(data, document, lambda raw: raw.replace(
                b'<w:body>', b'<w:body><w:p><w:r><w:fldChar w:fldCharType="begin"/></w:r></w:p>', 1)),
            'an instruction text': rebuilt(data, document, lambda raw: raw.replace(
                b'<w:body>', b'<w:body><w:p><w:r><w:instrText> DATE </w:instrText></w:r></w:p>', 1)),
            'a deleted instruction text': rebuilt(data, document, lambda raw: raw.replace(
                b'<w:body>', b'<w:body><w:p><w:r><w:delInstrText> DATE </w:delInstrText></w:r></w:p>', 1)),
            'an instruction attribute on another element': rebuilt(data, document, lambda raw: raw.replace(
                b'<w:body>', b'<w:body><w:p w:instr=" HYPERLINK x "/>', 1)),
        }
        for why, changed in refused.items():
            with self.subTest(why):
                self.assertNotEqual(changed, data, 'the change was made')
                self.assertIn('a field other than PAGE and NUMPAGES', note_docx.problems(changed))


def rebuilt(data, name, change) -> bytes:
    """``data``'s parts written again as the writer writes them (stored, dated, CRCs right), the part ``name`` changed by
    ``change`` (tests/test_dictation_render.py WordFileTests.rebuilt's way)."""
    import io
    import zipfile
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(data)) as source, zipfile.ZipFile(out, 'w') as archive:
        for info in source.infolist():
            entry = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            entry.compress_type = zipfile.ZIP_STORED
            raw = source.read(info)
            archive.writestr(entry, change(raw) if info.filename == name else raw)
    return out.getvalue()


class ATypedFieldNameSignsTests(sign_path.SignPathTests):
    """ACTS-R3-2 with every lane real (tests/test_dictation_sign_path.py's walk): the doctor's [Edit] of the Place of
    service, typed with Word's field names, made through the page's own request; the page's Sign answers 200, the Word
    file is made and holds his words as text."""
    test_a_replayed_colonoscopy_is_signed_shown_coded_and_printed_byte_for_byte = None
    test_a_replayed_upper_endoscopy_signs_v1_d_26s_line_from_lane_ts_template = None

    def test_a_typed_instrtext_signs_and_the_word_file_holds_it_as_text(self):
        from dictation import models as dm
        typed = 'Synthetic instrText fldChar w:instr="X" Center'
        dictation, _template = self.replayed('colonoscopy')
        detail, page, _acts = self.resolve(dictation)
        detail, page = self.checked(dictation, detail, page)
        place = next(button['dataset'] for button in page['buttons']
                     if button['dataset'] == {'action': 'edit-typed', 'field': 'place_of_service'})
        self.assertEqual(self.send(self.click(detail, place, typed)).status_code, 200)
        detail = self.detail(dictation)
        response = self.send(self.click(detail, {'action': 'sign-go'}))
        self.assertEqual(response.status_code, 200, response.content[:400])
        self.assertEqual(dm.NoteSignature.objects.filter(dictation=dictation).count(), 1)
        self.assertIn(f'Place of service: {typed}', self.word_paragraphs(self.downloaded(dictation, 'docx')))


def adjacent_kept(order) -> list:
    """The pairs (a, b) adjacent in read 1's order 0..n-1 that stand adjacent in the same order in ``order``."""
    return [(a, b) for a, b in zip(order, order[1:]) if b == a + 1]


def fixed_places(order) -> list:
    return [at for at, value in enumerate(order) if value == at]


class ReadTwosOrderTests(SimpleTestCase):
    """AUTO-ORDER-1: read 2's order is a permutation of read 1's in which every candidate moves and no two candidates
    adjacent in read 1 stay adjacent in the same order - for every list of 2 to 60 but three, which no order of three
    can meet (every candidate moves there); the permutation is the one the module states."""

    def test_every_candidate_moves_and_no_adjacent_pair_stays_adjacent_in_its_order(self):
        for n in range(2, 61):
            with self.subTest(n=n):
                order = list(pick.ordered(tuple(range(n)), 2))
                self.assertEqual(sorted(order), list(range(n)), 'a permutation')
                self.assertEqual(fixed_places(order), [], 'every candidate moves')
                if n != 3:
                    self.assertEqual(adjacent_kept(order), [], 'no adjacent pair stays adjacent in its order')
        self.assertEqual(list(pick.ordered((7,), 2)), [7], 'one candidate has no other place')
        self.assertEqual(list(pick.ordered(tuple(range(9)), 1)), list(range(9)), 'read 1 lists them as offered')

    def test_no_order_of_three_meets_both_and_read_two_moves_every_one(self):
        both = [order for order in itertools.permutations(range(3))
                if not fixed_places(order) and not adjacent_kept(order)]
        self.assertEqual(both, [])
        self.assertEqual(list(pick.ordered(('a', 'b', 'c'), 2)), ['c', 'a', 'b'])

    def test_the_permutation_is_reversal_with_an_odd_lists_middle_two_places_on(self):
        for n in range(1, 61):
            with self.subTest(n=n):
                expected = list(range(n))[::-1]
                if n % 2 and n >= 3:
                    middle = expected.pop(n // 2)
                    expected.insert(min(n // 2 + 2, len(expected)), middle)
                self.assertEqual(list(pick.ordered(tuple(range(n)), 2)), expected)
                kept = sum(1 for a, b in itertools.combinations(range(n), 2) if expected.index(a) < expected.index(b))
                self.assertEqual(kept, 0 if n % 2 == 0 or n == 1 else (1 if n == 3 else 2))


class PrintedAsComparesWithoutCaseTests(SimpleTestCase):
    """WT2-CASE-1: an Auto note's Sign box names its printed title after the picker title only when the two differ in
    more than capitals - for every replayed type: the five whose titles differ in case only say none."""

    def setUp(self):
        library._loaded.clear()
        self.addCleanup(library._loaded.clear)

    def test_the_sign_box_says_printed_as_only_for_titles_that_differ_beyond_case(self):
        case_only, differing = [], []
        for name, fixed in fixed_answers():
            evaluation = FixedSession(fixed).evaluation()
            box = evaluation.review(choose_mode='auto', chosen_by='auto')['sign_box']
            template = evaluation.composition['template']
            title, printed = template['title'], template['print_title']
            with self.subTest(name):
                if title.lower() == printed.lower():
                    self.assertEqual(box['printed_as'], '', (title, printed))
                    if title != printed:
                        case_only.append(fixed.template[0])
                else:
                    self.assertEqual(box['printed_as'], printed)
                    differing.append(fixed.template[0])
        self.assertEqual(sorted(case_only), ['bariatric.follow_up', 'bariatric.weight_management', 'general.follow_up',
                                             'general.postoperative', 'general.procedure'])
        self.assertIn('gi.colonoscopy', differing, 'a real difference is still named: Colonoscopy, printed as '
                                                    'Colonoscopy Report')
