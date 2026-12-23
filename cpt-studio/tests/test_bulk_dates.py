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
import math
import re
from types import SimpleNamespace
from unittest import mock

from django.conf import settings
from django.test import SimpleTestCase, override_settings
from pypdf.generic import NameObject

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
                    self.assertEqual(dates.pdf_texts(data)['layout'][0].split(), ['1', '2/14/2026', 'Office', 'visit'])  # release 5.3
                    self.assertTrue(self.held('2/14/2026 Office visit', data))
                    self.assertFalse(self.held('12/14/2026 Office visit', data))
                    self.assertFalse(self.held('12/14/2026', data))
        # so do two numbers in a font that gives its space's width, a digit's in Courier (release 5.3, R53-2), and what
        # stands closer than .07 of the type's size goes on with the number
        for first, widths in ((47, digits), (32, [600] * 26)):
            for gap, words in ((60, ['12/14/2026']), (80, ['1', '2/14/2026']), (200, ['1', '2/14/2026'])):
                with self.subTest(first=first, gap=gap):
                    texts = dates.pdf_texts(cells(first, widths, 33, gap))
                    self.assertEqual([texts[text][0].split() for text in ('plain', 'layout')], [words + ['Office', 'visit']] * 2)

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
        for content, given, words in ((b'/F2 10 Tf <002F> Tj 7.1 0 Td ' + date, b'/DW 600', '/ 2/14/2026'),
                                      (b'/F2 10 Tf <002F> Tj 8.3 0 Td ' + date, b'/DW 600 /W [3 [500]]', '/2/14/2026'),
                                      (b'/F2 10 Tf <002F> Tj 8.5 0 Td ' + date, b'/DW 600 /W [3 [500]]', '/ 2/14/2026'),
                                      (b'(DOS:) Tj 25.5 0 Td (2/14/2026) Tj', b'/DW 600', 'DOS: 2/14/2026')):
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
        # and no more than thirty facts of each: past those Python keeps their names for every string anew, and a page of
        # 450,000 single signs ran out of the child's memory, its laid-out text with it
        from pypdf import PdfReader
        kept, meet = [], dates._numbers_meet
        with mock.patch.object(dates, '_numbers_meet', lambda strings, rows: (meet(strings, rows), kept.extend(strings))[0]):
            dates._layout_text(PdfReader(io.BytesIO(said(b'(12) Tj 14 0 Td (1) Tj 9 0 Td (2) Tj')[1])).pages[0])
        self.assertEqual((len(kept), max(len(vars(string)) for string in kept) <= 30), (3, True))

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
        # and the rise: ReportLab ends a paragraph on a raised sign with it on, and a later date's own mark, raised as
        # much in smaller type, stood as high as its date
        data = corpus.one_page(
            b'q BT /F1 10 Tf 1 0 0 1 72 740 Tm (27 kg/m) Tj /F1 8 Tf 5 Ts (2) Tj ET Q q BT /F1 9 Tf 1 0 0 1 72 700 Tm '
            b'(Seen 12/14/2026) Tj /F1 7 Tf 4.5 Ts (1) Tj ET Q', self.even)
        self.assertEqual([self.held(date, data) for date in ('12/14/2026', '12/14/20261')], [True, False])
        data = corpus.one_page(  # one set before q is on again behind Q
            b'BT /F1 9 Tf 1 0 0 1 72 700 Tm (Seen 12/14/2026) Tj 4.5 Ts ET q BT 0 Ts /F1 9 Tf 1 0 0 1 72 640 Tm (Knee) Tj ET Q '
            b'BT /F1 7 Tf 1 0 0 1 153 700 Tm (1) Tj ET', self.even)
        self.assertEqual([self.held(date, data) for date in ('12/14/2026', '12/14/20261')], [True, False])

    def test_a_font_with_a_code_table_of_its_own_is_not_measured(self):
        # R53-2: a PDF's built-in Japanese font: its codes are not the numbers its widths are listed by, so pypdf counts
        # every sign as wide as a full one. Moved on so far, the room's number stood where the date does: 12/14/2026
        def codes(words):
            return b'<' + words.encode('utf-16-be').hex().encode() + b'>'
        def line(encoding, date, *parts, room=b'%s Tj %s Tj' % (codes('Room '), codes('1')), font=b'/F1 10 Tf ', show=codes):
            at = [date + 5 * sum(map(len, parts[:n])) for n in range(len(parts))]  # each half as wide as it counts
            fonts = (b'<< /Font << ' + self.even[12:-6].replace(b'/F1', b'/F2') +
                    b' /F1 << /Type /Font /Subtype /Type0 /BaseFont /Made ' + encoding + b' /ToUnicode 5 0 R '
                    b'/DescendantFonts [<< /Type /Font /Subtype /CIDFontType0 /BaseFont /Made /CIDSystemInfo << /Registry (Adobe) '
                    b'/Ordering (Japan1) /Supplement 2 >> /DW 1000 /W [231 632 500] >>] >> >> >>')
            names = b'begincmap 1 begincodespacerange <0000> <FFFF> endcodespacerange 1 beginbfrange <0020> <007E> <0020> endbfrange endcmap'
            return corpus.one_page(b'BT /F1 10 Tf 1 0 0 1 72 700 Tm ' + room + b' ET BT ' + font
                                   + b''.join(b'1 0 0 1 %d 700 Tm ' % x + show(part) + b' Tj ' for x, part in zip(at, parts)) + b'ET', fonts,
                                   objects={5: corpus.stream(b'', names), 6: b'/UniJIS-UCS2-H', 7: b'/Identity-H'})
        for encoding in (b'/Encoding /UniJIS-UCS2-H', b'/Encoding 6 0 R'):  # half as wide: the 1 ends at 102, not at 132
            with self.subTest(encoding):
                self.assertEqual(dates.pdf_texts(line(encoding, 132, '2/14/2026'))['layout'][0].split(), ['Room', '1', '2/14/2026'])
                # nor is a gap beside it judged: a date in two parts, the second in another colour, is one
                self.assertTrue(self.held('12/14/2026', line(encoding, 152, '12/14/2', '026')))
                self.assertTrue(self.held('12/14/2026', line(encoding, 152, *'12/14/2026')))
                # and its blank, told of no width of its own, counts as in release 5.2: as wide as a full sign the label
                # would run into what stands to its right
                visit = line(encoding, 175, '2/14/2026', room=codes('Visit no. 1') + b' Tj')
                self.assertEqual(self.words_of(visit), [['Visit', 'no.', '1', '2/14/2026']] * 2)
                known = {'font': b'/F2 10 Tf ', 'show': lambda part: b'(%s)' % part.encode()}
                for data in (line(encoding, 110, '2/14/2026', room=b'/F2 10 Tf (Room 1) Tj'),  # nor before it, nor a height
                             line(encoding, 110, '2/14/2026', room=b'/F2 10 Tf (Room 1) Tj 1 0 0 1 60 1.5 cm'),
                             line(encoding, 110, '2/14/2026', room=codes('Room 1') + b' Tj', **known),  # nor behind it
                             line(encoding, 98, '2/14/2026')):  # nor where a string with no move before it ends
                    self.assertEqual(self.words_of(data), self.as_pypdf_reads(data))
        for encoding in (b'/Encoding /Identity-H', b'/Encoding 7 0 R', b'/Encoding /Identity-V'):  # the codes its widths go by
            for date, words in ((132, ['Room', '12/14/2026']), (142, ['Room', '1', '2/14/2026'])):
                with self.subTest(encoding, date=date):
                    self.assertEqual(dates.pdf_texts(line(encoding, date, '2/14/2026'))['layout'][0].split(), words)
        for data in (line(b'', 142, '2/14/2026'), line(b'', 152, '12/14/2', '026'),  # named none: as pypdf reads it
                     line(b'', 188, '2/14/2026', room=codes('Room 1') + b' Tj')):
            self.assertEqual(self.words_of(data), self.as_pypdf_reads(data))
            self.assertIn('/14/', ''.join(self.words_of(data)[0]).replace('\0', ''))

    def test_a_printers_pictures_of_signs_are_left_as_pypdf_reads_them(self):
        # R53-2: Windows' PostScript driver sends small type as pictures of its signs, and Ghostscript makes a Type 3 font
        # of them, whose size is a pixel's: every sign is 60 of that wide. Set right by a pixel, a date was cut in two
        def page(shown, scale=1, size=.12, first=32, wide=60):  # 60 pixels at .12 points, or the same signs in type of 12
            font = (b'<< /Font << ' + self.even[12:-6].replace(b'/F1', b'/F2') + b' /F1 << /Type /Font /Subtype /Type3 '
                    b'/FontBBox [0 0 60 80] /FontMatrix [%g 0 0 %g 0 0] /FirstChar %d /LastChar %d /Widths [%s] /ToUnicode 5 0 R '
                    b'/CharProcs << >> >> >> >>' % (scale, scale, first, first + 90, b' '.join([b'%d' % wide] * 91)))
            names = (b'begincmap 1 begincodespacerange <00> <FF> endcodespacerange 1 beginbfrange <%02X> <%02X> <0020> endbfrange '
                     b'endcmap' % (first, first + 90))
            shown = re.sub(rb'\((.*?)\)', lambda words: b'<%s>' % bytes(sign - 32 + first for sign in words[1]).hex().encode(), shown)
            return corpus.one_page(b'BT /F2 10 Tf /F1 %g Tf 1 0 0 1 72 700 Tm ' % size + shown + b' ET', font,
                                   objects={5: corpus.stream(b'', names)})
        for shown in (b'[(DOS: 12/14/20) -1000 (26)] TJ', b'[(DOS: 12/14/20) 1000 (26)] TJ', b'[(DOS: 1) -2000 (2/14/2026)] TJ',
                      b'(DOS: 12/14/20) Tj 93.6 .12 Td (26) Tj',  # a pixel up, or behind type whose size is known
                      b'/F2 12 Tf (DOS: 12/14/20) Tj /F1 .12 Tf 93.72 0 Td (26) Tj'):
            with self.subTest(shown):
                for first in (32, 1, 58)[:1 + 2 * (b'/F2' not in shown)]:  # such a font may number its signs from 1 on
                    data = page(shown, first=first)
                    self.assertEqual(self.words_of(data), self.as_pypdf_reads(data))
                    self.assertTrue(self.held('12/14/2026', data))
        coarse = page(b'[(DOS: 12/14/20) -1000 (26)] TJ', size=2, wide=3)  # 36 pixels to the inch
        self.assertEqual(self.words_of(coarse), self.as_pypdf_reads(coarse))
        self.assertTrue(self.held('12/14/2026', coarse))
        # the same signs in a font of the type's own size, as a browser and cairo write one: two numbers are two
        for first in (32, 1):
            data = page(b'[(1) -125 (2/14/2026)] TJ', .01, 12, first)
            self.assertEqual(self.as_pypdf_reads(data), [['12/14/2026']] * 2)
            self.assertEqual(self.words_of(data), [['1', '2/14/2026']] * 2)

    def test_a_piece_that_ends_beyond_every_number_leaves_its_line_laid_out(self):
        # R53-2: where its end is asked for only when a column wants blanks there, as pypdf asks for it
        far = b'1' + b'0' * 45
        data = corpus.one_page(
            b'q 1 0 0 1 72 700 cm ' + (far + b' 0 0 1 0 0 cm ') * 4 + b'BT /F1 ' + far + b' Tf ' + far + b' Tz ' + far +
            b' 0 0 1 0 0 Tm (Visit) Tj ET Q BT /F1 10 Tf 100 Tz 1 0 0 1 72 700 Tm (DOS 2/14/2026) Tj ET', b'<< ' + corpus.HELVETICA + b' >>')
        self.assertEqual(dates.pdf_texts(data)['layout'], ['VisitDOS 2/14/2026'])

    # release 5.3 (R53-2): a font whose every sign, a space too, is 600 thousandths of the type's size wide
    even = (b'<< /Font << /F1 << /Type /Font /Subtype /TrueType /BaseFont /Made /FirstChar 32 /LastChar 122 /Widths [%s] '
            b'/Encoding /WinAnsiEncoding >> >> >>' % b' '.join([b'600'] * 91))

    @staticmethod
    def signs(words, start, room, y=700):  # each sign by itself, 6 wide and ``room`` before the next; a blank is not drawn
        return [(start + (6 + room) * at, sign, y) for at, sign in enumerate(words) if sign != ' ']

    def page_of(self, *objects) -> bytes:
        """A page whose text objects each show their (x, text) or (x, text, y) one after another, in type of 10."""
        return corpus.one_page(b''.join(b'BT /F1 10 Tf ' + b''.join(
            b'1 0 0 1 %g %g Tm (%s) Tj ' % (x, *(y or [700]), text.encode()) for x, text, *y in shown) + b'ET '
            for shown in objects), self.even)

    @staticmethod
    def words_of(data) -> list:
        """The words of a page's two texts: as laid out, and plain."""
        texts = dates.pdf_texts(data)
        return [texts[text][0].split() for text in ('layout', 'plain')]

    @staticmethod
    def as_pypdf_reads(data) -> list:
        """The same two, with no two numbers parted that pypdf (as release 5.2 put it right) does not part."""
        from pypdf import PdfReader
        page = PdfReader(io.BytesIO(data)).pages[0]
        return [page.extract_text(extraction_mode='layout', layout_mode_space_vertically=False).split(), dates._plain_text(page, {}).split()]

    def test_two_numbers_that_meet_are_two_in_both_texts(self):
        # R53-2: a row's number and the date in the next cell. pypdf parts two pieces of text by half of the font's space,
        # and two text objects by the columns it counts for the page's mean sign: both wider than the room of a tight cell,
        # and the page read 12/14/2026, a date it never states, while the right one was refused
        def ways(first, second, gap):
            end = 72 + 6 * len(first)
            array = b'[(%s) %g (%s)] TJ ET' % (first.encode(), -100 * gap, second.encode())
            return (('an object each', self.page_of([(72, first)], [(end + gap, second)])),
                    ('one object', self.page_of([(72, first), (end + gap, second)])),
                    ('one array', corpus.one_page(b'BT /F1 10 Tf 1 0 0 1 72 700 Tm ' + array, self.even)),
                    ('type of 1', corpus.one_page(b'BT /F1 1 Tf 10 0 0 10 72 700 Tm ' + array, self.even)))

        for first, second in (('1', '2/14/2026'), ('Room 31', '2/14/2026'), ('L 1', '2 Feb 2026'), ('2/14/2026', '1st')):
            for gap in (.8, 1.2, 2, 3, 4.9, 5.1, 9, -5.2):  # the last: drawn over the end of the first
                for way, data in ways(first, second, gap):
                    with self.subTest(way, first=first, gap=gap):
                        self.assertEqual(self.words_of(data), [[*first.split(), *second.split()]] * 2)
                        self.assertEqual([self.held(words, data) for words in (f'{first} {second}', first[-1] + second)], [True, False])
            for gap in (-4.8, -1, 0, .4, .69):  # no wider than a font itself sets two digits apart: one number
                for way, data in ways(first, second, gap):
                    with self.subTest(way, first=first, gap=gap):
                        self.assertEqual(self.words_of(data), [(first + second).split()] * 2)
        # in type drawn half as wide the same gap is twice as wide
        for gap, words in ((.3, ['12/14/2026']), (.4, ['1', '2/14/2026'])):
            data = corpus.one_page(b'BT /F1 10 Tf 50 Tz 1 0 0 1 72 700 Tm (1) Tj 1 0 0 1 %g 700 Tm (2/14/2026) Tj ET' % (75 + gap), self.even)
            self.assertEqual(self.words_of(data), [words] * 2, gap)
        # whatever digit the second begins with
        numbers = [f'{n}{(n + 1) % 10}' for n in range(10)] + ['04']
        self.assertEqual(self.words_of(self.page_of([(72 + 13 * at, number) for at, number in enumerate(numbers)])), [numbers] * 2)

    def test_a_number_whose_signs_are_spaced_is_read_as_pypdf_reads_it(self):
        # R53-2: programs show letter-spaced text one sign at a time: a browser in a text object of its own, cairo in one
        # that holds longer strings too, jsPDF each sign in one. The room between two of its digits parts no numbers
        for room in (.8, 1.2, 1.6, 2, 2.9, 3.1, 4.9):
            for words in ('12/14/2026', 'Seen 14 Feb 2026', '12.14.26', '2026-12-14'):
                signs, label = self.signs(words, 110, room), (66, 'DOS:')
                for way, objects in (('a browser', ([label], signs)), ('cairo', ([label, *signs],)),
                                     ('jsPDF', ([label], *([sign] for sign in signs)))):
                    with self.subTest(way, room=room, words=words):
                        data = self.page_of(*objects)
                        self.assertEqual(self.words_of(data), self.as_pypdf_reads(data))
                        self.assertTrue(way == 'jsPDF' or room > 3 or self.held(words.replace('Seen ', ''), data))
        # a font draws the two signs of an 11 closer: by as much as the letters are spaced, and they are one string then
        for words in ('11/14/2011', '2011-11-12', '20261114', '12.11.2011', 'Nov 11, 2011'):
            signs, x = [], 110
            for sign in re.findall('1+|[^1]', words):
                signs.append((x, sign))
                x += 6 * len(sign) + .8
            with self.subTest('an 11 in one string', words=words):
                data = self.page_of([(66, 'DOS:'), *signs])
                self.assertEqual(self.words_of(data), self.as_pypdf_reads(data))
                self.assertTrue(self.held(words, data))
        # but an 11, or another cell of two digits, beside a date or a two-figure year in one string is a cell, in the same
        # text object or in one of its own; and so is an 11 that stands further off than the signs before it
        for objects in ([[(110, '2/14/2026')], [(165, '11')], [(178, '4')]], [[(110, '11')], [(123, '2/14/2026')]],
                        *([[(110, '2/14/20'), (153, cell), (166, '99213')]] for cell in ('11', '22', '26')),
                        [[(110, '99213')], [(141.2, '1')], [(148.4, '4 February')], [(214.4, '2026')]],
                        [[(110, '1'), (116.8, '/'), (123.6, '14'), (136.4, '/'), (143.2, '2'), (150, '0'), (157.1, '11')]]):
            with self.subTest('two cells', objects=objects):
                data = self.page_of(*objects)
                words = [''.join(sign for _, sign in shown[:-1]) if len(shown) == 7 else ' '.join(sign for _, sign in shown)
                         for shown in objects] + [shown[-1][1] for shown in objects if len(shown) == 7]
                self.assertEqual(self.words_of(data), [' '.join(words).split()] * 2)
        # an 11 alone counts as one digit there: a 22 is two, though each part of its date has a box as far from the next
        data = self.page_of(*([(x, part)] for x, part in ((110, '1'), (116.8, '22'), (129.6, '/'), (136.4, '2'), (143.2, '/'),
                                                          (150, '2026'))))
        self.assertEqual(self.words_of(data), [['1', '22/2/2026']] * 2)
        # behind an object that has no line of its own, on its side or empty, each sign still is in one by itself
        for before in (b'0 1 -1 0 40 300 Tm (CLINIC COPY)', b'1 0 0 1 72 760 Tm ()'):
            data = corpus.one_page(b'BT /F1 10 Tf ' + before + b' Tj ET ' + b''.join(
                b'BT /F1 10 Tf 1 0 0 1 %g %g Tm (%s) Tj ET ' % (x, y, sign.encode()) for x, sign, y in self.signs('12/14/2026', 110, 1.2)),
                self.even)
            self.assertEqual(self.words_of(data), self.as_pypdf_reads(data))
            self.assertTrue(self.held('12/14/2026', data))
        # cairo ends a text object at each line it draws: of a date with a line under each sign the last one is shown with
        # the words that follow, and the first of a day, or its second, with the blank behind it
        for words, rest in (('12/14/2026', 'seen'), ('14 Feb 2026', 'seen')):
            for room in (.8, 1.2):
                signs = [[(x, sign + ' '), (x + 12 + 2 * room, '')] if words[at + 1:at + 2] == ' ' else [(x, sign)]
                         for at, (x, sign) in enumerate((110 + (6 + room) * at, sign) for at, sign in enumerate(words)) if sign != ' ']
                signs[-1].append((signs[-1][0][0] + 12 + room, rest))
                with self.subTest('cairo, a line under each sign', words=words, room=room):
                    data = self.page_of([(66, 'DOS:')], *signs)
                    self.assertEqual(self.words_of(data), self.as_pypdf_reads(data))
                    self.assertTrue(self.held(words, data))
        # a browser breaks a line between two of its letters: the day alone in an object, its signs as far apart
        for day in ('12', '19'):
            data = self.page_of([(66, 'Seen on')], self.signs(day, 130, 2), self.signs('February 2026', 66, 2, 688))
            self.assertEqual([self.held(words, data) for words in (f'{day} February 2026', f'{day[1:]} February 2026')], [True, False])

    def test_what_tells_a_spaced_number_from_two_cells(self):
        # R53-2: two digits, each a string by itself: the signs of one spaced day, or a visit's number and a day
        def laid(*objects):
            return self.words_of(self.page_of(*objects))[0]

        def day(room):
            return [(72, '1'), (78 + room, '2'), (120, 'Feb 2026')]

        def cells(room):  # in two text objects, each of which shows more
            return [day(room)[0], (72, 'Knee', 600)], day(room)[1:]
        one, two = ['12', 'Feb', '2026'], ['1', '2', 'Feb', '2026']
        # in one text object, whatever longer strings that shows too (cairo puts all of a page's text in one), or each in
        # an object of its own (jsPDF): pypdf's own reading stands, however near to each other or far apart
        for room in (.8, 1.2, 2, 2.9, 3.1, 20):
            for objects in ([day(room)], [day(room)[:2], day(room)[2:]], [[sign] for sign in day(room)]):
                with self.subTest(room=room, objects=len(objects)):
                    data = self.page_of(*objects)
                    self.assertEqual(self.words_of(data), self.as_pypdf_reads(data))
                    self.assertTrue(room > 3 or self.held('12 Feb 2026', data))
        # so too where they are drawn back over each other: a font whose stated widths are too large, put right by moves
        for back in (-3, -5.2):
            data = self.page_of([(66, 'Seen')], self.signs('12/14/2026', 100, back))
            self.assertEqual([self.held(words, data) for words in ('12/14/2026', '2/14/2026')], [True, False])
        # in two objects one of which shows more: cells
        for objects in (cells(2), (day(2)[:1], day(2)[1:]), (cells(2)[0], day(2)[1:2], day(2)[2:])):
            self.assertEqual([word for word in laid(*objects) if word != 'Knee'], two)
        self.assertEqual(laid([(72, '1'), (72, 'Knee', 600)], [(72.8, '2'), (120, 'Feb 2026')])[:2], ['1', '2'])
        # but for two gaps between letters on one line, anywhere on the page, as wide as theirs or up to a tenth of the
        # type's size wider
        for room, words in ((.95, two), (1.05, one), (2, one), (2.25, one), (2.35, two)):
            for y in (700, 640):
                with self.subTest(room=room, y=y):
                    self.assertEqual(laid(self.signs('See', 300, 2, y), *cells(room))[:len(words)], words)
        self.assertEqual(laid(self.signs('Se', 300, 2, 640), *cells(2))[:4], two)  # one gap alone tells nothing
        self.assertEqual(laid(self.signs('Se', 300, 2, 640), self.signs('Se', 300, 2, 620), *cells(2))[:4], two)
        self.assertEqual(laid([(300, 'S', 640), (308, 'e', 640), (314.5, 'e', 640), (322.5, 'n', 640)], *cells(2))[:3], one)
        for room in (2, 2.9):  # nor do two that are not alike
            self.assertEqual(laid([(300, 'S', 640), (309, 'e', 640), (317, 'e', 640)], *cells(room))[:4], two)
        self.assertEqual(laid(self.signs('See', 72, 2.9, 760), self.signs('See', 72, 1, 640), *cells(2.9))[1:4], one)
        self.assertEqual(laid(self.signs('See', 300, 2, 640), [(66, ' 1'), (72, 'Knee', 600)], [(80, '2 '), (120, 'Feb 2026')])[:3], one)
        self.assertEqual(laid(self.signs('4/7/25', 300, 2, 640), *cells(2))[:4], two)  # nor do gaps beside digits
        for row in ([(300, 'Knee', 640), (326, 'L', 640), (350, 'Hip', 640), (370, 'R', 640)],  # nor behind words, nor before them
                    [(300, 'L', 640), (308, 'Knee', 640), (350, 'R', 640), (358, 'Hip', 640)]):
            self.assertEqual(laid(row, *cells(2))[:4], two)
        for row in ([(300, '4 ', 640), (314, 'L', 640), (330, '4 ', 640), (344, 'R', 640)],  # nor where a blank goes with the digit
                    [(300, 'L', 640), (308, ' 4', 640), (330, 'R', 640), (338, ' 4', 640)]):
            self.assertEqual(laid(row, *cells(2))[:4], two)
        # and letters each in an object that shows others too tell nothing: cells
        cell = lambda x, sign, *more: [(x, sign, 640), *more]
        self.assertEqual(laid(cell(300, 'L', (300, 'Knee', 600)), cell(308, 'R'), cell(316, 'L'), *cells(2))[:4], two)
        self.assertEqual(laid(cell(300, 'L'), cell(308, 'R'), cell(316, 'L', (316, 'Knee', 600)), *cells(2))[:4], two)
        self.assertEqual(laid(cell(300, 'L'), cell(308, 'R'), cell(316, 'L'), *cells(2))[:3], one)
        # they tell of two single signs in any two text objects: a digit in bold among spaced letters
        data = self.page_of(self.signs('Seen 5/17/202', 72, 2), [(175.6, '6'), (300, 'Knee')])
        self.assertEqual(self.words_of(data)[1], ['Seen', '5/17/2026', 'Knee'])
        # a single sign behind a longer string of its own object too: cairo puts a spaced day's first digit there, and
        # nothing else on the page may be spaced
        for rest in (self.signs('9 October 2026', 122, 1), [(121, '9'), *self.signs('October 2026', 66, 2, 688)], [(121, '9'), (133, 'October 2026')]):
            data = self.page_of([(66, 'Seen on 1'), *rest])
            self.assertEqual([self.held(words, data) for words in ('19 October 2026', '9 October 2026')], [True, False])
        visit = [(72, 'Visit 3'), (116, '4'), (150, 'Knee')]
        self.assertEqual(self.words_of(self.page_of(visit)), self.as_pypdf_reads(self.page_of(visit)))
        data = self.page_of(self.signs('See', 300, 2, 640), visit[:1], visit[1:])  # but not behind one of another object
        self.assertEqual([self.held(words, data) for words in ('Visit 3 4', 'Visit 34')], [True, False])
        # of no longer string at all
        self.assertEqual(laid(self.signs('See', 300, 2, 640), [(72, '1'), (80, '2/14/2026')])[:2], ['1', '2/14/2026'])

    def test_two_digits_at_two_heights_are_two_numbers(self):
        # R53-2: a footnote's number, raised or lowered right behind a date or before one, ran into its year or its month
        for up, small in ((3.5, 6), (-1.5, 6), (1.1, 10), (-1.1, 10)):
            rise = b'(12/14/2026) Tj /F1 %g Tf %g Ts (1) Tj 0 Ts /F1 10 Tf ( seen) Tj ET' % (small, up)
            place = b'(12/14/2026) Tj /F1 %g Tf 1 0 0 1 132 %g Tm (1) Tj ET' % (small, 700 + up)
            each = b'(12/14/2026) Tj ET BT /F1 %g Tf 1 0 0 1 132 %g Tm (1) Tj ET' % (small, 700 + up)
            for shown in (rise, place, each):
                with self.subTest(shown):
                    data = corpus.one_page(b'BT /F1 10 Tf 1 0 0 1 72 700 Tm ' + shown, self.even)
                    self.assertEqual([self.held(words, data) for words in ('12/14/2026', '12/14/20261')], [True, False])
            data = corpus.one_page(b'BT /F1 %g Tf 1 0 0 1 %g %g Tm (1) Tj ET BT /F1 10 Tf 1 0 0 1 72 700 Tm (2/14/2026) Tj ET'
                                   % (small, 72 - .6 * small, 700 + up), self.even)
            self.assertEqual([self.held(words, data) for words in ('2/14/2026', '12/14/2026')], [True, False])
            signs = b''.join(b'(%c) Tj ' % sign for sign in b'12/14/2026')  # letter spacing or not
            data = corpus.one_page(b'BT /F1 10 Tf 1 0 0 1 72 700 Tm %s/F1 %g Tf %g Ts (1) Tj ET' % (signs, small, up), self.even)
            self.assertEqual([self.held(words, data) for words in ('12/14/2026', '12/14/20261')], [True, False])
        # a tenth of the second one's size: a small 1 so little off the line belongs to no date before it, and is left to
        # pypdf before one. No gap is measured in type of no size
        for first, second, up, words in (((10, 72, '12/14/2026'), (6, 132, '1'), .8, ['12/14/2026', '1']),
                                         ((6, 72, '1'), (10, 75.6, '2/14/2026'), .8, ['12/14/2026']),
                                         ((10, 72, '12/14/2026'), (0, 132, '1'), 0, ['12/14/20261'])):
            data = corpus.one_page(b''.join(b'BT /F1 %g Tf 1 0 0 1 %g %g Tm (%s) Tj ET ' % (size, x, y, text.encode())
                                            for (size, x, text), y in ((first, 700), (second, 700 + up))), self.even)
            with self.subTest(words):
                self.assertEqual(self.words_of(data)[0], words)
        # no more than a tenth of the type's size, however the page measures it, upside down too: one line, one number
        for size, scale in ((10, b'1 0 0 1'), (1, b'10 0 0 10'), (1, b'10 0 0 -10'), (20, b'1 0 0 1'), (2, b'10 0 0 10')):
            for up, whole in ((0, True), (.09, True), (-.09, True), (.11, False), (-.11, False)):
                with self.subTest(size=size, scale=scale, up=up):
                    high = size if scale == b'1 0 0 1' else 10 * size  # in points
                    data = corpus.one_page(b'BT /F1 %g Tf %s 72 700 Tm (12/14/20) Tj %s %g %g Tm (26) Tj ET' % (
                        size, scale, scale, 72 + 4.8 * high, 700 + up * high), self.even)
                    self.assertEqual(self.held('12/14/2026', data), whole)
        # across the line they stand on, which may slant, as a stamp or a scan's hidden words do
        for degrees in (-6, -2, .5, 3, 8):
            along, up = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))

            def line(*shown):  # (how far along it, how far above it, text)
                return corpus.one_page(b'BT /F1 10 Tf ' + b' '.join(b'%.4f %.4f %.4f %.4f %.3f %.3f Tm (%s) Tj' % (
                    along, up, -up, along, 72 + at * along - rise * up, 400 + at * up + rise * along, text.encode())
                    for at, rise, text in shown) + b' ET', self.even)
            for shown, words, wrong in (([(0, 0, '12/1'), (24, 0, '4/2026')], '12/14/2026', '4/2026'),
                                        ([(0, 0, '12/14/2026'), (60, 2, '1')], '12/14/2026', '12/14/20261'),
                                        ([(0, 0, 'Visit 1'), (44, 0, '2/14/2026')], '2/14/2026', '12/14/2026')):
                with self.subTest(degrees=degrees, shown=shown):
                    self.assertEqual([self.held(each, line(*shown)) for each in (words, wrong)], [True, False])

    def test_a_date_on_a_curve_reads_as_pypdf_reads_it(self):
        # R53-2: each sign of a round stamp is turned against the one before it, and how the two stand nobody can tell
        def ring(words, start, size, each):  # clockwise on a circle of 40, from ``start`` degrees on, 6 to a sign
            for at in range(0, len(words), size):
                turn = math.radians(start) + at * 6 / 40
                yield b'BT /F1 10 Tf ' * (each or not at) + b'%.4f %.4f %.4f %.4f %.3f %.3f Tm (%s) Tj ' % (
                    math.cos(turn), -math.sin(turn), math.sin(turn), math.cos(turn), 200 + 40 * math.sin(turn),
                    600 + 40 * math.cos(turn), words[at:at + size].encode()) + b'ET ' * (each or at + size >= len(words))
        for start, size, each in itertools.product((-80, -30, 20, 100, 190), (1, 2), (True, False)):
            for words, date in (('RECEIVED 14 Feb 2026', '14 Feb 2026'), ('SEEN 12/14/2026 DR HALE', '12/14/2026')):
                with self.subTest(start=start, size=size, each=each, words=words):
                    data = corpus.one_page(b''.join(ring(words, start, size, each)), self.even)
                    self.assertEqual(self.words_of(data), self.as_pypdf_reads(data))
                    self.assertTrue((start, size) != (-30, 1) or self.held(date, data))
        # all around: the date crosses the left end, and what stands level before it is a number at the right end
        data = corpus.one_page(b''.join(ring('1SEEN BY DR HALE FOR 14 Feb 2026', 84, 1, False)), self.even)
        self.assertEqual(self.words_of(data), self.as_pypdf_reads(data))

    def test_two_strings_turned_by_more_than_a_degree_are_left_as_pypdf_reads_them(self):
        # R53-2: a scan's words lie a little unlike each other, and a sign on a curve more; however large the type is drawn
        def two(turn, scale):
            along, up = math.cos(math.radians(turn)) * scale, math.sin(math.radians(turn)) * scale
            return corpus.one_page(b'BT /F1 %g Tf %g 0 0 %g 72 700 Tm (1) Tj %.6f %.6f %.6f %.6f 80 700 Tm (2/14/2026) Tj ET' % (
                10 / scale, scale, scale, along, up, -up, along), self.even)
        for turn, scale in itertools.product((-.8, -.4, .4, .8), (.1, 1, 10)):
            with self.subTest(turn=turn, scale=scale):
                self.assertEqual([self.held(date, two(turn, scale)) for date in ('2/14/2026', '12/14/2026')], [True, False])
        for turn, scale in itertools.product((-5, -2, 2, 5), (.1, 1, 10)):
            with self.subTest(turn=turn, scale=scale):
                self.assertEqual(self.words_of(two(turn, scale)), self.as_pypdf_reads(two(turn, scale)))
                self.assertEqual(self.words_of(two(turn, scale))[1], ['12/14/2026'])

    def test_a_number_shown_first_that_does_not_stand_first(self):
        # R53-2: a browser shows what floats to the right before the line's own text, and a title before the small line
        # close under it: the plain text joined the last digit of the one to the first of the other
        for first, second in (((400, 'Page 1'), (72, '2/14/2026')), ((400, 'Page 1', 704), (72, '2/14/2026')),
                              ((72, 'Visit 1', 705), (114, '2/14/2026'))):
            for objects in ([[first], [second]], [[first, second]], [[first], [second, (72, 'Date', 690)]]):
                with self.subTest(objects):
                    data = self.page_of(*objects)
                    self.assertEqual([self.held(words, data) for words in ('2/14/2026', '12/14/2026')], [True, False])
        data = self.page_of([(72, 'Date')], [(72, 'Visit 1', 705)], [(114, '2/14/2026')])  # two lines, laid out
        self.assertEqual([self.held(words, data) for words in ('2/14/2026', '12/14/2026')], [True, False])
        # the plain text alone: laid out, a year shown after them stands behind its own day
        data = self.page_of([(72, '12/14/')], [(400, 'Page 1')], [(108, '2026'), (134, '3 cm')])
        self.assertEqual(self.words_of(data), [['12/14/2026', '3', 'cm', 'Page', '1'], ['12/14/', 'Page', '1', '2026', '3', 'cm']])
        # two numbers alone, and no turned text, which the laid-out one does not hold
        for objects in (([(400, 'Page')], [(72, '2/14/2026')]), ([(400, '1')], [(72, 'Seen')])):
            data = self.page_of(*objects)
            self.assertEqual(self.words_of(data)[1], self.as_pypdf_reads(data)[1])
        data = corpus.one_page(b'BT /F1 10 Tf 1 0 0 1 300 700 Tm (Seen) Tj 0 1 -1 0 72 400 Tm (12/1) Tj 0 1 -1 0 72 424 Tm (4/2026) Tj ET', self.even)
        self.assertTrue(self.held('12/14/2026', data))
        # but a date's own first digit that is shown last, at its place, is a part of it
        for gap in (0, .5):
            data = self.page_of([(72, 'Seen')], [(108, '2/14/2026')], [(102 - gap, '1')])
            self.assertEqual([self.held(words, data) for words in ('12/14/2026', '2/14/2026')], [True, False])
        # but not one that stands behind the date, shown first in the same text object
        for gap in (1, 4, 30):
            data = self.page_of([(126 + gap, '1'), (72, '2/14/2026')])
            self.assertEqual([self.held(words, data) for words in ('2/14/2026', '12/14/2026')], [True, False])
        # and one that is shown first and goes on in the next string is none of those
        data = self.page_of([(400, 'Page 1')], [(72, '1'), (78, '2/14/2026')])
        self.assertEqual(self.words_of(data)[1], ['Page', '1', '12/14/2026'])

    def test_what_stands_beside_a_spaced_date(self):
        # R53-2: as near to it as its signs to each other, one digit reads as pypdf reads it; else it is a cell, and so are two
        for number, x in (('1', 72), ('Room 1', 72), ('Room 31', 72)):
            end = x + 6 * len(number)
            for gap in (1.6, 2, 2.15, 2.4):
                if (number, gap) == ('1', 1.6):
                    continue  # a sign itself, and up to a tenth narrower: as one of the date's
                words = [number + '2/14/2026'] if number != 'Room 31' and 2 <= gap < 2.2 else [number, '2/14/2026']
                with self.subTest(number=number, gap=gap):
                    data = self.page_of([(x, number)], self.signs('2/14/2026', end + gap, 2))
                    self.assertEqual(self.words_of(data)[0], ' '.join(words).split())
        for gap, words in ((2, ['2/14/2026', 'seen']), (2.4, ['2/14/202', '6', 'seen'])):
            data = self.page_of([*self.signs('2/14/202', 72, 2), (134 + gap, '6 seen')])
            self.assertEqual(self.words_of(data)[0], words)
        # a date each of whose signs is an object of its own: as far off as they are from each other, what stands beside it
        # there may be its first sign (cairo joins that to the words before it); else it is a cell
        data = self.page_of(*([sign, (sign[0] + 6, '')] for sign in [(110, '1')] + self.signs('2/14/2026', 117.5, 1)))  # an empty string is no sign
        self.assertEqual(self.words_of(data), [['12/14/2026']] * 2)
        for gap, words in ((2, ['Room', '312/14/2026']), (2.6, ['Room', '3', '12/14/2026'])):
            data = self.page_of([(72, 'Room 3')], *([sign] for sign in self.signs('12/14/2026', 108 + gap, 2)))
            self.assertEqual(self.words_of(data)[1], words)

    def test_signs_set_apart_by_a_box_or_a_line_are_one_number(self):
        # R53-2: a form's digits with a box, a tile or a line for each. The program ends its text object at each of them,
        # and joins what has no room of its own to the sign before it or behind it (cairo, so Firefox)
        def drawn(*parts):  # (the room before a string, the string), each an object of its own
            objects, x = [], 72
            for room, text in parts:
                objects.append([(x + room, text)])
                x += room + 6 * len(text)
            return self.page_of(*objects)
        for parts, date in (
                (((0, 'DOS 1'), (1, '4'), (1, '/1'), (1, '1'), (1, '/2'), (1, '0'), (1, '2'), (1, '6'), (1, ' seen')), '14/11/2026'),  # room behind each digit
                (((0, 'DOS '), (1, '1'), (1, '2/'), (1, '1'), (1, '1/'), (1, '2'), (1, '0'), (1, '2'), (1, '6 seen')), '12/11/2026'),  # before each
                (((0, 'DOS '), (1, '1'), (2, '2'), (1, '/'), (1, '1'), (2, '1'), (1, '/'), (1, '2'), (2, '0'), (2, '2'), (2, '6'),
                  (1, ' seen')), '12/11/2026'),  # both
                (((0, 'DOS:'), (1, '1'), (1, '2 Feb '), (1, '2'), (1, '0'), (1, '2'), (1, '6 seen')), '12 Feb 2026'),
                (((0, 'On 1'), (1, '2'), (1, ' Feb 2'), (1, '0'), (1, '2'), (1, '6'), (1, '.')), '12 Feb 2026'),
                (((0, '1'), (1, '2 Feb '), (1, '2'), (1, '0'), (1, '2'), (1, '6')), '12 Feb 2026'),
                (((0, 'On 1'), (1, '2'), (1, '-Feb-2'), (1, '0'), (1, '2'), (1, '6')), '12-Feb-2026'),
                (((0, 'DOS 1'), (1, '2/1'), (1, '/2026 seen')), '12/1/2026'),
                (((0, 'DOS:'), (1, '1'), (1, '2 Feb '), (1, '2'), (1, '0'), (1, '2'), (1, '6 seen again since 2019')), '12 Feb 2026')):
            with self.subTest(parts=[text for _, text in parts]):
                data = drawn(*parts)
                self.assertEqual([self.held(words, data) for words in (date, date[1:])], [True, False])
                self.assertEqual(self.words_of(data), self.as_pypdf_reads(data))
        # and so are two digits whose gap is like the one beside it, on either side: as wide, half as wide or twice; else not
        for before, gap, after, one in ((1, 1, 1, True), (.2, 1.6, 1.6, True), (1.6, 1.6, .2, True), (2, 1, .2, True), (.2, 1, 2, True),
                                        (1, 2, .2, True), (.2, 2, 1, True), (1.4, 1, 1.4, False), (.4, 1.5, .4, False), (0, .9, 0, False)):
            with self.subTest(before=before, gap=gap, after=after):
                data = drawn((0, 'DOS:'), (before, '1'), (gap, '2/'), (after, '14/2026'))
                self.assertEqual(self.words_of(data) == self.as_pypdf_reads(data), one)
                self.assertTrue(one or [self.held(words, data) for words in ('2/14/2026', '12/14/2026')] == [True, False])

    def test_the_cells_of_a_tight_row_are_no_boxes(self):
        # R53-2: however evenly they stand: a string that shows a whole date is a cell, and so is one that shows two digits of
        # its number. A digit behind a date in the same text object may still be a spaced sign of it: left to pypdf
        def row(cells, room):
            parts, x = [], 72
            for cell in cells.split('|'):
                parts.append((x, cell))
                x += 6 * len(cell) + room
            return parts
        for cells, two in (('1|2/14/2026|$40', '1 2/14/2026'), ('1|2/14/2026|-', '1 2/14/2026'), ('3|1|2/14/2026', '1 2/14/2026'),
                           ('No.|1|2/14/2026|99213', '1 2/14/2026 9'), ('4|3|1|2/14/2026|99213', '1 2/14/2026 9'),
                           ('-|1|4 Feb 2026|99213', '1 4 Feb 2026 9'), ('-|1|2 September 2026|-', '1 2 September 2026'),
                           ('-|1|2/4/26|-', '1 2/4/26'), ('-|1|2/14|-', '1 2/14'), ('-|1|20|-', '1 20'), ('1|4|2/14/2026|Knee', '4 2/14/2026'),
                           ('Lee|31|2/14/2026|$40', '31 2/14/2026'), ('Room 1|4|2/14/2026|x', '4 2/14/2026')):
            for room in (.8, 1, 2, 4):
                parts = row(cells, room)
                for way, data in (('an object each', self.page_of(*([part] for part in parts))), ('one object', self.page_of(parts))):
                    with self.subTest(way, cells=cells, room=room):
                        self.assertEqual([two in ' '.join(text) for text in self.words_of(data)], [True, True])
        for cells, two in (('1|2/14/2026|3|Knee', '2026 3'), ('-|12|3|-', '12 3'), ('Room 1|4|2/14/2026|x', 'Room 1 4 2/')):
            with self.subTest('an object each', cells=cells):
                data = self.page_of(*([part] for part in row(cells, 1)))
                self.assertEqual([two in ' '.join(text) for text in self.words_of(data)], [True, True])
        # and what one text object sets apart says nothing of a gap that lies between two
        data = self.page_of([(72, 'L'), (79, '1')], [(86, '2 Feb')])
        self.assertEqual(['1 2 Feb' in ' '.join(text) for text in self.words_of(data)], [True, True])

    def test_no_more_of_a_line_is_gone_through_than_stands_beside_two_digits(self):
        # R53-2: one of 100,000 digits took 42 seconds of the 45 that a whole file has, when the rest of it was copied for each
        from pypdf import PdfReader
        taken, meet = [], dates._numbers_meet

        class Line(list):
            def __getitem__(self, key):
                part = super().__getitem__(key)
                taken.append(len(part) if isinstance(key, slice) else 1)
                return part
        with mock.patch.object(dates, '_numbers_meet', lambda strings, rows: meet(strings, [Line(row) for row in rows])):
            dates._layout_text(PdfReader(io.BytesIO(self.page_of(self.signs('12' * 400, 72, 1)))).pages[0])
        self.assertTrue(800 < sum(taken) < 20 * 800, sum(taken))

    def test_a_line_is_judged_from_left_to_right_and_the_plain_text_by_what_is_shown(self):
        # R53-2: a program shows a line's parts in any turn, a browser a header's left and right part first
        for objects in ([[(72, 'Visit 1')], [(400, 'Dr. A')], [(116, '2/14/2026')]], [[(400, 'Dr. A'), (116, '2/14/2026'), (72, 'Visit 1')]]):
            data = self.page_of(*objects)
            self.assertEqual(self.words_of(data), [['Visit', '1', '2/14/2026', 'Dr.', 'A'], self.as_pypdf_reads(data)[1]])
        # and the plain text knows each string by its place among those the page itself shows: a form's are none of them,
        # nor is an empty one, a blank that pypdf puts in for a number of an array, or an operator with no string
        row = b'BT /F1 10 Tf 1 0 0 1 72 640 Tm (1) Tj 1 0 0 1 79 640 Tm (2/14/2026) Tj ET'
        form = {5: corpus.stream(b'/Type /XObject /Subtype /Form /BBox [0 0 612 792] /Resources ' + self.even,
                                 b'BT /F1 10 Tf 1 0 0 1 72 700 Tm (Room 7) Tj 1 0 0 1 108 700 Tm (2/14/2026) Tj ET')}
        for before in (b'', b'q /Fm1 Do Q ', b'BT /F1 10 Tf 1 0 0 1 72 720 Tm [(Knee) -900 (pain)] TJ () Tj T* [() (x)] TJ ET ',
                       b"BT /F1 10 Tf 12 TL 1 0 0 1 72 732 Tm (Knee) ' 0 0 (pain) \" ET ", b'BT /F1 10 Tf Tj 5 Tj [5] TJ ET '):
            with self.subTest(before=before):
                data = corpus.one_page(before + row, b'<< /XObject << /Fm1 5 0 R >> ' + self.even[3:], objects=form)
                self.assertEqual([words[-2:] for words in self.words_of(data)], [['1', '2/14/2026']] * 2)
                self.assertEqual(self.held('Room 72/14/2026', data), b'Do' in before)  # a form is read as pypdf reads it
        # an empty string between the two is no sign of the line, nor is a blank that stands on another line
        data = corpus.one_page(b'BT /F1 10 Tf 1 0 0 1 72 640 Tm (1) Tj () Tj 1 0 0 1 79 640 Tm (2/14/2026) Tj ET', self.even)
        self.assertEqual(self.words_of(data), [['1', '2/14/2026']] * 2)
        self.assertEqual(self.words_of(self.page_of([(72, '1'), (72, ' ', 640), (72, 'Knee', 600)], [(79, '2/14/2026')]))[0],
                         ['1', '2/14/2026', 'Knee'])
        # one shown outside a text object, which the plain text reads and the laid-out one does not: no number is parted
        data = corpus.one_page(b'BT /F1 10 Tf 1 0 0 1 66 640 Tm ET (4) Tj ' + row, self.even)
        self.assertEqual(self.words_of(data), [['1', '2/14/2026'], self.as_pypdf_reads(data)[1]])

    def test_a_page_that_cannot_be_laid_out_is_told_of_no_numbers(self):
        # R53-2: the numbers that meet on the page before are none of its own
        from pypdf import PdfReader, PdfWriter
        out, buffer = PdfWriter(), io.BytesIO()
        for _ in range(2):
            out.append(io.BytesIO(self.page_of([(72, '1'), (79, '2/14/2026')])))
        out.write(buffer)
        meets = dates._layout_text(PdfReader(buffer).pages[0])
        with mock.patch.object(dates, '_layout_text', side_effect=[meets, ValueError('no lines')]):
            read = dates._read_pdf(buffer.getvalue())
        self.assertEqual((read['layout'], read['plain']), (['1 2/14/2026', None], ['1 2/14/2026', '12/14/2026']))

    def test_all_else_reads_as_pypdf_reads_it(self):
        # R53-2: a line that begins a little in, a word drawn as two objects, a piece so far to the right that pypdf stops at
        # 10,000 blanks, type of no width, which has no columns, turned text and text of a font the page does not have; a
        # blank put between two numbers counts for none of the columns, and what else stands in their piece of text is put
        # together as pypdf puts it: a gap of exactly half a space none, one in type drawn ten times as large in its own measure
        from pypdf import PdfReader

        def lines(*objects, scale=b''):
            page = PdfReader(io.BytesIO(corpus.one_page(b''.join(b'BT /F1 10 Tf ' + scale + b''.join(
                b'1 0 0 1 %g %g Tm (%s) Tj ' % (x, *(y or [700]), text.encode()) for x, text, *y in shown) + b'ET ' for shown in objects), self.even))).pages[0]
            return dates._layout_text(page), page.extract_text(extraction_mode='layout', layout_mode_space_vertically=False)
        for name, objects, scale in (
                ('a word in two', [[(72, 'A')], [(75.5, 'D', 690)], [(72, 'CATA', 680), (72, ' ', 640), (72, 'Hip', 600)],
                                   [(96, 'RACT', 680)], [(72, 'B', 660)], [(60000, 'C', 660)]], b''),
                ('no width', [[(72, 'POL')], [(90, 'YP')]], b'0 Tz '), ('spaced words', [self.signs('Knee pain', 72, 2)], b''),
                ('a letter before a date', [[(72, 'L')], [(80, '2/14/2026')]], b''), ('and beside it', [[(72, 'L'), (80, '2/14/2026')]], b'')):
            with self.subTest(name):
                read, own = lines(*objects, scale=scale)
                self.assertEqual(read, (own, {}))
        for left_out in (b'0 1 -1 0 78 700 Tm (2/14/2026) Tj', b'/F9 10 Tf 1 0 0 1 78 700 Tm (2/14/2026) Tj'):
            with self.subTest(left_out):
                data = corpus.one_page(b'BT /F1 10 Tf 1 0 0 1 36 700 Tm (Room 1) Tj ' + left_out + b' ET', self.even)
                self.assertEqual(dates.pdf_texts(data)['layout'][0].split(), ['Room', '1'])
        heading = b'BT /F1 12.9 Tf 1 0 0 1 72 740 Tm (Clinic visits) Tj ET '
        row = b''.join(b'BT /F1 10 Tf 1 0 0 1 %g 700 Tm (%s) Tj ET ' % cell for cell in ((72, b'Rm 1'), (97, b'7'), (107, b'Left')))
        self.assertEqual(dates.pdf_texts(corpus.one_page(heading + row, self.even))['layout'][0].split(), ['Clinic', 'visits', 'Rm', '1', '7', 'Left'])
        for x in (72.1, 72.3, 74.9, 108.8):
            (read, meets), own = lines([(x, '1'), (x + 7, '2/'), (x + 22, '14'), (x + 40, 'seen'), (x + 90000, 'far')])
            self.assertEqual((read.replace('1 2/14', '12/14'), list(meets)), (own, [1]), x)
        data = corpus.one_page(b'BT /F1 1 Tf 10 0 0 10 72 700 Tm [(1) -100 (2/) -300 (14/2026) -900 (seen)] TJ 0 Tz (no) Tj 20 0 Td (more) Tj ET', self.even)
        self.assertEqual(dates._layout_text(PdfReader(io.BytesIO(data)).pages[0])[0].split()[:2], ['1', '2/14/2026'])

    def test_a_font_of_one_byte_codes_keeps_its_space(self):
        # R53-2: only in a font of two-byte codes is a space known to be as wide as every sign the font does not name
        fonts = {name: SimpleNamespace(sub_type=kind, space_char=' ', character_widths=widths) for name, kind, widths in (
            ('a', 'Type0', {}), ('b', 'TrueType', {'1': 500}), ('c', 'Type0', {' ': 250}))}
        named = dict.fromkeys(fonts, {'/Encoding': NameObject('/Identity-H')})
        self.assertEqual(dates._spaceless(fonts, named), [fonts['a'], fonts['b']])
        self.assertEqual([font.space_char for font in fonts.values()], ['', ' ', ' '])

    def test_a_move_straight_ahead_may_go_on_with_the_word(self):
        # R52-6: a text object that ends by moving to where its words end, and the next one that goes on there: one word,
        # as pypdf reads it, whichever operator showed its first part
        for shown in (b'(Cata) Tj', b'[(Ca) (ta)] TJ', b"(Cata) '", b'0 0 (Cata) "'):
            for move in (b'21.12 0 Td', b'21.12 0 TD', b''):
                with self.subTest(shown=shown, move=move):
                    data = self.kept_as_a_form(b'1 0 0 1 72 700 Tm ' + shown + b' ' + move,
                                               b'1 0 0 1 93.12 700 Tm (ract surgery) Tj')
                    self.assertTrue(self.held('Cataract surgery', data))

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
                    self.assertEqual(re.sub(r'\s', '', dates._plain_text(page, {})), re.sub(r'\s', '', page.extract_text()))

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
        self.assertIn('DOS: 09/14/2026', dates._plain_text(page, {}))
        self.assertIs(_page.TextExtraction, own)
        with mock.patch.object(PageObject, 'extract_text', read), self.assertRaises(ValueError):
            dates._plain_text(page, {})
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
