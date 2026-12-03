"""The bulk upload's independent refutation 1 (/home/claude/cpt-bulk-20261202/REFUTE-1.md: 1 HIGH, 7 MEDIUM, 3 LOW, on
63682b1b9), each finding ported from the refuter's reproductions (refute-1/src/cpt-studio/tests/test_refute1.py and its
probes) into a test that failed there and holds against the repair - the lead's ruling D555: the date settles with no
person only when the strict labelled reader and the AI's read of every file agree; everything else is a person's
one-click confirm that never offers a refused reading; a batch bound to its practice; a batch kept through a sign-in.

Each test goes through the stage or the API as the page and the worker do, so it reads the same on the branch as it was
and as it is. Synthetic notes drawn with reportlab and read back by the branch's own text read; the AI is a fake that
answers what a model in error would; nothing reaches the network."""
import datetime as dt
import io
import uuid

from django.test import override_settings
from django.utils import timezone

from studio import billing, bulk, dates, jobs, models
from tests.support import bulk as b
from tests.support import coding as f
from tests.test_bulk_flow import BulkCase

Round, Job = models.CodingRound, models.Job
TODAY = dt.date(2026, 12, 3)
NOT_FOUND = {'date': None, 'quote': None, 'page': None}


def strict_of(pdf: bytes) -> dict:
    return dates.strict_read(dates.pdf_texts(pdf), today=TODAY)


def split_year_pdf() -> bytes:
    """'DOS: 09/14/20' drawn as one run and '26' as the next (an OCR layer or a filled form's year box)."""
    from reportlab.pdfgen import canvas
    buffer = io.BytesIO()
    page = canvas.Canvas(buffer)
    page.setFont('Helvetica', 11)
    page.drawString(72, 720, 'OPERATIVE REPORT (synthetic)')
    page.drawString(72, 700, 'DOS:')
    page.drawString(102, 700, '09/14/20')
    page.drawString(150, 700, '26')
    page.drawString(72, 680, 'The procedure was performed without complication.')
    page.showPage()
    page.save()
    return buffer.getvalue()


# the post-operative visit of 10/14/2026: its own date under "Date:", the surgery's under its label
POST_OP = b.note('POST-OPERATIVE VISIT (synthetic)', 'Date: 10/14/2026', 'Patient: Synthetic Patient    MRN: 000123',
                 'Procedure: Right total knee arthroplasty', 'Date of surgery: 09/16/2026',
                 'Seen today 4 weeks after surgery. Incision healed. Range of motion 0-110.')
DAY_FIRST = b.note('CLINIC LETTER (synthetic)', 'Patient DOB: 25/12/1960', 'DOS: 03/04/2026', 'Knee pain, improving.')


class RefuteCase(BulkCase):
    def staged(self, pdf, answer, **upload):
        """(the document after its date stage, the job) for ``pdf`` read by an AI answering ``answer``."""
        enc = self.uploaded(pdf, **upload)  # one batch, as the page sends its files: one at a time a person
        coder = self.use(b.DateCoder(b.answered(answer)))
        job = self.run_date()
        return self.read(enc), job, coder

    def row(self, enc):
        return next(row for row in self.client.get('/api/bulk').json()['documents'] if row['id'] == str(enc.pk))

    def settled(self, enc):
        round_ = Round.objects.filter(encounter=enc).order_by('-number').first()
        return enc.user_values.get('service_date'), getattr(round_, 'number', None)


# --- lens 1: the date of service --------------------------------------------------------------------------------------

class F1StrictReaderTests(RefuteCase):
    """F1 HIGH: the strict reader settled another event's labelled date, with no AI and no person."""

    def test_f1_a_post_op_visit_is_never_settled_with_its_surgery_s_date(self):
        enc, job, coder = self.staged(POST_OP, NOT_FOUND)
        read = enc.user_values.get(bulk.DATE_READ_KEY) or {}
        self.assertNotEqual(enc.user_values.get('service_date'), '2026-09-16',
                            f'the visit of 10/14/2026 was settled with the surgery date: job {job.result}, date_read '
                            f'{read}, AI sends {len(coder.sent)}')
        self.assertEqual((enc.state, len(coder.sent)), (bulk.NEEDS_DATE, 1))  # every file read by the AI, once

    def test_f1_nor_when_the_ai_names_the_surgery_too(self):
        """The correlated error: the AI picks the surgery's labelled date as well. The visit's own "Date:" field names
        another date, so the strict reader reads none (D555: dates under two labels) - a person decides."""
        enc, job, _ = self.staged(POST_OP, {'date': '2026-09-16', 'quote': 'Date of surgery: 09/16/2026', 'page': 1})
        self.assertEqual(self.settled(enc), (None, None), job.result)
        self.assertEqual(job.result, {'date': 'needs_person', 'reason': 'unconfirmed'})

    def test_f1_another_event_s_label_at_the_start_of_its_field_is_never_the_date_of_service(self):
        for name, wrong, rows in (
                ('s/p ... (DOS ...)', '2026-09-16',
                 ['ORTHOPEDIC FOLLOW-UP (synthetic)', 'Visit: 10/14/2026', 'Status post right TKA (DOS 09/16/2026).']),
                ('history in parentheses', '2019-05-01',
                 ['CLINIC NOTE (synthetic)', 'Seen 09/14/2026 for abdominal pain.',
                  'Past surgical history: appendectomy (date of surgery 05/01/2019).']),
                ('history after a dash', '2019-05-01',
                 ['CLINIC NOTE (synthetic)', 'Seen 09/14/2026 for abdominal pain.', 'Past surgical history:',
                  'Appendectomy - date of surgery 05/01/2019']),
                ('narrative, after a full stop', '2026-09-16',
                 ['OFFICE VISIT (synthetic)', 'Date: 10/14/2026',
                  'She underwent right TKA. Date of surgery: 09/16/2026. Seen today for her 4-week check.']),
                ('prose wrapped onto a new line', '2019-05-01',
                 ['CLINIC NOTE (synthetic)', 'Seen 09/14/2026 for abdominal pain. History of hernia repair; per the',
                  'date of surgery 05/01/2019 there were no complications.']),
                ('the next visit, after a full stop', '2026-10-14',
                 ['OFFICE VISIT (synthetic)', 'Date: 09/14/2026', 'Plan: return in 4 weeks. Visit date: 10/14/2026.']),
                ('a prior visit\'s field', '2026-08-01',
                 ['CONSULTATION (synthetic)', 'Date: 09/14/2026', 'Last office visit with referring provider:',
                  'Visit date: 08/01/2026']),
                ('two services under one label (probe_list)', '2026-09-14',
                 ['SUPERBILL (synthetic)', 'Date of Service:', '09/14/2026  99213  Office visit',
                  '09/16/2026  99213  Office visit'])):
            with self.subTest(name=name):
                got = strict_of(b.note(*rows))
                self.assertNotEqual(got['date'], wrong, f'{name}: settled {got["date"]} (label {got["label"]}), '
                                                        f'no AI, no person')

    def test_f1_the_window_goes_back_only_two_years_before_the_upload(self):
        for text, expected in (('DOS: 05/01/2019', 'outside_window'), ('DOS: 12/02/2024', 'outside_window'),
                               ('DOS: 12/03/2024', '2024-12-03'), ('DOS: 12/05/2026', 'outside_window')):
            with self.subTest(text=text):
                got = dates.service_date([text], today=TODAY)
                self.assertEqual(got['date'] or got['reason'], expected)
        self.assertEqual(dates.plausible_window(TODAY), (dt.date(2024, 12, 3), dt.date(2026, 12, 4)))
        # counted back from the upload's day, not the read's
        got = dates.service_date(['DOS: 12/03/2024'], today=TODAY, uploaded=dt.date(2026, 12, 5))
        self.assertEqual(got['reason'], 'outside_window')


class F2SplitYearTests(RefuteCase):
    def test_f2_a_year_split_after_its_century_is_never_read_as_a_two_digit_year(self):
        pdf = split_year_pdf()
        line = dates.pdf_texts(pdf)['layout'][0].splitlines()[1]
        enc, job, _ = self.staged(pdf, NOT_FOUND)
        got = enc.user_values.get('service_date')
        self.assertNotEqual(got, '2020-09-14', f'laid out {line!r}: settled {got} ({job.result}), no AI, no person')
        self.assertNotIn('2020-09-14', [item['date'] for item in self.row(enc)['date']['found']])  # nor offered

    def test_f2_nor_is_the_ai_s_quote_of_it_a_date(self):
        enc, job, _ = self.staged(split_year_pdf(), {'date': '2026-09-14', 'quote': 'DOS: 09/14/20 26', 'page': 1})
        self.assertEqual(self.settled(enc), (None, None), job.result)
        self.assertIsNone(self.row(enc)['date']['suggested'])


class F3DifferentFamiliesTests(RefuteCase):
    """F3: two labelled dates of different label families - the AI's pick of either was believed."""

    def test_f3_the_ai_s_pick_of_the_surgery_date_in_a_post_op_visit_is_not_believed(self):
        for name, rows, quote in (
                ('date of visit / date of surgery',
                 ['POST-OPERATIVE VISIT (synthetic)', 'Date of visit: 10/14/2026', 'Date of surgery: 09/16/2026'],
                 'Date of surgery: 09/16/2026'),
                ('visit date / DOS (the surgery)',
                 ['ORTHOPEDIC FOLLOW-UP (synthetic)', 'Visit date: 10/14/2026', 'DOS: 09/16/2026 (right TKA)'],
                 'DOS: 09/16/2026')):
            with self.subTest(name=name):
                Job.objects.filter(kind=jobs.CODE, state=Job.QUEUED).update(state=Job.CANCELLED)  # the last case's round
                enc, job, _ = self.staged(b.note(*rows), {'date': '2026-09-16', 'quote': quote, 'page': 1})
                got = enc.user_values.get('service_date')
                self.assertNotEqual(got, '2026-09-16', f'{name}: the AI\'s wrong pick settled {got} ({job.result})')
                # a person decides, the visit's labelled date beside the AI's pick
                row = self.row(enc)
                self.assertIn('2026-10-14', [item['date'] for item in row['date']['found']])


class F4OffTheLineTests(RefuteCase):
    """F4: the words naming the date's event stand in a table's header while the row holds an evidence word."""

    def test_f4_a_row_date_under_a_header_naming_another_event_is_not_believed(self):
        for name, date, quote, rows in (
                ('"Last done" over an eye exam', '2025-03-15', 'Diabetic eye exam 03/15/2025',
                 [[(72, 'ANNUAL VISIT (synthetic)')], [(72, 'Date: 09/14/2026')],
                  [(72, 'Health maintenance'), (300, 'Last done')], [(72, 'Diabetic eye exam'), (300, '03/15/2025')],
                  [(72, 'Colonoscopy'), (300, '06/01/2021')]]),
                ('"Printed" over an office visit row', '2026-09-20', 'Office visit 09/20/2026',
                 [[(72, 'VISIT SUMMARY (synthetic)')], [(72, 'Patient Name'), (220, 'Visit type'), (380, 'Printed')],
                  [(72, 'Synthetic Patient'), (220, 'Office visit'), (380, '09/20/2026')],
                  [(72, 'Seen 09/14/2026 for knee pain.')]])):
            with self.subTest(name=name):
                enc, job, _ = self.staged(b.draw(rows), {'date': date, 'quote': quote, 'page': 1})
                self.assertNotEqual(enc.user_values.get('service_date'), date, f'{name}: settled through the stage: '
                                                                               f'{job.result}')
                self.assertEqual(enc.state, bulk.NEEDS_DATE)


class F5HeadingLineTests(RefuteCase):
    """F5: an evidence word on another line of the quote; BIRTH missed "Birthdate" and "Birthday"."""

    def test_f5_a_heading_line_is_not_the_evidence_of_the_next_line_s_date(self):
        enc, job, _ = self.staged(b.note('Office Visit', 'DOI: 03/15/2025', 'Date: 09/14/2026', 'Employer: Synthetic Co.'),
                                  {'date': '2025-03-15', 'quote': 'Office Visit DOI: 03/15/2025', 'page': 1})
        self.assertNotEqual(enc.user_values.get('service_date'), '2025-03-15',
                            f'the date of injury believed through the heading above it: {job.result}')
        self.assertIsNone(self.row(enc)['date']['suggested'])  # the date the note labels as the injury's: not offered

    def test_f5_a_birth_date_is_never_believed_whatever_its_word(self):
        for rows, quote in (
                (['WELL CHILD VISIT (synthetic)', 'Well child visit    Birthdate: 03/15/2025',
                  'Seen today for the 18-month check.'], 'Well child visit Birthdate: 03/15/2025'),
                (['NEWBORN EXAM (synthetic)', 'Newborn exam - Birthday 03/15/2025', 'Normal exam.'],
                 'Newborn exam - Birthday 03/15/2025')):
            with self.subTest(quote=quote):
                enc, job, _ = self.staged(b.note(*rows), {'date': '2025-03-15', 'quote': quote, 'page': 1})
                self.assertNotEqual(enc.user_values.get('service_date'), '2025-03-15', job.result)
                self.assertIsNone(self.row(enc)['date']['suggested'])


class F6PickTests(RefuteCase):
    """F6: the person was offered, with one click, dates the reading refused - under a sentence contradicting them."""

    def test_f6_the_refused_us_reading_is_never_offered_as_a_pick(self):
        enc, job, _ = self.staged(DAY_FIRST, NOT_FOUND)
        self.assertEqual(enc.state, bulk.NEEDS_DATE, job.result)
        row = self.row(enc)
        offered = [item['date'] for item in row['date']['found']] + (
            [row['date']['suggested']['date']] if row['date']['suggested'] else [])
        self.assertNotIn('2026-03-04', offered, f'reason shown {row["date"]["reason"]!r}; offered as a pick: '
                                                f'{row["date"]["found"]}')
        # what is offered is read as the note writes it, day first, and the page is told so
        self.assertEqual((offered, row['date']['reason'], row['date']['day_first']), (['2026-04-03'], 'day_first', True))

    def test_f6_a_date_the_page_itself_calls_another_event_s_is_never_offered_as_a_pick(self):
        enc, job, _ = self.staged(b.note('CLINIC NOTE (synthetic)', 'Knee pain since the date of surgery 09/16/2026.',
                                         'Examined today.'),
                                  {'date': '2026-09-16', 'quote': 'the date of surgery 09/16/2026', 'page': 1})
        row = self.row(enc)
        self.assertIsNone(row['date']['suggested'], f'{job.result}: offered {row["date"]["suggested"]} under the reason '
                                                    f'{row["date"]["reason"]!r}')
        self.assertEqual((row['date']['reason'], row['date']['found']), ('other_event', []))


class F7CutDateTests(RefuteCase):
    def test_f7_a_quote_whose_date_is_cut_out_of_a_longer_date_is_not_believed(self):
        enc, job, _ = self.staged(b.note('OFFICE NOTE (synthetic)', 'Seen in clinic 09/14/2026 for knee pain.'),
                                  {'date': '2020-09-14', 'quote': 'Seen in clinic 09/14/20', 'page': 1})
        self.assertNotEqual(enc.user_values.get('service_date'), '2020-09-14',
                            f'"09/14/20" cut out of "09/14/2026" believed as 2020-09-14: {job.result}')
        self.assertIsNone(self.row(enc)['date']['suggested'])  # nor offered


class L1CommonHeadersTests(RefuteCase):
    """L1 LOW: 10 of the refuter's 14 common headers went to a person who must type the date, with nothing offered."""

    HEADERS = ['Date: 09/14/2026', 'Note date: 09/14/2026', 'Clinic date: 09/14/2026', 'Appointment: 09/14/2026',
               'Date of consultation: 09/14/2026', 'Consult date: 09/14/2026', 'Admission date: 09/14/2026',
               'Date of admission: 09/14/2026', 'Collection date: 09/14/2026', 'Date/Time: 09/14/2026 10:30',
               'Exam date: 09/14/2026', 'Operative date: 09/14/2026', 'Seen: 09/14/2026', '09/14/2026']

    def test_l1_each_common_header_settles_or_reaches_a_one_click_confirm(self):
        outcomes = {}
        for header in self.HEADERS:
            quote = header.replace(' 10:30', '')
            enc, job, _ = self.staged(b.note('CLINICAL NOTE (synthetic)', header, 'Assessment and plan: synthetic.'),
                                      {'date': '2026-09-14', 'quote': quote, 'page': 1})
            suggested = self.row(enc)['date']['suggested'] if enc.state == bulk.NEEDS_DATE else None
            outcomes[header] = ('settled' if enc.user_values.get('service_date') == '2026-09-14' else
                                'one click' if suggested and suggested['date'] == '2026-09-14' else
                                f'typed ({job.result.get("reason")})')
        # every header with words reaches the one click; a bare date shows a person nothing of what it is, so it is
        # never filled in (dates.verify: quote_without_words)
        expected = {header: 'one click' for header in self.HEADERS[:-1]}
        expected['09/14/2026'] = 'typed (unchecked)'
        self.assertEqual(outcomes, expected)


# --- lens 4: the batch and access -------------------------------------------------------------------------------------

class X1PracticeTests(RefuteCase):
    def test_x1_a_batch_s_later_files_never_land_in_another_practice(self):
        """A member of two practices (A, the older membership; B) uploads a batch for A; A's owner turns their access to
        A off mid-batch (their sessions stay: they still have B). The page posts the rest, naming the batch's practice."""
        member_b = models.Membership.objects.create(user=self.reviewer, workspace=self.other_ws,
                                                    role=models.Membership.REVIEWER, active=True)
        first = self.uploaded(b.note('OFFICE NOTE 1 (synthetic)', 'Seen.'))
        self.assertEqual(first.workspace_id, self.ws.pk)
        models.Membership.objects.filter(user=self.reviewer, workspace=self.ws).update(active=False)
        second = self.upload(b.note('OFFICE NOTE 2 (synthetic)', 'Seen.'))  # the same batch, the same page
        stored = (models.Encounter.objects.get(pk=second.json()['id']).workspace_id
                  if second.status_code in (200, 201) else None)
        self.assertNotEqual(stored, self.other_ws.pk,
                            f'file 2 of batch {self.batch} (practice A\'s) answered {second.status_code} and was stored '
                            f'in practice B ({member_b.workspace.name}), beside file 1 in A')
        self.assertEqual((second.status_code, second.json()['error']), (403, bulk.BATCH_ACCESS_TEXT))
        self.assertEqual(models.Encounter.objects.filter(workspace=self.other_ws).count(), 0)

    def test_x1_the_practice_is_read_again_under_its_lock_as_the_file_is_stored(self):
        """Access ended between the view's check and the store: the transaction that would store the file reads the
        membership under its row lock and stores nothing."""
        from studio import intake
        real = intake._create

        def access_ends_first(membership, *args, **kwargs):
            models.Membership.objects.filter(pk=membership.pk).update(active=False)
            return real(membership, *args, **kwargs)
        self.uploaded(b.note('OFFICE NOTE 1 (synthetic)', 'Seen.'))
        from unittest import mock
        with mock.patch.object(intake, '_create', side_effect=access_ends_first):
            answer = self.upload(b.note('OFFICE NOTE 2 (synthetic)', 'Seen.'))
        self.assertEqual((answer.status_code, models.Encounter.objects.count()), (403, 1))

    def test_x1_a_batch_names_one_practice(self):
        models.Membership.objects.create(user=self.reviewer, workspace=self.other_ws, role=models.Membership.REVIEWER,
                                         active=True)
        self.uploaded(b.note('OFFICE NOTE 1 (synthetic)', 'Seen.'))
        moved = self.upload(b.note('OFFICE NOTE 2 (synthetic)', 'Seen.'), workspace=self.other_ws.pk)
        self.assertEqual(moved.status_code, 409, moved.content[:200])
        self.assertEqual(moved.json()['error'], bulk.BATCH_OTHER_PRACTICE_TEXT)
        for value in (None, 'not-a-practice'):
            with self.subTest(workspace=value):
                answer = b.upload(self.client, b.note('OFFICE NOTE 3 (synthetic)'), batch=uuid.uuid4(), workspace=value)
                self.assertEqual((answer.status_code, answer.json().get('error')), (400, bulk.BATCH_PRACTICE_TEXT))
        self.assertEqual(models.Encounter.objects.count(), 1)


@override_settings(BILLING='enforce')
class X3SameBatchTests(RefuteCase):
    def pay(self, cents):
        account = billing.account_for(self.ws, create=True)
        return billing.record_payment(account, amount_cents=cents, paid_by=billing.CHECK, reference='Check 3003',
                                      received_on=timezone.now().date(), requested_by='Dr Synthetic, by phone',
                                      by=f.user('synthetic-billing-operator-x3'), nonce=str(uuid.uuid4()))

    def test_x3_a_file_the_batch_already_holds_is_answered_as_uploaded_with_no_second_hold_coding_or_charge(self):
        self.pay(4000)
        note = b.note('OFFICE NOTE (synthetic)', 'Seen in clinic.')
        first = self.uploaded(note)
        again = self.upload(note)  # chosen again after a sign-in: a new page, a new attempt key, the same batch
        self.assertEqual((again.status_code, again.json()), (200, {'id': str(first.pk), 'already_uploaded': True}),
                         'a second document made of a file the batch already holds')
        self.assertEqual((models.Encounter.objects.count(), models.BillableDocument.objects.count(),
                          Job.objects.filter(kind=jobs.DATE).count()), (1, 1, 1))
        self.assertEqual(billing.figures(billing.account_for(self.ws)).held_cents, 800)  # one hold, never two
