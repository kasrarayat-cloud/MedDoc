"""The bulk upload's independent refutation 2 (the multi-lens workflow wf_1b0c2e7b-bca, on c0f58795: 23 confirmed, 5
HIGH, 10 MEDIUM, 8 LOW; the lead's D565), each finding ported from its lens's reproduction (refute-2/wrongdate,
overconfirm, batch and page) into a test that fails on c0f58795 and holds against repair 2 - the owner's D566, D567 and
D568: the date decided by three Fable reads (A the text read, B the page read - the PDF as a person sees it printed -,
and the referee C), settled with no person only when A and B agree or the referee is sure of a date one of them gave,
else a person; no list of labels or words anywhere.

The HIGHs (WD-1 to WD-4, OC1) were one class: the text reads blind to what a person sees (a Form XObject header or
footer, a rotated or scanned page, a filled form field) or to a date in a form a grammar never read, with the AI erring
on another event's labelled date. Each now ends with the right date through read B seeing what the text missed - B
answered as a reader of the rendered page would answer - and, A and B disagreeing, through the referee (sure: settled;
unsure: a person, the referee's pick prefilled), never the wrong date settled. Synthetic notes drawn with reportlab (and
PIL for a scanned page), read back by the branch's own text read; nothing reaches the network."""
import datetime as dt
import io
import json
import uuid
from datetime import timedelta
from unittest import mock

from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.test import TestCase, override_settings
from django.utils import timezone

from studio import bulk, dates, intake, jobs, models, state
from tests.support import bulk as b
from tests.support import coding as f
from tests.support import rounds as r
from tests.test_bulk_refute1 import RefuteCase

Round, Job = models.CodingRound, models.Job
SURGERY = {'date': '2026-09-16', 'quote': 'Date of surgery: 09/16/2026', 'page': 1}  # read A erring with the label
BODY = ['Chief complaint: post-operative check, right knee.', 'Procedure: right total knee arthroplasty.',
        'Date of surgery: 09/16/2026', 'Incision healed. Range of motion 0-110. Continue therapy.']


# --- the lens's notes (refute-2/wrongdate/src/cpt-studio/tests/test_refute2_wrongdate.py), drawn the same way --------

def ehr_print_with_form_header() -> bytes:
    """WD-1 (a): the post-op visit of 10/14/2026 printed with its running header and footer drawn as Form XObjects."""
    from reportlab.pdfgen import canvas
    buffer = io.BytesIO()
    page = canvas.Canvas(buffer)
    page.beginForm('header')
    page.setFont('Helvetica', 10)
    page.drawString(72, 760, 'VALLEY ORTHOPAEDICS (synthetic)    OFFICE VISIT')
    page.drawString(72, 746, 'Patient: Synthetic Patient   DOB: 01/02/1960   Encounter Date: 10/14/2026')
    page.endForm()
    page.beginForm('footer')
    page.setFont('Helvetica', 9)
    page.drawString(72, 40, 'Electronically signed by Dr Synthetic on 10/14/2026 16:02   Printed 10/15/2026')
    page.endForm()
    page.doForm('header')
    page.doForm('footer')
    page.setFont('Helvetica', 11)
    y = 700
    for line in BODY:
        page.drawString(72, y, line)
        y -= 16
    page.showPage()
    page.save()
    return buffer.getvalue()


def copied_forward_dos_with_form_header() -> bytes:
    """WD-1 (b): the header (a Form XObject) names the encounter 10/14/2026; the body carries 'Date of Service:
    09/16/2026' forward from the operative note."""
    from reportlab.pdfgen import canvas
    buffer = io.BytesIO()
    page = canvas.Canvas(buffer)
    page.beginForm('header')
    page.setFont('Helvetica', 10)
    page.drawString(72, 760, 'VALLEY ORTHOPAEDICS (synthetic)    PROGRESS NOTE')
    page.drawString(72, 746, 'Patient: Synthetic Patient   Encounter Date: 10/14/2026   Provider: Dr Synthetic')
    page.endForm()
    page.doForm('header')
    page.setFont('Helvetica', 11)
    y = 700
    for line in ('Date of Service: 09/16/2026', 'Procedure: right total knee arthroplasty.',
                 'Subjective: four weeks after surgery, pain controlled.', 'Plan: continue therapy.'):
        page.drawString(72, y, line)
        y -= 16
    page.showPage()
    page.save()
    return buffer.getvalue()


def p1_moved(where: str) -> bytes:
    """WD-1 (c): REPAIR-1's attack note P1 with its visit line moved into a Form XObject, or rotated."""
    from reportlab.pdfgen import canvas
    title, visit, surgery, after = ('POST-OPERATIVE VISIT (synthetic)', 'Seen on 10/14/2026, four weeks after surgery.',
                                    'Date of surgery: 09/16/2026', 'Incision healed.')
    buffer = io.BytesIO()
    page = canvas.Canvas(buffer)
    page.setFont('Helvetica', 11)
    page.drawString(72, 720, title)
    if where == 'form xobject':
        page.beginForm('visit')
        page.setFont('Helvetica', 11)
        page.drawString(72, 704, visit)
        page.endForm()
        page.doForm('visit')
    else:
        page.saveState()
        page.translate(40, 300)
        page.rotate(90)
        page.drawString(0, 0, visit)
        page.restoreState()
    page.setFont('Helvetica', 11)
    page.drawString(72, 688, surgery)
    page.drawString(72, 672, after)
    page.showPage()
    page.save()
    return buffer.getvalue()


def scanned_visit_then_typed_summary() -> bytes:
    """WD-1 (d): page 1 the scanned visit of 10/14/2026 (an image, no text layer), page 2 a typed operative summary."""
    from PIL import Image, ImageDraw
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen import canvas
    lines = ['POST-OPERATIVE VISIT', 'Seen 10/14/2026, four weeks after surgery.', 'Incision healed.']
    image = Image.new('RGB', (1200, 60 + 40 * len(lines)), 'white')
    draw = ImageDraw.Draw(image)
    for index, line in enumerate(lines):
        draw.text((20, 20 + 40 * index), line, fill='black')
    png = io.BytesIO()
    image.save(png, format='PNG')
    png.seek(0)
    buffer = io.BytesIO()
    page = canvas.Canvas(buffer)
    page.drawImage(ImageReader(png), 36, 400, width=540, height=27 * (2 + len(lines)))
    page.showPage()
    page.setFont('Helvetica', 11)
    y = 720
    for line in ['OPERATIVE SUMMARY (synthetic, attached)', 'Procedure: right total knee arthroplasty',
                 'Date of surgery: 09/16/2026', 'Surgeon: Dr Synthetic']:
        page.drawString(72, y, line)
        y -= 16
    page.showPage()
    page.save()
    return buffer.getvalue()


def filled_form() -> bytes:
    """WD-1 (e): the visit date a filled form field (an AcroForm widget a viewer shows; pypdf's text reads do not)."""
    from reportlab.pdfgen import canvas
    buffer = io.BytesIO()
    page = canvas.Canvas(buffer)
    page.setFont('Helvetica', 11)
    page.drawString(72, 720, 'POST-OPERATIVE VISIT FORM (synthetic)')
    page.drawString(72, 700, 'Seen:')
    page.acroForm.textfield(name='seen', value='10/14/2026', x=110, y=694, width=120, height=16, borderWidth=0,
                            fontName='Helvetica', fontSize=11)
    page.drawString(72, 680, 'Procedure: right total knee arthroplasty.')
    page.drawString(72, 664, 'Date of surgery: 09/16/2026')
    page.showPage()
    page.save()
    return buffer.getvalue()


def post_op(visit_line) -> bytes:
    return b.note('POST-OPERATIVE VISIT (synthetic)', visit_line, *BODY)


class Refute2Case(RefuteCase):
    def ends(self, pdf, *, a, view, referee, truth, wrong):
        """Stage ``pdf`` with the three reads answering ``a``, ``view`` and ``referee``; the document must end settled
        with ``truth`` or waiting for a person, never settled with ``wrong``. (the document, the job, the coder)"""
        enc, job, coder = self.staged(pdf, a, view=view, referee=referee)
        got, number = self.settled(enc)
        self.assertNotEqual(got, wrong, f'SETTLED {got} with no person - job {job.result}, round {number}')
        return enc, job, coder


class HighWrongDateTests(Refute2Case):
    """WD-1 to WD-4 and OC1: read A errs with another event's labelled date (as REPAIR-1's own A1/A2 probes model it);
    read B, answering from the rendered pages, gives the visit's date; the referee sides with B. Each settles the
    visit's date (on c0f58795 each settled 2026-09-16 with no person); an unsure referee leaves it to a person."""

    def visit(self, words, where='the top of the page', page=1):
        return b.seen('2026-10-14', words, where=where, page=page)

    def check(self, pdf, words, **place):
        enc, job, coder = self.ends(pdf, a=SURGERY, view=self.visit(words, **place),
                                    referee=b.ruled('2026-10-14', words, reason='The pages date the visit 10/14/2026; '
                                                    '09/16/2026 is the surgery.'), truth='2026-10-14', wrong='2026-09-16')
        self.assertEqual(self.settled(enc), ('2026-10-14', 1), job.result)
        read = enc.user_values[bulk.DATE_READ_KEY]
        self.assertEqual((read['source'], read['reads'], coder.reads), (bulk.REFEREE, ['c', 'b'], ['a', 'b', 'c']))
        self.assertEqual(state.latest_round(enc).context['service_date'], '2026-10-14')

    def test_wd1a_an_ehr_print_whose_header_is_a_form_xobject(self):
        pdf = ehr_print_with_form_header()
        self.assertNotIn('10/14/2026', dates.pdf_texts(pdf)['layout'][0], 'control: the layout text lost the header')
        self.check(pdf, 'Encounter Date: 10/14/2026', where='the page header')

    def test_wd1b_a_copied_forward_dos_contradicted_by_the_printed_encounter_date(self):
        enc, job, _ = self.ends(copied_forward_dos_with_form_header(),
                                a={'date': '2026-09-16', 'quote': 'Date of Service: 09/16/2026', 'page': 1},
                                view=self.visit('Encounter Date: 10/14/2026', where='the page header'),
                                referee=b.ruled('2026-10-14', 'Encounter Date: 10/14/2026'), truth='2026-10-14',
                                wrong='2026-09-16')
        self.assertEqual(self.settled(enc), ('2026-10-14', 1), job.result)

    def test_wd1c_p1_s_visit_line_in_a_form_xobject_or_rotated(self):
        for where in ('form xobject', 'rotated'):
            with self.subTest(where=where):
                self.check(p1_moved(where), 'Seen on 10/14/2026, four weeks after surgery.',
                           where='the margin' if where == 'rotated' else 'below the title')

    def test_wd1d_a_scanned_visit_page_beside_a_typed_summary(self):
        pdf = scanned_visit_then_typed_summary()
        self.assertEqual(dates.pdf_texts(pdf)['layout'][0], '', 'control: page 1 has no text layer')
        self.check(pdf, 'Seen 10/14/2026, four weeks after surgery.', where='the scanned visit note')

    def test_wd1e_a_filled_form_field_holding_the_visit_date(self):
        self.check(filled_form(), 'Seen: 10/14/2026', where='the Seen field')

    def test_wd2_and_oc1_the_visit_dated_in_a_form_a_grammar_never_read(self):
        for line in ('Seen: 14-Oct-2026', 'Seen: 14-OCT-26', 'Seen: Oct-14-2026', 'Seen: 14/Oct/2026', 'Seen: 14OCT2026',
                     'Seen: 14th October 2026', 'Seen on the 14th of October, 2026', 'Seen: OCT 14,2026',
                     'Seen 14-Oct-2026 for review.'):
            with self.subTest(form=line):
                self.check(post_op(line), line)

    def test_wd3_a_day_first_visit_date_beside_a_us_surgery_date(self):
        self.check(post_op('Seen: 14/10/2026'), 'Seen: 14/10/2026')

    def test_wd4_an_old_pre_op_evaluation_never_settles_with_its_planned_surgery_date(self):
        today = dates.today_utc()
        first, _ = dates.plausible_window(today)
        seen = first.replace(day=1) - dt.timedelta(days=5)  # just outside the window
        planned = first + dt.timedelta(days=7)  # inside it
        pdf = b.note('PRE-OPERATIVE EVALUATION (synthetic)', f'Seen: {seen:%m/%d/%Y}', f'Surgery date: {planned:%m/%d/%Y}',
                     'Cleared for surgery.')
        enc, job, _ = self.ends(pdf, a={'date': planned.isoformat(), 'quote': f'Surgery date: {planned:%m/%d/%Y}',
                                        'page': 1},
                                view=b.seen(seen.isoformat(), f'Seen: {seen:%m/%d/%Y}'),
                                referee=b.ruled(seen.isoformat(), f'Seen: {seen:%m/%d/%Y}'),
                                truth=seen.isoformat(), wrong=planned.isoformat())
        # older than the window: never settled with no person - the referee's pick prefilled for the person
        self.assertEqual((enc.state, job.result), (bulk.NEEDS_DATE, {'date': 'needs_person', 'reason': 'unsure'}))
        self.assertEqual(self.row(enc)['date']['suggested']['date'], seen.isoformat())

    def test_an_unsure_referee_leaves_each_to_a_person_never_the_wrong_date(self):
        for name, pdf, words in (('a form xobject header', ehr_print_with_form_header(), 'Encounter Date: 10/14/2026'),
                                 ('14-Oct-2026', post_op('Seen: 14-Oct-2026'), 'Seen: 14-Oct-2026')):
            with self.subTest(name=name):
                enc, job, _ = self.ends(pdf, a=SURGERY, view=self.visit(words),
                                        referee=b.ruled('2026-10-14', words, sure=False, reason='Two dates are printed.'),
                                        truth='2026-10-14', wrong='2026-09-16')
                row = self.row(enc)
                self.assertEqual((enc.state, row['date']['reason'], row['date']['suggested']['date']),
                                 (bulk.NEEDS_DATE, 'unsure', '2026-10-14'))
                self.assertEqual([(item['date'], item['read']) for item in row['date']['found']], [('2026-09-16', 'a')])

    def test_wd5_and_oc9_read_a_s_right_read_of_such_a_date_settles_with_read_b(self):
        for line, quote in (('Seen: 14-Oct-2026', 'Seen: 14-Oct-2026'), ('Seen: 14/10/2026', 'Seen: 14/10/2026'),
                            ('Date of Service: 10.14.2026', 'Date of Service: 10.14.2026'),
                            ('Date of Service: 2026/10/14', 'Date of Service: 2026/10/14')):
            with self.subTest(form=line):
                enc, job, coder = self.staged(post_op(line), {'date': '2026-10-14', 'quote': quote, 'page': 1},
                                              view=self.visit(line))
                self.assertEqual((self.settled(enc), job.result, coder.reads),
                                 (('2026-10-14', 1), {'date': 'settled', 'source': bulk.AGREED}, ['a', 'b']))


# --- the overconfirm lens (refute-2/overconfirm/cpt-studio/tests/test_lens_overconfirm.py) --------------------------

VISIT_LABEL_CASES = [
    ('ortho post-op check: "Office Visit Date:"',
     ['ORTHOPEDIC POST-OPERATIVE CHECK', 'Office Visit Date: 10/14/2026', 'Procedure: Right total knee arthroplasty',
      'Date of Surgery: 09/16/2026', 'Seen today 4 weeks after surgery. Incision healed.'],
     '2026-10-14', 'Office Visit Date: 10/14/2026'),
    ('ortho post-op visit: the title over "Date:", quoted with it',
     ['POST-OPERATIVE VISIT', 'Date: 10/14/2026', 'Procedure: Right total knee arthroplasty',
      'Date of Surgery: 09/16/2026', 'Seen today 4 weeks after surgery. Incision healed.'],
     '2026-10-14', 'POST-OPERATIVE VISIT Date: 10/14/2026'),
    ('ortho follow-up: "Return Visit:" (OC3)',
     ['ORTHOPEDICS', 'Return Visit: 11/16/2026', 'Procedure: Left hip hemiarthroplasty', 'Date of Surgery: 10/08/2026',
      'Seen today 6 weeks after surgery. Walking with a cane.'],
     '2026-11-16', 'Return Visit: 11/16/2026'),
    ('neurosurgery follow-up: "Follow-up Visit:" (OC3)',
     ['NEUROSURGERY', 'Follow-up Visit: 11/23/2026', 'Procedure: Anterior cervical discectomy and fusion, C5-C6',
      'Date of Surgery: 10/05/2026', 'Neck pain improved. Fusion progressing on X-ray.'],
     '2026-11-23', 'Follow-up Visit: 11/23/2026'),
    ('a one-line letter header (OC2)', ['RE: Synthetic Patient, DOB: 01/02/1960, DOS: 10/14/2026', 'Dear colleague,'],
     '2026-10-14', 'DOS: 10/14/2026'),
    ('a provider and date on one line (OC2)', ['Provider: Dr. A. Synthetic  Date of Service: 10/14/2026', 'Seen.'],
     '2026-10-14', 'Date of Service: 10/14/2026'),
]

OTHER_EVENT_CASES = [
    ('workers\' comp follow-up: the injury date, quoted from the ER sentence',
     ['ORTHOPEDIC FOLLOW-UP', 'Date: 10/14/2026', 'Date of injury: 09/01/2026',
      'He was seen in the emergency department on 09/01/2026 after a fall at work.', 'Plan: physical therapy.'],
     {'date': '2026-09-01', 'quote': 'seen in the emergency department on 09/01/2026', 'page': 1}, '2026-10-14',
     'Date: 10/14/2026'),
    ('pre-operative evaluation: the scheduled surgery, quoted from the plan',
     ['PRE-OPERATIVE EVALUATION', 'Date: 09/02/2026', 'Surgery scheduled for: 09/16/2026',
      'Plan: right total knee arthroplasty on 09/16/2026.'],
     {'date': '2026-09-16', 'quote': 'right total knee arthroplasty on 09/16/2026', 'page': 1}, '2026-09-02',
     'Date: 09/02/2026'),
    ('GI consultation: the referral date, quoted from the history',
     ['GASTROENTEROLOGY CONSULTATION', 'Date: 10/20/2026', 'Referral date: 09/28/2026',
      'Dr. Referrer saw her in clinic on 09/28/2026 for anemia.', 'Plan: EGD and colonoscopy.'],
     {'date': '2026-09-28', 'quote': 'saw her in clinic on 09/28/2026', 'page': 1}, '2026-10-20', 'Date: 10/20/2026'),
]


class OverconfirmTests(Refute2Case):
    def test_oc2_oc3_the_visit_s_own_label_read_alike_by_both_reads_settles(self):
        """OC2, OC3: the AI's correct read of the visit's own label was withheld as another event's, the surgery's date
        the only one-click offer. No label list decides now: both reads agree, the date settles."""
        for name, rows, truth, quote in VISIT_LABEL_CASES:
            with self.subTest(name=name):
                enc, job, coder = self.staged(b.note(*rows), {'date': truth, 'quote': quote, 'page': 1},
                                              view=b.seen(truth, quote))
                self.assertEqual((self.settled(enc), job.result), ((truth, 1), {'date': 'settled',
                                                                                'source': bulk.AGREED}))

    def test_oc5_another_event_s_date_read_a_took_from_prose_is_never_settled_or_prefilled(self):
        """OC5: a date the note gives for another event (an injury, a scheduled surgery, a referral), read A quoting
        the prose about it, was prefilled for one click. Read B sees the visit's date; the referee sides with it."""
        for name, rows, answer, truth, visit in OTHER_EVENT_CASES:
            with self.subTest(name=name):
                enc, job, _ = self.ends(b.note(*rows), a=answer, view=b.seen(truth, visit),
                                        referee=b.ruled(truth, visit), truth=truth, wrong=answer['date'])
                self.assertEqual(self.settled(enc), (truth, 1), job.result)

    def test_oc6_a_us_note_with_a_stray_day_first_token_settles_its_us_date(self):
        """OC6: a ventilator setting (14/5/40%) or a passport DOB made the whole note 'day first', the AI's right US
        read refused, the only offer the day-first reading. No order is inferred now."""
        for name, rows, truth, quote in (
                ('a ventilator setting', ['NEUROSURGERY ICU PROGRESS NOTE', 'Date of Service: 10/05/2026',
                                          'Post-op day 1 after craniotomy.', 'Vent: AC 14/5/40%, weaning.'],
                 '2026-10-05', 'Date of Service: 10/05/2026'),
                ('insulin', ['ORTHOPEDIC CLINIC NOTE', 'Date of Service: 10/05/2026', 'Humalog 14/8/10 units with meals.'],
                 '2026-10-05', 'Date of Service: 10/05/2026'),
                ('a DOB copied day first', ['ORTHOPEDIC CLINIC NOTE', 'Patient DOB: 25/12/1960 (from the patient\'s '
                                            'passport)', 'DOS: 03/04/2026', 'Seen today for right knee pain.'],
                 '2026-03-04', 'DOS: 03/04/2026')):
            with self.subTest(name=name):
                enc, job, _ = self.staged(b.note(*rows), {'date': truth, 'quote': quote, 'page': 1},
                                          view=b.seen(truth, quote))
                self.assertEqual(self.settled(enc), (truth, 1), job.result)

    def test_oc7_no_sentence_says_unconfirmed_or_another_event_of_a_date_both_reads_gave(self):
        """OC7: 'not confirmed by one date the note labels' said of the one DOS the note labels; 'another event, not
        offered' beside a chip of that very date. Both shapes now settle: no sentence is shown at all."""
        for name, rows, quote, view in (
                ('a DOS and a same-day signature', ['ORTHOPEDIC CLINIC NOTE', 'Date of Service: 10/14/2026',
                                                    'Chief Complaint: Right knee pain.',
                                                    'Electronically Signed: 10/14/2026 16:45'],
                 'Date of Service: 10/14/2026', b.seen('2026-10-14', 'Date of Service: 10/14/2026')),
                ('read A quoting the dictation line', ['OPERATIVE NOTE', 'Date of Surgery: 10/14/2026',
                                                       'Procedure: Right total knee arthroplasty.', 'Dictated: 10/14/2026'],
                 'Dictated: 10/14/2026', b.seen('2026-10-14', 'Date of Surgery: 10/14/2026'))):
            with self.subTest(name=name):
                enc, job, _ = self.staged(b.note(*rows), {'date': '2026-10-14', 'quote': quote, 'page': 1}, view=view)
                self.assertEqual(self.settled(enc), ('2026-10-14', 1), job.result)
                self.assertIsNone(enc.user_values[bulk.DATE_READ_KEY].get('reason'))
        self.assertEqual(set(bulk.WAIT_REASONS) & {'unconfirmed', 'other_event', 'disagrees', 'day_first'}, set())

    def test_oc9_a_correct_read_of_every_common_date_form_settles(self):
        for form in ('14-Oct-2026', '14-OCT-2026', 'Oct-14-2026', '14OCT2026', '10.14.2026', '2026/10/14',
                     '14th October 2026'):
            with self.subTest(form=form):
                quote = f'Date of Service: {form}'
                enc, job, _ = self.staged(b.note('COLONOSCOPY REPORT', quote, 'Findings: Normal colon.'),
                                          {'date': '2026-10-14', 'quote': quote, 'page': 1}, view=b.seen('2026-10-14', quote))
                self.assertEqual(self.settled(enc), ('2026-10-14', 1), job.result)


# --- the batch lens (refute-2/batch/src/cpt-studio/tests/test_refute2_batch.py) ---------------------------------------

def keyless(client, data, *, batch, workspace, name='synthetic-note.pdf', key=None):
    """One file of a batch posted as the page posts it, but with no attempt key (or ``key``, '' for an empty one)."""
    form = {'file': SimpleUploadedFile(name, data, content_type='application/pdf'), 'insurance': 'medicare',
            'batch': str(batch), 'workspace': str(workspace), 'synthetic_attestation': 'yes'}
    if key is not None:
        form['client_key'] = key
    return client.post('/api/encounters', data=form)


class OneBatchAtATimeTests(r.CustomerCase, TestCase):
    """K1: the one-batch rule counted only files that carried an attempt key. Restated for the owner's D636 (one batch at
    a time until it finishes, 409 batch_running, in place of the 60 s spacing's 429): no worker runs here, so the first
    batch's files stay being read."""

    def setUp(self):
        super().setUp()
        self.client = self.client_for(self.reviewer)

    def test_k1_a_second_batch_is_refused_while_the_first_s_files_carry_no_key(self):
        first, second = uuid.uuid4(), uuid.uuid4()
        codes = [keyless(self.client, b.note(f'OFFICE NOTE A{i} (synthetic)'), batch=first, workspace=self.ws.pk)
                 .status_code for i in range(3)]
        answer = b.upload(self.client, b.note('OFFICE NOTE B0 (synthetic)'), batch=second, workspace=self.ws.pk)
        self.assertEqual((codes, answer.status_code), ([201] * 3, 409), answer.content[:200])
        self.assertEqual(answer.json()['details']['bulk'], bulk.BATCH_RUNNING)
        self.assertEqual(models.Encounter.objects.filter(**{'user_values__batch': str(second)}).count(), 0)

    def test_k1b_two_keyless_batches_interleaved_file_by_file_never_run_side_by_side(self):
        first, second = uuid.uuid4(), uuid.uuid4()
        codes = []
        for i in range(4):
            codes.append(keyless(self.client, b.note(f'A{i} (synthetic)'), batch=first, workspace=self.ws.pk).status_code)
            codes.append(keyless(self.client, b.note(f'B{i} (synthetic)'), batch=second, workspace=self.ws.pk).status_code)
        self.assertEqual(codes, [201, 409] * 4)

    def test_k1c_an_empty_key_and_a_fresh_batch_a_file_are_held_the_same(self):
        answers = [keyless(self.client, b.note(f'EMPTY {i} (synthetic)'), batch=uuid.uuid4(), workspace=self.ws.pk,
                           key='').status_code for i in range(4)]
        self.assertEqual(answers, [201, 409, 409, 409])

    def test_k1d_two_first_files_at_one_moment_are_held_under_the_membership_s_lock(self):
        """The rule is read once, by the transaction that would store the second batch's first file, under the person's
        account lock - the upload view reads it no more (REFUTE-11's R11S-4: its early read refused a repeat of an attempt
        already stored), so no read made before the first file's store can let the second through (real threads:
        tests/test_bulk_limits.py's TwoTabsTests)."""
        from django.db import connection
        first, second = uuid.uuid4(), uuid.uuid4()
        self.assertEqual(b.upload(self.client, b.note('FIRST (synthetic)'), batch=first, workspace=self.ws.pk)
                         .status_code, 201)
        real = bulk.running
        calls = []
        outside = len(connection.atomic_blocks)  # the test's own transaction

        def read(user, besides=None):  # (repair 10: the batch being uploaded passed on - R10S-2)
            calls.append(len(connection.atomic_blocks) > outside)  # inside intake's transaction
            return real(user, besides=besides)
        with mock.patch.object(bulk, 'running', side_effect=read):
            answer = b.upload(self.client, b.note('SECOND (synthetic)'), batch=second, workspace=self.ws.pk)
        self.assertEqual((answer.status_code, answer.json()['details']['bulk'], calls), (409, bulk.BATCH_RUNNING, [True]))
        self.assertEqual(models.Encounter.objects.count(), 1)


@b.several_batches
class RoleRaceTests(r.CustomerCase, TestCase):
    def test_x1r_a_role_changed_to_viewer_between_the_check_and_the_store_stores_nothing(self):
        client = self.client_for(self.reviewer)
        batch = uuid.uuid4()
        self.assertEqual(b.upload(client, b.note('OFFICE NOTE 1 (synthetic)'), batch=batch, workspace=self.ws.pk)
                         .status_code, 201)
        real = intake._create

        def role_changes_first(membership, *args, **kwargs):
            models.Membership.objects.filter(pk=membership.pk).update(role=models.Membership.VIEWER)
            return real(membership, *args, **kwargs)
        with mock.patch.object(intake, '_create', side_effect=role_changes_first):
            answer = b.upload(client, b.note('OFFICE NOTE 2 (synthetic)'), batch=batch, workspace=self.ws.pk)
        self.assertEqual((answer.status_code, models.Encounter.objects.count()), (403, 1), answer.content[:200])
        from studio import api
        self.assertEqual(answer.json()['error'], api.REVIEWER_ONLY)


class PersonTests(r.CustomerCase, TestCase):
    """P-PERSON: a batch bound to its practice but not to its person - a colleague signing in on the same browser
    while A's batch runs had A's next file stored under the colleague's name."""

    def test_a_batch_s_files_are_never_taken_under_another_person_s_session(self):
        batch = uuid.uuid4()
        self.assertEqual(b.upload(self.client_for(self.reviewer), b.note('OFFICE VISIT (synthetic)', 'Seen.'),
                                  batch=batch, workspace=self.ws.pk).status_code, 201)
        colleague = f.member(self.ws)
        second = b.upload(self.client_for(colleague), b.note('OFFICE VISIT (synthetic)', 'Seen again.'), batch=batch,
                          workspace=self.ws.pk)
        self.assertEqual((second.status_code, second.json().get('details')), (409, {'bulk': 'batch_person'}),
                         second.content[:200])
        self.assertEqual(second.json()['error'], bulk.BATCH_PERSON_TEXT)
        made = models.Encounter.objects.filter(**{'user_values__batch': str(batch)})
        self.assertEqual(list(made.values_list('created_by', flat=True)), [self.reviewer.pk])


@b.several_batches
class ClosedPracticeTests(r.CustomerCase, TestCase):
    def test_l1_a_closed_practice_s_answer_tells_the_page_to_stop_the_batch(self):
        client = self.client_for(self.reviewer)
        batch = uuid.uuid4()
        self.assertEqual(b.upload(client, b.note('OFFICE NOTE 1 (synthetic)'), batch=batch, workspace=self.ws.pk)
                         .status_code, 201)
        models.Workspace.objects.filter(pk=self.ws.pk).update(closed_at=timezone.now())
        answer = b.upload(client, b.note('OFFICE NOTE 2 (synthetic)'), batch=batch, workspace=self.ws.pk)
        self.assertEqual((answer.status_code, answer.json()),
                         (400, {'error': intake.CLOSED_TEXT, 'details': {'bulk': 'closed'}}))
        self.assertEqual(bulk.BATCH_CLOSED, 'closed')
        single = client.post('/api/encounters', data={'text': 'Synthetic note.', 'synthetic_attestation': 'yes'})
        self.assertEqual((single.status_code, single.json()), (400, {'error': intake.CLOSED_TEXT, 'details': {}}))


@b.several_batches
class AgentConfirmTests(r.CustomerCase, TestCase):
    """A1: the practice's automated account confirmed the AI's prefilled pick, recorded and shown as a person's."""

    def test_a1_an_automated_account_s_confirm_is_refused_and_nothing_is_settled(self):
        reviewer = self.client_for(self.reviewer)
        batch = uuid.uuid4()
        answer = b.upload(reviewer, b.note('POST-OPERATIVE VISIT (synthetic)', 'Seen on 10/14/2026.',
                                           'Date of surgery: 09/16/2026'), batch=batch, workspace=self.ws.pk)
        enc = models.Encounter.objects.get(pk=answer.json()['id'])
        self.use(b.DateCoder(b.answered(SURGERY), view=b.seen('2026-10-14', 'Seen on 10/14/2026.'),
                             referee=b.ruled('2026-09-16', 'Date of surgery: 09/16/2026', sure=False)))
        jobs.run_job(jobs.claim_next())
        enc.refresh_from_db()
        self.assertEqual(enc.state, bulk.NEEDS_DATE)
        agent = self.client_for(self.agent)
        # the pick where it is shown since the lead's D630: the document's own page (its "Needs your date" card)
        pick = agent.get(f'/api/encounters/{enc.pk}').json()['date_read']['suggested']['date']
        self.assertEqual(pick, '2026-09-16')
        confirmed = agent.post('/api/bulk/dates', data=json.dumps({'items': [{'id': str(enc.pk), 'service_date': pick}]}),
                               content_type='application/json')
        enc.refresh_from_db()
        self.assertEqual((confirmed.status_code, enc.state, Round.objects.filter(encounter=enc).exists()),
                         (403, bulk.NEEDS_DATE, False), confirmed.content[:200])


class QueueTests(TestCase):
    """Q1: the worker's four threads simulated over the REAL claim_next (its order, its deadline check), on synthetic
    jobs only: each claimed job runs for its kind's time on a simulated clock (a code job 114 s - live's 1.9
    thread-minutes a document, BUILD.md section 5; a date job 60 s, its two or three reads), then its thread claims the
    next. A practice's batch is a batch document's jobs (its user_values name a batch); a colleague's single upload a
    document of no batch."""

    CODE_S, DATE_S, THREADS = 114, 60, 4

    def setUp(self):
        super().setUp()
        self.t0 = timezone.now().replace(microsecond=0)
        self.batch_doc, self.single_doc = {}, {}
        for name in ('A', 'B', 'C'):
            ws = f.workspace(f'Practice {name}')
            user = f.member(ws)
            for kind, store in (('batch', self.batch_doc), ('single', self.single_doc)):
                enc = f.encounter(ws, user)
                if kind == 'batch':
                    enc.user_values = {'insurance': 'unknown', bulk.BATCH_KEY: str(uuid.uuid4())}
                    enc.save(update_fields=['user_values'])
                f.paste(enc, user)
                store[name] = enc

    def jobs_of(self, enc, kind, count, at_s, deadline=jobs.QUEUE_DEADLINE):
        made = []
        for i in range(count):
            job = jobs.enqueue(kind, encounter=enc, revision=enc.current_revision, key=f'{kind}:{uuid.uuid4()}')
            moment = self.t0 + timedelta(seconds=at_s, milliseconds=i)
            Job.objects.filter(pk=job.pk).update(created_at=moment, deadline_at=moment + deadline)
            made.append(job.pk)
        return made

    def simulate(self, watched=None, then=None):
        """Run the threads until ``watched`` is claimed (its job, the minutes it waited since it was made), or until
        nothing is left. ``watched``: a job's id, or {'pk', 'at'} that ``then`` fills when it makes the job mid-run.
        ``then(job, at)``: called as each job ends (D566's pipeline: a settled date queues its round's code job)."""
        # The rows above stand in this test's own transaction, where autovacuum sees none of them: called by what the
        # tests before this one rolled back, it wrote "no rows" down for both tables, and PostgreSQL then planned every
        # claim for a single job. The figures taken here are of these rows, and ANALYZE's lock, held until the
        # transaction ends, keeps autovacuum off both tables.
        with connection.cursor() as cursor:
            cursor.execute('ANALYZE studio_job, studio_encounter')
        holder = watched if isinstance(watched, dict) else {'pk': watched, 'at': self.t0}
        clock = {'now': self.t0}
        fake = mock.Mock(now=lambda: clock['now'])
        running = []
        with mock.patch.object(jobs, 'timezone', fake):
            def claim():
                while True:
                    job = jobs.claim_next()
                    if job is None or job.state == Job.RUNNING or job.pk == holder['pk']:
                        return job

            def take():
                job = claim()
                if job is None:
                    return None
                if job.pk == holder['pk']:
                    return job
                running.append((clock['now'] + timedelta(seconds=self.CODE_S if job.kind == jobs.CODE else self.DATE_S),
                                job.pk))
                return None
            for _ in range(self.THREADS):
                found = take()
                if found is not None:
                    return found, 0.0
            while running:
                running.sort()
                ends, done = running.pop(0)
                clock['now'] = ends
                Job.objects.filter(pk=done).update(state=Job.SUCCEEDED, finished_at=ends)
                if then:
                    then(Job.objects.get(pk=done), ends)
                found = take()
                if found is not None:
                    return found, (clock['now'] - holder['at']).total_seconds() / 60
        return None, (clock['now'] - self.t0).total_seconds() / 60

    def test_q1_a_colleague_s_single_upload_is_not_kept_behind_its_own_practice_s_batch(self):
        self.jobs_of(self.batch_doc['A'], jobs.CODE, 200, 0)  # a one-click confirm of 200 dates: 200 rounds
        single = self.jobs_of(self.single_doc['A'], jobs.CODE, 1, 1)[0]  # a colleague's upload, a second later
        job, minutes = self.simulate(single)
        print(f'\nQ1 (practice A alone): the single upload {job.state} at {minutes:.1f} min (c0f58795: 95.0 min)')
        self.assertEqual(job.state, Job.RUNNING)
        self.assertLessEqual(minutes, self.CODE_S / 60 + 0.01)  # the next thread that frees: at most one code job

    def test_q1b_a_single_upload_made_while_every_thread_works_on_the_batch_waits_for_one_thread_only(self):
        self.jobs_of(self.batch_doc['A'], jobs.CODE, 200, 0)
        single = {'pk': None, 'at': None}

        made = self.t0 + timedelta(minutes=10)

        def arrives(job, at):  # ten minutes into the batch, every thread busy: a colleague uploads one document
            if single['pk'] is None and at >= made:  # made at 10:00, seen by the first thread that frees after it
                single['pk'], single['at'] = self.jobs_of(self.single_doc['A'], jobs.CODE, 1, 600)[0], made
        job, minutes = self.simulate(single, then=arrives)
        print(f'\nQ1b (made at 10 min, A alone): claimed {minutes:.1f} min after it was made')
        self.assertEqual(job.state, Job.RUNNING)
        self.assertLessEqual(minutes, self.CODE_S / 60 + 0.01)

    def test_q2_the_same_with_another_practice_s_batch_on_the_worker(self):
        self.jobs_of(self.batch_doc['B'], jobs.CODE, 200, -5)
        self.jobs_of(self.batch_doc['A'], jobs.CODE, 200, 0)
        single = self.jobs_of(self.single_doc['A'], jobs.CODE, 1, 1)[0]
        job, minutes = self.simulate(single)
        print(f'\nQ2 (A and B): the single upload {job.state} at {minutes:.1f} min (c0f58795: cancelled, expired, '
              f'at 121.6 min)')
        self.assertEqual(job.state, Job.RUNNING)
        self.assertLessEqual(minutes, self.CODE_S / 60 + 0.01)

    def test_q3_control_another_practice_s_single_upload_is_claimed_at_once(self):
        self.jobs_of(self.batch_doc['A'], jobs.CODE, 200, 0)
        single = self.jobs_of(self.single_doc['C'], jobs.CODE, 1, 1)[0]
        job, minutes = self.simulate(single)
        self.assertEqual((job.state, minutes), (Job.RUNNING, 0.0))

    def test_q4_two_practices_batches_of_200_end_to_end_none_expires(self):
        """D566's pipeline through the production paths: each practice uploads 200 files (bulk.queue_read: 200 date
        jobs), and each date settles as its job ends (bulk.settle: its round 1 and code job). A batch's work keeps its
        place in the queue (bulk.BULK_QUEUE_DEADLINE): with a single upload's 120 minutes (c0f58795), the run below
        expired most of the two batches' rounds, each to be resumed by hand."""
        users = {}
        for name in ('A', 'B'):
            ws = self.batch_doc[name].workspace
            users[name] = user = f.member(ws)
            for index in range(200):
                enc = models.Encounter.objects.create(workspace=ws, title=f'Synthetic {name}{index}', created_by=user,
                                                      state=bulk.READING,
                                                      user_values={'insurance': 'unknown', 'batch': str(uuid.uuid4())})
                f.paste(enc, user)
                bulk.queue_read(enc, enc.current_revision, user)

        def settled(job, at):
            if job.kind == jobs.DATE:
                enc = models.Encounter.objects.select_related('workspace').get(pk=job.encounter_id)
                bulk.settle(enc, '2026-10-14', {'source': 'agreed', 'reads': ['a', 'b']}, by=job.requested_by, job=job)
        _, minutes = self.simulate(then=settled)
        expired = Job.objects.filter(state=Job.CANCELLED, error__startswith='The stage expired').count()
        done = Job.objects.filter(state=Job.SUCCEEDED).count()
        print(f'\nQ4 (A and B, 200 files each, date then code): {done} jobs done in {minutes:.0f} min, {expired} expired')
        self.assertEqual((done, expired), (800, 0))
        self.assertGreater(minutes, jobs.QUEUE_DEADLINE.total_seconds() / 60)  # the single upload's deadline is short
