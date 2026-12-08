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
# again); a value that moves without one is the alarm.
GOLDEN = {
    note_document.VERSION: 'aba480e96e3446e9ca05ffb9dab0075710aaa20f52af2322241d7716f45b9a92',
    note_pdf.VERSION: '5eb4eecf9b145ee562b141e0a73ca963a7d6e9d78ccab497245434fc614a049a',
    note_docx.VERSION: '8302277a013edaff792be45f3cbd836589cfd19a785e9059b8ea384333b312b2',
    note_text.VERSION: 'c303d46ebc951ddd81dc2147ffd82de905e7041d0a72af239f19fd5e61458125',
}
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
        self.assertEqual(measured, GOLDEN)
