"""Unit tests for ops/scan_customer.py: the shared denylist and contract readers, and a loopback stand-in for the customer
surface the scanner signs in to and reads.

The stand-in serves synthetic payloads of the Fable coding build's customer contract (ops/verification/
customer-contract.json; built here - the session, the list, an encounter with its quotes, its original and view, its
exports, the page and its one script), answers 404 on every /ops/ URL and on every removed one, and signs the session in
and out as studio/views.py does (verify_login.py's tests hold that contract). Each leak the scanner must catch is a
switch on it. Nothing leaves the loopback.

The PDF export (the physician report, 2026-11-21) is read as its text, never its bytes: the stand-in's PDF and the
reader's own cases are small synthetic PDFs drawn here with ReportLab's canvas (invariant, Helvetica), which the
service installs (requirements.txt); the scanner reads them with pypdf (requirements-dev.txt).

    cd cpt-studio && python3 -B -m unittest discover -s ops -p 'test_verify_scan_customer.py' -v
"""
import functools
import importlib.util
import io
import json
import os
import re
import secrets
import sys
import tempfile
import threading
import unittest
import unittest.mock
import zipfile
from contextlib import redirect_stderr, redirect_stdout
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs
from xml.sax.saxutils import escape as xml_escape
import urllib.parse  # noqa: E402 - release 2: the cursor as the scan writes it

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location('cpt_scan_customer', HERE / 'scan_customer.py')
sc = importlib.util.module_from_spec(_spec)
sys.modules['cpt_scan_customer'] = sc
_spec.loader.exec_module(sc)

USERNAME, PASSWORD = 'review-agent', 'Synthetic-scan pass&+%<>"é-2026'
ENCOUNTER_ID = 'f6000000-0000-4000-8000-0000000000a1'
SECOND_ID = 'f6000000-0000-4000-8000-0000000000a2'  # release 2: the second page's document (R2-24's --all)
NEXT_PAGE = f'20261120T071000.000000Z~{ENCOUNTER_ID}'  # the first page's next cursor
VIEW_TAG = '"0b7f3a52-9c1e-4d2a-8f61-2a9e5d0c4b17"'  # an ETag as release 2's view carries it (R2-15)
DRAFT_ID, APPROVED_ID = 'f6000000-0000-4000-8000-0000000000d1', 'f6000000-0000-4000-8000-0000000000d2'
PDF_ID = 'f6000000-0000-4000-8000-0000000000d3'
QUOTE = 'Cold forceps biopsies were taken from the gastric antrum.'
# DECISION IDS (FIX-SPEC-2 section 5): a current decision carries its id once the contract lists it (lane G1)
DECISION_IDS = 'id' in sc.CONTRACT['types']['decision']['keys']
DECISION_ID = 'f6000000-0000-4000-8000-0000000000e1'
CONTRACT_COUNTS = sc.CONTRACT['session']['keys']['counts']['keys']
CONTRACT_ROUND = sc.CONTRACT['encounter']['keys']['round']['keys']

# Release 4 (CONTRACT J7; lane S0's repair of its review's finding 3): lane SV's payload keys are in these samples once
# the contract file lists them - so SV's change of that file and these samples never wait on each other's commit - with
# the values a practice and a round of neither feature serve: session.counts.states, the sample's documents in the
# sample's one state and 0 in every other; a round's icd10 and date_correction, false (coded with ICD-10 off, not
# started by a date correction)
J7_STATES = tuple(CONTRACT_COUNTS.get('states', {}).get('keys', ()))
J7_ROUND = tuple(key for key in ('icd10', 'date_correction') if key in CONTRACT_ROUND)


def j7_counts(documents, state) -> dict:
    """session.counts' J7 key, when the contract lists it: ``documents`` in ``state``, 0 in every other state."""
    return {'states': {name: documents if name == state else 0 for name in J7_STATES}} if J7_STATES else {}


def j7_round() -> dict:
    """A round's J7 keys the contract lists, each false."""
    return {key: False for key in J7_ROUND}


WORKSPACE_ID = 'fa000000-0000-4000-8000-000000000002'  # session_json's practice, which its list pages name (I1-2)


def session_json() -> dict:
    return {'user': {'id': 'fa000000-0000-4000-8000-000000000001', 'label': 'Review agent', 'initials': 'RA',
                     'actor_kind': 'agent'},
            'workspace': {'id': 'fa000000-0000-4000-8000-000000000002', 'name': 'Gastroenterology',
                          'specialty': 'Gastroenterology', 'time_zone': 'America/Los_Angeles'},
            'role': 'reviewer', 'can_review': True, 'can_manage_team': False,
            'acknowledgement': 'I read the whole source document. This synthetic review is not clinical approval.',
            'diagnosis_acknowledgement': ('I read the whole source document, and it supports this diagnosis. This '
                                          'synthetic review is not clinical approval.'),
            'counts': {'documents': 1, 'queue': 0, **j7_counts(1, 'reviewed')},
            'billing': None}  # release 4 (lane S0): null while billing is off


# Release 4 (the contract's J1 to J3): a prepaid practice using $8.00 of its $16.00 credit limit - one document charged
# with nothing paid yet - as GET /api/session's billing block, GET /api/billing and its activity CSV serve it, every
# ledger row of every kind J2 names with the sentence the server writes (the samples hold to customer-contract.json:
# BillingSampleTests). Credit appears only in R4-3's own wording, 'Using credit:' and 'credit limit' (S0-7).
FUNDS_REQUEST_ID = 'f6000000-0000-4000-8000-0000000000f1'


def billing_session_json() -> dict:
    return {'method': 'prepaid', 'price_cents': 800, 'balance_cents': -800, 'held_cents': 0, 'credit_limit_cents': 1600,
            'credit_used_cents': 800, 'available_cents': 800, 'documents_left': 1, 'state': 'low', 'paused': None,
            'can_upload': True, 'can_act': False, 'bill': None, 'unpaid_bill': None,
            'funds_request': {'id': FUNDS_REQUEST_ID, 'amount_cents': 4000, 'at': '2026-11-20T08:00:00Z',
                              'by': 'Practice owner', 'answered': False}}


def ledger_row(number, kind, text, detail=None, document=None, amount=0, balance=-800, on_bill=False) -> dict:
    return {'id': f'f6000000-0000-4000-8000-0000000001{number:02d}', 'at': f'2026-11-20T08:{number:02d}:00Z',
            'kind': kind, 'text': text, 'detail': detail, 'document': document, 'amount_cents': amount,
            'on_bill': on_bill, 'bill_period': '2026-11-01' if on_bill else None, 'balance_after_cents': balance}


def billing_json() -> dict:
    """GET /api/billing's answer, newest first: every ledger row adds up to the session block's balance (-$8.00 on a
    $16.00 limit, $8.00 paid in total: the first tier), one row of every kind J2 names."""
    third, fourth = 'f6000000-0000-4000-8000-0000000000a3', 'f6000000-0000-4000-8000-0000000000a4'
    return {'billing': billing_session_json(), 'next': None, 'bills': [], 'workspace': WORKSPACE_ID,
            'funds_requests': [billing_session_json()['funds_request']],
            'ledger': [
                ledger_row(11, 'credit_limit_changed', 'Credit limit changed by CPT Studio',
                           'Back to the limit your payments give', balance=-800),
                ledger_row(10, 'funds_requested', 'Funds requested', '$40.00, asked by Practice owner', balance=-800),
                ledger_row(9, 'document_charge', 'Document', None, {'id': fourth, 'title': 'Synthetic flexible sigmoidoscopy'},
                           -800, -800),
                ledger_row(8, 'document_charge', 'Document', None, {'id': third, 'title': 'Synthetic ERCP'}, -800, 0),
                ledger_row(7, 'document_charge', 'Document', None, {'id': ENCOUNTER_ID, 'title': 'Synthetic EGD with biopsy'},
                           -800, 800),
                ledger_row(6, 'not_charged', 'Not charged', 'The coding review could not finish.',
                           {'id': None, 'title': 'A destroyed document'}, 0, 1600),
                ledger_row(5, 'refund', 'Refund from CPT Studio', 'The practice uploaded it by mistake.',
                           {'id': SECOND_ID, 'title': 'Synthetic colonoscopy'}, 800, 1600),
                ledger_row(4, 'document_charge', 'Document', None, {'id': SECOND_ID, 'title': 'Synthetic colonoscopy'},
                           -800, 800),
                ledger_row(3, 'bonus', 'Bonus from CPT Studio', 'A welcome bonus for a new practice. Welcome aboard.',
                           None, 800, 1600),
                ledger_row(2, 'payment', 'Payment received', 'Bank transfer, TRF 20261118', None, 800, 800),
                ledger_row(1, 'method_changed', 'Prepaid balance started', None, None, 0, 0)]}


BILLING_CSV = ('When,What,Document,Amount,On the monthly bill,Balance after\r\n'
               '2026-11-20 08:08 UTC,Credit limit changed by CPT Studio,,0.00,No,-8.00\r\n'
               '2026-11-20 08:06 UTC,Document,Synthetic EGD with biopsy,-8.00,No,-8.00\r\n'
               '2026-11-20 08:02 UTC,Bonus from CPT Studio,,8.00,No,0.00\r\n')
BILLING_CSV_DISPOSITION = 'attachment; filename="cpt-studio-billing-2026-11-20.csv"'


def encounter_json() -> dict:
    """A synthetic encounter as the customer API serves it: one code approved, its quote cited from the document.
    Release 3 (R3-15; the lead's decisions-4 U-Q1, lane U): its keys with the values a document with neither feature
    serves - [] or null, false for a flag."""
    base = f'/api/encounters/{ENCOUNTER_ID}/original'
    return {
        'id': ENCOUNTER_ID, 'title': 'Synthetic EGD with biopsy', 'created_at': '2026-11-20T07:10:00Z',
        'updated_at': '2026-11-20T07:55:00Z', 'state': 'reviewed', 'state_label': 'Reviewed',
        'permissions': {'can_review': True},
        'document': {'name': 'synthetic-egd.pdf', 'media_type': 'application/pdf', 'size': 1673, 'kind': 'upload',
                     'original_url': base, 'view_url': f'{base}?view=1', 'view_media_type': 'application/pdf',
                     'converted': False, 'view_conversion': None,
                     'page_check': None},  # release 4.5: a round with no page check
        'context': {'service_date': '2026-11-02', 'insurance': 'medicare'},
        'progress': {'phase': 'done', 'busy': False, 'started_at': '2026-11-20T07:31:05Z',
                     'finished_at': '2026-11-20T07:38:40Z', 'server_time': '2026-11-20T08:10:00Z', 'message': '',
                     'can_stop': False, 'can_resume': False, 'can_retry': False, 'error': None},
        'round': {'number': 1, 'trigger': 'upload', 'finished_at': '2026-11-20T07:38:40Z', 'automatic': False,
                  'found_used': 0, **j7_round()},
        'codes': [{'line': 'L1', 'code': '43239', 'units': 1, 'modifiers': [], 'status': 'ready',
                   'status_label': 'Ready for approval',
                   'reason': 'Biopsies were taken during the upper endoscopy (page 1).',
                   'second_check': {'agrees': True, 'reason': 'The biopsy is documented on page 1.'},
                   'question': None, 'quotes': [{'text': QUOTE, 'page': 1}],
                   'decision': {**({'id': DECISION_ID} if DECISION_IDS else {}), 'action': 'approve', 'by': 'Review agent',
                                'at': '2026-11-20T07:52:10Z', 'note': ''},
                   'allowed_actions': ['revoke'], 'diagnoses': [], 'second_check_diagnoses': None, 'reference': None,
                   'page_note': None,  # release 4.5
                   'anesthesia': None, 'second_check_anesthesia': None, 'base_units': None}],  # the anesthesia S6
        'diagnoses': [], 'questions': [], 'answers': [], 'notes': [],
        'readiness': {'draft': True, 'approved': True, 'blockers': []},
        'reports': [{'id': DRAFT_ID, 'kind': 'draft', 'fmt': 'txt', 'filename': 'synthetic-egd-draft.txt',
                     'generated_at': '2026-11-20T07:53:00Z', 'download_url': f'/api/reports/{DRAFT_ID}/download',
                     'current': True},
                    {'id': APPROVED_ID, 'kind': 'approved', 'fmt': 'csv', 'filename': 'synthetic-egd-approved.csv',
                     'generated_at': '2026-11-20T07:54:00Z', 'download_url': f'/api/reports/{APPROVED_ID}/download',
                     'current': True},
                    {'id': PDF_ID, 'kind': 'approved', 'fmt': 'pdf', 'filename': 'synthetic-egd-approved.pdf',
                     'generated_at': '2026-11-20T07:54:30Z', 'download_url': f'/api/reports/{PDF_ID}/download',
                     'current': True},
                    {'id': XLSX_ID, 'kind': 'approved', 'fmt': 'xlsx',  # D437: the approved report's Excel file
                     'filename': 'CPT-Studio-approved-r1-20261119T235440.xlsx', 'generated_at': '2026-11-20T07:54:40Z',
                     'download_url': f'/api/reports/{XLSX_ID}/download', 'current': True}],
        'activity': [{'at': '2026-11-20T07:52:10Z', 'text': 'Review agent approved L1 43239.'}],
        'service_date_corrected': None, 'can_correct_date': False,
        'date_read': None}  # where a batch's document's date, or a single upload's that was read, came from; else null


def pdf_bytes(*pages, **info) -> bytes:
    """A small synthetic PDF drawn with ReportLab's canvas (invariant, so the same bytes every time; Helvetica): each of
    ``pages`` a list of the lines drawn on it; ``info`` its document information (title, author, subject, creator,
    producer, keywords: the canvas's setters)."""
    from reportlab.pdfgen import canvas
    buffer = io.BytesIO()
    drawing = canvas.Canvas(buffer, invariant=1)
    for key, value in info.items():
        getattr(drawing, f'set{key.capitalize()}')(value)
    for lines in pages:
        drawing.setFont('Helvetica', 11)
        for number, line in enumerate(lines):
            drawing.drawString(72, 720 - 16 * number, line)
        drawing.showPage()
    drawing.save()
    return buffer.getvalue()


# The approved PDF in miniature, as the physician report draws it: its running header, the code row, the evidence page
# with the quotation wrapped over two lines, the footer. Its metadata is the report's own.
PDF_PAGES = (
    ['QuillMD', 'CPT STUDIO', 'APPROVED CODES', 'Synthetic EGD with biopsy · F6000000 · Coding review 1',
     'Approved CPT codes', '01   43239   Approved by Review agent   UNITS 1   Approved', '19 Nov 2026, 11:52 PM PST',
     'Line L1 · Modifiers: none', 'Synthetic data · Not for billing or claims'],
    ['THE REASONS, IN THE RECORD', 'Every approved code has a source.', '01   43239  /  Approved by Review agent',
     '“Cold forceps biopsies were taken', 'from the gastric antrum.”', 'Page 1',
     'Reason: Biopsies were taken during the upper endoscopy (page 1).', 'Report format',
     'PDF · cpt-studio-customer-export@3', 'Synthetic data · Not for billing or claims'])
PDF_INFO = {'title': 'CPT Studio approved codes F6000000 r1', 'author': 'QuillMD CPT Studio',
            'subject': 'CPT coding summary', 'creator': 'QuillMD CPT Studio', 'producer': 'QuillMD CPT Studio',
            'keywords': ''}


REPORT_FONT = HERE.parent / 'studio' / 'report_fonts' / 'DejaVuSans.ttf'  # the report's own fallback font


def ttf_pdf_bytes(*pages) -> bytes:
    """As pdf_bytes, drawn in the report's bundled TrueType font (DejaVu Sans, embedded as a subset with its own
    ToUnicode map), so a character Helvetica's encoding cannot carry - an invisible format character - reaches the text
    layer as itself, as it would from the report's renderer."""
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen import canvas
    if 'ScanTestSans' not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont('ScanTestSans', str(REPORT_FONT)))
    buffer = io.BytesIO()
    drawing = canvas.Canvas(buffer, invariant=1)
    for lines in pages:
        drawing.setFont('ScanTestSans', 11)
        for number, line in enumerate(lines):
            drawing.drawString(72, 720 - 16 * number, line)
        drawing.showPage()
    drawing.save()
    return buffer.getvalue()


def report_pages(*bodies, identity='Synthetic EGD with biopsy · F6000000 · Coding review 1') -> list:
    """Pages as the physician report draws them (studio/physician_pdf.py): its running header and footer first on every
    page - the brand, the status line, the identity line, the footer note, the reference with "<page> of <pages>" -
    then the page's own lines ``bodies[n]``."""
    total = len(bodies)
    return [['QuillMD', 'CPT STUDIO', 'DRAFT · REVIEW REQUIRED', identity, 'Synthetic data · Not for billing or claims',
             f'CPT-F6000000 · r1   /   {number:02d} of {total:02d}', *body]
            for number, body in enumerate(bodies, start=1)]


@functools.lru_cache(maxsize=None)
def approved_pdf(leak: str = '') -> bytes:
    """The stand-in's approved PDF; ``leak`` 'text' adds a model name and its usage to its evidence page, 'metadata'
    names a vendor as its author."""
    pages = [list(page) for page in PDF_PAGES]
    if leak == 'text':
        pages[1].insert(6, 'Read by claude-fable-5-2 (12,000 tokens).')
    info = {**PDF_INFO, 'author': 'Anthropic'} if leak == 'metadata' else PDF_INFO
    return pdf_bytes(*pages, **info)


EXPORTS = {
    DRAFT_ID: ('SYNTHETIC DATA — NOT FOR BILLING OR CLAIMS\nCPT STUDIO — CODES — DRAFT, NOT APPROVED\n'
               'Encounter: Synthetic EGD with biopsy\n\n43239 x1 - Ready for approval\n'
               '  Biopsies were taken during the upper endoscopy (page 1).\n'
               f'  Quote (page 1): "{QUOTE}"\nLimitations\n  The coding review can be wrong.\n'
               'SYNTHETIC DATA — NOT FOR BILLING OR CLAIMS\n'),
    APPROVED_ID: ('"kind","code","units","modifiers","status","reason","quotes","decision","decided_by","decided_at"\r\n'
                  '"banner","SYNTHETIC DATA — NOT FOR BILLING OR CLAIMS","","","","","","","",""\r\n'
                  f'"code","43239","1","","ready","Biopsies were taken (page 1).","{QUOTE} (page 1)","approved",'
                  '"Review agent","2026-11-20T07:52:10Z"\r\n'),
}
CONTENT_TYPES = {'txt': 'text/plain; charset=utf-8', 'csv': 'text/csv; charset=utf-8'}  # as studio.exports serves them


# The approved Excel file in miniature (owner direction D437), as studio/physician_xlsx.py lays it out - the marker, the
# title row, an empty row, the headers, one code, the marker; then the facts - built here with the standard library: a
# stand-in, since this module runs without Django. tests/test_exports.py (ReadersMeetTheWriterTests) runs the same reader
# on the writer's own bytes, so the stand-in cannot drift from the writer unseen (C3-2).
XLSX_ID = 'f6000000-0000-4000-8000-0000000000d4'
XLSX_TYPE = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
XLSX_MAIN = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
XLSX_RELS = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
XLSX_MARKER = 'Synthetic data · Not for billing or claims'
XLSX_AMA = ('CPT® is a registered trademark of the American Medical Association. CPT © 2026 American Medical '
            'Association. All rights reserved.')  # studio/ama.py's line, the row above each closing marker (R4-7)
XLSX_CODES = [('A1', XLSX_MARKER), ('A2', 'Approved CPT® codes · F6000000 · Coding review 1 · Prepared 19 Nov 2026, '
                                            '11:54 PM PST by Review agent (automated agent)'),
              *zip([f'{letter}4' for letter in 'ABCDEFGHIJKLMN'],
                   ['No.', 'CPT® code', 'Modifiers', 'Units', 'Date of service', 'Approved by', 'Approved at',
                    'Review type', 'Line', 'Encounter', 'Evidence in the PDF', 'Diagnoses', 'Second check suggests',
                    'Notes']),
              ('A5', 1), ('B5', '43239'), ('C5', 'none'), ('D5', 1), ('E5', '2 Nov 2026'),
              ('F5', 'Review agent (automated agent)'), ('G5', '19 Nov 2026, 11:52 PM PST'),
              ('H5', 'Agent-executed synthetic review — not clinical approval'), ('I5', 'L1'), ('J5', 'F6000000'),
              ('K5', 'Evidence 01'), ('L5', 'A K22.70'), ('A7', XLSX_AMA), ('A8', XLSX_MARKER)]
XLSX_ABOUT = [('A1', XLSX_MARKER), ('A2', 'Report'), ('B2', 'Approved CPT® codes'), ('A3', 'Encounter'), ('B3', 'F6000000'),
              ('A4', 'Approved codes'), ('B4', 1), ('A5', 'Report format'), ('B5', 'Excel · cpt-studio-customer-export@4'),
              ('A6', XLSX_AMA), ('A7', XLSX_MARKER)]
# release 3 (R3-17): the third sheet, the approved diagnoses
XLSX_DIAGNOSES = [('A1', XLSX_MARKER), ('A2', 'Approved diagnoses (ICD-10-CM) · F6000000 · Coding review 1 · Prepared 19 '
                                               'Nov 2026, 11:54 PM PST by Review agent (automated agent)'),
                  *zip([f'{letter}4' for letter in 'ABCDEFGHIJK'],
                       ['No.', 'Letter', 'ICD-10-CM code', 'Official title', 'Line', 'ICD-10-CM release', 'Approved by',
                        'Approved at', 'Review type', 'Official list note', 'Encounter']),
                  ('A5', 1), ('B5', 'A'), ('C5', 'K22.70'), ('E5', 'D1'), ('G5', 'Review agent (automated agent)'),
                  ('H5', '19 Nov 2026, 11:52 PM PST'), ('K5', 'F6000000'),
                  ('A7', "The order of the diagnoses and each line's pointers are the coding review's suggestion. The "
                         "biller sets the claim's order and pointers."), ('A8', XLSX_AMA), ('A9', XLSX_MARKER)]
XLSX_CELLS = len(XLSX_CODES) + len(XLSX_ABOUT) + len(XLSX_DIAGNOSES)


def xlsx_cell(ref, value) -> str:
    if isinstance(value, int):
        return f'<c r="{ref}" s="3"><v>{value}</v></c>'
    return f'<c r="{ref}" s="2" t="inlineStr"><is><t xml:space="preserve">{xml_escape(value)}</t></is></c>'


def xlsx_sheet(cells, replace=None, children='') -> bytes:
    """A worksheet of ``cells`` [(reference, text or a whole number)], a cell's XML replaced where ``replace`` names its
    reference, and ``children`` (raw XML) added after its cells."""
    rows = {}
    for ref, value in cells:
        rows.setdefault(int(re.sub('[A-Z]', '', ref)), []).append((replace or {}).get(ref, xlsx_cell(ref, value)))
    data = ''.join(f'<row r="{number}">{"".join(items)}</row>' for number, items in sorted(rows.items()))
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            f'<worksheet xmlns="{XLSX_MAIN}" xmlns:r="{XLSX_RELS}"><dimension ref="A1:K7"/><sheetViews><sheetView '
            'workbookViewId="0"/></sheetViews><sheetFormatPr defaultRowHeight="15"/><cols><col min="1" max="1" width="6" '
            f'customWidth="1"/></cols><sheetData>{data}</sheetData><pageMargins left="0.7" right="0.7" top="0.75" '
            f'bottom="0.75" header="0.3" footer="0.3"/>{children}</worksheet>').encode('utf-8')


def xlsx_bytes(*, replace=None, children='', workbook='', parts=None, extra=(), drop=(), deflate=False) -> bytes:
    """The stand-in Excel file: its eight parts, stored (or deflated), the first sheet's cells replaced as xlsx_sheet
    says, raw XML ``workbook`` added to the workbook, parts replaced ({name: bytes}), ``extra`` (name, bytes) parts added
    and ``drop`` parts left out."""
    head = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    rel = f'{XLSX_RELS}/'
    built = {
        '[Content_Types].xml': (head + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                                '<Default Extension="xml" ContentType="application/xml"/></Types>').encode(),
        '_rels/.rels': (head + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                        f'<Relationship Id="rId1" Type="{rel}officeDocument" Target="xl/workbook.xml"/>'
                        '</Relationships>').encode(),
        'xl/workbook.xml': (head + f'<workbook xmlns="{XLSX_MAIN}" xmlns:r="{XLSX_RELS}"><bookViews><workbookView/>'
                            '</bookViews><sheets><sheet name="Approved codes" sheetId="1" r:id="rId1"/><sheet '
                            'name="About this file" sheetId="2" r:id="rId2"/><sheet name="Approved diagnoses" '
                            f'sheetId="3" r:id="rId4"/></sheets>{workbook}</workbook>').encode(),
        'xl/_rels/workbook.xml.rels': (head + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/'
                                       f'relationships"><Relationship Id="rId1" Type="{rel}worksheet" '
                                       'Target="worksheets/sheet1.xml"/></Relationships>').encode(),
        'xl/styles.xml': (head + f'<styleSheet xmlns="{XLSX_MAIN}"><fonts count="1"><font/></fonts><cellXfs count="1">'
                          '<xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellXfs></styleSheet>').encode(),
        'xl/worksheets/sheet1.xml': xlsx_sheet(XLSX_CODES, replace, children),
        'xl/worksheets/sheet2.xml': xlsx_sheet(XLSX_ABOUT),
        'xl/worksheets/sheet3.xml': xlsx_sheet(XLSX_DIAGNOSES),
    }
    built.update(parts or {})
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w') as archive:
        for name, data in [*[(name, data) for name, data in built.items() if name not in drop], *extra]:
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED if deflate else zipfile.ZIP_STORED
            archive.writestr(info, data)
    return buffer.getvalue()


class SharedReaderTests(unittest.TestCase):
    def test_the_denylist_vectors_hold_in_this_reader_as_in_the_walk_s(self):
        ctx = sc.scan_context()
        self.assertGreaterEqual(len(sc.DENYLIST['vectors']), 20)
        for vector in sc.DENYLIST['vectors']:
            with self.subTest(text=vector['text']):
                self.assertEqual(sorted({hit['id'] for hit in sc.scan_text(vector['text'], ctx, vector['surface'])}), vector['hits'])

    def test_the_readers_are_ascii_only_as_javascript_reads_them(self):
        # Python's re.I alone folds the long s and the Kelvin sign onto s and k; JavaScript 'gi' does not
        ctx = sc.scan_context()
        self.assertEqual(sc.scan_text('\u017fha256', ctx, 'dom'), [])  # 'ſ' is no 's'
        self.assertEqual(sorted({h['id'] for h in sc.scan_text('sha256', ctx, 'dom')}), ['sha256'])  # the control
        self.assertEqual(sc.scan_text('to\u212aens', ctx, 'dom'), [])  # the Kelvin sign is no 'k'
        self.assertTrue(sc.scan_text('tokens', ctx, 'dom'))  # the control

    def test_the_payloads_hold_to_the_contract_and_each_difference_is_named(self):
        self.assertEqual(sc.shape_problems(encounter_json(), sc.CONTRACT['encounter']), [])
        self.assertEqual(sc.shape_problems(session_json(), sc.CONTRACT['session']), [])
        enc = encounter_json()
        enc['codes'][0]['vendor'] = 'Anthropic'
        enc['codes'][0]['units'] = True
        del enc['readiness']['blockers']
        enc['state'] = 'needs_clarification'
        problems = sc.shape_problems(enc, sc.CONTRACT['encounter'])
        for want in ('$.codes[0].vendor: not in the customer contract', '$.codes[0].units: boolean where the contract has integer',
                     '$.readiness.blockers: missing (the contract lists it)', '$.state: "needs_clarification" is not one of'):
            self.assertTrue(any(problem.startswith(want) for problem in problems), (want, problems))
        session = session_json()
        session['provider_mode'] = 'live'
        session['user']['username'] = 'review-agent'
        self.assertEqual(sorted(sc.shape_problems(session, sc.CONTRACT['session'])),
                         ['$.provider_mode: not in the customer contract', '$.user.username: not in the customer contract'])

    def test_deny_values_are_identifier_shaped_and_read_by_the_denylists_paths(self):
        self.assertEqual(sc.harvest({'a': [{'b': ['x1']}, {'b': ['y2']}]}, 'a[].b[]'), ['x1', 'y2'])
        self.assertEqual(sc.harvest({'f': [['n', 'h1'], ['m', 'h2']]}, 'f[].1'), ['h1', 'h2'])
        paths = {'encounter': ['runs[].id', 'runs[].model'], 'trace': ['calls[].request_id']}
        view = {'runs': [{'id': 'c0ffee00-0002-4a5b-8c6d-7e8f9a0b1c2d', 'model': 'claude-fable-5-2'},
                         {'id': 'short', 'model': 'Corti'}]}
        with unittest.mock.patch.dict(sc.DENYLIST, {'deny_value_paths': paths}):
            values = sc.deny_values_from(view, {'calls': [{'request_id': 'req_fable0123456789'}]})
        self.assertEqual(values, ['c0ffee00-0002-4a5b-8c6d-7e8f9a0b1c2d', 'claude-fable-5-2', 'req_fable0123456789'])
        self.assertEqual(sc.deny_values_from(view), [])  # the build's own denylist names no path: nothing is harvested

    def test_files_are_scanned_cell_by_cell_and_line_by_line_with_the_document_s_own_quotations_set_aside(self):
        ctx = sc.scan_context(sc.quotations(encounter_json()))
        self.assertEqual(ctx.document_text, QUOTE)
        for report in encounter_json()['reports']:
            if report['fmt'] not in ('pdf', 'xlsx'):  # the PDF as its text (PdfReaderTests), Excel its cells
                self.assertEqual(sc.scan_file(EXPORTS[report['id']], ctx, report['filename'], report['fmt']), [],
                                 report['id'])
        csv_text = EXPORTS[APPROVED_ID]
        self.assertEqual(csv_text.count(',"approved",'), 1)
        leaked = csv_text.replace(',"approved",', ',"approved (claude-fable-5-2)",', 1)
        self.assertLessEqual({'model_id', 'provider_name'}, {h['id'] for h in sc.scan_file(leaked, ctx, 'x.csv', 'csv')})
        # a quotation of the document is set aside only while it is one: the same words outside quotes are scanned
        self.assertEqual(sc.scan_file(f'"{QUOTE}"', ctx, 'q.txt', 'txt'), [])
        # SEC-S4: a modifier is part of the code line, never a quotation - scanned whole even where a quote holds it
        named = encounter_json()
        named['codes'][0]['quotes'] = [{'text': 'Dr. Claude Example removed the polyp.', 'page': 1}]
        named['codes'][0]['modifiers'] = ['Claude']
        quoted = sc.scan_context(sc.quotations(named))
        self.assertEqual([(hit['id'], hit['where']) for hit in sc.scan_json(named, quoted)],
                         [('provider_name', '$.codes[0].modifiers[0]')])
        named['codes'][0]['modifiers'] = ['PT']
        self.assertEqual(sc.scan_json(named, quoted), [])  # the quote itself stays the document's
        self.assertTrue(sc.NEVER_QUOTED.search('$.codes[3].modifiers[12]'))
        self.assertIsNone(sc.NEVER_QUOTED.search('$.codes[0].quotes[0].text'))
        self.assertEqual(sc.csv_rows('a,"b ""c"", d"\r\n1,2\n'), [['a', 'b "c", d'], ['1', '2']])
        self.assertEqual(sc.scan_headers([('Content-Security-Policy', "script-src 'sha256-x'")], ctx, 'GET /'), [])
        self.assertEqual(sorted({h['id'] for h in sc.scan_headers([('X-Content-SHA256', 'ab' * 32)], ctx, 'GET /x')}), ['long_hex', 'sha256'])


class PdfReaderTests(unittest.TestCase):
    """A PDF export is read as the text pypdf extracts from each page, line by line under the TXT rules, and as its
    document information values - never as its bytes; a PDF that cannot be read is a scan problem, never a pass."""

    def test_a_clean_pdf_is_read_page_by_page_with_its_metadata_and_passes(self):
        data = approved_pdf()
        self.assertTrue(sc.is_pdf(data))
        reading = sc.read_pdf(data)
        self.assertEqual(len(reading.pages), 2)
        self.assertIn('Approved by Review agent', reading.pages[0])
        self.assertIn('“Cold forceps biopsies were taken\nfrom the gastric antrum.”', reading.pages[1])
        self.assertLessEqual({'Title', 'Author', 'Subject', 'Creator', 'Producer', 'Keywords'}, set(reading.metadata))
        self.assertEqual(reading.metadata['Title'], PDF_INFO['title'])
        ctx = sc.scan_context(sc.quotations(encounter_json()))
        self.assertEqual(sc.scan_pdf(reading, ctx, 'approved.pdf'), [])

    def test_a_quotation_is_set_aside_only_while_it_is_the_documents_own_words(self):
        document = ('Dr. Claude Example removed the polyp with a cold snare.\n'
                    'The specimen was sent by Dr. Claude Example.')
        # two quotations wrapped over two lines (the name on the first line of one, the last line of the other), the
        # reason that names the same doctor, and a quotation on one line
        reading = sc.read_pdf(pdf_bytes(['“Dr. Claude Example removed', 'the polyp with a cold snare.”',
                                         '“The specimen was sent', 'by Dr. Claude Example.”', 'Page 2',
                                         'Reason: the note names Dr. Claude Example.',
                                         'Also quoted: “Dr. Claude Example removed” (page 2)']))
        hits = sc.scan_pdf(reading, sc.scan_context(document), 'q.pdf')
        self.assertEqual([(hit['id'], hit['where']) for hit in hits], [('provider_name', 'q.pdf page 1 line 6')])
        # with no document text nothing is a quotation: the quoted name is scanned too
        bare = sc.scan_pdf(reading, sc.scan_context(), 'q.pdf')
        self.assertEqual([(hit['id'], hit['where']) for hit in bare],
                         [('provider_name', f'q.pdf page 1 line {line}') for line in (1, 4, 6, 7)])
        # white space is compared squeezed: the PDF prints a stored line break or run of spaces as one space
        spaced = sc.scan_context('Dr. Claude\nExample   removed  the polyp')
        self.assertEqual(sc.scan_pdf(sc.read_pdf(pdf_bytes(['“Dr. Claude Example removed the polyp”'])), spaced, 'q.pdf'), [])

    def test_a_denylisted_word_in_the_text_or_the_metadata_is_found(self):
        ctx = sc.scan_context(sc.quotations(encounter_json()))
        text = sc.scan_pdf(sc.read_pdf(approved_pdf('text')), ctx, 'approved.pdf')
        self.assertEqual(sorted({(hit['id'], hit['where']) for hit in text}),
                         [(rule, 'approved.pdf page 2 line 7') for rule in ('interpreter_model', 'model_id',
                                                                             'provider_name', 'token')])
        metadata = sc.scan_pdf(sc.read_pdf(approved_pdf('metadata')), ctx, 'approved.pdf')
        self.assertEqual([(hit['id'], hit['where']) for hit in metadata], [('provider_name', 'approved.pdf metadata Author')])
        # metadata is never a quotation of the document, even when the document holds the same word
        named = sc.scan_pdf(sc.read_pdf(pdf_bytes(['Approved CPT codes'], author='Claude')), sc.scan_context('Dr. Claude'),
                            'n.pdf')
        self.assertEqual([(hit['id'], hit['where']) for hit in named], [('provider_name', 'n.pdf metadata Author')])

    def test_a_word_where_two_text_objects_meet_is_read_as_a_word(self):
        # a heading with a line set close under it: pypdf's plain text reads both as one line since 7.2.0, with nothing
        # between them ("Approved codestokens read: 4,120")
        from reportlab.pdfgen import canvas
        buffer = io.BytesIO()
        drawing = canvas.Canvas(buffer, invariant=1)
        for size, height, text in ((26, 700, 'Approved codes'), (11, 682, 'tokens read: 4,120')):
            drawing.setFont('Helvetica', size)
            drawing.drawString(72, height, text)
        drawing.showPage()
        drawing.save()
        reading = sc.read_pdf(buffer.getvalue())
        self.assertEqual(reading.pages, ['Approved codes\ntokens read: 4,120'])
        self.assertEqual([(hit['id'], hit['where']) for hit in sc.scan_pdf(reading, sc.scan_context(), 'x.pdf')],
                         [('token', 'x.pdf page 1 line 2')])

    def test_a_phrase_the_layout_broke_over_two_lines_is_found_once(self):
        reading = sc.read_pdf(pdf_bytes(['Reason: its own tool', 'calls retrieved 4 passages.', 'Read by Claude',
                                         'Fable checked it.']))
        self.assertEqual([(hit['id'], hit['where']) for hit in sc.scan_pdf(reading, sc.scan_context(), 'x.pdf')],
                         [('tool_call', 'x.pdf page 1 lines 1-2'), ('provider_name', 'x.pdf page 1 line 3'),
                          ('provider_name', 'x.pdf page 1 line 4')])
        one_line = sc.read_pdf(pdf_bytes(['Reason: its own tool calls retrieved 4 passages.']))
        self.assertEqual([(hit['id'], hit['where']) for hit in sc.scan_pdf(one_line, sc.scan_context(), 'x.pdf')],
                         [('tool_call', 'x.pdf page 1 line 1')])
        # L6-3: a quotation set aside does not cut the product's wording apart - the lines on either side of it are
        # neighbours, as on one line the words around a quotation are
        apart = sc.read_pdf(pdf_bytes(['Reason: its own tool', '“the polyp was', 'removed”', 'calls retrieved 4 passages.']))
        self.assertEqual([(hit['id'], hit['where']) for hit in
                          sc.scan_pdf(apart, sc.scan_context('the polyp was removed'), 'x.pdf')],
                         [('tool_call', 'x.pdf page 1 lines 1-4')])
        inline = sc.read_pdf(pdf_bytes(['Reason: its own tool “the polyp was removed” calls retrieved 4 passages.']))
        self.assertEqual([(hit['id'], hit['where']) for hit in
                          sc.scan_pdf(inline, sc.scan_context('the polyp was removed'), 'x.pdf')],
                         [('tool_call', 'x.pdf page 1 line 1')])

    def test_only_the_text_inside_a_printed_quotation_is_set_aside(self):
        """L3-2: a code line's modifier "Claude", wrapped onto a line of its own, is the product's wording even though a
        quotation of the document holds the same word - it is scanned; the quotation itself, wrapped over two lines,
        is not."""
        document = 'Dr. Claude Example removed the polyp with a cold snare'
        lines = ['01   45385   Ready for approval   UNITS 1   Decision needed',
                 'Line L1 · Modifiers: 59, XS, XU, PT, KX, GA, RT,', 'Claude', 'Evidence 01',
                 'THE REASONS, IN THE RECORD', '01   45385  /  Ready for approval',
                 '“Dr. Claude Example removed the polyp with a', 'cold snare”', 'Page 2',
                 'Reason: A polyp was removed by cold snare.']
        reading = sc.read_pdf(pdf_bytes(lines))
        self.assertEqual([(hit['id'], hit['where']) for hit in sc.scan_pdf(reading, sc.scan_context(document), 'x.pdf')],
                         [('provider_name', 'x.pdf page 1 line 3')])
        # the control: the modifier dropped, nothing is found - the quotation's "Dr. Claude Example" stays set aside
        clean = sc.read_pdf(pdf_bytes([line for line in lines if line != 'Claude']))
        self.assertEqual(sc.scan_pdf(clean, sc.scan_context(document), 'x.pdf'), [])
        # the same-page case of L6-3: a reason's last word wrapped onto a line whose words a quotation also holds
        # ("calls." beside the quotation "The nurse calls.") is the reason's, read joined to the line before it
        nurse = sc.read_pdf(pdf_bytes(['“The nurse calls.”', 'Page 2', 'Reason: synthetic synthetic synthetic tool',
                                       'calls.']))
        self.assertEqual([(hit['id'], hit['where']) for hit in
                          sc.scan_pdf(nurse, sc.scan_context('The nurse calls.'), 'x.pdf')],
                         [('tool_call', 'x.pdf page 1 lines 3-4')])
        # an opening mark that starts no quotation of the document is the product's: the words after it are scanned,
        # and a later quotation is still set aside
        stray = sc.read_pdf(pdf_bytes(['Reason: the note says “read by Claude', '“Dr. Claude Example removed the polyp',
                                       'with a cold snare”', 'Page 2']))
        self.assertEqual([(hit['id'], hit['where']) for hit in sc.scan_pdf(stray, sc.scan_context(document), 'x.pdf')],
                         [('provider_name', 'x.pdf page 1 line 1')])
        # a quotation whose own words hold a closing mark is followed to its end, not cut at that mark
        quoted = sc.read_pdf(pdf_bytes(['“He said “fine” and Dr. Claude', 'Example removed the polyp”', 'Page 2']))
        self.assertEqual(sc.scan_pdf(quoted, sc.scan_context('He said “fine” and Dr. Claude Example removed the polyp'),
                                     'x.pdf'), [])

    def test_a_phrase_cut_by_a_page_break_is_read_as_one_over_the_running_header_and_footer(self):
        """L6-3: the running header and footer every page repeats are read as lines of their own; the body is one
        stream over the pages, so the last line of product wording on a page is joined to the first of the next, and a
        quotation continued over a page break is set aside whole."""
        filler = ' '.join(f'w{n:03d}' for n in range(498, 518))
        pages = report_pages(['THE ENCOUNTER, AT A GLANCE', 'CPT coding summary'],
                             ['THE REASONS, IN THE RECORD', 'Reason: The coding review notes', f'{filler} tool'],
                             ['calls w521 w522 w523.', 'DOCUMENTATION NOTES'])
        reading = sc.read_pdf(pdf_bytes(*pages))
        self.assertEqual(reading.pages[1].split('\n')[:6], pages[1][:6])  # the running lines lead the page
        self.assertEqual([(hit['id'], hit['where']) for hit in sc.scan_pdf(reading, sc.scan_context(), 'x.pdf')],
                         [('tool_call', 'x.pdf page 2 line 9 to page 3 line 7')])
        self.assertEqual(sc._running_count([page.split('\n') for page in reading.pages]), 6)
        # the control: the same words on one page, as a reader would read them
        joined = sc.read_pdf(pdf_bytes(['Reason: The coding review notes', f'{filler} tool calls w521 w522 w523.']))
        self.assertEqual([hit['id'] for hit in sc.scan_pdf(joined, sc.scan_context(), 'x.pdf')], ['tool_call'])
        # a quotation the page break cuts is set aside whole, and the reason after it is still read
        document = 'Dr. Claude Example removed the polyp with a cold snare'
        cut = report_pages(['THE REASONS, IN THE RECORD', '01   45385  /  Ready for approval',
                            '“Dr. Claude Example removed the polyp'], ['with a cold snare”', 'Page 2',
                                                                         'Reason: read by Claude.'])
        reading = sc.read_pdf(pdf_bytes(*cut))
        self.assertEqual([(hit['id'], hit['where']) for hit in sc.scan_pdf(reading, sc.scan_context(document), 'x.pdf')],
                         [('provider_name', 'x.pdf page 2 line 9')])
        # the running lines are still scanned, on every page: an identity line naming a vendor is found on each
        named = sc.read_pdf(pdf_bytes(*report_pages(['Approved CPT codes'], ['Every approved code has a source.'],
                                                    identity='Claude review · F6000000 · Coding review 1')))
        self.assertEqual([(hit['id'], hit['where']) for hit in sc.scan_pdf(named, sc.scan_context(), 'x.pdf')],
                         [('provider_name', 'x.pdf page 1 line 4'), ('provider_name', 'x.pdf page 2 line 4')])
        # a page whose own number differs is still the same running footer; a line that differs ends the running lines
        self.assertEqual(sc._running_count([['A', 'r1 / 01 of 02', 'x'], ['A', 'r1 / 02 of 02', 'y']]), 2)
        self.assertEqual(sc._running_count([['A ', 'r1   /   01 of 02', 'x'], ['A', 'r1 / 02  of 02 ', 'y']]), 2)
        self.assertEqual(sc._running_count([['A', 'r1 / 02 of 02', 'x'], ['A', 'r1 / 02 of 02', 'y']]), 1)
        self.assertEqual(sc._running_count([['A', 'B']]), 0)  # one page: nothing repeats

    def test_an_invisible_character_inside_a_name_is_read_as_the_reader_sees_it(self):
        """L3-1: a format character the report draws with no ink, inside a vendor name, does not hide it - the PDF's
        text is read with every default-ignorable or format character deleted and every control character as a space."""
        reading = sc.read_pdf(ttf_pdf_bytes(['Reason: Cl\u200eaude read the snare.']))
        self.assertIn('Cl\u200eaude', reading.pages[0])  # the mark is in the text layer, as the renderer drew it
        self.assertEqual([(hit['id'], hit['where']) for hit in sc.scan_pdf(reading, sc.scan_context(), 'x.pdf')],
                         [('provider_name', 'x.pdf page 1 line 1')])
        # each mark the report's font draws as nothing, through a real PDF
        drawn = ('\u200f', '\u202a', '\u202b', '\u202c', '\u202d', '\u202e', '\u034f', '\u2061', '\u2062', '\u2063',
                 '\u2064', '\ufe00', '\ufe0f', '\u200b', '\u200c', '\u200d', '\u2060', '\ufeff', '\u00ad')
        for mark in drawn:
            with self.subTest(mark=f'U+{ord(mark):04X}'):
                reading = sc.read_pdf(ttf_pdf_bytes([f'Reason: Gem{mark}ini read the snare.']))
                self.assertEqual([hit['id'] for hit in sc.scan_pdf(reading, sc.scan_context(), 'x.pdf')],
                                 ['provider_name'])
        # and every one the finding names, as pypdf would read it from a font that has it (the isolates and the Arabic
        # letter mark included)
        for mark in drawn + ('\u200e', '\u2066', '\u2067', '\u2068', '\u2069', '\u061c', '\U000e0041'):
            with self.subTest(text_mark=f'U+{ord(mark):04X}'):
                self.assertEqual([hit['id'] for hit in sc.scan_pdf(sc.PdfReading([f'Op{mark}enAI saw it.'], {}),
                                                                   sc.scan_context(), 'x.pdf')], ['provider_name'])
        # a C0 or C1 control character is read as a space: it separates words, it never joins them
        self.assertEqual(sc.visible('Cl\x01aude\x85read\x9fit\tnow'), 'Cl aude read it now')
        controls = sc.PdfReading(['Reason: its own tool\x01calls returned.'], {})
        self.assertEqual([hit['id'] for hit in sc.scan_pdf(controls, sc.scan_context(), 'x.pdf')], ['tool_call'])
        # the document information is read the same way
        meta = sc.PdfReading(['Approved CPT codes'], {'Author': 'Cl\u200baude'})
        self.assertEqual([(hit['id'], hit['where']) for hit in sc.scan_pdf(meta, sc.scan_context(), 'x.pdf')],
                         [('provider_name', 'x.pdf metadata Author')])
        # a quotation of the document is still recognised when the document holds an invisible character the
        # report does not print
        self.assertEqual(sc.scan_pdf(sc.PdfReading(['“Dr. Claude Example”'], {}),
                                     sc.scan_context('Dr. Cl\u200baude Example'), 'x.pdf'), [])
        # a page whose only text is invisible gives no text a reader can see: not read, never a pass
        with self.assertRaisesRegex(sc.Unreadable, 'no text could be read from page 1'):
            sc.read_pdf(ttf_pdf_bytes(['\u200b\u200d\u2060']))

    def test_the_trailer_id_is_never_read_so_its_hex_never_trips_long_hex(self):
        data = approved_pdf()
        self.assertRegex(data, rb'/ID\s*\[\s*<[0-9a-fA-F]{32}>')  # the PDF's identifier: 32 hex characters
        # read as bytes, as a TXT is, a clean PDF would fail on it
        self.assertIn('long_hex', {hit['id'] for hit in sc.scan_file(data.decode('utf-8', 'replace'), sc.scan_context(),
                                                                     'raw', 'txt')})
        self.assertEqual(sc.scan_pdf(sc.read_pdf(data), sc.scan_context(), 'approved.pdf'), [])
        # the rule still holds on what the PDF shows: a hash drawn on its page is found
        drawn = sc.scan_pdf(sc.read_pdf(pdf_bytes([f'Digest {"ab" * 32}'])), sc.scan_context(), 'h.pdf')
        self.assertEqual([(hit['id'], hit['where']) for hit in drawn], [('long_hex', 'h.pdf page 1 line 1')])

    def test_a_body_that_claims_to_be_a_pdf_and_cannot_be_read_fails_closed(self):
        clean = approved_pdf()
        pointer = re.search(rb'startxref\s+(\d+)', clean)
        # one pypdf would have to repair (its cross-reference pointer moved) is not read either: strict mode
        repaired = clean[:pointer.start(1)] + str(int(pointer.group(1)) + 5).encode() + clean[pointer.end(1):]
        for body in (b'%PDF-1.7\nnot a PDF at all\n', clean[:len(clean) // 2], b'', EXPORTS[DRAFT_ID].encode('utf-8'),
                     repaired):
            with self.subTest(body=body[:24]):
                with self.assertRaisesRegex(sc.Unreadable, r'^pypdf could not read it as a PDF \(\w+\)$'):
                    sc.read_pdf(body)
        with unittest.mock.patch.dict(sys.modules, {'pypdf': None}):
            with self.assertRaisesRegex(sc.Unreadable, 'pypdf is not installed'):
                sc.read_pdf(clean)
        self.assertEqual(len(sc.read_pdf(clean).pages), 2)  # the control
        self.assertTrue(sc.is_pdf(b'%PDF-1.4 opens as one', 'text/plain'))
        self.assertTrue(sc.is_pdf(b'served as one', 'Application/PDF; charset=binary'))
        self.assertFalse(sc.is_pdf(b'plain words', 'text/plain; charset=utf-8'))
        self.assertFalse(sc.is_pdf(b' %PDF-1.4 not at the start'))

    def test_a_pdf_holding_what_the_scan_does_not_read_fails_closed(self):
        from reportlab.pdfgen import canvas

        def drawn(add):
            buffer = io.BytesIO()
            drawing = canvas.Canvas(buffer, invariant=1)
            drawing.setFont('Helvetica', 11)
            drawing.drawString(72, 720, 'Approved CPT codes')
            add(drawing)
            drawing.showPage()
            drawing.save()
            return buffer.getvalue()

        def link(drawing):
            drawing.linkURL('https://example.invalid/', (72, 700, 200, 730))

        def bookmark(drawing):
            drawing.bookmarkPage('codes')
            drawing.addOutlineEntry('Codes', 'codes')

        def form(drawing):
            drawing.beginForm('mark')
            drawing.drawString(0, 0, 'Approved')
            drawing.endForm()
            drawing.doForm('mark')

        def page_labels(drawing):  # L3-7: a viewer shows "Claude Fable 1" in its page box; no page holds the words
            drawing.addPageLabel(0, prefix='Claude Fable ')

        for add, what in ((link, 'annotations on page 1'), (bookmark, 'bookmarks'),
                          (form, 'an image or form object on page 1'), (page_labels, 'page labels')):
            with self.subTest(what=what):
                with self.assertRaisesRegex(sc.Unreadable, re.escape(what)):
                    sc.read_pdf(drawn(add))
        self.assertEqual(sc.read_pdf(drawn(lambda drawing: None)).pages[0].strip(), 'Approved CPT codes')  # the control
        with self.assertRaisesRegex(sc.Unreadable, 'no text could be read from page 2'):
            sc.read_pdf(pdf_bytes(['Approved CPT codes'], []))


class XlsxReaderTests(unittest.TestCase):
    """An Excel export (owner direction D437) is read as the text of its cells and its sheet names, from its eight known
    parts only - never as its zip's bytes; a file the scan cannot read whole, or one holding what it does not read, is
    a scan problem, never a pass (D-X-21)."""
    LEAK = 'Read by claude-fable-5-2'

    def hits_at(self, data, where='approved.xlsx Approved codes F5'):
        hits = sc.scan_xlsx(sc.read_xlsx(data), sc.scan_context(sc.quotations(encounter_json())), 'approved.xlsx')
        return {(hit['id'], hit['where']) for hit in hits if hit['where'] == where}

    def test_the_positive_control_the_same_denied_word_in_a_txt_export_fails_today(self):
        self.assertIn('model_id', {hit['id'] for hit in sc.scan_file(self.LEAK, sc.scan_context(), 'approved.txt',
                                                                     'txt')})

    def test_the_denylist_and_the_scan_name_the_sheet_names_and_parts_read_xlsx_reads(self):
        # the independent refutation of the Excel download, REB-L1: the denylist's file surface still named the first
        # writer's two sheet names and seven parts after this reader had moved to three and eight; both texts now name
        # what read_xlsx reads (XLSX_SHEETS, XLSX_PARTS), and a reader that moves again fails here until they follow
        counted = {2: 'two', 3: 'three', 7: 'seven', 8: 'eight', 9: 'nine'}
        sheets, parts = counted[len(sc.XLSX_SHEETS)], counted[len(sc.XLSX_PARTS)]
        for name, text in (('customer-denylist.json surfaces.file', sc.DENYLIST['surfaces']['file']),
                           ('scan_customer.py', ' '.join(sc.__doc__.split()))):
            with self.subTest(text=name):
                self.assertIn(f'as its {sheets} sheet names', text)
                self.assertIn(f'from its {parts} known parts only', text)

    def test_a_clean_excel_file_is_read_cell_by_cell_and_passes(self):
        data = xlsx_bytes()
        self.assertTrue(sc.is_xlsx(data))
        self.assertTrue(sc.is_xlsx(b'', XLSX_TYPE) and sc.is_xlsx(b'', '', 'xlsx'))
        self.assertFalse(sc.is_xlsx(EXPORTS[DRAFT_ID].encode(), CONTENT_TYPES['txt'], 'txt'))
        reading = sc.read_xlsx(data)
        self.assertEqual(reading.sheets, ['Approved codes', 'About this file', 'Approved diagnoses'])
        self.assertIn(('Approved codes', 'B5', '43239'), reading.cells)
        self.assertIn(('Approved codes', 'A5', '1'), reading.cells)
        self.assertIn(('About this file', 'B5', 'Excel · cpt-studio-customer-export@4'), reading.cells)
        self.assertIn(('Approved diagnoses', 'C5', 'K22.70'), reading.cells)  # release 3's sheet is read and scanned
        self.assertEqual(len(reading.cells), XLSX_CELLS)
        self.assertEqual(sc.scan_xlsx(reading, sc.scan_context(sc.quotations(encounter_json())), 'approved.xlsx'), [])

    def test_a_denied_word_is_found_in_its_cell_however_the_file_writes_it_stored_or_deflated(self):
        cells = {'plain': f'<t>{self.LEAK}</t>', 'character reference': '<t>Read by cl&#97;ude-fable-5-2</t>',
                 'escaped markup': '<t>&lt;b&gt;claude-fable-5-2&lt;/b&gt;</t>',
                 'an _xHHHH_ escape': '<t>Read by _x0063_laude-fable-5-2</t>',
                 'rich text runs': '<r><t>Read by claude-</t></r><r><t>fable-5-2</t></r>',
                 'an invisible character inside': '<t>Read by clau​de-fable-5-2</t>'}
        for label, inner in cells.items():
            for deflate in (False, True):
                with self.subTest(written=label, deflated=deflate):
                    data = xlsx_bytes(replace={'F5': f'<c r="F5" s="2" t="inlineStr"><is>{inner}</is></c>'},
                                      deflate=deflate)
                    self.assertIn(('model_id', 'approved.xlsx Approved codes F5'), self.hits_at(data))
                    if deflate:  # the bytes do not show the word: only reading the cells finds it
                        self.assertNotIn(b'claude', data)
                        self.assertEqual(sc.scan_file(data.decode('utf-8', 'replace'), sc.scan_context(), 'x', 'txt'),
                                         [])
        renamed = xlsx_bytes(parts={'xl/workbook.xml': (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            f'<workbook xmlns="{XLSX_MAIN}" xmlns:r="{XLSX_RELS}"><sheets><sheet name="claude-fable-5-2" sheetId="1" '
            'r:id="rId1"/><sheet name="About this file" sheetId="2" r:id="rId2"/><sheet name="Approved diagnoses" '
            'sheetId="3" r:id="rId4"/></sheets></workbook>').encode()})
        self.assertIn(('model_id', 'approved.xlsx sheet 1 name'), self.hits_at(renamed, 'approved.xlsx sheet 1 name'))

    def test_a_file_the_scan_cannot_read_whole_or_holding_what_it_does_not_read_fails_closed(self):
        good = xlsx_bytes()
        cell = '<c r="B5" s="2" t="{}"><v>0</v></c>'
        cases = {
            'a formula': xlsx_bytes(replace={'A5': '<c r="A5" s="3"><f>1+1</f><v>1</v></c>'}),
            'a shared strings part': xlsx_bytes(extra=[('xl/sharedStrings.xml', b'<sst/>')]),
            'a document properties part': xlsx_bytes(extra=[('docProps/core.xml', b'<coreProperties/>')]),
            'a comments part': xlsx_bytes(extra=[('xl/comments1.xml', b'<comments/>')]),
            'a drawing': xlsx_bytes(extra=[('xl/drawings/drawing1.xml', b'<wsDr/>')]),
            'an external link': xlsx_bytes(extra=[('xl/externalLinks/externalLink1.xml', b'<externalLink/>')]),
            'a macro project': xlsx_bytes(extra=[('xl/vbaProject.bin', b'\x00' * 8)]),
            'a part missing': xlsx_bytes(drop=['xl/styles.xml']),
            'a hyperlink': xlsx_bytes(children='<hyperlinks><hyperlink ref="A1" r:id="rId9"/></hyperlinks>'),
            'a header and footer': xlsx_bytes(children='<headerFooter><oddHeader>x</oddHeader></headerFooter>'),
            'defined names': xlsx_bytes(workbook='<definedNames><definedName name="x">1</definedName></definedNames>'),
            'a DOCTYPE': xlsx_bytes(parts={'xl/worksheets/sheet2.xml': b'<?xml version="1.0"?>\n<!DOCTYPE w>'
                                                                         b'<worksheet/>'}),
            'an ENTITY': xlsx_bytes(parts={'xl/worksheets/sheet2.xml': b'<?xml version="1.0"?>\n<!DOCTYPE w [<!ENTITY '
                                                                         b'e "claude">]><worksheet/>'}),
            'a part that is not UTF-8': xlsx_bytes(parts={'xl/worksheets/sheet2.xml': '<worksheet>é</worksheet>'
                                                          .encode('latin-1')}),
            'a truncated zip': good[:len(good) // 2],
            'not a zip': b'claude-fable-5-2, listed as an Excel file',
            'a shared string cell': xlsx_bytes(replace={'B5': cell.format('s')}),
            'a formula string cell': xlsx_bytes(replace={'B5': cell.format('str')}),
            'a boolean cell': xlsx_bytes(replace={'B5': cell.format('b')}),
            'an error cell': xlsx_bytes(replace={'B5': cell.format('e')}),
            'a number cell that is no number': xlsx_bytes(replace={'B5': '<c r="B5" s="3"><v>claude</v></c>'}),
        }
        for label, data in cases.items():
            with self.subTest(case=label):
                with self.assertRaises(sc.Unreadable) as caught:
                    sc.read_xlsx(data)
                self.assertNotIn('claude', str(caught.exception))  # never the file's words
        self.assertEqual(len(sc.read_xlsx(good).cells), XLSX_CELLS)  # the control


class SwitchBackRunbookTests(unittest.TestCase):
    """Refutation round 1, rollback-1 (X1-10): once the release after release 4, which ships the Excel download (owner
    D437, D544; it never shipped with release 3), has stored an approved Excel file, release 4's own scan and every earlier
    one fail customer.contract.<id> on each document holding one, by design (EXCEL-SPEC 3.7). INSTALL.md says so where it tells the operator to run that pair's own tools
    after a switch-back, and how that failure is judged; the reason it quotes is the one this scan's own shape check
    gives under release 1's report formats."""

    def test_install_md_names_the_expected_red_and_its_one_difference_as_the_scan_words_it(self):
        guide = ' '.join((HERE / 'INSTALL.md').read_text(encoding='utf-8').split())
        self.assertIn('and pass against it on a database that holds no Excel export', guide)
        self.assertNotIn('and pass against it (measured in round 2', guide)
        for said in ('**Excel files and an earlier pair\'s own scan** (EXCEL-SPEC 3.7;', 'a switch-back to release 4 or an earlier release',
                     'Once the release after release 4, which ships the Excel download (owner D437, D544), has stored an '
                     'approved Excel file',
                     'fails `customer.contract.<id>` hard for each document holding one',
                     '`$.reports[<n>].fmt: "xlsx" is not one of txt|csv|pdf`', '`report.<id>.approved.xlsx` and `scan.file`',
                     'accepts each such failure only when its reason reads `1 difference(s)` and names that one difference',
                     'a second difference in the same check, a failure on a document not listed, or any other failed check '
                     'is a finding'):
            self.assertIn(said, guide)
        # the reason as the scan words it, under release 4's (and every earlier release's) report formats
        earlier = json.loads(json.dumps(sc.CONTRACT['types']))
        earlier['report']['keys']['fmt'] = {'enum': ['txt', 'csv', 'pdf']}
        report = {'id': PDF_ID, 'kind': 'approved', 'fmt': 'pdf', 'filename': 'CPT-Studio-approved-r1-20261126T184000.pdf',
                  'generated_at': '2026-11-26T18:40:00Z', 'download_url': f'/api/reports/{PDF_ID}/download', 'current': True}
        excel = {**report, 'id': APPROVED_ID, 'fmt': 'xlsx', 'filename': 'CPT-Studio-approved-r1-20261126T184001.xlsx',
                 'download_url': f'/api/reports/{APPROVED_ID}/download'}
        found = sc.shape_problems({'reports': [report, excel]}, {'keys': {'reports': {'items': {'ref': 'report'}}}},
                                  types=earlier)
        self.assertEqual(found, ['$.reports[1].fmt: "xlsx" is not one of txt|csv|pdf'])
        self.assertEqual(sc.shape_problems({'reports': [report, excel]}, {'keys': {'reports': {'items': {'ref': 'report'}}}}),
                         [])  # the control: this release's contract lists xlsx


# --- a loopback stand-in for the customer surface ------------------------------------------------------------------

class StubSite:
    """The customer surface on 127.0.0.1, from the synthetic payloads; ``leak`` switches on each broken shape."""

    def __init__(self, **leak):
        self.leak = leak
        self.sessions, self.log = set(), []
        self.encounter = encounter_json()
        self.id = self.encounter['id']
        self.reports = dict(EXPORTS)
        stub = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                stub.handle(self, b'')

            def do_POST(self):
                stub.handle(self, self.rfile.read(int(self.headers.get('Content-Length') or 0)))

        class Server(ThreadingHTTPServer):
            daemon_threads = True

        self.server = Server(('127.0.0.1', 0), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.base = f'http://127.0.0.1:{self.server.server_address[1]}'

    def close(self):
        self.server.shutdown()
        self.server.server_close()

    def send(self, request, status, body, content_type='application/json', headers=()):
        data = body if isinstance(body, bytes) else (json.dumps(body) if not isinstance(body, str) else body).encode('utf-8')
        request.send_response(status)
        request.send_header('Content-Type', content_type)
        request.send_header('Content-Length', str(len(data)))
        for name, value in headers:
            request.send_header(name, value)
        request.end_headers()
        request.wfile.write(data)

    def handle(self, request, body):
        cookies = {name: morsel.value for name, morsel in SimpleCookie(request.headers.get('Cookie', '')).items()}
        self.log.append((request.command, request.path))
        signed = cookies.get('cptstudio_session') in self.sessions
        route = (request.command, request.path)
        if route == ('GET', '/login/'):
            token = secrets.token_hex(16)
            page = ('<html><body><form class="login-form" method="post" action="">'
                    f'<input type="hidden" name="csrfmiddlewaretoken" value="{token}"><input name="username">'
                    '<input name="password" type="password"><button type="submit">Sign in</button></form></body></html>')
            return self.send(request, 200, page, 'text/html', [('Set-Cookie', f'cptstudio_csrf={token}; Path=/')])
        if route == ('POST', '/login/'):
            form = {key: values[0] for key, values in parse_qs(body.decode()).items()}
            if form.get('username') != USERNAME or form.get('password') != PASSWORD:
                return self.send(request, 200, '<p class="form-error">Wrong.</p>', 'text/html')
            session = secrets.token_hex(16)
            self.sessions.add(session)
            return self.send(request, 302, b'', 'text/html', [('Location', '/'), ('Set-Cookie', f'cptstudio_session={session}; Path=/')])
        if route == ('POST', '/logout/'):
            self.sessions.discard(cookies.get('cptstudio_session'))
            return self.send(request, 302, b'', 'text/html', [('Location', '/login/'),
                                                              ('Set-Cookie', 'cptstudio_session=""; Max-Age=0; Path=/')])
        if not signed:
            return self.send(request, 401, {'error': 'Sign in to continue.'})
        if route == ('GET', '/'):
            # release 4 (S0's contract, section 10): app.js, then billing.js; each leak breaks that rule one way
            page = ['<script defer src="/static/studio/app.js"></script>',
                    '<script defer src="/static/studio/billing.js"></script>']
            if self.leak.get('one_script'):  # release 3's page: app.js alone
                page = page[:1]
            if self.leak.get('scripts_reversed'):
                page.reverse()
            if self.leak.get('two_scripts'):  # a third script of the page's own origin
                page.append('<script src="/static/studio/extra.js"></script>')
            if self.leak.get('foreign_script'):
                page.append('<script src="https://scripts.example.com/billing.js"></script>')
            if self.leak.get('inline_script'):
                page.append('<script>window.CPTStudio = {};</script>')
            if self.leak.get('hashed_scripts'):  # as WhiteNoise's manifest names them: still the two
                page = [item.replace('app.js', 'app.0123456789ab.js').replace('billing.js', 'billing.ba9876543210.js')
                        for item in page]
            scripts = ''.join(page)
            return self.send(request, 200, f'<!doctype html><html><head><link rel="stylesheet" href="/static/studio/styles.css">{scripts}</head>'
                                           '<body><main id="main"></main></body></html>', 'text/html')
        if route in (('GET', '/static/studio/app.js'), ('GET', '/static/studio/app.0123456789ab.js')):
            code = "const api = path => fetch(path); const token = readCookie('cptstudio_csrf');"
            return self.send(request, 200, code + (" const LABEL = 'Claude';" if self.leak.get('bundle_name') else ''), 'text/javascript')
        if route in (('GET', '/static/studio/billing.js'), ('GET', '/static/studio/billing.ba9876543210.js')):
            code = "const line = used => `Using credit: ${used}`;"
            return self.send(request, 200, code + (" const KEY = 'gpt-5';" if self.leak.get('billing_bundle_name') else ''),
                             'text/javascript')
        if route in (('GET', '/static/studio/styles.css'), ('GET', '/static/studio/extra.js')):
            return self.send(request, 200, 'main { margin: 0; }', 'text/css')
        paged = self.leak.get('two_pages') or self.leak.get('short_list')
        if route == ('GET', '/api/session'):
            session = session_json()
            if self.leak.get('billing_on') or self.leak.get('billing_leak') or self.leak.get('billing_csv_leak') \
                    or self.leak.get('billing_csv_header') or self.leak.get('credit_header') \
                    or self.leak.get('billing_csv_cents') or self.leak.get('billing_csv_short') \
                    or self.leak.get('billing_on_csv_refused_leak'):
                session['billing'] = billing_session_json()
            if self.leak.get('no_billing_key'):
                del session['billing']
            if self.leak.get('session_mode'):
                session['provider_mode'] = 'live'
            if paged:  # the practice holds two documents
                session['counts'] = {'documents': 2, 'queue': 0, **j7_counts(2, 'reviewed')}
            return self.send(request, 200, session)
        if request.command == 'GET' and request.path.split('?')[0] == '/api/encounters':
            row = {'id': self.id, 'title': self.encounter['title'], 'state': 'reviewed', 'state_label': 'Reviewed',
                   'service_date': '2026-11-02', 'insurance': 'medicare', 'created_at': self.encounter['created_at'],
                   'kind': 'upload', 'opens_pdf': True}
            if request.path == '/api/encounters':  # the first page: release 2's next and total
                more = bool(self.leak.get('two_pages'))
                return self.send(request, 200, {'encounters': [row], 'next': NEXT_PAGE if more else None,
                                                'total': 2 if more else 1, 'workspace': WORKSPACE_ID})
            if self.leak.get('refused') and request.path != '/api/encounters':  # the list limit (R2-21): 429
                self.leak['refused'] -= 1
                wait = self.leak.get('retry_after', '1')
                return self.send(request, 429, {'error': 'rate_limited', 'retry_after': 1},
                                 headers=[('Retry-After', wait)] if wait is not None else [])
            if self.leak.get('two_pages') and parse_qs(request.path.split('?', 1)[1]) == {'before': [NEXT_PAGE]}:
                return self.send(request, 200, {'encounters': [{**row, 'id': SECOND_ID}], 'next': None, 'total': None,
                                                'workspace': WORKSPACE_ID})
            return self.send(request, 400, {'error': 'That part of the list could not be read. Open the list again.',
                                            'details': {}})
        ids = (self.id, SECOND_ID) if self.leak.get('two_pages') else (self.id,)
        for listed in ids:
            if route in (('GET', f'/api/encounters/{listed}/original'), ('GET', f'/api/encounters/{listed}/original?view=1')):
                headers = [('X-Content-SHA256', 'cd' * 32)] if self.leak.get('original_hash') else []
                if route[1].endswith('?view=1') and self.leak.get('etag'):
                    headers.append(('ETag', self.leak['etag']))
                return self.send(request, 200, b'%PDF-1.4 synthetic ' + b'0' * (3 * 1024 * 1024), 'application/pdf', headers)
        if self.leak.get('two_pages') and route == ('GET', f'/api/encounters/{SECOND_ID}'):
            enc = json.loads(json.dumps(self.encounter).replace(self.id, SECOND_ID))
            return self.send(request, 200, enc)
        if route == ('GET', f'/api/encounters/{self.id}'):
            enc = json.loads(json.dumps(self.encounter))
            if self.leak.get('vendor_key'):
                enc['codes'][0]['vendor'] = 'Anthropic'
            if self.leak.get('run_id'):
                enc['codes'][0]['reason'] = 'Read in run c0ffee00-0002-4a5b-8c6d-7e8f9a0b1c2d.'
            return self.send(request, 200, enc)
        if request.command == 'GET' and request.path.startswith('/api/reports/') and request.path.endswith('/download'):
            report = request.path.split('/')[3]
            listed = next((item for item in self.encounter['reports'] if item['id'] == report), None)
            if listed is None:
                return self.send(request, 404, {'error': 'Not found.'})
            headers = [('X-Content-SHA256', 'ab' * 32)] if self.leak.get('hash_header') else []
            if listed['fmt'] == 'pdf':
                if self.leak.get('pdf_plain'):  # listed as a PDF, served as plain text: still a PDF that cannot be read
                    return self.send(request, 200, EXPORTS[DRAFT_ID], CONTENT_TYPES['txt'], headers)
                leak = 'text' if self.leak.get('pdf_leak') else 'metadata' if self.leak.get('pdf_meta_leak') else ''
                body = b'%PDF-1.7\n% not a readable PDF\n' if self.leak.get('pdf_broken') else approved_pdf(leak)
                return self.send(request, 200, body, 'text/plain' if self.leak.get('pdf_as_text') else 'application/pdf',
                                 headers)
            if listed['fmt'] == 'xlsx':  # the Excel file: its cells leak, or it is no workbook at all
                leaked = {'F5': '<c r="F5" s="2" t="inlineStr"><is><t>Read by claude-fable-5-2</t></is></c>'}
                body = (b'not a workbook' if self.leak.get('xlsx_broken')
                        else xlsx_bytes(replace=leaked if self.leak.get('xlsx_leak') else None,
                                        deflate=bool(self.leak.get('xlsx_leak'))))
                return self.send(request, 200, body, XLSX_TYPE, headers)
            text = self.reports[report]
            # the TXT export leaks (the CSV has no Limitations line); the leak case expects scan.file to fail on it
            leaked = text.replace('\nLimitations', '\nUSAGE\n  claude-fable-5-2: 12,000 tokens\n\nLimitations', 1) if self.leak.get('report_leak') else text
            return self.send(request, 200, leaked, CONTENT_TYPES[listed['fmt']], headers)
        on = any(self.leak.get(name) for name in ('billing_on', 'billing_leak', 'billing_csv_leak', 'billing_csv_header',
                                                  'credit_header', 'billing_csv_cents', 'billing_csv_short',
                                                  'billing_on_csv_refused_leak'))
        if route == ('GET', '/api/billing'):
            if not on and not self.leak.get('billing_off_open'):
                return self.send(request, 404, {'error': 'Not found.'})
            summary = billing_json()
            if self.leak.get('billing_leak'):
                summary['ledger'][1]['detail'] = 'Bought 12 credits'
            headers = [('X-Billing-Note', 'Using credit: $8.00 of $16.00')] if self.leak.get('credit_header') else []
            return self.send(request, 200, summary, headers=headers)
        if route == ('GET', '/api/billing/activity.csv'):
            # round 4 of lane RL (RL-r4-0-0): a refusal of the CSV whose body leaks - billing off's 404 carrying a
            # provider's model in its JSON, or a text body naming the provider and tokens; and, billing on, a refused CSV
            # that leaks the same way - each body read and never scanned before
            if self.leak.get('billing_off_csv_leak') or self.leak.get('billing_on_csv_refused_leak'):
                return self.send(request, 404, {'error': 'Not found.', 'detail': 'claude-fable-5-2'})
            if self.leak.get('billing_off_csv_text_leak'):
                return self.send(request, 404, 'Not found. Anthropic answered with 12000 tokens.', 'text/plain')
            # round 4 of lane RL (RL-r4-0-1): billing off, and the activity CSV served 200 anyway (lane BS's _on() guard
            # missing on activity_csv alone)
            if not on and not self.leak.get('billing_csv_off_open'):
                return self.send(request, 404, {'error': 'Not found.'})
            text = BILLING_CSV
            if self.leak.get('billing_csv_leak'):
                text += '2026-11-20 08:01 UTC,Using credits: 3,,0.00,No,0.00\r\n'
            if self.leak.get('billing_csv_header'):
                text = text.replace('On the monthly bill,Balance after', 'Credit,Debit', 1)
            # round 2 of lane RL (RL-r2-0-3): the document's charge row in cents, or one cell short
            if self.leak.get('billing_csv_cents'):
                text = text.replace('Synthetic EGD with biopsy,-8.00,No,-8.00', 'Synthetic EGD with biopsy,-800,No,-800', 1)
            if self.leak.get('billing_csv_short'):
                text = text.replace('Synthetic EGD with biopsy,-8.00,No,-8.00', 'Synthetic EGD with biopsy,-8.00,No', 1)
            return self.send(request, 200, text, 'text/csv; charset=utf-8',
                             [('Content-Disposition', BILLING_CSV_DISPOSITION)])
        if request.command == 'GET' and request.path.startswith('/ops/'):
            if self.leak.get('ops_billing_open') and request.path == '/ops/billing':
                return self.send(request, 200, '<h1>Billing</h1><p>Every practice</p>', 'text/html')
            if self.leak.get('ops_open') and request.path == f'/ops/encounters/{self.id}':
                return self.send(request, 200, '<h1>Runs</h1><p>reader claude-fable-5-2</p>', 'text/html')
            return self.send(request, 404, {'error': 'Not found.'})
        if route == ('GET', f'/api/encounters/{self.id}/trace'):
            return self.send(request, 200 if self.leak.get('trace_open') else 404, {'error': 'Not found.'})
        return self.send(request, 404, {'error': 'Not found.'})


def asked_paths(site) -> set:
    """Every path the scan asked the stand-in for with a GET."""
    return {path for method, path in site.log if method == 'GET'}


class ReleaseFourReaderTests(unittest.TestCase):
    """Release 4's readers on their own: the page's two scripts (S0's contract, section 10) and the credit wording the
    denylist allows (S0-7), each against its control."""

    @staticmethod
    def scripts(*tags):
        return sc.page_assets(('<!doctype html><html><head>' + ''.join(tags) + '</head><body></body></html>').encode())

    def test_the_page_loads_exactly_app_js_then_billing_js_both_its_own(self):
        origin = 'https://cpt.quillmd.com'
        app, billing = '<script defer src="/static/studio/app.js"></script>', '<script defer src="/static/studio/billing.js"></script>'
        self.assertEqual(sc.script_problems(self.scripts(app, billing), origin), [])
        hashed = self.scripts(app.replace('app.js', 'app.0123456789ab.js'),
                              billing.replace('billing.js', 'billing.ba9876543210.js'))
        self.assertEqual(sc.script_problems(hashed, origin), [])  # WhiteNoise's manifest names
        own = self.scripts(app.replace('/static', f'{origin}/static'), billing)
        self.assertEqual(sc.script_problems(own, origin), [])  # the page's own origin written out
        self.assertEqual(sc.script_problems(self.scripts('<link rel="stylesheet" href="/static/studio/billing.css">',
                                                         app, billing), origin), [])  # a stylesheet is no script
        for tags, said in (((app,), 'not app.js then billing.js'), ((billing, app), 'not app.js then billing.js'),
                           ((app, billing, billing), 'not app.js then billing.js'),
                           ((app, billing, '<script src="/static/studio/extra.js"></script>'), 'not one of the page'),
                           ((app, '<script src="https://cdn.example.com/billing.js"></script>'), 'another origin'),
                           ((app.replace('/static', 'http://cpt.quillmd.com/static'), billing), 'another origin'),
                           ((app, billing, '<script>var x = 1;</script>'), 'inline'),
                           ((app, billing.replace('billing.js', 'billing.js?v=2')), 'not one of the page'),
                           ((app.replace('app.js', 'app.0123.js'), billing), 'not one of the page'),
                           ((), 'no script')):
            with self.subTest(tags=tags):
                problems = sc.script_problems(self.scripts(*tags), origin)
                self.assertTrue(problems)
                self.assertIn(said, '; '.join(problems))

    def test_the_credit_wording_passes_where_the_contract_serves_it_and_nowhere_else(self):
        ctx = sc.scan_context()
        # J1's keys and J2's ledger texts, J3's What column: no hit
        self.assertEqual(sc.scan_json(billing_json(), ctx), [])
        self.assertEqual(sc.scan_file(BILLING_CSV, ctx, 'billing.csv', 'csv'), [])
        self.assertEqual(sc.scan_text('Using credit: $8.00 of $16.00', ctx, 'dom'), [])
        # the same words in a header, the plural and the word alone, a forbidden key: hits
        self.assertEqual({hit['id'] for hit in sc.scan_text('Using credit: $8.00 of $16.00', ctx, 'header')}, {'credit'})
        self.assertEqual({hit['id'] for hit in sc.scan_text('Credit limit changed by CPT Studio', ctx, 'header')}, {'credit'})
        self.assertEqual({hit['id'] for hit in sc.scan_json({'text': '12 credits'}, ctx)}, {'credit'})
        self.assertEqual({hit['id'] for hit in sc.scan_json({'credits': 2}, ctx)}, {'forbidden_key', 'credit'})
        # each phrase is removed only on the surfaces it names, as the denylist says, read from the file itself
        named = {item['id']: set(item['surfaces']) for item in sc.DENYLIST['allowed_phrases']}
        self.assertEqual(named, {'using_credit': {'dom', 'json', 'file'}, 'credit_limit': {'dom', 'json', 'file'}})
        self.assertEqual({name for name, _surfaces, _regex in sc.ALLOWED_PHRASES}, set(named))

    # Round 4 of lane RL (RL-r4-0-4): ECMAScript's WhiteSpace and LineTerminator - what node's \s reads, and what the walk's
    # collapse() makes one space before it removes a phrase. ops/test_walk.cjs holds this same set to node's own \s.
    JS_WHITE_SPACE = frozenset([0x09, 0x0A, 0x0B, 0x0C, 0x0D, 0x20, 0xA0, 0x1680, *range(0x2000, 0x200B), 0x2028, 0x2029,
                                0x202F, 0x205F, 0x3000, 0xFEFF])

    def test_the_phrases_take_javascripts_white_space_between_their_words_and_nothing_else(self):
        # round 4 of lane RL (RL-r4-0-4): this reader matches a phrase on the text as served, where the walk matches it
        # after collapsing every run of JavaScript's white space to one space - so each phrase takes exactly that white
        # space between its words (Python's re.ASCII \s alone is [ \t\n\r\f\v]): every code point of it, and no other
        took = {'using_credit': set(), 'credit_limit': set()}
        phrases = {name: regex for name, _surfaces, regex in sc.ALLOWED_PHRASES}
        for point in range(0x110000):
            between = chr(point)
            if phrases['using_credit'].search(f'Using{between}credit: $8.00 of $16.00'):
                took['using_credit'].add(point)
            if phrases['credit_limit'].search(f'Credit{between}limit changed by CPT Studio'):
                took['credit_limit'].add(point)
        self.assertEqual(took, {'using_credit': set(self.JS_WHITE_SPACE), 'credit_limit': set(self.JS_WHITE_SPACE)})
        ctx = sc.scan_context()
        # a run of it, mixed, as one: no hit where the walk finds none; a header still hits; the plural still hits
        for surface in ('dom', 'json', 'file'):
            self.assertEqual(sc.scan_text('Using \u00a0\t\u2028credit: $8.00 of $16.00', ctx, surface), [], surface)
            self.assertEqual(sc.scan_text('Credit\u3000\ufeff limit changed by CPT Studio', ctx, surface), [], surface)
        self.assertEqual({hit['id'] for hit in sc.scan_text('Credit\u00a0limit changed by CPT Studio', ctx, 'header')},
                         {'credit'})
        self.assertEqual({hit['id'] for hit in sc.scan_text('Using\u00a0credits: 12', ctx, 'json')}, {'credit'})
        # a word between the two is no white space: 'Using no credit:' and 'credit_limit' keep their readings
        self.assertEqual({hit['id'] for hit in sc.scan_text('Using no credit: 3', ctx, 'json')}, {'credit'})
        self.assertEqual(sc.scan_text('credit_limit_cents', ctx, 'json'), [])


class CsvRowTests(unittest.TestCase):
    """Round 2 of lane RL (RL-r2-0-3): J3's rows are read cell by cell, not by their header alone - six cells, the
    Amount as J3 writes it ('-8.00'), the Balance after empty or the same; the walk's csvRowProblems holds the same."""

    def test_each_row_is_j3_s_six_cells_and_its_amounts_j3_s(self):
        def row(amount, balance=''):
            return ['2026-11-30T09:00:00Z', 'Document', 'Synthetic walk note', amount, '', balance]
        for cells, wanted in [
                (row('-8.00'), []), (row('-8.00', '72.00'), []), (row('0.00', '0.00'), []), (row('2000.00', '2000.00'), []),
                (row('-800', '7200'), ['row 1: its Amount is not J3\'s -8.00 form']),
                (row('-$8.00'), ['row 1: its Amount is not J3\'s -8.00 form']),
                (row("'-8.00"), ['row 1: its Amount is not J3\'s -8.00 form']),
                (row('-8.0'), ['row 1: its Amount is not J3\'s -8.00 form']),
                (row('-\u0668.00'), ['row 1: its Amount is not J3\'s -8.00 form']),  # an Arabic-Indic digit: [0-9], never Python's \d
                (row('-8.00', '7200'), ['row 1: its Balance after is neither empty nor J3\'s -8.00 form']),
                (row('-8.00')[:5], ['row 1 holds 5 cell(s), not 6'])]:
            with self.subTest(cells=cells):
                self.assertEqual(sc.csv_row_problems([cells]), wanted)
        # the sample the stand-in serves is J3's row by row
        self.assertEqual(sc.csv_row_problems(sc.csv_rows(BILLING_CSV)[1:]), [])


class BillingSampleTests(unittest.TestCase):
    """The stand-in's billing samples are the contract's shapes, so a scan of them is a scan of what the server serves."""

    def test_the_samples_hold_to_the_contract(self):
        self.assertEqual(sc.shape_problems(billing_json(), sc.CONTRACT['billing']), [])
        self.assertEqual(sc.shape_problems({**session_json(), 'billing': billing_session_json()}, sc.CONTRACT['session']),
                         [])
        ledger = billing_json()['ledger']
        self.assertEqual({row['kind'] for row in ledger}, set(sc.CONTRACT['types']['ledger_row']['keys']['kind']['enum']))
        # the sample adds up as the ledger does (balance = the sum of what is not on a bill), oldest first
        running = 0
        for row in reversed(ledger):
            running += row['amount_cents']
            self.assertEqual(row['balance_after_cents'], running, row['kind'])
        self.assertEqual(running, billing_session_json()['balance_cents'])
        self.assertEqual(sc.csv_rows(BILLING_CSV)[0], sc.BILLING_CSV_HEADER)


class ScanRunTests(unittest.TestCase):
    def run_scan(self, *extra, site=None, credentials=None):
        site = site or StubSite()
        self.addCleanup(site.close)
        folder = tempfile.mkdtemp()
        self.addCleanup(lambda: __import__('shutil').rmtree(folder, ignore_errors=True))
        if credentials is None:
            credentials = Path(folder) / 'customer.json'
            credentials.write_text(json.dumps({'username': USERNAME, 'password': PASSWORD}))
            os.chmod(credentials, 0o600)
        out = Path(folder) / 'out'
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = sc.main(['--base-url', site.base, '--credentials', str(credentials), '--out', str(out), *extra])
        evidence = json.loads((out / sc.EVIDENCE_NAME).read_text()) if (out / sc.EVIDENCE_NAME).exists() else None
        return code, evidence, stdout.getvalue() + stderr.getvalue(), site

    def statuses(self, evidence):
        return {item['id']: item['status'] for item in evidence['checks']}

    def test_a_clean_customer_surface_passes_with_get_requests_only_and_the_session_is_signed_out(self):
        code, evidence, printed, site = self.run_scan('--all')
        self.assertEqual(code, 0, printed)
        self.assertEqual(evidence['result'], 'pass')
        self.assertTrue(evidence['only_get_beyond_sign_in_and_out'])
        self.assertEqual([m for m, _ in site.log if m == 'POST'], ['POST', 'POST'])  # sign-in, sign-out
        statuses = self.statuses(evidence)
        short = site.id[:8]
        for check in ('session.contract', 'customer.list_contract', f'customer.contract.{short}', f'authorization.{short}', 'bundle.scripts',
                      'billing.read', 'billing.csv', 'authorization.billing',
                      'scan.json', 'scan.header', 'scan.file', 'scan.bundle', 'logout.session_refused'):
            self.assertEqual(statuses.get(check), 'pass', check)
        # release 4: billing is off here (the session's billing is null), so both billing reads answered 404, and every
        # console billing URL was asked for and answered 404
        for template in sc.OPS_BILLING_PATHS:
            self.assertIn(template.format(ws=WORKSPACE_ID), asked_paths(site))
        self.assertIn(('GET', sc.BILLING_PATH), site.log)
        self.assertIn(('GET', sc.BILLING_CSV_PATH), site.log)
        for check in (f'original.{short}', f'view.{short}', f'report.{short}.draft.txt', f'report.{short}.approved.csv',
                      f'report.{short}.approved.pdf', f'report.{short}.approved.pdf.text', f'report.{short}.approved.xlsx',
                      f'report.{short}.approved.xlsx.cells'):
            self.assertEqual(statuses.get(check), 'pass', check)
        self.assertEqual(evidence['encounters'], [{'id': site.id, 'status': 200, 'operator_view': False, 'reports': 4}])
        cells = next(item['reason'] for item in evidence['checks'] if item['id'] == f'report.{short}.approved.xlsx.cells')
        self.assertIn(f'read as an Excel file, {XLSX_CELLS} cell(s) of 3 sheet(s) scanned', cells)
        read = next(item['reason'] for item in evidence['checks'] if item['id'] == f'report.{short}.approved.pdf.text')
        self.assertIn('read as a PDF, 2 page(s) of text and 9 document information value(s) scanned', read)
        # every operator page and every removed URL was asked for, and answered 404
        asked = {path for method, path in site.log if method == 'GET'}
        for template in sc.OPS_GET_PATHS + sc.REMOVED_PATHS:
            self.assertIn(template.format(id=site.id), asked)
        self.assertNotIn(PASSWORD, json.dumps(evidence))
        self.assertNotIn(PASSWORD, printed)

    def test_with_billing_on_the_summary_and_its_csv_are_read_against_the_contract_and_scanned(self):
        # release 4 (J1 to J3): the session serves a billing block, so GET /api/billing is held to the contract and its
        # CSV read as a download, each scanned - their 'Using credit:' and 'credit limit' wording passing (S0-7)
        code, evidence, printed, site = self.run_scan('--encounter', ENCOUNTER_ID, site=StubSite(billing_on=True))
        self.assertEqual(code, 0, printed)
        statuses = self.statuses(evidence)
        for check in ('billing.read', 'billing.csv', 'authorization.billing', 'scan.json', 'scan.file', 'scan.header',
                      'bundle.scripts', 'session.contract'):
            self.assertEqual(statuses.get(check), 'pass', check)
        read = next(item['reason'] for item in evidence['checks'] if item['id'] == 'billing.csv')
        self.assertIn('a CSV of 3 row(s)', read)
        self.assertTrue(evidence['only_get_beyond_sign_in_and_out'])

    def test_the_page_named_by_its_manifest_hashes_passes(self):
        code, evidence, printed, _site = self.run_scan('--encounter', ENCOUNTER_ID, site=StubSite(hashed_scripts=True))
        self.assertEqual(code, 0, printed)
        self.assertEqual(self.statuses(evidence).get('bundle.scripts'), 'pass')

    def test_each_leak_fails_the_check_it_exists_for(self):
        cases = [
            ({'vendor_key': True}, ['scan.json', 'customer.contract.{short}']),
            ({'ops_open': True}, ['authorization.{short}', 'scan.json']),
            ({'trace_open': True}, ['authorization.{short}']),
            ({'hash_header': True}, ['report.{short}.draft.txt', 'scan.header']),
            ({'report_leak': True}, ['scan.file']),
            ({'pdf_leak': True}, ['scan.file']),
            ({'pdf_meta_leak': True}, ['scan.file']),
            ({'pdf_broken': True}, ['report.{short}.approved.pdf.text']),
            ({'xlsx_leak': True}, ['scan.file']),  # a denied word in a cell of a deflated file (D437)
            ({'xlsx_broken': True}, ['report.{short}.approved.xlsx.cells']),
            ({'bundle_name': True}, ['scan.bundle']),
            # release 4 (S0's contract, section 10): the page's scripts are exactly app.js then billing.js, its own
            ({'two_scripts': True}, ['bundle.scripts']),
            ({'foreign_script': True}, ['bundle.scripts']),
            ({'scripts_reversed': True}, ['bundle.scripts']),
            ({'inline_script': True}, ['bundle.scripts']),
            ({'one_script': True}, ['bundle.scripts']),
            ({'billing_bundle_name': True}, ['scan.bundle']),
            ({'session_mode': True}, ['session.contract']),
            # release 4 (J1 to J3): billing's reads and words, and the console's billing pages
            ({'billing_leak': True}, ['scan.json']),
            ({'billing_csv_leak': True}, ['scan.file']),
            ({'billing_csv_header': True}, ['billing.csv', 'scan.file']),
            ({'billing_csv_cents': True}, ['billing.csv']),
            ({'billing_csv_short': True}, ['billing.csv']),
            ({'billing_off_open': True}, ['billing.read']),
            # round 4 of lane RL (RL-r4-0-1): billing off, and the activity CSV served 200 anyway - no scanner test held
            # 'while billing is off, the CSV answers 404' (billing_off_open opens GET /api/billing alone)
            ({'billing_csv_off_open': True}, ['billing.csv']),
            # round 4 of lane RL (RL-r4-0-0): the CSV's refusal is scanned as every API answer is, whatever its status and
            # whatever billing's state - its 404 while billing is off (a JSON body and a text one) and a refused CSV while on
            ({'billing_off_csv_leak': True}, ['scan.json']),
            ({'billing_off_csv_text_leak': True}, ['scan.json']),
            ({'billing_on_csv_refused_leak': True}, ['billing.csv', 'scan.json']),
            ({'credit_header': True}, ['scan.header']),
            ({'ops_billing_open': True}, ['authorization.billing']),
            ({'no_billing_key': True}, ['billing.read', 'session.contract']),
        ]
        for leak, wanted in cases:
            with self.subTest(leak=leak):
                code, evidence, printed, site = self.run_scan('--encounter', ENCOUNTER_ID, site=StubSite(**leak))
                self.assertEqual(code, 1, printed)
                failed = {item['id'] for item in evidence['checks'] if item['status'] == 'fail'}
                for check in wanted:
                    self.assertIn(check.format(short=site.id[:8]), failed, (leak, sorted(failed)))

    def test_all_follows_the_lists_pages_and_scans_every_document_listed(self):
        # release 2 (R2-24): the list is paged; --all follows each page's next with ?before=, GET only, and holds every
        # page to the contract - so a practice of two pages is scanned whole, and the read is checked against the session
        code, evidence, printed, site = self.run_scan('--all', site=StubSite(two_pages=True))
        self.assertEqual(code, 0, printed)
        statuses = self.statuses(evidence)
        for check in ('customer.list_contract', 'customer.list_contract.page2', 'customer.list_complete',
                      f'customer.contract.{ENCOUNTER_ID[:8]}', f'customer.contract.{SECOND_ID[:8]}'):
            self.assertEqual(statuses.get(check), 'pass', check)
        self.assertEqual([item['id'] for item in evidence['encounters']], [ENCOUNTER_ID, SECOND_ID])
        asked = [path for method, path in site.log if method == 'GET' and path.startswith('/api/encounters?')]
        self.assertEqual(asked, [f'/api/encounters?before={urllib.parse.quote(NEXT_PAGE, safe="")}'])
        self.assertTrue(evidence['only_get_beyond_sign_in_and_out'])
        # --limit stops the pages: one document wanted, one page read, and that is complete
        code, evidence, printed, site = self.run_scan('--all', '--limit', '1', site=StubSite(two_pages=True))
        self.assertEqual((code, self.statuses(evidence).get('customer.list_complete')), (0, 'pass'), printed)
        self.assertFalse([path for method, path in site.log if path.startswith('/api/encounters?')])
        self.assertEqual([item['id'] for item in evidence['encounters']], [ENCOUNTER_ID])

    def test_all_waits_out_the_list_limit_on_a_later_page_and_asks_for_it_again(self):
        # release 2 (R2-21): each later page counts toward the member's list limit (120 a minute), so a practice of more
        # than about 6,000 documents meets a 429 inside a minute; the scan waits as Retry-After says and asks for the
        # same page again - GET only, at most twice a page - and a correct server passes
        later = f'/api/encounters?before={urllib.parse.quote(NEXT_PAGE, safe="")}'
        waited = []
        with unittest.mock.patch.object(sc.time, 'sleep', side_effect=waited.append):
            code, evidence, printed, site = self.run_scan('--all', site=StubSite(two_pages=True, refused=1))
        self.assertEqual(code, 0, printed)
        statuses = self.statuses(evidence)
        self.assertEqual((statuses.get('customer.list_contract.page2'), statuses.get('customer.list_complete')),
                         ('pass', 'pass'))
        self.assertEqual([path for method, path in site.log if path.startswith('/api/encounters?')], [later, later])
        self.assertEqual(waited, [1])
        self.assertTrue(evidence['only_get_beyond_sign_in_and_out'])
        # refused three times, or with a Retry-After the scan does not wait out (none, 0, over 61 s): the page fails
        for leak, gets, sleeps in (({'refused': 3}, 3, [1, 1]), ({'refused': 1, 'retry_after': None}, 1, []),
                                   ({'refused': 1, 'retry_after': '0'}, 1, []),
                                   ({'refused': 1, 'retry_after': '62'}, 1, [])):
            with self.subTest(leak=leak):
                waited.clear()
                with unittest.mock.patch.object(sc.time, 'sleep', side_effect=waited.append):
                    code, evidence, printed, site = self.run_scan('--all', site=StubSite(two_pages=True, **leak))
                self.assertEqual(code, 1, printed)
                statuses = self.statuses(evidence)
                self.assertEqual((statuses.get('customer.list_contract.page2'), statuses.get('customer.list_complete')),
                                 ('fail', 'fail'))
                self.assertEqual([path for method, path in site.log if path.startswith('/api/encounters?')],
                                 [later] * gets)
                self.assertEqual(waited, sleeps)

    def test_all_fails_when_the_list_holds_fewer_documents_than_the_session_counts(self):
        code, evidence, printed, _site = self.run_scan('--all', site=StubSite(short_list=True))
        self.assertEqual(code, 1, printed)
        statuses = self.statuses(evidence)
        self.assertEqual(statuses.get('customer.list_complete'), 'fail')
        self.assertIn('read 1 document(s)', next(item['reason'] for item in evidence['checks']
                                                  if item['id'] == 'customer.list_complete'))
        # without --all nothing is followed or counted: the named document alone
        code, evidence, printed, _site = self.run_scan('--encounter', ENCOUNTER_ID, site=StubSite(short_list=True))
        self.assertEqual(code, 0, printed)
        self.assertNotIn('customer.list_complete', self.statuses(evidence))

    def test_an_api_answers_etag_is_absent_or_a_quoted_uuid_and_never_a_hash(self):
        for tag in (VIEW_TAG, f'W/{VIEW_TAG}'):
            with self.subTest(tag=tag):
                code, evidence, printed, _site = self.run_scan('--encounter', ENCOUNTER_ID, site=StubSite(etag=tag))
                self.assertEqual((code, self.statuses(evidence).get('scan.header')), (0, 'pass'), printed)
        for tag in (f'"{"ab" * 32}"', f'"{"ab" * 8}"', VIEW_TAG.strip('"'), '"x"'):
            with self.subTest(tag=tag):
                code, evidence, printed, _site = self.run_scan('--encounter', ENCOUNTER_ID, site=StubSite(etag=tag))
                self.assertEqual((code, self.statuses(evidence).get('scan.header')), (1, 'fail'), printed)
                self.assertIn('etag_shape', json.dumps(evidence['hits']['header']))
        self.assertEqual(sc.etag_hits([('ETag', f'"{"ab" * 32}"')], '/static/studio/app.0123456789ab.js'), [])

    def test_a_pdf_export_is_scanned_as_its_text_and_one_that_cannot_be_read_fails_the_run(self):
        check = f'report.{ENCOUNTER_ID[:8]}.approved.pdf.text'

        def failed(evidence):
            return {item['id']: item['reason'] for item in evidence['checks'] if item['status'] == 'fail'}

        # served as text/plain, it is still read as the PDF it says it is
        code, evidence, printed, _ = self.run_scan('--encounter', ENCOUNTER_ID, site=StubSite(pdf_as_text=True))
        self.assertEqual(code, 0, printed)
        self.assertIn('read as a PDF, 2 page(s)', next(c['reason'] for c in evidence['checks'] if c['id'] == check))
        # a body that claims to be a PDF - served as one, opening as one, or listed as one - and cannot be read fails
        # the run; it is never scanned as text instead, so it never passes
        for leak in ('pdf_broken', 'pdf_plain'):
            with self.subTest(leak=leak):
                code, evidence, printed, _ = self.run_scan('--encounter', ENCOUNTER_ID, site=StubSite(**{leak: True}))
                self.assertEqual(code, 1)
                self.assertEqual(list(failed(evidence)), [check])
                self.assertIn('pypdf could not read it as a PDF', failed(evidence)[check])
                self.assertIn('it was not scanned', failed(evidence)[check])
        # a Python without pypdf cannot read it either: the same failure, never a pass
        with unittest.mock.patch.dict(sys.modules, {'pypdf': None}):
            code, evidence, printed, _ = self.run_scan('--encounter', ENCOUNTER_ID)
        self.assertEqual(code, 1)
        self.assertEqual(list(failed(evidence)), [check])
        self.assertIn('pypdf is not installed', failed(evidence)[check])
        # the leaks are found where the PDF shows them, with their page and line or their metadata entry
        code, evidence, printed, _ = self.run_scan('--encounter', ENCOUNTER_ID, site=StubSite(pdf_leak=True))
        self.assertEqual(code, 1)
        self.assertIn('approved.pdf page 2 line 7', {hit['where'] for hit in evidence['hits']['file']})
        code, evidence, printed, _ = self.run_scan('--encounter', ENCOUNTER_ID, site=StubSite(pdf_meta_leak=True))
        self.assertEqual([(hit['id'], hit['where']) for hit in evidence['hits']['file']],
                         [('provider_name', 'approved.pdf metadata Author')])

    def test_an_uploaded_original_and_its_view_are_read_for_their_headers_only_whatever_their_size(self):
        code, evidence, printed, site = self.run_scan('--encounter', ENCOUNTER_ID)
        self.assertEqual(code, 0, printed)
        statuses = {c['id']: c['status'] for c in evidence['checks']}
        self.assertEqual((statuses[f'original.{ENCOUNTER_ID[:8]}'], statuses[f'view.{ENCOUNTER_ID[:8]}']), ('pass', 'pass'))
        # a source hash on the original's download (and so on its view) is a customer-facing hash
        code, evidence, printed, site = self.run_scan('--encounter', ENCOUNTER_ID, site=StubSite(original_hash=True))
        self.assertEqual(code, 1)
        wheres = [h['where'] for h in evidence['hits']['header'] if h['id'] == 'long_hex']
        self.assertTrue(any(where.endswith('/original header X-Content-SHA256') for where in wheres), wheres)
        self.assertTrue(any('?view=1' in where for where in wheres), wheres)

    def test_the_operator_view_s_identifiers_are_looked_for_when_the_denylist_names_their_paths(self):
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__('shutil').rmtree(folder, ignore_errors=True))
        (folder / f'{ENCOUNTER_ID}.json').write_text(json.dumps({'runs': [{'id': 'c0ffee00-0002-4a5b-8c6d-7e8f9a0b1c2d'}]}))
        with unittest.mock.patch.dict(sc.DENYLIST, {'deny_value_paths': {'encounter': ['runs[].id'], 'trace': []}}):
            code, evidence, printed, _ = self.run_scan('--encounter', ENCOUNTER_ID, '--operator-json', str(folder),
                                                       site=StubSite(run_id=True))
            self.assertEqual(code, 1)
            hits = evidence['hits']['json']
            self.assertTrue(any(hit['id'] == 'deny_value' for hit in hits), hits)
            self.assertEqual(evidence['encounters'][0]['operator_view'], True)
            clean, evidence, printed, _ = self.run_scan('--encounter', ENCOUNTER_ID, '--operator-json', str(folder))
            self.assertEqual(clean, 0, printed)

    def test_usage_errors_are_refused_before_any_request(self):
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__('shutil').rmtree(folder, ignore_errors=True))
        loose = folder / 'loose.json'
        loose.write_text(json.dumps({'username': USERNAME, 'password': PASSWORD}))
        os.chmod(loose, 0o644)
        site = StubSite()
        code, evidence, printed, _ = self.run_scan(site=site, credentials=loose)
        self.assertEqual((code, evidence), (2, None))
        self.assertIn('mode 0644', printed)
        self.assertEqual(site.log, [])
        code, evidence, printed, _ = self.run_scan('--encounter', 'not-an-id')
        self.assertEqual((code, evidence), (2, None))
        self.assertIn('not an encounter id', printed)
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            self.assertEqual(sc.main(['--base-url', 'http://example.com', '--credentials', str(loose), '--out', str(folder / 'o')]), 2)
        self.assertIn('plain http', stderr.getvalue())

    def test_a_refused_sign_in_scans_nothing(self):
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__('shutil').rmtree(folder, ignore_errors=True))
        wrong = folder / 'wrong.json'
        wrong.write_text(json.dumps({'username': USERNAME, 'password': 'not-the-password'}))
        os.chmod(wrong, 0o600)
        code, evidence, printed, site = self.run_scan(credentials=wrong)
        self.assertEqual(code, 1)
        self.assertEqual([path for _, path in site.log], ['/login/', '/login/'])
        self.assertEqual({item['id']: item['status'] for item in evidence['checks']}, {'login.signed_in': 'fail'})


class HostCookieTests(unittest.TestCase):
    """Release 1 (B6): over https the server's session cookie is __Host-cptstudio_session; the scan reads that name (the
    stub site above serves plain http, where the names are the plain ones)."""

    def test_an_https_sign_in_is_read_by_the_host_prefixed_session_cookie(self):
        origin = 'https://cpt.example.test'
        form = ('<html><body><form class="login-form" method="post" action="">'
                '<input type="hidden" name="csrfmiddlewaretoken" value="t0k3n"><input name="username">'
                '<input name="password" type="password"><button type="submit">Sign in</button></form></body></html>')

        class FakeTransport:
            def __init__(self, session_name):
                self.session_name, self.sent = session_name, []

            def send(self, method, path, *, headers, body=None, read_body=True):
                self.sent.append((method, path))
                if (method, path) == ('GET', '/login/'):
                    return sc.login.Response(200, None, ['__Host-cptstudio_csrf=t0k3n; Path=/; Secure; SameSite=Strict'],
                                          'text/html', form.encode())
                if (method, path) == ('POST', '/login/'):
                    return sc.login.Response(302, '/', [f'{self.session_name}=s1; HttpOnly; Path=/; Secure; SameSite=Strict'],
                                          'text/html', b'')
                if (method, path) == ('POST', '/logout/'):
                    return sc.login.Response(302, '/login/', [f'{self.session_name}=""; Max-Age=0; Path=/; Secure'],
                                          'text/html', b'')
                return sc.login.Response(401, None, [], 'application/json', b'{"error": "Sign in to continue."}')

        class FakeScanner:  # the scans themselves are the stub site's tests above: here only the sign-in matters
            def __init__(self, transport, origin, jar):
                self.checks, self.hits = [], {'json': [], 'header': [], 'file': [], 'bundle': []}

            def bundle(self, base):
                return None

            def json_get(self, where, base):
                return sc.login.Response(401, None, [], 'application/json', b'{}'), None

        signed = FakeTransport('__Host-cptstudio_session')
        with unittest.mock.patch.object(sc, 'Scanner', FakeScanner):
            out = sc.run(signed, origin, USERNAME, PASSWORD, [], False, 0, None)
        checks = {item['id']: item['status'] for item in out['checks']}
        self.assertEqual(checks.get('login.signed_in'), 'pass', out['checks'])
        self.assertTrue(out['signed_in'])
        self.assertEqual(checks.get('logout.cookie_cleared'), 'pass')  # the sign-out deleted the __Host- cookie
        # a server whose session cookie is not the one its CSRF cookie names has not signed the scan in
        mixed = FakeTransport('cptstudio_session')
        out = sc.run(mixed, origin, USERNAME, PASSWORD, [], False, 0, None)
        self.assertEqual({item['id']: item['status'] for item in out['checks']}, {'login.signed_in': 'fail'})
        self.assertFalse(out['signed_in'])
        self.assertEqual(mixed.sent, [('GET', '/login/'), ('POST', '/login/')])

    def test_after_a_switch_back_the_plain_names_over_https_are_read(self):
        # refutation, rollback lens B-9: a revision before release 1 sets cptstudio_csrf and cptstudio_session over
        # https; the scan reads the names the server set, never the scheme's
        origin = 'https://cpt.example.test'
        form = ('<html><body><form class="login-form" method="post" action="">'
                '<input type="hidden" name="csrfmiddlewaretoken" value="t0k3n"><input name="username">'
                '<input name="password" type="password"><button type="submit">Sign in</button></form></body></html>')

        class R0Transport:
            def send(self, method, path, *, headers, body=None, read_body=True):
                if (method, path) == ('GET', '/login/'):
                    return sc.login.Response(200, None, ['cptstudio_csrf=t0k3n; Path=/; Secure'], 'text/html',
                                             form.encode())
                if (method, path) == ('POST', '/login/'):
                    return sc.login.Response(302, '/', ['cptstudio_session=s0; HttpOnly; Path=/; Secure'], 'text/html',
                                             b'')
                if (method, path) == ('POST', '/logout/'):
                    return sc.login.Response(302, '/login/', ['cptstudio_session=""; Max-Age=0; Path=/'], 'text/html',
                                             b'')
                return sc.login.Response(401, None, [], 'application/json', b'{}')

        class FakeScanner:
            def __init__(self, transport, origin, jar):
                self.checks, self.hits = [], {'json': [], 'header': [], 'file': [], 'bundle': []}

            def bundle(self, base):
                return None

            def json_get(self, where, base):
                return sc.login.Response(401, None, [], 'application/json', b'{}'), None
        with unittest.mock.patch.object(sc, 'Scanner', FakeScanner):
            out = sc.run(R0Transport(), origin, USERNAME, PASSWORD, [], False, 0, None)
        checks = {item['id']: item['status'] for item in out['checks']}
        self.assertEqual((checks.get('login.signed_in'), checks.get('logout.cookie_cleared')), ('pass', 'pass'))
        self.assertTrue(out['signed_in'])


if __name__ == '__main__':
    unittest.main()
