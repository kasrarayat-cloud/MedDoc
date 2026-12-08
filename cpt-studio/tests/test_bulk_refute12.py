"""The bulk upload's refutation 12 (the multi-lens workflow on 170cbfaf8, main's release 4.2 merged in: 0 HIGH, 3 MEDIUM,
10 LOW, one refuted) and the lead's direction for repair 12 - the merge's meeting points, each test failing on 170cbfaf8
unless it says it pins what held there too:
  R12-MERGE-2 (LOW): a file the practice chose not to code (release 4.1's Don't code it, D572: "To code it, upload it
          again") is taken again in a batch, as the bulk upload's own left-out file is - never answered "uploaded
          earlier";
  R12-MERGE-3 (LOW): the reports - the PDF and the Excel file's About - name a corrected date's first date by where it
          came from, as the page does: read from the note, or entered by a person; never "entered at upload" for a batch
          file, which carries no date at upload.
Synthetic notes; DateCoder and FakeCoder fakes only - no provider is called; a worker's stage runs only where a test
says so."""
import io
import json
import re
import uuid
import zipfile
from datetime import timedelta
from unittest import mock

from django.test import TestCase, override_settings
from pypdf import PdfReader

from studio import bulk, jobs, models, physician_report, state
from studio.fable import client as fable_client
from tests.support import bulk as b
from tests.support import coding as f
from tests.support import rounds as r
from tests.test_bulk_refute11 import SEEN, SEEN_ISO, Case, agreeing_coder, labelled
from tests.test_merge_r42_bulk import KNEE_NOTE, PLAIN_STATIC, other

Encounter, Job, Round = models.Encounter, models.Job, models.CodingRound


# --- R12-MERGE-2: a file the practice chose not to code is taken again in a batch ---------------------------------------

@override_settings(SPECIALTY_CHECK='on', STORAGES=PLAIN_STATIC)
class NotCodedTests(r.CustomerCase, TestCase):
    def setUp(self):
        super().setUp()
        self.ws = f.workspace('Synthetic digestive care', slug=f.GI)
        self.reviewer = f.member(self.ws)
        self.client = self.client_for(self.reviewer)
        patcher = mock.patch.object(jobs, 'REQUEUE_SECONDS', 0)
        patcher.start()
        self.addCleanup(patcher.stop)

    def stage(self, kind):
        job = jobs.claim_next()
        self.assertIsNotNone(job, 'no job was queued')
        self.assertEqual(job.kind, kind)
        return jobs.run_job(job)

    def test_r12_merge_2_a_file_the_practice_chose_not_to_code_is_uploaded_again_in_a_batch(self):
        response = b.upload(self.client, KNEE_NOTE, batch=uuid.uuid4(), workspace=self.ws.pk)
        self.assertEqual(response.status_code, 201, response.content[:300])
        enc = Encounter.objects.get(pk=response.json()['id'])
        self.use(b.DateCoder(b.answered({'date': SEEN_ISO, 'quote': f'DOS: {SEEN:%m/%d/%Y}', 'page': 1}),
                             view=b.seen(SEEN_ISO, f'DOS: {SEEN:%m/%d/%Y}')))
        self.stage(jobs.DATE)
        self.use(f.FakeCoder(specialty_text=other(), specialty_pages=other(cited=False)))
        self.stage(jobs.CODE)  # the specialty check stops round 1: the practice chooses Code it or Don't code it
        enc.refresh_from_db()
        self.assertEqual(enc.state, state.OTHER_SPECIALTY)
        waiting = b.upload(self.client, KNEE_NOTE, batch=uuid.uuid4(), workspace=self.ws.pk)
        self.assertEqual((waiting.status_code, waiting.json()['details']),
                         (409, {'bulk': bulk.UPLOADED_EARLIER, 'document': str(enc.pk)}),
                         'control: a document waiting for its practice\'s choice is the answer (its Code it codes it)')
        chose = self.client.post(f'/api/encounters/{enc.pk}/not-coded', data='{}', content_type='application/json')
        self.assertEqual(chose.status_code, 200, chose.content[:300])
        page = self.client.get(f'/api/encounters/{enc.pk}').json()
        self.assertIn('To code it, upload it again.', page['progress']['error']['text'], 'control: what it is told')
        again = b.upload(self.client, KNEE_NOTE, batch=uuid.uuid4(), workspace=self.ws.pk)
        self.assertEqual(again.status_code, 201, f'"upload it again" refused: {again.content[:300]}')
        self.assertEqual(Encounter.objects.get(pk=again.json()['id']).state, bulk.READING)


# --- R12-MERGE-3: the reports name a corrected date's first date by where it came from ----------------------------------

@override_settings(ICD10='on', AUTO_ANSWER='off', FEATURE_SPECIALTIES=('gastroenterology',), STORAGES=PLAIN_STATIC)
class CorrectedReportTests(Case):
    def setUp(self):
        super().setUp()
        gi = f.workspace('GI category (synthetic)', slug=f.GI).category  # a specialty: release 3's features on
        models.Workspace.objects.filter(pk=self.ws.pk).update(category=gi)

    def code_next(self):
        fake = f.FakeCoder(reader=f.succeeded(r.dx_reader_message(r.READER_DX)),
                           checker=f.succeeded(r.dx_checker_message(r.CHECKER_DX)))
        with mock.patch.object(fable_client, 'coder', return_value=fake):
            job = jobs.claim_next()
            self.assertEqual(job.kind, jobs.CODE)
            jobs.run_job(job)

    def corrected(self, enc):
        """``enc`` coded, its date corrected a day earlier on its page, and coded again."""
        self.code_next()
        fixed = self.client.post(f'/api/encounters/{enc.pk}/answers', content_type='application/json',
                                 data=json.dumps({'service_date': (SEEN - timedelta(days=1)).isoformat()}))
        self.assertEqual(fixed.status_code, 201, fixed.content[:300])
        self.code_next()
        return self.client.get(f'/api/encounters/{enc.pk}').json()

    def report(self, enc, kind, fmt):
        shown = self.client.get(f'/api/encounters/{enc.pk}').json()['round']
        made = self.client.post(f'/api/encounters/{enc.pk}/reports', content_type='application/json',
                                data=json.dumps({'kind': kind, 'fmt': fmt, 'round': shown['number']}))
        self.assertIn(made.status_code, (200, 201), made.content[:300])
        return self.client.get(made.json()['download_url']).content

    def pdf_text(self, data):
        return ' '.join(' '.join(page.extract_text() or '' for page in PdfReader(io.BytesIO(data)).pages).split())

    def first_date(self, text):
        """What the corrected date's sentence names the first date by: '<how>: <day>'."""
        found = re.search(r'Corrected by .*?\(([^()]*?: \d{1,2} [A-Z][a-z]{2} \d{4})\)', text)
        self.assertIsNotNone(found, 'no corrected date in the report')
        return found.group(1)

    def test_r12_merge_3_a_date_the_readings_settled_is_named_read_from_the_note_in_the_pdf_and_the_excel_file(self):
        self.use(agreeing_coder())
        enc = self.made(labelled('AGREED 1'), uuid.uuid4())
        self.run_queued()
        page = self.corrected(enc)
        self.assertEqual((page['date_read']['source'], page['context']['service_date']), (bulk.AGREED, SEEN_ISO))
        first = physician_report.service_day(SEEN_ISO)
        text = self.pdf_text(self.report(enc, 'draft', 'pdf'))
        self.assertEqual(self.first_date(text), f'read from the note: {first}')
        self.assertNotIn('entered at upload', text, 'a batch file\'s date said entered at upload')
        line = next(row for row in page['codes'] if row.get('status') in ('ready', 'needs_review'))
        self.assertEqual(self.decide(enc, line['line'], line['code'], 'approve').status_code, 201)
        with zipfile.ZipFile(io.BytesIO(self.report(enc, 'approved', 'xlsx'))) as book:
            about = book.read('xl/worksheets/sheet2.xml').decode('utf-8')
        self.assertEqual(self.first_date(re.sub(r'<[^>]+>', ' ', about)), f'read from the note: {first}')
        self.assertNotIn('entered at upload', about)

    def test_r12_merge_3_a_date_a_person_gave_on_the_card_is_named_entered_by_a_person(self):
        enc = self.waiting('PERSON 1', uuid.uuid4())
        self.assertEqual(self.confirm(id=str(enc.pk), service_date=SEEN_ISO, seen=self.shown(enc))['outcome'], 'started')
        page = self.corrected(enc)
        self.assertEqual(page['date_read']['source'], bulk.PERSON)
        text = self.pdf_text(self.report(enc, 'draft', 'pdf'))
        self.assertEqual(self.first_date(text), f'entered by a person: {physician_report.service_day(SEEN_ISO)}')
        self.assertNotIn('entered at upload', text)

    def test_a_date_entered_at_upload_keeps_its_words(self):
        """Pins what held on 170cbfaf8 too: a one-file upload's date was entered at upload, and is named so."""
        enc = self.started(service_date=SEEN_ISO)  # a one-file upload, its round 1 queued
        page = self.corrected(enc)
        self.assertIsNone(page['date_read'])
        text = self.pdf_text(self.report(enc, 'draft', 'pdf'))
        self.assertEqual(self.first_date(text), f'entered at upload: {physician_report.service_day(SEEN_ISO)}')
