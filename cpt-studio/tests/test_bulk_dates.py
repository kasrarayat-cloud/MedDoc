"""The bulk upload's date of service (studio.dates): the strict labelled reader - the acc2 runner's, reused, with its
refuted cases carried over word for word (K-1-0 to K-1-4 and their mirrors, from /home/claude/cpt-acc2-20261201/tools/
tests/test_keyreader.py and test_keyrepair.py) and this release's three changes (the encounter and visit labels, the
window from 2000 to tomorrow, the page bound) - the PDF's text read by pypdf in a bounded child, and the AI read's
request and the rules that decide whether it is believed (verify). Synthetic PDFs drawn with reportlab; nothing is sent."""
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

    def test_the_window_is_2000_to_tomorrow_utc(self):
        self.assertEqual(dates.window(TODAY), (dt.date(2000, 1, 1), dt.date(2026, 12, 4)))
        self.assertEqual(on_text('DOS: 12/04/2026'), '2026-12-04')  # a practice a day ahead of UTC
        for text in ('DOS: 12/05/2026', 'DOS: 01/02/2027', 'DOS: 12/31/1999', 'DOS: 01/02/1960'):
            with self.subTest(text=text):
                self.assertEqual(on_text(text), 'outside_window')
        # acc2's window ended at the installed releases; an older visit of this service's years reads
        self.assertEqual(on_text('DOS: 03/14/2024'), '2024-03-14')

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


NO_LABEL = dates.service_date(['Operative report. Procedure performed on 09/14/2026.'], today=TODAY)


class VerifyTests(SimpleTestCase):
    """The AI read is believed only by these rules (dates.verify); each refusal names its reason."""

    def verdict(self, answer, *, cite=None, texts=None, strict=NO_LABEL):
        message = b.answer_message(answer, cite=cite)
        return dates.verify(dates.read_answer(message), message, texts or texts_of(''), strict, today=TODAY)

    def test_a_date_with_its_quote_in_the_api_s_citation_is_believed(self):
        got = self.verdict({'date': '2026-09-14', 'quote': 'performed on 09/14/2026', 'page': 1},
                           cite='Operative report. Procedure performed on 09/14/2026.')
        self.assertEqual((got['accepted'], got['date'], got['where'], got['page']), (True, '2026-09-14', 'citation', 1))

    def test_a_date_with_its_quote_in_the_pdf_s_own_text_is_believed(self):
        got = self.verdict({'date': '2026-09-14', 'quote': 'Procedure  performed\non 09/14/2026', 'page': 3},
                           texts=texts_of('Cover page', 'Operative report. Procedure performed on 09/14/2026.'))
        self.assertEqual((got['accepted'], got['where'], got['page']), (True, 'text', 2))

    def test_each_refusal(self):
        page = texts_of('Operative report. Procedure performed on 09/14/2026. DOB 01/02/1960. Report 09/16/2026')
        for name, answer, reason in (
                ('no final JSON', 'the date is in the note', 'no_answer'),
                ('no date', {'date': None, 'quote': None, 'page': None}, 'no_date'),
                ('not a date', {'date': '2026-02-30', 'quote': 'performed on 09/14/2026'}, 'not_a_date'),
                ('another form', {'date': '09/14/2026', 'quote': 'performed on 09/14/2026'}, 'not_a_date'),
                ('the future', {'date': '2026-12-10', 'quote': 'performed on 09/14/2026'}, 'outside_window'),
                ('no quote', {'date': '2026-09-14', 'quote': '  '}, 'no_quote'),
                ('a quote not in the note', {'date': '2026-09-14', 'quote': 'Procedure done 09/14/2026'},
                 'quote_not_found'),
                ('a quote too short to place', {'date': '2026-09-14', 'quote': '2026'}, 'quote_not_found'),
                ('a quote without the date', {'date': '2026-09-15', 'quote': 'performed on 09/14/2026'},
                 'quote_without_the_date'),
                ('a quote with another date', {'date': '2026-09-14',
                                              'quote': 'performed on 09/14/2026. DOB 01/02/1960'},
                 'quote_with_other_dates'),
                ('a birth date', {'date': '2026-09-14', 'quote': 'DOB 09/14/2026'}, None)):
            with self.subTest(name=name):
                got = self.verdict(answer, texts=page if name != 'a birth date' else texts_of('DOB 09/14/2026'))
                if reason is None:
                    self.assertEqual((got['accepted'], got['reason']), (False, 'birth_date'))
                else:
                    self.assertEqual((got['accepted'], got['reason']), (False, reason))

    def test_with_labelled_dates_it_must_name_one_of_them(self):
        strict = dates.service_date(['DOS: 09/14/2026\nProcedure date: 09/15/2026'], today=TODAY)
        texts = texts_of('DOS: 09/14/2026\nProcedure date: 09/15/2026\nPerformed on 09/16/2026')
        agreed = self.verdict({'date': '2026-09-15', 'quote': 'Procedure date: 09/15/2026'}, texts=texts, strict=strict)
        self.assertEqual((agreed['accepted'], agreed['date']), (True, '2026-09-15'))
        other = self.verdict({'date': '2026-09-16', 'quote': 'Performed on 09/16/2026'}, texts=texts, strict=strict)
        self.assertEqual((other['accepted'], other['reason'], other['date']), (False, 'disagrees', '2026-09-16'))

    def test_a_date_the_reader_doubted_is_never_believed(self):
        page = 'Seen.\nIndication: drainage after the date of surgery 03/15/2026.'
        strict = dates.service_date([page], today=TODAY)
        self.assertEqual((strict['candidates'], strict['doubted']), ([], ['2026-03-15']))
        got = self.verdict({'date': '2026-03-15', 'quote': 'after the date of surgery 03/15/2026'},
                           texts=texts_of(page), strict=strict)
        self.assertEqual((got['accepted'], got['reason']), (False, 'doubted'))

    def test_a_citation_counts_only_as_the_api_s_passage_never_the_model_s_words(self):
        message = b.answer_message({'date': '2026-09-14', 'quote': 'performed on 09/14/2026'},
                                   before='The note says it was performed on 09/14/2026.')
        self.assertEqual(dates.cited_passages(message), [])
        got = dates.verify(dates.read_answer(message), message, texts_of('nothing like it'), NO_LABEL, today=TODAY)
        self.assertEqual(got['reason'], 'quote_not_found')

    def test_dates_in_finds_every_form_and_never_inside_a_longer_number(self):
        self.assertEqual(dates.dates_in('on 9/14/26 and 2026-09-15, also Sept 16, 2026; ref 12026-09-17'),
                         ['2026-09-14', '2026-09-15', '2026-09-16'])
        self.assertEqual(dates.dates_in('13/45/2026'), ['invalid'])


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
    """The refutation pass over the finished diff (BUILD.md section 6): each a concrete input that gave a wrong date,
    accepted silently, on the commit before its repair."""

    def test_r1_a_note_written_day_first_never_reads_an_ambiguous_numeric_date_in_us_order(self):
        page = 'Patient DOB: 25/12/1960\nDOS: 03/04/2026\nSeen 14/03/2026 for follow up.'
        got = dates.service_date([page], today=TODAY)
        self.assertEqual((got['date'], got['reason']), (None, 'day_first'))  # was 2026-03-04, read as March 4
        # the AI's reading of that date is held the same way, whichever order it answers in
        for answer in ({'date': '2026-03-04', 'quote': 'DOS: 03/04/2026'}, {'date': '2026-04-03', 'quote': 'DOS: 03/04/2026'}):
            message = b.answer_message(answer, cite='DOS: 03/04/2026')
            verdict = dates.verify(dates.read_answer(message), message, texts_of(page), got, today=TODAY)
            self.assertFalse(verdict['accepted'], answer)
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

    def test_r3_two_dates_under_labels_of_one_kind_need_a_person_whatever_the_ai_picks(self):
        page = 'OPERATIVE NOTE\nDate of service: 09/14/2026\nPATHOLOGY ADDENDUM (earlier visit)\nDOS: 08/02/2026'
        strict = dates.service_date([page], today=TODAY)
        self.assertEqual(strict['reason'], 'several_dates')
        message = b.answer_message({'date': '2026-08-02', 'quote': 'DOS: 08/02/2026'}, cite='DOS: 08/02/2026')
        verdict = dates.verify(dates.read_answer(message), message, texts_of(page), strict, today=TODAY)
        self.assertEqual((verdict['accepted'], verdict['reason']), (False, 'several_services'))  # was accepted
        # a procedure date beside the service date is the AI's to settle, as designed
        page = 'DOS: 09/14/2026\nProcedure date: 09/15/2026'
        strict = dates.service_date([page], today=TODAY)
        message = b.answer_message({'date': '2026-09-15', 'quote': 'Procedure date: 09/15/2026'}, cite='Procedure date: 09/15/2026')
        self.assertTrue(dates.verify(dates.read_answer(message), message, texts_of(page), strict, today=TODAY)['accepted'])

    def test_r4_a_quote_naming_another_event_is_never_believed(self):
        page = ('Operative report.\nPrinted 09/20/2026 10:41\nElectronically signed 09/21/2026\nDate of injury 09/01/2026\n'
                'Next visit 10/14/2026\nThe procedure was performed without complication.')
        strict = dates.service_date([page], today=TODAY)
        for date, quote in (('2026-09-20', 'Printed 09/20/2026'), ('2026-09-21', 'Electronically signed 09/21/2026'),
                            ('2026-09-01', 'Date of injury 09/01/2026')):
            with self.subTest(quote=quote):
                message = b.answer_message({'date': date, 'quote': quote})
                verdict = dates.verify(dates.read_answer(message), message, texts_of(page), strict, today=TODAY)
                self.assertEqual((verdict['accepted'], verdict['reason']), (False, 'other_event'))  # was accepted

    def test_r7_the_words_around_a_bare_date_quote_are_read_too(self):
        page = ('Operative report.\nPrinted 09/20/2026 10:41\nInfant DOB: 03/15/2025\n'
                'The procedure was performed without complication.')
        strict = dates.service_date([page], today=TODAY)
        self.assertEqual(strict['reason'], 'no_label')
        for date, quote, reason in (('2026-09-20', '09/20/2026', 'other_event'), ('2025-03-15', '03/15/2025', 'birth_date')):
            with self.subTest(quote=quote):
                message = b.answer_message({'date': date, 'quote': quote})
                verdict = dates.verify(dates.read_answer(message), message, texts_of(page), strict, today=TODAY)
                self.assertEqual((verdict['accepted'], verdict['reason']), (False, reason))  # was accepted
        # found through the API's citation, the passage it cited is read the same way
        message = b.answer_message({'date': '2026-09-20', 'quote': '09/20/2026'}, cite='Printed 09/20/2026 10:41')
        verdict = dates.verify(dates.read_answer(message), message, texts_of(''), strict, today=TODAY)
        self.assertEqual((verdict['accepted'], verdict['reason']), (False, 'other_event'))
        # (a bare date whose own line names nothing else was believed here; the refutation's R8 showed the words that
        # name its event can stand on the line above, so it waits for a person: test_r8_...)

    def test_r8_a_quote_must_say_what_took_place_on_its_date(self):
        # found on 1a29240b6 (refute/probe_r8.py): a quote of a bare date - the words naming its event on the line above
        # it or in a table's header, or beside it a weekday or a page number - was believed: the print date, a child's
        # birth date. Each now waits for a person ('no_evidence'), not offered the date: what it is was never shown.
        for page, date, quote in (
                ('Operative report\nPrinted:\n09/20/2026\nThe procedure was performed without complication.',
                 '2026-09-20', '09/20/2026'),
                ('Patient Name     DOB          Printed\nJohn Doe         03/15/1960   09/20/2026\n'
                 'Operative report: the procedure was performed.', '2026-09-20', '09/20/2026'),
                ('Newborn circumcision note\nInfant DOB:\n03/15/2025\nThe procedure was performed.', '2025-03-15',
                 '03/15/2025'),
                ('Operative report\nPrinted:\nMonday, 09/21/2026\nThe procedure was performed.', '2026-09-21',
                 'Monday, 09/21/2026'),
                ('Page 1 of 2   09/20/2026\nThe procedure was performed.', '2026-09-20', 'Page 1 of 2 09/20/2026'),
                ('Operative report\n09/14/2026\nThe procedure was performed.', '2026-09-14', '09/14/2026')):
            with self.subTest(quote=quote):
                strict = dates.service_date([page], today=TODAY)
                self.assertEqual(strict['reason'], 'no_label')
                message = b.answer_message({'date': date, 'quote': quote})
                verdict = dates.verify(dates.read_answer(message), message, texts_of(page), strict, today=TODAY)
                self.assertEqual((verdict['accepted'], verdict['reason'], verdict['date']),
                                 (False, 'no_evidence', None))
        # a quote that says what took place on its date is believed (its words in any case, a soft hyphen in them)
        for page, date, quote in (
                ('Operative report\nThe patient was taken to the operating room on 09/14/2026.\n', '2026-09-14',
                 'taken to the operating room on 09/14/2026'),
                ('Clinic note\nSeen in clinic on 09/14/2026.\n', '2026-09-14', 'Seen in clinic on 09/14/2026'),
                ('Colonoscopy\nPER\u00adFORMED 09/14/2026\n', '2026-09-14', 'PER\u00adFORMED 09/14/2026')):
            with self.subTest(quote=quote):
                strict = dates.service_date([page], today=TODAY)
                message = b.answer_message({'date': date, 'quote': quote})
                verdict = dates.verify(dates.read_answer(message), message, texts_of(page), strict, today=TODAY)
                self.assertTrue(verdict['accepted'], verdict)
        # an event word beside a word of intent names a date that is not the service's: the order, the request, the plan
        page = 'Colonoscopy note\nProcedure ordered 09/10/2026 by the referring office\nThe procedure was performed.'
        for date, quote in (('2026-09-10', 'Procedure ordered 09/10/2026'),):
            message = b.answer_message({'date': date, 'quote': quote})
            verdict = dates.verify(dates.read_answer(message), message, texts_of(page),
                                   dates.service_date([page], today=TODAY), today=TODAY)
            self.assertEqual((verdict['accepted'], verdict['reason']), (False, 'other_event'))
        for word in ('ordered', 'requested', 'planned', 'recommended', 'referred', 'referral', 'booked', 'cancelled',
                     'canceled', 'rescheduled', 'pending', 'proposed'):
            self.assertTrue(dates.OTHER_EVENT.search(f'Procedure {word} 09/10/2026'), word)
        # and a bare quote of a date the strict reader read under a service label (one of its candidates) is believed:
        # the label is the evidence
        page = 'Date of service: 09/14/2026\nProcedure date: 09/13/2026\nThe procedure was performed.'
        strict = dates.service_date([page], today=TODAY)
        self.assertEqual(sorted(strict['candidates']), ['2026-09-13', '2026-09-14'])
        message = b.answer_message({'date': '2026-09-14', 'quote': '09/14/2026'})
        verdict = dates.verify(dates.read_answer(message), message, texts_of(page), strict, today=TODAY)
        self.assertTrue(verdict['accepted'], verdict)
