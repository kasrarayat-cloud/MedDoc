"""The bulk upload's independent refutation 1 (/home/claude/cpt-bulk-20261202/REFUTE-1.md: 1 HIGH, 7 MEDIUM, 3 LOW, on
63682b1b9), each finding ported from the refuter's reproductions (refute-1/src/cpt-studio/tests/test_refute1.py and its
probes) into a test that failed there, held against the lead's ruling D555's repair (c0f58795) and holds against the
owner's D566, D567 and D568 (repair 2): the date is decided by three Fable reads - A the text read, B the page read, the
referee C - and settles with no person only when A and B agree, or the referee is sure of a date one of them gave; a
batch bound to its practice; a batch kept through a sign-in.

Repair 2 removed the strict labelled reader (D568), so the tests here that only pinned that reader - REFUTE-1's F1
field shapes and window read by the reader alone, F2's quote read by its date grammar, F6's day-first offers - went with
it (REPAIR-2.md section 3); each end-to-end reproduction stays, through the stage or the API as the page and the worker
do. Synthetic notes drawn with reportlab and read back by the branch's own text read; the AI is a fake answering each
read as a model in error would; nothing reaches the network."""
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


class RefuteCase(BulkCase):
    def staged(self, pdf, answer, *, view=None, referee=None, **upload):
        """(the document after its date stage, the job, the coder) for ``pdf`` read by an AI answering ``answer`` as
        read A, ``view`` as read B (none: the pages show no date) and ``referee`` as read C."""
        Job.objects.filter(kind=jobs.CODE, state=Job.QUEUED).update(state=Job.CANCELLED)  # an earlier case's round
        enc = self.uploaded(pdf, **upload)  # one batch, as the page sends its files: one at a time a person
        coder = self.use(b.DateCoder(b.answered(answer), view=view or b.unseen(), referee=referee))
        job = self.run_date()
        return self.read(enc), job, coder

    def row(self, enc):
        # its batch's row: the practice's waiting documents are no list of the bulk page's any more (the lead's D630)
        rows = self.client.get(f'/api/bulk?batch={enc.user_values["batch"]}').json()['documents']
        return next(row for row in rows if row['id'] == str(enc.pk))

    def settled(self, enc):
        round_ = Round.objects.filter(encounter=enc).order_by('-number').first()
        return enc.user_values.get('service_date'), getattr(round_, 'number', None)


# --- lens 1: the date of service --------------------------------------------------------------------------------------

class F1PostOpTests(RefuteCase):
    """F1 HIGH: another event's labelled date settled the visit with no AI and no person (the strict reader alone)."""

    def test_f1_a_post_op_visit_is_never_settled_with_its_surgery_s_date(self):
        enc, job, coder = self.staged(POST_OP, NOT_FOUND)
        self.assertNotEqual(enc.user_values.get('service_date'), '2026-09-16', job.result)
        self.assertEqual((enc.state, coder.reads), (bulk.NEEDS_DATE, ['a', 'b']))  # no read found it: a person

    def test_f1_nor_when_read_a_names_the_surgery_too(self):
        """The correlated error: read A picks the surgery's labelled date; read B sees the visit's own date; the
        referee settles the visit's."""
        enc, job, coder = self.staged(POST_OP, {'date': '2026-09-16', 'quote': 'Date of surgery: 09/16/2026', 'page': 1},
                                      view=b.seen('2026-10-14', 'Date: 10/14/2026'),
                                      referee=b.ruled('2026-10-14', 'Date: 10/14/2026'))
        self.assertEqual(self.settled(enc), ('2026-10-14', 1), job.result)
        self.assertEqual(coder.reads, ['a', 'b', 'c'])


class F2SplitYearTests(RefuteCase):
    def test_f2_a_year_split_after_its_century_is_never_read_as_a_two_digit_year(self):
        pdf = split_year_pdf()
        enc, job, _ = self.staged(pdf, NOT_FOUND)
        self.assertNotEqual(enc.user_values.get('service_date'), '2020-09-14', job.result)
        offered = [item['date'] for item in self.row(enc)['date']['found']]
        self.assertNotIn('2020-09-14', offered)  # nor offered


class F3DifferentFamiliesTests(RefuteCase):
    """F3: two labelled dates of different label families - the AI's pick of either was believed."""

    def test_f3_read_a_s_pick_of_the_surgery_date_in_a_post_op_visit_is_not_settled(self):
        for name, rows, quote, visit in (
                ('date of visit / date of surgery',
                 ['POST-OPERATIVE VISIT (synthetic)', 'Date of visit: 10/14/2026', 'Date of surgery: 09/16/2026'],
                 'Date of surgery: 09/16/2026', 'Date of visit: 10/14/2026'),
                ('visit date / DOS (the surgery)',
                 ['ORTHOPEDIC FOLLOW-UP (synthetic)', 'Visit date: 10/14/2026', 'DOS: 09/16/2026 (right TKA)'],
                 'DOS: 09/16/2026', 'Visit date: 10/14/2026')):
            with self.subTest(name=name):
                enc, job, _ = self.staged(b.note(*rows), {'date': '2026-09-16', 'quote': quote, 'page': 1},
                                          view=b.seen('2026-10-14', visit),
                                          referee=b.ruled('2026-10-14', visit, sure=False))
                self.assertNotEqual(enc.user_values.get('service_date'), '2026-09-16', job.result)
                # a person decides, the visit's date suggested, read A's pick beside it
                row = self.row(enc)
                self.assertEqual((row['date']['suggested']['date'], [item['date'] for item in row['date']['found']]),
                                 ('2026-10-14', ['2026-09-16']))


class F4OffTheLineTests(RefuteCase):
    """F4: the words naming the date's event stand in a table's header while the row holds an evidence word."""

    def test_f4_a_row_date_under_a_header_naming_another_event_is_not_settled(self):
        for name, date, quote, visit, rows in (
                ('"Last done" over an eye exam', '2025-03-15', 'Diabetic eye exam 03/15/2025', 'Date: 09/14/2026',
                 [[(72, 'ANNUAL VISIT (synthetic)')], [(72, 'Date: 09/14/2026')],
                  [(72, 'Health maintenance'), (300, 'Last done')], [(72, 'Diabetic eye exam'), (300, '03/15/2025')],
                  [(72, 'Colonoscopy'), (300, '06/01/2021')]]),
                ('"Printed" over an office visit row', '2026-09-20', 'Office visit 09/20/2026', 'Seen 09/14/2026',
                 [[(72, 'VISIT SUMMARY (synthetic)')], [(72, 'Patient Name'), (220, 'Visit type'), (380, 'Printed')],
                  [(72, 'Synthetic Patient'), (220, 'Office visit'), (380, '09/20/2026')],
                  [(72, 'Seen 09/14/2026 for knee pain.')]])):
            with self.subTest(name=name):
                enc, job, _ = self.staged(b.draw(rows), {'date': date, 'quote': quote, 'page': 1},
                                          view=b.seen('2026-09-14', visit), referee=b.ruled('2026-09-14', visit))
                self.assertEqual(enc.user_values.get('service_date'), '2026-09-14', f'{name}: {job.result}')


class F5HeadingLineTests(RefuteCase):
    """F5: an evidence word on another line of the quote; BIRTH missed "Birthdate" and "Birthday"."""

    def test_f5_the_date_of_injury_under_a_heading_is_not_settled(self):
        enc, job, _ = self.staged(b.note('Office Visit', 'DOI: 03/15/2025', 'Date: 09/14/2026', 'Employer: Synthetic Co.'),
                                  {'date': '2025-03-15', 'quote': 'Office Visit DOI: 03/15/2025', 'page': 1},
                                  view=b.seen('2026-09-14', 'Date: 09/14/2026'), referee=b.ruled('2026-09-14', 'Date: 09/14/2026'))
        self.assertEqual(enc.user_values.get('service_date'), '2026-09-14', job.result)

    def test_f5_a_birth_date_is_never_settled_whatever_its_word(self):
        for rows, quote in (
                (['WELL CHILD VISIT (synthetic)', 'Well child visit    Birthdate: 03/15/2025',
                  'Seen today for the 18-month check.'], 'Well child visit Birthdate: 03/15/2025'),
                (['NEWBORN EXAM (synthetic)', 'Newborn exam - Birthday 03/15/2025', 'Normal exam.'],
                 'Newborn exam - Birthday 03/15/2025')):
            with self.subTest(quote=quote):
                enc, job, _ = self.staged(b.note(*rows), {'date': '2025-03-15', 'quote': quote, 'page': 1},
                                          view=b.seen('2025-03-15', quote, event='the child\'s birth',
                                                      this_encounter=False),
                                          referee=b.ruled(None, sure=False, reason='The visit\'s date is not shown.'))
                self.assertNotEqual(enc.user_values.get('service_date'), '2025-03-15', job.result)
                self.assertEqual(enc.state, bulk.NEEDS_DATE)


class F6PickTests(RefuteCase):
    """F6: the person was offered, with one click, dates the reading refused - under a sentence contradicting them."""

    def test_f6_a_date_the_note_gives_for_the_surgery_is_never_settled_and_is_shown_with_its_words(self):
        enc, job, _ = self.staged(b.note('CLINIC NOTE (synthetic)', 'Knee pain since the date of surgery 09/16/2026.',
                                         'Examined today.'),
                                  {'date': '2026-09-16', 'quote': 'the date of surgery 09/16/2026', 'page': 1},
                                  referee=b.ruled(None, sure=False, reason='The visit\'s own date is not shown.'))
        row = self.row(enc)
        self.assertEqual((enc.state, row['date']['reason'], row['date']['suggested']), (bulk.NEEDS_DATE, 'unsure', None))
        self.assertEqual(row['date']['found'], [{'date': '2026-09-16', 'quote': 'the date of surgery 09/16/2026',
                                                 'read': 'a', 'event': None, 'this_encounter': None}])


class F7CutDateTests(RefuteCase):
    def test_f7_a_quote_whose_date_is_cut_out_of_a_longer_date_is_not_believed(self):
        enc, job, _ = self.staged(b.note('OFFICE NOTE (synthetic)', 'Seen in clinic 09/14/2026 for knee pain.'),
                                  {'date': '2020-09-14', 'quote': 'Seen in clinic 09/14/20', 'page': 1},
                                  referee=b.ruled(None, sure=False))
        self.assertNotEqual(enc.user_values.get('service_date'), '2020-09-14', job.result)
        self.assertIsNone(self.row(enc)['date']['suggested'])  # nor offered
        self.assertEqual(self.row(enc)['date']['found'], [])


class L1CommonHeadersTests(RefuteCase):
    """L1 LOW: 10 of the refuter's 14 common headers went to a person who must type the date, with nothing offered."""

    HEADERS = ['Date: 09/14/2026', 'Note date: 09/14/2026', 'Clinic date: 09/14/2026', 'Appointment: 09/14/2026',
               'Date of consultation: 09/14/2026', 'Consult date: 09/14/2026', 'Admission date: 09/14/2026',
               'Date of admission: 09/14/2026', 'Collection date: 09/14/2026', 'Date/Time: 09/14/2026 10:30',
               'Exam date: 09/14/2026', 'Operative date: 09/14/2026', 'Seen: 09/14/2026', '09/14/2026']

    def test_l1_each_common_header_read_alike_by_both_reads_settles(self):
        outcomes = {}
        for header in self.HEADERS:
            quote = header.replace(' 10:30', '')
            enc, job, _ = self.staged(b.note('CLINICAL NOTE (synthetic)', header, 'Assessment and plan: synthetic.'),
                                      {'date': '2026-09-14', 'quote': quote, 'page': 1},
                                      view=b.seen('2026-09-14', header))
            outcomes[header] = 'settled' if enc.user_values.get('service_date') == '2026-09-14' else job.result
        self.assertEqual(outcomes, {header: 'settled' for header in self.HEADERS})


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
