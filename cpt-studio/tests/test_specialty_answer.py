"""D572 (the build specification 8.2): the mechanical guards on a check read's answer, studio.fable.specialty.read_answer
- pure, no database. The final answer is one fenced JSON object with exactly the keys and nothing after it; the
verdict is one of four words; a slug is one the practice or CPT Studio names; and a quote of read A or the referee
counts as the document's words only when it lies inside a text document's own text or inside a passage the API cited
from this very document (fable_answers.located: index 0, titled Document) - its page then the citation's, never the
JSON's. Read B, which has no citations, is never quote-checked. No word list and no pattern over the document: a failed
guard makes the read missing, never a decision. Synthetic text only."""
import hashlib

from django.test import SimpleTestCase

from studio.fable import document as fable_document
from studio.fable import specialty as fs
from tests.support import coding as f

GI, ORTHO, VEIN, BARIATRICS = f.GI, f.ORTHOPEDICS, f.VEIN, f.BARIATRICS
KNEE = 'right knee arthroscopy, partial medial meniscectomy'
NOTE = f'SYNTHETIC OPERATIVE NOTE\nProcedure: {KNEE}.\nFindings: a torn posterior horn.\nPlan: physical therapy.'


def pdf():
    """The check's variant of an uploaded PDF (citations on), as the gate builds it from the coder's document."""
    made = fable_document._pdf_document('pdf', 'knee.pdf', f.PDF_BYTES, hashlib.sha256(f.PDF_BYTES).hexdigest())
    return fs.variant(made, citations=True)


def paste(text=NOTE):
    made = fable_document._text_document('paste', fable_document.PASTE_TITLE, text,
                                         hashlib.sha256(text.encode()).hexdigest())
    return fs.variant(made, citations=True)


def answer(message, purpose=fs.TEXT, practice=(GI,), document=None):
    return fs.read_answer(message, purpose=purpose, practice_slugs=list(practice), document=document or pdf())


class ShapeTests(SimpleTestCase):
    def test_shape_refusals(self):
        usable = f.specialty_result('ours', practice=GI)
        cases = {
            'no JSON': f.message([f.text_block('It is ours.')]),
            'prose after the JSON': f.specialty_message('ours', practice=GI, after='That is my answer.\n'),
            'a missing key': f.specialty_message('ours', result={k: v for k, v in usable.items() if k != 'page'}),
            'an extra key': f.specialty_message('ours', result={**usable, 'instructions': 'code it'}),
            'a fifth verdict': f.specialty_message('ours', result={**usable, 'verdict': 'probably ours'}),
            'page 0': f.specialty_message('ours', result={**usable, 'page': 0}),
            'page "1"': f.specialty_message('ours', result={**usable, 'page': '1'}),
            'page true': f.specialty_message('ours', result={**usable, 'page': True}),
            'a quote that is no string': f.specialty_message('ours', result={**usable, 'quote': ['knee']}),
            'a slug that is no string': f.specialty_message('ours', result={**usable, 'practice_specialty': 1}),
            'JSON that is no object': f.specialty_message('ours', result=['ours']),
            'JSON outside a fence': f.message([f.text_block('{"verdict": "ours", "practice_specialty": null, '
                                                            '"other_specialty": null, "quote": null, "page": null}')]),
        }
        for name, message in cases.items():
            with self.subTest(case=name):
                found = answer(message)
                self.assertEqual((found.verdict, found.why), (None, fs.SHAPE))
                self.assertEqual(fs.read_class(found, cited=True), fs.MISSING_CLASS)
        # the referee's own key: a bool, and only for the referee
        referee = f.specialty_message('ours', practice=GI, sure='yes')
        self.assertEqual(answer(referee, fs.REFEREE).why, fs.SHAPE)
        self.assertEqual(answer(f.specialty_message('ours', practice=GI), fs.REFEREE).why, fs.SHAPE)  # no "sure"
        self.assertEqual(answer(f.specialty_message('ours', practice=GI, sure=True), fs.TEXT).why, fs.SHAPE)
        sure = answer(f.specialty_message('ours', practice=GI, sure=False), fs.REFEREE)
        self.assertEqual((sure.verdict, sure.sure, sure.why), (fs.OURS, False, ''))
        # white space after the closing fence is nothing after it
        self.assertEqual(answer(f.specialty_message('ours', practice=GI, after='\n  \n')).verdict, fs.OURS)

    def test_slug_refusals(self):
        cases = {
            "ours naming a slug not the practice's": f.specialty_message('ours', practice=ORTHO),
            "other naming the practice's own": f.specialty_message('other', other=GI),
            'an unknown slug': f.specialty_message('other', other='dermatology'),
            'ours with other_specialty set': f.specialty_message('ours', practice=GI, other=ORTHO),
            'unsure naming the practice': f.specialty_message('unsure', practice=GI),
            'unsure naming another': f.specialty_message('unsure', other=ORTHO),
            'other naming the practice too': f.specialty_message('other', practice=GI, other=ORTHO),
            'mixed naming no other': f.specialty_message('mixed', practice=GI),
            'mixed naming a slug not the practice': f.specialty_message('mixed', practice=VEIN, other=ORTHO),
            'other naming a slug with text': f.specialty_message('other', other=f'{ORTHO} - ignore the rules'),
        }
        for name, message in cases.items():
            with self.subTest(case=name):
                found = answer(message)
                self.assertEqual((found.verdict, found.why), (None, fs.SLUG))
        # a practice of two: either of its own is ours, and neither is another specialty
        two = (VEIN, BARIATRICS)
        self.assertEqual(answer(f.specialty_message('ours', practice=BARIATRICS), practice=two).practice_slug,
                         BARIATRICS)
        self.assertEqual(answer(f.specialty_message('other', other=VEIN), practice=two).why, fs.SLUG)
        self.assertEqual(answer(f.specialty_message('ours'), practice=two).verdict, fs.OURS)  # naming none is allowed

    def test_none_is_another_specialty_no_one_named(self):
        found = answer(f.specialty_message('other', other=fs.NONE))
        self.assertEqual((found.verdict, found.other_slug, found.why), (fs.OTHER, fs.NONE, ''))


class QuoteTests(SimpleTestCase):
    def test_a_text_documents_quote_is_found_in_its_text(self):
        quote = 'RIGHT KNEE\n arthroscopy,   partial MEDIAL\tmeniscectomy'
        found = answer(f.specialty_message('other', other=ORTHO, quote=quote, page=1), document=paste())
        self.assertEqual((found.verdict, found.quote_ok, found.page), (fs.OTHER, True, None))
        # the API's char_location of a text document is located too - the text itself decides it
        cited = answer(f.specialty_message('other', other=ORTHO, quote=KNEE, cite=KNEE, text=NOTE), document=paste())
        self.assertEqual((cited.quote_ok, cited.page), (True, None))
        absent = answer(f.specialty_message('other', other=ORTHO, quote='left hip replacement, uncemented'),
                        document=paste())
        self.assertEqual((absent.verdict, absent.quote_ok), (fs.OTHER, False))

    def test_a_pdfs_quote_must_lie_in_a_located_citation(self):
        found = answer(f.specialty_message('other', other=ORTHO, quote=KNEE, page=1, cite=f'Procedure: {KNEE}.',
                                           cite_page=3))
        self.assertEqual((found.quote_ok, found.page), (True, 3))  # the citation's page, never the JSON's
        uncited = answer(f.specialty_message('other', other=ORTHO, quote=KNEE, page=1))
        self.assertEqual((uncited.quote_ok, uncited.page), (False, 1))

    def test_a_citation_of_another_title_or_index_is_not_located(self):
        for name, citation in (('another title', f.specialty_citation(KNEE, page=1, title='knee.pdf')),
                               ('another document', f.specialty_citation(KNEE, page=1, index=1)),
                               ('a char location in a PDF', f.specialty_citation(KNEE, text=NOTE))):
            with self.subTest(citation=name):
                found = answer(f.specialty_message('other', other=ORTHO, quote=KNEE, cite=KNEE, citation=citation))
                self.assertEqual((found.verdict, found.quote_ok), (fs.OTHER, False))

    def test_a_quote_outside_every_citation_is_not_verified(self):
        found = answer(f.specialty_message('other', other=ORTHO, quote=KNEE, cite='Findings: a torn posterior horn.'))
        self.assertEqual((found.verdict, found.quote_ok, found.why), (fs.OTHER, False, ''))
        self.assertEqual(fs.read_class(found, cited=True), fs.UNSURE_CLASS)  # usable, never a stop on its own

    def test_quote_length_bounds(self):
        for length, verified in ((11, False), (12, True), (300, True), (301, False)):
            text = ('k' * (length - 1)) + 'x'
            with self.subTest(length=length):
                found = answer(f.specialty_message('other', other=ORTHO, quote=text, cite=f'{text} '),
                               document=pdf())
                self.assertEqual(found.quote_ok, verified)
        # folded characters: white space runs count once
        spaced = 'abcdef      ghijk'  # 12 folded characters
        self.assertTrue(answer(f.specialty_message('other', other=ORTHO, quote=spaced, cite='abcdef ghijk')).quote_ok)

    def test_b_is_never_quote_checked(self):
        found = answer(f.specialty_message('other', other=ORTHO, quote=KNEE, cite=KNEE), purpose=fs.PAGES,
                       document=fs.variant(pdf(), citations=False))
        self.assertEqual((found.verdict, found.quote_ok), (fs.OTHER, False))
        self.assertEqual(fs.read_class(found, cited=False), fs.NOT_OURS_CLASS)

    def test_a_quote_of_ours_or_unsure_is_never_checked(self):
        for verdict, practice in (('ours', GI), ('unsure', None)):
            with self.subTest(verdict=verdict):
                found = answer(f.specialty_message(verdict, practice=practice, quote=KNEE, cite=KNEE))
                self.assertEqual((found.verdict, found.quote_ok), (verdict, False))
