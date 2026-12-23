"""The bulk upload's date of service (studio.dates; the owner's D566, D567 and D568): three reads by Fable - A the text
read, B the page read (the PDF as a person sees it printed), C the referee - each the coder's own request (its model,
its output limit, its effort, its fallbacks) with its own question; the small mechanical guards on each read's output
(the quote really is the document's text, or the read says where on which page it read it; a real calendar date, not in
the future); and what becomes of a document (agreed, refereed, offer: equality and the window, nothing else). The PDF's
text is read by pypdf in a bounded child, for read A's guard alone. No list of labels, words or date forms reads,
settles, holds or flags a date (D568: the strict labelled reader and its grammar are gone). Synthetic PDFs drawn with
reportlab; nothing is sent."""
import datetime as dt
import io
import itertools
import re
import time
from unittest import mock

from django.conf import settings
from django.test import SimpleTestCase, override_settings

from studio import bounded, dates
from studio.fable import client as fable_client
from tests.support import bulk as b
from tests.support import pdf_corpus as corpus

TODAY = dt.date(2026, 12, 3)


def texts_of(*pages):
    return {'ok': True, 'pages': len(pages), 'layout': list(pages), 'plain': list(pages)}


def checked(answer, page='', *, cite=None, texts=None):
    """Read A's guard over ``answer`` and a one-page note ``page``."""
    message = b.answer_message(answer, cite=cite)
    return dates.verify(dates.read_answer(message), message, texts or texts_of(page), today=TODAY)


def viewed(answer, page='', *, texts=None):
    message = b.answer_message(answer)
    return dates.check_view(dates.read_view(message), texts or texts_of(page), today=TODAY)


def refereed_check(answer, page='', *, texts=None):
    message = b.answer_message(answer)
    return dates.check_referee(dates.read_referee(message), texts or texts_of(page), today=TODAY)


def view_answer(date, words, *, page=1, where='the header', event='the visit', this_encounter=True):
    return {'date': date, 'words': words, 'page': page, 'where': where, 'event': event, 'this_encounter': this_encounter}


class TextReadTests(SimpleTestCase):
    """The PDF's text, for read A's guard: pypdf in a bounded child, one at a time, never raising."""

    def test_not_a_pdf_a_blank_page_and_an_unreadable_file(self):
        self.assertEqual(dates.pdf_texts(b'not a pdf at all'), {'ok': False, 'error': 'not_a_pdf'})
        blank = dates.pdf_texts(b.blank_pdf())
        self.assertEqual((blank['ok'], blank['pages'], blank['plain']), (True, 1, ['']))
        # a file pypdf cannot read is answered by its error's class alone: no traceback quoting its bytes reaches a log
        with self.assertNoLogs('studio.bounded', level='ERROR'), self.assertNoLogs('studio.dates', level='WARNING'):
            broken = dates.pdf_texts(b'%PDF-1.7\n this is not a PDF body\n%%EOF\n')
        self.assertEqual(broken, {'ok': False, 'error': 'unreadable', 'kind': 'PdfReadError'})

    def test_the_read_runs_in_a_bounded_child_with_its_limits(self):
        seen = {}

        def fake(fn, data, *, seconds, memory_bytes):
            seen.update(fn=fn, seconds=seconds, memory=memory_bytes)
            return fn(data)  # the same function, here in-process
        with mock.patch.object(bounded, 'run_bounded', side_effect=fake):
            texts = dates.pdf_texts(b.note('DOS: 09/14/2026'))
        self.assertEqual((seen['fn'], seen['seconds'], seen['memory']),
                         (dates._read_pdf, dates.PDF_TEXT_SECONDS, dates.PDF_TEXT_MEMORY_BYTES))
        self.assertIn('DOS: 09/14/2026', texts['plain'][0])

    def test_an_overrun_or_a_failed_child_answers_its_reason(self):
        for raised, error in ((bounded.Overrun('time'), 'time'), (bounded.Overrun('memory'), 'memory'),
                              (RuntimeError('crash'), 'failed')):
            with self.subTest(error=error), mock.patch.object(bounded, 'run_bounded', side_effect=raised):
                self.assertEqual(dates.pdf_texts(b.note('DOS: 09/14/2026')), {'ok': False, 'error': error})

    def test_a_pdf_of_more_pages_than_the_bound_is_never_read(self):
        rows = []
        for number in range(dates.PDF_PAGES + 1):
            rows += b.lines(f'Page {number}.', 'DOS: 09/14/2026') + ['\f']
        texts = dates.pdf_texts(b.draw(rows[:-1]))
        self.assertEqual((texts['ok'], texts['error'], texts['pages']), (False, 'too_many_pages', dates.PDF_PAGES + 1))

    def test_an_encrypted_pdf_that_needs_a_password_is_not_read(self):
        from pypdf import PdfReader, PdfWriter
        writer = PdfWriter(clone_from=PdfReader(io.BytesIO(b.note('DOS: 09/14/2026'))))
        writer.encrypt(user_password='synthetic-secret', owner_password='synthetic-owner')
        out = io.BytesIO()
        writer.write(out)
        self.assertEqual(dates.pdf_texts(out.getvalue()), {'ok': False, 'error': 'encrypted'})

    def held(self, quote, data) -> bool:
        """Whether read A's guard finds ``quote``, cited nowhere, in the PDF's own text."""
        return dates.quote_place(quote, {}, dates.pdf_texts(data))[0] is not None

    def test_words_drawn_apart_on_one_line_are_never_read_as_one_word(self):
        # release 5.2 (R52-6), the refutation of pypdf 7: it joined what a program draws one after another on a line. A
        # page number drawn at the right before the visit's line at the left made 12/14/2026 of 2/14/2026, so a date the
        # note never states passed the guard, and the right one was refused
        header = b.draw([[(500, 'Page 1 of 1'), (72, '2/14/2026 Office visit')]])
        self.assertTrue(self.held('2/14/2026 Office visit', header))
        self.assertFalse(self.held('12/14/2026 Office visit', header))
        # and a value one point after its label lost the space between them
        from reportlab.pdfbase.pdfmetrics import stringWidth
        after = 73 + stringWidth('Date of Service:', 'Helvetica', 11)
        self.assertTrue(self.held('Date of Service: 09/14/2026', b.draw([[(72, 'Date of Service:'), (after, '09/14/2026')]])))

    def kept_as_a_form(self, *objects, font=b'/F1 10 Tf ') -> bytes:
        """A page kept as one Form XObject (a page stamped or imported by another program), whose text only the plain
        reading sees; ``objects``: what its text objects hold after ``font``."""
        words = b'\n'.join(b'BT ' + font + item + b' ET' for item in objects)
        return corpus.one_page(b'q /Fm1 Do Q', b'<< /XObject << /Fm1 5 0 R >> ' + corpus.HELVETICA + b' >>', objects={
            5: corpus.stream(b'/Type /XObject /Subtype /Form /BBox [0 0 612 792] /Resources << ' + corpus.HELVETICA +
                             b' >>', words)})

    def test_every_move_counts_not_the_last_before_the_words_alone(self):
        # R52-6: how programs place a piece of text at x, y and end its text object, a page number at the right drawn
        # before the visit's line at the left. pypdf 6.21.4 compared every move at once and read each pair apart, as here;
        # pypdf 7 compares the last move before the words alone, and read every one of them as 12/14/2026
        def at(x, y):
            return b'1 0 0 1 %d %d Tm' % (x, y)
        writers = (
            ('reportlab, a string', at, b'12 TL T*'),
            ('reportlab, a text object from the corner', lambda x, y: at(0, 0) + b' ' + at(x, y), b''),
            ('iText, from the top margin', lambda x, y: b'36 806 Td %d %d Td' % (x - 36, y - 806), b'0 0 Td'),
            ('Google Docs, the line and then the place on it', lambda x, y: at(0, y + 13) + b' %d -13 Td' % x, b''),
            ('wkhtmltopdf, one step from the corner', lambda x, y: at(0, 0) + b' %d %d Td' % (x, y), b''),
            ('the line above, then T*', lambda x, y: b'12 TL ' + at(x, y + 12) + b' T*', b''),
            ('a line down at the end', at, b'0 -12 Td'), ('a line down and its leading', at, b'0 -12 TD'),
            ('back to the corner at the end', at, at(0, 0)), ('on past its words at the end', at, b'60 0 Td'))
        for name, place, end in writers:
            with self.subTest(name):
                data = self.kept_as_a_form(place(500, 752) + b' (Page 1 of 1) Tj ' + end,
                                           place(72, 752) + b' (2/14/2026 Office visit) Tj ' + end)
                texts = dates.pdf_texts(data)
                self.assertEqual((texts['ok'], texts['layout'][0].strip()), (True, ''))  # the plain reading alone
                self.assertEqual(texts['plain'][0].split(), ['Page', '1', 'of', '1', '2/14/2026', 'Office', 'visit'])
                self.assertTrue(self.held('2/14/2026 Office visit', data))
                self.assertFalse(self.held('12/14/2026 Office visit', data))

    def test_a_large_title_and_the_small_line_under_it_are_two_lines(self):
        # R52-6: reportlab's text object moves to the corner in the title's type, then sets its own and moves to its
        # place. pypdf 7 measured both moves by the title's 18 points, in which 14 points down is the same line
        corner = b'1 0 0 1 0 0 Tm '
        data = self.kept_as_a_form(corner + b'/F1 18 Tf 1 0 0 1 72 752 Tm (Made-up Eye Clinic, Suite 1) Tj',
                                   corner + b'/F1 9 Tf 1 0 0 1 72 738 Tm (2/14/2026 Office visit) Tj', font=b'')
        self.assertTrue(self.held('2/14/2026 Office visit', data))
        self.assertFalse(self.held('12/14/2026 Office visit', data))

    def test_a_font_that_gives_no_space_parts_the_cells_of_a_table(self):
        # R52-6: a page a browser printed, its table's numbers and dates in Courier, the font embedded with the signs they
        # use alone. pypdf 7 took it to have a space as wide as a digit (half as wide when it does not say that all its
        # signs are one width), so the row's number and the date in the next cell read 12/14/2026; before, 200 thousandths
        def cells(first, widths, flags, gap):
            """The number 1 and the date ``gap`` thousandths of the type's size after it, each cell its own text object."""
            font = (b'<< /Font << /F1 << /Type /Font /Subtype /TrueType /BaseFont /AAAAAA+Courier /FirstChar %d /LastChar 57 '
                    b'/Widths [%s] /Encoding /WinAnsiEncoding /FontDescriptor << /Type /FontDescriptor /FontName '
                    b'/AAAAAA+Courier /Flags %d /FontBBox [0 -200 600 800] >> >> /F2 << /Type /Font /Subtype /Type1 '
                    b'/BaseFont /Helvetica >> >> >>' % (first, b' '.join(b'%d' % width for width in widths), flags))
            return corpus.one_page(b'BT /F1 10 Tf 1 0 0 1 72 700 Tm (1) Tj ET BT /F1 10 Tf 1 0 0 1 %.2f 700 Tm (2/14/2026) Tj '
                                   b'ET BT /F2 10 Tf 1 0 0 1 200 700 Tm (Office visit) Tj ET' % (78 + gap / 100), font)
        digits = [600] * 11  # the slash and the ten digits
        for name, font in (('all of one width', (47, digits, 33)), ('not said', (47, digits, 32)),
                           ('a space of no width', (32, [0] * 15 + digits, 33))):
            for gap in (110, 200, 280):
                with self.subTest(name, gap=gap):
                    data = cells(*font, gap)
                    self.assertEqual(dates.pdf_texts(data)['plain'][0].split(), ['1', '2/14/2026', 'Office', 'visit'])
                    if gap >= 180:  # the layout text, where the quote is sought as well, parts no closer cells
                        self.assertTrue(self.held('2/14/2026 Office visit', data))
                        self.assertFalse(self.held('12/14/2026 Office visit', data))
                        self.assertFalse(self.held('12/14/2026', data))
        # what stands closer than that goes on with the word, and a font that gives its space's width is read by it, up to
        # Arial's (release 5.3, R53-2): Courier's own is as wide as a digit, and half of it wider than the room of a cell
        for first, widths, gap, words in ((47, digits, 80, ['12/14/2026']), (32, [600] * 26, 120, ['12/14/2026']),
                                          (32, [600] * 26, 145, ['1', '2/14/2026']), (32, [200] + [600] * 25, 110, ['1', '2/14/2026']),
                                          (32, [200] + [600] * 25, 90, ['12/14/2026'])):
            with self.subTest(first=first, widths=widths[:1], gap=gap):
                data = cells(first, widths, 33, gap)
                self.assertEqual(dates.pdf_texts(data)['plain'][0].split(), words + ['Office', 'visit'])
                self.assertEqual(self.held('12/14/2026', data), len(words) == 1)

    def test_a_space_counts_as_wide_as_a_font_of_two_byte_codes_draws_it(self):
        # release 5.3 (R53-2): bold that a browser makes itself, the font having no bold face, is drawn letter by letter
        # from fonts that hold no space, and its spaces come from one that holds nothing else and gives its width as /DW.
        # Release 5.2 took such a space for 200 thousandths: one of 500 left a gap behind the letter after it
        names = b'1 begincodespacerange <0000> <FFFF> endcodespacerange 12 beginbfchar <0003> <0020> <002F> <002F> '
        names += b''.join(b'<%04X> <%04X> ' % (code, code) for code in range(48, 58))
        def line(content, given=b''):
            fonts = (b'<< /Font << /F1 << /Type /Font /Subtype /TrueType /BaseFont /AAAAAA+Made /FirstChar 47 /LastChar 83 '
                     b'/Widths [%s] /Encoding /WinAnsiEncoding >> /F2 << /Type /Font /Subtype /Type0 /BaseFont /AAAAAB+Made '
                     b'/Encoding /Identity-H /ToUnicode 5 0 R /DescendantFonts [<< /Type /Font /Subtype /CIDFontType2 '
                     b'/BaseFont /AAAAAB+Made /CIDSystemInfo << /Registry (Adobe) /Ordering (Identity) /Supplement 0 >> '
                     b'%s >>] >> >> >>' % (b' '.join([b'600'] * 37), given))
            return corpus.one_page(b'BT /F1 10 Tf 1 0 0 1 72 700 Tm ' + content + b' ET', fonts, objects={
                5: corpus.stream(b'', b'begincmap ' + names + b'endbfchar endcmap')})
        spaced = b'(DOS:) Tj /F2 10 Tf 24 0 Td <0003> Tj /F1 10 Tf (1) Tj %d.%d 0 Td (2/14/2026) Tj'
        for given, moved, words in (  # the space, the 1 and then the rest of the date: where they end, or two points on
                (b'/DW 500 /W [0 [1000]]', (11, 0), 'DOS: 12/14/2026'), (b'/DW 500 /W [0 [1000]]', (13, 0), 'DOS: 1 2/14/2026'),
                (b'/DW 250', (8, 5), 'DOS: 12/14/2026'), (b'/DW 250', (10, 5), 'DOS: 1 2/14/2026'),
                (b'/DW 1000 /W [3 [500]]', (11, 0), 'DOS: 12/14/2026')):  # its width given: as pypdf reads it
            with self.subTest(given=given, moved=moved):
                data = line(spaced % moved, given); said = dates.pdf_texts(data)
                self.assertEqual([said[text][0].split() for text in ('plain', 'layout')], [words.split()] * 2)
                self.assertEqual([self.held(date, data) for date in ('12/14/2026', '2/14/2026')],
                                 [words == 'DOS: 12/14/2026', words != 'DOS: 12/14/2026'])
        # the gap that parts two pieces is what it was, in such a font too, and a font that names its space is read by it;
        # one of one-byte codes, which draws a sign it does not name with no width, still counts its space as 200
        date = b'<0032002F00310034002F0032003000320036> Tj'
        for content, given, words in ((b'/F2 10 Tf <0031> Tj 7.1 0 Td ' + date, b'/DW 600', '1 2/14/2026'),
                                      (b'/F2 10 Tf <0031> Tj 7.2 0 Td ' + date, b'/DW 600 /W [3 [500]]', '12/14/2026'),
                                      (b'/F2 10 Tf <0031> Tj 7.5 0 Td ' + date, b'/DW 600 /W [3 [500]]', '1 2/14/2026'),
                                      (b'(DOS: 1) Tj 36.5 0 Td (2/14/2026) Tj', b'/DW 600', 'DOS: 1 2/14/2026')):
            with self.subTest(content=content, given=given):
                self.assertEqual(dates.pdf_texts(line(content, given))['plain'][0].split(), words.split())

    def test_the_laid_out_text_moves_on_behind_every_string(self):
        # release 5.3 (R53-2): pypdf moves the place at a number of a TJ array alone, so a string shown right behind
        # another stood in the other's place, and a gap the page does not have came after it
        face = b'<< /Type /Font /Subtype /TrueType /BaseFont /Made /FirstChar 32 /LastChar 90 /Widths [%s] /Encoding /WinAnsiEncoding >>'
        fonts = b'<< /Font << /F1 %s /F2 %s >> >>' % ((face % b' '.join([b'600'] * 59),) * 2)
        def said(content, **limits):
            page = corpus.one_page(b'BT /F1 10 Tf 1 0 0 1 72 700 Tm ' + content + b' ET', fonts)
            return dates.pdf_texts(page, **limits), page
        rest = b' (2/14/2026) Tj'
        for content in (b'(DOS ) Tj /F2 10 Tf (1) Tj 30 0 Td', b'[(DOS )(1)] TJ 30 0 Td',  # one string right behind the other
                        b'[(DOS ) 0] TJ (1) Tj 30 0 Td', b'[(DOS ) -100 (1) 0] TJ',  # a number counts the string before it once
                        b"12 TL (DOS ) ' (1) Tj 30 0 Td", b'(DO) Tj (S) Tj ( ) Tj (1) Tj 30 0 Td',
                        b'(DOS ) Tj 24 0 Td (1) Tj 6 0 Td', b'(DOS ) Tj 1 0 0 1 96 700 Tm (1) Tj 6 0 Td',  # the page's own move
                        b'(DOS) Tj ET q 1 0 0 1 96 700 cm BT /F1 10 Tf 1 0 0 1 0 0 Tm (1) Tj'):  # a text object placed by a matrix
            with self.subTest(content=content):
                texts, page = said(content + rest + (b' ET Q BT' if b' cm ' in content else b''))
                self.assertEqual(texts['layout'][0].split(), ['DOS', '12/14/2026'])
                self.assertEqual([self.held(date, page) for date in ('12/14/2026', '2/14/2026')], [True, False])
        for content in (b'(DOS ) Tj /F2 10 Tf (1) Tj 36 0 Td', b'[(DOS )(1)] TJ 36 0 Td', b'[(DOS ) 0 (1) -600] TJ'):  # a space's gap stays one
            with self.subTest(content=content):
                self.assertEqual(said(content + rest)[0]['layout'][0].split(), ['DOS', '1', '2/14/2026'])
        # a text object with no move of its own begins where the matrix puts it, not behind the last object's words
        self.assertEqual(said(b'(DO) Tj ET q 1 0 0 1 84 700 cm BT /F1 10 Tf (S 12/14/2026) Tj ET Q BT')[0]['layout'][0].split(), ['DOS', '12/14/2026'])
        # one level of the library's stack however many strings follow each other: each level is gone through for every string
        self.assertTrue(said(b'(1) Tj ' * 12000, seconds=20)[0]['ok'])

    def test_two_text_objects_of_a_line_are_parted_as_two_pieces_of_one_are(self):
        # release 5.3 (R53-2): pypdf puts each text object in the column that the page's mean width of a sign gives it, and
        # a row's number and the date beside it, each an object of its own in a browser's table, met in neighbouring columns
        fonts = (b'<< /Font << /F1 << /Type /Font /Subtype /TrueType /BaseFont /Made /FirstChar 32 /LastChar 90 /Widths [%s] '
                 b'/Encoding /WinAnsiEncoding >> >> >>' % b' '.join([b'600'] * 59))
        # a space is 6 wide, and counts for Arial's 2.8; but two numbers that meet are two from .07 of the type's size on
        for cell, gap, parted in (('L', 1.6, True), ('L', 1.2, False), ('1', 1.6, True), ('1', 1.2, True), ('1', .8, True), ('1', .5, False)):
            for scale in (1, 2):
                with self.subTest(cell=cell, gap=gap, scale=scale):
                    page = corpus.one_page(b'q %g 0 0 %g 0 0 cm BT /F1 %d Tf 1 0 0 1 %g %g Tm (%s) Tj ET BT /F1 %d Tf 1 0 0 1 %g %g Tm (2/14/2026) Tj ET Q' % (
                        1 / scale, 1 / scale, 10 * scale, 72 * scale, 700 * scale, cell.encode(), 10 * scale, (78 + gap) * scale, 700 * scale), fonts)
                    self.assertEqual(dates.pdf_texts(page)['layout'][0].split(), [cell, '2/14/2026'] if parted else [cell + '2/14/2026'])
                    # the plain text joins what stands less than .133 of the type's size apart, a number too, as before
                    self.assertEqual([self.held(date, page) for date in (cell + '2/14/2026', '2/14/2026')], [gap < 1.33, parted])
        # what pypdf's columns part stays parted: a gap of a point, the one column between them pypdf's own, behind two
        # objects that only their gap parts
        def row(*cells, scale=100):
            shown = b''.join(b'BT /F1 10 Tf %d Tz 1 0 0 1 %g 700 Tm (%s) Tj ET ' % (scale, *cell) for cell in cells)
            return dates.pdf_texts(corpus.one_page(shown, fonts))['layout'][0].split()
        self.assertEqual(row((72, b'7'), (79.9, b'1'), (87.05, b'2/14/2026')), ['7', '1', '2/14/2026'])
        # in type drawn half as wide a space is half as wide too
        for cell, gap, words in ((b'L', 1, ['L', '2/14/2026']), (b'L', .6, ['L2/14/2026']), (b'1', .6, ['1', '2/14/2026']), (b'1', .3, ['12/14/2026'])):
            self.assertEqual(row((72, cell), (75 + gap, b'2/14/2026'), scale=50), words, (cell, gap))
        # and its text is pypdf's own where they need no help: a line that begins a little in, a word drawn as two objects,
        # and a piece so far to the right that pypdf stops at 10,000 blanks; and type of no width, which has no columns
        from pypdf import PdfReader
        for scale, blanks, words, cells in (
                (100, 10_000, ['A', 'D', 'CATARACT', 'B', 'C'], ((72, 700, b'A'), (75.5, 690, b'D'), (72, 680, b'CATA'),
                                                                 (96, 680, b'RACT'), (72, 660, b'B'), (60000, 660, b'C'))),
                (0, 0, ['POLYP'], ((72, 700, b'POL'), (90, 700, b'YP')))):
            with self.subTest(scale=scale):
                drawn = b''.join(b'BT /F1 10 Tf %d Tz 1 0 0 1 %g %g Tm (%s) Tj ET ' % (scale, *cell) for cell in cells)
                page = PdfReader(io.BytesIO(corpus.one_page(drawn, fonts))).pages[0]
                own = page.extract_text(extraction_mode='layout', layout_mode_space_vertically=False)
                self.assertEqual((own.split(), own.split('\n')[-1].count(' ')), (words, blanks))
                self.assertEqual(dates._layout_text(page), (own, True))

    def test_the_laid_out_text_parts_the_cells_of_a_row_drawn_as_one(self):
        # release 5.3 (R53-2): a row drawn as one text object, its font giving no width for a space but one for every sign
        # it does not name, as Ghostscript writes them. pypdf 6 took the space from that width, pypdf 7 from the average
        # of the signs', so a gap between them read as none and the row's number ran into the date: 12/14/2026
        from pypdf import PdfReader
        def row(gap, missing, flags, widths=b' '.join([b'600'] * 11), first=47, cell=b'/'):
            font = (b'<< /Font << /F1 << /Type /Font /Subtype /TrueType /BaseFont /AAAAAA+Courier /FirstChar %d '
                    b'/LastChar 57 /Widths [%s] /Encoding /WinAnsiEncoding /FontDescriptor << /Type /FontDescriptor '
                    b'/FontName /AAAAAA+Courier /Flags %d /FontBBox [0 -200 600 800] /MissingWidth %d >> >> >> >>'
                    % (first, widths, flags, missing))
            return corpus.one_page(b'BT /F1 10 Tf 1 0 0 1 72 700 Tm (%s) Tj 1 0 0 1 %.2f 700 Tm (2/14/2026) Tj ET'
                                   % (cell, 72 + (int(widths.split()[-1]) + gap) / 100), font)
        def laid(data):
            return dates.pdf_texts(data)['layout'][0].split()
        apart, one = ['/', '2/14/2026'], ['/2/14/2026']  # a sign in the first cell: what the space counts for decides
        for gap, missing, flags, words in (  # flags 33: all signs have one width, a space too; else it has half of it
                (280, 342, 33, apart), (280, 500, 33, apart), (120, 342, 32, apart), (120, 200, 32, apart),
                (120, 342, 33, one), (120, 600, 33, one), (120, 600, 32, one),  # as pypdf 6 read them
                (160, 1000, 32, apart),  # the font's figure the wider one: the average counts
                (120, 1, 32, apart), (120, 1, 33, apart), (80, 100, 32, one)):  # one that is no space's: 200 thousandths
            with self.subTest(gap=gap, missing=missing, flags=flags):
                self.assertEqual(laid(row(gap, missing, flags)), words)
                data = row(gap, missing, flags, cell=b'1')  # a number there is apart whatever the font says of its space
                self.assertEqual(laid(data), ['1', '2/14/2026'])
                self.assertEqual([self.held(date, data) for date in ('12/14/2026', '2/14/2026')], [gap < 95, True])  # 95: the plain text's
        # a font that gives its space's width is read by it, up to Arial's; one that gives no other width as pypdf reads it
        for gap, wide, words in ((120, b'600', one), (200, b'600', apart), (120, b'200', apart), (80, b'200', one)):
            self.assertEqual(laid(row(gap, 100, 33, b' '.join([wide] + [b'600'] * 25), 32)), words, (gap, wide))
        for gap, words in ((120, apart), (80, one)):  # narrow signs: half their average is narrower than Arial's space
            self.assertEqual(laid(row(gap, 1000, 32, b' '.join([b'400'] * 11))), words, gap)
        for data in (row(200, 0, 32), corpus.typed(40), corpus.lab_columns(), corpus.letterhead()):
            page = PdfReader(io.BytesIO(data)).pages[0]
            self.assertEqual(dates._layout_text(page),
                             (page.extract_text(extraction_mode='layout', layout_mode_space_vertically=False), True))

    def test_a_letter_spaced_date_is_whole_and_what_stands_apart_from_it_is_apart(self):
        # release 5.3 (R53-2): many programs show letter-spaced text one sign at a time, and the room between two signs is
        # then a gap like any other: past half a space, '1 2/14/2026'. Not past half Arial's: past half the font's own, as
        # pypdf reads it. Each in a text object of its own (jsPDF), its columns part them, and the plain text alone holds
        # the date, where the signs stand less than .285 of the type's size apart: as they did in release 5.2
        fonts = (b'<< /Font << /F1 << /Type /Font /Subtype /TrueType /BaseFont /Made /FirstChar 32 /LastChar 90 /Widths [%s] '
                 b'/Encoding /WinAnsiEncoding >> >> >>' % b' '.join([b'600'] * 59))
        def signs(words, start, room):  # each 6 wide, and ``room`` before the next
            return [(start + (6 + room) * at, sign) for at, sign in enumerate(words)]
        for room in (1.6, 3, 4.9):  # half Arial's space is 1.4, half this font's 3
            for before, after, words in (((), '12/14/2026', ['12/14/2026']), (((72, '1'),), '2/14/2026', ['1', '2/14/2026']),
                                         (((72, 'DOS:'),), '12/14/2026', ['DOS:', '12/14/2026']),
                                         (signs('DOS', 50, room), '12/14/2026', ['DOS', '12/14/2026'])):
                shown = [*before, *signs(after, 110, room)]
                objects = b''.join(b'BT /F1 10 Tf 1 0 0 1 %g 700 Tm (%s) Tj ET ' % (x, sign.encode()) for x, sign in shown)
                for name, content in (('each its own object', objects), ('one object', b'BT ' + objects.replace(b'BT ', b'').replace(b'ET ', b'') + b'ET')):
                    with self.subTest(name, room=room, words=words):
                        data, whole = corpus.one_page(content, fonts), name == 'one object' and room <= 3
                        self.assertEqual(dates.pdf_texts(data)['layout'][0].split() == words, whole)
                        self.assertEqual([self.held(date, data) for date in ('12/14/2026', '2/14/2026')],
                                         [(whole or room < 2.85) and words[-1] == date for date in ('12/14/2026', '2/14/2026')])
        # and each line by itself: the first sign of one is not measured from the last of the line above it
        lines = b''.join(b'1 0 0 1 %g %d Tm (%s) Tj ' % (x, y, sign.encode()) for y, start, words in (
            (714, 110, 'DOS'), (700, 72, '12/14/2026')) for x, sign in signs(words, start, 3))
        self.assertEqual(dates.pdf_texts(corpus.one_page(b'BT /F1 10 Tf ' + lines + b'ET', fonts))['layout'][0].split(), ['DOS', '12/14/2026'])

    @staticmethod
    def parted(text):  # its signs, and how many of them stand before each blank or line's end between two
        return ''.join(text.split()), {len(''.join(text[:at.start()].split())) for at in re.finditer(r'(?<=\S)\s+(?=\S)', text)}

    def shown_in_turn(self, words, *parts, alone=True):
        """The laid-out text of a page that shows ``parts`` in this turn, each a row of (x, text) or (x, text, y), parts
        its signs into ``words``, and further only where pypdf itself parts them: with every text an object of its own
        (unless ``alone`` is False), every part one, and every part one in type of size 1 that the matrix makes 10."""
        from pypdf import PdfReader
        for way, start, piece, end in (
                ('each text', b'', b'BT /F1 10 Tf 1 0 0 1 %g %g Tm (%s) Tj ET ', b''),
                ('each part', b'BT /F1 10 Tf ', b'1 0 0 1 %g %g Tm (%s) Tj ', b'ET '),
                ('type of size 1', b'BT /F1 1 Tf ', b'10 0 0 10 %g %g Tm (%s) Tj ', b'ET '))[not alone:]:
            with self.subTest(way, parts=parts):
                data = corpus.one_page(b''.join(start + b''.join(
                    piece % (x, *(y or [700]), re.sub(r'([()])', r'\\\1', text).encode()) for x, text, *y in part) + end for part in parts), self.even)
                page = PdfReader(io.BytesIO(data)).pages[0]
                (signs, own), wanted = self.parted(page.extract_text(extraction_mode='layout')), self.parted(' '.join(words))
                self.assertEqual(signs, wanted[0])
                self.assertEqual(self.parted(dates.pdf_texts(data)['layout'][0]), (signs, own | wanted[1]))

    @staticmethod
    def signs(words, start, room):  # one at a time, each 6 wide and ``room`` before the next; a blank is not drawn
        return [(start + (6 + room) * at, sign) for at, sign in enumerate(words) if sign != ' ']

    # a font whose every sign is 600 thousandths of the type's size wide
    even = (b'<< /Font << /F1 << /Type /Font /Subtype /TrueType /BaseFont /Made /FirstChar 32 /LastChar 122 /Widths [%s] '
            b'/Encoding /WinAnsiEncoding >> >> >>' % b' '.join([b'600'] * 91))

    def each_alone(self, words, *signs):  # as shown_in_turn, but each of the last part's signs an object of its own
        *parts, last = signs
        self.shown_in_turn(words, *parts, *([sign] for sign in last), alone=False)

    def test_cells_of_one_sign_each_are_no_letter_spacing(self):
        # R53-2: a side, a row's number and a day in cells of their own, 1 to 4 points apart: gaps like the one beside them,
        # and '12 Feb 2026' and '12/14/2026' where the page says 2 Feb and 2/14
        for room in (1.6, 2, 3, 4):
            step = 6 + room
            for before in ('', 'L', 'L3', 'L30'):
                cells = [(72 + step * at, sign) for at, sign in enumerate(before + '12')]
                end = 72 + step * len(cells)
                self.shown_in_turn([*before, '1', '2', 'Feb', '2026'], [*cells, (end, 'Feb 2026')])
                self.shown_in_turn([*before, '1', '2/14/2026'], [*cells, (end - room, '/14/2026')])  # a day in bold
            self.shown_in_turn(['L', '1', '2', '/', '14', '/', '2026'], [(72, 'L'), (72 + step, '1'), (72 + 2 * step, '2')], [
                (72 + 3 * step, '/'), (72 + 4 * step, '14'), (78 + 5 * step, '/'), (78 + 6 * step, '2026')])
        # two numbers of one sign each with no letter spacing between them are two from .07 of the type's size on
        for room, words in ((.5, ['12', 'Feb', '2026']), (.8, ['1', '2', 'Feb', '2026']), (1.2, ['1', '2', 'Feb', '2026'])):
            self.shown_in_turn(['L', *words], [(60, 'L'), (72, '1'), (78 + room, '2'), (90, 'Feb 2026')])
        # so are a cell and the day as near to it as another cell is
        self.shown_in_turn(['3', '1', '2/14/2026'], [(72, '3'), (79, '1'), (86, '2/14/2026')])
        # a longer piece ends the row, and so does the line: six cells of one sign, no more than three of them on end
        self.shown_in_turn(['1', '2', '3', 'Knee', '4', '5', '2/14/2026'], [
            (72, '1'), (80, '2'), (88, '3'), (96, 'Knee'), (122, '4'), (130, '5'), (138, '2/14/2026')])
        self.shown_in_turn(['1', '2', '3', '4', '5', '6', 'Feb'], [(72, '1'), (80, '2'), (88, '3')], [
            (72, '4', 688), (80, '5', 688), (88, '6', 688), (96, 'Feb', 688)])
        self.shown_in_turn(['Visit', '1', '2', '3', '4', '5'], [(72, 'Visit'), *self.signs('12345', 104, 2)])
        # each an object of its own, as a browser draws them, the day in bold a hair further off than they are to each other
        self.each_alone([*'L312', '/14/2026'], [*self.signs('L312', 72, 2.5), (106.2, '/14/2026')])
        # a number's cell .08 of the type's size from another, on a line with a date whose letters are spaced much wider
        self.shown_in_turn(['1', '2', '12/14/2026'], [(60, '1'), (66.8, '2'), *self.signs('12/14/2026', 100, 3)])
        # and cells further apart than a spaced date's signs, where the page draws the blanks of that date: three alike
        self.shown_in_turn(['1', '2', 'Jan', '2026', '9', 'R'], [
            (72, '1'), *((81.4 + 6.2 * at, sign) for at, sign in enumerate('2 Jan 2026')), (146.6, '9'), (156, 'R')])
        # and two cells of one letter each are two: a side and a mark
        self.shown_in_turn(['L', 'R', '2/14/2026'], [(72, 'L'), (80, 'R'), (88, '2/14/2026')])
        # signs of which no three gaps beside a digit are alike share nothing; three alike are a number whose digits are spaced
        self.shown_in_turn(['ABCD', '1', '2', 'Feb', '2026'], [*self.signs('ABCD12', 72, 2), (120, 'Feb 2026')])
        self.shown_in_turn(['1234', 'A', 'B'], [*self.signs('1234', 72, 2), (130, 'A'), (160, 'B')])
        at, cells = 72, []
        for sign, room in zip('1234567', (1.6, 2.2, 2.8, 3.4, 4, 4.6, 0)):
            cells.append((at, sign))
            at += 6 + room
        self.shown_in_turn([*'1234567'], cells)

    def test_a_number_beside_a_spaced_date_is_told_by_its_own_gap(self):
        # R53-2: a row's number in the cell before a date whose letters are spaced. The cell stood as near to the date as the
        # date's signs to each other, or nearer, and the page read 12/14/2026, which release 5.2 never found whole there
        for room, gap in ((1.6, 1), (1.6, 2.2), (2, 1.2), (3, 1), (3, 1.6), (3, 4), (4.4, 1)):
            date = self.signs('2/14/2026', 78 + gap, room)
            self.shown_in_turn(['1', '2/14/2026'], [(72, '1')], date, alone=False)
            self.shown_in_turn(['2/14/2026', '1'], date, [(78 + gap + 9 * (6 + room) - room + gap, '1')], alone=False)
            self.shown_in_turn(['Room', '31', '2/14/2026'], [(36, 'Room 31')], date, alone=False)
            # one sign alone in its object and one of many are not spaced letters, however alike the gaps: cells
            self.each_alone(['Room', '1', *'2/14/2026'], self.signs('Room 1', 78 + gap - 6 * (6 + room), room), date)
            # nor do other cells of one sign, each an object of its own, tell anything of the signs of one
            self.shown_in_turn(['2', '7', '1', '2/14/2026'], [(72 - 2 * (6 + gap), '2')], [(72 - 6 - gap, '7')], [(72, '1')], date, alone=False)
        # two letter spacings on a line: each run of signs by its own first
        for one, two in ((.3, 1.6), (1.6, .3), (.3, 3), (2, 3.6), (3.6, 2)):
            self.shown_in_turn(['00451234', '12/14/2026'], self.signs('00451234', 72, one), self.signs('12/14/2026', 300, two))
        # and what is shown whole right before the spaced date and behind it is no cell where neither word nor number goes on
        for room in (1.6, 3):
            for before, after in (('Seen (', '), knee pain'), ('Seen on ', ', knee'), ('DOS:', '. Knee'), ('"', '" seen')):
                date = self.signs('12/14/2026', 72 + 6 * len(before), room)
                around = (72, before), (date[-1][0] + 6, after)
                self.shown_in_turn(f'{before}12/14/2026{after}'.split(), [around[0], *date, around[1]])
                self.shown_in_turn(f'{before}12/14/2026{after}'.split(), [around[0]], date, [around[1]])
        # nor is what stands further off than the date's signs to each other, or a digit of it shown by itself
        self.shown_in_turn(['12/14/2026', 'Dr.', 'A'], [*self.signs('12/14/2026', 72, 1), (144, 'Dr. A')])
        date = self.signs('12/14/2026', 72, .8)
        self.shown_in_turn(['12/14/2026'], date[:-1], date[-1:], alone=False)
        self.shown_in_turn(['12/14/2026'], date[:1], date[1:], alone=False)

    def test_a_blank_that_is_drawn_and_a_number_drawn_over_another(self):
        # R53-2: a gap beside a blank that the page draws tells nothing: a program may give the blank any room
        for room in (1.6, 3):
            for words in ('Visit 1 2/14/2026', 'Room 12 12 Feb 2026 L', '1 12-14-2026'):
                self.shown_in_turn(words.split(), [(72 + (6 + room) * at, sign) for at, sign in enumerate(words)])
        self.shown_in_turn(['L', '3', '1', '2', 'Feb', '2026'], [
            (72, 'L'), (79.6, ' '), (87.2, '3'), (94.8, ' '), (102.4, '1'), (110, '2'), (117.6, ' '), (125.2, 'Feb 2026')])
        # a number that begins before the last one ends is another
        for back in (5.2, 9):
            self.shown_in_turn(['11', '2/14/2026'], [(72, '11')], [(84 - back, '2/14/2026')], alone=False)
        # one line is one though a program's rounding moves each sign up or down a hair
        for room in (1.6, 3):
            self.shown_in_turn(['Visit', '1', '12/14/2026'], [
                (x, sign, 700 + at % 3 / 1000) for at, (x, sign) in enumerate(self.signs('Visit 1 12/14/2026', 72, room))])

    def test_spaced_letters_are_told_by_what_a_row_shares(self):
        # R53-2: with every sign shown alone nothing but the gaps tells the room between two letters from that between two
        # words, a blank being a gap too where a program does not draw it
        for room in (1.6, 3):
            for words in ('Visit 1 2 Feb 2026', 'L 1 12 Feb 2026 Dr. A', 'Visit 1 12 Feb 2026', '12 Feb 2026 1', '1 2/14/26', '1/2/26'):
                self.shown_in_turn(words.split(), self.signs(words, 72, room))
            # cells of one sign before a date whose letters are spaced: the date's gaps are the least the row shares
            for cell in (1, 2, 4):
                start = 84 + 2 * (room + cell)
                self.shown_in_turn(['L', '1', '2/14/2026'], [(72, 'L'), (78 + room + cell, '1')], self.signs('2/14/2026', start, room))
        # six such cells looked like spaced letters until the date came, whose gaps are narrower
        self.shown_in_turn([*'123456', '2/14/2026'], [*self.signs('123456', 72, 3), *self.signs('2/14/2026', 126, 1.6)])
        # a font draws some pairs of letters closer than others: they are one word all the same
        for closer in (.5, .9, 1.2):
            self.shown_in_turn(['2', 'Feb', '2026'], [
                (x - closer * (at > 1), sign) for at, (x, sign) in enumerate(self.signs('2 Feb 2026', 72, 1.5))])
        # a font draws the two signs of an '11' closer: three times in a line, and they are a third of its gaps no more
        for words in ('110111 11/14/2026', '4111 DOS 11/12/2026 2:11', '11/11/2026'):
            place, shown = 72, []
            for sign, after in zip(words, words[1:] + ' '):
                shown += [(place, sign)] if sign != ' ' else []
                place += 8 - (.74 if sign + after == '11' else 0)
            self.shown_in_turn(words.split(), shown)

    def test_a_part_of_the_line_drawn_out_of_turn_stays_where_it_stands(self):
        # R53-2: a browser draws a header's left and right parts first and what stands between them last, sign by sign
        # where the letters are spaced, if by a hair (wkhtmltopdf always). The move back is no letter spacing: taken for
        # one, the page read 'Visit 12/14/2026'
        for room in (-0.3, 0, 0.1, 1.6, 3):
            left, right = self.signs('Visit 1', 72, room), self.signs('Dr.', 400, room)
            middle = self.signs('2/14/2026', 230, room)
            for turn in ((left, right, middle), (left, middle, right), (middle, right, left)):
                self.shown_in_turn(['Visit', '1', '2/14/2026', 'Dr.'], *turn)
        # nor is a move on by half the type's size, however alike: a scale's numbers, a date's digits in boxes
        for room in (5, 6, 11):
            self.shown_in_turn([*'12345678'], self.signs('12345678', 72, room))
        self.shown_in_turn(['12345678'], self.signs('12345678', 72, 4.9))

    def test_a_cell_a_line_apart_is_apart_where_the_letters_are_spaced(self):
        # R53-2: a table's cells stand a half, 1 or 2 further apart than its spaced letters: a row's number 1 before 2/14/2026
        # read 12/14/2026, which release 5.2 never found whole there
        for room in (1.6, 3, 4.4):
            date = self.signs('2/14/2026', 78 + room, room)
            for cell in (0.5, 1, 2):
                self.shown_in_turn(['1', '2/14/2026'], [(72, '1')], [(x + cell, sign) for x, sign in date])
                self.shown_in_turn(['1', '2/14/2026'], [(72, '1'), *((x + cell, sign) for x, sign in date)])
            self.shown_in_turn(['12/14/2026'], [(72, '1'), *((x + .1, sign) for x, sign in date)])  # a program rounds
            self.shown_in_turn(['2/14/2026', '1'], date, [(78 + room + 9 * (6 + room) + 1, '1')])
            # a table drawn column by column: the row's number was not the last sign drawn, one of another line was
            self.shown_in_turn(['1', '2/14/2026'] * 2, [(72, '1', 714)], [(72, '1', 700)],
                               [(x, sign, 714) for x, sign in date], [(x, sign, 700) for x, sign in date])
        # letters spaced unevenly, by a program that rounds each place to a grid of its own
        self.shown_in_turn(['12/14/2026'], [(x + at % 2 / 4, sign) for at, (x, sign) in enumerate(self.signs('12/14/2026', 72, 3))])

    def test_a_line_of_blanks_in_a_text_object_is_no_part_of_another(self):
        # R53-2: pypdf leaves out a line of an object that holds blanks alone, such as a cell's second, empty one. Taken for
        # the end of the number before it, it hid that two numbers meet: 12/14/2026
        for blank in ((300, ' ', 688), (72, ' ', 688), (300, '   ', 714)):
            self.shown_in_turn(['Room', '1', '2/14/2026', 'Knee', 'pain'], [
                (42, 'Room 1'), blank, (72, 'Knee pain', 660)], [(79, '2/14/2026')], alone=False)
            self.shown_in_turn(['Seen', '12/14/2026', 'Knee', 'pain'], [  # a date in two objects
                (42, 'Seen 12/1'), blank, (72, 'Knee pain', 660)], [(96, '4/2026')], alone=False)
        # a sign the font says nothing of: the blank before it stays, and two numbers with it between them are two
        codes = b'begincmap 1 begincodespacerange <00> <FF> endcodespacerange 1 beginbfchar <7A> <> endbfchar endcmap'
        fonts = self.even.replace(b'/Encoding /WinAnsiEncoding', b'/Encoding /WinAnsiEncoding /ToUnicode 5 0 R')
        for words, shown in ((['DOS', '2/14/2026'], b'[(DOS) ( ) (z)] TJ ET BT /F1 10 Tf 1 0 0 1 96 700 Tm (2/14/2026) Tj'),
                             (['Rm', '1', '2/14/2026'], b'(Rm 1) Tj 1 0 0 1 96 700 Tm (z) Tj 1 0 0 1 97 700 Tm (2/14/2026) Tj')):
            page = corpus.one_page(b'BT /F1 10 Tf 1 0 0 1 72 700 Tm ' + shown + b' ET', fonts, objects={5: corpus.stream(b'', codes)})
            self.assertEqual(dates.pdf_texts(page)['layout'][0].split(), words)
        # nor do blanks that a program puts far off make the text long
        fonts = b'<< ' + corpus.HELVETICA + b' >>'
        for apart in (b'(1) Tj 1 0 0 1 100000000 700 Tm (2) Tj', b'[(1) -99999999999 (2)] TJ'):
            laid = dates.pdf_texts(corpus.one_page(b'BT /F1 10 Tf 1 0 0 1 72 700 Tm ' + apart + b' ET', fonts))['layout'][0]
            self.assertEqual((laid.split(), len(laid) < 20_100), (['1', '2'], True))

    def test_a_column_that_parts_two_objects_parts_them_still(self):
        # R53-2: what pypdf's columns part stays parted. A blank put here counts for none of them: with it the columns had
        # asked for none before the date, a tenth of the type's size behind the side
        data = corpus.one_page(b'BT /F1 12.9 Tf 1 0 0 1 72 740 Tm (Clinic visits) Tj ET ' + b''.join(
            b'BT /F1 10 Tf 1 0 0 1 %d 700 Tm (%s) Tj ET ' % cell for cell in ((72, b'DOS'), (93, b'L'), (100, b'2/14/2026'))), self.even)
        self.assertEqual(dates.pdf_texts(data)['layout'][0].split(), ['Clinic', 'visits', 'DOS', 'L', '2/14/2026'])
        data = corpus.one_page(b'BT /F1 12.9 Tf 1 0 0 1 72 740 Tm (Clinic visits) Tj ET ' + b''.join(
            b'BT /F1 10 Tf 1 0 0 1 %g 700 Tm (%s) Tj ET ' % cell for cell in ((72, b'Rm 7'), (97.9, b'1'), (105, b'Left knee'))), self.even)
        self.assertEqual(dates.pdf_texts(data)['layout'][0].split(), ['Clinic', 'visits', 'Rm', '7', '1', 'Left', 'knee'])

    def test_a_line_of_which_nothing_is_judged_reads_as_pypdf_reads_it(self):
        # R53-2: two pieces of a text object, no single signs and no two numbers, any gap apart: half Arial's space too
        from pypdf import PdfReader
        lines = b''.join(b'BT /F1 10 Tf 1 0 0 1 72 %d Tm (Left) Tj 1 0 0 1 %.4f %d Tm (knee 11/14/2026) Tj ET ' % (y, 72 + 16.68 + gap, y)
                         for y, gap in zip(range(740, 300, -20), (0, .5, 1, 1.38, 1.39, 1.3904, 1.3906, 1.4, 2, 2.78, 4.17, 4.18, 6.95, 20)))
        page = PdfReader(io.BytesIO(corpus.one_page(lines, b'<< ' + corpus.HELVETICA + b' >>'))).pages[0]
        self.assertEqual(dates._layout_text(page)[0].split(), page.extract_text(extraction_mode='layout').split())
        # and turned text, and text of a font the page does not have, in the text object of a number are no part of its line
        for left_out in (b'0 1 -1 0 78 700 Tm (2/14/2026) Tj', b'/F9 10 Tf 1 0 0 1 78 700 Tm (2/14/2026) Tj'):
            with self.subTest(left_out):
                data = corpus.one_page(b'BT /F1 10 Tf 1 0 0 1 36 700 Tm (Room 1) Tj ' + left_out + b' ET', self.even)
                self.assertEqual(dates.pdf_texts(data)['layout'][0].split(), ['Room', '1'])

    def test_a_piece_close_behind_a_sign_shows_that_no_letter_is_spaced(self):
        # R53-2: where a font draws two signs closer a browser shows them apart, '11/14/2026' as '1' and '1/14/2026'. In a
        # row of cells of one sign each before it, their even gaps looked like letter spacing: 'L111/14/2026'
        for behind in (94, 93.5, 94.3):
            self.shown_in_turn(['L', '1', '11/14/2026'], [(72, 'L')], [(80, '1')], [(88, '1'), (behind, '1/14/2026')])
        self.shown_in_turn(['L', '1', '1', '1/14/2026'], [(72, 'L')], [(80, '1')], [(88, '1'), (94.9, '1/14/2026')])
        # nor does one that stands as far on as they do
        self.shown_in_turn(['L', '1', '1', '4/2026'], [(72, 'L')], [(80, '1')], [(88, '1')], [(96, '4/2026')])
        # and the room behind a longer piece is none between letters: a date, a count and a side, each in a cell of its own
        self.shown_in_turn(['11/14/2026', '1', 'L'], [(72, '11/14/2026')], [(134, '1')], [(142, 'L')])

    def test_letters_that_pypdf_s_columns_part_stay_parted(self):
        # R53-2: pypdf's columns are as wide as the page's mean sign, so beside a page of small print each sign of a large
        # line begins some columns behind the last. No rule tells every such line from a row of cells: it reads as before
        from pypdf import PdfReader
        print_ = b'BT /F1 4 Tf 1 0 0 1 72 500 Tm (%s) Tj ET ' % (b'Small print of the made up page. ' * 6)
        large = b''.join(b'BT /F1 40 Tf 1 0 0 1 %g 700 Tm (%s) Tj ET ' % (72 + 26 * at, sign.encode()) for at, sign in enumerate('12/14/2026'))
        page = PdfReader(io.BytesIO(corpus.one_page(print_ + large, self.even))).pages[0]
        laid, whole = dates._layout_text(page)
        self.assertEqual((laid.split('\n')[0].split(), whole), ([*'12/14/2026'], False))
        self.assertEqual(self.parted(laid), self.parted(page.extract_text(extraction_mode='layout')))

    def under_a_heading(self, *objects, size=10):
        """A page of one line under a heading whose signs are half as wide again: pypdf's columns are wider than the
        line's signs then, and part next to nothing of it. ``objects``: the (x, text) that each text object shows."""
        return corpus.one_page(b'BT /F1 14 Tf 1 0 0 1 72 720 Tm (Made up eye clinic, a page of notes) Tj ET ' + b''.join(
            b'BT /F1 10 Tf ' + b''.join(b'1 0 0 1 %g 700 Tm (%s) Tj ' % (x, text.encode()) for x, text in shown) + b'ET ' for shown in objects), self.even)

    def test_a_side_and_the_date_in_the_next_cell_are_apart(self):
        # R53-2: two text objects, each showing its signs one at a time. The room between a side and a month is none
        # between letters where the letters stand closer; release 5.2 read 'Knee LFeb 12, 2026' in both texts
        for room in (0, .5, 1):
            for cell in (1.5, 1.7, 2.2):
                with self.subTest(room=room, cell=cell):
                    data = self.under_a_heading(self.signs('Knee L', 72, room), self.signs('Feb 12, 2026', 72 + 6 * (6 + room) - room + cell, room))
                    self.assertEqual(dates.pdf_texts(data)['layout'][0].split('\n')[-1].split(), ['Knee', 'L', 'Feb', '12,', '2026'])
                    self.assertTrue(self.held('Feb 12, 2026', data))
        # one word that two objects show is one, where they stand as far apart as its letters
        for room in (1.6, 2, 2.8):
            self.shown_in_turn(['Knee'], self.signs('Kn', 72, room), self.signs('ee', 84 + 2 * room, room), alone=False)

    def test_cells_shown_alone_before_a_text_object_of_many_signs_are_cells(self):
        # R53-2: a line's scores, then a grade, a visit's number and a day, each a text object of one sign, and the month
        # and the year in one that shows its signs one at a time: '12 Feb 2026' is nowhere on it
        for month in (8, 30):
            with self.subTest(month=month):
                data = self.under_a_heading(*([sign] for sign in (*self.signs('5453', 72, 2), (150, '3'), (158, '1'), (166, '2'))),
                                            self.signs('Feb 2026', 172 + month, 2))
                self.assertEqual(dates.pdf_texts(data)['layout'][0].split('\n')[-1].split(), ['5453', '3', '1', '2', 'Feb', '2026'])
                self.assertFalse(self.held('12 Feb 2026', data))

    def test_what_may_be_letter_spacing_is_parted_by_pypdf_s_own_space(self):
        # R53-2: half of the space that pypdf counts there parts it, as under release 5.2, and not half of the narrower one
        # that counts for all else: a font gives no width for its space, or word spacing makes that wider
        from pypdf import PdfReader
        none = (b'<< /Font << /F1 << /Type /Font /Subtype /TrueType /BaseFont /AAAAAA+Made /FirstChar 47 /LastChar 57 /Widths [%s] '
                b'/Encoding /WinAnsiEncoding /FontDescriptor << /Type /FontDescriptor /FontName /AAAAAA+Made /Flags 32 '
                b'/FontBBox [0 -200 600 800] /MissingWidth 250 >> >> >> >>' % b' '.join([b'600'] * 11))
        for fonts, set_, room, whole in ((none, b'', 1.2, True), (none, b'', 1.6, False), (self.even, b'2 Tw ', 3.5, True),
                                         (self.even, b'', 3.5, False), (self.even, b'2 Tw ', 4.5, False)):
            with self.subTest(set=set_, room=room):
                data = corpus.one_page(b'BT /F1 10 Tf ' + set_ + b''.join(b'1 0 0 1 %g 700 Tm (%s) Tj ' % (x, sign.encode())
                                                                          for x, sign in self.signs('12/14/2026', 72, room)) + b'ET', fonts)
                laid = dates.pdf_texts(data)['layout'][0]
                self.assertEqual(self.parted(laid), self.parted(PdfReader(io.BytesIO(data)).pages[0].extract_text(extraction_mode='layout')))
                self.assertEqual([laid.split() == ['12/14/2026'], self.held('12/14/2026', data)], [whole] * 2)

    def test_a_cell_of_one_letter_beside_a_word_shown_sign_by_sign_is_apart(self):
        # R53-2: two gaps between letters are alike within .14 of the type's size. A side, .2 of it and more behind a word
        # that is not spaced, is a cell, though half of this font's space, .3, is more
        for room in (2, 2.5, 2.9):
            for spaced in (0, .3):
                word = self.signs('Knee', 72, spaced)
                self.shown_in_turn(['Knee', 'L', 'R', 'x'], [
                    *word, *((78 + 3 * (6 + spaced) + room + (6 + room) * at, sign) for at, sign in enumerate('LRx'))])

    def test_cells_that_share_a_line_with_spaced_letters_or_with_others(self):
        # R53-2, the fifth look: a browser's default table. A visit's number and a day, each a sign in a cell of its own, and
        # the month farther off, since the day of another row has two digits; and three even gaps between the row's scores
        for month in (8, 11.7, 30):
            for beside in ('5453', 'L342'):
                self.shown_in_turn([beside, '1', '2', 'Feb', '2026'], [
                    *self.signs(beside, 72, 2), (150, '1'), (158, '2'), (164 + month, 'Feb 2026')])
                self.shown_in_turn([beside, '1', '2', 'February', '2,', '2026'], [
                    *self.signs(beside, 72, 2), (150, '1'), (158, '2')], [(164 + month, 'February 2, 2026')], alone=False)
                # so are three signs before it; four are a number, its signs as far apart as the others of the line
                for before, words in (('312', '312'), ('4312', ['4312'])):
                    self.shown_in_turn([beside, *words, 'Feb', '2026'], [
                        *self.signs(beside, 72, 2), *self.signs(before, 166 - 8 * len(before), 2), (164 + month, 'Feb 2026')])
        # each sign an object of its own, and the date behind them another of many
        for month in (8, 30):
            self.each_alone(['5453', '1', '2/14/26'], self.signs('2/14/26', 164 + month, 2),
                            [*self.signs('5453', 72, 2), (150, '1')])
        # a label's last letter and a month's first are two cells', whose room is not one of the spaced letters'
        for room in (.5, 1.2, 1.6):
            for cell in (.5, 1, 1.4):
                label, start = self.signs('Date of service', 72, room), 72 + 15 * (6 + room) + cell
                self.shown_in_turn(['Date', 'of', 'service', 'Feb', '2,', '2026'], label, self.signs('Feb 2, 2026', start, room), alone=False)

    def test_what_q_saves_Q_gives_back(self):
        # R53-2: a heading spaced out between q and Q, as reportlab's saveState writes it. pypdf gave back the matrix and
        # the font alone: all that came after it kept its spacing, and the room's number ran into the date 20 points on
        for set_, room in itertools.product((b'', b'2 Tc', b'20 Tw', b'150 Tz', b'30 TL', b'7 Ts'), ('1', 'A')):
            with self.subTest(set_, room=room):
                data = corpus.one_page(
                    b'12 TL BT /F1 10 Tf 1 0 0 1 72 700 Tm (Exam) Tj ET q BT ' + set_ + b' /F1 10 Tf 1 0 0 1 72 740 Tm (Clinic) Tj ET Q '
                    b'BT /F1 10 Tf 1 0 0 1 102 700 Tm (room ) Tj (' + room.encode() + b') Tj T* (Seen by) Tj ET BT /F1 10 Tf '
                    b'1 0 0 1 150 700 Tm (2/14/2026) Tj ET BT /F1 10 Tf 1 0 0 1 200 688 Tm (a doctor) Tj ET', self.even)
                self.assertEqual([line.split() for line in dates.pdf_texts(data)['layout'][0].split('\n')],
                                 [['Clinic'], ['Exam', 'room', room, '2/14/2026'], ['Seen', 'by', 'a', 'doctor']])
                self.assertEqual([self.held(date, data) for date in (room + '2/14/2026', '2/14/2026')], [False, True])

    def test_a_font_with_a_code_table_of_its_own_is_not_measured(self):
        # R53-2: a PDF's built-in Japanese font: its codes are not the numbers its widths are listed by, so pypdf counts
        # every sign as wide as a full one. Moved on so far, the room's number stood where the date does: 12/14/2026
        def codes(words):
            return b'<' + words.encode('utf-16-be').hex().encode() + b'>'
        def line(encoding, date):
            font = (b'<< /Font << /F1 << /Type /Font /Subtype /Type0 /BaseFont /Made ' + encoding + b' /ToUnicode 5 0 R '
                    b'/DescendantFonts [<< /Type /Font /Subtype /CIDFontType0 /BaseFont /Made /CIDSystemInfo << /Registry (Adobe) '
                    b'/Ordering (Japan1) /Supplement 2 >> /DW 1000 /W [231 632 500] >>] >> >> >>')
            names = b'begincmap 1 begincodespacerange <0000> <FFFF> endcodespacerange 1 beginbfrange <0020> <007E> <0020> endbfrange endcmap'
            return corpus.one_page(b'BT /F1 10 Tf 1 0 0 1 72 700 Tm ' + codes('Room ') + b' Tj ' + codes('1') + b' Tj ET BT /F1 10 Tf '
                                   b'1 0 0 1 %d 700 Tm ' % date + codes('2/14/2026') + b' Tj ET', font,
                                   objects={5: corpus.stream(b'', names), 6: b'/UniJIS-UCS2-H', 7: b'/Identity-H'})
        for encoding in (b'/Encoding /UniJIS-UCS2-H', b'/Encoding 6 0 R'):  # half as wide: the 1 ends at 102, not at 132
            with self.subTest(encoding):
                self.assertEqual(dates.pdf_texts(line(encoding, 132))['layout'][0].split(), ['Room', '1', '2/14/2026'])
        for encoding in (b'/Encoding /Identity-H', b'/Encoding 7 0 R', b'/Encoding /Identity-V'):  # the codes its widths go by
            for date, words in ((132, ['Room', '12/14/2026']), (142, ['Room', '1', '2/14/2026'])):
                with self.subTest(encoding, date=date):
                    self.assertEqual(dates.pdf_texts(line(encoding, date))['layout'][0].split(), words)
        self.assertIn('/14/', dates.pdf_texts(line(b'', 142))['layout'][0].replace('\0', ''))  # named none: read all the same

    def test_a_piece_that_ends_beyond_every_number_leaves_its_line_laid_out(self):
        # R53-2: where its end is asked for only when a column wants blanks there, as pypdf asks for it
        far = b'1' + b'0' * 45
        data = corpus.one_page(
            b'q 1 0 0 1 72 700 cm ' + (far + b' 0 0 1 0 0 cm ') * 4 + b'BT /F1 ' + far + b' Tf ' + far + b' Tz ' + far +
            b' 0 0 1 0 0 Tm (Visit) Tj ET Q BT /F1 10 Tf 100 Tz 1 0 0 1 72 700 Tm (DOS 2/14/2026) Tj ET', b'<< ' + corpus.HELVETICA + b' >>')
        self.assertEqual(dates.pdf_texts(data)['layout'], ['VisitDOS 2/14/2026'])

    def test_a_move_straight_ahead_may_go_on_with_the_word(self):
        # R52-6: a text object that ends by moving to where its words end, and the next one that goes on there: one word,
        # as pypdf reads it, whichever operator showed its first part
        for shown in (b'(Cata) Tj', b'[(Ca) (ta)] TJ', b"(Cata) '", b'0 0 (Cata) "'):
            for move in (b'21.12 0 Td', b'21.12 0 TD', b''):
                with self.subTest(shown=shown, move=move):
                    data = self.kept_as_a_form(b'1 0 0 1 72 700 Tm ' + shown + b' ' + move,
                                               b'1 0 0 1 93.12 700 Tm (ract surgery) Tj')
                    self.assertTrue(self.held('Cataract surgery', data))

    def test_a_number_broken_behind_its_dash_at_a_line_s_end_is_one(self):
        # release 5.3 (R53-2): a browser breaks 12-14-2026 behind a dash in a narrow cell, or behind a slash, with no blank
        # there. The plain text joins it again; the laid-out text, whose lines hold other columns too, stays as it is
        def two_lines(first, second):
            return self.kept_as_a_form(b'1 0 0 1 72 700 Tm (%s) Tj' % first, b'1 0 0 1 72 688 Tm (%s) Tj' % second)
        for first, second, quote in ((b'DOS 12-', b'14-2026 Knee', '12-14-2026'), (b'DOS 12-14-', b'2026 Knee', 'DOS 12-14-2026 Knee'),
                                     (b'DOS 12/', b'14/2026', '12/14/2026'), (b'DOS 12/14/', b'2026', '12/14/2026'),
                                     (b'DOS 2026-', b'12-14 Knee', '2026-12-14'), (b'DOS 12-', b'14- 2026 Knee', '12-14- 2026')):
            with self.subTest(first=first):
                self.assertTrue(self.held(quote, two_lines(first, second)))
        # a date of three parts is whole: what ends in a dash before it is a muscle's grade in the row above
        for first, second, right, wrong in ((b'Hip 4+ 5-', b'12-26-2025 5 4+', '12-26-2025', '5-12-26'), (b'Hip 5-', b'12/26/2025', '12/26/2025', '5-12/26'),
                                            (b'Hip 5-', b'2025-12-26', '2025-12-26', '5-2025'), (b'Left 1/', b'2/14/2026', '2/14/2026', '1/2/14')):
            with self.subTest(first=first, second=second):
                data = two_lines(first, second)
                self.assertEqual([self.held(date, data) for date in (right, wrong)], [True, False])
        # and one that is broken itself is whole as well
        data = self.kept_as_a_form(*(b'1 0 0 1 72 %d Tm (%s) Tj' % (700 - 12 * at, line) for at, line in enumerate((b'Hip 5-', b'12-26-', b'2025 4+'))))
        self.assertEqual([self.held(date, data) for date in ('12-26-2025 4+', '5-12-26')], [True, False])
        # a month and a year alone: a number with no sign behind it ends its line, and so does a word with a dash
        for first, second, right, wrong in ((b'Room 1', b'12-2026 Knee', 'Room 1 12-2026 Knee', '112-2026'),
                                            (b'Knee-', b'12-2026 Hip', 'Knee- 12-2026 Hip', 'Knee-12-2026')):
            with self.subTest(first=first, second=second):
                data = two_lines(first, second)
                self.assertEqual([self.held(words, data) for words in (right, wrong)], [True, False])
        for first in (b'Room 1', b'Page 1 -', b'Visits 1,', b'Knee-', b'Hip /', b'Seen'):
            with self.subTest(first=first):
                data = two_lines(first, b'2/14/2026')
                self.assertEqual([self.held(date, data) for date in (first.decode() + ' 2/14/2026', '12/14/2026', '1-2/14/2026')],
                                 [True, False, False])
        page = corpus.one_page(b'BT /F1 10 Tf 1 0 0 1 72 700 Tm (Visits 12-) Tj 1 0 0 1 72 688 Tm (14-2026) Tj ET', b'<< ' + corpus.HELVETICA + b' >>')
        texts = dates.pdf_texts(page)
        self.assertEqual((texts['plain'][0].split(), texts['layout'][0].split()), (['Visits', '12-14-2026'], ['Visits', '12-', '14-2026']))
        # and however many lines of blanks follow a dash, they are read once: a hundredth of a second, not ten seconds
        blanks, started = '3-' + ' \n' * 20_000, time.process_time()
        for behind, read in (('Knee', blanks + 'Knee'), ('4-2026', '3-4-2026')):
            self.assertEqual(dates._plain_text(mock.Mock(extract_text=lambda: blanks + behind), True), read)
        self.assertLess(time.process_time() - started, 2)

    def test_the_plain_text_s_gap_counts_for_arial_s_only_where_the_laid_out_text_holds_the_words(self):
        # release 5.3 (R53-2): half of Courier's space is wider than the room between two cells of a tight table. Not in a
        # form or in turned text: the laid-out text holds neither, and letters spaced so far would read apart in both
        courier = b'<< /Font << /F1 << /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding /WinAnsiEncoding >> >> >>'
        row, date = b'[(1) -200 (2/14/2026)] TJ', b'[(1) -200 (2) -200 (/) -200 (1) -200 (4) -200 (/) -200 (2) -200 (0) -200 (2) -200 (6)] TJ'
        def plain(content):
            return dates.pdf_texts(corpus.one_page(content, courier, objects={5: corpus.stream(
                b'/Type /XObject /Subtype /Form /BBox [0 0 612 792] /Resources ' + courier, b'BT /F1 10 Tf 1 0 0 1 72 700 Tm ' + date + b' ET')}))
        self.assertEqual(plain(b'BT /F1 10 Tf 1 0 0 1 72 700 Tm ' + row + b' ET')['plain'][0].split(), ['1', '2/14/2026'])
        self.assertEqual(plain(b'BT /F1 10 Tf 0 1 -1 0 72 100 Tm ' + date + b' ET')['plain'][0].split(), ['12/14/2026'])
        in_form = dates.pdf_texts(corpus.one_page(b'q /Fm1 Do Q', b'<< /XObject << /Fm1 5 0 R >> ' + courier[3:], objects={5: corpus.stream(
            b'/Type /XObject /Subtype /Form /BBox [0 0 612 792] /Resources ' + courier, b'BT /F1 10 Tf 1 0 0 1 72 700 Tm ' + date + b' ET')}))
        self.assertEqual((in_form['plain'][0].split(), in_form['layout'][0].split()), (['12/14/2026'], []))

    def test_the_plain_text_is_pypdf_s_where_the_laid_out_text_parts_spaced_letters(self):
        # release 5.3 (R53-2): in typewriter type a space is .6 of the type's size, so pypdf's plain text parts nothing
        # that stands less than .285 of it apart, and its laid-out text parts what is an object of its own by columns: a
        # letter-spaced date reads whole in the plain text alone. With Arial's space counting there it read whole in none
        courier = b'<< /Font << /F1 << /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding /WinAnsiEncoding >> >> >>'
        def shown(*signs, whole=False):
            shown = b''.join((b'1 0 0 1 %g %g Tm (%s) Tj ' if whole else b'BT /F1 10 Tf 1 0 0 1 %g %g Tm (%s) Tj ET ') % (
                x, *(y or [700]), sign.encode()) for x, sign, *y in signs)
            return corpus.one_page(b'BT /F1 10 Tf ' + shown + b'ET' if whole else shown, courier)
        for room in (1.5, 2, 2.8):
            for words, date in (('12/14/2026', '12/14/2026'), ('DOS 12 FEB 2026', '12 FEB 2026')):
                with self.subTest(room=room, words=words):
                    data = shown(*self.signs(words, 72, room))
                    texts = dates.pdf_texts(data)
                    self.assertNotIn(date, dates.norm(texts['layout'][0]))  # the columns part it
                    self.assertTrue(self.held(date, data))
        # so there, and only there, the room between a number's cell and a date in one line counts as pypdf counts it
        cells = [(72, '1', 600), (80, '2/14/2026', 600)]
        self.assertEqual([self.held(date, shown(*cells)) for date in ('12/14/2026', '2/14/2026')], [False, True])
        self.assertEqual([self.held(date, shown(*self.signs('Seen', 72, 2), *cells)) for date in ('12/14/2026', '2/14/2026')], [True, True])
        # not where every sign is shown in one text object: the laid-out text holds the spaced letters whole
        self.assertEqual([self.held(date, shown(*self.signs('Seen', 72, 2), *cells, whole=True)) for date in ('12/14/2026', '2/14/2026')], [False, True])
        # type drawn half as wide has a space half as wide in the laid-out text, which parts such a date in one text object
        # too; in the plain text its space is as wide as ever
        squeezed = corpus.one_page(b'BT /F1 10 Tf 50 Tz ' + b''.join(b'1 0 0 1 %g 700 Tm (%s) Tj ' % (72 + 5 * at, sign.encode())
                                                                      for at, sign in enumerate('12/14/2026')) + b'ET', courier)
        texts = dates.pdf_texts(squeezed)
        self.assertEqual((texts['layout'][0].split(), texts['plain'][0].split()), ([*'12/14/2026'], ['12/14/2026']))
        # and a page that cannot be laid out has the plain text alone
        with mock.patch.object(dates, '_layout_text', side_effect=ValueError('synthetic')):
            texts = dates._read_pdf(shown(*cells))
        self.assertEqual((texts['layout'], texts['plain'][0].split()), ([None], ['12/14/2026']))

    def test_two_steps_ahead_are_each_measured_from_the_last(self):
        # R52-6: a step to where the label ends and another of three points: the value stands apart from it, as drawn
        from reportlab.pdfbase.pdfmetrics import stringWidth
        ends = b'%.2f 0 Td' % stringWidth('Date of Service', 'Helvetica', 10)
        for steps, apart in ((ends + b' 3 0 Td', True), (ends + b' 0 0 Td', False)):
            with self.subTest(steps=steps):
                data = self.kept_as_a_form(b'1 0 0 1 72 700 Tm (Date of Service) Tj ' + steps + b' (09/14/2026) Tj')
                self.assertEqual(self.held('Date of Service 09/14/2026', data), apart)

    def test_the_plain_text_is_pypdfs_own_but_for_the_breaks(self):
        # R52-6: what the read does otherwise changes where the words part, never a letter or its place in the text
        from pypdf import PdfReader
        hebrew = corpus.stream(b'', b'begincmap 1 begincodespacerange <00> <FF> endcodespacerange 2 beginbfchar '
                                    b'<41> <05D0> <42> <05D1> endbfchar endcmap')
        right_to_left = corpus.one_page(
            b'BT /F1 10 Tf 1 0 0 1 72 700 Tm (AB 09/14/2026 BA) Tj 0 -12 Td (seen AB) Tj T* ET BT 1 0 0 1 72 660 Tm (BAB) Tj ET',
            b'<< /Font << /F1 << /Type /Font /Subtype /Type1 /BaseFont /Helvetica /ToUnicode 5 0 R >> >> >>',
            objects={5: hebrew})
        self.assertIn('\u05d0', dates.pdf_texts(right_to_left)['plain'][0])
        for name, data in (('typed', corpus.typed(40)), ('a scan with hidden text', corpus.scan(ocr=40)),
                           ('a picture beside the text', corpus.letterhead()), ('columns', corpus.lab_columns()),
                           ('a note', b.note('Date of service: 09/14/2026', 'A 9 mm polyp was removed.', how='object')),
                           ('a form that cannot be read', corpus.unread_form('cut')),
                           ('a form among the text', corpus.unread_form('read')),
                           ('right to left', right_to_left)):
            with self.subTest(name):
                for page in PdfReader(io.BytesIO(data)).pages:
                    for narrow in (True, False):
                        self.assertEqual(re.sub(r'\s', '', dates._plain_text(page, narrow)), re.sub(r'\s', '', page.extract_text()))

    def test_pypdf_reads_so_for_the_date_stages_page_alone(self):
        # R52-6: the date stage's reader is put in pypdf's place for one page's read, and taken out again whatever happens;
        # so is all that the laid-out text is read with (R53-2)
        from pypdf import PageObject, PdfReader, _page
        from pypdf._text_extraction._layout_mode import _fixed_width_page
        own, page = _page.TextExtraction, PdfReader(io.BytesIO(b.note('DOS: 09/14/2026'))).pages[0]
        seen = []

        def read(_page_object):
            seen.append(_page.TextExtraction)
            raise ValueError('synthetic')
        self.assertIn('DOS: 09/14/2026', dates._plain_text(page, True))
        self.assertIs(_page.TextExtraction, own)
        with mock.patch.object(PageObject, 'extract_text', read), self.assertRaises(ValueError):
            dates._plain_text(page, True)
        self.assertTrue(len(seen) == 1 and seen[0] is not own and issubclass(seen[0], own))
        self.assertIs(_page.TextExtraction, own)
        tools = lambda: (_page._create_fonts, _fixed_width_page.TextStateManager, _fixed_width_page.bt_group, _page._layout_mode.fixed_width_page)
        own, seen = tools(), []

        def lay_out(_page_object, **_mode):
            seen.append(tools())
            raise ValueError('synthetic')
        self.assertIn('DOS: 09/14/2026', dates._layout_text(page)[0])
        self.assertEqual(tools(), own)
        with mock.patch.object(PageObject, 'extract_text', lay_out), self.assertRaises(ValueError):
            dates._layout_text(page)
        self.assertTrue(len(seen) == 1 and all(put is not held for put, held in zip(seen[0], own)) and issubclass(seen[0][1], own[1]))
        self.assertEqual(tools(), own)

    def test_the_web_never_imports_pypdf_or_the_sdk_at_import(self):
        source = open(dates.__file__, encoding='utf-8').read()
        head = source.split('\ndef ', 1)[0]
        self.assertNotIn('import pypdf', head)
        self.assertNotIn('from pypdf', head)
        self.assertNotIn('fable import client', head)


class RequestTests(SimpleTestCase):
    """D567: every read is Fable, the coder's own model, sent as the coder's own request - its model, its output limit,
    its effort (settings.CODING_EFFORT), its server-side fallbacks - with the read's own system and question. Pinned on
    each request's model field."""

    def document(self):
        from studio.fable import document as fable_document
        return fable_document._pdf_document('pdf', 'note.pdf', b.note('Operative report.'), 'a' * 64)

    def requests(self):
        document = self.document()
        a = {'answered': '2026-09-16', 'quote': 'Date of surgery: 09/16/2026'}
        bb = {'answered': '2026-10-14', 'words': 'Encounter Date: 10/14/2026', 'event': 'the post-operative visit',
              'this_encounter': True}
        return document, {'a': dates.build_read_request(document), 'b': dates.build_view_request(document),
                          'c': dates.build_referee_request(document, a, bb)}

    def test_each_read_is_the_coders_own_request_to_fable(self):
        document, requests = self.requests()
        for name, request in requests.items():
            with self.subTest(read=name):
                params = request.params
                self.assertEqual(params['model'], 'claude-fable-5-2')  # D567: never another model or vendor
                self.assertEqual(params['model'], fable_client.MODEL)
                self.assertEqual((params['max_tokens'], params['output_config'], params['betas'], params['fallbacks']),
                                 (fable_client.MAX_TOKENS, {'effort': settings.CODING_EFFORT}, list(fable_client.BETAS),
                                  fable_client.FALLBACKS))
                self.assertEqual(request.attempts, 1 + fable_client.fallback_attempts(fable_client.FALLBACKS))
                self.assertEqual(request.stored['model'], 'claude-fable-5-2')
                block = params['messages'][0]['content'][0]
                self.assertEqual((block['type'], block['source']['type'], block['source']['media_type']),
                                 ('document', 'base64', 'application/pdf'))  # the PDF itself, inline: no Files API
                self.assertEqual(block['source']['data'], document.block['source']['data'])
                self.assertNotIn('data', str(request.stored['messages'][0]['content'][0]['source']['data']))
        self.assertEqual(len({request.sha256 for request in requests.values()}), 3)

    def test_the_effort_is_the_coders_setting(self):
        with override_settings(CODING_EFFORT='medium'):
            _, requests = self.requests()
        self.assertEqual({request.params['output_config']['effort'] for request in requests.values()}, {'medium'})

    def test_read_a_asks_for_citations_and_b_and_c_read_the_pages_as_printed(self):
        _, requests = self.requests()
        blocks = {name: request.params['messages'][0]['content'][0] for name, request in requests.items()}
        self.assertEqual(blocks['a'].get('citations'), {'enabled': True})
        self.assertNotIn('citations', blocks['b'])
        self.assertNotIn('citations', blocks['c'])
        systems = {name: request.params['system'] for name, request in requests.items()}
        self.assertEqual(systems, {'a': dates.SYSTEM, 'b': dates.VIEWER_SYSTEM, 'c': dates.REFEREE_SYSTEM})
        questions = {name: request.params['messages'][0]['content'][1]['text'] for name, request in requests.items()}
        self.assertEqual((questions['a'], questions['b']), (dates.INSTRUCTION, dates.VIEWER_INSTRUCTION))
        for said in ('2026-09-16, from the words "Date of surgery: 09/16/2026"',
                     '2026-10-14, from the words "Encounter Date: 10/14/2026"', 'the post-operative visit'):
            self.assertIn(said, questions['c'])

    def test_the_referee_is_told_what_each_read_said_or_that_it_found_none(self):
        text = dates.referee_instruction({'answered': None}, {'answered': '2026-10-14', 'words': 'Seen 10/14/2026',
                                                              'event': 'a surgery', 'this_encounter': False})
        self.assertIn('Reading 1, from the note\'s text: found no date of service.', text)
        self.assertIn('It said that date belongs to: "a surgery", and that this is not the encounter the note documents.',
                      text)


class VerifyTests(SimpleTestCase):
    """Read A's guard (dates.verify): a real date, not in the future; the quote really is the document's text, as whole
    words; nothing else - no date form is read out of the quote (D568)."""

    def test_a_date_with_its_quote_in_the_api_s_citation_is_checked(self):
        got = checked({'date': '2026-09-14', 'quote': 'performed on 09/14/2026', 'page': 1},
                      cite='Operative report. Procedure performed on 09/14/2026.')
        self.assertEqual((got['checked'], got['date'], got['where'], got['page']), (True, '2026-09-14', 'citation', 1))

    def test_a_date_with_its_quote_in_the_pdf_s_own_text_is_checked(self):
        got = checked({'date': '2026-09-14', 'quote': 'Procedure  performed\non 09/14/2026', 'page': 3},
                      texts=texts_of('Cover page', 'Operative report. Procedure performed on 09/14/2026.'))
        self.assertEqual((got['checked'], got['where'], got['page'], got['answered']), (True, 'text', 2, '2026-09-14'))

    def test_each_refusal(self):
        page = 'Operative report. Procedure performed on 09/14/2026. DOB 01/02/1960.'
        for name, answer, reason in (
                ('no final JSON', 'the date is in the note', 'no_answer'),
                ('no date', {'date': None, 'quote': None, 'page': None}, 'no_date'),
                ('not a date', {'date': '2026-02-30', 'quote': 'performed on 09/14/2026'}, 'not_a_date'),
                ('another form', {'date': '09/14/2026', 'quote': 'performed on 09/14/2026'}, 'not_a_date'),
                ('the future', {'date': '2026-12-10', 'quote': 'performed on 09/14/2026'}, 'outside_window'),
                ('before 2000', {'date': '1999-12-31', 'quote': 'performed on 09/14/2026'}, 'outside_window'),
                ('no quote', {'date': '2026-09-14', 'quote': '  '}, 'no_quote'),
                ('a quote not in the note', {'date': '2026-09-14', 'quote': 'Procedure done 09/14/2026'},
                 'quote_not_found'),
                ('a quote too short to place', {'date': '2026-09-14', 'quote': '2026'}, 'quote_not_found'),
                ('a quote cut out of a longer date (F7)', {'date': '2020-09-14', 'quote': 'performed on 09/14/20'},
                 'quote_cut'),
                ('a quote cut out of a word', {'date': '2026-09-14', 'quote': 'rformed on 09/14/2026'}, 'quote_cut')):
            with self.subTest(name=name):
                got = checked(answer, page)
                self.assertEqual((got['checked'], got['reason'], got['date']), (False, reason, None))
        self.assertEqual(checked({'date': '2026-12-04', 'quote': 'performed on 12/04/2026'},
                                 'Procedure performed on 12/04/2026.')['checked'], True)  # tomorrow UTC: a day ahead

    def test_a_blank_beside_the_signs_of_a_date_says_nothing(self):
        # release 5.3 (R53-2): a page that gives the day, the month and the year a little room each
        for form in ('11/14/2026', '11 / 14 / 2026', '11/ 14/ 2026', '11 /14 /2026', '11-14-2026', '11 - 14 - 2026',
                     '2026 - 11 - 14', '2026-11-14', '11.14.2026', '11 . 14 . 2026'):
            sign, close = next(sign for sign in '/.-' if sign in form), form.replace(' ', '')
            for quote in {form, close, close.replace(sign, f' {sign} '), close.replace(sign, f'{sign} ')}:
                with self.subTest(form=form, quote=quote):
                    got = checked({'date': '2026-11-14', 'quote': f'DOS: {quote}'}, f'Visit 3 - 5\nDOS: {form} Clinic')
                    self.assertEqual((got['checked'], got['date']), (True, '2026-11-14'))
                    # a point behind a word, or before one, is none of the date's
                    got = checked({'date': '2026-11-14', 'quote': f'Dr. A. {quote}. Knee'}, f'Seen by Dr. A. {form}. Knee pain')
                    self.assertTrue(got['checked'], got)
        # on one side of a dash or a point it may part a count from a date: found as it is written, and no other way
        for form in ('11- 14- 2026', '11 -14 -2026', '11. 14. 2026', '11 .14 .2026', '2026- 11- 14'):
            for quote in {form, form.replace(' ', '')}:
                with self.subTest(form=form, quote=quote):
                    self.assertEqual(checked({'date': '2026-11-14', 'quote': quote}, f'DOS: {form} Clinic')['checked'], quote == form)
        # each slash by itself, and none that a word stands beside
        for form, quote in (('11/14 /2026', '11/14/2026'), ('11/ 14/2026', '11/14/2026'), ('11 /14/ 2026', '11/14/2026'),
                            ('hip/ 11/ 14/ 2026', 'hip/ 11/14/2026'), ('11/ 14/ 2026 /Dr. A', '11/14/2026 /Dr. A')):
            with self.subTest(form=form):
                self.assertTrue(checked({'date': '2026-11-14', 'quote': quote}, form)['checked'])
        for quote in ('- 11/14/2026', '11/14/2026 -', '3 - 11/14/2026 - 5'):
            with self.subTest(quote=quote):  # the words as they are written count first: a dash at a quote's end or start
                self.assertTrue(checked({'date': '2026-11-14', 'quote': quote}, 'Room 3 - 11/14/2026 - 5 pm')['checked'])
        for quote, text in (  # each states a date the text does not, or holds a part of one: no quote of it
                ('DOS: 11/14/20', 'DOS: 11 / 14 / 2026'), ('1/14/2026', 'DOS: 11 / 14 / 2026'), ('11/14/20', '11/ 14/ 2026'),
                ('10-4-09', '10- 4- 09/26/2011'), ('10-4-09', '10 - 4 - 09/26/2011'), ('10.4.09', '10 . 4 . 09.26.2011'),
                ('2-12-26', 'Post-op check 2 - 12-26-2026'), ('2-12-26', 'Post-op check 2- 12-26-2026'),
                ('2-12-2026', 'Injection 2 - 12-2026'), ('2-12-2026', 'Injection 2- 12-2026'), ('2-12-2026', 'Injection 2 -12-2026'),
                ('2/12/2026', 'Injection 2 / 12/2026'), ('11/14/20', '11/ 14/ 20-26'), ('11-14-20', '11- 14- 20-26'),
                ('3-11/14/2026', 'Room 3 - 11/14/2026'), ('2.12.2026', 'Item 2. 12.2026'),
                # a blank between two digits still parts them, and one beside a dash that a word stands before or behind counts
                ('11/14/2026', '1 1/14/2026'), ('11/14/2026', '11 / 1 4 / 2026'), ('11/14/2026', '11 . 14 . 2026'),
                ('visit -11/14/2026', 'visit - 11/14/2026'), ('11/14/2026- seen', '11/14/2026 - seen')):
            with self.subTest(quote=quote, text=text):
                got = checked({'date': '2026-11-14', 'quote': quote}, text)
                self.assertEqual((got['checked'], got['reason']), (False, 'quote_not_found'))
        # the parts of two dates, or of a date and a number, that stand side by side: a browser breaks a date behind its
        # dashes in a narrow column, or behind its slashes, and the laid-out text holds each line of the row by itself
        for wrong, right, text in (
                ('05-06-2025', '12-05-2025', '12-      01-\n05-      06-\n2025     2026'), ('12-05-25', '', '12-\n05-      25\n2026'),
                ('09-08-26', '', '09-      08-      26-year-old\n20-      15-\n2025     2026'), ('2.3.26', '', '1.\n2.\n3.\n26-year-old'),
                ('01/06/2025', '', '12/05/   01/06/\n2025     2026'), ('01/06/2025', '', '12/05/ 01/06/\n2025 2026'),
                ('12/05/26', '', '12/05/   26\n2025'), ('5/12/2026', '', '5   /   12   /   2026'), ('5-12-2026', '', '5   -   12   -   2026'),
                ('5/12/2026', '', '5\n/ 12 / 2026'), ('5-12-2026', '', '5 - 12 -\n2026')):
            for quote in {wrong, re.sub('([/.-])', r' \1 ', wrong), re.sub('([/.-])', r'\1 ', wrong)} - {dates.norm(text)}:
                with self.subTest(quote=quote, text=text):  # but for the words as the text itself holds them
                    as_written = dates.norm(quote) in dates.norm(text)
                    self.assertEqual(checked({'date': '2026-11-14', 'quote': quote}, text)['checked'], as_written)
        # and what is a part of a longer number with a blank beside its signs is none
        for quote, text in (('2-12-26', 'Injection 2 - 12 - 26 - 2026'), ('12-26-2026', 'Injection 2 - 12 - 26 - 2026'), ('11/14/2026', '3 / 11 / 14 / 2026'),
                            ('11/14/20', '11 / 14 / 20/26'), ('11/14/20', '11 / 14 / 20-26'), ('11.14.20', '11 . 14 . 20.26'), ('11.14.20', '11 . 14 . 20. 26'),
                            ('11-14-2026', '3- 11 - 14 - 2026'), ('11-14-2026', '3 -11 - 14 - 2026'), ('11/14/2026', '3-11 / 14 / 2026'), ('10-4-09', '10 - 4 - 09/26/2011')):
            with self.subTest(quote=quote, text=text):
                self.assertEqual(checked({'date': '2026-11-14', 'quote': quote}, text)['reason'], 'quote_not_found')
        # two blanks beside its signs are the date's own room still: letters spaced far apart, as jsPDF sets them
        for text in ('DOS: 11  / 14  / 2026', '11/  14/  2026', '11  -  14  -  2026'):
            with self.subTest(text=text):
                self.assertTrue(checked({'date': '2026-11-14', 'quote': re.sub(r'.*?(11.*)', r'\1', text).replace(' ', '')}, text)['checked'])
        # but another sign with a blank beside it leads to another number, and words are no part of one
        for quote, text in (('11/14/2026', 'Room 3 - 11 / 14 / 2026 - 5 pm'), ('11/14/2026', '1. 11/ 14/ 2026. 3 refills'), ('11/14/2026', 'Page 1 / Seen 11 / 14 / 2026'),
                            ('11-14-2026', 'Seen - 11 - 14 - 2026'), ('11/14/2026', 'Seen -11 / 14 / 2026'),
                            ('11-14-2026', 'Visit 3 / 11 - 14 - 2026 / 2'), ('DOS 11/14/2026 Knee', '3 / DOS 11 / 14 / 2026 Knee / 5'), ('11/14/2026', '11 / 14 / 2026/')):
            with self.subTest(quote=quote, text=text):
                self.assertTrue(checked({'date': '2026-11-14', 'quote': quote}, text)['checked'])
        # only words found cut as they are written are cut: of these the API's own passage of the document may still tell
        got = checked({'date': '2026-11-14', 'quote': '1/14/2026 seen'}, '11 / 14 / 2026 seen', cite='Visit 1/14/2026 seen')
        self.assertEqual((got['checked'], got['where']), (True, 'citation'))
        # and no page's text is read in another way before every page's is read as it is written
        got = checked({'date': '2026-11-14', 'quote': '11/14/2026'}, texts=texts_of('Printed 11 / 14 / 2026', 'Seen 11/14/2026'))
        self.assertEqual((got['checked'], got['page']), (True, 2))

    def test_a_blank_before_a_colon_or_a_comma_says_nothing(self):
        # R53-2: a form sets the colon of a label a little off it, and the quote may write it as the page or as a person does
        for shown, quotes in (('Date of service : 11/14/2026', ('Date of service: 11/14/2026', 'service : 11/14/2026', ': 11/14/2026')),
                              ('Seen (on 11/14/2026 ) , knee', ('(on 11/14/2026), knee', '11/14/2026 ) , knee', 'on 11/14/2026)')),
                              ('Date of service: 11/14/2026; knee', ('Date of service : 11/14/2026 ; knee',)),
                              ('Date of service:11/14/2026', ('Date of service: 11/14/2026', 'Date of service : 11/14/2026')),
                              # as it is written but for that blank, though the number goes on behind it
                              ('DOS : 11-14-2026 - 3 refills', ('DOS: 11-14-2026', 'DOS : 11-14-2026'))):
            for quote in quotes:
                with self.subTest(shown=shown, quote=quote):
                    self.assertTrue(checked({'date': '2026-11-14', 'quote': quote}, shown)['checked'])
        for quote, text in (('service 11/14/2026', 'service : 11/14/2026'), ('11/14/2026.', '11/14/2026 .')):
            self.assertEqual(checked({'date': '2026-11-14', 'quote': quote}, text)['reason'], 'quote_not_found', quote)

    def test_a_citation_never_makes_whole_what_the_note_s_own_text_shows_cut(self):
        page = 'Seen in clinic 09/14/2026 for knee pain.'
        got = checked({'date': '2020-09-14', 'quote': 'Seen in clinic 09/14/20'}, page, cite='Seen in clinic 09/14/20')
        self.assertEqual((got['checked'], got['reason']), (False, 'quote_cut'))
        # the same words found whole elsewhere in the note are whole there
        got = checked({'date': '2026-09-14', 'quote': 'clinic 09/14/2026'}, page)
        self.assertTrue(got['checked'], got)

    def test_a_citation_counts_only_as_the_api_s_passage_never_the_model_s_words(self):
        message = b.answer_message({'date': '2026-09-14', 'quote': 'performed on 09/14/2026'},
                                   before='The note says it was performed on 09/14/2026.')
        self.assertEqual(dates.cited_passages(message), [])
        got = dates.verify(dates.read_answer(message), message, texts_of('nothing like it'), today=TODAY)
        self.assertEqual(got['reason'], 'quote_not_found')

    def test_a_quote_in_any_written_form_is_checked_by_its_words_alone(self):
        # REFUTE-2's OC9 and WD-5: a right read in a form a date grammar never read was refused; no grammar now
        for form in ('14-Oct-2026', '14-OCT-2026', 'Oct-14-2026', '14OCT2026', '10.14.2026', '2026/10/14',
                     '14th October 2026', '14/10/2026', 'OCT 14,2026'):
            with self.subTest(form=form):
                got = checked({'date': '2026-10-14', 'quote': f'Date of Service: {form}'},
                              f'COLONOSCOPY REPORT\nDate of Service: {form}\nFindings: Normal colon.')
                self.assertEqual((got['checked'], got['date']), (True, '2026-10-14'))


class ViewTests(SimpleTestCase):
    """Read B's guard (dates.check_view): a real date, not in the future; its words found in the document's text, or
    the page it names - one of the document's - and where on it (D568)."""

    def test_words_found_in_the_text_place_it_there(self):
        got = viewed(view_answer('2026-10-14', 'Encounter Date: 10/14/2026', page=2, where='the header'),
                     'Encounter Date: 10/14/2026\nBody text.')
        self.assertEqual((got['checked'], got['date'], got['page'], got['where'], got['this_encounter']),
                         (True, '2026-10-14', 1, 'text', True))

    def test_words_the_text_does_not_hold_are_placed_by_the_page_and_where_on_it(self):
        # a scanned page, a Form XObject the layout text drops, a filled form field: what a person sees
        got = viewed(view_answer('2026-10-14', 'Seen 10/14/2026', page=1, where='the scanned visit note'), '')
        self.assertEqual((got['checked'], got['page'], got['where']), (True, 1, 'the scanned visit note'))
        for name, answer, reason in (
                ('no page', view_answer('2026-10-14', 'Seen 10/14/2026', page=None), 'no_place'),
                ('no where', view_answer('2026-10-14', 'Seen 10/14/2026', where=' '), 'no_place'),
                ('a page the document does not have', view_answer('2026-10-14', 'Seen 10/14/2026', page=3), 'no_place'),
                ('no words', view_answer('2026-10-14', ''), 'no_words'),
                ('no date', view_answer(None, None), 'no_date'),
                ('not a date', view_answer('2026-14-10', 'Seen 14/10/2026'), 'not_a_date'),
                ('the future', view_answer('2027-01-02', 'Seen 01/02/2027'), 'outside_window'),
                ('no JSON', 'it is the fourteenth', 'no_answer')):
            with self.subTest(name=name):
                got = viewed(answer, 'Body text only.')
                self.assertEqual((got['checked'], got['reason'], got['date']), (False, reason, None))

    def test_what_it_says_of_the_event_is_kept(self):
        got = viewed(view_answer('2026-09-16', 'Date of surgery: 09/16/2026', event='the right knee replacement',
                                 this_encounter=False), 'Date of surgery: 09/16/2026')
        self.assertEqual((got['checked'], got['event'], got['this_encounter']),
                         (True, 'the right knee replacement', False))
        got = viewed({**view_answer('2026-09-16', 'Date of surgery: 09/16/2026'), 'this_encounter': 'yes'},
                     'Date of surgery: 09/16/2026')
        self.assertIsNone(got['this_encounter'])  # only true or false is read as an answer


class RefereeTests(SimpleTestCase):
    def test_the_referees_answer_its_place_whether_it_is_sure_and_why(self):
        got = refereed_check({'date': '2026-10-14', 'words': 'Encounter Date: 10/14/2026', 'page': 1,
                              'where': 'the header', 'sure': True, 'reason': 'The header names the visit.'})
        self.assertEqual((got['checked'], got['date'], got['sure'], got['why']),
                         (True, '2026-10-14', True, 'The header names the visit.'))
        unsure = refereed_check({'date': '2026-10-14', 'words': 'Seen 10/14', 'page': 1, 'where': 'the body',
                                 'sure': 'probably', 'reason': ' ' * 3})
        self.assertEqual((unsure['checked'], unsure['sure'], unsure['why']), (True, False, None))
        none = refereed_check({'date': None, 'words': None, 'page': None, 'where': None, 'sure': False,
                               'reason': 'Two dates could each be it. ' * 40})
        self.assertEqual((none['checked'], none['reason'], len(none['why'])), (False, 'no_date', dates.WHY_CHARS))


def read_a(date, *, checked_=True, quote='DOS: x'):
    return {'checked': checked_, 'date': date if checked_ else None, 'answered': date, 'quote': quote, 'page': 1}


def read_b(date, *, checked_=True, this_encounter=True, words='Seen x'):
    return {'checked': checked_, 'date': date if checked_ else None, 'answered': date, 'words': words, 'page': 1,
            'this_encounter': this_encounter}


def read_c(date, *, sure=True, checked_=True):
    return {'checked': checked_, 'date': date if checked_ else None, 'answered': date, 'words': 'Seen y', 'page': 1,
            'sure': sure, 'why': 'Because.'}


class DecideTests(SimpleTestCase):
    """What becomes of a document: equality and the window, nothing else (D568)."""

    def test_a_and_b_agreeing_on_a_plausible_date_b_names_this_encounters_settle_it(self):
        self.assertEqual(dates.agreed(read_a('2026-10-14'), read_b('2026-10-14'), today=TODAY), '2026-10-14')
        for name, a, bb in (('different dates', read_a('2026-09-16'), read_b('2026-10-14')),
                            ('B names another event', read_a('2026-09-16'), read_b('2026-09-16', this_encounter=False)),
                            ('B says nothing of the event', read_a('2026-09-16'), read_b('2026-09-16', this_encounter=None)),
                            ('A not checked', read_a('2026-10-14', checked_=False), read_b('2026-10-14')),
                            ('B not checked', read_a('2026-10-14'), read_b('2026-10-14', checked_=False)),
                            ('older than the window', read_a('2024-11-26'), read_b('2024-11-26'))):
            with self.subTest(name=name):
                self.assertIsNone(dates.agreed(a, bb, today=TODAY))
        self.assertEqual(dates.plausible_window(TODAY), (dt.date(2024, 12, 3), dt.date(2026, 12, 4)))
        self.assertEqual(dates.agreed(read_a('2024-11-26'), read_b('2024-11-26'), today=TODAY,
                                      uploaded=dt.date(2025, 1, 2)), '2024-11-26')  # counted back from the upload

    def test_the_referee_settles_a_date_one_of_the_reads_gave_when_it_is_sure(self):
        a, bb = read_a('2026-09-16'), read_b('2026-10-14')
        self.assertEqual(dates.refereed(read_c('2026-10-14'), a, bb, today=TODAY), '2026-10-14')
        self.assertEqual(dates.refereed(read_c('2026-09-16'), a, bb, today=TODAY), '2026-09-16')
        unchecked_a = read_a('2026-10-14', checked_=False)
        self.assertEqual(dates.refereed(read_c('2026-10-14'), unchecked_a, read_b(None, checked_=False), today=TODAY),
                         '2026-10-14')  # a date A gave, its quote not found: the referee and A name it
        for name, c in (('unsure', read_c('2026-10-14', sure=False)), ('a third date', read_c('2026-10-15')),
                        ('its own guard failed', read_c('2026-10-14', checked_=False))):
            with self.subTest(name=name):
                self.assertIsNone(dates.refereed(c, a, bb, today=TODAY))
        self.assertIsNone(dates.refereed(read_c('2024-11-26'), read_a('2024-12-10'), read_b('2024-11-26'),
                                         today=TODAY))  # sure, but older than the window: a person, prefilled

    def test_what_a_person_is_offered(self):
        a, bb = read_a('2026-09-16', quote='Date of surgery: 09/16/2026'), read_b('2026-10-14', words='Seen 10/14/2026')
        offered = dates.offer(a, bb, read_c('2026-10-14', sure=False))
        self.assertEqual((offered['reason'], offered['suggested']['date'], offered['suggested']['read']),
                         ('unsure', '2026-10-14', 'c'))
        self.assertEqual(offered['found'], [{'date': '2026-09-16', 'quote': 'Date of surgery: 09/16/2026', 'read': 'a'}])
        offered = dates.offer(read_a('2024-11-26', quote='Seen: 11/26/2024'), read_b('2024-11-26', words='Seen: 11/26/2024'))
        self.assertEqual((offered['suggested']['date'], offered['suggested']['read'], offered['found']),
                         ('2024-11-26', 'ab', []))
        nothing = dates.offer({'checked': False, 'answered': None}, {'checked': False, 'answered': None})
        self.assertEqual(nothing, {'suggested': None, 'found': [], 'reason': 'no_date'})
        self.assertFalse(dates.any_date({'answered': None}, {'answered': None, 'not_made': 'busy'}))


class NoListTests(SimpleTestCase):
    """D568: no list of labels, words or date forms reads, settles, holds or flags a date - the strict labelled reader,
    its label lists and its date grammar are gone; the guards compare text and dates, nothing else."""

    def test_no_label_list_or_date_grammar_remains(self):
        for name in ('DOS_LABEL', 'OTHER_LABEL', 'DATE_AT', 'MONTHS', 'LOOSE_NUMERIC', 'YEARLESS', 'IN_WORDS',
                     'NUMERIC_DATE', 'EVIDENCE', 'service_date', 'strict_read', 'note_order', 'dates_in', 'decide',
                     'offers', 'another_event', 'loose_mentions'):
            with self.subTest(name=name):
                self.assertFalse(hasattr(dates, name))
        source = open(dates.__file__, encoding='utf-8').read()
        self.assertNotIn('re.compile', source)
        from studio import bulk
        self.assertNotIn('re.compile', open(bulk.__file__, encoding='utf-8').read())
