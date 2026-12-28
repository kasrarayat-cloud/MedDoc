"""Customer exports (BUILD-SPEC 8; studio.exports): the physician PDF report, made since the owner's direction of
2026-11-21, as the draft and the approved report through the API - what each lists (read with pypdf, in the PDF's own
words), the readiness rules, the stored bytes served exactly with their sha256 and one export.created audit row, the
earlier marker of an export made from an earlier round or before a later decision, the display hygiene, the tenancy of a
download, the refusal of a kind or format that is not one (TXT and CSV included: none is made any more), and the TXT and
CSV exports an earlier release stored, still listed and served exactly as stored. The approved report's Excel file
(owner direction D437) through the same requests: the pair rule, the made and the reused file, its writer, its limits,
what refuses it and what is logged then. A report of a dictated note to which an addendum was signed (ruling DA-18) says
so, and is made again when one is signed after it. A report is in the zone its practice has when it is made and stays in
it (DA-27). The PDF's layout and wording in depth have their own modules:
tests/test_physician_report.py and tests/test_physician_report_scan.py; the Excel file's, tests/test_physician_xlsx.py.
Synthetic data only."""
import contextlib
import dataclasses
import hashlib
import inspect
import io
import json
import os
import re
import shutil
import subprocess
import tempfile
import zipfile
import zoneinfo
from datetime import datetime, timedelta, timezone as dt_timezone
from pathlib import Path
from unittest import mock

from django.apps import apps
from django.conf import settings
from django.db import connection, transaction
from django.db.models import Sum
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from pypdf import PdfReader

from dictation import models as dictation_models
from studio import (ama, api, audit, customer, decisions, exports, jobs, models, physician_report, physician_xlsx, rate,
                    state, zones)
from tests import dictation_support
from tests.support import coding as f
from tests.support import report_times
from tests.support import rounds as r

Export = models.ExportArtifact
ACK = decisions.ACKNOWLEDGEMENTS
# a saved time as the report prints it for a practice that chose no zone: Pacific
WHEN = r'\d{1,2} [A-Z][a-z]{2} \d{4}, \d{1,2}:\d\d [AP]M P[SD]T'
# a line of the report's codes table (release 3.1, R4-7: the draft's caption names the code set with its mark)
ROW = re.compile(r'(?<!\S)\d\d (\d{5}) (?:CPT® suggestion|Approved code) ')
ENTRY = re.compile(r'(?<!\S)\d\d (\d{5}) / ')  # a code's entry among the report's reasons
ROWS_END = ('What still needs your decision', 'REVIEWER APPROVAL RECORD', 'APPROVED BY', 'THE REASONS, IN THE RECORD')
ENTRIES_END = ('DOCUMENTATION NOTES', 'REVIEW SCOPE')


def pdf_text(data: bytes) -> str:
    """A stored PDF's text as CustomerCase.report_text reads it: every page, joined, white space squeezed."""
    return r.pdf_words(data)


def own_part(text: str, code: str, start, ends) -> str:
    """The part of ``text`` that is ``code``'s own: from its start (``start``: the pattern of a row or of an entry) up
    to the next start or the first of ``ends``, so a check about one code never reads another code's words."""
    found = [match for match in start.finditer(text) if match.group(1) == code]
    assert len(found) == 1, (code, len(found))
    after = found[0].end()
    stops = [match.start() for match in start.finditer(text, after)][:1]
    stops += [position for position in (text.find(end, after) for end in ends) if position != -1]
    return text[found[0].start():min(stops, default=len(text))]


class ExportCase(r.CustomerCase, TestCase):
    def setUp(self):
        super().setUp()
        self.enc = self.encounter(title='Synthetic EGD and colonoscopy')
        self.round = r.write_round(self.enc, codes=[
            r.row('45385', 'ready', reason='A 9 mm polyp was removed with a cold snare (page 2).',
                  check_reason='The snare is documented.'),
            r.row('45380', 'needs_review', modifiers=['XS'], agrees=False,
                  reason='=HYPERLINK("http://x") a separate lesion', check_reason='XS fits less well than 59.'),
            r.row('43239', 'needs_answer', question='Which site was biopsied?', reason='Biopsy \x1b[2Jsite unclear.'),
            r.row('43251', 'not_supported', reason='Claude Fable 5.2 found no snare in the upper tract.')],
            questions=[{'id': 'q1', 'text': 'Which site was biopsied?', 'codes': ['43239'], 'source': 'reader'}],
            problems=['Bowel preparation quality was not recorded.'],
            citations={'L1': [{'text': 'removed with a cold snare', 'page': 2, 'source': 'reader'}]})
        self.client = self.client_for(self.reviewer)

    def post(self, path, body, client=None):
        return (client or self.client).post(path, data=json.dumps(body), content_type='application/json')

    def export(self, kind, fmt='pdf', client=None):
        """POST an export as the page sends it: naming the round it shows, the latest (FIX-SPEC-2 section 5)."""
        number = state.latest_round(self.enc).number
        return self.post(f'/api/encounters/{self.enc.pk}/reports', {'kind': kind, 'fmt': fmt, 'round': number},
                         client=client)

    def line_of(self, code):
        return next(row['line'] for row in self.round.codes if row['code'] == code)

    def approve(self, code, user=None, kind='human'):
        client = self.client_for(user) if user else self.client
        response = self.post(f'/api/encounters/{self.enc.pk}/decisions',
                             {'round': self.round.number, 'line': self.line_of(code), 'code': code,
                              'action': 'approve', 'acknowledgement': ACK[kind]}, client=client)
        self.assertEqual(response.status_code, 201, response.content)
        return response.json()

    def download(self, row, client=None):
        response = (client or self.client).get(row['download_url'])
        self.assertEqual(response.status_code, 200)
        return response

    def row_of(self, text, code):
        """``code``'s line of the codes table: its status, line, modifiers, units and saved decision."""
        return own_part(text, code, ROW, ROWS_END)

    def entry_of(self, text, code):
        """``code``'s entry among the reasons: its quotes with their pages, reason, second check and question."""
        return own_part(text, code, ENTRY, ENTRIES_END)


class DraftTests(ExportCase):
    def test_the_draft_report_lists_every_code_with_its_status_reason_second_check_and_quotes(self):
        response = self.export('draft')
        self.assertEqual(response.status_code, 201, response.content)
        row = response.json()
        self.assertEqual(set(row), {'id', 'kind', 'fmt', 'filename', 'generated_at', 'download_url', 'current'})
        self.assertEqual((row['kind'], row['fmt'], row['current']), ('draft', 'pdf', True))
        self.assertRegex(row['filename'], r'^CPT-Studio-draft-r1-\d{8}T\d{6}\.pdf$')
        download = self.download(row)
        self.assertEqual(download['Content-Type'], 'application/pdf')
        self.assertEqual(download['Content-Disposition'], f'attachment; filename="{row["filename"]}"')
        text = pdf_text(download.content)
        pages = [' '.join(page.split()) for page in r.pdf_pages(download.content)]
        for number, page in enumerate(pages, start=1):  # the synthetic notice frames every page, as the banners did
            with self.subTest(page=number):
                self.assertIn('Synthetic data · Not for billing or claims', page)
        for expected in ('DRAFT · REVIEW REQUIRED', 'CPT® coding summary',
                         'Report format PDF · cpt-studio-customer-export@3',
                         'What still needs your decision Question: Which site was biopsied?',
                         'DOCUMENTATION NOTES – Bowel preparation quality was not recorded.'):
            with self.subTest(expected=expected):
                self.assertIn(expected, text)
        # the encounter, its date of service and insurance, as the identity strip under its labels holds them
        strip = text[text.index('DOCUMENT DATE OF SERVICE INSURANCE SPECIALTY ENCOUNTER'):text.index('CPT® SUGGESTIONS')]
        for expected in ('Synthetic EGD and colonoscopy', '2 Nov 2026', 'Medicare'):
            with self.subTest(strip=expected):
                self.assertIn(expected, strip)
        self.assertRegex(text, rf'Prepared {WHEN} by {re.escape(self.reviewer.label())}(?!\w)')
        self.assertRegex(text, rf'Coding review Review 1, finished {WHEN}')
        # every code, numbered in the round's order, each line with its own status, modifiers and units
        starts = [text.index(f'{number:02d} {code} CPT® suggestion')
                  for number, code in enumerate(('45385', '45380', '43239', '43251'), start=1)]
        self.assertEqual(starts, sorted(starts))
        for code, expected in (('45385', ('Ready for approval', 'Line L1 · Modifiers: none', 'UNITS 1')),
                               ('45380', ('Needs your review', 'Line L2 · Modifiers: XS', 'UNITS 1')),
                               ('43239', ('Needs your answer', 'Line L3', 'UNITS 1')),
                               ('43251', ('Not supported', 'Line L4', 'UNITS 1'))):
            line = self.row_of(text, code)
            for words in expected:
                with self.subTest(code=code, words=words):
                    self.assertIn(words, line)
        entries = {code: self.entry_of(text, code) for code in ('45385', '45380', '43239', '43251')}
        for code, expected in (('45385', ('“removed with a cold snare” Page 2',
                                          'Reason: A 9 mm polyp was removed with a cold snare (page 2).',
                                          'Second check: agrees. The snare is documented.')),
                               ('45380', ('Second check: disagrees. XS fits less well than 59.',)),
                               ('43239', ('Question: Which site was biopsied?',
                                          # a control character in saved text never reaches the report
                                          'Reason: Biopsy [2Jsite unclear.')),
                               # display hygiene: the coding review's vendor name reads "the system"
                               ('43251', ('Reason: The system found no snare in the upper tract.',))):
            for words in expected:
                with self.subTest(code=code, entry=words):
                    self.assertIn(words, entries[code])
        self.assertNotIn('\x1b', text)
        self.assertNotIn('Claude', text)
        stored = Export.objects.get(pk=row['id'])
        self.assertEqual(f.report_bytes(row['id']), download.content)
        self.assertEqual(stored.sha256, hashlib.sha256(download.content).hexdigest())
        self.assertNotIn('X-Content-SHA256', download)
        event = models.AuditEvent.objects.get(encounter=self.enc, event='export.created')
        self.assertEqual((event.data['kind'], event.data['fmt'], event.data['export']), ('draft', 'pdf', row['id']))

    def test_the_draft_report_shows_each_lines_current_decision(self):
        """A line's current decision, who made it and when, beside its status; no decision where none is saved."""
        self.approve('45385')
        text = self.report_text(self.enc, 'draft')
        self.assertIn('DRAFT · REVIEW REQUIRED', text)
        starts = [text.index(f'{number:02d} {code} CPT® suggestion')
                  for number, code in enumerate(('45385', '45380', '43239', '43251'), start=1)]
        self.assertEqual(starts, sorted(starts))
        approved = self.row_of(text, '45385')
        self.assertRegex(approved, rf'Approved by {re.escape(self.reviewer.label())} · {WHEN}')
        for words in ('Ready for approval', 'Line L1 · Modifiers: none', 'UNITS 1'):
            with self.subTest(approved=words):
                self.assertIn(words, approved)
        self.assertIn('“removed with a cold snare” Page 2', self.entry_of(text, '45385'))
        for code, status, words in (('45380', 'Decision needed', 'Line L2 · Modifiers: XS'),
                                    ('43239', 'Answer needed', 'Line L3'),
                                    ('43251', 'Not supported', 'Line L4')):
            with self.subTest(undecided=code):
                line = self.row_of(text, code)
                self.assertIn(status, line)
                self.assertIn(words, line)
                self.assertNotRegex(line, r'(?:Approved|Rejected) by')
        entry = self.entry_of(text, '45380')
        self.assertIn('Second check: disagrees. XS fits less well than 59.', entry)
        self.assertIn('Reason: =HYPERLINK("http://x") a separate lesion', entry)  # printed as text, never evaluated
        self.assertIn('1 approved · 0 rejected', text)

    def test_nothing_is_exported_before_the_round_is_done(self):
        r.write_round(self.enc, state_=models.CodingRound.RUNNING)
        response = self.export('draft')
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json(), {'error': exports.NOTHING_YET,
                                           'details': {'blockers': ['The coding review has not finished.']}})
        # an unknown kind or format is refused before the round is read (exports.makes: a draft or an approved PDF, or
        # the approved Excel file - D437 - and never a draft spreadsheet)
        for body in ({'kind': 'reviewed', 'fmt': 'pdf', 'round': 2}, {'kind': 'draft', 'fmt': 'docx', 'round': 2},
                     {'kind': 'approved', 'fmt': 'PDF', 'round': 2}, {'kind': 'draft', 'round': 2},
                     {'kind': 'draft', 'fmt': 'xlsx', 'round': 2}):
            with self.subTest(body=body):
                refused = self.post(f'/api/encounters/{self.enc.pk}/reports', body)
                self.assertEqual((refused.status_code, refused.json()['error']),
                                 (400, 'Choose a draft or an approved PDF report, or the approved Excel file.'))
        self.assertEqual(exports.FORMAT_REQUIRED, 'Choose a draft or an approved PDF report, or the approved Excel file.')
        self.assertEqual(Export.objects.count(), 0)


class ApprovedTests(ExportCase):
    def test_the_approved_export_needs_an_approval_and_lists_approved_codes_only(self):
        refused = self.export('approved')
        self.assertEqual(refused.status_code, 409)
        self.assertEqual(refused.json(), {'error': exports.APPROVED_NOT_YET,
                                          'details': {'blockers': ['No code has been approved.']}})
        self.approve('45385')
        first = self.approve('45380', user=self.agent, kind='agent')
        reject = self.post(f'/api/encounters/{self.enc.pk}/decisions',
                           {'round': 1, 'line': 'L2', 'code': '45380', 'action': 'revoke', 'decision': first['id']},
                           client=self.client_for(self.agent))
        self.assertEqual(reject.status_code, 201)
        self.approve('45380', user=self.agent, kind='agent')
        row = self.export('approved').json()
        text = pdf_text(self.download(row).content)
        self.assertIn('APPROVED CODES', text)
        self.assertIn('Approved CPT® codes', text)
        # the two approved lines, in order, and no other
        self.assertEqual([match.group(1) for match in ROW.finditer(text)], ['45385', '45380'])
        self.assertLess(text.index('01 45385 Approved code'), text.index('02 45380 Approved code'))
        human = self.row_of(text, '45385')
        self.assertRegex(human, rf'Approved by {re.escape(self.reviewer.label())} {WHEN}')
        self.assertIn('Line L1 · Modifiers: none', human)
        self.assertIn('UNITS 1', human)
        self.assertNotIn(exports.AGENT_LINE, human)  # a human's approval
        agent = self.row_of(text, '45380')
        self.assertRegex(agent, rf'Approved by Reviewbot \(automated agent\) {WHEN}')
        self.assertIn('Line L2 · Modifiers: XS', agent)
        self.assertIn('UNITS 1', agent)
        self.assertIn(exports.AGENT_LINE, agent)  # an agent's approval
        self.assertNotIn('43239', text)
        self.assertNotIn('43251', text)
        self.assertNotIn('What still needs your decision', text)  # questions belong to the draft
        self.assertNotIn('Which site was biopsied?', text)


class StoredAndEarlierTests(ExportCase):
    def test_a_download_serves_the_stored_bytes_and_an_earlier_rounds_export_is_marked_earlier(self):
        first = self.export('draft').json()
        stored = f.report_bytes(first['id'])
        r.write_round(self.enc, codes=[r.row('45385', 'ready')])  # a new round (after answers)
        payload = self.client.get(f'/api/encounters/{self.enc.pk}').json()
        self.assertEqual([(report['id'], report['current']) for report in payload['reports']], [(first['id'], False)])
        self.assertEqual(self.download(first).content, stored)  # still served, exactly as stored
        second = self.export('draft').json()
        payload = self.client.get(f'/api/encounters/{self.enc.pk}').json()
        self.assertEqual([(report['id'], report['current']) for report in payload['reports']],
                         [(second['id'], True), (first['id'], False)])
        self.assertRegex(pdf_text(stored), rf'Coding review Review 1, finished {WHEN}')
        self.assertEqual(payload['activity'][-1]['text'], f'Draft download made by {self.reviewer.label()}.')

    def test_an_export_made_before_a_later_decision_on_the_same_round_is_marked_earlier(self):
        self.approve('45385')
        approved = self.export('approved').json()
        self.assertTrue(approved['current'])
        self.approve('45380')  # a later decision on the same round changes what an approved export would list
        payload = self.client.get(f'/api/encounters/{self.enc.pk}').json()
        self.assertEqual([(report['id'], report['current']) for report in payload['reports']], [(approved['id'], False)])
        again = self.export('approved').json()
        payload = self.client.get(f'/api/encounters/{self.enc.pk}').json()
        self.assertEqual([(report['id'], report['current']) for report in payload['reports']],
                         [(again['id'], True), (approved['id'], False)])

    def test_another_workspace_and_an_unknown_id_answer_404(self):
        row = self.export('draft').json()
        self.assertEqual(self.client_for(self.outsider).get(row['download_url']).status_code, 404)
        self.assertEqual(self.client.get('/api/reports/f6100000-0000-4000-8000-000000000001/download').status_code, 404)
        legacy = self.client.get('/api/reports/not-a-uuid/download')
        self.assertEqual(legacy.status_code, 404)


class TxtAndCsvTests(ExportCase):
    """Owner direction 2026-11-21: no TXT or CSV is made any more (D388; D437 amends it for Excel only); those an
    earlier release stored are records, listed and served exactly as stored."""

    def test_a_txt_or_csv_request_is_refused_and_stores_nothing(self):
        self.approve('45385')  # both kinds are available, so only the format can refuse a request
        for kind in ('draft', 'approved'):
            for fmt in ('txt', 'csv'):
                with self.subTest(kind=kind, fmt=fmt):
                    refused = self.export(kind, fmt)
                    self.assertEqual((refused.status_code, refused.json()), (400, {'error': exports.FORMAT_REQUIRED,
                                                                                   'details': {}}))
        for fmt in ('txt', 'csv'):  # and below the API: exports.create makes neither
            with self.subTest(create=fmt), self.assertRaisesMessage(ValueError, exports.FORMAT_REQUIRED):
                exports.create(self.enc, self.reviewer, 'draft', fmt, round_number=self.round.number)
        self.assertEqual(Export.objects.count(), 0)
        self.assertFalse(models.AuditEvent.objects.filter(event='export.created').exists())
        self.assertEqual(self.client.get(f'/api/encounters/{self.enc.pk}').json()['reports'], [])
        for kind in ('draft', 'approved'):  # the control: the same requests naming the PDF are made
            with self.subTest(control=kind):
                self.assertEqual(self.export(kind).status_code, 201)
        self.assertEqual(sorted(Export.objects.values_list('kind', 'fmt')), [('approved', 'pdf'), ('draft', 'pdf')])
        self.assertEqual(models.AuditEvent.objects.filter(event='export.created').count(), 2)

    def test_a_txt_and_a_csv_export_stored_earlier_are_listed_and_served_as_stored(self):
        sc = r.scan_customer()
        contents = {'txt': 'SYNTHETIC DATA — NOT FOR BILLING OR CLAIMS\nCPT STUDIO — CODES — DRAFT, NOT APPROVED\n'
                           '1. 45385 — Ready for approval — units 1 — modifiers: none\n'.encode('utf-8'),
                    'csv': '"kind","code","units","decision"\r\n"approved","45385","1","approved"\r\n'.encode('utf-8')}
        stored = {}
        for kind, fmt in (('draft', 'txt'), ('approved', 'csv')):  # as an earlier release stored them
            content = contents[fmt]
            stored[fmt] = Export.objects.create(
                encounter=self.enc, round=self.round, kind=kind, fmt=fmt,
                filename=f'CPT-Studio-{kind}-r1-20261120T101500.{fmt}', content=content,
                sha256=hashlib.sha256(content).hexdigest(), created_by=self.reviewer)
        payload = self.client.get(f'/api/encounters/{self.enc.pk}').json()
        self.assertEqual(sc.shape_problems(payload, sc.CONTRACT['encounter']), [])  # the contract's fmt names both
        listed = {report['id']: report for report in payload['reports']}
        self.assertEqual(set(listed), {str(export.pk) for export in stored.values()})
        for fmt, content_type in (('txt', 'text/plain; charset=utf-8'), ('csv', 'text/csv; charset=utf-8')):
            with self.subTest(fmt=fmt):
                export = stored[fmt]
                report = listed[str(export.pk)]
                self.assertEqual((report['kind'], report['fmt'], report['filename'], report['download_url']),
                                 (export.kind, fmt, export.filename, f'/api/reports/{export.pk}/download'))
                got = self.download(report)
                self.assertEqual(got.content, contents[fmt])
                self.assertEqual(got.content, bytes(Export.objects.get(pk=export.pk).content))
                self.assertEqual(hashlib.sha256(got.content).hexdigest(), export.sha256)
                self.assertEqual(got['Content-Type'], content_type)
                self.assertEqual(got['Content-Disposition'], f'attachment; filename="{export.filename}"')
                self.assertEqual(self.client_for(self.outsider).get(report['download_url']).status_code, 404)
                # release 3.1 (R4-7; its refutation, complete-3): a record made before release 3.1 carries no AMA line
                # and no state naming one (customer.changed_since), so it is listed earlier, never as a current download
                self.assertIs(report['current'], False)
                self.assertNotIn(ama.AMA_LINE.encode('utf-8'), got.content)


# What a request refused with NotMade leaves as it found (refutation rounds 1 and 2, record-1 and gate-1): every table
# of the app by a fingerprint of its rows' content, so a row changed in place, or deleted with another added, shows as
# surely as a row added; the originals store - the one folder the app keeps files in (studio.storage) - by its listing,
# each file by its sha256; and the limit table moved only by the charge D-X-28 keeps (assert_only_charged). The
# request itself runs in fresh_folders, so a made file kept anywhere else on disk shows too.
def _fingerprinted(value):
    """A row's value as its fingerprint reads it: bytes by their sha256, anything else JSON does not hold as text."""
    if isinstance(value, (bytes, bytearray, memoryview)):
        return 'sha256:' + hashlib.sha256(bytes(value)).hexdigest()
    return str(value)


def tables_now() -> tuple:
    """({every table but the limit table: (its row count, the sha256 of its rows in key order)}, the originals store's
    listing, the limit table's windows) as the database and the store hold them."""
    tables = {}
    for model in apps.get_models(include_auto_created=True):
        if model is models.RateWindow:
            continue
        rows = list(model._base_manager.order_by('pk').values())
        content = json.dumps(rows, sort_keys=True, default=_fingerprinted).encode('utf-8')
        tables[model._meta.label] = (len(rows), hashlib.sha256(content).hexdigest())
    limits = {(row.scope, row.key, row.window_start): (row.count, row.last_at)
              for row in models.RateWindow.objects.all()}
    return tables, stored_files(), limits


def stored_files() -> dict:
    """The originals store as a listing: every path under it, a file by its sha256, a folder as one."""
    root = Path(settings.ORIGINALS_DIR)
    return {str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else 'folder'
            for path in sorted(root.rglob('*'))} if root.exists() else {}


@contextlib.contextmanager
def fresh_folders(test):
    """The request inside runs with an empty state folder and an empty temporary folder of its own, and must leave both
    empty, so a made file kept on disk outside the store shows there (refutation round 2, gate-1). Fresh rather than
    listed: the suite runs its modules side by side, sharing the run's state and temporary folders."""
    with tempfile.TemporaryDirectory() as state_dir, tempfile.TemporaryDirectory() as temp_dir:
        with override_settings(STATE_DIR=Path(state_dir)), mock.patch.object(tempfile, 'tempdir', temp_dir):
            yield
        test.assertEqual((os.listdir(state_dir), os.listdir(temp_dir)), ([], []), 'a file kept on disk')


def counters():
    """How many reports each export limit has counted, over every window (studio.rate's rows)."""
    return {scope: models.RateWindow.objects.filter(scope=scope).aggregate(total=Sum('count'))['total'] or 0
            for scope in ('export.member', 'export.workspace')}


class PairRuleTests(ExportCase):
    """Owner direction D437 (D-X-1): one pair rule, exports.makes, used by the API and by create - a draft or an approved
    PDF, or the approved Excel file; a draft is never a spreadsheet, and no shape of kind or fmt is ever a 500."""

    def test_makes_is_true_for_three_pairs_only_and_formats_is_derived_from_made(self):
        self.assertEqual(exports.MADE, {'draft': ('pdf',), 'approved': ('pdf', 'xlsx')})
        self.assertEqual(exports.FORMATS, ('pdf', 'xlsx'))
        kinds = ('draft', 'approved', 'reviewed', 'APPROVED', 'approved ', None, ['approved'], {'k': 1}, 1, True)
        fmts = ('pdf', 'xlsx', 'txt', 'csv', 'docx', 'PDF', 'XLSX', 'xlsx ', None, ['pdf'], {'k': 1}, 1)
        made = [(kind, fmt) for kind in kinds for fmt in fmts if exports.makes(kind, fmt)]
        self.assertEqual(made, [('draft', 'pdf'), ('approved', 'pdf'), ('approved', 'xlsx')])

    def test_a_draft_spreadsheet_and_any_other_shape_is_a_400_never_a_500_and_moves_nothing(self):
        self.approve('45385')  # both kinds are available, so only the pair can refuse a request
        before = counters()
        bodies = ({'kind': 'draft', 'fmt': 'xlsx'}, {'kind': 'draft', 'fmt': 'XLSX'}, {'kind': 'approved', 'fmt': 'XLSX'},
                  {'kind': 'approved', 'fmt': 'xlsx '}, {'kind': 'approved', 'fmt': None}, {'kind': 'approved'},
                  {'kind': 'approved', 'fmt': 'txt'}, {'kind': 'approved', 'fmt': 'csv'},
                  {'kind': 'approved', 'fmt': 'docx'}, {'kind': ['approved'], 'fmt': 'xlsx'},
                  {'kind': {'k': 1}, 'fmt': 'xlsx'}, {'kind': ['draft'], 'fmt': 'pdf'},
                  {'kind': 'approved', 'fmt': ['xlsx']}, {'kind': 'approved', 'fmt': {'k': 1}})
        for body in bodies:
            with self.subTest(body=body):
                refused = self.post(f'/api/encounters/{self.enc.pk}/reports', {**body, 'round': self.round.number})
                self.assertEqual((refused.status_code, refused.json()), (400, {'error': exports.FORMAT_REQUIRED,
                                                                               'details': {}}))
        with self.assertRaisesMessage(ValueError, exports.FORMAT_REQUIRED):  # and below the API: create makes none
            exports.create(self.enc, self.reviewer, 'draft', 'xlsx', round_number=self.round.number)
        self.assertEqual(Export.objects.count(), 0)
        self.assertFalse(models.AuditEvent.objects.filter(event__startswith='export.').exists())
        self.assertEqual(counters(), before)


class ExcelTests(ExportCase):
    """The approved report's Excel file (owner direction D437; EXCEL-SPEC X-2, X-5): made from the approved report
    object, stored once with its sha256 and one export.created naming its writer, served exactly as stored with the
    spreadsheet type, reused per format and per writer, counted as a PDF is, and refused - nothing stored, no row
    written - when it cannot be made, the log naming only a fixed reason or an error's type."""

    def assert_only_charged(self, before, after):
        """Nothing a refused request could write was written: every table the same, by its rows' content (an update in
        place or a delete and an insert included), the originals store the same, file for file, and the limit table
        moved only by the charge D-X-28 keeps - one more on the member's export window and one more on the practice's,
        nothing else. With fresh_folders around the request: nothing kept anywhere on disk."""
        self.assertEqual(after[0], before[0])
        self.assertEqual(after[1], before[1])
        self.assertEqual(set(before[2]) - set(after[2]), set())
        moved = sorted((key[0], before[2].get(key, (0, None))[0], value[0]) for key, value in after[2].items()
                       if before[2].get(key) != value)
        self.assertEqual([(scope, then + 1) for scope, then, _ in moved], [(scope, now) for scope, _, now in moved])
        self.assertEqual([scope for scope, _, _ in moved], ['export.member', 'export.workspace'])

    def test_the_approved_excel_file_is_made_and_stored_once_with_one_row_naming_its_writer(self):
        self.approve('45385')
        made = self.export('approved', 'xlsx')
        self.assertEqual(made.status_code, 201, made.content)
        row = made.json()
        self.assertEqual(set(row), {'id', 'kind', 'fmt', 'filename', 'generated_at', 'download_url', 'current'})
        self.assertEqual((row['kind'], row['fmt'], row['current']), ('approved', 'xlsx', True))
        self.assertRegex(row['filename'], r'^CPT-Studio-approved-r1-\d{8}T\d{6}\.xlsx$')  # no document words
        stored = Export.objects.get(pk=row['id'])
        content = f.report_bytes(row['id'])
        self.assertTrue(content.startswith(b'PK\x03\x04'))
        self.assertEqual(physician_xlsx.problems(content), ())
        self.assertEqual(stored.sha256, hashlib.sha256(content).hexdigest())
        self.assertEqual((stored.kind, stored.fmt, stored.filename, stored.created_by_id),
                         ('approved', 'xlsx', row['filename'], self.reviewer.pk))
        event = models.AuditEvent.objects.get(encounter=self.enc, event='export.created')
        self.assertEqual({key: value for key, value in event.data.items() if key != customer.MADE_FROM},
                         {'export': row['id'], 'round': str(self.round.pk), 'number': 1, 'kind': 'approved',
                          'fmt': 'xlsx', 'zone': 'America/Los_Angeles', 'writer': physician_xlsx.WRITER})
        # release 3's state beside its writer (D-X-84; release 3.1's notice): what it was made from, as a PDF records it
        self.assertEqual(event.data[customer.MADE_FROM], {**customer.report_state(self.enc.pk), 'offers': None})
        pdf_row = self.export('approved').json()  # the approved PDF's row is as it was: no writer
        self.assertNotIn('writer', models.AuditEvent.objects.get(event='export.created', data__export=pdf_row['id']).data)
        self.assertEqual(sorted(Export.objects.values_list('fmt', flat=True)), ['pdf', 'xlsx'])

    def test_the_file_is_served_exactly_as_stored_recorded_first_and_never_to_another_practice(self):
        self.approve('45385')
        row = self.export('approved', 'xlsx').json()
        stored = Export.objects.get(pk=row['id'])
        got = self.download(row)
        self.assertEqual(got.content, f.report_bytes(row['id']))
        self.assertEqual(got['Content-Type'], 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        self.assertEqual(got['Content-Disposition'], f'attachment; filename="{row["filename"]}"')
        self.assertIn('no-store', got['Cache-Control'])
        self.assertNotIn('X-Content-SHA256', got)
        self.assertNotIn('ETag', got)
        reads = models.AccessRecord.objects.filter(view='member.report_download', export_id=stored.pk)
        self.assertEqual([(read.outcome, read.encounter_ids, read.actor_id) for read in reads],
                         [('served', [str(self.enc.pk)], self.reviewer.pk)])
        self.assertEqual(self.client_for(self.outsider).get(row['download_url']).status_code, 404)
        self.assertEqual(reads.filter(outcome='refused').count(), 1)

    def test_before_any_approval_and_for_another_round_the_file_is_refused_and_nothing_counted(self):
        before = counters()
        refused = self.export('approved', 'xlsx')
        self.assertEqual((refused.status_code, refused.json()),
                         (409, {'error': exports.APPROVED_NOT_YET, 'details': {'blockers': ['No code has been approved.']}}))
        self.approve('45385')
        stale = self.post(f'/api/encounters/{self.enc.pk}/reports',
                          {'kind': 'approved', 'fmt': 'xlsx', 'round': self.round.number + 1})
        self.assertEqual((stale.status_code, stale.json()['error']), (409, decisions.ROUND_CHANGED))
        self.assertEqual(Export.objects.count(), 0)
        self.assertEqual(counters(), before)

    def test_asked_again_the_stored_file_is_answered_per_format_and_a_new_decision_makes_a_new_one(self):
        self.approve('45385')
        before = counters()
        first, again = self.export('approved', 'xlsx'), self.export('approved', 'xlsx')
        self.assertEqual((first.status_code, again.status_code), (201, 200))
        self.assertEqual(first.json(), again.json())
        made = counters()
        self.assertEqual(made, {scope: count + 1 for scope, count in before.items()})  # made: once on each limit
        reused = models.AuditEvent.objects.get(event='export.reused')
        self.assertEqual((reused.data['export'], reused.data['kind'], reused.data['fmt']),
                         (first.json()['id'], 'approved', 'xlsx'))
        pdf = self.export('approved')  # a current Excel file never stands in for the PDF ...
        self.assertEqual((pdf.status_code, pdf.json()['fmt']), (201, 'pdf'))
        self.assertEqual(self.export('approved', 'xlsx').json()['id'], first.json()['id'])  # ... nor the PDF for it
        self.assertEqual(counters(), {scope: count + 1 for scope, count in made.items()})  # the reused: on neither
        self.approve('45380')  # a later decision on the same round
        listed = {item['id']: item['current'] for item in self.client.get(f'/api/encounters/{self.enc.pk}').json()['reports']}
        self.assertEqual(listed, {first.json()['id']: False, pdf.json()['id']: False})
        fresh = self.export('approved', 'xlsx')
        self.assertEqual(fresh.status_code, 201)
        self.assertNotEqual(fresh.json()['id'], first.json()['id'])

    def test_after_an_undo_and_a_rejection_the_stored_file_is_earlier_and_served_as_stored(self):
        self.approve('45385')
        row = self.export('approved', 'xlsx').json()
        stored = f.report_bytes(row['id'])
        self.assertEqual(self.decide(self.enc, 'L1', '45385', 'revoke').status_code, 201)
        self.assertEqual(self.decide(self.enc, 'L1', '45385', 'reject').status_code, 201)
        payload = self.client.get(f'/api/encounters/{self.enc.pk}').json()
        self.assertEqual([(item['id'], item['current']) for item in payload['reports']], [(row['id'], False)])
        self.assertEqual(hashlib.sha256(self.download(row).content).hexdigest(), hashlib.sha256(stored).hexdigest())
        refused = self.export('approved', 'xlsx')
        self.assertEqual((refused.status_code, refused.json()['error']), (409, exports.APPROVED_NOT_YET))

    def test_a_stored_file_of_another_writer_is_made_again_and_one_of_this_writer_is_reused(self):
        self.approve('45385')
        first = self.export('approved', 'xlsx')
        self.assertEqual(first.status_code, 201)
        # a later release's writer (@4 is this GI round's now, @5 an anesthesia round's alone, the lead's D1152)
        with mock.patch.object(physician_xlsx, 'WRITER', 'xlsx-writer@6'):
            second = self.export('approved', 'xlsx')
            self.assertEqual(second.status_code, 201)
            self.assertNotEqual(second.json()['id'], first.json()['id'])
            row = models.AuditEvent.objects.get(event='export.created', data__export=second.json()['id'])
            self.assertEqual(row.data['writer'], 'xlsx-writer@6')
            self.assertEqual(self.export('approved', 'xlsx').json()['id'], second.json()['id'])  # its own: reused
        # back to this writer (a switch-back): the newest stored file is another writer's and is never answered; this
        # writer's own earlier file, still current by release 3's rule (every stored copy judged newest first, D-X-84),
        # is answered again rather than one more copy stored (release 1, C5) - the D-X-29 filter, then release 3's
        third = self.export('approved', 'xlsx')
        self.assertEqual((third.status_code, third.json()['id']), (200, first.json()['id']))
        self.approve('45380')  # a decision after every stored copy: none of them is current now
        content = f.report_bytes(first.json()['id'])
        bare = Export.objects.create(  # stored after it, its state the state now - but its export.created names no writer
            encounter=self.enc, round=self.round, kind='approved', fmt='xlsx',
            filename='CPT-Studio-approved-r1-20261126T184000.xlsx', content=content,
            sha256=hashlib.sha256(content).hexdigest(), created_by=self.reviewer)
        audit.record(self.ws, 'export.created', encounter=self.enc, actor=self.reviewer, export=str(bare.pk),
                     round=str(self.round.pk), number=self.round.number, kind='approved', fmt='xlsx',
                     **{customer.MADE_FROM: {**customer.report_state(self.enc.pk), 'offers': None}})
        self.assertEqual([item['current'] for item in self.client.get(f'/api/encounters/{self.enc.pk}').json()['reports']
                          if item['id'] == str(bare.pk)], [True])  # the control: by release 3's rule alone it is current
        fourth = self.export('approved', 'xlsx')
        self.assertEqual(fourth.status_code, 201)  # never answered: it names no writer (D-X-29)
        self.assertNotIn(fourth.json()['id'], (str(bare.pk), first.json()['id'], second.json()['id']))
        self.assertEqual(self.export('approved', 'xlsx').json()['id'], fourth.json()['id'])  # this writer's own: reused
        self.assertEqual(Export.objects.filter(fmt='xlsx').count(), 4)

    @override_settings(EXPORT_LIMIT_PER_MEMBER=(10_000, 600), EXPORT_LIMIT_PER_WORKSPACE=(10_000, 3600))  # D-X-28
    def test_a_file_that_cannot_be_made_stores_nothing_writes_no_row_and_logs_only_a_fixed_reason(self):
        from tests.test_physician_xlsx import HEAD, planted, rezip  # the gate's planted shapes, made the same way
        self.assertEqual(exports.XLSX_NOT_MADE, 'The Excel file could not be made for this coding review. Nothing was '
                                                'saved. The approved PDF lists the same codes.')
        self.assertNotIn('try again', exports.XLSX_NOT_MADE.lower())  # the same saved state refuses again (D-X-14)
        self.approve('45385')
        current = state.current_decisions(self.round)
        good = exports.render_xlsx(exports.snapshot(self.enc, self.round, current, 'approved', self.reviewer,
                                                    timezone.now()), self.enc, self.round)
        sheet1 = 'xl/worksheets/sheet1.xml'
        real = physician_report.build

        def appended(*args, **kwargs):  # a release-3-like row: a line appended inside details[1] (C1-2)
            report = real(*args, **kwargs)
            row = report.rows[0]
            row = dataclasses.replace(row, details=(row.details[0], row.details[1] + ' · Diagnoses A, B'))
            return dataclasses.replace(report, rows=(row,) + report.rows[1:])
        bad = [(b'%PDF-1.7 Synthetic EGD and colonoscopy', 'not-a-zip'),
               (planted(good, sheet1, HEAD, HEAD + '<!DOCTYPE worksheet>'), 'doctype-or-entity'),
               (planted(good, sheet1, '<c r="A5" s="3"><v>1</v></c>', '<c r="A5" s="3"><f>1+1</f><v>1</v></c>'),
                'formula'),
               (rezip(good, add=[('xl/sharedStrings.xml', b'<sst/>')]), 'parts-differ'),
               (planted(good, sheet1, '<c r="B5" s="2" t="inlineStr"><is><t xml:space="preserve">45385</t></is></c>',
                        '<c r="B5" s="2" t="s"><v>0</v></c>'), 'cell-type'),
               (rezip(good, deflate=[sheet1]), 'entry-not-stored'),
               (planted(good, sheet1, '<sheetView tabSelected="1" workbookViewId="0">', '<sheetView tabSelected="1">'),
                'attribute-missing')]
        cases = [(mock.patch.object(physician_xlsx, 'write', side_effect=RuntimeError('Synthetic EGD and colonoscopy')),
                  'RuntimeError'),
                 (mock.patch.object(physician_report, 'build', side_effect=appended), 'line-and-modifiers-differ'),
                 (mock.patch.object(physician_xlsx, 'write', side_effect=physician_xlsx.Refused('Synthetic EGD')),
                  'Refused')]
        cases += [(mock.patch.object(physician_xlsx, 'write', return_value=content), name) for content, name in bad]
        for patcher, logged in cases:
            with self.subTest(logged=logged):
                before = tables_now()
                with patcher, fresh_folders(self), self.assertLogs('studio.exports', 'ERROR') as logs:
                    refused = self.export('approved', 'xlsx')
                self.assert_only_charged(before, tables_now())
                self.assertEqual((refused.status_code, refused.json()), (503, {'error': exports.XLSX_NOT_MADE,
                                                                               'details': {}}))
                self.assertEqual(len(logs.output), 1)
                self.assertRegex(logs.output[0], rf'approved Excel file not made for encounter {self.enc.pk} round 1: '
                                                 rf'(?:[a-z-]+, )*{logged}(?:, [a-z-]+)*$')
                self.assertNotIn('Synthetic', logs.output[0])  # never the document's words
        long = self.encounter(title='Synthetic note with a long modifier')  # a saved cell over 32,767 units
        r.write_round(long, codes=[r.row('45385', 'ready', modifiers=['x' * 32768])])
        self.assertEqual(self.decide(long, 'L1', '45385', 'approve').status_code, 201)
        before = tables_now()
        with fresh_folders(self), self.assertLogs('studio.exports', 'ERROR') as logs:
            refused = self.post(f'/api/encounters/{long.pk}/reports', {'kind': 'approved', 'fmt': 'xlsx', 'round': 1})
        self.assert_only_charged(before, tables_now())
        self.assertEqual((refused.status_code, refused.json()['error']), (503, exports.XLSX_NOT_MADE))
        self.assertTrue(logs.output[0].endswith(': cell-too-long'), logs.output)
        self.assertFalse(Export.objects.filter(fmt='xlsx').exists())
        self.assertFalse(models.AuditEvent.objects.filter(event='export.created').exists())
        self.assertEqual(self.export('approved', 'xlsx').status_code, 201)  # the control: unpatched, it is made

    def test_the_refusal_tests_instruments_each_fail_on_what_they_are_for(self):
        """The positive control of tables_now, stored_files and fresh_folders (refutation round 2, gate-1, where a
        count-only reading could not fail): a row changed in place, a row deleted with another added, a file left in the
        store, and a file kept in the fresh state folder or in a temporary file, each seen."""
        before = tables_now()
        models.Encounter.objects.filter(pk=self.enc.pk).update(state='failed')  # in place: the count is the same
        self.assertNotEqual(tables_now()[0]['studio.Encounter'], before[0]['studio.Encounter'])
        self.assertEqual(tables_now()[0]['studio.Encounter'][0], before[0]['studio.Encounter'][0])
        beat = models.WorkerBeat.objects.create(name='x2-control-1', beat_at=timezone.now())
        middle = tables_now()
        models.WorkerBeat.objects.filter(pk=beat.pk).delete()
        models.WorkerBeat.objects.create(name='x2-control-2', beat_at=beat.beat_at)  # one out, one in: the same count
        self.assertNotEqual(tables_now()[0]['studio.WorkerBeat'], middle[0]['studio.WorkerBeat'])
        self.assertEqual(tables_now()[0]['studio.WorkerBeat'][0], middle[0]['studio.WorkerBeat'][0])
        kept = Path(settings.ORIGINALS_DIR, 'synthetic-instrument-control.bin')
        kept.write_bytes(b'synthetic')
        try:
            self.assertEqual(set(stored_files()) - set(middle[1]), {'synthetic-instrument-control.bin'})
        finally:
            kept.unlink()
        for keep in (lambda: Path(settings.STATE_DIR, 'kept.bin').write_bytes(b'synthetic'),
                     lambda: tempfile.NamedTemporaryFile(delete=False).close()):
            with self.subTest(kept=keep), self.assertRaisesMessage(AssertionError, 'a file kept on disk'):
                with fresh_folders(self):
                    keep()

    @override_settings(EXPORT_LIMIT_PER_MEMBER=(1, 600))
    def test_a_refused_excel_request_is_counted_as_a_failed_pdf_is(self):
        """D-X-28, kept by the lead's ruling of 2026-11-26: the limits are charged before the file is rendered, so a
        request that ends in NotMade has been counted - and with it the member's next report of the window is refused."""
        self.approve('45385')
        with mock.patch.object(timezone, 'now', return_value=rate.window_start(600) + timedelta(seconds=601)):
            before = tables_now()
            with mock.patch.object(physician_xlsx, 'write', side_effect=physician_xlsx.Refused('cell-too-long')), \
                    fresh_folders(self), self.assertLogs('studio.exports', 'ERROR'):
                self.assertEqual(self.export('approved', 'xlsx').status_code, 503)
            self.assert_only_charged(before, tables_now())
            self.assertEqual(self.export('approved').status_code, 429)  # the one report of the window was spent
        self.assertFalse(Export.objects.exists())

    def test_the_file_and_its_export_created_row_are_written_in_one_transaction(self):
        self.approve('45385')
        real = audit.record

        def failing(workspace, event, **kwargs):
            if event == 'export.created':
                raise RuntimeError('the audit row could not be written')
            return real(workspace, event, **kwargs)
        with mock.patch.object(audit, 'record', side_effect=failing), self.assertRaises(RuntimeError):
            exports.create(self.enc, self.reviewer, 'approved', 'xlsx', round_number=self.round.number)
        self.assertEqual(Export.objects.count(), 0)
        made = exports.create(self.enc, self.reviewer, 'approved', 'xlsx', round_number=self.round.number)  # control
        self.assertEqual((made.fmt, made.reused), ('xlsx', False))

    def test_the_history_names_the_excel_file_apart_from_the_pdfs(self):
        self.approve('45385')
        for kind, fmt in (('draft', 'pdf'), ('approved', 'pdf'), ('approved', 'xlsx')):
            self.assertEqual(self.export(kind, fmt).status_code, 201)
        label = self.reviewer.label()
        texts = [item['text'] for item in self.client.get(f'/api/encounters/{self.enc.pk}').json()['activity']
                 if 'made by' in item['text']]
        self.assertEqual(texts, [f'Draft download made by {label}.', f'Approved download made by {label}.',
                                 f'Approved Excel file made by {label}.'])


class ExcelAmaLineTests(ExportCase):
    """Release 3.1 (R4-7) on the Excel file, which shows CPT® codes as both PDFs do: the AMA's line is the row above
    every sheet's closing marker, read from studio.ama; and the state its export.created row records names that line,
    as a PDF's does (customer.report_state's notice), so once the line's words change a stored Excel file is listed
    earlier and the next request makes it again with the new words; the earlier copy is served exactly as stored."""

    def cells(self, row):
        """Every worksheet's XML the stored file holds, in order."""
        with zipfile.ZipFile(io.BytesIO(self.download(row).content)) as archive:
            return [archive.read(name).decode('utf-8') for name in sorted(archive.namelist())
                    if name.startswith('xl/worksheets/')]

    def listed(self):
        return [(item['id'], item['current']) for item in self.client.get(f'/api/encounters/{self.enc.pk}').json()['reports']]

    def test_every_sheet_carries_the_line_and_a_new_wording_makes_the_file_again(self):
        self.approve('45385')
        made = self.export('approved', 'xlsx').json()
        line = ama.AMA_LINE
        sheets = self.cells(made)
        for sheet in sheets:
            self.assertEqual(sheet.count(f'>{line}<'), 1)
        self.assertEqual(len(sheets), 3)
        self.assertEqual(self.export('approved', 'xlsx').json()['id'], made['id'])  # the control: current, answered
        words = 'CPT® is a registered trademark of the American Medical Association. CPT © 2027 (synthetic new words).'
        with mock.patch.object(ama, 'AMA_LINE', words):
            self.assertEqual(self.listed(), [(made['id'], False)])
            again = self.export('approved', 'xlsx')
            self.assertEqual(again.status_code, 201)
            fresh = again.json()
            for sheet in self.cells(fresh):
                self.assertEqual((sheet.count(f'>{words}<'), sheet.count(line)), (1, 0))
            self.assertEqual(self.export('approved', 'xlsx').json()['id'], fresh['id'])
        for sheet in self.cells(made):  # the earlier copy, as stored
            self.assertEqual(sheet.count(f'>{line}<'), 1)


class ReadersMeetTheWriterTests(ExportCase):
    """X-15 (C3-2, C3-8): the scan's Excel reader and the walk's run on the writer's own bytes, made through the API, so
    neither can drift from the writer behind a stand-in of its own. No file is written: the walk's reader is given the
    bytes on node's stdin."""

    def made(self, client=None):
        self.approve('45385')
        row = self.export('approved', 'xlsx', client=client).json()
        return self.download(row, client=client).content

    def test_the_scans_reader_reads_the_writers_file_whole_and_finds_nothing_in_it(self):
        sc = r.scan_customer()
        content = self.made()
        self.assertTrue(sc.is_xlsx(content, physician_xlsx.MEDIA_TYPE, 'xlsx'))
        self.assertTrue(sc.is_xlsx(content))  # by its contents alone, too
        reading = sc.read_xlsx(content)
        self.assertEqual(reading.sheets, list(physician_xlsx.SHEET_NAMES))
        self.assertIn(('Approved codes', 'B5', '45385'), reading.cells)
        self.assertIn(('Approved codes', 'A1', 'Synthetic data · Not for billing or claims'), reading.cells)
        ctx = sc.scan_context(sc.quotations(self.client.get(f'/api/encounters/{self.enc.pk}').json()))
        self.assertEqual(sc.scan_xlsx(reading, ctx, 'approved.xlsx'), [])

    def test_a_denied_word_in_a_members_name_is_found_in_exactly_the_cells_that_print_it(self):
        sc = r.scan_customer()
        models.User.objects.filter(pk=self.reviewer.pk).update(display_name='Dr. Tokens')  # it approves the code
        content = self.made(client=self.client_for(self.viewer))  # another member makes the file (its Prepared)
        reading = sc.read_xlsx(content)
        about = next(ref for sheet, ref, text in reading.cells if sheet == 'About this file' and text == 'Approved by')
        hits = {(hit['id'], hit['where']) for hit in sc.scan_xlsx(reading, sc.scan_context(), 'approved.xlsx')}
        self.assertEqual(hits, {('token', 'approved.xlsx Approved codes F5'),
                                ('token', f'approved.xlsx About this file B{about[1:]}')})

    def walk_problems(self, content, encounter):
        """ops/walk.cjs xlsxProblems over ``content``, run by node with the bytes on its stdin."""
        node = shutil.which('node')
        if node is None:
            self.skipTest('node is not installed; the walk\'s reader needs it')
        script = ("const walk = require(process.argv[1]); const chunks = [];"
                  "process.stdin.on('data', chunk => chunks.push(chunk));"
                  "process.stdin.on('end', () => process.stdout.write(JSON.stringify("
                  "walk.xlsxProblems(Buffer.concat(chunks), JSON.parse(process.argv[2])))));")
        result = subprocess.run([node, '-e', script, str(r.ROOT / 'ops' / 'walk.cjs'), json.dumps(encounter)],
                                input=content, capture_output=True, timeout=60, check=False)
        self.assertEqual(result.returncode, 0, result.stderr[-2000:])
        return json.loads(result.stdout)

    def test_the_walks_reader_reads_the_writers_file_as_the_server_lays_it_out(self):
        content = self.made()
        payload = self.client.get(f'/api/encounters/{self.enc.pk}').json()
        self.assertEqual(self.walk_problems(content, {'codes': payload['codes']}), [])
        # the control: the same reader, on the same bytes, names what does not hold
        other = [dict(code) for code in payload['codes']]
        other[1] = {**other[1], 'decision': {'action': 'approve'}}
        self.assertEqual(len(self.walk_problems(content, {'codes': other})), 1)
        self.assertEqual(len(self.walk_problems(content[:len(content) // 2], {'codes': payload['codes']})), 1)

    def test_the_previews_file_has_the_writers_headings(self):
        """ops/dev_preview_server.cjs makes one of its own, which the walk's own tests read in place of the writer's."""
        from tests.test_physician_xlsx import cells_of
        node = shutil.which('node')
        if node is None:
            self.skipTest('node is not installed; the preview needs it')
        made = subprocess.run([node, '-e', 'process.stdout.write(require(process.argv[1]).previewWorkbook({}))',
                               str(r.ROOT / 'ops' / 'dev_preview_server.cjs')], capture_output=True, timeout=60, check=False)
        self.assertEqual(made.returncode, 0, made.stderr[-2000:])
        cells = cells_of(made.stdout)
        for sheet, headers in (('Approved codes', physician_xlsx.HEADERS[:physician_xlsx.code_columns(False)]),
                               ('Approved diagnoses', physician_xlsx.DX_HEADERS)):
            with self.subTest(sheet=sheet):
                self.assertEqual(tuple(value for ref, (_kind, value, _style) in cells[sheet].items() if ref[1:] == '4'),
                                 headers)


class ReuseTests(ExportCase):
    """Release 1, C5: asking again for a report that is still current returns the stored copy (200, one export.reused
    row), so clicks stop piling up copies of PHI; a new decision makes the next request render a fresh one. The lock
    is the document's row alone."""

    def make(self, kind='draft', client=None):
        return (client or self.client).post(f'/api/encounters/{self.enc.pk}/reports', data=json.dumps(
            {'kind': kind, 'fmt': 'pdf', 'round': self.round.number}), content_type='application/json')

    def test_two_clicks_make_one_row_and_a_decision_in_between_makes_two(self):
        first, second = self.make(), self.make()
        self.assertEqual((first.status_code, second.status_code), (201, 200))
        self.assertEqual(first.json(), second.json())
        self.assertEqual(Export.objects.filter(encounter=self.enc).count(), 1)
        reused = models.AuditEvent.objects.get(event='export.reused')
        self.assertEqual((reused.data['export'], reused.actor_id), (first.json()['id'], self.reviewer.pk))
        self.assertEqual(models.AuditEvent.objects.filter(event='export.created').count(), 1)
        self.assertEqual(self.decide(self.enc, 'L1', '45385', 'approve', round_number=self.round.number).status_code,
                         201)
        third = self.make()
        self.assertEqual(third.status_code, 201)
        self.assertNotEqual(third.json()['id'], first.json()['id'])
        self.assertEqual(Export.objects.filter(encounter=self.enc).count(), 2)
        self.assertEqual(self.make().status_code, 200)  # and that one is reused in its turn
        # another kind is another report
        self.assertEqual(self.make('approved').status_code, 201)
        self.assertEqual(Export.objects.filter(encounter=self.enc).count(), 3)

    def test_a_copy_made_meanwhile_is_answered_as_the_stored_copy(self):
        """The made path re-checks under the document's lock. Another click may make the report between this
        request's first look and its lock - here, while this request is being counted. That copy is answered as the
        stored copy and never made twice."""
        made = []

        def charge():  # between the first look and the lock: another click makes the report
            made.append(exports.create(self.enc, self.viewer, 'draft', 'pdf', round_number=self.round.number))
        answer = exports.create(self.enc, self.reviewer, 'draft', 'pdf', round_number=self.round.number, charge=charge)
        self.assertEqual(len(made), 1)
        self.assertEqual((answer.reused, answer.pk), (True, made[0].pk))
        self.assertEqual(Export.objects.filter(encounter=self.enc).count(), 1)
        self.assertEqual(models.AuditEvent.objects.filter(event='export.created').count(), 1)
        self.assertEqual(models.AuditEvent.objects.get(event='export.reused').actor_id, self.reviewer.pk)

    def test_the_stored_copy_names_who_first_made_it(self):
        first = self.make()
        again = self.make(client=self.client_for(self.viewer))  # viewers keep making reports (owner decision D8)
        self.assertEqual((again.status_code, again.json()['id']), (200, first.json()['id']))
        self.assertEqual(Export.objects.get(pk=first.json()['id']).created_by_id, self.reviewer.pk)
        self.assertEqual(models.AuditEvent.objects.get(event='export.reused').actor_id, self.viewer.pk)

    def test_the_lock_is_the_documents_row_alone(self):
        with CaptureQueriesContext(connection) as queries:
            self.assertEqual(self.make().status_code, 201)
        locks = [query['sql'] for query in queries.captured_queries if 'FOR UPDATE' in query['sql']]
        document = [sql for sql in locks if 'FROM "studio_encounter"' in sql]
        self.assertEqual(len(document), 1, locks)
        self.assertEqual(document[0][document[0].index('FOR UPDATE'):], 'FOR UPDATE OF "studio_encounter"')
        self.assertIn('"studio_workspace"', document[0])  # the practice is read in the same query, never locked
        for sql in locks:
            self.assertNotIn('studio_workspace', sql[sql.index('FOR UPDATE'):])


class AmaLineStateTests(ExportCase):
    """Release 3.1 (R4-7; its refutation, complete-0 and -1): the state a report carries names the AMA's line it was
    drawn with (customer.report_state's notice), so release 1's reuse rule (C5) never answers, as current, a report
    stored before release 3.1 - its export.created row as release 3 wrote it, naming no line - nor one drawn before the
    line's words changed: the next request makes it again with the line as it is now. The stored copy stays listed,
    earlier, and is served exactly as stored."""

    def release_3_copy(self, kind):
        """A ``kind`` report as release 3 made it: drawn with no line, its state naming none."""
        state_of = customer.report_state

        def release_3_state(encounter_id, *args, **kwargs):  # release 4.5's report_state also takes the round
            # release 3 recorded neither the line (release 3.1) nor the page check (release 4.5) nor the words of its
            # uncited quotes (release 4.6, the clinical lens's R46-LENS-7)
            return {key: value for key, value in state_of(encounter_id, *args, **kwargs).items()
                    if key not in ('notice', 'pages', 'quotes')}
        with mock.patch.object(ama, 'AMA_LINE', ''), mock.patch.object(customer, 'report_state', release_3_state):
            made = self.export(kind)
        self.assertEqual(made.status_code, 201, made.content)
        return made.json()

    def listed(self):
        return [(item['id'], item['current']) for item in self.client.get(f'/api/encounters/{self.enc.pk}').json()['reports']]

    def test_a_report_release_3_made_is_made_again_with_the_line_and_its_copy_stays_as_stored(self):
        self.approve('45385')
        for kind in ('draft', 'approved'):
            with self.subTest(kind=kind):
                old = self.release_3_copy(kind)
                stored = self.download(old).content
                self.assertNotIn(ama.AMA_LINE, pdf_text(stored))  # as release 3 drew it
                row = models.AuditEvent.objects.get(event=customer.EXPORT_MADE, data__export=old['id'])
                self.assertEqual(set(row.data[customer.MADE_FROM]), {'acts', 'lists', 'offers'})  # release 3's state
                self.assertIn((old['id'], False), self.listed())  # never listed as a current download
                again = self.export(kind)
                self.assertEqual(again.status_code, 201, 'made again, not the stored copy answered (200)')
                fresh = again.json()
                self.assertNotEqual(fresh['id'], old['id'])
                self.assertIs(fresh['current'], True)
                self.assertIn(ama.AMA_LINE, pdf_text(self.download(fresh).content))
                self.assertEqual(self.download(old).content, stored)  # the earlier copy, served exactly as stored
                self.assertEqual(self.export(kind).json()['id'], fresh['id'])  # the fresh copy is answered again
                self.assertEqual(self.listed()[:2], [(fresh['id'], True), (old['id'], False)])
        self.assertEqual(Export.objects.filter(encounter=self.enc).count(), 4)

    @override_settings(STORAGES={'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
                                 'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'}})
    def test_once_the_lines_words_change_every_stored_report_is_made_again_with_the_new_words(self):
        line = ama.AMA_LINE
        made = self.export('draft').json()
        self.assertEqual(self.export('draft').json()['id'], made['id'])  # the control: current, answered again
        words = 'CPT® is a registered trademark of the American Medical Association. CPT © 2027 (synthetic new words).'
        with mock.patch.object(ama, 'AMA_LINE', words):  # the AMA's own wording, or the next year, in the one constant
            self.assertEqual(self.listed(), [(made['id'], False)])
            again = self.export('draft')
            self.assertEqual(again.status_code, 201)
            fresh = again.json()
            text = pdf_text(self.download(fresh).content)
            self.assertIn(words, text)
            self.assertNotIn(line, text)
            self.assertEqual(self.export('draft').json()['id'], fresh['id'], 'its state names the words it was drawn with')
            self.assertContains(self.client.get('/'), words)  # the page prints what the report prints
        self.assertIn(line, pdf_text(self.download(made).content))  # the earlier copy, as stored


class AddendumTests(ExportCase):
    """Ruling DA-18: a document made of a dictated note to which an addendum was signed. No coding review reads one, so a
    report made from then on says it, with when, and that its codes were made without it, whenever they were approved;
    and one stored before it is earlier and is made again (customer.MADE_FROM's 'addenda'). A document without a signed
    addendum has the report it had, and one no dictation made by the statements it took."""
    PAIRS = (('draft', 'pdf'), ('approved', 'pdf'), ('approved', 'xlsx'))
    SIGNED = tuple(datetime(2027, 1, day, 7, 0, tzinfo=dt_timezone.utc) for day in (15, 17))  # the evening before, there
    SAID = ('An addendum to this note was signed on 14 Jan 2027, 11:00 PM PST. The codes in this report were made without '
            'it.',
            'Addenda to this note were signed on 14 Jan 2027, 11:00 PM PST and on 16 Jan 2027, 11:00 PM PST. The codes in '
            'this report were made without them.')

    def setUp(self):
        super().setUp()
        self.enc, self.round = self.document(pdf=False)
        self.note = self.dictated(self.enc)

    def dictated(self, enc):
        """The signed dictation ``enc`` is made of from now on."""
        note = dictation_support.dictation(models.Membership.objects.get(user=self.reviewer),
                                           state=dictation_models.Dictation.SIGNED)
        dictation_support.handed_over(note, enc.current_revision)
        return note

    def document(self, **kwargs):
        """A document coded in one round, one of its lines approved before any addendum is signed: (it, the round)."""
        enc = self.encounter(**kwargs)
        round_ = r.write_round(enc, codes=[r.row('45385', 'ready'), r.row('45380', 'needs_review')])
        self.assertEqual(self.decide(enc, 'L1', '45385', 'approve').status_code, 201)
        return enc, round_

    def made(self, pair, status) -> dict:
        answer = self.export(*pair)
        self.assertEqual(answer.status_code, status, answer.content)
        return answer.json()

    def words(self, row) -> str:
        """What a stored report says: the PDF's text, or the text of every cell of the Excel file's three sheets."""
        from tests.test_physician_xlsx import cells_of
        content = self.download(row).content
        if row['fmt'] == 'pdf':
            return pdf_text(content)
        self.assertEqual(physician_xlsx.problems(content), ())
        return ' '.join(value for sheet in cells_of(content).values() for _kind, value, _style in sheet.values())

    def state_of(self, row) -> dict:
        return models.AuditEvent.objects.get(event=customer.EXPORT_MADE,
                                             data__export=row['id']).data[customer.MADE_FROM]

    def current(self) -> list:
        return sorted(item['id'] for item in self.client.get(f'/api/encounters/{self.enc.pk}').json()['reports']
                      if item['current'])

    def test_a_report_says_the_signed_addenda_and_one_stored_before_is_made_again(self):
        stored = {pair: self.made(pair, 201) for pair in self.PAIRS}
        dictation_support.addendum_to(self.note)  # begun and not signed: nobody but its doctor is told of it
        for pair, row in stored.items():
            self.assertNotRegex(self.words(row), '(?i)addend')
            self.assertNotIn('addenda', self.state_of(row))
            self.assertEqual(self.made(pair, 200)['id'], row['id'])
        self.assertEqual(self.current(), sorted(row['id'] for row in stored.values()))
        signed = []
        for moment, said in zip(self.SIGNED, self.SAID):
            signed.append(str(dictation_support.addendum_to(self.note, moment).pk))
            self.assertEqual(self.current(), [], 'no stored report says this one')
            for pair in self.PAIRS:
                with self.subTest(report=pair, addenda=len(signed)):
                    earlier = self.words(stored[pair])
                    row = self.made(pair, 201)
                    self.assertIn(said, self.words(row))
                    self.assertEqual(self.state_of(row)['addenda'], signed)
                    self.assertEqual(self.made(pair, 200)['id'], row['id'])
                    self.assertEqual(self.words(stored[pair]), earlier)  # served as it was made
                    stored[pair] = row
            self.assertEqual(self.current(), sorted(row['id'] for row in stored.values()))
        first_page = ' '.join(r.pdf_pages(self.download(stored['approved', 'pdf']).content)[0].split())
        self.assertLess(first_page.index(self.SAID[1]), first_page.index('45385'))  # read before the codes

    def test_without_a_signed_addendum_a_report_is_what_it_was_by_the_same_statements(self):
        """An uploaded document's is held to main 78d6f6b0's own modules, with DA-27's times, both at one moment. A dictated
        one's, which takes one statement more to say that it was dictated (physician_report) and one to read its addenda,
        is the same once its doctor has begun one. The control: once it is signed the report differs."""
        from tests.support import main_78d6f6b0 as main
        now = timezone.now()

        def made(maker, enc, pair):
            with mock.patch.object(timezone, 'now', return_value=now), CaptureQueriesContext(connection) as asked:
                with transaction.atomic():
                    row = maker.create(enc, self.reviewer, *pair, round_number=1)
                    statements = len(asked)
                    content = exports.stored_bytes(enc.workspace_id, row)  # as it was made: a stored report is sealed
                    transaction.set_rollback(True)
            return hashlib.sha256(content).hexdigest(), statements
        uploaded, dictated = self.document()[0], {}
        for pair in self.PAIRS:
            with self.subTest(report=pair):
                held, statements = made(main.module('exports', da27=True), uploaded, pair)
                statements += 1  # the practice's key, read to seal the report: main 78d6f6b0 stored it plain
                self.assertEqual(made(exports, uploaded, pair), (held, statements))
                dictated[pair] = made(exports, self.enc, pair)
                self.assertEqual(dictated[pair][1], statements + 2)
        dictation_support.addendum_to(self.note)
        self.assertEqual({pair: made(exports, self.enc, pair) for pair in self.PAIRS}, dictated)
        dictation_support.addendum_to(self.note, self.SIGNED[0])
        for pair, (sha_before, asked_before) in dictated.items():
            sha, asked = made(exports, self.enc, pair)
            self.assertNotEqual(sha, sha_before)
            self.assertEqual(asked, asked_before)

    def test_an_addendum_signed_while_a_report_waited_for_its_document_is_said(self):
        """A report waits for the document's row while another is made of it, and the statement that then takes the row
        tells what stood before the wait: here the signature comes right after that statement was answered."""
        for pair in self.PAIRS:
            signed = []

            def meanwhile(execute, sql, params, many, context):
                answer = execute(sql, params, many, context)
                if 'FOR UPDATE' in sql and 'FROM "studio_encounter"' in sql and not signed:
                    signed.append(None)  # once: its own statements come by here too
                    signed[0] = str(dictation_support.addendum_to(self.note, self.SIGNED[0]).pk)
                return answer
            with self.subTest(report=pair):
                with connection.execute_wrapper(meanwhile):
                    row = self.made(pair, 201)
                self.assertIn(self.SAID[0], self.words(row))
                self.assertEqual(self.state_of(row)['addenda'], signed)
                self.assertEqual(self.current(), [row['id']])
                dictation_models.Dictation.objects.filter(pk=signed[0]).update(adds_to=None)  # none again, for the next

    def test_a_report_says_nothing_of_an_addendum_its_document_was_coded_with(self):
        """A release after this one codes a document again together with an addendum to its note, and links it to that
        document as the note is linked: a report that said it was left out is earlier from then on."""
        added = dictation_support.addendum_to(self.note, self.SIGNED[0])
        stored = {pair: self.made(pair, 201) for pair in self.PAIRS}
        self.assertEqual(self.current(), sorted(row['id'] for row in stored.values()))
        dictation_support.handed_over(added, f.paste(self.enc, self.reviewer))
        self.assertEqual(self.current(), [])
        for pair, earlier in stored.items():
            with self.subTest(report=pair):
                row = self.made(pair, 201)
                self.assertNotEqual(row['id'], earlier['id'])
                self.assertNotRegex(self.words(row), '(?i)addend')
                self.assertNotIn('addenda', self.state_of(row))
                self.assertEqual(self.made(pair, 200)['id'], row['id'])

    def test_a_report_that_lists_no_code_says_that_the_coding_review_was_made_without_it(self):
        """One that was not asked for diagnoses, and one that found none either. A diagnosis alone is a code of the report."""
        diagnosis = r.diagnosis_row('D1', 'K63.5', 'needs_review')
        for diagnoses, made in ((None, 'coding review was'), ([], 'coding review was'),
                                ([diagnosis], 'codes in this report were')):
            with self.subTest(diagnoses=diagnoses and len(diagnoses)):
                self.enc = self.encounter(pdf=False)
                self.round = r.write_round(self.enc, codes=[], diagnoses=diagnoses)
                if diagnoses is not None:
                    models.CodingRound.objects.filter(pk=self.round.pk).update(
                        context={**self.round.context, jobs.ICD10_KEY: 'on'})
                dictation_support.addendum_to(self.dictated(self.enc), self.SIGNED[0])
                words = self.words(self.made(('draft', 'pdf'), 201))
                self.assertIn(f'An addendum to this note was signed on 14 Jan 2027, 11:00 PM PST. The {made} made '
                              'without it.', words)
                self.assertEqual('codes in this report' in words, bool(diagnoses))

    def test_the_day_of_the_latest_approval_is_the_practice_s_and_names_its_zone_beside_an_addendum(self):
        """An approval of 5:10 PM in the practice's zone is of the next day in UTC. Told so, an addendum signed at 9:00 PM
        of the same evening would read as if it had come before it (DA-27). In a zone further east than the addendum's the
        approval before it can be of the next day all the same: so the day says whose it is."""
        evening = datetime(2026, 12, 15, 1, 10, tzinfo=dt_timezone.utc)
        signed = evening + timedelta(hours=3, minutes=50)
        for zone, approved, day, letters in (
                ('America/Los_Angeles', evening, '14 Dec 2026', 'PST'),
                ('America/New_York', evening, '14 Dec 2026', 'EST'),
                ('America/Puerto_Rico', signed - timedelta(minutes=20), '15 Dec 2026', 'AST')):
            zones.change(self.ws, zone)
            with mock.patch.object(timezone, 'now', return_value=approved):
                self.enc, self.round = self.document(pdf=False)
            added = dictation_support.addendum_to(self.dictated(self.enc), signed)
            dictation_models.Dictation.objects.filter(pk=added.pk).update(time_zone='America/Los_Angeles')
            for pair, shown in (
                    (('approved', 'pdf'), f'{day} Approved code Not approved, not listed Latest approval ({letters}) '),
                    (('approved', 'xlsx'), f'Latest approval ({letters}) {day} ')):
                with self.subTest(report=pair, zone=zone):
                    words = self.words(self.made(pair, 201))
                    self.assertIn('An addendum to this note was signed on 14 Dec 2026, 9:00 PM PST.', words)
                    self.assertIn(shown, words)
                    self.assertNotIn('UTC', words)

    def test_the_sentence_names_each_time_once_and_none_while_one_cannot_be_told(self):
        first, second, third = (f'{day} Jan 2027, 11:00 PM PST' for day in (14, 15, 16))
        for stamps, said in (
                ([first], self.SAID[0]),
                ([first] * 2, f'Addenda to this note were signed on {first}. The codes in this report were made without '
                              'them.'),
                ([first, third], self.SAID[1]),
                ([first, second, second, third], f'Addenda to this note were signed on {first} and on {second} and on '
                                                 f'{third}. The codes in this report were made without them.'),
                ([None], 'An addendum to this note was signed. The codes in this report were made without it.'),
                ([None] * 2, 'Addenda to this note were signed. The codes in this report were made without them.'),
                ([first, None], 'Addenda to this note were signed. The codes in this report were made without them.')):
            with self.subTest(stamps=stamps):
                added = [{'id': 'x', 'signed': stamp} for stamp in stamps]
                self.assertEqual(physician_report._addenda_fields(added, codes=True), {'addenda_note': said})
                self.assertEqual(physician_report._addenda_fields(added, codes=False),
                                 {'addenda_note': said.replace('codes in this report were', 'coding review was')})
        for none in ([], None):
            self.assertEqual(physician_report._addenda_fields(none, codes=True), {})


class PracticeZoneTests(ExportCase):
    """DA-27: a report is in the zone its practice has when it is made, and says which. It stays in that zone when the
    practice chooses another, and is not made at all while the zone's data cannot be loaded."""
    PAIRS = AddendumTests.PAIRS
    WINTER = datetime(2026, 12, 15, 5, 30, 5, tzinfo=dt_timezone.utc)  # the 14th in Los Angeles, the 15th in New York
    SUMMER = datetime(2027, 7, 1, 3, 30, tzinfo=dt_timezone.utc)  # the 30th of June in both, in daylight saving time
    made, words, current, dictated, document = (AddendumTests.made, AddendumTests.words, AddendumTests.current,
                                                AddendumTests.dictated, AddendumTests.document)

    def made_at(self, moment, pair) -> dict:
        """A report made at ``moment``, as the page lists it."""
        with mock.patch.object(timezone, 'now', return_value=moment):
            export = exports.create(models.Encounter.objects.get(pk=self.enc.pk), self.reviewer, *pair, round_number=1)
        return {'id': str(export.pk), 'fmt': export.fmt, 'filename': export.filename,
                'download_url': f'/api/reports/{export.pk}/download'}

    def test_every_time_of_a_report_is_the_practice_s_and_names_its_zone(self):
        """Coded and approved in winter and made in summer, in New York and for a practice that chose no zone. An addendum's
        time is a text of its own (customer.addenda); every other one is told in the practice's zone, and in no form but
        one, and the day of the latest approval is that zone's. The row of the report keeps the zone's name, its file is
        named for the practice's day, and what programs read of a PDF stays UTC."""
        for name, zone, day, stamp in (('America/Los_Angeles', report_times.PACIFIC, '14 Dec 2026', '20270630T203000'),
                                       ('America/New_York', report_times.NEW_YORK, '15 Dec 2026', '20270630T233000')):
            if name != 'America/Los_Angeles':
                zones.change(self.ws, name)
            with mock.patch.object(timezone, 'now', return_value=self.WINTER):
                self.enc, self.round = self.document(pdf=False)
            dictation_support.addendum_to(self.dictated(self.enc), AddendumTests.SIGNED[0])
            addendum = customer.addenda(self.enc)[0]['signed']
            for pair in self.PAIRS:
                with self.subTest(zone=name, report=pair):
                    row = self.made_at(self.SUMMER, pair)
                    words = self.words(row)
                    self.assertIn(f'An addendum to this note was signed on {addendum}. ', words)
                    words = words.replace(addendum, '')
                    self.assertEqual(set(re.findall(report_times.TIME, words)),
                                     {report_times.told(moment, zone) for moment in (self.WINTER, self.SUMMER)})
                    rest = re.sub(report_times.TIME, '', words)
                    self.assertNotRegex(rest, r'UTC|\d:\d\d')
                    self.assertEqual(re.findall(r'\d\d Dec 2026', rest), [day] if pair[0] == 'approved' else [])
                    self.assertEqual(row['filename'], f'CPT-Studio-{pair[0]}-r1-{stamp}.{pair[1]}')
                    self.assertEqual(models.AuditEvent.objects.get(event=customer.EXPORT_MADE, data__export=row['id'])
                                     .data['zone'], name)
                    if pair[1] == 'pdf':
                        made = PdfReader(io.BytesIO(f.report_bytes(row['id']))).metadata
                        self.assertEqual(made.creation_date, self.SUMMER)
                        self.assertEqual(made['/CreationDate'], "D:20270701033000+00'00'")

    def test_a_report_stays_in_the_zone_it_was_made_in(self):
        """Another zone makes no stored report earlier: each is current and is answered again, as it was made. The report
        of the next coding review is in the new one."""
        self.approve('45385')
        stored = {pair: self.made(pair, 201) for pair in self.PAIRS}
        before = {pair: self.words(row) for pair, row in stored.items()}
        zones.change(self.ws, 'America/New_York')
        self.assertEqual(self.current(), sorted(row['id'] for row in stored.values()))
        for pair, row in stored.items():
            with self.subTest(report=pair):
                again = self.made(pair, 200)
                self.assertEqual((again['id'], self.words(again)), (row['id'], before[pair]))
                self.assertRegex(before[pair], rf'Prepared {WHEN} by')
        r.write_round(self.enc, codes=[r.row('45385', 'ready')])
        self.assertEqual(self.decide(self.enc, 'L1', '45385', 'approve').status_code, 201)
        for pair in self.PAIRS:
            with self.subTest(report=pair, round=2):
                words = self.words(self.made(pair, 201))
                self.assertRegex(words, r'Prepared \d{1,2} [A-Z][a-z]{2} \d{4}, \d{1,2}:\d\d [AP]M E[SD]T by')
                self.assertNotRegex(words, r'\bP[SD]T\b')

    def test_while_the_zone_s_data_cannot_be_loaded_no_report_is_made_and_a_stored_one_is_given_out(self):
        """The refusal says what the page says when a file cannot be made now; nothing is stored, recorded or counted."""
        self.approve('45385')
        draft = self.made(('draft', 'pdf'), 201)
        before = tables_now()
        with mock.patch('dictation.printzone.zoneinfo.ZoneInfo', side_effect=OSError('no such file')):
            for pair in (('approved', 'pdf'), ('approved', 'xlsx')):
                with self.subTest(report=pair):
                    with fresh_folders(self), self.assertLogs('studio.exports', 'ERROR') as logs:
                        refused = self.export(*pair)
                    self.assertEqual((refused.status_code, refused.json()),
                                     (503, {'error': 'The file cannot be made right now. Nothing was saved. Try again '
                                                     'later.', 'details': {}}))
                    self.assertEqual(logs.output, [f'ERROR:studio.exports:no report made for practice {self.ws.pk}: its '
                                                   'time zone America/Los_Angeles cannot be loaded'])
                    self.assertEqual(tables_now(), before)
                    with self.assertLogs('studio.exports', 'ERROR'), self.assertRaisesMessage(exports.NotMade,
                                                                                              exports.NOT_MADE_NOW):
                        exports.create(self.enc, self.reviewer, *pair, round_number=1)  # nor once the request is counted
            self.assertEqual(tables_now(), before)
            self.assertEqual(self.made(('draft', 'pdf'), 200)['id'], draft['id'])
        self.made(('approved', 'pdf'), 201)  # once it can be loaded

    def test_while_the_zone_of_an_addendum_cannot_be_loaded_no_report_is_made_without_its_time(self):
        """The practice's own can be: a report made then would be stored, and be current, without the time for good."""
        self.enc, self.round = self.document(pdf=False)
        added = dictation_support.addendum_to(self.dictated(self.enc), AddendumTests.SIGNED[0])
        dictation_models.Dictation.objects.filter(pk=added.pk).update(time_zone='America/Puerto_Rico')
        load, told = zoneinfo.ZoneInfo, customer.addenda(self.enc)[0]['signed']
        self.assertTrue(told.endswith(' AST'))

        def loaded(name):
            if name == 'America/Puerto_Rico':
                raise OSError('no such file')
            return load(name)
        for pair in self.PAIRS:
            with self.subTest(report=pair):
                with mock.patch('dictation.printzone.zoneinfo.ZoneInfo', side_effect=loaded), self.assertLogs(
                        'studio.exports', 'ERROR') as logs:
                    refused = self.export(*pair)
                self.assertEqual((refused.status_code, refused.json()['error']), (503, exports.NOT_MADE_NOW))
                self.assertEqual(logs.output, [f'ERROR:studio.exports:no report made of document {self.enc.pk}: the time '
                                               'zone of an addendum cannot be loaded'])
                self.assertFalse(Export.objects.filter(kind=pair[0], fmt=pair[1]).exists())
                self.assertIn(f'An addendum to this note was signed on {told}. ', self.words(self.made(pair, 201)))


class LimitTests(ExportCase):
    """Release 1, C5 (owner decision D8): 10 reports per member in 10 minutes, 60 per practice in an hour, 30 uploads per
    member in 10 minutes; over a limit the answer is 429 rate_limited with Retry-After, and the first refusal of a window
    writes one SecurityEvent. A copy current at the request's first look (lead ruling 2026-11-24), and a refusal found
    by that look, count toward no limit and are never refused by one; a request that sets out to make a report has
    been counted whatever then answers it (EXCEL-SPEC D-X-28; the Excel lane's refutation round 1, X1-10, X1-14)."""

    def ready(self, number):
        """Another document of the practice with a finished round, so asking for its report makes one."""
        enc = self.encounter(title=f'Synthetic limit note {number}')
        r.write_round(enc, codes=[r.row('45385', 'ready', reason='A 9 mm polyp was removed with a cold snare (page 2).',
                                        check_reason='The snare is documented.')])
        return enc

    def make(self, client, enc=None):
        enc = enc or self.enc
        return client.post(f'/api/encounters/{enc.pk}/reports', data=json.dumps(
            {'kind': 'draft', 'fmt': 'pdf', 'round': state.latest_round(enc).number}), content_type='application/json')

    def upload(self, client, number):
        return client.post('/api/encounters', {'text': f'SYNTHETIC NOTE {number}: colonoscopy to the cecum.',
                                               'synthetic_attestation': 'yes', 'title': f'Synthetic note {number}'})

    def assert_limited(self, answer):
        from tests.support import rounds
        self.assertEqual(answer.status_code, 429)
        body = answer.json()
        self.assertEqual(set(body), {'error', 'retry_after'})
        self.assertEqual(body['error'], 'rate_limited')
        self.assertEqual(answer['Retry-After'], str(body['retry_after']))
        self.assertTrue(1 <= body['retry_after'] <= 3600)
        scanner = rounds.scan_customer()
        self.assertEqual(scanner.shape_problems(body, scanner.CONTRACT['rate_limited']), [])

    def test_the_eleventh_report_a_member_makes_in_ten_minutes_is_refused(self):
        self.assertEqual(settings.EXPORT_LIMIT_PER_MEMBER, (10, 600))
        documents = [self.enc] + [self.ready(number) for number in range(1, 12)]
        # One moment for the whole window, never the real clock: a member's window is aligned to multiples of 600 s
        # since the epoch, so ten reports made on the real clock across a boundary were counted in two windows and the
        # eleventh was made (201; repair round 2's d2 suite met it at 22:10:00Z). The moment is a second into the next
        # window - never earlier than the session's own stamps, and within its idle limit.
        moment = rate.window_start(600) + timedelta(seconds=601)
        with mock.patch.object(timezone, 'now', return_value=moment):
            for number, enc in enumerate(documents[:10]):
                self.assertEqual(self.make(self.client, enc).status_code, 201, number)  # ten reports made
            before = Export.objects.count()
            self.assert_limited(self.make(self.client, documents[10]))
            self.assert_limited(self.make(self.client, documents[10]))
            self.assertEqual(Export.objects.count(), before)
            events = models.SecurityEvent.objects.filter(event='export.rate_limited')
            self.assertEqual(events.count(), 1)  # the first refusal of the window, once
            self.assertEqual((events.get().subject_id, events.get().workspace_id, events.get().data),
                             (self.reviewer.pk, self.ws.pk, {'scope': 'export.member', 'limit': 10, 'window_seconds': 600}))
            self.assertEqual(self.make(self.client, documents[0]).status_code, 200)  # a stored copy: it makes nothing
            self.assertEqual(self.make(self.client_for(self.viewer), documents[10]).status_code, 201)  # per member
        later = moment + timedelta(seconds=601)
        with mock.patch.object(timezone, 'now', return_value=later):  # a new window
            self.assertEqual(self.make(self.client, documents[11]).status_code, 201)

    @override_settings(EXPORT_LIMIT_PER_WORKSPACE=(3, 3600))
    def test_the_practice_limit_counts_every_member(self):
        # One moment for the whole test, as for the eleventh report (refutation round 3, regression-4): the practice's
        # window (3600 s) is aligned to the epoch too, so reports made on the real clock across a boundary were counted
        # in two windows and the limited one was made (201). A second into the next 600 s window is a second after an
        # hour's boundary or ten minutes before the next one.
        with mock.patch.object(timezone, 'now', return_value=rate.window_start(600) + timedelta(seconds=601)):
            made = [(self.client, self.enc), (self.client, self.ready(1)), (self.client_for(self.viewer), self.ready(2))]
            for client, enc in made:
                self.assertEqual(self.make(client, enc).status_code, 201)
            self.assert_limited(self.make(self.client_for(self.agent), self.ready(3)))
            self.assertEqual(models.SecurityEvent.objects.get(event='export.rate_limited').data['scope'],
                             'export.workspace')
            self.assert_limited(self.make(self.client, self.ready(4)))  # another document of the same practice: refused

    @override_settings(EXPORT_LIMIT_PER_MEMBER=(1, 600))
    def test_the_stored_copy_answered_again_counts_toward_no_limit(self):
        # one moment for the whole window, as for the eleventh report (refutation round 3, regression-4)
        with mock.patch.object(timezone, 'now', return_value=rate.window_start(600) + timedelta(seconds=601)):
            self.assertEqual(self.make(self.client).status_code, 201)  # the one report this member may make
            for number in range(12):
                self.assertEqual(self.make(self.client).status_code, 200, number)  # the stored copy, never refused
            self.assertEqual(models.AuditEvent.objects.filter(event='export.reused').count(), 12)
            self.assertFalse(models.SecurityEvent.objects.filter(event='export.rate_limited').exists())
            self.assert_limited(self.make(self.client, self.ready(1)))  # the second report made is the one refused

    def test_a_copy_another_request_made_meanwhile_is_answered_and_counted_as_the_api_says(self):
        """Refutation round 1, record-5 (X1-10): a request that finds no current copy at its first look is counted, and
        when another request makes the report while it waits for the document's lock it answers that copy (200) - so the
        limits count it, as create_report's docstring and API.md now say; one answered at its first look never counts."""
        said = ' '.join(api.create_report.__doc__.split())
        self.assertIn("one answered with the copy another request made while it waited for the document's lock", said)
        self.assertIn('never one answered from a copy current at its first look', said)
        self.assertNotIn('never a stored copy answered again', said)
        self.assertNotIn('a reused one never does', inspect.getsource(api.create_report))
        guide = ' '.join((settings.BASE_DIR / 'API.md').read_text(encoding='utf-8').split())
        self.assertIn("a request answered with the copy another request made while it waited for the document's lock "
                      '(`200`) has been counted', guide)
        self.assertNotIn('The stored copy counts toward no limit;', guide)
        real, made = rate.hit, []

        def hit(scope, key, **kwargs):  # this request's first count: another member makes the report meanwhile
            if not made:
                made.append(exports.create(self.enc, self.viewer, 'draft', 'pdf', round_number=self.round.number))
            return real(scope, key, **kwargs)
        before = counters()
        with mock.patch.object(rate, 'hit', side_effect=hit):
            answer = self.make(self.client)
        self.assertEqual((answer.status_code, answer.json()['id']), (200, str(made[0].pk)))
        self.assertEqual(counters(), {scope: count + 1 for scope, count in before.items()})  # answered as stored, counted
        self.assertEqual(models.AuditEvent.objects.filter(event='export.reused').count(), 1)
        again = counters()
        self.assertEqual(self.make(self.client).status_code, 200)  # the control: current at its first look
        self.assertEqual(counters(), again)

    def test_the_guides_and_exports_create_say_what_the_limits_count(self):
        """The Excel lane's refutation round 1 (X1-14, after X1-10): release 1 wrote "only a report actually made counts"
        in API.md, ARCHITECTURE.md and exports.create's docstring, but C5 counts a request once it sets out to make a
        report, whatever then answers it - the copy another request made meanwhile (record-5), NotMade (D-X-28), a
        refusal found under the document's lock (record-4). Each now says so, and none says the old sentence."""
        guides = {name: ' '.join((settings.BASE_DIR / name).read_text(encoding='utf-8').split())
                  for name in ('API.md', 'ARCHITECTURE.md')}
        guides['exports.create'] = ' '.join(exports.create.__doc__.split())
        for name, text in guides.items():
            with self.subTest(guide=name):
                self.assertNotIn('actually made counts', text)
                self.assertNotIn('A refusal (409) is never counted.', text)
        self.assertIn('or a refusal found under that lock (`409`)', guides['API.md'])
        self.assertIn('or a refusal (409) found under the lock', guides['ARCHITECTURE.md'])
        self.assertIn('a refusal (409) or NotMade (EXCEL-SPEC D-X-28)', guides['exports.create'])

    @override_settings(EXPORT_LIMIT_PER_MEMBER=(1, 600))
    def test_a_refused_request_counts_toward_no_limit(self):
        stale = self.client.post(f'/api/encounters/{self.enc.pk}/reports', data=json.dumps(
            {'kind': 'draft', 'fmt': 'pdf', 'round': self.round.number + 1}), content_type='application/json')
        for _ in range(3):
            self.assertEqual(self.client.post(f'/api/encounters/{self.enc.pk}/reports', data=json.dumps(
                {'kind': 'draft', 'fmt': 'pdf', 'round': self.round.number + 1}),
                content_type='application/json').status_code, 409)
        self.assertEqual(stale.status_code, 409)  # not the round the page shows: nothing is made
        unready = self.encounter(title='Synthetic note with no round yet')
        self.assertEqual(self.client.post(f'/api/encounters/{unready.pk}/reports', data=json.dumps(
            {'kind': 'draft', 'fmt': 'pdf', 'round': 1}), content_type='application/json').status_code, 409)
        self.assertEqual(self.make(self.client).status_code, 201)  # still within the limit of one

    def test_the_thirty_first_upload_of_a_member_in_ten_minutes_is_refused(self):
        self.assertEqual(settings.UPLOAD_LIMIT_PER_MEMBER, (30, 600))
        # one moment for the whole window, as for the eleventh report (refutation round 3, regression-4)
        with mock.patch.object(timezone, 'now', return_value=rate.window_start(600) + timedelta(seconds=601)):
            for number in range(30):
                self.assertEqual(self.upload(self.client, number).status_code, 201, number)
            before = models.Encounter.objects.count()
            self.assert_limited(self.upload(self.client, 30))
            self.assertEqual(models.Encounter.objects.count(), before)  # nothing stored or queued
            self.assertEqual(models.SecurityEvent.objects.get(event='upload.rate_limited').data,
                             {'scope': 'upload.member', 'limit': 30, 'window_seconds': 600})
            self.assertEqual(self.upload(self.client_for(self.agent), 31).status_code, 201)  # another member
