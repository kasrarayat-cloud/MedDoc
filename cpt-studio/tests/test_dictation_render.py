"""Dictation Studio's note document and its three renderings: the PDF, the Word file and the coding text.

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
  birth changed after start (the edited values print, the started ones in no file);
- the letterhead is Workspace.name; the clinician and signature lines are the name to print, never the display name or
  the username, on fixtures whose display name is empty or the username;
- every body string prints in order in the PDF and the Word file; markup is printed, never obeyed (escaping in the Word
  writer, markup() in the PDF);
- the Word file opens: the house Word gate gives its bytes back and removes nothing, python-docx reads every paragraph,
  its own gate finds nothing, and the house converter's path (LibreOffice stubbed, as the house tests stub it) passes it
  through whole, after a negative control;
- a table prints as a table in both files, its titles atop each page, no row and no word lost or split; and as one line a
  row in the coding text;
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
SEDATION = 'Propofol, given by the anesthesia team.'
MARKUP = 'A polyp <b>not bold</b> & <img src="x"> under 5 mm, 5 < 6 > 4.'
LONG = ('In the sigmoid colon at twenty five centimeters there was a fifteen millimeter sessile polyp, which was '
        'removed with a cold snare in one piece and retrieved for pathology.')
# The least count of LONG items that prints more than 30 pages (measured on this tree: 595 items print 30 pages)
REFUSED_ITEMS = 596

# Golden sha256 values of the GOLDEN note (GoldenTests), by renderer version. Recorded on this tree with reportlab 4.5.1
# and the report fonts, only after test_the_golden_note_is_rendered_as_pinned's content checks passed on the same bytes.
# A renderer change that moves a value takes a new version name (a signed note's files are never made again); a value that
# moves without one is the alarm.
GOLDEN = {
    'note-document@4': '7baa63ba8198e09d09d6c9c4d50b1e36e7cda4f030cd86bddd412cec0c843b8d',
    'note-pdf@4': 'fd4bd4732dda575a65ce5eb803a42891cf200e361fa990be886a4b3ebf69dea4',
    'note-docx@4': 'fb29aa4e91d17dd88bd29fb190ef45cd162c1fdd37970977b878656f11080320',
    'note-text@2': 'e54d60d475c5103688138936a4e348173c01d6fbb2d623b471c9ef8e811ad4db',
    'note-document@5': '161333bee1d6c8b392aae07326e7fc23d71781ddf716bcc3ab2df461e0e99ac9',
    'note-pdf@5': 'fd4bd4732dda575a65ce5eb803a42891cf200e361fa990be886a4b3ebf69dea4',
    'note-docx@5': 'fb29aa4e91d17dd88bd29fb190ef45cd162c1fdd37970977b878656f11080320',
}
# The golden note under a practice's details, by the same rule; its text is the golden note's
DETAILS = {'address': '100 Synthetic Way\nSuite 2\nSan Diego, CA 92100', 'phone': '(619) 555-0100',
           'fax': '(619) 555-0101'}
DETAIL_LINES = ('100 Synthetic Way', 'Suite 2', 'San Diego, CA 92100',
                'Phone: (619) 555-0100 \u00b7 Fax: (619) 555-0101')
GOLDEN_LETTERHEAD = {
    'note-document@5': 'fe5001f8ba0a9e43d9a79796c833ae6d20b628d1efa8ad643f459a21af6ce093',
    'note-pdf@5': '4b65cd76fd5a9463c1fb2165441a2615248b5c0f7c290626cf4217792d985a96',
    'note-docx@5': '1338e3c7ee9b7cd77e46f31e3b6866c523de3ddba964cd6e4bdfe8fb944828a6',
}
GOLDEN_TEXT = '\n'.join([
    'Colonoscopy Report',
    'Date of service: 14 Jan 2027',
    'Place of service: Synthetic Endoscopy Center',
    f'Clinician: {NAME}',
    'Referring clinician: Dr Referring Example',
    '',
    'PROCEDURE',
    'Colonoscopy with cold snare polypectomy.',
    '',
    'INDICATION',
    'Screening, average risk.',
    '',
    'SEDATION AND MONITORING',
    SEDATION,
    '',
    'FINDINGS',
    '1. In the sigmoid colon at 25 centimeters there was a fifteen millimeter sessile polyp removed with a cold snare. '
    'It was retrieved.',
    '2. In the rectum there was a 4 mm polyp.',
    '',
    'COMPLICATIONS',
    'None.',
    '',
    'RECOMMENDATIONS',
    'Repeat colonoscopy in three years.',
    'Await pathology.',
    '',
    f'Electronically signed by {NAME} on 14 Jan 2027 at 9:30 PM PST',
])


def line(key, label, text):
    return {'key': key, 'label': label, 'text': text}


def section(title, *items, numbered=False, columns=(), rows=()):
    return {'title': title, 'numbered': numbered, 'columns': list(columns), 'rows': [list(row) for row in rows],
            'items': list(items)}


def body():
    return [
        section('Procedure', 'Colonoscopy with cold snare polypectomy.'),
        section('Indication', 'Screening, average risk.'),
        section('Sedation and monitoring', SEDATION),
        section('Findings', 'In the sigmoid colon at 25 centimeters there was a fifteen millimeter sessile polyp removed '
                'with a cold snare. It was retrieved.', 'In the rectum there was a 4 mm polyp.', numbered=True),
        section('Complications', 'None.'),
        section('Recommendations', 'Repeat colonoscopy in three years.', 'Await pathology.'),
    ]


def composition(*, patient=PATIENT, birth=BIRTH, clinician=NAME, sections=None, title='Colonoscopy Report'):
    """A composition as dictation.compose gives it inside the signing transaction (note_document's contract)."""
    return {'title': title,
            'identity': [line('patient', 'Patient', patient), line('date_of_birth', 'Date of birth', birth)],
            'header': [line('date_of_service', 'Date of service', '14 Jan 2027'),
                       line('place_of_service', 'Place of service', 'Synthetic Endoscopy Center'),
                       line('clinician', 'Clinician', clinician),
                       line('referring_clinician', 'Referring clinician', 'Dr Referring Example')],
            'sections': body() if sections is None else sections}


def long_sections(count, title='Findings'):
    return [section(title, *[LONG] * count, numbered=True)]


# --- tables ---------------------------------------------------------------------------------------------------------------
SUPERFICIAL = ('Vein and segment', 'Diameter', 'Reflux')
PERFORATORS = ('Perforator and site', 'Diameter', 'Reflux')
TABLE_TITLE = 'Venous Duplex Report'
TABLE_MARKUP = 'A perforator <b>not bold</b> & <img src="x"> at 5 < 6 > 4 centimeters'
SUPERFICIAL_ROWS = [['Great saphenous vein at the junction', 'six millimeters', 'with reflux of two seconds.'],
                    ['Mid thigh', '', 'no reflux.'], ['Small saphenous vein at the knee', 'four millimeters', '']]
PERFORATOR_ROWS = [[TABLE_MARKUP, 'three millimeters', 'with reflux.']]
# The golden table note's tables as python-docx reads them back: the header row, then each row's cells ('' empty)
GOLDEN_TABLES = [[list(SUPERFICIAL), *SUPERFICIAL_ROWS], [list(PERFORATORS), *PERFORATOR_ROWS]]
GOLDEN_TABLE_TEXT = '\n'.join([
    TABLE_TITLE,
    'Date of service: 14 Jan 2027',
    'Place of service: Synthetic Endoscopy Center',
    f'Clinician: {NAME}',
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
    '',
    'PERFORATOR VEINS',
    f'Perforator and site: {TABLE_MARKUP}; Diameter: three millimeters; Reflux: with reflux.',
    '',
    'IMPRESSION',
    '1. Reflux in the great saphenous vein.',
    '2. No thrombus.',
    '',
    f'Electronically signed by {NAME} on 14 Jan 2027 at 9:30 PM PST',
])
# Golden sha256 values of the golden table note, by the rule of GOLDEN
GOLDEN_TABLE = {
    'note-document@4': 'c9fd0e05bca20ddd1f64cc25fc959e419953cad42780599703540de6e75501c3',
    'note-pdf@4': '36c40d9dee8df7cd9b03d87a9debbc5246b3068469b877772d322fec35c73c5e',
    'note-docx@4': 'c0a29fa030e3f111fe913be4a319c24f6aa4f5f790686d84f623cdf790c3c72d',
    'note-text@2': 'f93fd161c9019dc9a4deb5195d8940785b09f75d7f99bf823e0eb9329340c51e',
    'note-document@5': '9d079e269b10d98ab51ab9602e12fe9a8989a06a0596a3282d3d604c79d42eba',
    'note-pdf@5': '36c40d9dee8df7cd9b03d87a9debbc5246b3068469b877772d322fec35c73c5e',
    'note-docx@5': 'c0a29fa030e3f111fe913be4a319c24f6aa4f5f790686d84f623cdf790c3c72d',
}
# The least count of one-line rows (short_rows) that prints more than 30 pages (measured on this tree: 921 print 30 pages)
REFUSED_ROWS = 922


def table_body():
    """The golden table note's body: paragraphs; a table with empty cells, then a sentence said there; a second table; a
    numbered section."""
    return [section('Study', 'Venous duplex of the right leg for reflux.'),
            section('Superficial veins', 'The small saphenous vein is not dilated.', columns=SUPERFICIAL,
                    rows=SUPERFICIAL_ROWS),
            section('Perforator veins', columns=PERFORATORS, rows=PERFORATOR_ROWS),
            section('Impression', 'Reflux in the great saphenous vein.', 'No thrombus.', numbered=True)]


def short_rows(count):
    """``count`` rows of three one-line cells."""
    return [[f'Segment {k}', 'six millimeters', 'no reflux.'] for k in range(1, count + 1)]


def one_table(rows, *items, columns=SUPERFICIAL):
    return [section('Superficial veins', *items, columns=columns, rows=rows)]


def signature(*, practice=PRACTICE, username=None, display_name=None, name=NAME, typed=None, signed_at=WINTER,
              signature_id=SIGNATURE_ID, details=None, zone=''):
    """A NoteSignature not yet saved, as the sign view holds it before rendering: its dictation (in a synthetic
    practice named ``practice``, started in ``zone``), its PrintName row (``name``), its signer, its signing time, and the
    practice's ``details`` it prints (none unless given)."""
    workspace = ds.practice(practice)
    user, membership = ds.member(workspace, username=username, display_name=display_name)
    print_name = ds.print_name(membership, name)
    dictation = ds.dictation(membership, state=dm.Dictation.REVIEW, typed=typed, time_zone=zone)
    return dm.NoteSignature(id=signature_id, dictation=dictation, print_name=print_name, signed_by=user,
                            signed_at=signed_at, shown_sha256='0' * 64,
                            practice_details=ds.practice_details(membership, **details) if details else None)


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


def body_strings(document) -> list:
    """Every string the body of ``document`` prints, in order, a table as the files draw it: its column titles, then each
    row's cells that are not empty."""
    out = [document.letterhead, *document.details, document.title]
    out += [item.printed for item in document.identity + document.header]
    for part in document.sections:
        out += [part.heading] if part.heading else []
        out += [*part.columns, *(text for row in part.rows for text in row if text), *part.items]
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

    def test_the_day_a_signed_text_says_is_read_from_its_last_line_alone(self):
        whole = note_text.render(note_document.build(composition(), signature(signed_at=WINTER)))
        self.assertEqual(note_document.day_in(whole), '14 Jan 2027')
        line = 'Electronically signed by Dr Lee on 3 Jan 2020 at Rest on {} at 1:00 AM EST'  # a name may read like a day
        for text, day in (('Letter\n' + line.format('1 Feb 2027'), '1 Feb 2027'), ('Letter\n' + line.format('1 Feb 2027') + '\nMore', ''),
                          ('Letter\n\nSeen on 2 Feb 2027 at 9:00 AM.', ''), ('Letter', ''), ('', '')):
            self.assertEqual(note_document.day_in(text), day, text)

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

    def test_a_note_of_new_york_prints_that_day_and_est_in_each_file_and_no_zones_name(self):
        document = note_document.build(composition(), signature(signed_at=ds.NIGHT, zone=ds.NEW_YORK))
        expected = f'Electronically signed by {NAME} on 15 Jan 2027 at 1:00 AM EST'
        pdf, docx, text = rendered(document)
        printed, word = squeeze(' '.join(pdf_pages(pdf))), docx_read(docx)
        self.assertEqual(text.split('\n')[-1], expected)
        self.assertIn(expected, printed)
        self.assertIn(expected, word['body'])
        self.assertIn('signed 15 Jan 2027', pdf_pages(pdf)[0])
        for footer in (word['footer'], word['first_footer']):
            self.assertIn('signed 15 Jan 2027.', footer[0])
        self.assertEqual(pdf_metadata(pdf)['/CreationDate'], "D:20270115010000-05'00'")
        self.assert_no_utc(pdf, docx, text)
        for made in (printed, text, *docx_parts(docx).values(), repr(document)):  # the pinned digests are of the repr
            self.assertNotIn('New_York', made)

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

    def test_a_zone_that_cannot_be_loaded_prints_nothing_in_the_sites(self):
        with self.assertRaises(printzone.ZoneUnavailable):
            note_document.build(composition(), signature(zone='Nowhere/Synthetic_Zone'))

    def test_a_document_whose_time_was_made_otherwise_is_refused(self):
        made = note_document.build(composition(), signature())
        utc_line = f'Electronically signed by {NAME} on 15 Jan 2027 at 5:30 AM UTC'
        for changed in (dataclasses.replace(made, signature_line=utc_line),
                        dataclasses.replace(made, signed_day='15 Jan 2027'),
                        dataclasses.replace(made, zone=ds.NEW_YORK)):
            for renderer in (note_pdf, note_docx, note_text):
                with self.subTest(renderer=renderer.VERSION), self.assertRaises(note_document.NotPrintable):
                    renderer.render(changed)


class PatientTests(RenderCase):
    def long_note(self, **kwargs):
        sections = body() + long_sections(70, title='Specimens')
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

    def test_the_clinician_and_signature_lines_print_the_name_to_print_never_the_account_name(self):
        for case, username, display in (('display name empty', 'drsynthetic1', ''),
                                        ('display name the username', 'drsynthetic2', 'drsynthetic2')):
            with self.subTest(case):
                sig = signature(username=username, display_name=display)
                pdf, docx, text = rendered(note_document.build(composition(), sig))
                self.assertIn(f'Clinician: {NAME}', text.split('\n'))
                self.assertTrue(text.endswith(f'Electronically signed by {NAME} on 14 Jan 2027 at 9:30 PM PST'))
                pdf_text = squeeze(' '.join(pdf_pages(pdf)))
                self.assertIn(f'Clinician: {NAME}', pdf_text)
                self.assertIn(f'Electronically signed by {NAME} on', pdf_text)
                word = docx_read(docx)['body']
                self.assertIn(f'Clinician: {NAME}', word)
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
                    note_document.build(composition(clinician=name), sig)

    def test_a_clinician_line_that_is_not_the_name_to_print_is_refused(self):
        with self.assertRaises(note_document.NotPrintable):
            note_document.build(composition(clinician='Dr Someone Else'), signature())


class LetterheadDetailsTests(RenderCase):
    """The practice's address, phone and fax: under its name on page 1, smaller, and nowhere else."""

    def test_what_is_empty_prints_nothing(self):
        for details, lines in ((DETAILS, DETAIL_LINES), ({'address': 'One Street'}, ('One Street',)),
                               ({'phone': '1'}, ('Phone: 1',)), ({'fax': '2'}, ('Fax: 2',)),
                               ({'phone': '1', 'fax': '2'}, ('Phone: 1 \u00b7 Fax: 2',)), ({}, ())):
            self.assertEqual(note_document.details_lines(dm.PracticeDetails(**details)), lines)
        self.assertEqual(note_document.details_lines(None), ())

    def test_they_print_under_the_name_on_page_1_alone_smaller_than_it_and_in_no_text(self):
        sig = signature(details=DETAILS)
        document = note_document.build(composition(sections=body() + long_sections(70)), sig)
        self.assertEqual(document.details, DETAIL_LINES)
        pdf, docx, text = rendered(document)
        first, *later = pdf_pages(pdf)
        self.assertGreaterEqual(len(later), 2)
        self.assertIn('\n'.join([PRACTICE, *DETAIL_LINES, document.title]), first)
        word = docx_read(docx)
        self.assertEqual(word['body'][:6], [PRACTICE, *DETAIL_LINES, document.title])
        for line in DETAIL_LINES:
            everything = [first, *later, ' '.join(pdf_metadata(pdf).values()), text, *docx_parts(docx).values()]
            self.assertEqual([where.count(line) for where in everything if line in where], [1, 1], line)
        # smaller than the name in both files, in points
        import docx as word_reader
        from pypdf import PdfReader
        drawn = {}
        PdfReader(io.BytesIO(pdf)).pages[0].extract_text(
            visitor_text=lambda words, _matrix, _place, _font, size: drawn.setdefault(words.strip(), size))
        typed = {part.text: part.style.font.size.pt for part in word_reader.Document(io.BytesIO(docx)).paragraphs[:5]}
        for sizes in (drawn, typed):
            self.assertEqual([sizes[line] for line in (PRACTICE, *DETAIL_LINES)], [15, 9, 9, 9, 9])

    def test_one_that_cannot_print_is_refused_when_it_is_built_and_by_each_file(self):
        with self.assertRaises(note_document.NotPrintable):
            note_document.build(composition(), signature(details={'address': 'One \u202eStreet'}))
        document = note_document.build(composition(), signature(details=DETAILS))
        for renderer in (note_pdf, note_docx, note_text):
            with self.subTest(renderer.VERSION), self.assertRaises(note_document.NotPrintable):
                renderer.render(dataclasses.replace(document, details=('One \u202eStreet',)))

    def test_the_golden_note_under_them_is_rendered_as_pinned_and_its_text_holds_none(self):
        document = note_document.build(composition(), signature(username='drgolden', display_name='', details=DETAILS))
        pdf, docx, text = rendered(document)
        self.assertEqual(text, GOLDEN_TEXT)
        self.assertEqual(note_docx.problems(docx), [])
        self.assertEqual(docx_package.safe_package(docx), docx)
        self.assert_in_order(squeeze(pdf_pages(pdf)[0]), [squeeze(text_) for text_ in body_strings(document)])
        self.assertEqual({note_document.VERSION: hashlib.sha256(repr(document).encode('utf-8')).hexdigest(),
                          note_pdf.VERSION: hashlib.sha256(pdf).hexdigest(),
                          note_docx.VERSION: hashlib.sha256(docx).hexdigest()}, GOLDEN_LETTERHEAD)

    def test_a_note_without_them_keeps_the_bytes_of_the_version_before(self):
        for golden in (GOLDEN, GOLDEN_TABLE):
            for name in ('note-pdf', 'note-docx'):
                self.assertEqual(golden[f'{name}@5'], golden[f'{name}@4'])


class SectionTests(RenderCase):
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
        sections = [section('Findings', MARKUP, 'And another.', numbered=True)]
        pdf, docx, text = rendered(note_document.build(composition(sections=sections), signature()))
        self.assertIn(f'1. {MARKUP}', text.split('\n'))
        self.assertIn(MARKUP, squeeze(' '.join(pdf_pages(pdf))))
        self.assertIn(f'1.\t{MARKUP}', docx_read(docx)['body'])
        self.assertIn('&lt;b&gt;not bold&lt;/b&gt; &amp; &lt;img src="x"&gt;', docx_parts(docx)['word/document.xml'])


class NoHeadingTests(RenderCase):
    def test_a_section_without_a_heading_prints_its_words_alone_in_every_rendering(self):
        """A letter: no heading line, and two tables that follow each other stay two tables in Word."""
        doses = {'columns': ('Drug', 'Dose'), 'rows': (('Ferrous sulfate', '325 mg'),)}
        document = note_document.build(composition(title='Letter', sections=[
            section('', 'Dear Dr. Example,', 'Thank you for the referral.'), section('', **doses),
            section('', **doses), section('', 'Sincerely,')]), signature())
        pdf, docx, text = rendered(document)
        row = 'Drug: Ferrous sulfate; Dose: 325 mg'
        self.assertEqual(text.split('\n')[5:], [
            '', 'Dear Dr. Example,', 'Thank you for the referral.', '', row, '', row, '', 'Sincerely,', '',
            document.signature_line])
        table = [['Drug', 'Dose'], ['Ferrous sulfate', '325 mg']]
        self.assertEqual(docx_body(docx)[-10:], ['', 'Dear Dr. Example,', 'Thank you for the referral.', '', table, '',
                                                 table, '', 'Sincerely,', document.signature_line])
        self.assertEqual(note_docx.problems(docx), [])
        [page] = pdf_pages(pdf)
        self.assert_in_order(squeeze(page), [squeeze(each) for each in body_strings(document)])
        for refused in (None, ' ', 5):
            with self.subTest(refused), self.assertRaises(note_document.NotPrintable):
                note_document.build(composition(sections=[section(refused, 'x')]), signature())


class WordFileTests(RenderCase):
    def setUp(self):
        super().setUp()
        self.document = note_document.build(composition(), signature())
        self.data = note_docx.render(self.document)

    def test_the_house_word_gate_gives_the_same_bytes_and_removes_nothing(self):
        self.assertEqual(docx_package.safe_package(self.data), self.data)
        package, removed = docx_package._safe_package(self.data)
        self.assertEqual(package, self.data)
        self.assertEqual(removed, {'fields': 0, 'objects': 0, 'controls': 0, 'chunks': 0})
        self.assertEqual(note_docx.problems(self.data), [])

    def test_python_docx_reads_every_paragraph_back(self):
        word = docx_read(self.data)
        expected = [self.document.letterhead, self.document.title]
        expected += [item.printed for item in self.document.identity + self.document.header]
        for part in self.document.sections:
            expected.append(part.heading)
            expected += [f'{number}.\t{text}' if part.numbered else text for number, text in enumerate(part.items, 1)]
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
                sections = [section('Findings', text)]
                with self.assertRaises(note_document.NotPrintable):
                    note_document.build(composition(sections=sections), sig)

    def test_right_to_left_letters_are_refused_never_printed_in_another_order(self):
        sig = signature()
        for text, why in (('The word \u05e9\u05dc\u05d5\u05dd was said.', 'Hebrew'),
                          ('The word \u0645\u0631\u062d\u0628\u0627 was said.', 'Arabic')):
            with self.subTest(why):
                sections = [section('Findings', text)]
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
            'identity lines swapped': {'identity': list(reversed(good['identity']))},
            'one identity line': {'identity': good['identity'][:1]},
            'an identity line among the header lines': {
                'header': good['header'] + [line('patient', 'Patient', PATIENT)]},
            'a header line twice': {'header': good['header'] + good['header'][:1]},
            'no date of service': {'header': good['header'][1:]},
            'no clinician': {'header': good['header'][:2]},
            'no section': {'sections': []},
            'an empty section': {'sections': [section('Findings')]},
            'an empty paragraph': {'sections': [section('Findings', '')]},
            'a paragraph that is not text': {'sections': [section('Findings', {'text': 'Normal.'})]},
            'paragraphs that are no list': {'sections': [dict(section('Findings'), items='Normal.')]},
            'a section whose title is missing': {'sections': [section(None, 'Normal.')]},
            'no title': {'title': ''},
            'not a mapping': None,
        }
        for why, change in changes.items():
            with self.subTest(why):
                with self.assertRaises(note_document.NotPrintable):
                    note_document.build({**good, **change} if change is not None else ['not', 'a', 'mapping'], sig)


class ShownTextTests(RenderCase):
    """note_text.shown, what the review page's digest covers: the identity lines, then exactly the coding text's lines
    above its signature line."""

    def test_the_shown_text_is_the_identity_lines_and_the_coding_text_above_its_signature_line(self):
        for made in (composition(), composition(title=TABLE_TITLE, sections=table_body())):
            text = note_text.render(note_document.build(made, signature()))
            identity, lines = note_text.shown(made)
            self.assertEqual(identity, [f'Patient: {PATIENT}', f'Date of birth: {BIRTH}'])
            self.assertEqual(lines, text.split('\n')[:-1])
            self.assertEqual(note_text.shown_digest(made),
                             hashlib.sha256('\n'.join(identity + lines).encode('utf-8')).hexdigest())
            for absent in ('Electronically signed', 'PST', 'PDT', 'UTC'):
                self.assertNotIn(absent, '\n'.join(lines))
            # the letterhead's details stand over it, in what the page's digest covers and in no text
            self.assertEqual(note_text.shown_digest(made, DETAIL_LINES),
                             hashlib.sha256('\n'.join([*DETAIL_LINES, *identity, *lines]).encode('utf-8')).hexdigest())

    def test_the_shown_text_refuses_what_build_refuses(self):
        for change, why in (({'title': 'Colonoscopy\u202e Report'}, 'U+202E in the title'),
                            ({'identity': composition()['identity'][:1]}, 'one identity line'),
                            ({'sections': []}, 'no section')):
            with self.subTest(why), self.assertRaises(note_document.NotPrintable):
                note_text.shown_digest({**composition(), **change})


class GoldenTests(RenderCase):
    maxDiff = None

    def test_the_golden_note_is_rendered_as_pinned(self):
        document = note_document.build(composition(), signature(username='drgolden', display_name=''))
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


# === tables ===============================================================================================================
# A section prints its heading, its table - the column titles, then each row - and then its paragraphs. The coding text
# prints each row as its one line (note_document.printed_row); the PDF and the Word file draw a real table whose cells are
# exactly that line's words: what each holds is read back here (python-docx's document.tables, the PDF's text).

def row_marks(count):
    """The first and the last mark letters of a row's cells, column by column (marked)."""
    return [(first, last) for first, last in zip('abcde', 'zyxwv')][:count]


def marked(count, columns):
    """``count`` rows of one cell per column of ``columns``, each cell's first and last words its row's marks ('R0007a'
    ... 'R0007z'), every cell wrapping onto two or more lines."""
    return [[f'R{k:04d}{first} segment of the vein measured standing at the proximal thigh R{k:04d}{last}'
             for first, last in row_marks(len(columns))] for k in range(1, count + 1)]


class TableCase(RenderCase):
    maxDiff = None

    def table_document(self, sections=None, **kwargs):
        return note_document.build(composition(title=TABLE_TITLE, sections=table_body() if sections is None else sections),
                                   signature(**kwargs))


class TableNoteTests(TableCase):
    def test_the_house_word_gate_gives_a_table_files_bytes_back_and_removes_nothing(self):
        """A Word part holding a w:tbl passes the house gate byte for byte with nothing removed, and the writer's own gate
        finds nothing."""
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
        lines = GOLDEN_TABLE_TEXT.split('\n')
        # the Word file: python-docx reads the body back in order - each table where its section prints it, its header
        # row the column titles and every cell its row's text ('' an empty cell) - and its own gate finds nothing
        self.assertEqual(docx_body(docx), [PRACTICE, TABLE_TITLE, f'Patient: {PATIENT}', f'Date of birth: {BIRTH}']
                         + lines[1:5] + ['STUDY', 'Venous duplex of the right leg for reflux.', 'SUPERFICIAL VEINS',
                                         GOLDEN_TABLES[0], 'The small saphenous vein is not dilated.',
                                         'PERFORATOR VEINS', GOLDEN_TABLES[1], 'IMPRESSION',
                                         '1.\tReflux in the great saphenous vein.', '2.\tNo thrombus.', lines[-1]])
        self.assertEqual(note_docx.problems(docx), [])
        self.assertIn('&lt;b&gt;not bold&lt;/b&gt; &amp; &lt;img src="x"&gt;', docx_parts(docx)['word/document.xml'])
        # the PDF: one page, its text holding every string the body prints in order - each table's titles, then each
        # row's cells - in the report's own fonts only (never ReportLab's default face)
        pages = pdf_pages(pdf)
        self.assertEqual(len(pages), 1)
        self.assert_in_order(squeeze(pages[0]), [squeeze(each) for each in body_strings(document)])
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
            # the header row alone repeats on each page; no row is kept from breaking across pages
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

    def test_a_section_with_no_row_left_prints_its_paragraphs_alone_and_draws_no_table(self):
        """The doctor deleted every row of a table and kept what was said beside it: no file draws an empty table."""
        document = self.table_document(one_table([], 'Not examined.', columns=()))
        pdf, docx, text = rendered(document)
        self.assertEqual(text.split('\n')[6:9], ['SUPERFICIAL VEINS', 'Not examined.', ''])
        self.assertNotIn('Vein and segment', ' '.join(pdf_pages(pdf)))
        self.assert_in_order(squeeze(pdf_pages(pdf)[0]), ['SUPERFICIAL VEINS', 'Not examined.'])
        parts = docx_parts(docx)
        self.assertNotIn('<w:tbl>', parts['word/document.xml'])
        self.assertNotIn('NoteCell', parts['word/styles.xml'])
        self.assertEqual(docx_body(docx)[8:10], ['SUPERFICIAL VEINS', 'Not examined.'])


class ColumnTitleTests(TableCase):
    def test_a_column_title_too_wide_for_its_column_prints_smaller_and_whole(self):
        titles = ['Muscle', 'Insertional activity', 'Fibrillations', 'Positive waves', 'Fasciculations', 'Recruitment',
                  'Interpretation']
        row = [f'word{at}' for at in range(len(titles))]
        document = note_document.build(composition(sections=one_table([row], columns=titles)), signature())
        page = squeeze(' '.join(pdf_pages(note_pdf.render(document))))
        for title in titles:
            self.assertIn(title, page)
        width, styles = note_pdf.cell_width(7, 4), note_pdf._styles()
        self.assertIn('<font size="', note_pdf._column_title('Fasciculations', width, styles).text)
        self.assertNotIn('<font size="', note_pdf._column_title('Muscle', width, styles).text)
        # a title no size fits is drawn all the same, broken: a heading never keeps a note from being signed
        self.assertIsNone(note_pdf._fitted('W' * 40, width, styles['column']))
        self.assertIsNotNone(note_pdf._column_title('W' * 40, width, styles))

    def test_a_cells_word_too_wide_for_its_column_prints_smaller_and_whole_or_is_the_doctors_to_shorten(self):
        long, none = 'Electrocardiographic', 'W' * 40
        rows = [['Left', long, '', '', '', '', f'{long} normal']]
        titles = [f'Column {at}' for at in range(1, 8)]
        page = squeeze(' '.join(pdf_pages(note_pdf.render(note_document.build(
            composition(sections=one_table(rows, columns=titles)), signature())))))
        self.assertEqual(page.count(long), 2)
        self.assertEqual((note_pdf.too_wide(f'{long} normal', 7, 6), note_pdf.too_wide(f'so {none} it', 7, 6)), ('', none))
        with self.assertRaises(note_document.NotPrintable):
            note_pdf.render(note_document.build(composition(sections=one_table([['Left', none, '', '', '', '', '']],
                                                                               columns=titles)), signature()))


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
        extra = ('Site', 'Note')
        for columns in (SUPERFICIAL[:2], SUPERFICIAL, SUPERFICIAL + extra[:1], SUPERFICIAL + extra):
            with self.subTest(columns=len(columns)):
                count = 80 // len(columns) + 20
                pdf = note_pdf.render(self.table_document(one_table(marked(count, columns), columns=columns)))
                pages = pdf_pages(pdf)
                self.assertGreater(len(pages), 2)
                self.assert_titles_atop_each_page(pages, columns[0])
                where = {}
                for index, page in enumerate(pages):
                    for number, letter in re.findall(r'\bR([0-9]{4})([a-z])\b', page):
                        where.setdefault((int(number), letter), []).append(index)
                for k in range(1, count + 1):
                    places = [where.get((k, letter), []) for pair in row_marks(len(columns)) for letter in pair]
                    self.assertEqual([len(place) for place in places], [1] * len(places), k)  # each mark printed once
                    self.assertEqual(len({place[0] for place in places}), 1, k)  # the row whole, on one page

    def test_a_row_taller_than_a_page_prints_across_pages_every_word_once_in_order_and_never_raises(self):
        """A row too tall for one page never makes Sign fail - the sign view makes exactly build, note_pdf.render,
        note_docx.render and note_text.render (views_note._sign). Measured on ReportLab 4.5.1: a table row taller than its frame raises LayoutError unless the table splits within the row, and
        ReportLab's own splitInRow then draws the column titles a second time on a page where rows came before it. So
        note_pdf's table moves a row that fits a page whole to the next page, and splits within a row only one that
        cannot fit a page: here the tall row, after three that fit, starts on page 2 and runs on, the titles atop each
        page."""
        words = [f'w{n:04d}' for n in range(1, 1201)]
        tall = ' '.join(words)
        rows = short_rows(5)
        rows.insert(3, [tall, 'five millimeters', 'no reflux.'])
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
        """Thin rules, no fill, read from what each page draws: above and below the column titles,
        between its rows and below the last row - or the last part of a row - on each page the table runs on (no page
        ends on an open row), and between its columns, never at its sides; for a table split between rows, and for one
        whose row taller than a page is split within it, where ReportLab adds no rule of its own (its _splitLineCmds
        closes a split between rows only). The page's own rules beside it: page 1's two under the letterhead and the
        header lines, a later page's under its running header, and every page's footer rule."""
        import re
        widths = note_document.column_widths(int(note_pdf.CONTENT_WIDTH), len(SUPERFICIAL))
        inner = {round(note_pdf.MARGIN + sum(widths[:k]), 1) for k in range(1, len(widths))}
        tall = short_rows(5)
        tall.insert(3, [' '.join(f'w{n:04d}' for n in range(1, 1201)), 'five millimeters', 'no reflux.'])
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
        """Each refused with its own reason, nothing made - and the control, the same body composed right, builds."""
        sig = signature()

        def changed(row=None, columns=SUPERFICIAL):
            return one_table([['Mid thigh', '', 'no reflux.'], *([] if row is None else [row])], columns=columns)
        width = "a table's row is not one cell per column"
        cases = {
            'a table without columns': (changed(columns=()), width),
            'a row wider than its columns': (changed(['a', 'b', 'c', 'd']), width),
            'a row narrower than its columns': (changed(['a', 'b']), width),
            'a cell with two spaces': (changed(['a', 'six  millimeters', '']),
                                       'a cell: white space the PDF would print as one space'),
            'a cell with a tab': (changed(['a', 'six\tmillimeters', '']), "a cell: changed by the PDF's filter"),
            'a cell of white space': (changed(['a', ' ', '']), 'a cell: blank, or white space at an end'),
            'a cell that is not text': (changed(['a', None, '']), 'a cell: not text'),
            'a row of no words': (changed(['', '', '']), 'a row: blank, or white space at an end'),
            'a column title that cannot print': (changed(columns=('Vein', 'Diameter ', 'Reflux')),
                                                 'a column title: blank, or white space at an end'),
            'a row that is text': ([dict(changed()[0], rows=['Mid thigh'])], "a table's row is not a list"),
        }
        for why, (sections, reason) in cases.items():
            with self.subTest(why):
                with self.assertRaises(note_document.NotPrintable) as caught:
                    note_document.build(composition(title=TABLE_TITLE, sections=sections), sig)
                self.assertEqual(caught.exception.reason, reason)
        note_document.build(composition(title=TABLE_TITLE, sections=changed(['Knee', '4 mm', ''])), sig)

    def test_a_table_document_made_otherwise_is_refused_by_every_renderer(self):
        """Each renderer checks its document again (note_document.verified): each case breaks one thing and nothing else."""
        made = self.table_document()
        table = made.sections[1]
        first, *others = table.rows

        def with_table(**changes):
            sections = list(made.sections)
            sections[1] = dataclasses.replace(table, **changes)
            return dataclasses.replace(made, sections=tuple(sections))

        def with_first(row):
            return with_table(rows=(row, *others))
        cases = {
            'a row that is not a tuple': with_first(list(first)),
            'a row wider than its columns': with_first((*first, 'at the groin')),
            'a row narrower than its columns': with_first(first[:2]),
            'a table without columns': with_table(columns=()),
            'a cell with white space at its end': with_first((first[0] + ' ', *first[1:])),
            'a cell that is not text': with_first((first[0], None, first[2])),
            'a column title with white space at its end': with_table(columns=('Vein and segment', 'Diameter ', 'Reflux')),
            'a row of no cell': with_first(('', '', '')),
            'nothing left': with_table(rows=(), items=()),
        }
        for renderer in (note_pdf, note_docx, note_text):  # the control: the document as built renders
            renderer.render(made)
        for why, changed in cases.items():
            for renderer in (note_pdf, note_docx, note_text):
                with self.subTest(why, renderer=renderer.VERSION), self.assertRaises(note_document.NotPrintable):
                    renderer.render(changed)
