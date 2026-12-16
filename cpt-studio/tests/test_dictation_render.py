"""Lane R: the note document and its three renderings (DS-25 as revision 5 shrinks and widens it; V1-D-3, V1-D-19,
V1-D-26; the build plan's brief R).

What these hold, each against the rendered bytes (the PDF read back by pypdf, the Word file by python-docx and as its
parts, the coding text as text):
- the same note gives the same bytes on a second render, and under another process time zone, Django time zone and
  locale (the host has C, C.utf8, en_US.utf8 and POSIX only: en_US.utf8 is the other locale, and the test says which it
  used); golden sha256 values per renderer version, pinned only after the content checks pass on the same bytes;
- a note signed at 21:30 America/Los_Angeles on 14 Jan 2027 prints "14 Jan" and "PST" in the signature line and 14 Jan
  in the footers (the Word file's and the PDF's), under the shipped default (asserted America/Los_Angeles), and one on
  14 Jul 2027 "14 Jul" and "PDT"; the PDF is dated by the signature in the print zone; neither the coding text, the PDF's
  text and metadata, nor any part of the Word file holds "UTC" or "+00:00" (the stored moment's own UTC date is 15 Jan,
  so a UTC, TIME_ZONE or process-zone formatter fails here, and a fixed UTC-8 offset fails the July case);
- with the zone's data unavailable (a zone the image cannot load, or zoneinfo refusing) build makes nothing, and no
  renderer returns bytes, even from a document built while the zone was there;
- ZZPATIENTZZ, planted as the patient, prints once on page 1 and once in each running header of the PDF, once in the
  Word file's body and once in its running header, and nowhere else: not the coding text, a file name, the PDF's
  metadata, a zip entry name, the Word file's other parts or a log record; again with the patient's name and date of
  birth changed by [Edit] after start (the edited values print, the started ones in no file);
- the letterhead is Workspace.name; the endoscopist and signature lines are the name to print, never the display name
  or the username, on fixtures whose display name is empty or the username;
- V1-D-26's fixed line, a fixed answer line ("Sedation: not done.") and "Not documented." each print in their section of
  all three renderings; every body string prints in order in the PDF and the Word file; markup is printed, never obeyed
  (escaping in the Word writer, markup() in the PDF);
- the Word file opens: the house Word gate gives its bytes back and removes nothing, python-docx reads every paragraph,
  its own gate finds nothing, and the house converter's path (LibreOffice stubbed, as the house tests stub it; INT runs
  the real conversion in the release image, gate G11) passes it through whole, after a negative control;
- a note of 31 pages is refused and one of 30 renders; no renderer has a preview mode; what cannot print as signed is
  refused, never altered.

Synthetic data only; every rendering stays in memory (nothing is written to disk but the converter's own work folder,
in a temporary directory removed by the test).
"""
from __future__ import annotations

import dataclasses
import hashlib
import inspect
import io
import locale
import logging
import os
import shutil
import tempfile
import time
import uuid
import zipfile
import zoneinfo
from datetime import datetime
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.test import TestCase, override_settings
from django.utils import timezone

from dictation import models as dm
from dictation import printzone
from dictation.render import note_document, note_docx, note_pdf, note_text
from studio.fable import document as fable_document
from studio.fable import docx_package
from tests import dictation_support as ds

PACIFIC = zoneinfo.ZoneInfo('America/Los_Angeles')
WINTER = datetime(2027, 1, 14, 21, 30, tzinfo=PACIFIC)  # 05:30 UTC on 15 Jan
SUMMER = datetime(2027, 7, 14, 21, 30, tzinfo=PACIFIC)  # 04:30 UTC on 15 Jul
PATIENT = 'ZZPATIENTZZ Synthetic'
BIRTH = '1 Jan 1970'
NAME = 'Dr Signer Synthetic'
PRACTICE = 'Synthetic Letterhead Practice'
SIGNATURE_ID = uuid.UUID('6f1c2d3e-4b5a-4c6d-8e7f-0a1b2c3d4e5f')
V1D26 = 'Moderate sedation: documented in the upper endoscopy note of this session.'
NOT_DONE = 'Sedation: not done.'
NOT_DOCUMENTED = 'Not documented.'
MARKUP = 'A polyp <b>not bold</b> & <img src="x"> under 5 mm, 5 < 6 > 4.'
LONG = ('In the sigmoid colon at twenty five centimeters there was a fifteen millimeter sessile polyp, which was '
        'removed with a cold snare in one piece and retrieved for pathology.')
# The least count of LONG items that prints more than 30 pages (measured on this tree: 595 items print 30 pages)
REFUSED_ITEMS = 596

# Golden sha256 values of the GOLDEN note (golden_document below), by renderer version. Recorded on this tree with
# reportlab 4.5.1 and the report fonts, only after test_the_golden_note_is_rendered_as_pinned's content checks passed on
# the same bytes. A renderer change that moves a value takes a new version name (SPEC 3.8: old files are never made
# again); a value that moves without one is the alarm. The @1 values are release 4.2's, kept as recorded. Version 2 (lane
# B's table sections, BUILD-PLAN 3.8 and T5) prints a note without a table exactly as version 1 did: the same PDF, Word
# file and coding text, byte for byte, and the same note document but for the version name its repr carries
# (test_the_4_2_golden_note_is_4_2s_bytes_under_version_2 holds both). Version 3 (release 4.5's bold value marks and
# side emphasis, the lead's D958) moves no byte of a note without a bold run: the @3 PDF, Word file and coding text values
# are the @2 values, and the note document's @3 value is its repr under its new name (test_..._under_version_3).
GOLDEN = {
    'note-document@1': 'aba480e96e3446e9ca05ffb9dab0075710aaa20f52af2322241d7716f45b9a92',
    'note-pdf@1': '5eb4eecf9b145ee562b141e0a73ca963a7d6e9d78ccab497245434fc614a049a',
    'note-docx@1': '8302277a013edaff792be45f3cbd836589cfd19a785e9059b8ea384333b312b2',
    'note-text@1': 'c303d46ebc951ddd81dc2147ffd82de905e7041d0a72af239f19fd5e61458125',
    'note-document@2': 'd1b4a061af3fcf74799b41a38fb7cd6d3479ae71a9b8a5f8d741c739c1fd3ad3',
    'note-pdf@2': '5eb4eecf9b145ee562b141e0a73ca963a7d6e9d78ccab497245434fc614a049a',
    'note-docx@2': '8302277a013edaff792be45f3cbd836589cfd19a785e9059b8ea384333b312b2',
    'note-text@2': 'c303d46ebc951ddd81dc2147ffd82de905e7041d0a72af239f19fd5e61458125',
    'note-document@3': '495b9bcda0688e6557601cfa06e3d30657e13fa6c5a93569d11d8f6b1d65f332',
    'note-pdf@3': '5eb4eecf9b145ee562b141e0a73ca963a7d6e9d78ccab497245434fc614a049a',
    'note-docx@3': '8302277a013edaff792be45f3cbd836589cfd19a785e9059b8ea384333b312b2',
}
# The renderings whose bytes do not hold their own version name: version 2 moved none of them for a note without a table
UNNAMED = ('note-pdf', 'note-docx', 'note-text')
GOLDEN_TEXT = '\n'.join([
    'Colonoscopy Report',
    'Date of service: 14 Jan 2027',
    'Place of service: Synthetic Endoscopy Center',
    f'Endoscopist: {NAME}',
    'Referring clinician: Dr Referring Example',
    '',
    'PROCEDURE',
    'Colonoscopy with cold snare polypectomy.',
    '',
    'INDICATION',
    'Screening, average risk.',
    '',
    'SEDATION AND MONITORING',
    V1D26,
    '',
    'FINDINGS',
    '1. In the sigmoid colon at 25 centimeters there was a fifteen millimeter sessile polyp removed with a cold snare. '
    'It was retrieved.',
    '2. In the rectum there was a 4 mm polyp.',
    '   Retrieval: not done.',
    '',
    'COMPLICATIONS',
    NOT_DOCUMENTED,
    '',
    'RECOMMENDATIONS',
    'Repeat colonoscopy in three years.',
    'Await pathology.',
    '',
    f'Electronically signed by {NAME} on 14 Jan 2027 at 9:30 PM PST',
])


def line(key, label, text):
    return {'key': key, 'label': label, 'text': text}


def sentence(text):
    return {'kind': 'sentence', 'text': text}


def fixed(text):
    return {'kind': 'fixed', 'text': text}


def section(key, title, *items, shape='paragraphs'):
    return {'key': key, 'title': title, 'shape': shape, 'items': [{'blocks': list(item)} for item in items]}


def body(sedation=V1D26):
    return [
        section('procedure', 'Procedure', [sentence('Colonoscopy with cold snare polypectomy.')]),
        section('indication', 'Indication', [sentence('Screening, average risk.')]),
        section('sedation', 'Sedation and monitoring', [fixed(sedation)]),
        section('findings', 'Findings',
                [sentence('In the sigmoid colon at 25 centimeters there was a fifteen millimeter sessile polyp removed '
                          'with a cold snare.'), sentence('It was retrieved.')],
                [sentence('In the rectum there was a 4 mm polyp.'), fixed('Retrieval: not done.')], shape='numbered'),
        section('complications', 'Complications', [fixed(NOT_DOCUMENTED)]),
        section('recommendations', 'Recommendations', [sentence('Repeat colonoscopy in three years.')],
                [sentence('Await pathology.')]),
    ]


def composition(*, patient=PATIENT, birth=BIRTH, endoscopist=NAME, sections=None, title='Colonoscopy Report'):
    """A composition as lane N's compose gives it inside the signing transaction (note_document's contract)."""
    return {'print_title': title,
            'identity_lines': [line('patient', 'Patient', patient), line('date_of_birth', 'Date of birth', birth)],
            'header_lines': [line('date_of_service', 'Date of service', '14 Jan 2027'),
                             line('place_of_service', 'Place of service', 'Synthetic Endoscopy Center'),
                             line('endoscopist', 'Endoscopist', endoscopist),
                             line('referring_clinician', 'Referring clinician', 'Dr Referring Example')],
            'sections': body() if sections is None else sections,
            'service_date': '2027-01-14', 'insurance': 'commercial'}


def long_sections(count, key='findings', title='Findings'):
    return [section(key, title, *([sentence(LONG)] for _ in range(count)), shape='numbered')]


# --- table sections (lane B's B1; BUILD-PLAN 3.8, T5; the lead's D777) ------------------------------------------------
SUPERFICIAL = (('vein', 'Vein and segment'), ('diameter', 'Diameter'), ('reflux', 'Reflux'))
PERFORATORS = (('perforator', 'Perforator and site'), ('diameter', 'Diameter'), ('reflux', 'Reflux'))
TABLE_TITLE = 'Venous Duplex Report'
TABLE_MARKUP = 'A perforator <b>not bold</b> & <img src="x"> at 5 < 6 > 4 centimeters'
# The golden table note's tables as python-docx reads them back: the header row, then each row's cells ('' empty)
GOLDEN_TABLES = [
    [['Vein and segment', 'Diameter', 'Reflux'],
     ['Great saphenous vein at the junction', 'six millimeters', 'with reflux of two seconds.'],
     ['Mid thigh', '', 'no reflux.'],
     ['Small saphenous vein at the knee', 'four millimeters', '']],
    [['Perforator and site', 'Diameter', 'Reflux'], [TABLE_MARKUP, 'three millimeters', 'with reflux.']],
]
GOLDEN_TABLE_TEXT = '\n'.join([
    TABLE_TITLE,
    'Date of service: 14 Jan 2027',
    'Place of service: Synthetic Endoscopy Center',
    f'Endoscopist: {NAME}',
    'Referring clinician: Dr Referring Example',
    '',
    'STUDY',
    'Venous duplex of the right leg for reflux.',
    '',
    'SUPERFICIAL VEINS',
    'Vein and segment: Great saphenous vein at the junction; Diameter: six millimeters; Reflux: with reflux of two '
    'seconds.',
    'Vein and segment: Mid thigh; Reflux: no reflux.',
    'Vein and segment: Small saphenous vein at the knee; Diameter: four millimeters',
    'The small saphenous vein is not dilated.',
    'Reflux times: not applicable.',
    '',
    'PERFORATOR VEINS',
    f'Perforator and site: {TABLE_MARKUP}; Diameter: three millimeters; Reflux: with reflux.',
    '',
    'IMPRESSION',
    '1. Reflux in the great saphenous vein.',
    '',
    f'Electronically signed by {NAME} on 14 Jan 2027 at 9:30 PM PST',
])
# Golden sha256 values of the golden table note (table_document below), by renderer version: recorded on this tree with
# reportlab 4.5.1 and the report fonts, only after test_the_golden_table_note_is_rendered_as_pinned's content checks
# passed on the same bytes (the module's rule for GOLDEN).
# Version 3 (D958) prints a table note with no bold run byte for byte as version 2 did: its @3 PDF and Word file values
# are the @2 values recorded before version 3 existed (test_an_unmarked_table_note_gives_version_2s_bytes), the coding
# text is still version 2, and only the note document's repr moves (its version name, and each row's empty `strong`).
GOLDEN_TABLE = {
    'note-document@2': 'fbb40a8fe3a2a4eddf9740e5bac5983d86fafeeafbb486bb677aba8cd2c9d968',
    'note-pdf@2': '5d2b4bff63900c1e566ee9f11bfe9443eb7e60a03f14a0e948fa458a2855cccc',
    'note-docx@2': 'a0ec6821627677c3fbb5f16be6d9316b8f87652beb95e52e74753bc2e4842004',
    'note-text@2': '4d72320154235b92a6dc84032af8bf44e62bb0797fda260f0d24868c357d5230',
    'note-document@3': '65d23442810af3f55c907640218dcfe4f1d1928089097919a6f2a4c07665b3f5',
    'note-pdf@3': '5d2b4bff63900c1e566ee9f11bfe9443eb7e60a03f14a0e948fa458a2855cccc',
    'note-docx@3': 'a0ec6821627677c3fbb5f16be6d9316b8f87652beb95e52e74753bc2e4842004',
}
# The least count of one-line rows (short_rows) that prints more than 30 pages (measured on this tree: 921 print 30 pages)
REFUSED_ROWS = 922


def cell(column, text):
    """A row's block: a sentence under ``column`` (lane N's composition of a cell)."""
    return {'kind': 'sentence', 'text': text, 'column': column}


def table_section(key, title, columns, rows, *items):
    """A table section as lane N composes one (note_document's contract; BUILD-PLAN 3.8): its columns in order, its rows
    first - each a list of its blocks, every one a sentence under one of its columns - then its items (BP-6)."""
    return {'key': key, 'title': title, 'shape': 'table',
            'columns': [{'key': column, 'title': name} for column, name in columns],
            'items': [{'row': True, 'blocks': list(row)} for row in rows] + [{'blocks': list(item)} for item in items]}


def table_body(markup=TABLE_MARKUP):
    """The golden table note's body: a paragraphs section; a table whose rows give their cells out of column order, one
    cell in two blocks and empty cells, then a sentence and a fixed line said there (BP-6); a second table; a numbered
    section."""
    return [
        section('study', 'Study', [sentence('Venous duplex of the right leg for reflux.')]),
        table_section('superficial', 'Superficial veins', SUPERFICIAL, [
            [cell('vein', 'Great saphenous vein at the junction'), cell('diameter', 'six millimeters'),
             cell('reflux', 'with reflux of two seconds.')],
            [cell('reflux', 'no reflux.'), cell('vein', 'Mid thigh')],
            [cell('vein', 'Small saphenous vein'), cell('diameter', 'four'), cell('diameter', 'millimeters'),
             cell('vein', 'at the knee')]],
            [sentence('The small saphenous vein is not dilated.')], [fixed('Reflux times: not applicable.')]),
        table_section('perforators', 'Perforator veins', PERFORATORS, [
            [cell('perforator', markup), cell('diameter', 'three millimeters'), cell('reflux', 'with reflux.')]]),
        section('impression', 'Impression', [sentence('Reflux in the great saphenous vein.')], shape='numbered'),
    ]


def short_rows(count):
    """``count`` rows of three one-line cells."""
    return [[cell('vein', f'Segment {k}'), cell('diameter', 'six millimeters'), cell('reflux', 'no reflux.')]
            for k in range(1, count + 1)]


def one_table(rows, *items, columns=SUPERFICIAL):
    return [table_section('superficial', 'Superficial veins', columns, rows, *items)]


def signature(*, practice=PRACTICE, username=None, display_name=None, name=NAME, typed=None, signed_at=WINTER,
              signature_id=SIGNATURE_ID):
    """A NoteSignature not yet saved, as lane N's sign view holds it before rendering: its dictation (in a synthetic
    practice named ``practice``), its PrintName row (``name``), its signer and its signing time."""
    workspace = ds.practice(practice)
    user, membership = ds.member(workspace, username=username, display_name=display_name)
    print_name = ds.print_name(membership, name)
    dictation = ds.dictation(membership, state=dm.Dictation.REVIEW, typed=typed)
    return dm.NoteSignature(id=signature_id, dictation=dictation, print_name=print_name, signed_by=user,
                            signed_at=signed_at, shown_sha256='0' * 64)


def rendered(document) -> tuple:
    return note_pdf.render(document), note_docx.render(document), note_text.render(document)


def pdf_pages(data) -> list:
    from pypdf import PdfReader  # a dev requirement (requirements-dev.txt), as every test that reads a PDF
    return [page.extract_text() or '' for page in PdfReader(io.BytesIO(data)).pages]


def pdf_metadata(data) -> dict:
    from pypdf import PdfReader
    return {str(key): str(value) for key, value in (PdfReader(io.BytesIO(data)).metadata or {}).items()}


def squeeze(text) -> str:
    return ' '.join(text.split())


def docx_parts(data) -> dict:
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        return {info.filename: archive.read(info).decode('utf-8') for info in archive.infolist()}


def docx_body(data) -> list:
    """The Word file's body in its order, as python-docx reads it: each paragraph's text, and each table as a list of
    its rows, each a list of its cells' texts (an empty cell '')."""
    import docx  # python-docx, a dev requirement: the test's reader, never the writer (DS-D-24)
    from docx.table import Table as WordTable
    out = []
    for part in docx.Document(io.BytesIO(data)).iter_inner_content():
        if isinstance(part, WordTable):
            out.append([[each.text for each in row.cells] for row in part.rows])
        else:
            out.append(part.text)
    return out


def table_strings(document) -> list:
    """Every string the body of ``document`` prints, in order, a table as the files draw it: its column titles, then each
    row's cells that are not empty."""
    out = [document.letterhead, document.title] + [item.printed for item in document.identity + document.header]
    for part in document.sections:
        out.append(part.heading)
        if isinstance(part, note_document.TableSection) and part.rows:
            out += list(part.columns)
            out += [text for row in part.rows for text in row.cells if text]
        for item in part.items:
            out += [paragraph.text for paragraph in item.paragraphs]
    return out + [document.signature_line]


def pdf_operations(data) -> list:
    """Every operator the PDF's pages draw with, with its operands: [(operator, operands), ...]."""
    from pypdf import PdfReader
    from pypdf.generic import ContentStream
    reader = PdfReader(io.BytesIO(data))
    return [(operator.decode('latin-1'), operands) for page in reader.pages
            for operands, operator in ContentStream(page.get_contents(), reader).operations]


def pdf_rules(data) -> list:
    """Each page's straight rules, as [(horizontal, vertical), ...]: the y of every line drawn across the whole column of
    text, and the x of every vertical line - read from the page's drawing operators (m and l, under q, Q and cm),
    rounded to a tenth of a point."""
    from pypdf import PdfReader
    from pypdf.generic import ContentStream
    reader = PdfReader(io.BytesIO(data))
    left, right = note_pdf.MARGIN, note_pdf.MARGIN + note_pdf.CONTENT_WIDTH

    def place(matrix, x, y):
        a, b, c, d, e, f = matrix
        return round(a * x + c * y + e, 1), round(b * x + d * y + f, 1)
    out = []
    for page in reader.pages:
        matrix, saved, start, horizontal, vertical = (1, 0, 0, 1, 0, 0), [], None, set(), set()
        for operands, operator in ContentStream(page.get_contents(), reader).operations:
            if operator == b'q':
                saved.append(matrix)
            elif operator == b'Q':
                matrix = saved.pop()
            elif operator == b'cm':
                a, b, c, d, e, f = (float(value) for value in operands)
                A, B, C, D, E, F = matrix
                matrix = (a * A + b * C, a * B + b * D, c * A + d * C, c * B + d * D, e * A + f * C + E,
                          e * B + f * D + F)
            elif operator == b'm':
                start = tuple(float(value) for value in operands)
            elif operator == b'l' and start is not None:
                end = tuple(float(value) for value in operands)
                (x0, y0), (x1, y1) = place(matrix, *start), place(matrix, *end)
                if y0 == y1 and min(x0, x1) <= left and max(x0, x1) >= right:
                    horizontal.add(y0)
                elif x0 == x1:
                    vertical.add(x0)
                start = end
        out.append((horizontal, vertical))
    return out


def pdf_fonts(data) -> set:
    from pypdf import PdfReader
    found = set()
    for page in PdfReader(io.BytesIO(data)).pages:
        fonts = page['/Resources'].get('/Font') or {}
        found |= {str(fonts[key].get_object()['/BaseFont']) for key in fonts}
    return found


def docx_read(data) -> dict:
    import docx  # python-docx, a dev requirement: the test's reader, never the writer (DS-D-24)
    read = docx.Document(io.BytesIO(data))
    first = read.sections[0]
    return {'body': [paragraph.text for paragraph in read.paragraphs],
            'header': [paragraph.text for paragraph in first.header.paragraphs],
            'first_header': [paragraph.text for paragraph in first.first_page_header.paragraphs],
            'footer': [paragraph.text for paragraph in first.footer.paragraphs],
            'first_footer': [paragraph.text for paragraph in first.first_page_footer.paragraphs]}


def body_strings(document) -> list:
    """Every string the body prints, in order (each paragraph as one string)."""
    out = [document.letterhead, document.title] + [item.printed for item in document.identity + document.header]
    for part in document.sections:
        out.append(part.heading)
        for item in part.items:
            out += [paragraph.text for paragraph in item.paragraphs]
    return out + [document.signature_line]


class _Records(logging.Handler):
    def __init__(self):
        super().__init__(logging.DEBUG)
        self.messages = []

    def emit(self, record):
        self.messages.append(record.getMessage())


class RenderCase(TestCase):
    def assert_in_order(self, haystack, needles):
        at = 0
        for needle in needles:
            found = haystack.find(needle, at)
            self.assertNotEqual(found, -1, f'not found in order: {needle!r}')
            at = found + len(needle)

    def section_of(self, lines, heading, needle):
        """Whether ``needle`` is a line after ``heading`` and before the next heading (the lines in capitals)."""
        start = lines.index(heading)
        later = [index for index in range(start + 1, len(lines)) if lines[index] and lines[index].isupper()
                 and lines[index] == lines[index].strip()]
        end = later[0] if later else len(lines)
        return any(needle in text for text in lines[start + 1:end])


class DeterminismTests(RenderCase):
    def test_the_shipped_print_zone_is_pacific(self):
        self.assertEqual(settings.DICTATION_PRINT_TIME_ZONE, 'America/Los_Angeles')

    def test_two_builds_and_two_renders_give_the_same_bytes(self):
        sig = signature()
        first, second = note_document.build(composition(), sig), note_document.build(composition(), sig)
        self.assertEqual(first, second)
        self.assertEqual(rendered(first), rendered(second))

    def test_another_process_zone_django_zone_and_locale_give_the_same_bytes(self):
        sig = signature()
        baseline = rendered(note_document.build(composition(), sig))
        saved_locale = locale.setlocale(locale.LC_ALL)
        used = None
        try:
            with override_settings(TIME_ZONE='Asia/Kolkata'), timezone.override(zoneinfo.ZoneInfo('Pacific/Kiritimati')):
                os.environ['TZ'] = 'Asia/Kolkata'
                time.tzset()
                self.assertEqual(time.localtime(0).tm_gmtoff, 19800)  # the process's own zone did change
                for candidate in ('de_DE.UTF-8', 'fr_FR.UTF-8', 'en_US.utf8', 'en_US.UTF-8'):
                    try:
                        used = locale.setlocale(locale.LC_ALL, candidate)
                        break
                    except locale.Error:
                        continue
                again = rendered(note_document.build(composition(), sig))
        finally:
            locale.setlocale(locale.LC_ALL, saved_locale)
        self.assertEqual(time.localtime(0).tm_gmtoff, 0)  # override_settings put the process back on UTC
        self.assertIsNotNone(used, 'no other locale is installed on this host')
        with self.subTest(locale=used):
            self.assertEqual(again, baseline)


    def test_an_environment_date_does_not_change_the_bytes(self):
        # ReportLab reads SOURCE_DATE_EPOCH for its own timestamp and the PDF's /ID; the note's bytes never follow it
        sig = signature()
        baseline = rendered(note_document.build(composition(), sig))
        with mock.patch.dict(os.environ, {'SOURCE_DATE_EPOCH': '1234567890'}):
            again = rendered(note_document.build(composition(), sig))
        self.assertEqual(again, baseline)


class PrintZoneTests(RenderCase):
    def assert_no_utc(self, pdf, docx, text):
        for needle in ('UTC', '+00:00'):
            self.assertNotIn(needle, text)
            self.assertNotIn(needle, ' '.join(pdf_pages(pdf)))
            self.assertNotIn(needle, ' '.join(pdf_metadata(pdf).values()))
            for name, part in docx_parts(docx).items():
                self.assertNotIn(needle, part, name)

    def test_a_note_signed_on_a_winter_night_prints_14_jan_pst(self):
        document = note_document.build(composition(), signature(signed_at=WINTER))
        expected = f'Electronically signed by {NAME} on 14 Jan 2027 at 9:30 PM PST'
        self.assertEqual(document.signature_line, expected)
        pdf, docx, text = rendered(document)
        self.assertEqual(text.split('\n')[-1], expected)
        self.assertIn(expected, squeeze(' '.join(pdf_pages(pdf))))
        self.assertIn(expected, docx_read(docx)['body'])
        word = docx_read(docx)
        for footer in (word['footer'], word['first_footer']):
            self.assertIn('signed 14 Jan 2027.', footer[0])
        self.assertIn('signed 14 Jan 2027', pdf_pages(pdf)[0])
        self.assertEqual(pdf_metadata(pdf)['/CreationDate'], "D:20270114213000-08'00'")
        self.assert_no_utc(pdf, docx, text)

    def test_a_note_signed_on_a_summer_night_prints_14_jul_pdt(self):
        document = note_document.build(composition(), signature(signed_at=SUMMER))
        expected = f'Electronically signed by {NAME} on 14 Jul 2027 at 9:30 PM PDT'
        pdf, docx, text = rendered(document)
        self.assertEqual(text.split('\n')[-1], expected)
        self.assertIn(expected, squeeze(' '.join(pdf_pages(pdf))))
        self.assertIn(expected, docx_read(docx)['body'])
        self.assertIn('signed 14 Jul 2027.', docx_read(docx)['footer'][0])
        self.assertEqual(pdf_metadata(pdf)['/CreationDate'], "D:20270714213000-07'00'")
        self.assert_no_utc(pdf, docx, text)

    def test_the_stored_moment_is_utc_and_still_prints_pacific(self):
        # the database hands the sign view a UTC time: the print is the print zone's, never the value's own date
        stored = WINTER.astimezone(zoneinfo.ZoneInfo('UTC'))
        self.assertEqual((stored.day, stored.hour), (15, 5))
        text = note_text.render(note_document.build(composition(), signature(signed_at=stored)))
        self.assertTrue(text.endswith('on 14 Jan 2027 at 9:30 PM PST'))

    def test_with_the_zone_unavailable_nothing_is_built_or_rendered(self):
        sig = signature()
        made = note_document.build(composition(), sig)
        with override_settings(DICTATION_PRINT_TIME_ZONE='Synthetic/Nowhere'):
            with self.assertRaises(printzone.ZoneUnavailable):
                note_document.build(composition(), sig)
            for renderer in (note_pdf, note_docx, note_text):
                with self.subTest(renderer=renderer.VERSION), self.assertRaises(printzone.ZoneUnavailable):
                    renderer.render(made)
        refused = zoneinfo.ZoneInfoNotFoundError('synthetic: no zone data')
        with mock.patch.object(printzone.zoneinfo, 'ZoneInfo', side_effect=refused):
            with self.assertRaises(printzone.ZoneUnavailable):
                note_document.build(composition(), sig)
            for renderer in (note_pdf, note_docx, note_text):
                with self.subTest(renderer=renderer.VERSION, patched='zoneinfo'), \
                        self.assertRaises(printzone.ZoneUnavailable):
                    renderer.render(made)

    def test_a_document_whose_time_was_made_otherwise_is_refused(self):
        made = note_document.build(composition(), signature())
        utc_line = f'Electronically signed by {NAME} on 15 Jan 2027 at 5:30 AM UTC'
        for changed in (dataclasses.replace(made, signature_line=utc_line),
                        dataclasses.replace(made, signed_day='15 Jan 2027')):
            for renderer in (note_pdf, note_docx, note_text):
                with self.subTest(renderer=renderer.VERSION), self.assertRaises(note_document.NotPrintable):
                    renderer.render(changed)


class PatientTests(RenderCase):
    def long_note(self, **kwargs):
        sections = body() + long_sections(70, key='specimens', title='Specimens')
        return note_document.build(composition(sections=sections, **kwargs.pop('composition', {})),
                                   signature(**kwargs))

    def test_the_patient_prints_in_the_two_headers_and_nowhere_else(self):
        records = _Records()
        root = logging.getLogger()
        root.addHandler(records)
        try:
            document = self.long_note()
            pdf, docx, text = rendered(document)
        finally:
            root.removeHandler(records)
        pages = pdf_pages(pdf)
        self.assertGreaterEqual(len(pages), 3)  # several running headers
        self.assertEqual([page.count('ZZPATIENTZZ') for page in pages], [1] * len(pages))
        self.assertIn(f'Patient: {PATIENT}', pages[0])
        for page in pages[1:]:
            self.assertIn(f'Patient: {PATIENT} \u00b7 Date of birth: {BIRTH}', page)
        parts = docx_parts(docx)
        counts = {name: part.count('ZZPATIENTZZ') for name, part in parts.items()}
        self.assertEqual(counts.pop('word/document.xml'), 1)
        self.assertEqual(counts.pop('word/header2.xml'), 1)  # the running header, pages 2 onward
        self.assertEqual(set(counts.values()), {0})
        self.assertFalse([name for name in parts if 'ZZPATIENTZZ' in name or name.startswith('docProps/')])
        word = docx_read(docx)
        self.assertEqual(word['header'][0], f'Patient: {PATIENT} \u00b7 Date of birth: {BIRTH}')
        self.assertEqual(word['first_header'], [''])
        self.assertNotIn('ZZPATIENTZZ', text)
        self.assertNotIn(BIRTH, text)
        self.assertNotIn('ZZPATIENTZZ', ' '.join(pdf_metadata(pdf).values()))
        for fmt in ('pdf', 'docx'):
            self.assertNotIn('ZZPATIENTZZ', note_document.download_name(document, fmt))
        self.assertFalse([message for message in records.messages if 'ZZPATIENTZZ' in message or NAME in message])

    def test_an_edit_after_start_prints_the_edited_patient_in_every_header_and_the_started_one_nowhere(self):
        started = dict(ds.TYPED, patient='ZZSTARTEDZZ Patient', date_of_birth='1960-02-02')
        edited_name, edited_birth = 'ZZPATIENTZZ Edited', '3 Mar 1961'
        document = self.long_note(typed=started, composition={'patient': edited_name, 'birth': edited_birth})
        pdf, docx, text = rendered(document)
        pages = pdf_pages(pdf)
        self.assertGreaterEqual(len(pages), 3)
        self.assertIn(f'Patient: {edited_name}', pages[0])
        self.assertIn(f'Date of birth: {edited_birth}', pages[0])
        for page in pages[1:]:
            self.assertIn(f'Patient: {edited_name} \u00b7 Date of birth: {edited_birth}', page)
        parts = docx_parts(docx)
        self.assertIn(f'Patient: {edited_name}', parts['word/document.xml'])
        self.assertIn(f'Patient: {edited_name} \u00b7 Date of birth: {edited_birth}', parts['word/header2.xml'])
        everything = [text, ' '.join(pages), ' '.join(pdf_metadata(pdf).values()), *parts.values(), *parts]
        for value in ('ZZSTARTEDZZ', '1960-02-02', '2 Feb 1960', '1960'):
            self.assertFalse([where for where in everything if value in where], value)
        self.assertNotIn('ZZPATIENTZZ', text)
        self.assertNotIn(edited_birth, text)


class NamesTests(RenderCase):
    def test_the_letterhead_is_the_practice_name(self):
        sig = signature(practice='Synthetic Letterhead Practice of the Valley')
        document = note_document.build(composition(), sig)
        workspace = dm.Dictation.objects.get(pk=sig.dictation_id).workspace
        self.assertEqual(document.letterhead, workspace.name)
        pdf, docx, _ = rendered(document)
        self.assertIn(workspace.name, pdf_pages(pdf)[0])
        self.assertEqual(docx_read(docx)['body'][0], workspace.name)
        self.assertNotEqual(workspace.category.name, workspace.name)
        self.assertNotIn(workspace.category.name, ' '.join(pdf_pages(pdf)))

    def test_the_endoscopist_and_signature_lines_print_the_name_to_print_never_the_account_name(self):
        for case, username, display in (('display name empty', 'drsynthetic1', ''),
                                        ('display name the username', 'drsynthetic2', 'drsynthetic2')):
            with self.subTest(case):
                sig = signature(username=username, display_name=display)
                pdf, docx, text = rendered(note_document.build(composition(), sig))
                self.assertIn(f'Endoscopist: {NAME}', text.split('\n'))
                self.assertTrue(text.endswith(f'Electronically signed by {NAME} on 14 Jan 2027 at 9:30 PM PST'))
                pdf_text = squeeze(' '.join(pdf_pages(pdf)))
                self.assertIn(f'Endoscopist: {NAME}', pdf_text)
                self.assertIn(f'Electronically signed by {NAME} on', pdf_text)
                word = docx_read(docx)['body']
                self.assertIn(f'Endoscopist: {NAME}', word)
                self.assertEqual(word[-1], f'Electronically signed by {NAME} on 14 Jan 2027 at 9:30 PM PST')
                everything = [text, pdf_text, ' '.join(pdf_metadata(pdf).values()), *docx_parts(docx).values()]
                self.assertFalse([where for where in everything if username in where])

    def test_a_name_to_print_the_signature_cannot_print_is_refused(self):
        sig = signature(username='drsynthetic3')
        for name, why in (('drsynthetic3', 'the username'), ('DRSYNTHETIC3', 'the username in another case'),
                          ('Dr  Two Spaces', 'not normalised'), ('\u00a0Dr Leading', 'a leading no-break space'),
                          ('Dr Trailing ', 'a trailing space'), ('Dr \u202eReversed', 'U+202E'),
                          ('Dr Soft\u00adHyphen', 'U+00AD'), ('...', 'no letter or digit'), ('D' * 121, 'too long')):
            with self.subTest(why):
                sig.print_name = dm.PrintName(membership_id=sig.print_name.membership_id, name=name)
                with self.assertRaises(note_document.NotPrintable):
                    note_document.build(composition(endoscopist=name), sig)

    def test_an_endoscopist_line_that_is_not_the_name_to_print_is_refused(self):
        with self.assertRaises(note_document.NotPrintable):
            note_document.build(composition(endoscopist='Dr Someone Else'), signature())


class SectionTests(RenderCase):
    def assert_in_its_section(self, document, heading, needle):
        pdf, docx, text = rendered(document)
        self.assertTrue(self.section_of(text.split('\n'), heading, needle), 'the coding text')
        pdf_lines = [squeeze(part) for page in pdf_pages(pdf) for part in page.split('\n')]
        self.assertTrue(self.section_of(pdf_lines, heading, needle), 'the PDF')
        self.assertTrue(self.section_of(docx_read(docx)['body'], heading, needle), 'the Word file')

    def test_v1_d_26s_line_prints_in_the_sedation_section_of_all_three(self):
        document = note_document.build(composition(), signature())
        self.assert_in_its_section(document, 'SEDATION AND MONITORING', V1D26)

    def test_a_fixed_answer_line_and_not_documented_print_in_their_sections_of_all_three(self):
        document = note_document.build(composition(sections=body(sedation=NOT_DONE)), signature())
        self.assert_in_its_section(document, 'SEDATION AND MONITORING', NOT_DONE)
        self.assert_in_its_section(document, 'COMPLICATIONS', NOT_DOCUMENTED)
        self.assert_in_its_section(document, 'FINDINGS', 'Retrieval: not done.')

    def test_every_body_string_prints_in_order(self):
        document = note_document.build(composition(), signature())
        pdf, docx, text = rendered(document)
        pages = pdf_pages(pdf)
        self.assertEqual(len(pages), 1)
        strings = body_strings(document)
        self.assert_in_order(squeeze(pages[0]), [squeeze(text_) for text_ in strings])
        word = [paragraph.replace('\t', ' ') for paragraph in docx_read(docx)['body']]
        self.assert_in_order('\n'.join(word), strings)
        self.assertIn('1.\tIn the sigmoid colon', '\n'.join(docx_read(docx)['body']))

    def test_markup_in_a_sentence_is_printed_never_obeyed(self):
        sections = [section('findings', 'Findings', [sentence(MARKUP)], shape='numbered')]
        pdf, docx, text = rendered(note_document.build(composition(sections=sections), signature()))
        self.assertIn(f'1. {MARKUP}', text.split('\n'))
        self.assertIn(MARKUP, squeeze(' '.join(pdf_pages(pdf))))
        self.assertIn(f'1.\t{MARKUP}', docx_read(docx)['body'])
        self.assertIn('&lt;b&gt;not bold&lt;/b&gt; &amp; &lt;img src="x"&gt;', docx_parts(docx)['word/document.xml'])


class WordFileTests(RenderCase):
    def setUp(self):
        super().setUp()
        self.document = note_document.build(composition(), signature())
        self.data = note_docx.render(self.document)

    def test_the_house_word_gate_gives_the_same_bytes_and_removes_nothing(self):
        self.assertEqual(docx_package.safe_package(self.data), self.data)
        package, removed = docx_package._safe_package(self.data)  # the gate the house's SPEC 3.8 names (:363)
        self.assertEqual(package, self.data)
        self.assertEqual(removed, {'fields': 0, 'objects': 0, 'controls': 0, 'chunks': 0})
        self.assertEqual(note_docx.problems(self.data), [])

    def test_python_docx_reads_every_paragraph_back(self):
        word = docx_read(self.data)
        expected = [self.document.letterhead, self.document.title]
        expected += [item.printed for item in self.document.identity + self.document.header]
        for part in self.document.sections:
            expected.append(part.heading)
            for item in part.items:
                for index, paragraph in enumerate(item.paragraphs):
                    expected.append(f'{item.number}\t{paragraph.text}' if item.number and index == 0
                                    else paragraph.text)
        expected.append(self.document.signature_line)
        self.assertEqual(word['body'], expected)
        self.assertEqual(word['header'], list(self.document.running_header))
        self.assertEqual(word['footer'], word['first_footer'])
        self.assertEqual(word['footer'][:2], [
            f'Copy of note {self.document.reference} version 1, signed 14 Jan 2027. Changes to this file are not part '
            'of the signed note.', note_document.SYNTHETIC_LINE])

    def test_the_package_is_this_writers_stored_and_dated(self):
        with zipfile.ZipFile(io.BytesIO(self.data)) as archive:
            infos = archive.infolist()
        self.assertEqual(tuple(info.filename for info in infos), note_docx.PART_NAMES)
        self.assertEqual({(info.compress_type, info.date_time) for info in infos},
                         {(zipfile.ZIP_STORED, (1980, 1, 1, 0, 0, 0))})
        names = '\n'.join(note_docx.PART_NAMES)
        for absent in ('docProps', 'theme', 'numbering', 'fontTable'):
            self.assertNotIn(absent, names)

    def rebuilt(self, change=None, *, deflate=(), extra=None) -> bytes:
        """This file's parts written again as the writer writes them (CRCs right), one part changed by ``change``
        ({name: function of its bytes}), the parts named in ``deflate`` deflated, and ``extra`` (name, bytes) added."""
        out = io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(self.data)) as source, zipfile.ZipFile(out, 'w') as archive:
            for info in source.infolist():
                entry = zipfile.ZipInfo(info.filename, date_time=info.date_time)
                entry.compress_type = zipfile.ZIP_DEFLATED if info.filename in deflate else zipfile.ZIP_STORED
                data = source.read(info)
                archive.writestr(entry, (change or {}).get(info.filename, lambda raw: raw)(data))
            if extra:
                archive.writestr(zipfile.ZipInfo(extra[0], date_time=(1980, 1, 1, 0, 0, 0)), extra[1])
        return out.getvalue()

    def test_its_own_gate_finds_a_changed_file_and_never_raises(self):
        self.assertEqual(note_docx.problems(self.rebuilt()), [])  # the positive control: written again, the same
        document = 'word/document.xml'
        cases = {
            'a field other than PAGE and NUMPAGES': self.rebuilt({'word/footer2.xml': lambda raw: raw.replace(
                b' PAGE ', b' DATE ', 1)}),
            'a complex field': self.rebuilt({document: lambda raw: raw.replace(
                b'<w:body>', b'<w:body><w:p><w:r><w:fldChar w:fldCharType="begin"/></w:r></w:p>', 1)}),
            'a part not well formed': self.rebuilt({document: lambda raw: raw.replace(b'</w:body>', b'', 1)}),
            'a DTD': self.rebuilt({'word/styles.xml': lambda raw: raw.replace(
                b'?>\n', b'?>\n<!DOCTYPE w:styles [<!ENTITY x "y">]>', 1)}),
            'a part deflated': self.rebuilt(deflate=(document,)),
            'a part added': self.rebuilt(extra=('docProps/core.xml', b'<x/>')),
            # only the house Word gate sees these two: well formed, this writer's parts, no field
            'an external relationship (the house gate drops it)': self.rebuilt({
                'word/_rels/document.xml.rels': lambda raw: raw.replace(b'</Relationships>', (
                    b'<Relationship Id="rId9" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
                    b'relationships/hyperlink" Target="http://example.invalid/" TargetMode="External"/>'
                    b'</Relationships>'), 1)}),
            'a relationship not in the one form (the house gate refuses it)': self.rebuilt({
                'word/_rels/document.xml.rels': lambda raw: raw.replace(b'Id="rId1"', b'Id="rId1" Extra="1"', 1)}),
            'a CRC that does not match': self.data.replace(b'NoteBody', b'NoteBodx', 1),
            'truncated': self.data[:-30],
            'not bytes': 'a string',
        }
        for why, changed in cases.items():
            with self.subTest(why):
                self.assertNotEqual(note_docx.problems(changed), [])
        house = {why: note_docx.problems(cases[why]) for why in cases if '(the house gate' in why}
        self.assertEqual(house, {'an external relationship (the house gate drops it)': ['the house Word gate changes it'],
                                 'a relationship not in the one form (the house gate refuses it)': [
                                     'the house Word gate refuses it']})

    @override_settings(CONVERTER_SOCKET='', CONVERTER_REQUIRED=False)
    def test_the_house_converter_passes_it_whole_libreoffice_stubbed(self):
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        patcher = mock.patch.object(tempfile, 'tempdir', str(folder))
        patcher.start()
        self.addCleanup(patcher.stop)
        converted = b'%PDF-1.4\n% synthetic conversion, LibreOffice stubbed\n%%EOF\n'

        def echo(package, work):  # LibreOffice's place: a "PDF" carrying the package it was given
            return converted + package
        # the negative control first: a broken file never reaches the stub
        with self.assertRaises(fable_document.DocumentError):
            fable_document.convert_docx(self.data[:200], runner=echo)
        self.assertEqual(fable_document.convert_docx(self.data, runner=echo), converted + self.data)


class PagesTests(RenderCase):
    def test_a_note_of_31_pages_is_refused_and_one_of_30_renders(self):
        sig = signature()
        thirty = note_document.build(composition(sections=long_sections(REFUSED_ITEMS - 1)), sig)
        self.assertEqual(len(pdf_pages(note_pdf.render(thirty))), note_pdf.MAX_PAGES)
        refused = note_document.build(composition(sections=long_sections(REFUSED_ITEMS)), sig)
        with self.assertRaises(note_pdf.TooManyPages):
            note_pdf.render(refused)

    def test_no_renderer_has_a_preview_mode(self):
        for renderer in (note_pdf, note_docx, note_text):
            with self.subTest(renderer=renderer.VERSION):
                self.assertEqual(list(inspect.signature(renderer.render).parameters), ['document'])
        self.assertEqual(list(inspect.signature(note_document.build).parameters), ['composition', 'signature'])


class RefusalTests(RenderCase):
    def test_what_cannot_print_as_signed_is_refused(self):
        sig = signature()
        for text, why in (('A \u202ereversed\u202c number.', 'U+202E'), ('A zero\u200bwidth space.', 'U+200B'),
                          ('A soft\u00adhyphen.', 'U+00AD'), ('A\ttab.', 'a tab'), ('Two\nlines.', 'a line feed'),
                          ('Two\r\nlines.', 'CRLF'), ('Cafe\u0301.', 'NFD'), ('A trailing space. ', 'padded'),
                          ('A bell\x07.', 'a control character'), ('\u2800', 'no ink'),
                          ('A private \ue000 character.', 'a character the fonts cannot draw'), ('', 'empty')):
            with self.subTest(why):
                sections = [section('findings', 'Findings', [sentence(text)], shape='numbered')]
                with self.assertRaises(note_document.NotPrintable):
                    note_document.build(composition(sections=sections), sig)

    def test_right_to_left_letters_are_refused_never_printed_in_another_order(self):
        sig = signature()
        for text, why in (('The word \u05e9\u05dc\u05d5\u05dd was said.', 'Hebrew'),
                          ('The word \u0645\u0631\u062d\u0628\u0627 was said.', 'Arabic')):
            with self.subTest(why):
                sections = [section('findings', 'Findings', [sentence(text)], shape='numbered')]
                with self.assertRaises(note_document.NotPrintable):
                    note_document.build(composition(sections=sections), sig)
        # the Hebrew letters are drawable by the report fonts: the refusal is the right-to-left rule's own
        hebrew = 'The word \u05e9\u05dc\u05d5\u05dd was said.'
        self.assertEqual(note_document.printable_problem(hebrew),
                         'right-to-left text, which the PDF would show in another order')
        with self.assertRaises(note_document.NotPrintable):
            note_document.build(composition(patient='\u05e9\u05dc\u05d5\u05dd Synthetic'), sig)

    def test_a_practice_name_that_cannot_print_is_refused(self):
        for name, why in (('   ', 'blank'), ('Practice\u202e', 'U+202E')):
            with self.subTest(why):
                with self.assertRaises(note_document.NotPrintable):
                    note_document.build(composition(), signature(practice=name))

    def test_a_composition_of_another_shape_is_refused(self):
        sig = signature()
        good = composition()
        changes = {
            'identity lines swapped': {'identity_lines': list(reversed(good['identity_lines']))},
            'one identity line': {'identity_lines': good['identity_lines'][:1]},
            'an identity line among the header lines': {
                'header_lines': good['header_lines'] + [line('patient', 'Patient', PATIENT)]},
            'a header line twice': {'header_lines': good['header_lines'] + good['header_lines'][:1]},
            'no date of service': {'header_lines': good['header_lines'][1:]},
            'no section': {'sections': []},
            'an empty section': {'sections': [section('findings', 'Findings')]},
            'an empty item': {'sections': [{'key': 'a', 'title': 'A', 'shape': 'paragraphs', 'items': [{'blocks': []}]}]},
            'a block of no kind': {'sections': [section('a', 'A', [{'kind': 'wording', 'text': 'Normal.'}])]},
            'an organ shape': {'sections': [section('a', 'A', [sentence('Normal.')], shape='by_organ')]},
            'a section twice': {'sections': body()[:1] + body()[:1]},
            'a title too long': {'print_title': 'T' * 61},
            'not a mapping': None,
        }
        for why, change in changes.items():
            with self.subTest(why):
                with self.assertRaises(note_document.NotPrintable):
                    note_document.build({**good, **change} if change is not None else ['not', 'a', 'mapping'], sig)


class ShownTextTests(RenderCase):
    """note_text.shown_text, offered to lane N for N12 and to the page: the identity lines, then exactly the coding
    text's lines above its signature line."""

    def test_the_shown_text_is_the_identity_lines_and_the_coding_text_above_its_signature_line(self):
        made = composition()
        text = note_text.render(note_document.build(made, signature()))
        shown = note_text.shown_text(made)
        self.assertEqual(shown, '\n'.join([f'Patient: {PATIENT}', f'Date of birth: {BIRTH}'] + text.split('\n')[:-1]))
        self.assertIn('\n   Retrieval: not done.\n', shown)
        for absent in ('Electronically signed', 'PST', 'PDT', 'UTC'):
            self.assertNotIn(absent, shown)

    def test_the_shown_text_refuses_what_build_refuses(self):
        for change, why in (({'print_title': 'Colonoscopy\u202e Report'}, 'U+202E in the title'),
                            ({'identity_lines': composition()['identity_lines'][:1]}, 'one identity line'),
                            ({'sections': []}, 'no section')):
            with self.subTest(why), self.assertRaises(note_document.NotPrintable):
                note_text.shown_text({**composition(), **change})


class OneTextLayoutTests(RenderCase):
    """The sign repair (DICT-R-2, DICT-R-3): note_text.shown_lines is the shown text line by line, laid out by the
    _layout render prints, each body line naming the composition blocks it prints by note_document.runs - the one
    grouping rule - so lane N's review payload can carry the lines with their sentences' ids without a second layout;
    and a draft still holding a must-act item is laid out without the printable rule, never refused."""

    def test_the_shown_lines_are_the_shown_text_and_the_coding_text_above_its_signature_line(self):
        made = composition()
        lines = note_text.shown_lines(made)
        self.assertEqual('\n'.join(line.text for line in lines), note_text.shown_text(made))
        text = note_text.render(note_document.build(made, signature()))
        self.assertEqual([line.text for line in lines if line.kind != 'identity'], text.split('\n')[:-1])
        self.assertEqual([line.kind for line in lines[:8]],
                         ['identity', 'identity', 'title', 'header', 'header', 'header', 'header', 'blank'])
        findings = [line for line in lines if line.section == 3]
        self.assertEqual([(line.kind, line.item, line.blocks) for line in findings],
                         [('sentence', 0, (0, 1)), ('sentence', 1, (0,)), ('fixed', 1, (1,))])
        self.assertEqual(findings[2].text, '   Retrieval: not done.')
        self.assertEqual(next(line for line in lines if line.kind == 'heading' and line.key == 'findings').text,
                         'FINDINGS')

    def test_runs_is_the_one_grouping_rule(self):
        self.assertEqual(note_document.runs(['sentence', 'sentence', 'fixed', 'sentence', 'fixed', 'fixed']),
                         [('sentence', [0, 1]), ('fixed', [2]), ('sentence', [3]), ('fixed', [4]), ('fixed', [5])])

    def test_a_draft_with_a_must_act_item_is_laid_out_as_it_would_print_and_build_still_refuses_it(self):
        made = composition(patient='', sections=[section('findings', 'Findings', [sentence('A 1\u202e5 mm polyp.')],
                                                          shape='numbered')])
        with self.assertRaises(note_document.NotPrintable):
            note_text.shown_text(made)
        with self.assertRaises(note_document.NotPrintable):
            note_document.build(made, signature())
        lines = note_text.shown_lines(made, strict=False)
        self.assertEqual([line.text for line in lines][:2], ['Patient: ', f'Date of birth: {BIRTH}'])
        self.assertIn('1. A 1\u202e5 mm polyp.', [line.text for line in lines])
        empty = note_text.shown_lines({**composition(), 'sections': []}, strict=False)
        self.assertEqual([line.kind for line in empty], ['identity', 'identity', 'title', 'header', 'header', 'header',
                                                          'header', 'blank'])
        with self.assertRaises(note_document.NotPrintable):
            note_text.shown_text({**composition(), 'sections': []})
        for change in ({'identity_lines': composition()['identity_lines'][:1]},
                       {'sections': [section('findings', 'Findings', [sentence('A polyp.')], shape='by_organ')]}):
            with self.subTest(change=sorted(change)), self.assertRaises(note_document.NotPrintable):
                note_text.shown_lines({**composition(), **change}, strict=False)  # the structure is never relaxed


class GoldenTests(RenderCase):
    maxDiff = None

    def golden_document(self):
        return note_document.build(composition(), signature(username='drgolden', display_name=''))

    def test_the_golden_note_is_rendered_as_pinned(self):
        document = self.golden_document()
        pdf, docx, text = rendered(document)
        # content first, so a golden value can never be recorded from a wrong render
        self.assertEqual(text, GOLDEN_TEXT)
        self.assertEqual(note_docx.problems(docx), [])
        self.assertEqual(docx_read(docx)['body'][-1], GOLDEN_TEXT.split('\n')[-1])
        self.assert_in_order(squeeze(pdf_pages(pdf)[0]), [squeeze(text_) for text_ in body_strings(document)])
        measured = {
            note_document.VERSION: hashlib.sha256(repr(document).encode('utf-8')).hexdigest(),
            note_pdf.VERSION: hashlib.sha256(pdf).hexdigest(),
            note_docx.VERSION: hashlib.sha256(docx).hexdigest(),
            note_text.VERSION: hashlib.sha256(text.encode('utf-8')).hexdigest(),
        }
        self.assertEqual(measured, {version: GOLDEN[version] for version in measured})

    def test_the_4_2_golden_note_is_4_2s_bytes_under_version_3(self):
        """Lane B's table sections (BUILD-PLAN T5) named every rendering version 2, and release 4.5's bold runs (the
        lead's D958) name the note document, the PDF and the Word file version 3 - the coding text, which never prints a
        bold run, stays version 2. A note without a table prints as release 4.2 printed it: each rendering whose bytes do
        not name its version gives 4.2's bytes, and the note document's repr is 4.2's but for its version name."""
        versions = (note_document.VERSION, note_pdf.VERSION, note_docx.VERSION, note_text.VERSION)
        self.assertEqual(versions, ('note-document@3', 'note-pdf@3', 'note-docx@3', 'note-text@2'))
        for name in UNNAMED:
            with self.subTest(name):
                self.assertEqual(GOLDEN[f'{name}@2'], GOLDEN[f'{name}@1'])  # nothing moved for a note without a table
        for name in ('note-pdf', 'note-docx'):
            with self.subTest(name):
                self.assertEqual(GOLDEN[f'{name}@3'], GOLDEN[f'{name}@1'])  # nor for one without a bold run
        document = self.golden_document()
        pdf, docx, text = rendered(document)
        self.assertEqual((hashlib.sha256(pdf).hexdigest(), hashlib.sha256(docx).hexdigest(),
                          hashlib.sha256(text.encode('utf-8')).hexdigest()),
                         (GOLDEN['note-pdf@1'], GOLDEN['note-docx@1'], GOLDEN['note-text@1']))
        named = repr(document)
        self.assertEqual(named.count("version='note-document@3'"), 1)
        for earlier in ('note-document@1', 'note-document@2'):
            self.assertEqual(hashlib.sha256(named.replace("version='note-document@3'", f"version='{earlier}'")
                                            .encode('utf-8')).hexdigest(), GOLDEN[earlier])
        self.assertEqual(hashlib.sha256(named.encode('utf-8')).hexdigest(), GOLDEN['note-document@3'])


# === table sections (lane B's B1; BUILD-PLAN 3.8 and T5; the lead's D777) ===========================================
# A table section prints its heading, its table - the column titles, then each row - and then its items. The coding text
# prints each row as its one line (note_document.printed_row); the PDF and the Word file draw a real table whose cells
# are exactly that line's words: what each holds is read back here (python-docx's document.tables, the PDF's text).

def row_marks(count):
    """The first and the last mark letters of a row's cells, column by column (marked)."""
    return [(first, last) for first, last in zip('abcde', 'zyxwv')][:count]


def marked(count, columns):
    """``count`` rows of one cell per column of ``columns``, each cell's first and last words its row's marks ('R0007a'
    ... 'R0007z'), every cell wrapping onto two or more lines."""
    return [[cell(key, f'R{k:04d}{first} segment of the vein measured standing at the proximal thigh R{k:04d}{last}')
             for (key, _), (first, last) in zip(columns, row_marks(len(columns)))] for k in range(1, count + 1)]


class TableCase(RenderCase):
    maxDiff = None

    def table_document(self, sections=None, **kwargs):
        return note_document.build(composition(title=TABLE_TITLE, sections=table_body() if sections is None else sections),
                                   signature(**kwargs))


class TableNoteTests(TableCase):
    def test_the_house_word_gate_gives_a_table_files_bytes_back_and_removes_nothing(self):
        """Proved before a table is relied on (BUILD-PLAN 9, "not verified by reading"): a Word part holding a w:tbl
        passes the house gate byte for byte with nothing removed, and the writer's own gate finds nothing."""
        data = note_docx.render(self.table_document())
        self.assertIn('<w:tbl>', docx_parts(data)['word/document.xml'])
        self.assertEqual(docx_package.safe_package(data), data)
        package, removed = docx_package._safe_package(data)
        self.assertEqual(package, data)
        self.assertEqual(removed, {'fields': 0, 'objects': 0, 'controls': 0, 'chunks': 0})
        self.assertEqual(note_docx.problems(data), [])

    def test_the_golden_table_note_is_rendered_as_pinned(self):
        made, sig = composition(title=TABLE_TITLE, sections=table_body()), signature(username='drgolden',
                                                                                    display_name='')
        document = note_document.build(made, sig)
        pdf, docx, text = rendered(document)
        # content first, so a golden value can never be recorded from a wrong render
        self.assertEqual(text, GOLDEN_TABLE_TEXT)
        tables = [part for part in document.sections if isinstance(part, note_document.TableSection)]
        self.assertEqual([[list(part.columns)] + [list(row.cells) for row in part.rows] for part in tables],
                         GOLDEN_TABLES)
        lines = GOLDEN_TABLE_TEXT.split('\n')
        self.assertEqual([row.text for part in tables for row in part.rows], lines[10:13] + lines[17:18])
        # the Word file: python-docx reads the body back in order - each table where its section prints it, its header
        # row the column titles and every cell its row's text ('' an empty cell) - and its own gate finds nothing
        self.assertEqual(docx_body(docx), [PRACTICE, TABLE_TITLE, f'Patient: {PATIENT}', f'Date of birth: {BIRTH}']
                         + lines[1:5] + ['STUDY', 'Venous duplex of the right leg for reflux.', 'SUPERFICIAL VEINS',
                                         GOLDEN_TABLES[0], 'The small saphenous vein is not dilated.',
                                         'Reflux times: not applicable.', 'PERFORATOR VEINS', GOLDEN_TABLES[1],
                                         'IMPRESSION', '1.\tReflux in the great saphenous vein.', lines[-1]])
        self.assertEqual(note_docx.problems(docx), [])
        self.assertIn('&lt;b&gt;not bold&lt;/b&gt; &amp; &lt;img src="x"&gt;', docx_parts(docx)['word/document.xml'])
        # the PDF: one page, its text holding every string the body prints in order - each table's titles, then each
        # row's cells - in the report's own fonts only (never ReportLab's default face)
        pages = pdf_pages(pdf)
        self.assertEqual(len(pages), 1)
        self.assert_in_order(squeeze(pages[0]), [squeeze(each) for each in table_strings(document)])
        self.assertIn(TABLE_MARKUP, squeeze(pages[0]))
        self.assertFalse([font for font in pdf_fonts(pdf) if 'Helvetica' in font], pdf_fonts(pdf))
        # thin rules, no fill: the pages stroke lines no wider than the PDF's own 0.6 point rules and fill nothing
        operations = pdf_operations(pdf)
        self.assertIn('S', [operator for operator, _ in operations])
        self.assertFalse([operator for operator, _ in operations if operator in ('f', 'F', 'f*', 'B', 'B*', 'b', 'b*')])
        self.assertLessEqual(max(float(operands[0]) for operator, operands in operations if operator == 'w'), 0.6)
        # the same note gives the same bytes again
        self.assertEqual(rendered(note_document.build(made, sig)), (pdf, docx, text))
        measured = {
            note_document.VERSION: hashlib.sha256(repr(document).encode('utf-8')).hexdigest(),
            note_pdf.VERSION: hashlib.sha256(pdf).hexdigest(),
            note_docx.VERSION: hashlib.sha256(docx).hexdigest(),
            note_text.VERSION: hashlib.sha256(text.encode('utf-8')).hexdigest(),
        }
        self.assertEqual(measured, {version: GOLDEN_TABLE[version] for version in measured})

    def test_an_unmarked_table_note_gives_version_2s_bytes(self):
        """Release 4.5's bold runs (the lead's D958) move no byte of a table note none of whose cells prints one: its
        PDF, Word file and coding text are the version 2 values recorded before version 3 existed, and its rows hold no
        run (strong ()). Only the note document's repr moves - its version name and each row's empty `strong`."""
        document = note_document.build(composition(title=TABLE_TITLE, sections=table_body()),
                                       signature(username='drgolden', display_name=''))
        pdf, docx, text = rendered(document)
        self.assertEqual((hashlib.sha256(pdf).hexdigest(), hashlib.sha256(docx).hexdigest(),
                          hashlib.sha256(text.encode('utf-8')).hexdigest()),
                         (GOLDEN_TABLE['note-pdf@2'], GOLDEN_TABLE['note-docx@2'], GOLDEN_TABLE['note-text@2']))
        rows = [row for part in document.sections if isinstance(part, note_document.TableSection) for row in part.rows]
        self.assertTrue(rows)
        self.assertEqual({row.strong for row in rows}, {()})
        self.assertFalse(any(note_document.rule_above(row) for row in rows))
        named = repr(document)
        self.assertEqual(named.count("version='note-document@3'"), 1)
        self.assertEqual(named.count('strong=()'), len(rows))
        self.assertEqual(hashlib.sha256(named.replace("version='note-document@3'", "version='note-document@2'")
                                        .replace(', strong=()', '').encode('utf-8')).hexdigest(),
                         GOLDEN_TABLE['note-document@2'])

    def test_the_word_table_is_fixed_as_wide_as_the_text_its_titles_repeated_ruled_and_unfilled(self):
        from xml.etree import ElementTree
        parts = docx_parts(note_docx.render(self.table_document()))
        w = f'{{{note_docx.W}}}'
        names = {'w': note_docx.W}
        tables = ElementTree.fromstring(parts['word/document.xml']).findall('.//w:tbl', names)
        self.assertEqual(len(tables), 2)
        page = 12240 - 2 * 1080  # the section's page width less its two margins (w:pgSz, w:pgMar), in twips
        for table in tables:
            props = table.find('w:tblPr', names)
            # in the schema's order (CT_TblPr): its width, its rules, its layout, its cells' margins
            self.assertEqual([child.tag[len(w):] for child in props], ['tblW', 'tblBorders', 'tblLayout', 'tblCellMar'])
            width = props.find('w:tblW', names)
            self.assertEqual((width.get(w + 'w'), width.get(w + 'type')), ('5000', 'pct'))  # all the text's width
            self.assertEqual(props.find('w:tblLayout', names).get(w + 'type'), 'fixed')
            rules = [(child.tag[len(w):], child.get(w + 'val'), child.get(w + 'sz'))
                     for child in props.find('w:tblBorders', names)]
            self.assertEqual(rules, [('top', 'single', '4'), ('left', 'nil', None), ('bottom', 'single', '4'),
                                     ('right', 'nil', None), ('insideH', 'single', '4'), ('insideV', 'single', '4')])
            grid = [int(column.get(w + 'w')) for column in table.findall('w:tblGrid/w:gridCol', names)]
            self.assertEqual((grid, sum(grid)), ([page // 3] * 3, page))
            rows = table.findall('w:tr', names)
            # the header row alone repeats on each page; no row is kept from breaking across pages (risk 8)
            self.assertEqual([row.find('w:trPr/w:tblHeader', names) is not None for row in rows],
                             [True] + [False] * (len(rows) - 1))
            self.assertIsNone(table.find('.//w:cantSplit', names))
            for number, row in enumerate(rows):
                cells = row.findall('w:tc', names)
                self.assertEqual([int(each.find('w:tcPr/w:tcW', names).get(w + 'w')) for each in cells], grid)
                for each in cells:
                    paragraphs = each.findall('w:p', names)
                    self.assertEqual(len(paragraphs), 1)  # one paragraph a cell, an empty cell an empty one
                    style = paragraphs[0].find('w:pPr/w:pStyle', names).get(w + 'val')
                    self.assertEqual(style, 'NoteColumn' if number == 0 else 'NoteCell')
        superficial = tables[0].findall('w:tr', names)
        empty = [superficial[2].findall('w:tc', names)[1], superficial[3].findall('w:tc', names)[2]]
        self.assertEqual([each.findall('.//w:r', names) for each in empty], [[], []])
        for name in ('word/document.xml', 'word/styles.xml'):
            self.assertNotIn('w:shd', parts[name])  # no fill
        self.assertIn('w:styleId="NoteColumn"', parts['word/styles.xml'])
        self.assertIn('w:styleId="NoteCell"', parts['word/styles.xml'])

    def test_a_table_section_holding_no_row_prints_its_items_alone_and_draws_no_table(self):
        """A required table he answered by Type it holds his sentence and no row (BUILD-PLAN 3.5): every rendering
        prints its heading and that sentence, as the coding text does; no file draws an empty table."""
        document = self.table_document(one_table([], [sentence('Not examined.')]))
        pdf, docx, text = rendered(document)
        self.assertEqual(text.split('\n')[6:9], ['SUPERFICIAL VEINS', 'Not examined.', ''])
        self.assertNotIn('Vein and segment', ' '.join(pdf_pages(pdf)))
        self.assert_in_order(squeeze(pdf_pages(pdf)[0]), ['SUPERFICIAL VEINS', 'Not examined.'])
        parts = docx_parts(docx)
        self.assertNotIn('<w:tbl>', parts['word/document.xml'])
        self.assertNotIn('NoteCell', parts['word/styles.xml'])
        self.assertEqual(docx_body(docx)[8:10], ['SUPERFICIAL VEINS', 'Not examined.'])


class TablePagesTests(TableCase):
    def assert_titles_atop_each_page(self, pages, title):
        """Each page prints the column titles once, before any row of it (the header row repeated, never drawn again
        under rows on the same page)."""
        import re
        for index, page in enumerate(pages):
            with self.subTest(page=index + 1):
                self.assertEqual(page.count(title), 1)
                first = re.search(r'\bR[0-9]{4}[a-e]\b|\bSegment [0-9]+\b|\bw[0-9]{4}\b', page)
                self.assertIsNotNone(first)
                self.assertLess(page.index(title), first.start())

    def test_a_long_table_repeats_its_titles_atop_each_page_and_moves_a_row_that_fits_a_page_whole_to_the_next(self):
        import re
        extra = (('site', 'Site'), ('note', 'Note'))
        for columns in (SUPERFICIAL[:2], SUPERFICIAL, SUPERFICIAL + extra[:1], SUPERFICIAL + extra):
            with self.subTest(columns=len(columns)):
                count = 80 // len(columns) + 20
                pdf = note_pdf.render(self.table_document(one_table(marked(count, columns), columns=columns)))
                pages = pdf_pages(pdf)
                self.assertGreater(len(pages), 2)
                self.assert_titles_atop_each_page(pages, columns[0][1])
                where = {}
                for index, page in enumerate(pages):
                    for number, letter in re.findall(r'\bR([0-9]{4})([a-z])\b', page):
                        where.setdefault((int(number), letter), []).append(index)
                for k in range(1, count + 1):
                    places = [where.get((k, letter), []) for pair in row_marks(len(columns)) for letter in pair]
                    self.assertEqual([len(place) for place in places], [1] * len(places), k)  # each mark printed once
                    self.assertEqual(len({place[0] for place in places}), 1, k)  # the row whole, on one page

    def test_a_row_taller_than_a_page_prints_across_pages_every_word_once_in_order_and_never_raises(self):
        """BUILD-PLAN 3.8 and risk 8: a row too tall for one page never makes Sign fail - the sign view makes exactly
        build, note_pdf.render, note_docx.render and note_text.render (views_note._sign). Measured on ReportLab 4.5.1
        (BUILD-LOG, S3): a table row taller than its frame raises LayoutError unless the table splits within the row, and
        ReportLab's own splitInRow then draws the column titles a second time on a page where rows came before it. So
        note_pdf's table moves a row that fits a page whole to the next page, and splits within a row only one that
        cannot fit a page: here the tall row, after three that fit, starts on page 2 and runs on, the titles atop each
        page."""
        words = [f'w{n:04d}' for n in range(1, 1201)]
        tall = ' '.join(words)
        rows = short_rows(5)
        rows.insert(3, [cell('vein', tall), cell('diameter', 'five millimeters'), cell('reflux', 'no reflux.')])
        document = self.table_document(one_table(rows))
        pdf, docx, text = rendered(document)  # never raises
        pages = pdf_pages(pdf)
        self.assertGreater(len(pages), 4)
        joined = squeeze(' '.join(pages))
        at = 0
        for word in words:  # every word of the tall cell, once, in its order
            found = joined.find(word, at)
            self.assertNotEqual(found, -1, word)
            at = found + len(word)
        self.assertEqual({joined.count(word) for word in words}, {1})
        self.assertEqual((joined.count('five millimeters'), joined.count('Segment 4')), (1, 1))
        self.assert_titles_atop_each_page(pages, 'Vein and segment')
        self.assertEqual([index for index, page in enumerate(pages) if 'w0001' in page], [1])  # a page of its own
        self.assertIn('Segment 3', pages[0])
        self.assertIn('Segment 5', pages[-1])
        # the Word file holds the cell whole (Word breaks the row across pages itself); the text, the row's one line
        self.assertEqual(note_docx.problems(docx), [])
        self.assertIn(tall, [each for part in docx_body(docx) if isinstance(part, list) for row in part for each in row])
        self.assertIn(f'Vein and segment: {tall}; Diameter: five millimeters; Reflux: no reflux.', text.split('\n'))

    def test_a_long_tables_rules_close_it_on_each_page_and_never_box_its_sides(self):
        """Thin rules, no fill (BUILD-PLAN 3.8), read from what each page draws: above and below the column titles,
        between its rows and below the last row - or the last part of a row - on each page the table runs on (no page
        ends on an open row), and between its columns, never at its sides; for a table split between rows, and for one
        whose row taller than a page is split within it, where ReportLab adds no rule of its own (its _splitLineCmds
        closes a split between rows only). The page's own rules beside it: page 1's two under the letterhead and the
        header lines, a later page's under its running header, and every page's footer rule."""
        import re
        widths = note_document.column_widths(int(note_pdf.CONTENT_WIDTH), len(SUPERFICIAL))
        inner = {round(note_pdf.MARGIN + sum(widths[:k]), 1) for k in range(1, len(widths))}
        tall = short_rows(5)
        tall.insert(3, [cell('vein', ' '.join(f'w{n:04d}' for n in range(1, 1201))), cell('diameter', 'five millimeters'),
                        cell('reflux', 'no reflux.')])
        for case, rows in (('between rows', marked(30, SUPERFICIAL)), ('within a row', tall)):
            pdf = note_pdf.render(self.table_document(one_table(rows)))
            pages, rules = pdf_pages(pdf), pdf_rules(pdf)
            self.assertGreater(len(pages), 2)
            for index, (page, (horizontal, vertical)) in enumerate(zip(pages, rules)):
                with self.subTest(case, page=index + 1):
                    # the rows, or parts of a row, the page holds
                    parts = len(set(re.findall(r'\bR([0-9]{4})a\b|\b(Segment [0-9]+)\b', page))) + bool(
                        re.search(r'\bw[0-9]{4}\b', page))
                    self.assertGreater(parts, 0)
                    self.assertEqual(len(horizontal), parts + 2 + (3 if index == 0 else 2))
                    self.assertEqual(vertical, inner)

    def test_a_table_near_the_foot_of_a_page_starts_on_the_next_its_heading_titles_and_first_row_together(self):
        """A table whose heading, column titles and first row do not fit the rest of a page starts on the next (its
        first row never split across pages when it fits one); one whose rows fit keeps them where they fall."""
        import re
        moved = 0
        for filler in range(0, 14):
            with self.subTest(filler=filler):
                sections = (long_sections(filler) if filler else []) + one_table(marked(6, SUPERFICIAL))
                pages = pdf_pages(note_pdf.render(self.table_document(sections)))
                at = {needle: [index for index, page in enumerate(pages) if needle in page]
                      for needle in ('SUPERFICIAL VEINS', 'Vein and segment', 'R0001a', 'R0001z')}
                self.assertEqual(len(at['SUPERFICIAL VEINS']), 1)
                self.assertEqual(at['Vein and segment'][0], at['SUPERFICIAL VEINS'][0])
                self.assertEqual(at['R0001a'], at['SUPERFICIAL VEINS'])
                self.assertEqual(at['R0001z'], at['SUPERFICIAL VEINS'])
                self.assert_titles_atop_each_page([page for page in pages if re.search(r'\bR[0-9]{4}a\b', page)],
                                                  'Vein and segment')
                for k in range(1, 7):
                    places = {index for index, page in enumerate(pages) for letter in 'abcxyz'
                              if f'R{k:04d}{letter}' in page}
                    self.assertEqual(len(places), 1, k)
                fillers = [index for index, page in enumerate(pages) if 'retrieved for pathology.' in page]
                moved += bool(fillers) and at['SUPERFICIAL VEINS'][0] > max(fillers)
        self.assertGreater(moved, 0)  # the rule was met: some filler left too little room

    def test_one_rule_shares_a_tables_width_among_its_columns_in_whole_units(self):
        """note_document.column_widths, both files' one rule: whole units (a PDF point, a Word twip), an equal share each,
        the last column taking what is left - never a fraction over the table's width."""
        for total in (int(note_pdf.CONTENT_WIDTH), note_docx.TABLE_TWIPS):
            for count in range(1, 8):
                with self.subTest(total=total, count=count):
                    widths = note_document.column_widths(total, count)
                    self.assertEqual((len(widths), sum(widths)), (count, total))
                    self.assertTrue(all(type(width) is int and width > 0 for width in widths))
                    self.assertEqual(set(widths[:-1]) | {widths[0]}, {total // count})
                    self.assertLess(widths[-1] - widths[0], count)
        self.assertEqual(note_document.column_widths(504, 5), [100, 100, 100, 100, 104])
        self.assertEqual((int(note_pdf.CONTENT_WIDTH), note_docx.TABLE_TWIPS), (504, 10080))

    def test_a_table_note_of_31_pages_is_refused_and_one_of_30_renders(self):
        sig = signature()
        thirty = note_document.build(composition(title=TABLE_TITLE, sections=one_table(short_rows(REFUSED_ROWS - 1))),
                                     sig)
        self.assertEqual(len(pdf_pages(note_pdf.render(thirty))), note_pdf.MAX_PAGES)
        refused = note_document.build(composition(title=TABLE_TITLE, sections=one_table(short_rows(REFUSED_ROWS))), sig)
        with self.assertRaises(note_pdf.TooManyPages):
            note_pdf.render(refused)


class TableRefusalTests(TableCase):
    def test_a_table_composed_so_it_cannot_print_as_signed_is_refused_at_build(self):
        """Lane R's reading of a table (its strict rule, as build applies it): each refused with its own reason, nothing
        made - and the control, the same body composed right, builds."""
        sig = signature()

        def changed(function):
            sections = table_body()
            function(sections[1])
            return sections
        cases = {
            'a table without columns': (changed(lambda table: table.pop('columns')),
                                        "a table's columns are not named, or one is named twice"),
            'a row wider than its columns': (
                changed(lambda table: table['items'][0]['blocks'].append(cell('site', 'at the groin'))),
                "a row's block is not a sentence under one of its table's columns"),
            'a cell with two spaces': (changed(lambda table: table['items'][0]['blocks'][1].update(
                text='six  millimeters')), 'a cell: white space the PDF would print as one space'),
            'a cell with a tab': (changed(lambda table: table['items'][0]['blocks'][1].update(text='six\tmillimeters')),
                                  "a cell: changed by the PDF's filter"),
            'a cell of no words': (changed(lambda table: table['items'][0]['blocks'][1].update(text='')),
                                   'a cell: blank, or white space at an end'),
            'a column title that cannot print': (changed(lambda table: table['columns'][1].update(title='Diameter ')),
                                                 'a column title: blank, or white space at an end'),
        }
        for why, (sections, reason) in cases.items():
            with self.subTest(why):
                with self.assertRaises(note_document.NotPrintable) as caught:
                    note_document.build(composition(title=TABLE_TITLE, sections=sections), sig)
                self.assertEqual(caught.exception.reason, reason)
        self.assertTrue(any(isinstance(part, note_document.TableSection) for part in note_document.build(
            composition(title=TABLE_TITLE, sections=table_body()), sig).sections))

    def test_a_table_document_made_otherwise_is_refused_by_every_renderer(self):
        """Each renderer checks its document again (note_document.verified): a table's row is a Row of one cell per
        column whose line is printed_row's of its titles and cells - so the files, which draw the cells under the
        titles, can never print another row than the text prints - and every title, every cell that is not empty and
        every row line passes the printable rule. Each case below breaks one of these and nothing else."""
        made = self.table_document()
        index = next(number for number, part in enumerate(made.sections)
                     if isinstance(part, note_document.TableSection))
        table = made.sections[index]
        first = table.rows[0]

        def with_table(**changes):
            sections = list(made.sections)
            sections[index] = dataclasses.replace(table, **changes)
            return dataclasses.replace(made, sections=tuple(sections))

        def with_first(row):
            return with_table(rows=(row,) + table.rows[1:])

        def consistent(cells, columns=table.columns):
            return note_document.Row(cells=tuple(cells), text=note_document.printed_row(zip(columns, cells)))
        retitled = ('Vein and segment', 'Diameter ', 'Reflux')
        cases = {
            'a row that is not a Row': with_first(tuple(first.cells)),
            'a row whose cells are not a tuple': with_first(note_document.Row(cells=None, text=first.text)),
            'a row wider than its columns': with_first(dataclasses.replace(first, cells=first.cells + ('at the groin',))),
            'a row narrower than its columns': with_first(consistent(first.cells[:2])),
            'a table without columns': with_table(columns=()),
            'a row line other than its cells': with_first(dataclasses.replace(first, text=first.text.replace('six',
                                                                                                            'seven'))),
            'a row line by another rule': with_first(dataclasses.replace(first, text=' | '.join(first.cells))),
            'a cell with white space at its end': with_first(consistent((first.cells[0] + ' ',) + first.cells[1:])),
            'an empty cell that is not text': with_first(consistent((first.cells[0], None, first.cells[2]))),
            'a column title with white space at its end': with_table(
                columns=retitled, rows=tuple(consistent(row.cells, retitled) for row in table.rows)),
            'a row of no cell': with_first(consistent(('', '', ''))),
        }
        for renderer in (note_pdf, note_docx, note_text):  # the control: the document as built renders
            renderer.render(made)
        for why, changed in cases.items():
            for renderer in (note_pdf, note_docx, note_text):
                with self.subTest(why, renderer=renderer.VERSION), self.assertRaises(note_document.NotPrintable):
                    renderer.render(changed)


# === bold runs and the side emphasis (version 3: release 4.5, the lead's D958) =========================================
# A row's cell may print a run of its own words bold (note_document's STRONG): lane N names it as a block's 'strong',
# [i, j], its words i to j. The words never change and none moves; the coding text, every row line and the shown text are
# the plain words; the PDF draws the run in the semibold face and the Word file as a bold run; a row whose first cell
# opens with a run (a leg said on its own) has a heavier rule above it. What is signed holds the runs (note_text.digest).

def marked_cell(column, text, strong):
    return dict(cell(column, text), strong=list(strong))


def plain_of(sections):
    """``sections`` with every bold run taken off: the same words, as a release 4.4 composition would hold them."""
    out = []
    for part in sections:
        made = dict(part, items=[dict(item, blocks=[{key: value for key, value in block.items() if key != 'strong'}
                                                    for block in item['blocks']]) for item in part['items']])
        out.append(made)
    return out


def marked_body():
    """The golden marked table note's body: the superficial table's rows - each leg's first row opening with the leg
    said on its own, bold (its first cell's run [0, 1]: the heavier rule above it), its value cells' findings bold with
    their limiters ('no', 'about', 'less than', 'up to', 'with Valsalva') inside the run, one value cell plain and one row
    with no run - then a sentence said there; a second table; a numbered section."""
    return [
        section('study', 'Study', [sentence('Venous duplex of both legs for reflux.')]),
        table_section('superficial', 'Superficial veins', SUPERFICIAL, [
            [marked_cell('vein', 'Left leg. great saphenous vein at the junction', (0, 1)),
             marked_cell('diameter', 'it is 6.4 mm', (2, 3)),
             marked_cell('reflux', 'with no reflux beyond 0.5 seconds', (1, 5))],
            [cell('vein', 'mid thigh'), marked_cell('diameter', 'about 5 mm', (0, 2)),
             cell('reflux', 'with reflux of 2.1 seconds')],
            [cell('vein', 'below the knee'), cell('diameter', 'four millimeters'), cell('reflux', 'no reflux')],
            [marked_cell('vein', 'Right leg. great saphenous vein at the junction', (0, 1)),
             marked_cell('diameter', 'less than 4 mm', (0, 3)),
             marked_cell('reflux', 'up to 3 seconds with Valsalva', (0, 5))]],
            [sentence('The small saphenous vein is not dilated.')]),
        table_section('perforators', 'Perforator veins', PERFORATORS, [
            [cell('perforator', 'Perforator at the mid calf'), marked_cell('diameter', 'three millimeters', (0, 1)),
             cell('reflux', 'no reflux')]]),
        section('impression', 'Impression', [sentence('Reflux in the great saphenous vein.')], shape='numbered'),
    ]


# The bold words of the golden marked note, table by table, row by row, column by column ('' a cell with no run)
MARKED_BOLD = [
    [['Left leg.', '6.4 mm', 'no reflux beyond 0.5 seconds'], ['', 'about 5 mm', ''], ['', '', ''],
     ['Right leg.', 'less than 4 mm', 'up to 3 seconds with Valsalva']],
    [['', 'three millimeters', '']],
]
# Golden sha256 values of the golden marked table note (marked_body), recorded on this tree with reportlab 4.5.1 and the
# report fonts only after test_the_golden_marked_table_note_is_rendered_as_pinned's content checks passed on the same
# bytes (the module's rule for GOLDEN); its coding text is the unmarked note's, note-text@2, and pinned as that
GOLDEN_MARKED = {
    'note-document@3': 'ca38a98525f7e6d2af9d2f130ab43a14711101a5c1403fa0047d1b82ed4259c2',
    'note-pdf@3': '9b29e6a9a1bdd875d65cb01a2627b8363e0d0fa5046f560fd0492a134d725b23',
    'note-docx@3': '2fac046bfec6cd8b6aad0a4dd0eb34e9d7a45bcc7b9e8e14ed55bb8bbca461db',
}


def pdf_rule_widths(data) -> list:
    """Each page's rules across the whole column of text with the width each is stroked at: [[(y, width), ...], ...],
    read from the page's drawing operators (w, m and l under q, Q and cm), each rounded to a tenth of a point."""
    from pypdf import PdfReader
    from pypdf.generic import ContentStream
    reader = PdfReader(io.BytesIO(data))
    left, right = note_pdf.MARGIN, note_pdf.MARGIN + note_pdf.CONTENT_WIDTH

    def place(matrix, x, y):
        a, b, c, d, e, f = matrix
        return round(a * x + c * y + e, 1), round(b * x + d * y + f, 1)
    out = []
    for page in reader.pages:
        matrix, saved, start, width, found = (1, 0, 0, 1, 0, 0), [], None, 1.0, []
        for operands, operator in ContentStream(page.get_contents(), reader).operations:
            if operator == b'q':
                saved.append((matrix, width))
            elif operator == b'Q':
                matrix, width = saved.pop()
            elif operator == b'w':
                width = float(operands[0])
            elif operator == b'cm':
                a, b, c, d, e, f = (float(value) for value in operands)
                A, B, C, D, E, F = matrix
                matrix = (a * A + b * C, a * B + b * D, c * A + d * C, c * B + d * D, e * A + f * C + E,
                          e * B + f * D + F)
            elif operator == b'm':
                start = tuple(float(value) for value in operands)
            elif operator == b'l' and start is not None:
                end = tuple(float(value) for value in operands)
                (x0, y0), (x1, y1) = place(matrix, *start), place(matrix, *end)
                if y0 == y1 and min(x0, x1) <= left and max(x0, x1) >= right:
                    found.append((y0, round(width, 1)))
                start = end
        out.append(found)
    return out


def pdf_chunks(data) -> list:
    """Each page's drawn text as pypdf's visitor reads it: [[(text, its font's name), ...], ...] - pieces holding ink."""
    from pypdf import PdfReader
    out = []
    for page in PdfReader(io.BytesIO(data)).pages:
        chunks = []

        def visit(text, cm, tm, font, size, chunks=chunks):
            if text.strip():
                chunks.append((text.strip(), str(font.get('/BaseFont')) if font else ''))
        page.extract_text(visitor_text=visit)
        out.append(chunks)
    return out


def docx_bold(data) -> list:
    """Each table of the Word file as python-docx reads it: each body row's cells, each the text of its bold runs."""
    import docx
    return [[[''.join(run.text for paragraph in each.paragraphs for run in paragraph.runs if run.bold)
              for each in row.cells] for row in table.rows[1:]] for table in docx.Document(io.BytesIO(data)).tables]


class StrongTests(TableCase):
    """Version 3: a cell's bold run, read, refused, drawn and signed (note_document's STRONG; the lead's D958)."""

    def marked_document(self, sections=None, **kwargs):
        return self.table_document(marked_body() if sections is None else sections, **kwargs)

    def test_cell_pieces_is_the_one_split_of_a_cell_into_regular_and_bold_pieces(self):
        cases = [  # (text, run, pieces)
            ('it is 6.4 mm', None, [(False, 'it is 6.4 mm')]),
            ('it is 6.4 mm', (2, 3), [(False, 'it is '), (True, '6.4 mm')]),
            ('it is 6.4 mm', (0, 3), [(True, 'it is 6.4 mm')]),
            ('Left leg. great saphenous vein', (0, 1), [(True, 'Left leg.'), (False, ' great saphenous vein')]),
            ('with no reflux beyond 0.5 seconds here', (1, 5),
             [(False, 'with '), (True, 'no reflux beyond 0.5 seconds'), (False, ' here')]),
            ('6.4', (0, 0), [(True, '6.4')]),
        ]
        for text, run, pieces in cases:
            with self.subTest(text=text, run=run):
                self.assertEqual(note_document.cell_pieces(text, run), pieces)
                self.assertEqual(''.join(piece for _, piece in pieces), text)  # the words never change
        self.assertEqual(note_document.cell_words('it is 6.4 mm'), ['it', 'is', '6.4', 'mm'])

    def test_a_bold_run_outside_its_cell_or_in_a_cell_of_two_blocks_is_refused_and_its_control_builds(self):
        sig = signature()

        def with_first_row(blocks):
            sections = marked_body()
            sections[1]['items'][0]['blocks'] = blocks
            return sections
        good = [marked_cell('vein', 'Left leg. great saphenous vein', (0, 1)), marked_cell('diameter', 'it is 6.4 mm', (2, 3))]
        note_document.build(composition(title=TABLE_TITLE, sections=with_first_row(good)), sig)  # the control
        cases = {
            'past the cell': ([cell('vein', 'great saphenous'), marked_cell('diameter', 'it is 6.4 mm', (2, 4))],
                              'a bold run outside its cell'),
            'first after last': ([cell('vein', 'great saphenous'), marked_cell('diameter', 'it is 6.4 mm', (3, 2))],
                                 'a bold run outside its cell'),
            'a negative word': ([cell('vein', 'great saphenous'), marked_cell('diameter', 'it is 6.4 mm', (-1, 2))],
                                'a bold run outside its cell'),
            'not whole numbers': ([cell('vein', 'great saphenous'), dict(cell('diameter', 'it is 6.4 mm'),
                                                                         strong=['2', '3'])],
                                  'a bold run is not two word numbers'),
            'a truth value': ([cell('vein', 'great saphenous'), dict(cell('diameter', 'it is 6.4 mm'), strong=[True, 3])],
                              'a bold run is not two word numbers'),
            'three numbers': ([cell('vein', 'great saphenous'), dict(cell('diameter', 'it is 6.4 mm'), strong=[1, 2, 3])],
                              'a bold run is not two word numbers'),
            'the first column not at its start': (
                [marked_cell('vein', 'Left leg. great saphenous vein', (1, 2)), cell('diameter', 'it is 6.4 mm')],
                "a bold run in a table's first column that does not open its cell"),
            'a cell of two blocks': ([cell('vein', 'great saphenous'), marked_cell('diameter', 'it is', (0, 1)),
                                      cell('diameter', '6.4 mm')], 'a bold run in a cell of two blocks'),
        }
        for why, (blocks, reason) in cases.items():
            with self.subTest(why), self.assertRaises(note_document.NotPrintable) as caught:
                note_document.build(composition(title=TABLE_TITLE, sections=with_first_row(blocks)), sig)
            self.assertEqual(caught.exception.reason, reason)
            with self.subTest(why, layout='review'), self.assertRaises(note_document.NotPrintable):
                note_text.shown_lines(composition(title=TABLE_TITLE, sections=with_first_row(blocks)), strict=False)

    def test_a_document_whose_bold_runs_were_made_otherwise_is_refused_by_every_renderer(self):
        made = self.marked_document()
        index = next(number for number, part in enumerate(made.sections) if isinstance(part, note_document.TableSection))
        table = made.sections[index]
        first = table.rows[0]

        def with_first(row):
            sections = list(made.sections)
            sections[index] = dataclasses.replace(table, rows=(row,) + table.rows[1:])
            return dataclasses.replace(made, sections=tuple(sections))
        cases = {
            'fewer runs than cells': with_first(dataclasses.replace(first, strong=first.strong[:2])),
            'a run past its cell': with_first(dataclasses.replace(first, strong=(first.strong[0], (2, 9), None))),
            'a run in the first column not at its start': with_first(dataclasses.replace(first, strong=((1, 2), None,
                                                                                                        None))),
            'runs that are not a tuple': with_first(dataclasses.replace(first, strong=list(first.strong))),
        }
        for renderer in (note_pdf, note_docx, note_text):  # the control: the document as built renders
            renderer.render(made)
        for why, changed in cases.items():
            for renderer in (note_pdf, note_docx, note_text):
                with self.subTest(why, renderer=renderer.VERSION), self.assertRaises(note_document.NotPrintable):
                    renderer.render(changed)

    def test_the_golden_marked_table_note_is_rendered_as_pinned(self):
        made, sig = composition(title=TABLE_TITLE, sections=marked_body()), signature(username='drgolden',
                                                                                     display_name='')
        document = note_document.build(made, sig)
        pdf, docx, text = rendered(document)
        plain = note_document.build(composition(title=TABLE_TITLE, sections=plain_of(marked_body())), sig)
        # content first, so a golden value can never be recorded from a wrong render. THE WORDS NEVER CHANGE: the coding
        # text, every row line and every cell are the unmarked note's, byte for byte
        self.assertEqual(text, note_text.render(plain))
        tables = [part for part in document.sections if isinstance(part, note_document.TableSection)]
        plain_tables = [part for part in plain.sections if isinstance(part, note_document.TableSection)]
        self.assertEqual([[(row.cells, row.text) for row in part.rows] for part in tables],
                         [[(row.cells, row.text) for row in part.rows] for part in plain_tables])
        self.assertEqual([[[' '.join(note_document.cell_words(cell_)[run[0]:run[1] + 1]) if run else ''
                            for cell_, run in zip(row.cells, row.strong or (None,) * len(row.cells))]
                           for row in part.rows] for part in tables], MARKED_BOLD)
        self.assertEqual([[note_document.rule_above(row) for row in part.rows] for part in tables],
                         [[True, False, False, True], [False]])
        # the Word file: python-docx reads every cell's words back whole and exactly the run's words bold; the heavier
        # top border on each cell of the two side rows and no other; its own gate and the house gate find nothing
        self.assertEqual(docx_body(docx), docx_body(note_docx.render(plain)))
        self.assertEqual(docx_bold(docx), MARKED_BOLD)
        self.assertEqual(note_docx.problems(docx), [])
        package, removed = docx_package._safe_package(docx)
        self.assertEqual((package, removed), (docx, {'fields': 0, 'objects': 0, 'controls': 0, 'chunks': 0}))
        from xml.etree import ElementTree
        names = {'w': note_docx.W}
        w = f'{{{note_docx.W}}}'
        word_tables = ElementTree.fromstring(docx_parts(docx)['word/document.xml']).findall('.//w:tbl', names)
        tops = [[[each.find('w:tcPr/w:tcBorders/w:top', names) for each in row.findall('w:tc', names)]
                 for row in table.findall('w:tr', names)[1:]] for table in word_tables]
        self.assertEqual([[[top is not None for top in row] for row in table] for table in tops],
                         [[[True] * 3, [False] * 3, [False] * 3, [True] * 3], [[False] * 3]])
        self.assertEqual({(top.get(w + 'val'), top.get(w + 'sz')) for table in tops for row in table for top in row
                          if top is not None}, {('single', str(note_docx.SIDE_RULE_EIGHTHS))})
        for table in word_tables:  # the table's own borders as version 2 drew them
            self.assertEqual([(child.tag[len(w):], child.get(w + 'sz')) for child in table.find('w:tblPr/w:tblBorders',
                                                                                                  names)],
                             [('top', '4'), ('left', None), ('bottom', '4'), ('right', None), ('insideH', '4'),
                              ('insideV', '4')])
        # the PDF: one page; its text the body's strings in order, the spaces kept where the face changes; each run's
        # words drawn in the semibold face and the words around them in the body's; thin rules, two heavier ones exactly
        # where a 0.6 point rule is drawn between rows (above each side row), no fill
        pages = pdf_pages(pdf)
        self.assertEqual(len(pages), 1)
        self.assert_in_order(squeeze(pages[0]), [squeeze(each) for each in table_strings(document)])
        for phrase in ('it is 6.4 mm', 'with no reflux beyond', 'about 5 mm', 'less than 4 mm', 'Valsalva'):
            self.assertIn(phrase, squeeze(pages[0]))
        chunks = pdf_chunks(pdf)[0]
        semi = {word for text, font in chunks if font.endswith('-SemiBold') for word in text.split()}
        regular = {word for text, font in chunks if font.endswith('-Regular') for word in text.split()}
        for words in ('Left leg.', '6.4 mm', 'no reflux beyond 0.5 seconds', 'about 5 mm', 'less than 4 mm',
                      'up to 3 seconds with Valsalva', 'three millimeters'):
            for word in words.split():
                self.assertIn(word, semi, word)
        for word in ('6.4', 'about', 'less', 'Valsalva', '0.5', 'leg.'):  # said only inside a run: never regular
            self.assertNotIn(word, regular, word)
        for word in ('it', 'great', 'junction', 'mid', 'thigh', '2.1', 'four', 'Perforator'):  # the words around them
            self.assertIn(word, regular, word)
        self.assertFalse([font for font in pdf_fonts(pdf) if 'Helvetica' in font], pdf_fonts(pdf))
        rules = pdf_rule_widths(pdf)[0]
        heavy = [y for y, width in rules if width == note_pdf.SIDE_RULE]
        self.assertEqual(len(heavy), 2)
        thin = {y for y, width in rules if width == note_pdf.TABLE_RULE}
        self.assertTrue(set(heavy) <= thin, (heavy, sorted(thin)))
        operations = pdf_operations(pdf)
        self.assertFalse([operator for operator, _ in operations if operator in ('f', 'F', 'f*', 'B', 'B*', 'b', 'b*')])
        self.assertEqual(max(float(operands[0]) for operator, operands in operations if operator == 'w'),
                         note_pdf.SIDE_RULE)
        # the same note gives the same bytes again
        self.assertEqual(rendered(note_document.build(made, sig)), (pdf, docx, text))
        measured = {
            note_document.VERSION: hashlib.sha256(repr(document).encode('utf-8')).hexdigest(),
            note_pdf.VERSION: hashlib.sha256(pdf).hexdigest(),
            note_docx.VERSION: hashlib.sha256(docx).hexdigest(),
        }
        self.assertEqual(measured, GOLDEN_MARKED)

    def test_what_is_signed_holds_the_bold_runs_and_only_when_a_cell_prints_one(self):
        import json
        marked = composition(title=TABLE_TITLE, sections=marked_body())
        plain = composition(title=TABLE_TITLE, sections=plain_of(marked_body()))
        lines, plain_lines = note_text.shown_lines(marked), note_text.shown_lines(plain)
        self.assertEqual([line.text for line in lines], [line.text for line in plain_lines])  # the text never changes
        self.assertEqual(note_text.shown_text(marked), note_text.shown_text(plain))
        rows = [at for at, line in enumerate(lines) if line.kind == note_text.ROW]
        runs = note_text.strong_runs(lines)
        self.assertEqual(runs, [[rows[0], 0, 0, 1], [rows[0], 1, 2, 3], [rows[0], 2, 1, 5], [rows[1], 1, 0, 2],
                                [rows[3], 0, 0, 1], [rows[3], 1, 0, 3], [rows[3], 2, 0, 5], [rows[4], 1, 0, 1]])
        shown = note_text.shown_text(marked)
        self.assertEqual(note_text.signed_text(lines), shown + '\n\u0002' + json.dumps(runs, separators=(',', ':')))
        self.assertEqual(note_text.digest(lines), hashlib.sha256(note_text.signed_text(lines).encode('utf-8')).hexdigest())
        self.assertEqual(note_text.shown_digest(marked), note_text.digest(lines))
        # with no bold run, the digest is the shown text's own sha256 - release 4.4's, for every note without one
        self.assertEqual(note_text.strong_runs(plain_lines), [])
        self.assertEqual(note_text.digest(plain_lines), hashlib.sha256(shown.encode('utf-8')).hexdigest())
        self.assertEqual(note_text.shown_digest(plain), hashlib.sha256(shown.encode('utf-8')).hexdigest())
        self.assertEqual(note_text.shown_digest(composition()), hashlib.sha256(note_text.shown_text(composition())
                                                                                .encode('utf-8')).hexdigest())
        # a run on other words of the same cell is another signed note
        moved = marked_body()
        moved[1]['items'][0]['blocks'][1]['strong'] = [3, 3]
        self.assertNotEqual(note_text.shown_digest(composition(title=TABLE_TITLE, sections=moved)),
                            note_text.shown_digest(marked))
        self.assertNotIn('\u0002', shown)  # never a printed character
        with self.assertRaises(note_document.NotPrintable):
            note_text.shown_digest({**marked, 'sections': []})

    def test_the_word_gate_passes_a_file_with_bold_runs_and_cell_borders_byte_for_byte(self):
        """Proved before bold runs are relied on (modelled on the table's own gate test): a Word part holding bold runs
        and cell borders passes the house gate byte for byte with nothing removed, and the writer's own gate finds
        nothing; python-docx reads each cell's runs back."""
        data = note_docx.render(self.marked_document())
        xml = docx_parts(data)['word/document.xml']
        self.assertIn('<w:rPr><w:b/><w:bCs/></w:rPr>', xml)
        self.assertIn('<w:tcBorders><w:top w:val="single" w:sz="12"', xml)
        self.assertEqual(docx_package.safe_package(data), data)
        package, removed = docx_package._safe_package(data)
        self.assertEqual(package, data)
        self.assertEqual(removed, {'fields': 0, 'objects': 0, 'controls': 0, 'chunks': 0})
        self.assertEqual(note_docx.problems(data), [])
        self.assertEqual(docx_bold(data), MARKED_BOLD)

    def test_a_bold_word_is_measured_in_the_semibold_face_it_prints_in(self):
        """LOSS-3 with a bold run: word_sizes and too_wide measure each word in the face it prints in, so a bold word that
        fits its column only in the body's face prints smaller (or is too wide), never wider than its column."""
        width = note_pdf.cell_width(3, 1)
        word = word_between(width, note_pdf.CELL_SIZE)
        self.assertEqual(note_pdf.word_sizes(word, width), [(word, note_pdf.CELL_SIZE)])
        sized = note_pdf.word_sizes(word, width, (0, 0))
        self.assertLess(sized[0][1], note_pdf.CELL_SIZE)
        self.assertLessEqual(note_pdf._word_width(word, sized[0][1], physician_semi()), width)
        tight = word_between(width, note_pdf.MIN_CELL_SIZE)
        self.assertEqual(note_pdf.too_wide(tight, 3, 1), '')
        self.assertEqual(note_pdf.too_wide(tight, 3, 1, (0, 0)), tight)
        self.assertIsNone(note_pdf.word_sizes(tight, width, (0, 0)))
        self.assertEqual(note_pdf.word_sizes(f'it is {tight}', width, (0, 1)),
                         note_pdf.word_sizes(f'it is {tight}', width))  # a run on other words: the same sizes
        # the renderer draws exactly these sizes: the cell's smaller bold word, in the semibold face
        sections = one_table([[cell('vein', 'great saphenous'), marked_cell('diameter', f'it is {word}', (2, 2)),
                               cell('reflux', 'no reflux')]])
        pdf = note_pdf.render(self.table_document(sections))
        self.assertIn(word, squeeze(pdf_pages(pdf)[0]))

    def test_a_side_row_split_before_it_or_within_it_draws_its_heavier_rule_where_the_legs_meet(self):
        """A long table whose side rows fall where the table breaks across pages: a row that fits a page moved whole to
        the next page, one in the middle of a page, and one taller than a page split within it. Each side row's heavier
        rule is drawn above it on the page its first word prints on - under the column titles when it opens that page -
        and never again where a row split within it runs on. Where a side row opens a page, ReportLab's own rule for a
        split between rows (its _splitLineCmds, measured on 4.5.1) also draws it under the last row of the page before:
        the rule marks where one leg's rows end and the next leg's begin, on both sides of the break, and nowhere else.
        Every heavier rule lies where a thin rule between two rows (or under the column titles, or closing a page's
        part of the table) is drawn."""
        import re
        rows = marked(40, SUPERFICIAL)
        for each in rows:  # every row opens with a leg: only the side rows' are bold
            each[0] = cell('vein', f'Left leg. {each[0]["text"]}')
        tall = ' '.join(f'w{n:04d}' for n in range(1, 1201))
        rows.insert(33, [cell('vein', f'Right leg. {tall}'), cell('diameter', 'five millimeters'),
                         cell('reflux', 'no reflux')])

        def first_rows(pdf):
            """{row number: the page its first mark prints on} (marked rows are R0001 ...)."""
            starts = {}
            for index, page in enumerate(pdf_pages(pdf)):
                for number in re.findall(r'\bR([0-9]{4})a\b', page):
                    starts.setdefault(int(number), index)
            return starts
        plain_starts = first_rows(note_pdf.render(self.table_document(one_table(rows))))
        heads = sorted(number for number in plain_starts if number > 1 and plain_starts[number] > plain_starts[number - 1]
                       and number <= 33)
        self.assertGreaterEqual(len(heads), 2)
        sides = [heads[0] - 1, heads[1] - 1, (heads[0] + heads[1]) // 2 - 1]  # two that open a page, one inside one
        for at in sides:
            rows[at][0] = marked_cell('vein', rows[at][0]['text'], (0, 1))
        rows[33][0] = marked_cell('vein', rows[33][0]['text'], (0, 1))
        document = self.table_document(one_table(rows))
        self.assertEqual(sum(note_document.rule_above(row) for part in document.sections
                             if isinstance(part, note_document.TableSection) for row in part.rows), 4)
        pdf = note_pdf.render(document)
        pages, widths = pdf_pages(pdf), pdf_rule_widths(pdf)
        starts = first_rows(pdf)
        self.assertTrue(any(starts[at + 1] > starts[at] for at in sides), 'a side row moved whole to a new page')
        heavy = [[y for y, width in page if width == note_pdf.SIDE_RULE] for page in widths]
        first_tall = next(index for index, page in enumerate(pages) if 'w0001' in page)
        later_tall = [index for index, page in enumerate(pages) if re.search(r'\bw[0-9]{4}\b', page)][1:]
        self.assertTrue(later_tall, 'the tall side row runs on across pages')
        # each side row by the page it starts on and the page its row before starts on (the tall row follows R0033)
        placed = [(starts[at + 1], starts[at]) for at in sides] + [(first_tall, starts[33])]
        expected = [0] * len(pages)
        for page, before in placed:
            expected[page] += 1  # above it, where it starts
            if page > before:
                expected[before] += 1  # under the last row of the page before, where the legs meet at the break
        self.assertEqual([len(page) for page in heavy], expected, heavy)
        self.assertEqual(sum(expected), 4 + sum(1 for page, before in placed if page > before))
        for index in range(len(pages)):
            with self.subTest(page=index + 1):
                thin = {y for y, width in widths[index] if width == note_pdf.TABLE_RULE}
                self.assertTrue(set(heavy[index]) <= thin)
        self.assertEqual([heavy[index] for index in later_tall], [[]] * len(later_tall))  # never where it runs on


def physician_semi():
    from studio import physician_pdf
    return physician_pdf.BODY_SEMI


def word_between(width, size) -> str:
    """A made-up word that fits ``width`` points at ``size`` in the body's face and not in the semibold face."""
    for wide in range(1, 80):
        for narrow in range(0, 12):
            word = 'W' * wide + 'i' * narrow
            if note_pdf._word_width(word, size) <= width < note_pdf._word_width(word, size, physician_semi()):
                return word
    raise AssertionError('no word between the two faces')
