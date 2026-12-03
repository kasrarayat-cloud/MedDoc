"""The bulk upload's date of service (studio.dates): the strict labelled reader - the acc2 runner's, reused, with its
refuted cases carried over word for word (K-1-0 to K-1-4 and their mirrors, from /home/claude/cpt-acc2-20261201/tools/
tests/test_keyreader.py and test_keyrepair.py) and this release's changes (the encounter and visit labels, the
plausible window back two years from the upload, the page bound, and D555's holds: another event's label, another
labelled field's date, a column of dates, a year split after its century) - the PDF's text read by pypdf in a bounded
child, the AI read's request and its check (verify: verbatim, whole date tokens, the note's own order, words beside
the date), and what becomes of a document (decide: settled only when the two reads agree; else what a person is
offered, never a refused reading). Synthetic PDFs drawn with reportlab; nothing is sent."""
import datetime as dt
from unittest import mock

from django.test import SimpleTestCase

from studio import bounded, dates
from studio.fable import client as fable_client
from tests.support import bulk as b

TODAY = dt.date(2026, 12, 3)


def read(rows, how='cells'):
    """The date the strict reader gives a drawn PDF, or its reason: the real text read (the bounded child) and reader."""
    got = dates.strict_read(dates.pdf_texts(b.draw(rows, how)), today=TODAY)
    return got['date'] or got['reason']


def on_text(text):
    got = dates.service_date([text], today=TODAY)
    return got['date'] or got['reason']


class StrictReaderTests(SimpleTestCase):
    """acc2's reader, as refuted, through this module (every case below is acc2's own, its dates kept in the window)."""

    PLANS = [
        ('read', ['Operative report', 'Patient DOB: 01/02/1960', 'DOS: 09/14/2026'], '2026-09-14'),
        ('next line', ['Date of Service:', '9/14/2026'], '2026-09-14'),
        ('two labels, one date', ['Procedure date: September 14, 2026', 'Date of service: 2026-09-14'], '2026-09-14'),
        ('a later page', ['Page one.', '\f', 'Date of surgery: 14 Sept 2026'], '2026-09-14'),
        ('no label', ['Operative report', 'Admitted 09/13/2026', 'DOB: 01/02/1960'], 'no_label'),
        ('a label, no date', ['Date of service: see the schedule'], 'label_without_date'),
        ('two dates', ['DOS: 09/14/2026', 'Procedure date: 09/15/2026'], 'several_dates'),
        ('a range', ['DOS: 09/14/2026 - 09/15/2026'], 'several_dates'),
        ('no such day', ['DOS: 09/31/2026'], 'invalid_date'),
    ]

    def test_each_plan_through_the_real_text_read_and_the_reader(self):
        for name, texts, expected in self.PLANS:
            with self.subTest(name=name):
                self.assertEqual(read(b.lines(*texts)), expected)

    def test_the_pattern_on_text(self):
        for text, date, form in (('DOS: 2026-09-14', '2026-09-14', 'iso'), ('D.O.S. 09-14-2026', '2026-09-14', 'us_4'),
                                 ('Date of procedure: 9/14/26', '2026-09-14', 'us_2'),
                                 ('Service date - Sep. 14th, 2026', '2026-09-14', 'month_name'),
                                 ('Operation date: 14 September 2026', '2026-09-14', 'day_month'),
                                 ('Date of Service (DOS): 09/14/2026', '2026-09-14', 'us_4')):
            with self.subTest(text=text):
                got = dates.service_date([text], today=TODAY)
                self.assertEqual((got['date'], got['form']), (date, form))
        for text in ('Dose: 09/14/2026', 'Date: 09/14/2026', 'Signed 09/14/2026', 'Date of birth: 09/14/2026',
                     'Encounter 09/14/2026', 'Visit 09/14/2026'):
            with self.subTest(text=text):
                self.assertEqual(on_text(text), 'no_label')
        self.assertEqual(on_text('Date of service:\n09/14/2026'), '2026-09-14')
        self.assertEqual(on_text('Date of service:\n\n09/14/2026'), 'label_without_date')

    HEADER_TABLES = {
        'a report date first': [[(72, 'Report Date'), (200, 'Surgeon'), (340, 'DOS')],
                                [(72, '10/02/2026'), (200, 'Dr Synthetic'), (340, '09/29/2026')]],
        'an admission date first': [[(72, 'Admission Date'), (240, 'Date of Procedure')],
                                    [(72, '09/10/2026'), (240, '09/12/2026')]],
        "an infant's birth date first": [[(72, 'DOB'), (240, 'DOS')], [(72, '01/02/2026'), (240, '09/12/2026')]],
        'an encounter column (this release)': [[(72, 'Printed'), (240, 'Encounter Date')],
                                               [(72, '10/02/2026'), (240, '09/12/2026')]]}

    def test_k1_0_a_label_ending_a_table_s_header_row_never_reads_another_column_s_date(self):
        for name, rows in self.HEADER_TABLES.items():
            for how in ('cells', 'string', 'object', 'platypus'):
                with self.subTest(table=name, how=how):
                    self.assertEqual(read(rows, how), 'label_without_date')

    def test_k1_0_a_label_ending_its_page_never_reads_the_next_page(self):
        rows = b.lines('OPERATIVE REPORT (synthetic)', 'Body text.', 'Date of Surgery:', '\f',
                       '09/20/2026 10:41 printed copy', 'Procedure performed on 09/12/2026.')
        for how in ('cells', 'object'):
            with self.subTest(how=how):
                self.assertEqual(read(rows, how), 'label_without_date')

    def test_mirror_a_label_beside_or_over_its_own_date_reads(self):
        for name, rows in (('side by side', [[(72, 'DOS:'), (200, '09/12/2026')]]),
                           ('a key-value table', [[(72, 'Patient'), (200, 'Synthetic')], [(72, 'DOS'), (200, '09/12/2026')]]),
                           ('a plain line', b.lines('Operative report', 'DOS: 09/12/2026')),
                           ('the label over its date', b.lines('Date of Service:', '9/12/2026'))):
            for how in ('cells', 'string', 'object') + (('platypus',) if name == 'a key-value table' else ()):
                with self.subTest(shape=name, how=how):
                    self.assertEqual(read(rows, how), '2026-09-12')

    def test_k1_2_a_list_of_dates_holds_as_a_range_does(self):
        for text in ('DOS: 09/29/2026, 10/01/2026', 'Date of service: 09/10/2026 and 09/12/2026',
                     'Date of surgery: 09/10/2026 & 09/12/2026', 'Procedure date: 9/10/2026; 9/12/2026',
                     'DOS: 09/10/2026, and 09/12/2026', 'DOS: 2026-09-10, 2026-09-12',
                     'DOS: September 10, 2026 and September 12, 2026', 'DOS: 09/10/2026 or 09/12/2026',
                     'DOS: 09/14/2026 - 09/14/2026; 09/15/2026 - 09/15/2026', 'DOS: 09/14/2026, 09/14/2026, 09/15/2026'):
            with self.subTest(text=text):
                self.assertEqual(on_text(text), 'several_dates')

    def test_mirror_what_follows_a_date_that_is_no_date(self):
        for text in ('DOS: 09/12/2026, 08:30', 'DOS: 09/12/2026, DOB: 01/02/1960', 'DOS: 09/12/2026; Surgeon: Dr X',
                     'DOS: 09/12/2026 and discharged home', 'DOS: September 12, 2026, outpatient',
                     'DOS: 09/12/2026 - 09/12/2026', 'DOS: 09/12/2026 to today'):
            with self.subTest(text=text):
                self.assertEqual(on_text(text), '2026-09-12')

    def test_k1_3_a_label_in_words_is_never_read_and_its_date_holds_the_document(self):
        for page in (['Date: 09/29/2026', 'Indication: drainage after the date of surgery 08/28/2026 (index operation).'],
                     ['Encounter: 09/12/2026', 'Prior procedure date: 03/15/2026 (diagnostic colonoscopy).'],
                     ['Exam date: 10/02/2026', 'Previous DOS: 06/02/2026'],
                     ['Visit 09/20/2026', 'History: hernia repair, date of operation: 2026-02-11.'],
                     ['Patient: Synthetic DOS: 09/12/2026', 'DOS: 09/14/2026'],
                     ['DOS: 09/29/2026', 'Indication: drainage after the date of surgery 08/28/2026.'],
                     # this release's labels in words: another visit, never this one's
                     ['DOS: 09/29/2026', 'Next visit date: 10/29/2026'],
                     ['Seen today.', 'Last visit date: 08/29/2026']):
            with self.subTest(page=page[1]):
                self.assertEqual(on_text('\n'.join(page)), 'label_in_words')

    def test_mirror_a_label_at_the_start_of_its_field_reads(self):
        for text in ('DOS: 09/14/2026', 'Patient: Synthetic  |  DOS: 09/14/2026', 'Seen. Date of surgery: 09/14/2026',
                     'Patient: Synthetic    DOS: 09/14/2026', '(DOS: 09/14/2026)', 'Ref 12 DOS 09/14/2026',
                     'DOS: 09/14/2026\nThe date of surgery 09/14/2026 was kept.',
                     'The date of surgery was moved.\nDOS: 09/14/2026'):
            with self.subTest(text=text):
                self.assertEqual(on_text(text), '2026-09-14')

    def test_k1_4_a_second_label_whose_date_is_not_read_holds(self):
        for page in (['Date of Service: 09/12/2026', 'Procedure Date/Time: 09/13/2026 08:30'],
                     ['DOS: 09/12/2026', 'Date of surgery: Saturday, September 13, 2026']):
            with self.subTest(page=page[1]):
                self.assertEqual(on_text('\n'.join(page)), 'label_without_date')

    def test_mirror_a_label_s_own_note_and_two_labels_of_one_date(self):
        for page in (['Date of Service (DOS): 09/14/2026'], ['DOS (date of service): 09/14/2026'],
                     ['Procedure date: September 14, 2026', 'Date of service: 2026-09-14']):
            with self.subTest(page=page[0]):
                self.assertEqual(on_text('\n'.join(page)), '2026-09-14')


class ThisReleasesChangesTests(SimpleTestCase):
    """What the bulk upload changes in the reused reader: each failing on acc2's reader as it stood."""

    def test_the_encounter_and_visit_labels_read_at_the_start_of_their_field(self):
        for text in ('Date of encounter: 09/14/2026', 'Encounter date: 09/14/2026', 'Date of the encounter 09/14/2026',
                     'Visit date: 09/14/2026', 'Date of visit: September 14, 2026', 'ENCOUNTER DATE 2026-09-14'):
            with self.subTest(text=text):
                got = dates.service_date([text], today=TODAY)
                self.assertEqual((got['date'], got['label']), ('2026-09-14', 'encounter'))

    def test_the_window_is_two_years_before_the_upload_to_tomorrow_utc(self):
        # the refutation's F1: 2000..tomorrow let a history line's 2019 surgery read as the visit's date; a person may
        # still give a date back to 2000 (dates.window), the reader settles none older than two years
        self.assertEqual(dates.window(TODAY), (dt.date(2000, 1, 1), dt.date(2026, 12, 4)))
        self.assertEqual(dates.plausible_window(TODAY), (dt.date(2024, 12, 3), dt.date(2026, 12, 4)))
        self.assertEqual(on_text('DOS: 12/04/2026'), '2026-12-04')  # a practice a day ahead of UTC
        self.assertEqual(on_text('DOS: 12/03/2024'), '2024-12-03')
        for text in ('DOS: 12/05/2026', 'DOS: 01/02/2027', 'DOS: 12/02/2024', 'DOS: 03/14/2024', 'DOS: 12/31/1999',
                     'DOS: 01/02/1960'):
            with self.subTest(text=text):
                self.assertEqual(on_text(text), 'outside_window')
        self.assertEqual(dates.years_before(dt.date(2028, 2, 29), 2), dt.date(2026, 2, 28))

    def test_the_candidates_doubts_and_quotes_say_what_was_found(self):
        got = dates.service_date(['DOS: 09/14/2026\nProcedure date: 09/15/2026'], today=TODAY)
        self.assertEqual((got['reason'], got['candidates']), ('several_dates', ['2026-09-14', '2026-09-15']))
        self.assertEqual([item['quote'] for item in got['quotes']], ['DOS: 09/14/2026', 'Procedure date: 09/15/2026'])
        got = dates.service_date(['Seen today.\nPrior procedure date: 03/15/2026'], today=TODAY)
        self.assertEqual((got['reason'], got['candidates'], got['doubted']), ('label_in_words', [], ['2026-03-15']))
        got = dates.service_date(['Date of service:\n9/14/2026'], today=TODAY)
        self.assertEqual(got['quotes'], [{'date': '2026-09-14', 'label': 'service', 'quote': 'Date of service: 9/14/2026'}])

    def test_a_pdf_of_more_pages_than_the_bound_is_never_read(self):
        rows = []
        for number in range(dates.PDF_PAGES + 1):
            rows += b.lines(f'Page {number}.', 'DOS: 09/14/2026') + ['\f']
        texts = dates.pdf_texts(b.draw(rows[:-1]))
        self.assertEqual((texts['ok'], texts['error'], texts['pages']), (False, 'too_many_pages', dates.PDF_PAGES + 1))
        self.assertEqual(dates.strict_read(texts)['reason'], 'too_many_pages')


class TextReadTests(SimpleTestCase):
    """The PDF's text: pypdf in a bounded child, one at a time, fail-closed."""

    def test_not_a_pdf_a_blank_page_and_an_unreadable_file(self):
        self.assertEqual(dates.pdf_texts(b'not a pdf at all'), {'ok': False, 'error': 'not_a_pdf'})
        self.assertEqual(dates.strict_read(dates.pdf_texts(b.blank_pdf()))['reason'], 'no_text')
        # a file pypdf cannot read is held by its error's class alone: no traceback quoting its bytes reaches a log
        with self.assertNoLogs('studio.bounded', level='ERROR'), self.assertNoLogs('studio.dates', level='WARNING'):
            broken = dates.pdf_texts(b'%PDF-1.7\n this is not a PDF body\n%%EOF\n')
        self.assertEqual(broken, {'ok': False, 'error': 'unreadable', 'kind': 'PdfReadError'})
        self.assertEqual(dates.strict_read(broken)['reason'], 'unreadable')

    def test_the_read_runs_in_a_bounded_child_with_its_limits(self):
        seen = {}

        def fake(fn, data, *, seconds, memory_bytes):
            seen.update(fn=fn, seconds=seconds, memory=memory_bytes)
            return fn(data)  # the same function, here in-process
        with mock.patch.object(bounded, 'run_bounded', side_effect=fake):
            texts = dates.pdf_texts(b.note('DOS: 09/14/2026'))
        self.assertEqual((seen['fn'], seen['seconds'], seen['memory']),
                         (dates._read_pdf, dates.PDF_TEXT_SECONDS, dates.PDF_TEXT_MEMORY_BYTES))
        self.assertEqual(dates.strict_read(texts, today=TODAY)['date'], '2026-09-14')

    def test_an_overrun_or_a_failed_child_holds_the_document(self):
        for raised, error in ((bounded.Overrun('time'), 'time'), (bounded.Overrun('memory'), 'memory'),
                              (RuntimeError('crash'), 'failed')):
            with self.subTest(error=error), mock.patch.object(bounded, 'run_bounded', side_effect=raised):
                texts = dates.pdf_texts(b.note('DOS: 09/14/2026'))
                self.assertEqual(texts, {'ok': False, 'error': error})
                self.assertEqual(dates.strict_read(texts)['reason'], 'unreadable')

    def test_a_page_not_laid_out_holds_the_document(self):
        texts = {'ok': True, 'pages': 2, 'layout': ['DOS: 09/14/2026', None], 'plain': ['DOS: 09/14/2026', '']}
        self.assertEqual(dates.strict_read(texts)['reason'], 'unreadable')

    def test_an_encrypted_pdf_that_needs_a_password_is_not_read(self):
        from pypdf import PdfReader, PdfWriter
        import io
        writer = PdfWriter(clone_from=PdfReader(io.BytesIO(b.note('DOS: 09/14/2026'))))
        writer.encrypt(user_password='synthetic-secret', owner_password='synthetic-owner')
        out = io.BytesIO()
        writer.write(out)
        self.assertEqual(dates.pdf_texts(out.getvalue()), {'ok': False, 'error': 'encrypted'})

    def test_the_web_never_imports_pypdf_or_the_sdk_at_import(self):
        source = open(dates.__file__, encoding='utf-8').read()
        head = source.split('\ndef ', 1)[0]
        self.assertNotIn('import pypdf', head)
        self.assertNotIn('from pypdf', head)
        self.assertNotIn('fable import client', head)


def texts_of(*pages):
    return {'ok': True, 'pages': len(pages), 'layout': list(pages), 'plain': list(pages)}


def checked(answer, page='', *, cite=None, texts=None):
    message = b.answer_message(answer, cite=cite)
    texts = texts or texts_of(page)
    return dates.verify(dates.read_answer(message), message, texts, today=TODAY)


def decided(page, answer, *, cite=None):
    """(the strict reading, the AI read's check, decide's outcome) of a one-page note ``page`` read by ``answer``."""
    message = b.answer_message(answer, cite=cite)
    texts = texts_of(page)
    strict = dates.service_date([page], today=TODAY)
    order = dates.note_order(dates.note_text(message, texts))
    verdict = dates.verify(dates.read_answer(message), message, texts, today=TODAY, order=order)
    return strict, verdict, dates.decide(strict, verdict, order, today=TODAY)


class VerifyTests(SimpleTestCase):
    """The AI read is checked by these rules (dates.verify) - never believed alone; each refusal names its reason."""

    def test_a_date_with_its_quote_in_the_api_s_citation_is_checked(self):
        got = checked({'date': '2026-09-14', 'quote': 'performed on 09/14/2026', 'page': 1},
                      cite='Operative report. Procedure performed on 09/14/2026.')
        self.assertEqual((got['checked'], got['date'], got['where'], got['page']), (True, '2026-09-14', 'citation', 1))

    def test_a_date_with_its_quote_in_the_pdf_s_own_text_is_checked(self):
        got = checked({'date': '2026-09-14', 'quote': 'Procedure  performed\non 09/14/2026', 'page': 3},
                      texts=texts_of('Cover page', 'Operative report. Procedure performed on 09/14/2026.'))
        self.assertEqual((got['checked'], got['where'], got['page']), (True, 'text', 2))

    def test_each_refusal(self):
        page = 'Operative report. Procedure performed on 09/14/2026. DOB 01/02/1960. Report 09/16/2026'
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
                ('a quote without the date', {'date': '2026-09-15', 'quote': 'performed on 09/14/2026'},
                 'quote_without_the_date'),
                ('a quote with another date', {'date': '2026-09-14',
                                              'quote': 'performed on 09/14/2026. DOB 01/02/1960'},
                 'quote_with_other_dates'),
                ('a quote cutting a date (F7)', {'date': '2020-09-14', 'quote': 'performed on 09/14/20'},
                 'quote_cuts_a_date'),
                ('a bare date', {'date': '2026-09-16', 'quote': 'Report 09/16/2026'[7:]}, 'quote_without_words')):
            with self.subTest(name=name):
                got = checked(answer, page)
                self.assertEqual((got['checked'], got['reason'], got['date']), (False, reason, None))

    def test_a_quote_s_dates_must_be_whole_date_tokens_of_the_note_there(self):
        page = 'Seen in clinic 09/14/2026 for knee pain. Ref 12026-09-17. Next 11/14/2026.'
        for quote, date in (('Seen in clinic 09/14/20', '2020-09-14'),  # F7: the year cut
                            ('2026-09-17. Next', '2026-09-17'),  # a date inside a longer number
                            ('1/14/2026.', '2026-01-14')):  # a month cut
            with self.subTest(quote=quote):
                got = checked({'date': date, 'quote': quote}, page)
                self.assertEqual((got['checked'], got['reason']), (False, 'quote_cuts_a_date'))
        # the same words found whole elsewhere in the note are whole there
        got = checked({'date': '2026-09-14', 'quote': 'clinic 09/14/2026'}, page)
        self.assertTrue(got['checked'], got)
        # a passage the API cited, itself cut short at the date, makes nothing whole the note's own text shows cut
        got = checked({'date': '2020-09-14', 'quote': 'Seen in clinic 09/14/20'}, page, cite='Seen in clinic 09/14/20')
        self.assertEqual((got['checked'], got['reason']), (False, 'quote_cuts_a_date'))
        # a year split after its century (F2) is no date at all, in the note or the quote
        got = checked({'date': '2026-09-14', 'quote': 'DOS: 09/14/20 26'}, 'DOS:  09/14/20   26')
        self.assertEqual((got['checked'], got['reason']), (False, 'quote_without_the_date'))

    def test_a_numeric_date_is_read_in_the_note_s_own_order(self):
        day_first_page = 'Patient DOB: 25/12/1960\nDOS: 03/04/2026'
        self.assertEqual(dates.note_order(day_first_page), 'dmy')
        self.assertEqual(checked({'date': '2026-04-03', 'quote': 'DOS: 03/04/2026'}, day_first_page)['checked'], True)
        refused = checked({'date': '2026-03-04', 'quote': 'DOS: 03/04/2026'}, day_first_page)  # R1's US reading
        self.assertEqual((refused['checked'], refused['reason']), (False, 'quote_without_the_date'))
        mixed = 'DOB: 25/12/1960\nSigned 12/25/2026\nDOS: 03/04/2026'  # both orders written: an ambiguous date is none
        self.assertEqual(dates.note_order(mixed), 'mixed')
        for date in ('2026-03-04', '2026-04-03'):
            with self.subTest(date=date):
                self.assertEqual(checked({'date': date, 'quote': 'DOS: 03/04/2026'}, mixed)['checked'], False)
        self.assertEqual(checked({'date': '2026-03-04', 'quote': 'DOS: 03/04/2026'}, 'DOS: 03/04/2026')['checked'],
                         True)  # no date only one order reads: US order (a recorded limit)

    def test_a_citation_counts_only_as_the_api_s_passage_never_the_model_s_words(self):
        message = b.answer_message({'date': '2026-09-14', 'quote': 'performed on 09/14/2026'},
                                   before='The note says it was performed on 09/14/2026.')
        self.assertEqual(dates.cited_passages(message), [])
        got = dates.verify(dates.read_answer(message), message, texts_of('nothing like it'), today=TODAY)
        self.assertEqual(got['reason'], 'quote_not_found')

    def test_dates_in_finds_every_form_and_never_inside_a_longer_number(self):
        self.assertEqual(dates.dates_in('on 9/14/26 and 2026-09-15, also Sept 16, 2026; ref 12026-09-17'),
                         ['2026-09-14', '2026-09-15', '2026-09-16'])
        self.assertEqual(dates.dates_in('13/45/2026'), ['invalid'])
        self.assertEqual(dates.dates_in('seen 09/14/20   26 and 9/14/26 10:30'), ['2026-09-14'])  # F2's split year


class DecideTests(SimpleTestCase):
    """What becomes of a document (dates.decide): settled with no person only when the two reads agree; else a
    person's one click, never offered a refused reading, under a reason that never contradicts what is offered."""

    def test_the_two_reads_agreeing_settle_it_and_nothing_else_does(self):
        page = 'OPERATIVE REPORT\nPatient DOB: 01/02/1960\nDOS: 09/14/2026\nFindings: synthetic.'
        _, _, outcome = decided(page, {'date': '2026-09-14', 'quote': 'DOS: 09/14/2026'})
        self.assertEqual(outcome['date'], '2026-09-14')
        for answer, reason in (({'date': None, 'quote': None, 'page': None}, 'no_date'),
                               ({'date': '2026-09-14', 'quote': '09/14/2026'}, 'unchecked'),  # bare: no words
                               ({'date': '2026-09-15', 'quote': 'Findings: synthetic 09/15/2026'}, 'unchecked')):
            with self.subTest(answer=answer):
                _, _, outcome = decided(page, answer)
                self.assertEqual((outcome['date'], outcome['reason'], outcome['suggested']), (None, reason, None))
                self.assertEqual(outcome['found'], [{'date': '2026-09-14', 'quote': 'DOS: 09/14/2026'}])
        _, _, outcome = decided(page.replace('Findings: synthetic.', 'Colonoscopy performed 03/15/2021.'),
                                {'date': '2021-03-15', 'quote': 'Colonoscopy performed 03/15/2021'})
        self.assertEqual((outcome['date'], outcome['reason'], outcome['suggested']['date']),
                         (None, 'disagrees', '2021-03-15'))
        # the AI read not made at all: the label alone settles nothing, and is offered beside
        outcome = dates.decide(dates.service_date([page], today=TODAY), None, 'mdy', today=TODAY,
                               not_read_reason='unavailable')
        self.assertEqual((outcome['date'], outcome['reason'], outcome['found'][0]['date']),
                         (None, 'unavailable', '2026-09-14'))

    def test_the_strict_reader_reads_none_where_another_date_stands_labelled(self):
        for name, page, reason in (
                ('another labelled field (F1)',
                 'POST-OPERATIVE VISIT (synthetic)\nDate: 10/14/2026\nDate of surgery: 09/16/2026',
                 'other_dates'),
                ('another event\'s label', 'OPERATIVE REPORT\nDOS: 09/14/2026\nSigned: 09/15/2026', 'other_event'),
                ('another event\'s label, the same day', 'OPERATIVE REPORT\nDOS: 09/14/2026\nPrinted 09/14/2026 10:41',
                 'other_event'),
                ('a child\'s birth date', 'WELL CHILD VISIT\nDOB: 03/15/2025\nDate of visit: 09/14/2026', 'other_event'),
                ('a column under the label', 'Date of Service:\n09/14/2026  99213\n09/16/2026  99213', 'several_dates'),
                ('another recent date in prose (A1)', 'POST-OPERATIVE VISIT\nSeen on 10/14/2026.\nDate of surgery: 09/16/2026',
                 'other_dates'),
                ('a second note on another page (A1)', 'OFFICE VISIT\nSeen 10/14/2026.\n\nOPERATIVE REPORT\nDOS: 09/16/2026',
                 'other_dates'),
                # A2: the note's own date in a form the reader never reads - held on, never read
                ('a dotted date (A2)', 'POST-OPERATIVE VISIT\nSeen 14.10.2026.\nDate of surgery: 09/16/2026', 'other_dates'),
                ('a year-first date (A2)', 'POST-OPERATIVE VISIT\nSeen 2026/10/14.\nDate of surgery: 09/16/2026',
                 'other_dates'),
                ('a month and day, no year (A2)', 'POST-OPERATIVE VISIT\nSeen Oct 14 for review.\nDate of surgery: 09/16/2026',
                 'other_dates'),
                ('a day and month, no year (A2)', 'POST-OPERATIVE VISIT\nSeen on 14 October.\nDate of surgery: 09/16/2026',
                 'other_dates')):
            with self.subTest(name=name):
                got = dates.service_date([page], today=TODAY)
                self.assertEqual((got['date'], got['reason']), (None, reason))
        for name, page in (('an adult\'s birth date', 'OPERATIVE REPORT\nDOB: 01/02/1960\nDOS: 09/14/2026'),
                           ('an older date in prose', 'OPERATIVE REPORT\nDOS: 09/14/2026\nColonoscopy done 03/15/2021.'),
                           ('the same date in prose', 'OPERATIVE REPORT\nDOS: 09/14/2026\nSeen 09/14/2026 in clinic.'),
                           ('the same date dotted', 'OPERATIVE REPORT\nDOS: 09/14/2026\nSeen 14.09.2026 in clinic.'),
                           ('the same month and day', 'OPERATIVE REPORT\nDOS: 09/14/2026\nSeen Sept 14th in clinic.'),
                           ('an old dotted date', 'OPERATIVE REPORT\nDOS: 09/14/2026\nAn earlier note 03.05.2019.'),
                           ('scores and pressures', 'OPERATIVE REPORT\nDOS: 09/14/2026\nPain 7/10, BP 120/80, 2/14 nodes.'),
                           ('the same date in a field', 'OPERATIVE REPORT\nDate: 09/14/2026\nDOS: 09/14/2026'),
                           ('an admission the same day', 'H&P\nAdmission date: 09/14/2026\nDOS: 09/14/2026'),
                           ('a time after a two-digit year', 'Date of procedure: 9/14/26 10:30'),
                           ('a title over a field', 'OPERATIVE REPORT\nDate: 09/14/2026\nDOS: 09/14/2026')):
            with self.subTest(name=name):
                self.assertEqual(dates.service_date([page], today=TODAY)['date'], '2026-09-14')
        # another event's label never makes a date read: no service label, no date
        self.assertEqual(on_text('Printed 09/14/2026'), 'no_label')
        # and a date-like mention outside the grammar is never read either: it only holds
        self.assertEqual(on_text('Date of service: 14.09.2026'), 'label_without_date')
        self.assertEqual(dates.loose_mentions('Seen 2026/10/14. Then 14.10.2026, Oct 14, 14 October; pain 7/10, v1.2.3'),
                         [('2026/10/14', ['2026-10-14']), ('14.10.2026', ['2026-10-14']), ('Oct 14', ['--10-14']),
                          ('14 October', ['--10-14'])])

    def test_a_pick_the_strict_reader_read_as_another_event_s_is_never_offered(self):
        for name, page, answer in (
                ('under another event\'s label (F5)', 'Office Visit\nDOI: 03/15/2025\nDate: 09/14/2026',
                 {'date': '2025-03-15', 'quote': 'Office Visit DOI: 03/15/2025'}),
                ('a birth date in any word (F5)', 'WELL CHILD VISIT\nWell child visit    Birthdate: 03/15/2025',
                 {'date': '2025-03-15', 'quote': 'Well child visit Birthdate: 03/15/2025'}),
                ('after a label in words (F6)', 'CLINIC NOTE\nKnee pain since the date of surgery 09/16/2026.',
                 {'date': '2026-09-16', 'quote': 'the date of surgery 09/16/2026'}),
                ('the print date (R4)', 'Operative report.\nPrinted 09/20/2026 10:41\nThe procedure was performed.',
                 {'date': '2026-09-20', 'quote': 'Printed 09/20/2026'})):
            with self.subTest(name=name):
                _, verdict, outcome = decided(page, answer)
                self.assertTrue(verdict['checked'], verdict)  # verbatim and whole: checked
                self.assertEqual((outcome['date'], outcome['reason'], outcome['suggested']), (None, 'other_event', None))
        # the same date quoted with words of this encounter is offered: the veto is the label's, never the date's
        _, _, outcome = decided('OFFICE VISIT\nDOI: 09/14/2026\nSeen today 09/14/2026 for the injury.',
                                {'date': '2026-09-14', 'quote': 'Seen today 09/14/2026'})
        self.assertEqual((outcome['reason'], outcome['suggested']['date']), ('unconfirmed', '2026-09-14'))

    def test_a_day_first_note_is_offered_its_dates_read_day_first_never_the_us_reading(self):
        page = 'CLINIC LETTER\nPatient DOB: 25/12/1960\nDOS: 03/04/2026\nKnee pain, improving.'
        strict, _, outcome = decided(page, {'date': None, 'quote': None, 'page': None})
        self.assertEqual((strict['date'], strict['reason']), (None, 'day_first'))  # R1: never settled
        self.assertEqual((outcome['reason'], outcome['suggested'], outcome['found']),
                         ('day_first', None, [{'date': '2026-04-03', 'quote': 'DOS: 03/04/2026'}]))
        _, _, outcome = decided(page, {'date': '2026-04-03', 'quote': 'DOS: 03/04/2026'})
        self.assertEqual((outcome['date'], outcome['reason'], outcome['suggested']['date'], outcome['found']),
                         (None, 'day_first', '2026-04-03', []))
        _, _, outcome = decided(page, {'date': '2026-03-04', 'quote': 'DOS: 03/04/2026'})
        self.assertEqual((outcome['suggested'], [item['date'] for item in outcome['found']]), (None, ['2026-04-03']))

    def test_nothing_offered_is_outside_what_a_person_may_give(self):
        _, _, outcome = decided('OPERATIVE REPORT\nDOS: 12/30/2026\nProcedure performed 12/30/2026.',
                                {'date': '2026-12-30', 'quote': 'Procedure performed 12/30/2026'})
        self.assertEqual((outcome['date'], outcome['suggested'], outcome['found']), (None, None, []))
        _, _, outcome = decided('CLINIC NOTE\nSeen 09/14/2026.\nHistory: appendectomy (date of surgery 05/01/2019).',
                                {'date': '2026-09-14', 'quote': 'Seen 09/14/2026'})
        self.assertEqual((outcome['date'], outcome['reason'], outcome['suggested']['date'], outcome['found']),
                         (None, 'unconfirmed', '2026-09-14', [{'date': '2019-05-01',
                                                               'quote': 'date of surgery 05/01/2019'}]))


class RequestTests(SimpleTestCase):
    def test_the_read_s_request_is_the_coder_s_shape_with_its_own_small_limits(self):
        from studio.fable import document as fable_document
        document = fable_document._pdf_document('pdf', 'note.pdf', b.note('Operative report.'), 'a' * 64)
        request = dates.build_read_request(document)
        params = request.params
        self.assertEqual((params['model'], params['max_tokens'], params['output_config'], params['system']),
                         (fable_client.MODEL, dates.READ_MAX_TOKENS, {'effort': 'low'}, dates.SYSTEM))
        self.assertEqual((params['betas'], params['fallbacks']), (list(fable_client.BETAS), fable_client.FALLBACKS))
        self.assertEqual(params['messages'][0]['content'][0], document.block)
        self.assertEqual(params['messages'][0]['content'][1], {'type': 'text', 'text': dates.INSTRUCTION})
        self.assertEqual(request.stored['messages'][0]['content'][0], document.stored_block)  # no base64 stored
        self.assertNotIn('data', str(request.stored['messages'][0]['content'][0]['source']['data']))
        self.assertEqual(request.attempts, 2)
        self.assertEqual(len(request.sha256), 64)


class RefutationTests(SimpleTestCase):
    """The builder's own refutation pass (BUILD.md section 6, R1-R8): each a concrete input that gave a wrong date,
    accepted silently, before its repair - held under D555's structural rule, where the word lists R4, R7 and R8 added
    (OTHER_EVENT, BIRTH, EVIDENCE) are gone: no date is believed from the AI's read alone."""

    def test_r1_a_note_written_day_first_never_reads_an_ambiguous_numeric_date_in_us_order(self):
        page = 'Patient DOB: 25/12/1960\nDOS: 03/04/2026\nSeen 14/03/2026 for follow up.'
        got = dates.service_date([page], today=TODAY)
        self.assertEqual((got['date'], got['reason']), (None, 'day_first'))  # was 2026-03-04, read as March 4
        # the AI's reading of that date never settles it, whichever order it answers in
        for answer in ({'date': '2026-03-04', 'quote': 'DOS: 03/04/2026'}, {'date': '2026-04-03', 'quote': 'DOS: 03/04/2026'}):
            with self.subTest(answer=answer):
                _, _, outcome = decided(page, answer)
                self.assertEqual((outcome['date'], outcome['reason']), (None, 'day_first'))
        # a date no order makes ambiguous still reads, in a day-first note too: a month's name, ISO, or day = month
        for page in ('DOB: 25/12/1960\nDOS: 2026-03-04', 'DOB: 25/12/1960\nDOS: March 4, 2026', 'DOB: 25/12/1960\nDOS: 03/03/2026'):
            with self.subTest(page=page):
                self.assertEqual(dates.service_date([page], today=TODAY)['reason'], None)
        # and a note with no day-first date reads US order as before
        self.assertEqual(on_text('DOB: 12/25/1960\nDOS: 03/04/2026'), '2026-03-04')

    def test_r2_a_label_in_justified_prose_is_words_whatever_its_one_or_two_spaces(self):
        page = 'Operative report. The procedure was uneventful.\nHistory: hernia repair,  date of surgery 2019-05-01, no complications.'
        self.assertEqual(on_text(page), 'label_in_words')  # was 2019-05-01, the history's surgery
        self.assertEqual(on_text('Indication: drainage after the  date of surgery 08/28/2026.'), 'label_in_words')
        # a field gap of three spaces or more, a bar or a full stop is a field's start, as acc2 read it
        for text in ('Patient: Synthetic   DOS: 09/14/2026', 'Patient: Synthetic    DOS: 09/14/2026',
                     'Patient: Synthetic  |  DOS: 09/14/2026', 'Seen.  Date of surgery: 09/14/2026'):
            with self.subTest(text=text):
                self.assertEqual(on_text(text), '2026-09-14')

    def test_r3_two_labelled_dates_need_a_person_whatever_the_ai_picks(self):
        for page, answer in (
                ('OPERATIVE NOTE\nDate of service: 09/14/2026\nPATHOLOGY ADDENDUM (earlier visit)\nDOS: 08/02/2026',
                 {'date': '2026-08-02', 'quote': 'DOS: 08/02/2026'}),
                # a procedure date beside the service date: the AI's pick of it is a person's to confirm (F3)
                ('DOS: 09/14/2026\nProcedure date: 09/15/2026', {'date': '2026-09-15', 'quote': 'Procedure date: 09/15/2026'})):
            with self.subTest(page=page):
                strict, verdict, outcome = decided(page, answer, cite=answer['quote'])
                self.assertEqual((strict['reason'], verdict['checked']), ('several_dates', True))
                self.assertEqual((outcome['date'], outcome['reason'], outcome['suggested']['date']),
                                 (None, 'unconfirmed', answer['date']))  # was accepted

    def test_r4_a_quote_naming_another_event_s_label_is_never_offered(self):
        page = ('Operative report.\nPrinted 09/20/2026 10:41\nElectronically signed 09/21/2026\nDate of injury 09/01/2026\n'
                'Next visit 10/14/2026\nThe procedure was performed without complication.')
        for date, quote in (('2026-09-20', 'Printed 09/20/2026'), ('2026-09-21', 'Electronically signed 09/21/2026'),
                            ('2026-09-01', 'Date of injury 09/01/2026'), ('2026-10-14', 'Next visit 10/14/2026')):
            with self.subTest(quote=quote):
                _, _, outcome = decided(page, {'date': date, 'quote': quote})
                self.assertEqual((outcome['date'], outcome['reason'], outcome['suggested']),
                                 (None, 'other_event', None))  # was accepted

    def test_r7_and_r8_a_bare_date_is_never_offered_whatever_stands_around_it(self):
        for page, date, quote in (
                ('Operative report.\nPrinted 09/20/2026 10:41\nInfant DOB: 03/15/2025\nDone.', '2026-09-20', '09/20/2026'),
                ('Operative report.\nPrinted 09/20/2026 10:41\nInfant DOB: 03/15/2025\nDone.', '2025-03-15', '03/15/2025'),
                ('Operative report\nPrinted:\n09/20/2026\nThe procedure was performed without complication.',
                 '2026-09-20', '09/20/2026'),
                ('Patient Name     DOB          Printed\nJohn Doe         03/15/1960   09/20/2026\n'
                 'Operative report: the procedure was performed.', '2026-09-20', '09/20/2026'),
                ('Operative report\n09/14/2026 10:41\nThe procedure was performed.', '2026-09-14', '09/14/2026 10:41')):
            with self.subTest(quote=quote):
                _, verdict, outcome = decided(page, {'date': date, 'quote': quote})
                self.assertEqual((verdict['checked'], verdict['reason']), (False, 'quote_without_words'))
                self.assertEqual((outcome['date'], outcome['suggested']), (None, None))
        # found through the API's citation, the same
        message = b.answer_message({'date': '2026-09-20', 'quote': '09/20/2026'}, cite='Printed 09/20/2026 10:41')
        verdict = dates.verify(dates.read_answer(message), message, texts_of(''), today=TODAY)
        self.assertEqual((verdict['checked'], verdict['reason']), (False, 'quote_without_words'))

    def test_r8_a_quote_with_words_is_offered_for_one_click_and_never_settles_alone(self):
        for page, date, quote in (
                ('Operative report\nThe patient was taken to the operating room on 09/14/2026.\n', '2026-09-14',
                 'taken to the operating room on 09/14/2026'),
                ('Clinic note\nSeen in clinic on 09/14/2026.\n', '2026-09-14', 'Seen in clinic on 09/14/2026'),
                ('Colonoscopy\nPER\u00adFORMED 09/14/2026\n', '2026-09-14', 'PER\u00adFORMED 09/14/2026')):
            with self.subTest(quote=quote):
                _, verdict, outcome = decided(page, {'date': date, 'quote': quote})
                self.assertTrue(verdict['checked'], verdict)
                self.assertEqual((outcome['date'], outcome['reason'], outcome['suggested']['date']),
                                 (None, 'unconfirmed', date))
        # an order's date stands under another event's label: never offered
        _, _, outcome = decided('Colonoscopy note\nProcedure ordered 09/10/2026 by the referring office\nDone.',
                                {'date': '2026-09-10', 'quote': 'Procedure ordered 09/10/2026'})
        self.assertEqual((outcome['reason'], outcome['suggested']), ('other_event', None))
