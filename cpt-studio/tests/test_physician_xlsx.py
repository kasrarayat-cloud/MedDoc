"""The approved report as an Excel file (owner direction D437; studio.physician_xlsx; EXCEL-SPEC 5.1).

Synthetic data only. Every file is made in memory from a report physician_report.build makes of a synthetic snapshot
(the document titled ZZTITLEZZ, its upload named ZZFILEZZ.pdf), and read back from memory: its eight stored parts and
their exact XML, every cell's type and value, the white space the PDF prints, the characters XML forbids, the length
limit, both ends of each sheet and the frozen header, the accounting of every report field, the shape check that refuses
a report the sheet cannot carry exactly, every code point, no title or file name anywhere, the gate's problems, and what
is logged; then (5.3) the file against the approved PDF made from the same saved state, read with pypdf. Release 3
(R3-17) and 3.1 (R4-7), the second writer: each code row's later lines in columns L to N, the approved diagnoses on the
third sheet and About's corrected date and answers - on test_physician_report_r3's Scenario and on a round stored with
ICD-10 on, through the API - and the AMA's line above every sheet's closing marker. DA-27: every time is the practice's,
and each cell names the zone, which the two headings no longer do. Nothing is written to disk."""
import copy
import dataclasses
import hashlib
import io
import json
import os
import re
import time
import unicodedata
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter
from datetime import datetime, timedelta, timezone as dt_timezone
from unittest import mock

from django.test import TestCase, override_settings
from django.utils import timezone
from reportlab.platypus import Paragraph
from reportlab.platypus.paragraph import split as rl_split, strip as rl_strip

from studio import (ama, customer, decisions, exports, jobs, models, physician_report, physician_xlsx as xlsx, state,
                    zones)
from studio import physician_pdf as pdf
from studio.fable import client as fable_client
from studio.fable import result as fable_result
from tests.support import coding as f
from tests.support import rounds as r
from tests.support.report_times import NEW_YORK, PACIFIC, TIME, told
from tests.test_physician_report_r3 import CECUM, SNARE, T0, Scenario, decided

TITLE, FILE_NAME = 'ZZTITLEZZ', 'ZZFILEZZ.pdf'
NOW = datetime(2026, 11, 26, 18, 40, 0, tzinfo=dt_timezone.utc)
# How far each approval a test saves is from the one before (refutation rounds 1 and 2, exact-1 and exact-0): another
# minute, another hour and seconds either side of :30, from 22:07:11 UTC on the 2nd of a month (approval_start), and the
# fixtures approve out of row order, so on any date the suite runs a time taken from another row, from the clock, in
# another zone, rounded to the minute or with its day or hour zero-padded shows in column G, which the PDF prints on each
# row.
APPROVAL_STEP = timedelta(hours=1, minutes=1, seconds=31)
STANDARD_ORDER = ('L3', 'L5', 'L1', 'L4', 'L2')  # the order standard() approves its five lines in
AGREEMENT_ORDER = ('L4', 'L1', 'L6', 'L2', 'L5', 'L3')  # 5.3.3's six
NEW_YORK_ORDER = ('L3', 'L1', 'L5', 'L2', 'L4')  # the New York test's five
MAIN = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
RELS = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
SYNTHETIC = 'Synthetic data · Not for billing or claims'
HEADERS = ('No.', 'CPT® code', 'Modifiers', 'Units', 'Date of service', 'Approved by', 'Approved at',
           'Review type', 'Line', 'Encounter', 'Evidence in the PDF', 'Diagnoses', 'Second check suggests', 'Notes')
DX_HEADERS = ('No.', 'Letter', 'ICD-10-CM code', 'Official title', 'Line', 'ICD-10-CM release', 'Approved by',
              'Approved at', 'Review type', 'Official list note', 'Encounter')
AMA = ama.AMA_LINE  # release 3.1 (R4-7): the row above every sheet's closing marker
NO_DIAGNOSES = 'This report lists no diagnosis.'
ANSWERS = 'The answers this coding review used are in the approved PDF, not in this file.'
EVIDENCE = ("Quotations and reasons are not in this file. Column K's evidence numbers refer to any approved PDF that "
            "prints this file's report reference and whose codes table names exactly column I's lines (the Line under "
            "each code), taken in the order of column A's numbers and counting any row a filter hides; that PDF prints "
            "any quotation that was saved.")
CHARACTERS = ("Some cannot be held in a spreadsheet and are shown as �; CPT Studio's saved record keeps every "
              'character')
# Planted into a member's name and a modifier (EXCEL-SPEC 5.1): formula starters, white space at the ends, SpreadsheetML's
# escape runs, controls, what XML forbids, an emoji, a zero-width space, markup.
PLANTED = ('=HYPERLINK("http://x")', '+1', '-1', '@x', ' lead and trail ', '_x0041_', '_x005F_x0041_', 'a\tb\r\nc',
           '￾', '￿', '\ud800', '\U0001F600', '​', '<&>')
WHITE_SPACE = (['59\n'], ['25', ' 59'], ['a  b'], ['a  b'])  # white space the PDF does not print (C1-3)
DOCUMENT_SHAPED = ['59', 'pt ZZPATIENTZZ DOB 02/01/1960 MRN 4471']  # a coding review that wrote document words (C2-4)
XML_CHARS = re.compile('[\t\n\r\x20-퟿-�\U00010000-\U0010ffff]*')  # XML 1.0's Char production
NUMBER = re.compile('0|[1-9][0-9]{0,14}')
PARTS = ('[Content_Types].xml', '_rels/.rels', 'xl/workbook.xml', 'xl/_rels/workbook.xml.rels', 'xl/styles.xml',
         'xl/worksheets/sheet1.xml', 'xl/worksheets/sheet2.xml', 'xl/worksheets/sheet3.xml')
SHEET_PARTS = ('xl/worksheets/sheet1.xml', 'xl/worksheets/sheet2.xml', 'xl/worksheets/sheet3.xml')
HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
# 3.2.4's exact XML of the five parts that never vary
CONSTANT_PARTS = {
    '[Content_Types].xml': (
        HEAD + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        '<Override PartName="/xl/worksheets/sheet2.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        '<Override PartName="/xl/worksheets/sheet3.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        '<Override PartName="/xl/styles.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/></Types>'),
    '_rels/.rels': (
        HEAD + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/'
        'officeDocument" Target="xl/workbook.xml"/></Relationships>'),
    'xl/workbook.xml': (
        HEAD + f'<workbook xmlns="{MAIN}" xmlns:r="{RELS}"><bookViews><workbookView/></bookViews><sheets>'
        '<sheet name="Approved codes" sheetId="1" r:id="rId1"/><sheet name="About this file" sheetId="2" r:id="rId2"/>'
        '<sheet name="Approved diagnoses" sheetId="3" r:id="rId4"/></sheets></workbook>'),
    'xl/_rels/workbook.xml.rels': (
        HEAD + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        f'<Relationship Id="rId1" Type="{RELS}/worksheet" Target="worksheets/sheet1.xml"/>'
        f'<Relationship Id="rId2" Type="{RELS}/worksheet" Target="worksheets/sheet2.xml"/>'
        f'<Relationship Id="rId3" Type="{RELS}/styles" Target="styles.xml"/>'
        f'<Relationship Id="rId4" Type="{RELS}/worksheet" Target="worksheets/sheet3.xml"/></Relationships>'),
    'xl/styles.xml': (
        HEAD + f'<styleSheet xmlns="{MAIN}">'
        '<fonts count="2"><font><sz val="11"/><name val="Calibri"/><family val="2"/></font>'
        '<font><b/><sz val="11"/><name val="Calibri"/><family val="2"/></font></fonts>'
        '<fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill>'
        '</fills><borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'
        '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
        '<cellXfs count="4"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
        '<xf numFmtId="0" fontId="1" fillId="0" borderId="0" xfId="0" applyFont="1" quotePrefix="1"/>'
        '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0" quotePrefix="1"/>'
        '<xf numFmtId="1" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/></cellXfs>'
        '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>'),
}


def words(text: str) -> str:
    """The white space a ReportLab Paragraph prints, by ReportLab's own functions (the oracle the writer is held to)."""
    return ' '.join(rl_split(rl_strip(text)))


def xml_safe(text: str) -> str:
    return re.sub('[\ud800-\udfff￾￿]', '�', text)


def printed(value) -> str:
    """A value as its text cell must hold it: xml_safe(words(clean_text(value)))."""
    return xml_safe(words(pdf.clean_text(value)))


def unescaped(text: str) -> str:
    return re.sub('_x([0-9A-Fa-f]{4})_', lambda match: chr(int(match.group(1), 16)), text)


def parts_of(content: bytes) -> dict:
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        return {info.filename: archive.read(info) for info in archive.infolist()}


def cells_of(content: bytes) -> dict:
    """{sheet name: {reference: (kind, value, style)}}, read back as a spreadsheet reads it: a text cell's _xHHHH_ runs
    decoded and its markup unescaped (ElementTree), a number cell's value as written."""
    parts, out = parts_of(content), {}
    for name, part in zip(xlsx.SHEET_NAMES, SHEET_PARTS):
        cells = {}
        for cell in ET.fromstring(parts[part]).iter(f'{{{MAIN}}}c'):
            if cell.get('t') == 'inlineStr':
                cells[cell.get('r')] = ('text', unescaped(cell.find(f'{{{MAIN}}}is/{{{MAIN}}}t').text), int(cell.get('s')))
            else:
                cells[cell.get('r')] = ('number', cell.find(f'{{{MAIN}}}v').text, int(cell.get('s')))
        out[name] = cells
    return out


def rows_of(cells: dict) -> dict:
    """{row number: {column letters: (kind, value, style)}}."""
    out = {}
    for ref, cell in cells.items():
        letters, number = re.fullmatch('([A-Z]+)([0-9]+)', ref).groups()
        out.setdefault(int(number), {})[letters] = cell
    return out


def approval_start(now):
    """When a test's first approval is saved: 22:07:11 UTC on the 2nd of the month that holds ``now`` less 40 days, so
    every approval precedes any file a test makes at ``now``, each falls on the afternoon or evening of the 2nd in the
    United States (some on the 3rd in UTC), and the date the suite runs on changes nothing a fixture shows but summer time
    (refutation round 2, exact-0)."""
    day = (now - timedelta(days=40)).astimezone(dt_timezone.utc).date().replace(day=2)
    return datetime(day.year, day.month, day.day, 22, 7, 11, tzinfo=dt_timezone.utc)


def saved_at(decision):
    """When ``decision`` was saved, read back from its row in the database: the oracle's own source for column G, never
    the report's words or the writer's."""
    return models.CodeDecision.objects.values_list('created_at', flat=True).get(pk=decision.pk)


def pdf_rows(text: str) -> list:
    """The approved PDF's codes table as its text reads, one segment per row in order: from a row's 'NN <code> Approved
    code' to the next row's, the last up to the approval record's heading - so a check of one row never reads another's."""
    starts = [match.start() for match in re.finditer(r'(?<!\S)\d\d \S+ Approved code', text)]
    end = text.find('APPROVED BY', starts[-1]) if starts else -1
    return [text[start:stop] for start, stop in zip(starts, starts[1:] + [end if end != -1 else len(text)])]


POINTERS, SECOND = 'Diagnoses: ', 'Second check suggests: '


def line_notes(row, agent) -> tuple:
    """(L, M, N) of a code row, read from the lines the PDF prints under it (release 3): the words after 'Diagnoses: '
    and 'Second check suggests: ', and every other later line joined by a space - read from the report's own row, never
    from the writer's split."""
    later = list(row.details[3 if agent else 2:])
    pointers = next((line[len(POINTERS):] for line in later if line.startswith(POINTERS)), '')
    second = next((line[len(SECOND):] for line in later if line.startswith(SECOND)), '')
    return pointers, second, ' '.join(line for line in later if not line.startswith((POINTERS, SECOND)))


def diagnosis_values(row) -> dict:
    """A diagnosis row's cells B to J read from its PDF row (release 3): its head's letter and code, who approved it,
    its first line (when), then its official title, its line and release, the agent's marking and the official list's
    note, each by the words the PDF prints."""
    head = row.code.split(' ', 1)
    out = dict.fromkeys('BCDEFGHIJ', '')
    out.update(B=head[0] if len(head) == 2 else '', C=head[-1], G=row.label[len('Approved by '):], H=row.details[0])
    for line in row.details[1:]:
        if line.startswith('Official title: '):
            out['D'] = line[len('Official title: '):]
        elif line.startswith('Line '):
            out['E'], _, out['F'] = line[len('Line '):].partition(' · ICD-10-CM ')
        elif line == physician_report.AGENT_LINE:
            out['I'] = line
        else:
            out['J'] = line
    return out


def expected_cells(report, items) -> dict:
    """Every cell the file must hold, by EXCEL-SPEC 3.2.1's tables (an oracle written from the spec, not the writer),
    with release 3's columns, sheet and rows, and the AMA's line above every sheet's closing marker."""
    codes, about, diagnoses, replaced = {}, {}, {}, []

    def text(cells, ref, value, style=2):
        shown = printed(value)
        if shown != words(pdf.clean_text(value)):
            replaced.append(ref)
        if shown:
            cells[ref] = ('text', shown, style)

    def present(value):
        # the not-recorded words for a value that prints nothing: ink to no font, or laid out as nothing (inject-1)
        return value if value is not None and not pdf.blank(value) and printed(value) else report.not_recorded
    strip = {item.label: item.value for item in report.strip}
    scope = {label: value for label, value, _ in report.scope}
    text(codes, 'A1', report.footer_note, 1)
    noted = f'{report.addenda_note} ' if report.addenda_note else ''  # ruling DA-18
    text(codes, 'A2', f'{noted}{report.title} · {report.header_suffix} · Prepared {scope["Prepared"]}')
    for letter, header in zip('ABCDEFGHIJKLMN', HEADERS):
        text(codes, f'{letter}4', header, 1)
    for number, (row, item) in enumerate(zip(report.rows, items), start=1):
        at = number + 4
        codes[f'A{at}'] = ('number', str(number), 3)
        text(codes, f'B{at}', row.code)
        text(codes, f'C{at}', physician_report._modifier_words(item['modifiers'])[len('Modifiers: '):])
        if row.units is None:
            text(codes, f'D{at}', report.units_missing)
        elif re.fullmatch('[0-9]{1,15}', row.units):
            codes[f'D{at}'] = ('number', str(int(row.units)), 3)
        else:
            text(codes, f'D{at}', row.units)
        text(codes, f'E{at}', present(strip['Date of service']))
        text(codes, f'F{at}', physician_report._label(item['decided'].reviewer))
        text(codes, f'G{at}', row.details[0] if saved_by_double(item['decided'])
             else told(saved_at(item['decided'])))  # the test's own words for the saved time
        agent = item['decided'].reviewer_kind == models.User.AGENT
        if agent:
            text(codes, f'H{at}', row.details[2])
        text(codes, f'I{at}', item['line'])
        text(codes, f'J{at}', present(strip['Encounter']))
        text(codes, f'K{at}', row.evidence_ref)
        for letter, value in zip('LMN', line_notes(row, agent)):
            text(codes, f'{letter}{at}', value)
    text(codes, f'A{len(report.rows) + 6}', AMA)
    text(codes, f'A{len(report.rows) + 7}', report.footer_note, 1)
    text(diagnoses, 'A1', report.footer_note, 1)
    text(diagnoses, 'A2', f'{noted}Approved diagnoses (ICD-10-CM) · {report.header_suffix} · Prepared {scope["Prepared"]}')
    for letter, header in zip('ABCDEFGHIJK', DX_HEADERS):
        text(diagnoses, f'{letter}4', header, 1)
    for number, row in enumerate(report.diagnosis_rows, start=1):
        # No. is the PDF's number of the row, which continues the code rows' (refutation of the second writer, truth-0)
        diagnoses[f'A{number + 4}'] = ('number', str(len(report.rows) + number), 3)
        for letter, value in diagnosis_values(row).items():
            text(diagnoses, f'{letter}{number + 4}', present(value) if letter == 'C' else value)  # a code: always there
        text(diagnoses, f'K{number + 4}', present(strip['Encounter']))
    count = len(report.diagnosis_rows)
    note = NO_DIAGNOSES if not report.diagnoses_heading else (
        report.diagnoses_note if count else f'{report.empty_diagnoses_text} {report.diagnoses_note}')
    text(diagnoses, f'A{count + 6}', note)
    text(diagnoses, f'A{count + 7}', AMA)
    text(diagnoses, f'A{count + 8}', report.footer_note, 1)
    pairs = [('Report', report.title), ('Status', report.status_line), ('Summary', report.subtitle)]
    pairs += [(item.label, present(item.value)) for item in report.strip[1:]]
    pairs += [(report.metrics[0][1], int(report.metrics[0][0])), (report.metrics[1][1], int(report.metrics[1][0])),
              (report.metrics[2][1], report.metrics[2][0])]
    pairs += [(item.label, present(item.value)) for item in report.record]
    pairs.append(('Coding review', scope['Coding review']))
    if noted:
        pairs.append(('Addendum', report.addenda_note))
    pairs.append(('Prepared', scope['Prepared']))
    if 'Date of service' in scope:  # release 3: the review scope's corrected date
        pairs.append(('Date of service correction', scope['Date of service']))
    pairs += [('Report format', 'Excel · ' + scope['Report format'][len('PDF · '):]),
              ('Report reference', report.report_ref)]
    text(about, 'A1', report.footer_note, 1)
    at = 1
    for label, value in pairs:
        at += 1
        text(about, f'A{at}', label, 1)
        if isinstance(value, int):
            about[f'B{at}'] = ('number', str(value), 3)
        else:
            text(about, f'B{at}', value)
    if replaced:
        at += 1
        text(about, f'A{at}', 'Characters', 1)
        text(about, f'B{at}', CHARACTERS)
    if report.answers:  # release 3: where the answers are, and the PDF's addendum sentence
        at += 1
        text(about, f'A{at}', 'Answers', 1)
        text(about, f'B{at}', f'{ANSWERS} {report.answers_closing}'.strip())
    at += 1
    text(about, f'A{at}', 'Evidence', 1)
    text(about, f'B{at}', EVIDENCE)
    text(about, f'A{at + 2}', report.closing_title, 1)
    text(about, f'A{at + 3}', report.closing_text)
    text(about, f'A{at + 4}', AMA)
    text(about, f'A{at + 5}', report.footer_note, 1)
    return {'Approved codes': codes, 'About this file': about, 'Approved diagnoses': diagnoses}


def saved_by_double(decision) -> bool:
    """Whether ``decision`` is test_physician_report_r3's double (no database row to read its time back from): then
    column G is held to the PDF's own words for it, which that module's tests hold to the double's time."""
    return not isinstance(decision, models.CodeDecision)


def rezip(content: bytes, *, replace=None, add=(), drop=(), deflate=(), when=None) -> bytes:
    """``content`` packed again as the writer packs it (stored, the fixed time), with parts replaced ({name: bytes}),
    added ((name, bytes) pairs, at the end), dropped or deflated, or every entry dated ``when``."""
    parts = parts_of(content)
    parts.update(replace or {})
    names = [name for name in parts if name not in drop] + [name for name, _ in add]
    parts.update(dict(add))
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w') as archive:
        for name in names:
            info = zipfile.ZipInfo(name, date_time=when or (1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED if name in deflate else zipfile.ZIP_STORED
            archive.writestr(info, parts[name])
    return buffer.getvalue()


def planted(content: bytes, part: str, old: str, new: str) -> bytes:
    """``content`` with ``old`` replaced by ``new`` once in ``part`` - asserted to occur exactly once, so a plant that
    did not apply can never pass as a gate that missed it."""
    text = parts_of(content)[part].decode('utf-8')
    assert text.count(old) == 1, (part, old, text.count(old))
    return rezip(content, replace={part: text.replace(old, new).encode('utf-8')})


CELL_XML = re.compile(r'<c r="([A-Z]+[0-9]+)"[^>]*>.*?</c>')


def without_cells(content: bytes, part: str, refs) -> bytes:
    """``content`` with the cells ``refs`` of ``part`` left out, each found by its reference and asserted to occur
    exactly once and to be gone afterwards: every other byte the writer's own."""
    text = parts_of(content)[part].decode('utf-8')
    for ref in refs:
        found = [match.group(0) for match in CELL_XML.finditer(text) if match.group(1) == ref]
        assert len(found) == 1 and text.count(found[0]) == 1, (part, ref, len(found))
        text = text.replace(found[0], '', 1)
        assert ref not in [match.group(1) for match in CELL_XML.finditer(text)], (part, ref)
    return rezip(content, replace={part: text.encode('utf-8')})


class XlsxCase(r.CustomerCase, TestCase):
    """A document titled ZZTITLEZZ whose upload is ZZFILEZZ.pdf, coded in rounds written as studio.jobs stores them, its
    approvals saved as studio.decisions saves them; each report is built as exports.render_xlsx builds it."""

    def setUp(self):
        super().setUp()
        self.enc = self.document()
        self.approval_clock = approval_start(timezone.now()) - APPROVAL_STEP

    def document(self):
        enc = f.encounter(self.ws, self.reviewer, service_date='2026-11-02', insurance='medicare', title=TITLE)
        f.upload(enc, self.reviewer, filename=FILE_NAME)
        return enc

    def approve(self, round_, line, user, *, kind=None, action=models.CodeDecision.APPROVE):
        """A decision saved APPROVAL_STEP after the one before (the saved time is the clock's, as on a server)."""
        row = next(item for item in round_.codes if item['line'] == line)
        self.approval_clock += APPROVAL_STEP
        with mock.patch.object(timezone, 'now', return_value=self.approval_clock):
            return models.CodeDecision.objects.create(
                encounter=round_.encounter, round=round_, line=line, code=row['code'], action=action, reviewer=user,
                reviewer_kind=kind or user.actor_kind)

    def standard(self, enc=None):
        """Five approved lines - codes 45385, 00811, 0001U, G0438, 45380; units 1, none, 0, fifteen 9s and 10**15;
        modifiers [], none, ['25', '59'], ['=1+1'], none - approved by a human and an agent (a mixed review), out of row
        order (STANDARD_ORDER), and a line awaiting an answer, left out."""
        round_ = r.write_round(enc or self.enc, codes=[
            r.row('45385', 'ready', units=1, modifiers=[]),
            r.row('00811', 'ready', units=None, modifiers=None, evidence=[]),
            r.row('0001U', 'needs_review', units=0, modifiers=['25', '59']),
            r.row('G0438', 'ready', units=10 ** 15 - 1, modifiers=['=1+1']),
            r.row('45380', 'ready', units=10 ** 15, modifiers=None),
            r.row('43239', 'needs_answer', units=1)],
            citations={'L1': [{'text': 'removed with a cold snare', 'page': 2, 'source': 'reader'}]})
        users = {'L1': self.reviewer, 'L2': self.agent, 'L3': self.reviewer, 'L4': self.agent, 'L5': self.reviewer}
        for line in STANDARD_ORDER:
            self.approve(round_, line, users[line])
        return round_

    def one(self, enc=None, *, units=1, modifiers=(), user=None, code='45385'):
        round_ = r.write_round(enc or self.enc, codes=[r.row(code, 'ready', units=units, modifiers=modifiers)])
        self.approve(round_, 'L1', user or self.reviewer)
        return round_

    def built(self, enc=None, *, change=None, user=None):
        """(report, items) of the approved report of the latest round, as exports.render_xlsx builds them;
        ``change(snap, round_)`` plants values in memory first. The snapshot's release-3 part is kept as self.part."""
        enc = enc or self.enc
        round_ = state.latest_round(enc)
        snap = exports.snapshot(enc, round_, state.current_decisions(round_), 'approved', user or self.reviewer, NOW)
        if change is not None:
            change(snap, round_)
        report = physician_report.build(snap, encounter=enc, round_=round_, all_lines=len(customer.line_rows(round_)))
        self.part = snap.get('release_3')
        return report, snap['items']

    def made(self, enc=None, **kwargs):
        report, items = self.built(enc, **kwargs)
        return xlsx.write(report, items, self.part), report, items

    def assert_cells(self, content, report, items):
        got, want = cells_of(content), expected_cells(report, items)
        for sheet in xlsx.SHEET_NAMES:
            self.assertEqual(sorted(got[sheet]), sorted(want[sheet]), sheet)
            for ref in want[sheet]:
                self.assertEqual(got[sheet][ref], want[sheet][ref], (sheet, ref))


class PartsTests(XlsxCase):
    def test_the_eight_parts_in_order_stored_with_the_fixed_time_and_the_same_bytes_every_time(self):
        self.standard()
        content, report, items = self.made()
        self.assertTrue(content.startswith(b'PK\x03\x04'))
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            self.assertIsNone(archive.testzip())
            self.assertEqual(tuple(info.filename for info in archive.infolist()), PARTS)
            self.assertEqual(xlsx.PARTS, PARTS)
            for info in archive.infolist():
                with self.subTest(part=info.filename):
                    self.assertEqual(info.compress_type, zipfile.ZIP_STORED)
                    self.assertEqual(info.date_time, (1980, 1, 1, 0, 0, 0))
                    self.assertEqual((info.extra, info.comment, info.flag_bits & 0x08), (b'', b'', 0))
            self.assertEqual(archive.comment, b'')
        self.assertEqual(xlsx.write(report, items, self.part), content)  # the same report, the same bytes
        before = os.environ.get('TZ')
        try:
            os.environ['TZ'] = 'Pacific/Kiritimati'  # UTC+14: a clock or a local time read anywhere would show
            time.tzset()
            again, _, _ = self.made()
        finally:
            if before is None:
                os.environ.pop('TZ', None)
            else:
                os.environ['TZ'] = before
            time.tzset()
        self.assertEqual(again, content)
        self.assertEqual(xlsx.MEDIA_TYPE, 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        self.assertEqual(xlsx.WRITER, 'xlsx-writer@4')
        self.assertEqual(xlsx.CELL_LIMIT, 32767)


class StructureTests(XlsxCase):
    def test_every_part_is_the_exact_xml_but_for_its_computed_values(self):
        self.standard()
        content, report, items = self.made()
        parts = parts_of(content)
        for name, xml in CONSTANT_PARTS.items():
            with self.subTest(part=name):
                self.assertEqual(parts[name], xml.encode('utf-8'))
        want_cells = expected_cells(report, items)
        last, last2 = len(report.rows) + 7, max(rows_of(want_cells['About this file']))
        last3 = max(rows_of(want_cells['Approved diagnoses']))
        cols = ''.join(f'<col min="{n}" max="{n}" width="{width}" customWidth="1"/>'
                       for n, width in enumerate((6, 11, 16, 18, 16, 28, 26, 56, 7, 11, 18, 30, 30, 60), start=1))
        sheet1 = (HEAD + f'<worksheet xmlns="{MAIN}" xmlns:r="{RELS}"><dimension ref="A1:N{last}"/>'
                  '<sheetViews><sheetView tabSelected="1" workbookViewId="0"><pane ySplit="4" topLeftCell="A5" '
                  'activePane="bottomLeft" state="frozen"/><selection pane="bottomLeft" activeCell="A5" sqref="A5"/>'
                  f'</sheetView></sheetViews><sheetFormatPr defaultRowHeight="15"/><cols>{cols}</cols><sheetData/>'
                  '<pageMargins left="0.7" right="0.7" top="0.75" bottom="0.75" header="0.3" footer="0.3"/>'
                  f'<ignoredErrors><ignoredError sqref="A1:N{last}" numberStoredAsText="1"/></ignoredErrors>'
                  '</worksheet>')
        cols3 = ''.join(f'<col min="{n}" max="{n}" width="{width}" customWidth="1"/>'
                        for n, width in enumerate((6, 8, 15, 50, 7, 18, 28, 26, 56, 60, 11), start=1))
        sheet3 = (HEAD + f'<worksheet xmlns="{MAIN}" xmlns:r="{RELS}"><dimension ref="A1:K{last3}"/>'
                  '<sheetViews><sheetView workbookViewId="0"><pane ySplit="4" topLeftCell="A5" activePane="bottomLeft" '
                  'state="frozen"/><selection pane="bottomLeft" activeCell="A5" sqref="A5"/></sheetView></sheetViews>'
                  f'<sheetFormatPr defaultRowHeight="15"/><cols>{cols3}</cols><sheetData/>'
                  '<pageMargins left="0.7" right="0.7" top="0.75" bottom="0.75" header="0.3" footer="0.3"/>'
                  f'<ignoredErrors><ignoredError sqref="A1:K{last3}" numberStoredAsText="1"/></ignoredErrors>'
                  '</worksheet>')
        sheet2 = (HEAD + f'<worksheet xmlns="{MAIN}" xmlns:r="{RELS}"><dimension ref="A1:B{last2}"/>'
                  '<sheetViews><sheetView workbookViewId="0"/></sheetViews><sheetFormatPr defaultRowHeight="15"/>'
                  '<cols><col min="1" max="1" width="34" customWidth="1"/><col min="2" max="2" width="100" '
                  'customWidth="1"/></cols><sheetData/>'
                  '<pageMargins left="0.7" right="0.7" top="0.75" bottom="0.75" header="0.3" footer="0.3"/>'
                  f'<ignoredErrors><ignoredError sqref="A1:B{last2}" numberStoredAsText="1"/></ignoredErrors>'
                  '</worksheet>')
        cell = ('(?:<c r="[A-N][0-9]+" s="[12]" t="inlineStr"><is><t xml:space="preserve">[^<]+</t></is></c>'
                '|<c r="[A-N][0-9]+" s="3"><v>(?:0|[1-9][0-9]{0,14})</v></c>)')
        for name, want in zip(SHEET_PARTS, (sheet1, sheet2, sheet3)):
            with self.subTest(part=name):
                text = parts[name].decode('utf-8')
                data = re.search('<sheetData>(.*)</sheetData>', text, re.DOTALL).group(1)
                self.assertEqual(text.replace(f'<sheetData>{data}</sheetData>', '<sheetData/>'), want)
                self.assertRegex(data, f'^(?:<row r="[0-9]+">(?:{cell})+</row>)+$')  # rows of cells and nothing else
                self.assertFalse(parts[name].startswith(b'\xef\xbb\xbf'))
        for sheet in ('About this file', 'Approved diagnoses'):
            self.assertEqual(sorted(cells_of(content)[sheet]), sorted(want_cells[sheet]), sheet)

    def test_the_order_the_counts_the_references_and_the_used_ranges_hold(self):
        self.standard()
        content, report, _ = self.made()
        parts = parts_of(content)
        roots = {name: ET.fromstring(data) for name, data in parts.items()}
        self.assertEqual({name: root.tag for name, root in roots.items()}, xlsx.ROOTS)
        styles = roots['xl/styles.xml']
        self.assertEqual([child.tag.split('}')[1] for child in styles],
                         ['fonts', 'fills', 'borders', 'cellStyleXfs', 'cellXfs', 'cellStyles'])
        for child in styles:
            self.assertEqual(child.get('count'), str(len(child)), child.tag)  # counts match their children
        for name in SHEET_PARTS:
            with self.subTest(sheet=name):
                sheet = roots[name]
                self.assertEqual([child.tag.split('}')[1] for child in sheet],
                                 ['dimension', 'sheetViews', 'sheetFormatPr', 'cols', 'sheetData', 'pageMargins',
                                  'ignoredErrors'])
                cols = [(int(col.get('min')), int(col.get('max'))) for col in sheet.iter(f'{{{MAIN}}}col')]
                self.assertEqual(cols, [(n, n) for n in range(1, len(cols) + 1)])  # ascending, one each, no overlap
                previous, used = 0, (0, 0)
                for row in sheet.iter(f'{{{MAIN}}}row'):
                    number = int(row.get('r'))
                    self.assertGreater(number, previous)
                    previous, column = number, 0
                    for cell in row:
                        letters, at = re.fullmatch('([A-Z]+)([0-9]+)', cell.get('r')).groups()
                        self.assertEqual(int(at), number)
                        self.assertGreater(ord(letters) - 64, column)
                        column = ord(letters) - 64
                        self.assertLess(int(cell.get('s')), 4)
                        used = (max(used[0], column), max(used[1], number))
                ref = sheet.find(f'{{{MAIN}}}dimension').get('ref')
                self.assertEqual(ref, f'A1:{chr(64 + used[0])}{used[1]}')
                self.assertEqual(sheet.find(f'{{{MAIN}}}ignoredErrors/{{{MAIN}}}ignoredError').attrib,
                                 {'sqref': ref, 'numberStoredAsText': '1'})  # sheet 2's too (C1-5)

    def test_every_listed_element_carries_its_attributes_and_attributes_hold_only_constants_references_counts(self):
        self.standard()
        content, _, _ = self.made()
        self.assertEqual(set(xlsx.REQUIRED_ATTRIBUTES), {
            'dimension', 'sheetView', 'sheetFormatPr', 'col', 'pageMargins', 'ignoredError', 'sheet', 'cellStyle',
            'Relationship', 'Default', 'Override', 'pane', 'selection', 'row', 'c', 'xf', 'sz', 'name', 'family'})
        self.assertEqual(xlsx.REQUIRED_ATTRIBUTES['pageMargins'], ('left', 'right', 'top', 'bottom', 'header', 'footer'))
        self.assertEqual(xlsx.REQUIRED_ATTRIBUTES['sheet'], ('name', 'sheetId', 'r:id'))
        seen = set()
        constants = {'Approved codes', 'About this file', 'Approved diagnoses', 'frozen', 'bottomLeft', 'none',
                     'gray125', 'Calibri', 'Normal', 'preserve', 'inlineStr', 'rels', 'xml', 'rId1', 'rId2', 'rId3',
                     'rId4', 'xl/workbook.xml', 'worksheets/sheet1.xml', 'worksheets/sheet2.xml',
                     'worksheets/sheet3.xml', 'styles.xml', '/xl/workbook.xml', '/xl/worksheets/sheet1.xml',
                     '/xl/worksheets/sheet2.xml', '/xl/worksheets/sheet3.xml', '/xl/styles.xml'}
        computed = re.compile(r'[0-9]+(?:\.[0-9]+)?|[A-Z]{1,3}[0-9]+(?::[A-Z]{1,3}[0-9]+)?')
        for name, data in parts_of(content).items():
            for element in ET.fromstring(data).iter():
                tag = element.tag.split('}')[-1]
                for attribute in xlsx.REQUIRED_ATTRIBUTES.get(tag, ()):
                    key = f'{{{RELS}}}{attribute[2:]}' if attribute.startswith('r:') else attribute
                    self.assertIn(key, element.attrib, (name, tag, attribute))
                    seen.add(tag)
                for key, value in element.attrib.items():
                    allowed = (value in constants or computed.fullmatch(value)
                               or value.startswith('http://schemas.openxmlformats.org/')
                               or value.startswith('application/') or key.endswith('}space'))
                    self.assertTrue(allowed, (name, tag, key))
        self.assertEqual(seen, set(xlsx.REQUIRED_ATTRIBUTES))  # every listed element is written

    def test_column_d_is_as_wide_as_its_longest_value_and_no_wider_than_30(self):
        cases = ((['999999999999999', None], 17), (['12345678', '1'], 10), (['1'], 8), ([None], 11),
                 (['1' * 40], 30), (['10000000000000000'], 19))
        for units, width in cases:
            with self.subTest(units=units):
                enc = self.document()
                round_ = r.write_round(enc, codes=[r.row('45385', 'ready', units=int(u) if u else None) for u in units])
                for number in range(1, len(units) + 1):
                    self.approve(round_, f'L{number}', self.reviewer)
                content, _, _ = self.made(enc)
                col = ET.fromstring(parts_of(content)['xl/worksheets/sheet1.xml']).findall(f'.//{{{MAIN}}}col')[3]
                self.assertEqual((col.get('min'), col.get('width')), ('4', str(width)))
        self.assertEqual([xlsx.units_width(n) for n in (0, 6, 7, 15, 28, 29, 99)], [8, 8, 9, 17, 30, 30, 30])


class TypesTests(XlsxCase):
    def test_no_formula_anywhere_and_every_cell_an_inline_string_or_a_number(self):
        self.standard()
        content, _, _ = self.made()
        for name, data in parts_of(content).items():
            self.assertFalse([element for element in ET.fromstring(data).iter() if element.tag.split('}')[-1] == 'f'],
                             name)
        for name in SHEET_PARTS:
            for cell in ET.fromstring(parts_of(content)[name]).iter(f'{{{MAIN}}}c'):
                children = [child.tag.split('}')[1] for child in cell]
                if cell.get('t') == 'inlineStr':
                    self.assertIn(cell.get('s'), ('1', '2'))
                    self.assertEqual(children, ['is'])
                    self.assertEqual([child.tag.split('}')[1] for child in cell[0]], ['t'])
                else:
                    self.assertEqual(set(cell.attrib), {'r', 's'})
                    self.assertEqual((cell.get('s'), children), ('3', ['v']))
                    self.assertRegex(cell[0].text, NUMBER)
        codes = rows_of(cells_of(content)['Approved codes'])
        self.assertTrue(all(row['B'][0] == 'text' for number, row in codes.items() if number >= 5 and 'B' in row))
        self.assertEqual([codes[n]['B'][1] for n in range(5, 10)], ['45385', '00811', '0001U', 'G0438', '45380'])
        self.assertEqual([codes[n]['D'] for n in range(5, 10)],
                         [('number', '1', 3), ('text', 'Not given', 2), ('number', '0', 3),
                          ('number', '999999999999999', 3), ('text', '1000000000000000', 2)])
        self.assertEqual(codes[8]['C'], ('text', '=1+1', 2))  # text, never a formula


class ValuesTests(XlsxCase):
    def test_every_cell_is_its_fields_printed_form(self):
        self.standard()
        content, report, items = self.made()
        self.assert_cells(content, report, items)
        codes = rows_of(cells_of(content)['Approved codes'])
        self.assertEqual(codes[5]['K'], ('text', 'Evidence 01', 2))
        self.assertEqual(codes[6]['K'], ('text', 'No excerpt', 2))
        self.assertEqual(codes[6]['F'], ('text', 'Reviewbot (automated agent)', 2))
        self.assertEqual(codes[6]['H'], ('text', physician_report.AGENT_LINE, 2))
        self.assertNotIn('H', codes[5])  # a human's approval: no cell
        self.assertEqual([codes[n]['C'][1] for n in range(5, 10)], ['none', 'not given', '25, 59', '=1+1', 'not given'])

    def test_planted_names_and_modifiers_read_back_exactly_as_the_pdf_prints_them(self):
        self.standard()
        for value in PLANTED:
            with self.subTest(value=value):
                def plant(snap, round_, value=value):
                    snap['items'][0]['modifiers'] = [value]
                    snap['items'][0]['decided'].reviewer.display_name = value
                    snap['generated_by'] = value
                content, report, items = self.made(change=plant)
                self.assertEqual(xlsx.problems(content), ())
                self.assert_cells(content, report, items)
        expect = {'_x0041_': '_x0041_', '_x005F_x0041_': '_x005F_x0041_', 'a\tb\r\nc': 'a b c',
                  ' lead and trail ': 'lead and trail', '=HYPERLINK("http://x")': '=HYPERLINK("http://x")',
                  '<&>': '<&>', '\U0001F600': '\U0001F600', '​': 'Unnamed member'}
        for value, shown in expect.items():
            with self.subTest(read=value):
                def name(snap, round_, value=value):
                    snap['items'][0]['decided'].reviewer.display_name = value
                content, _, _ = self.made(change=name)
                self.assertEqual(rows_of(cells_of(content)['Approved codes'])[5]['F'], ('text', shown, 2))
                raw = parts_of(content)['xl/worksheets/sheet1.xml'].decode('utf-8')
                if value == '_x005F_x0041_':
                    self.assertIn('_x005F_x005F_x005F_x0041_', raw)  # the lookahead escape, not R4's (D-X-13)

    def test_white_space_reads_as_the_pdf_prints_it_and_a_document_shaped_modifier_travels_exactly(self):
        self.standard()
        expect = {0: '59', 1: '25, 59', 2: 'a b', 3: 'a  b'}
        for index, modifiers in enumerate(WHITE_SPACE + (DOCUMENT_SHAPED,)):
            with self.subTest(modifiers=modifiers):
                def plant(snap, round_, modifiers=modifiers):
                    snap['items'][0]['modifiers'] = list(modifiers)
                content, report, items = self.made(change=plant)
                self.assert_cells(content, report, items)
                shown = rows_of(cells_of(content)['Approved codes'])[5]['C'][1]
                self.assertEqual(shown, expect.get(index, '59, pt ZZPATIENTZZ DOB 02/01/1960 MRN 4471'))
                self.assertEqual('Line L1 · Modifiers: ' + shown, words(pdf.clean_text(report.rows[0].details[1])))
        for sheet in cells_of(content).values():
            for ref, (kind, value, _) in sheet.items():
                if kind == 'text':
                    self.assertEqual(value, words(value), ref)
                    self.assertNotIn('  ', value, ref)
                    self.assertEqual(value, value.strip(' '), ref)

    def test_words_is_reportlabs_own_strip_and_split(self):
        for text in (' a  b ', 'a  b', ' a', 'a  b', '\t59\n', '', '   ', 'a​b', 'a　b'):
            self.assertEqual(xlsx.words(text), ' '.join(rl_split(rl_strip(text))), repr(text))


class CharactersTests(XlsxCase):
    def test_what_xml_forbids_is_u_fffd_and_about_says_so(self):
        self.standard()
        for value in ('￾', '￿', '\ud800'):
            with self.subTest(value=repr(value)):
                def plant(snap, round_, value=value):
                    snap['items'][0]['modifiers'] = [f'x{value}y']
                content, _, _ = self.made(change=plant)
                self.assertEqual(rows_of(cells_of(content)['Approved codes'])[5]['C'][1], 'x�y')
                about = rows_of(cells_of(content)['About this file'])
                labels = [row['A'][1] for _, row in sorted(about.items())]
                self.assertEqual(labels[labels.index('Characters') + 1], 'Evidence')
                characters = next(row for row in about.values() if row['A'][1] == 'Characters')
                self.assertEqual(characters['B'], ('text', CHARACTERS, 2))
        content, _, _ = self.made()
        labels = [row['A'][1] for row in rows_of(cells_of(content)['About this file']).values()]
        self.assertNotIn('Characters', labels)  # nothing replaced: no row


class LengthTests(XlsxCase):
    def test_a_cell_of_32767_units_is_whole_and_one_more_unit_refuses_the_file(self):
        self.standard()
        for value, refused in (('x' * 32767, False), ('x' * 32768, True), ('x' * 32766 + '\U0001F600', True),
                               ('x' * 32765 + '\U0001F600', False), (' ' + 'y' * 32767 + ' ', False)):
            with self.subTest(length=len(value), refused=refused):
                def plant(snap, round_, value=value):
                    snap['items'][0]['modifiers'] = [value]
                report, items = self.built(change=plant)
                if refused:
                    with self.assertRaises(xlsx.Refused) as caught:
                        xlsx.write(report, items)
                    self.assertEqual(caught.exception.args, ('cell-too-long',))
                    continue
                content = xlsx.write(report, items)
                self.assertEqual(xlsx.problems(content), ())
                self.assert_cells(content, report, items)  # every cell exactly its printed form: nothing cut
                self.assertEqual(rows_of(cells_of(content)['Approved codes'])[5]['C'][1], value.strip(' '))


class EndsTests(XlsxCase):
    def test_the_marker_opens_and_closes_each_sheet_and_rows_1_to_4_hold_the_title_an_empty_row_and_the_headers(self):
        self.standard()
        content, report, _ = self.made()
        parts = parts_of(content)
        workbook = ET.fromstring(parts['xl/workbook.xml'])
        self.assertEqual(tuple(sheet.get('name') for sheet in workbook.iter(f'{{{MAIN}}}sheet')), xlsx.SHEET_NAMES)
        self.assertEqual(xlsx.SHEET_NAMES, ('Approved codes', 'About this file', 'Approved diagnoses'))
        for name, cells in cells_of(content).items():
            rows = rows_of(cells)
            with self.subTest(sheet=name):
                self.assertEqual(rows[min(rows)], {'A': ('text', SYNTHETIC, 1)})
                self.assertEqual(rows[max(rows)], {'A': ('text', SYNTHETIC, 1)})
                self.assertEqual(rows[max(rows) - 1], {'A': ('text', AMA, 2)})  # release 3.1's line above it
        codes = rows_of(cells_of(content)['Approved codes'])
        scope = dict((label, value) for label, value, _ in report.scope)
        self.assertTrue(codes[2]['A'][1].endswith(f' · Prepared {scope["Prepared"]}'))  # the table says when (C2-2)
        self.assertEqual(codes[2]['A'][1], f'Approved CPT® codes · {report.header_suffix} · Prepared {scope["Prepared"]}')
        self.assertNotIn(3, codes)  # row 3 holds no cell, so Sort and Filter find the table alone (C1-4)
        self.assertEqual([codes[4][letter][1] for letter in 'ABCDEFGHIJKLMN'], list(HEADERS))
        self.assertTrue(all(cell[2] == 1 for cell in codes[4].values()))
        self.assertEqual(codes[5]['B'][1], '45385')
        self.assertNotIn(len(report.rows) + 5, codes)  # one empty row before the AMA's line and the closing marker
        for name in ('xl/worksheets/sheet1.xml', 'xl/worksheets/sheet3.xml'):
            pane = ET.fromstring(parts[name]).find(f'.//{{{MAIN}}}pane')
            self.assertEqual(pane.attrib, {'ySplit': '4', 'topLeftCell': 'A5', 'activePane': 'bottomLeft',
                                           'state': 'frozen'}, name)
        self.assertIsNone(ET.fromstring(parts['xl/worksheets/sheet2.xml']).find(f'.//{{{MAIN}}}pane'))
        self.assertIsNone(ET.fromstring(parts['xl/worksheets/sheet3.xml']).find(f'.//{{{MAIN}}}sheetView').get(
            'tabSelected'))  # the first sheet is the one shown
        diagnoses = rows_of(cells_of(content)['Approved diagnoses'])  # a report with none: the headers and the sentence
        self.assertEqual(diagnoses[2]['A'][1], f'Approved diagnoses (ICD-10-CM) · {report.header_suffix} · Prepared '
                                               f'{scope["Prepared"]}')
        self.assertEqual([diagnoses[4][letter][1] for letter in 'ABCDEFGHIJK'], list(DX_HEADERS))
        self.assertEqual(sorted(diagnoses), [1, 2, 4, 6, 7, 8])
        self.assertEqual(diagnoses[6], {'A': ('text', NO_DIAGNOSES, 2)})


def added_to(snap, round_=None):
    """``snap`` as exports.create writes it once an addendum was signed to the document's dictated note."""
    snap['addenda'] = [{'id': 'synthetic', 'signed': '14 Jan 2027, 11:00 PM PST'}]


class AddendumTests(XlsxCase):
    """Ruling DA-18: the sentence on a signed addendum opens row 2 of both sheets that list codes, one of the four rows
    that stay in sight however far the sheet is scrolled, and has a row of its own on About; the table, its headers and
    their place are as in any other file."""

    def test_the_sentence_stands_in_the_rows_that_stay_in_sight_and_on_about(self):
        self.standard()
        said = ('An addendum to this note was signed on 14 Jan 2027, 11:00 PM PST. The codes in this report were made '
                'without it.')
        plain, _, _ = self.made()
        content, report, items = self.made(change=added_to)
        self.assertEqual(report.addenda_note, said)
        self.assertEqual(xlsx.problems(content), ())
        self.assert_cells(content, report, items)
        before, now = cells_of(plain), cells_of(content)
        for sheet in ('Approved codes', 'Approved diagnoses'):
            with self.subTest(sheet=sheet):
                kind, title, style = before[sheet].pop('A2')
                self.assertEqual(now[sheet].pop('A2'), (kind, f'{said} {title}', style))
                self.assertEqual(now[sheet], before[sheet])
        about = rows_of(now['About this file'])
        self.assertEqual([row['B'][1] for row in about.values() if row['A'][1] == 'Addendum'], [said])
        self.assertEqual(len(about), len(rows_of(before['About this file'])) + 1)
        self.assertNotIn('Addendum', [row['A'][1] for row in rows_of(before['About this file']).values()])


class FieldAccountingTests(TestCase):
    def test_every_report_and_row_field_is_placed_checked_used_or_left_out_exactly_once(self):
        report_lists = (xlsx.REPORT_PLACED, xlsx.REPORT_CHECKED, xlsx.REPORT_USED, xlsx.REPORT_LEFT_OUT)
        row_lists = (xlsx.ROW_PLACED, xlsx.ROW_CHECKED, xlsx.ROW_LEFT_OUT)
        for lists, kind in ((report_lists, pdf.PhysicianReport), (row_lists, pdf.CodeRow)):
            with self.subTest(kind=kind.__name__):
                named = [name for names in lists for name in names]
                self.assertEqual(len(named), len(set(named)), 'a field is in two lists')
                self.assertEqual(set(named), {field.name for field in dataclasses.fields(kind)})
        self.assertIn('header_title', xlsx.REPORT_LEFT_OUT)  # the title (D-X-6)
        self.assertIn('identity_line', xlsx.REPORT_LEFT_OUT)
        self.assertIn('evidence', xlsx.ROW_LEFT_OUT)  # the quotations (D-X-5)
        self.assertIn('note', xlsx.ROW_LEFT_OUT)  # the reason
        for name in ('answers_side_note', 'diagnoses_side_note'):  # release 3: the answers' words stay the PDF's
            self.assertIn(name, xlsx.REPORT_LEFT_OUT)
        self.assertNotIn('answers', xlsx.REPORT_PLACED)


class ShapeCheckTests(XlsxCase):
    def assert_refused(self, report, items, name):
        with self.assertRaises(xlsx.Refused) as caught:
            xlsx.write(report, items)
        self.assertEqual(caught.exception.args, (name,))
        self.assertIn(name, xlsx.PROBLEMS)

    def test_each_assumption_broken_once_refuses_the_file_with_its_name(self):
        self.standard()
        report, items = self.built()
        xlsx.write(report, items)  # the control: as built, it is made
        first, agent = report.rows[0], report.rows[1]

        def row(index, **changes):
            rows = list(report.rows)
            rows[index] = dataclasses.replace(rows[index], **changes)
            return dataclasses.replace(report, rows=tuple(rows))
        cases = [
            (dataclasses.replace(report, kind=pdf.DRAFT), 'report-not-approved'),
            (dataclasses.replace(report, rows=()), 'report-has-no-rows'),
            (dataclasses.replace(report, rows=report.rows[:-1]), 'rows-do-not-match-items'),
            (dataclasses.replace(report, review_title='What still needs your decision'), 'report-holds-draft-parts'),
            (dataclasses.replace(report, review_items=('Question',)), 'report-holds-draft-parts'),
            (dataclasses.replace(report, notes=('A note.',)), 'report-holds-draft-parts'),
            (row(0, code='45386'), 'code-differs'),
            (row(0, units='2'), 'units-differ'),
            (row(1, units='1'), 'units-differ'),
            (row(0, caption='CPT suggestion'), 'caption-differs'),
            (row(0, status='Rejected'), 'status-differs'),
            # text appended to each rebuilt string, or inserted inside one (C1-2)
            (row(0, label=first.label + ' for A'), 'label-differs'),
            (row(0, details=(first.details[0] + ' · first approval', first.details[1])), 'approval-time-differs'),
            (row(0, details=(first.details[0], first.details[1] + ' · Diagnoses A, B')), 'line-and-modifiers-differ'),
            (row(0, details=(first.details[0], first.details[1].replace(' · ', ' · Diagnoses A · ', 1))),
             'line-and-modifiers-differ'),
            (row(0, details=first.details + (physician_report.AGENT_LINE,)), 'agent-marking-differs'),
            (row(1, details=agent.details[:2]), 'agent-marking-differs'),
            (row(1, details=agent.details[:2] + ('Agent-executed review',)), 'agent-marking-differs'),
            (row(0, details=first.details + ('Pointer A',)), 'line-notes-differ'),
            (row(0, details=first.details + ('Diagnoses: A K63.5',)), 'line-notes-differ'),  # none in the snapshot
            (row(0, units_shown=False), 'row-kind-differs'),
            (row(0, compact_code=True), 'row-kind-differs'),
            (row(0, evidence_ref='Evidence 02'), 'evidence-ref-differs'),
            (dataclasses.replace(report, strip=report.strip[:4]), 'strip-differs'),
            (dataclasses.replace(report, strip=(pdf.LabelledValue('Patient', 'X'),) + report.strip[1:]), 'strip-differs'),
            (dataclasses.replace(report, record=report.record[:1]), 'record-differs'),
            (dataclasses.replace(report, record=report.record + (pdf.LabelledValue('Diagnoses', 'A'),)), 'record-differs'),
            (dataclasses.replace(report, scope=report.scope[:4]), 'scope-differs'),
            (dataclasses.replace(report, scope=report.scope[:4] + (('Report format', 'DOCX · x', False),)),
             'report-format-differs'),
            (dataclasses.replace(report, metrics=report.metrics[:2]), 'metrics-differ'),
            (dataclasses.replace(report, metrics=(('09', 'Approved codes'),) + report.metrics[1:]), 'metrics-differ'),
            (dataclasses.replace(report, metrics=report.metrics[:1] + (('x', 'Not approved, not listed'),)
                                 + report.metrics[2:]), 'metrics-differ'),
        ]
        for broken, name in cases:
            with self.subTest(name=name):
                self.assert_refused(broken, items, name)

    def test_a_row_whose_code_units_or_agent_marking_differs_from_its_item_refuses_the_file(self):
        self.standard()
        report, items = self.built()

        def item(index, **changes):
            changed = [dict(entry) for entry in items]
            changed[index].update(changes)
            return changed
        flipped = copy.copy(items[0]['decided'])
        flipped.reviewer_kind = models.User.AGENT
        rejected = copy.copy(items[0]['decided'])
        rejected.action = models.CodeDecision.REJECT
        for changed, name in ((item(0, code='45386'), 'code-differs'), (item(0, units=2), 'units-differ'),
                              (item(1, units=1), 'units-differ'), (item(0, decided=flipped), 'agent-marking-differs'),
                              (item(0, decided=None), 'line-not-approved'),
                              (item(0, decided=rejected), 'line-not-approved'),
                              (item(0, line='L9'), 'line-and-modifiers-differ'),
                              (item(0, modifiers=['59']), 'line-and-modifiers-differ'),
                              (items + [items[0]], 'rows-do-not-match-items')):
            with self.subTest(name=name):
                self.assert_refused(report, changed, name)
        renamed = copy.copy(items[0]['decided'])
        renamed.reviewer = copy.copy(renamed.reviewer)
        renamed.reviewer.display_name = 'Dr. Renamed'
        self.assert_refused(report, item(0, decided=renamed), 'label-differs')
        moved = copy.copy(items[0]['decided'])
        moved.created_at = items[0]['decided'].created_at.replace(year=2025)
        self.assert_refused(report, item(0, decided=moved), 'approval-time-differs')


class CodePointTests(TestCase):
    def test_every_code_point_becomes_legal_xml_changes_only_what_the_pdf_cannot_draw_and_words_is_reportlabs(self):
        illegal, drawn, split = [], [], []
        for point in range(0x110000):
            ch = chr(point)
            spaced = xlsx.words(pdf.clean_text(ch))
            safe = xlsx.xml_safe(spaced)
            if not XML_CHARS.fullmatch(safe):
                illegal.append(point)
            if safe != spaced and pdf.displayable(safe) != pdf.displayable(spaced):
                drawn.append(point)
            framed = f'a{ch}b'
            if xlsx.words(framed) != ' '.join(rl_split(rl_strip(framed))):
                split.append(point)
        self.assertEqual((illegal, drawn, split), ([], [], []))
        self.assertEqual([xlsx.xml_safe(chr(point)) for point in (0xD800, 0xDFFF, 0xFFFE, 0xFFFF, 0xFFFD, 0x41)],
                         ['�', '�', '�', '�', '�', 'A'])


class PhiTests(XlsxCase):
    def test_no_title_and_no_file_name_in_any_part_or_cell(self):
        self.standard()
        content, report, _ = self.made()
        self.assertIn(TITLE, report.header_title)  # the control: the report carries both
        self.assertIn(FILE_NAME, dict((label, value) for label, value, _ in report.scope)['Source document'])
        for name, data in parts_of(content).items():
            for word in (TITLE, 'ZZFILEZZ'):
                self.assertNotIn(word.encode(), data, (name, word))
        for sheet in cells_of(content).values():
            for ref, (_, value, _) in sheet.items():
                self.assertNotIn('ZZTITLEZZ', str(value), ref)
                self.assertNotIn('ZZFILEZZ', str(value), ref)


class GateTests(XlsxCase):
    def test_a_good_file_has_no_problem_and_each_planted_problem_is_named(self):
        self.standard()
        good, report, _ = self.made()
        self.assertEqual(xlsx.problems(good), ())
        self.assertEqual(xlsx.problems(rezip(good)), ())  # the control: packed again unchanged, still good
        sheet1, sheet2, styles = 'xl/worksheets/sheet1.xml', 'xl/worksheets/sheet2.xml', 'xl/styles.xml'
        last = len(report.rows) + 7
        last_row = f'<row r="{last}"><c r="A{last}" s="1" t="inlineStr"><is><t xml:space="preserve">{SYNTHETIC}</t></is></c></row>'
        cases = [
            (planted(good, sheet1, HEAD, HEAD + '<!DOCTYPE worksheet>'), 'doctype-or-entity'),
            (planted(good, sheet2, HEAD, HEAD + '<!DOCTYPE w [<!ENTITY x "y">]>'), 'doctype-or-entity'),
            (planted(good, sheet1, '<c r="A5" s="3"><v>1</v></c>', '<c r="A5" s="3"><f>1+1</f><v>1</v></c>'), 'formula'),
            (rezip(good, add=[('xl/sharedStrings.xml', b'<sst/>')]), 'parts-differ'),
            (rezip(good, add=[('docProps/core.xml', b'<coreProperties/>')]), 'parts-differ'),
            (rezip(good, drop=['xl/styles.xml']), 'parts-differ'),
            (planted(good, sheet1, '<c r="B5" s="2" t="inlineStr"><is><t xml:space="preserve">45385</t></is></c>',
                     '<c r="B5" s="2" t="s"><v>0</v></c>'), 'cell-type'),
            (planted(good, sheet1, '<c r="B5" s="2" t="inlineStr"><is><t xml:space="preserve">45385</t></is></c>',
                     '<c r="B5" s="2" t="str"><v>45385</v></c>'), 'cell-type'),
            (planted(good, sheet1, '<c r="B5" s="2" t="inlineStr"><is><t xml:space="preserve">45385</t></is></c>',
                     '<c r="B5" s="2" t="inlineStr"><is/></c>'), 'cell-type'),
            (planted(good, sheet1, '<c r="A5" s="3"><v>1</v></c>', '<c r="A5" s="3"><v>01</v></c>'), 'cell-type'),
            (planted(good, sheet1, '<c r="A5" s="3"><v>1</v></c>', '<c r="A5" s="2"><v>1</v></c>'), 'cell-style'),
            (planted(good, sheet1, '<row r="2">', '<row r="9">'), 'row-order'),
            (planted(good, sheet1, '<c r="B5" s="2"', '<c r="B6" s="2"'), 'cell-reference'),
            (planted(good, styles, '<cellXfs count="4">', '<cellXfs count="5"><xf numFmtId="0" fontId="0" fillId="0" '
                                                           'borderId="0" xfId="0"/>'), 'styles-count'),
            (good[:len(good) // 2], 'not-a-zip'),
            (b'%PDF-1.7 not a workbook', 'not-a-zip'),
            (rezip(good, deflate=[sheet1]), 'entry-not-stored'),
            (rezip(good, when=(2026, 11, 26, 18, 40, 0)), 'entry-time-differs'),
            (planted(good, sheet1, last_row, ''), 'synthetic-marker'),
            (planted(good, sheet2, f'<t xml:space="preserve">{SYNTHETIC}</t></is></c></row><row r="2">',
                     '<t xml:space="preserve">Synthetic data</t></is></c></row><row r="2">'), 'synthetic-marker'),
            (planted(good, sheet1, '<sheetView tabSelected="1" workbookViewId="0">', '<sheetView tabSelected="1">'),
             'attribute-missing'),
            (planted(good, sheet2, ' footer="0.3"', ''), 'attribute-missing'),
            (planted(good, sheet2, f'<ignoredErrors><ignoredError sqref="A1:B{max(rows_of(cells_of(good)["About this file"]))}" '
                                   'numberStoredAsText="1"/></ignoredErrors>', ''), 'ignored-errors'),
            (planted(good, sheet1, 'topLeftCell="A5"', 'topLeftCell="A2"'), 'pane'),
            (planted(good, sheet1, f'<dimension ref="A1:N{last}"/>', '<dimension ref="A1:N3"/>'), 'dimension'),
            # release 3.1 (R4-7): the AMA's line, exactly, above each sheet's closing marker
            (planted(good, sheet1, f'>{AMA}<', f'>{AMA.replace("2026", "2025")}<'), 'ama-line'),
            (planted(good, sheet2, f'>{AMA}<', f'>{AMA[:-1]}<'), 'ama-line'),
            (planted(good, 'xl/worksheets/sheet3.xml', f'>{AMA}<', '>CPT is a trademark.<'), 'ama-line'),
            (planted(good, 'xl/workbook.xml', 'name="About this file"', 'name="Sheet2"'), 'sheet-names'),
            (planted(good, sheet1, '<sheetFormatPr defaultRowHeight="15"/>', ''), 'child-order'),
            (planted(good, sheet1, '>45385<', '>' + 'x' * 32768 + '<'), 'cell-text-too-long'),
            (planted(good, sheet1, '>45385<', '>45385<</'), 'not-xml'),
            (rezip(good, replace={sheet2: parts_of(good)[sheet2].replace(b'Synthetic', b'Synth\xffetic', 1)}), 'not-utf8'),
        ]
        for content, name in cases:
            with self.subTest(name=name):
                found = xlsx.problems(content)
                self.assertIn(name, found)
                self.assertLessEqual(set(found), set(xlsx.PROBLEMS))
        self.assertEqual(xlsx.problems(None), ('not-a-zip',))
        self.assertEqual(xlsx.problems('PK\x03\x04'), ('not-a-zip',))

    def test_the_gate_matches_parsed_tags_never_bytes(self):
        self.standard()
        good, _, _ = self.made()
        self.assertIn(b'<f', parts_of(good)['xl/styles.xml'])  # <font> and <fill>: a byte search would refuse it
        self.assertEqual(xlsx.problems(good), ())


def repacked(content: bytes, *, comment=b'', extra=b'') -> bytes:
    """``content``'s parts packed again as the writer packs them, but with a zip comment, or an extra field on every
    entry (local and central): the bytes a container plant needs."""
    parts = parts_of(content)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w') as archive:
        for name, data in parts.items():
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type, info.external_attr, info.create_system, info.extra = (
                zipfile.ZIP_STORED, 0o600 << 16, 3, extra)
            archive.writestr(info, data)
        archive.comment = comment
    return buffer.getvalue()


class ClosedWorldGateTests(XlsxCase):
    """The gate as a closed world (refutation round 1: record-2, record-3, opens-0): every file a finding planted, each
    asserted applied and still a readable zip of well-formed parts, is refused with the problem that names its kind -
    a foreign namespace anywhere, a hidden row or column, a width or a view the writer never writes, a constant part
    changed, a zip comment, an extra field, bytes after the end, a comment, stray text, a run the writer would have
    escaped, another serialization of the same tree - and the writer's own file passes."""

    def setUp(self):
        super().setUp()
        self.standard()
        self.good, self.report, _ = self.made()

    def plant(self, part, old, new):
        return planted(self.good, part, old, new)

    def assert_refused(self, cases):
        self.assertEqual(xlsx.problems(self.good), ())  # the control: the writer's own file
        for label, content, names in cases:
            with self.subTest(plant=label):
                self.assertNotEqual(content, self.good)  # the plant applied
                with zipfile.ZipFile(io.BytesIO(content)) as archive:  # still a zip whose parts all parse
                    self.assertIsNone(archive.testzip())
                    for info in archive.infolist():
                        ET.fromstring(archive.read(info))
                found = xlsx.problems(content)
                self.assertLessEqual(set(names), set(found), found)
                self.assertLessEqual(set(found), set(xlsx.PROBLEMS))

    def test_a_cell_row_or_value_of_another_namespace_is_refused_however_it_is_declared(self):
        sheet1, b5 = 'xl/worksheets/sheet1.xml', '<c r="B5" s="2" t="inlineStr"><is><t xml:space="preserve">45385</t></is></c>'
        foreign = 'xmlns:o="urn:probe"'
        self.assert_refused([
            ('is and t foreign', self.plant(sheet1, b5, f'<c r="B5" s="2" t="inlineStr"><o:is {foreign}><o:t>45385</o:t></o:is></c>'),
             ('namespace', 'cell-type')),
            ('the cell foreign', self.plant(sheet1, b5, f'<o:c {foreign} r="B5" s="2" t="inlineStr"><is><t xml:space="preserve">45385</t></is></o:c>'),
             ('namespace', 'cell-reference')),
            ('a number cell\'s v foreign', self.plant(sheet1, '<c r="A5" s="3"><v>1</v></c>', f'<c r="A5" s="3"><o:v {foreign}>1</o:v></c>'),
             ('namespace', 'cell-type')),
            ('the row foreign', planted(self.plant(sheet1, '<row r="5">', f'<o:row {foreign} r="5">'), sheet1,
                                        '</row><row r="6">', '</o:row><row r="6">'), ('namespace', 'row-order')),
            ('a default namespace declared again', self.plant(sheet1, b5, '<c r="B5" s="2" t="inlineStr"><is xmlns="urn:probe"><t>45385</t></is></c>'),
             ('namespace', 'cell-type')),
            ('t alone foreign', self.plant(sheet1, b5, f'<c r="B5" s="2" t="inlineStr"><is><o:t {foreign}>45385</o:t></is></c>'),
             ('namespace', 'cell-type')),
            ('an attribute of another namespace', self.plant(sheet1, '<c r="B5" s="2" t="inlineStr">', f'<c r="B5" s="2" t="inlineStr" o:x="1" {foreign}>'),
             ('namespace',)),
            ('an xml: attribute, which needs no declaration', self.plant(sheet1, '<c r="B5" s="2" t="inlineStr">',
                                                                          '<c r="B5" s="2" t="inlineStr" xml:lang="en">'),
             ('namespace', 'attribute-unexpected')),
            # MAIN's own names under a prefix of their own: SpreadsheetML reads them as the same cell, but the writer
            # never declares one, and the closed world refuses what the writer does not write
            ('MAIN under another prefix', self.plant(sheet1, b5, f'<c r="B5" s="2" t="inlineStr"><x:is xmlns:x="{MAIN}"><x:t xml:space="preserve">45385</x:t></x:is></c>'),
             ('namespace', 'not-canonical')),
        ])

    def test_what_hides_a_value_or_changes_how_it_shows_is_refused(self):
        sheet1, sheet2 = 'xl/worksheets/sheet1.xml', 'xl/worksheets/sheet2.xml'
        workbook, rels, styles = 'xl/workbook.xml', 'xl/_rels/workbook.xml.rels', 'xl/styles.xml'
        hyperlink = f'{RELS}/hyperlink'
        self.assert_refused([
            ('row 5 hidden', self.plant(sheet1, '<row r="5">', '<row r="5" hidden="1">'), ('attribute-unexpected',)),
            ('column B hidden', self.plant(sheet1, '<col min="2" max="2" width="11" customWidth="1"/>',
                                           '<col min="2" max="2" width="11" customWidth="1" hidden="1"/>'), ('attribute-unexpected',)),
            ('column C zero wide', self.plant(sheet1, '<col min="3" max="3" width="16" customWidth="1"/>',
                                              '<col min="3" max="3" width="0" customWidth="1"/>'), ('attribute-unexpected',)),
            ('column A 300 wide', self.plant(sheet1, '<col min="1" max="1" width="6" customWidth="1"/>',
                                             '<col min="1" max="1" width="300" customWidth="1"/>'), ('attribute-unexpected',)),
            ('column B over column C', self.plant(sheet1, '<col min="2" max="2" width="11"', '<col min="2" max="3" width="11"'),
             ('attribute-unexpected',)),
            ('another view', self.plant(sheet1, '<sheetView tabSelected="1" workbookViewId="0">', '<sheetView tabSelected="1" workbookViewId="3">'),
             ('attribute-unexpected',)),
            ('sheet 2 selected too', self.plant(sheet2, '<sheetView workbookViewId="0"/>', '<sheetView tabSelected="1" workbookViewId="0"/>'),
             ('attribute-unexpected',)),
            ('the selection inside the frozen rows', self.plant(sheet1, 'activeCell="A5" sqref="A5"', 'activeCell="A1" sqref="A1"'),
             ('attribute-unexpected',)),
            ('an empty row', self.plant(sheet1, '</row><row r="4">', '</row><row r="3"/><row r="4">'), ('element-unexpected',)),
            ('sheet 2 hidden', self.plant(workbook, 'sheetId="2" r:id="rId2"/>', 'sheetId="2" r:id="rId2" state="hidden"/>'),
             ('constant-part-differs',)),
            ('a defined name', self.plant(workbook, '</sheets></workbook>', '</sheets><definedNames><definedName name="z">'
                                          'HYPERLINK("https://example.invalid/")</definedName></definedNames></workbook>'),
             ('constant-part-differs',)),
            ('an external link', self.plant(rels, '</Relationships>', f'<Relationship Id="rId4" Type="{hyperlink}" '
                                            'Target="https://example.invalid/?q=ZZTITLEZZ" TargetMode="External"/></Relationships>'),
             ('constant-part-differs',)),
            ('numbers shown as dates', self.plant(styles, '<xf numFmtId="1" fontId="0"', '<xf numFmtId="14" fontId="0"'),
             ('constant-part-differs',)),
            ('text without its quote prefix', self.plant(styles, 'borderId="0" xfId="0" quotePrefix="1"/>', 'borderId="0" xfId="0"/>'),
             ('constant-part-differs',)),
            ('a macro workbook', self.plant('[Content_Types].xml', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.'
                                            'main+xml', 'application/vnd.ms-excel.sheet.macroEnabled.main+xml'),
             ('constant-part-differs',)),
            ('sheet 2 not overridden', self.plant('[Content_Types].xml', '<Override PartName="/xl/worksheets/sheet2.xml" ContentType='
                                                  '"application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>', ''),
             ('constant-part-differs',)),
            ('a relationship to a missing part', self.plant(rels, 'Target="worksheets/sheet2.xml"', 'Target="worksheets/sheet9.xml"'),
             ('constant-part-differs',)),
            ('the sheets swapped', self.plant(rels, f'Target="worksheets/sheet1.xml"/><Relationship Id="rId2" Type="{RELS}/worksheet" '
                                              'Target="worksheets/sheet2.xml"', f'Target="worksheets/sheet2.xml"/><Relationship '
                                              f'Id="rId2" Type="{RELS}/worksheet" Target="worksheets/sheet1.xml"'),
             ('constant-part-differs',)),
            ('another relationship id', self.plant(workbook, 'r:id="rId2"', 'r:id="rId7"'), ('constant-part-differs',)),
            ('a size with no value', self.plant(styles, '<font><sz val="11"/>', '<font><sz/>'), ('constant-part-differs', 'attribute-missing')),
            ('a font with no name', self.plant(styles, '<font><sz val="11"/><name val="Calibri"/>', '<font><sz val="11"/><name/>'),
             ('constant-part-differs', 'attribute-missing')),
            ('a font with no family', self.plant(styles, '<name val="Calibri"/><family val="2"/></font><font><b/>',
                                                 '<name val="Calibri"/><family/></font><font><b/>'), ('constant-part-differs', 'attribute-missing')),
            ('a font past the list', self.plant(styles, '<xf numFmtId="0" fontId="1"', '<xf numFmtId="0" fontId="9"'), ('constant-part-differs',)),
            ('a count that is not the fonts\'', self.plant(styles, '<fonts count="2">', '<fonts count="5">'), ('constant-part-differs',)),
        ])

    def test_a_byte_of_the_container_the_writer_never_writes_is_refused(self):
        self.assertEqual(xlsx.problems(repacked(self.good)), ())  # the control: packed again the writer's way, still good
        self.assert_refused([
            ('a zip comment', repacked(self.good, comment=b'ZZTITLEZZ ZZFILEZZ.pdf'), ('zip-not-canonical',)),
            ('an extra field', repacked(self.good, extra=b'\x99\x99\x09\x00ZZTITLEZZ'), ('zip-not-canonical',)),
            ('bytes after the end', self.good + b'ZZTITLEZZ', ('zip-not-canonical',)),
        ])

    def test_a_comment_stray_text_an_unescaped_run_or_another_serialization_is_refused(self):
        sheet1 = 'xl/worksheets/sheet1.xml'
        self.assert_refused([
            ('a comment', self.plant(sheet1, '</row><row r="5">', '</row><!-- ZZTITLEZZ --><row r="5">'),
             ('comment-or-instruction', 'not-canonical')),
            ('an instruction', self.plant(sheet1, '</row><row r="5">', '</row><?probe ZZTITLEZZ?><row r="5">'),
             ('comment-or-instruction', 'not-canonical')),
            ('text inside a row', self.plant(sheet1, '<row r="5">', '<row r="5">ZZTITLEZZ'), ('text-unexpected',)),
            ('white space between rows', self.plant(sheet1, '</row><row r="5">', '</row>\n  <row r="5">'),
             ('text-unexpected', 'not-canonical')),
            ('a run the writer escapes', self.plant(sheet1, '>45385<', '>45385_x0001_<'), ('cell-text-escape',)),
            ('a character reference', self.plant(sheet1, '>45385<', '>&#x34;5385<'), ('not-canonical',)),
            ('single quotes', self.plant(sheet1, '<row r="5">', "<row r='5'>"), ('not-canonical',)),
            ('an end tag for an empty element', self.plant(sheet1, '<sheetFormatPr defaultRowHeight="15"/>',
                                                           '<sheetFormatPr defaultRowHeight="15"></sheetFormatPr>'), ('not-canonical',)),
        ])

    def test_a_writer_whose_constant_part_changed_makes_a_file_the_gate_refuses(self):
        """opens-0 W1: the writer's own output, with a constant part changed in the writer, is refused - the gate holds
        the design's bytes by digest, so it never compares the writer with itself."""
        real = xlsx._constant_parts

        def template():
            parts = real()
            parts['[Content_Types].xml'] = parts['[Content_Types].xml'].replace('sheet.main+xml', 'template.main+xml')
            return parts
        report, items = self.built()
        with mock.patch.object(xlsx, '_constant_parts', side_effect=template):
            changed = xlsx.write(report, items)
        self.assertIn(b'template.main+xml', parts_of(changed)['[Content_Types].xml'])
        self.assertEqual(xlsx.problems(changed), ('constant-part-differs',))
        for name, data in real().items():  # the pins are the writer's parts today
            with self.subTest(part=name):
                self.assertEqual(hashlib.sha256(data.encode('utf-8')).hexdigest(), xlsx.CONSTANT_PART_SHA256[name])
        self.assertEqual(set(xlsx.CONSTANT_PART_SHA256), set(real()))


SHEET_ROW = re.compile(r'<row r="([0-9]+)">(.*?)</row>')


def sheet_rows(sheet: str) -> list:
    """A worksheet's rows as the writer wrote them: (number, its cells' XML), in order."""
    return [(int(number), cells) for number, cells in SHEET_ROW.findall(sheet)]


def resheeted(sheet: str, rows, numbers) -> str:
    """``sheet`` holding the rows ``rows`` (cells' XML, as sheet_rows reads them) numbered ``numbers`` in order, each
    cell's reference moving with its row, and the used range (the dimension and the ignored error) following the last
    row - all written as the writer writes them, so the plant is the writer's file but for which rows it holds and how
    they are numbered."""
    assert len(rows) == len(numbers), (len(rows), len(numbers))
    data = ''.join(f'<row r="{number}">' + re.sub(r'(<c r="[A-Z]+)[0-9]+"', rf'\g<1>{number}"', cells) + '</row>'
                   for (_, cells), number in zip(rows, numbers))
    start, end = sheet.index('<sheetData>') + len('<sheetData>'), sheet.index('</sheetData>')
    out = sheet[:start] + data + sheet[end:]
    used = re.search(r'<dimension ref="(A1:[A-Z])([0-9]+)"/>', out)
    old = f'"{used.group(1)}{used.group(2)}"'
    assert out.count(old) == 2, out.count(old)  # the dimension and the ignored error
    return out.replace(old, f'"{used.group(1)}{numbers[-1]}"')


class RowNumberTests(XlsxCase):
    """The closed world's rows (the Excel lane's round-1 check, X1-11): the gate holds each worksheet's row numbers to
    the writer's own numbering for its row count - the codes sheet 1, 2, 4 to R and R + 2 for its R rows, with at least
    one code; About 1 to R - 3 and R - 1 to R + 1, with 21 to 23 rows - never only to rows that go up. A file numbered
    otherwise, with About a row count the writer never writes, or with no code row, is refused for that alone, every
    other byte of it the writer's own (packed by the writer's own _package). The second writer (release 3.1's AMA line
    above every closing marker; release 3's third sheet and About rows): the codes sheet 1, 2, 4 to R - 1, R + 1 and
    R + 2; About 1 to R - 4 and R - 2 to R + 1, with 22 to 27 rows (the 27th an Addendum row, ruling DA-18); the
    diagnoses 1, 2, 4 to R - 2 and R to R + 2."""
    SHEET1, SHEET2, SHEET3 = SHEET_PARTS

    def numbers_of(self, content) -> list:
        parts = parts_of(content)
        return [tuple(number for number, _ in sheet_rows(parts[name].decode('utf-8'))) for name in SHEET_PARTS]

    def test_every_file_the_writer_makes_is_numbered_as_the_gate_holds_it(self):
        def forbidden(snap, round_):  # a character XML forbids: About gains its Characters row
            snap['items'][0]['modifiers'] = ['x￾y']
        many = [r.row(code, 'ready', units=1) for code in ('45385', '45380', '00811', '0001U', 'G0438', '43239') * 2]
        cases = []
        for label, write, change, about in (
                ('one code, approved by a member', lambda enc: self.one(enc), None, 22),
                ('one code, approved by the agent (a Review type row)', lambda enc: self.one(enc, user=self.agent), None, 23),
                ('one code, a character XML forbids (the Characters row)', lambda enc: self.one(enc), forbidden, 23),
                ('one code, an addendum signed (the Addendum row)', lambda enc: self.one(enc), added_to, 23),
                ('five codes, a mixed review', lambda enc: self.standard(enc), None, 23),
                ('five codes, a mixed review and a character XML forbids', lambda enc: self.standard(enc), forbidden, 24),
                ('twelve codes', lambda enc: r.write_round(enc, codes=many), None, 22)):
            enc = self.document()
            round_ = write(enc)
            if label == 'twelve codes':
                for line in range(1, 13):
                    self.approve(round_, f'L{line}', self.reviewer)
            cases.append((label, enc, change, about))
        seen = set()
        for label, enc, change, about in cases:
            with self.subTest(shape=label):
                content, report, _ = self.made(enc, change=change)
                self.assertEqual(xlsx.problems(content), ())
                codes, notes, diagnoses = self.numbers_of(content)
                count = len(report.rows)
                self.assertEqual(codes, (1, 2, *range(4, count + 5), count + 6, count + 7))  # LAST = N + 7 (@2)
                self.assertEqual(codes, xlsx._row_numbers(xlsx.CODES, len(codes)))
                self.assertEqual(len(notes), about)
                self.assertEqual(notes, xlsx._row_numbers(xlsx.ABOUT, len(notes)))
                self.assertEqual(diagnoses, (1, 2, 4, 6, 7, 8))  # no diagnosis: the headers, the sentence, the close
                self.assertEqual(diagnoses, xlsx._row_numbers(xlsx.DIAGNOSES, len(diagnoses)))
                seen.add(len(notes))
        # release 3's About rows (the corrected date, the answers), on the r3 Scenario: 24, then 26 with an agent's
        # approval (a Review type row) and a character XML forbids (the Characters row), and 27 with a signed addendum
        # too (the Addendum row) - every count the gate admits
        for label, agent, forbid, added, about in (
                ('the Scenario', False, False, False, 24), ('the Scenario and an agent', True, False, False, 25),
                ('the Scenario, an agent and a character XML forbids', True, True, False, 26),
                ('the Scenario, an agent, a character XML forbids and an addendum', True, True, True, 27)):
            with self.subTest(shape=label):
                scenario = Scenario()
                if agent:
                    scenario.current['L1'] = decided(kind=models.User.AGENT)
                snap = scenario.snapshot('approved')
                if forbid:  # planted in the snapshot's item, as the forbidden() change above plants it
                    snap['items'][0]['modifiers'] = ['x\ufffey']
                if added:
                    added_to(snap)
                report = physician_report.build(snap, encounter=scenario.encounter, round_=scenario.round, all_lines=3)
                content = xlsx.write(report, snap['items'], snap['release_3'])
                self.assertEqual(xlsx.problems(content), ())
                codes, notes, diagnoses = self.numbers_of(content)
                self.assertEqual(len(notes), about)
                self.assertEqual(notes, xlsx._row_numbers(xlsx.ABOUT, len(notes)))
                self.assertEqual(diagnoses, (1, 2, 4, 5, 6, 8, 9, 10))  # two approved diagnoses
                self.assertEqual(diagnoses, xlsx._row_numbers(xlsx.DIAGNOSES, len(diagnoses)))
                seen.add(len(notes))
        self.assertEqual(seen, set(xlsx.ABOUT_ROWS))  # every About count the gate admits is one the writer makes

    def test_rows_the_writer_never_numbers_so_are_refused_for_that_alone(self):
        self.standard()
        good, report, _ = self.made()
        parts = parts_of(good)
        sheet1, sheet2 = parts[self.SHEET1].decode('utf-8'), parts[self.SHEET2].decode('utf-8')
        sheet3 = parts[self.SHEET3].decode('utf-8')
        codes, notes, diagnoses = sheet_rows(sheet1), sheet_rows(sheet2), sheet_rows(sheet3)
        self.assertEqual([number for number, _ in codes], [1, 2, 4, 5, 6, 7, 8, 9, 11, 12])
        self.assertEqual([number for number, _ in notes], [*range(1, 20), 21, 22, 23, 24])  # a mixed review: 23 rows
        self.assertEqual([number for number, _ in diagnoses], [1, 2, 4, 6, 7, 8])
        self.assertEqual(xlsx._package(parts[self.SHEET1], parts[self.SHEET2], parts[self.SHEET3]), good)  # its packing
        self.assertEqual(resheeted(sheet1, codes, [number for number, _ in codes]), sheet1)  # the helper changes nothing else
        self.assertEqual(resheeted(sheet2, notes, [number for number, _ in notes]), sheet2)
        self.assertEqual(resheeted(sheet3, diagnoses, [number for number, _ in diagnoses]), sheet3)
        pair = notes[-6]  # a label and its value after the two counts (Report reference): the same cells again
        cases = {
            # the round's check's three plants: each passed the gate at a921da4eb
            'a gap between two codes (the last moved to 12, the close to 15)': (codes, [1, 2, 4, 5, 6, 7, 8, 12, 14, 15],
                                                                                 None),
            'the last code a million rows down': (codes, [1, 2, 4, 5, 6, 7, 8, 1_000_000, 1_000_002, 1_000_003], None),
            "the closing row past Excel's last row (1,048,576)": (codes, [1, 2, 4, 5, 6, 7, 8, 9, 11, 1_048_577], None),
            'the headers in row 3, the empty row after them': (codes, [1, 2, 3, 5, 6, 7, 8, 9, 11, 12], None),
            'no empty row after the title': (codes, [1, 2, 3, 4, 5, 6, 7, 8, 10, 11], None),
            'no empty row before the AMA line': (codes, [1, 2, 4, 5, 6, 7, 8, 9, 10, 11], None),
            'an empty row between the AMA line and the marker': (codes, [1, 2, 4, 5, 6, 7, 8, 9, 11, 13], None),
            'numbered from 2': (codes, [2, 3, 5, 6, 7, 8, 9, 10, 12, 13], None),
            # with no D cell left, D as wide as the writer makes it for none (3.2.3: 8), so the rows alone differ (X2-2)
            'no code row': ([*codes[:3], *codes[-2:]], [1, 2, 4, 6, 7], 'no units'),
            "About's empty row moved up a row": (notes, [*range(1, 19), 20, 21, 22, 23, 24], 'about'),
            'About with no empty row': (notes, list(range(1, 24)), 'about'),
            'About two rows short (21, numbered as the writer would)': ([*notes[:16], *notes[18:]],
                                                                       [*range(1, 18), 19, 20, 21, 22], 'about'),
            'About five rows over (28, numbered as the writer would)': ([*notes[:18], *[pair] * 5, *notes[18:]],
                                                                        [*range(1, 25), 26, 27, 28, 29], 'about'),
            'the diagnoses with no empty row before the sentence': (diagnoses, [1, 2, 4, 5, 6, 7], 'diagnoses'),
            'the diagnoses with no empty row after the title': (diagnoses, [1, 2, 3, 5, 6, 7], 'diagnoses'),
            'the diagnoses closing a row further down': (diagnoses, [1, 2, 4, 6, 7, 9], 'diagnoses'),
        }
        for label, (rows, numbers, sheet) in cases.items():
            with self.subTest(plant=label):
                if sheet == 'about':
                    content = xlsx._package(parts[self.SHEET1], resheeted(sheet2, rows, numbers).encode('utf-8'),
                                            parts[self.SHEET3])
                elif sheet == 'diagnoses':
                    content = xlsx._package(parts[self.SHEET1], parts[self.SHEET2],
                                            resheeted(sheet3, rows, numbers).encode('utf-8'))
                else:
                    plant = resheeted(sheet1, rows, numbers)
                    if sheet == 'no units':
                        old = '<col min="4" max="4" width="18" customWidth="1"/>'
                        assert plant.count(old) == 1, plant.count(old)
                        plant = plant.replace(old, '<col min="4" max="4" width="8" customWidth="1"/>')
                    content = xlsx._package(plant.encode('utf-8'), parts[self.SHEET2], parts[self.SHEET3])
                self.assertNotEqual(content, good)
                self.assertEqual(xlsx.problems(content), ('row-numbers',))
        self.assertEqual(xlsx.problems(good), ())  # the control


class RowCellTests(XlsxCase):
    """The closed world one level down from the rows (X1-11): each row's cells only in the columns _Layout fills in that
    row, each of the type and in the style it writes there - a code, a modifier or a reviewer always text, so a code
    keeps its leading zeros (D437 (e)); No. and About's two counts always numbers, and always there; headers, labels and
    markers bold - so a cell the writer never puts in its row, or one of another type or style, is refused for that
    alone. And every cell the writer always writes is required (refutation round 2, gate-0: a file with no CPT codes was
    stored and served): only a cell whose saved free text can print nothing may be absent - a code row's modifiers (C),
    its member's name (F) and its agent marking (H) - as the writer leaves one out then. About's values are all
    required: one that prints nothing (Approved by, a member named U+1680) reads the not-recorded words (inject-1).
    Which values a row holds is the agreement tests' to hold (5.3), not the gate's."""

    def test_a_cell_the_writer_never_puts_in_its_row_or_never_so_is_refused_for_that_alone(self):
        self.standard()
        good, report, _ = self.made()
        sheet1, sheet2 = 'xl/worksheets/sheet1.xml', 'xl/worksheets/sheet2.xml'
        about = parts_of(good)[sheet2].decode('utf-8')

        def cell(ref):  # a cell of About as the writer wrote it
            return re.search(rf'<c r="{ref}"[^>]*>.*?</c>', about).group(0)
        about_rows = rows_of(cells_of(good)['About this file'])
        last = max(about_rows)
        evidence = next(number for number, row in about_rows.items() if row['A'][1] == 'Evidence')
        self.assertEqual([about_rows[9]['B'][0], about_rows[10]['B'][0]], ['number', 'number'])  # the two counts
        text = '<c r="{}" s="{}" t="inlineStr"><is><t xml:space="preserve">{}</t></is></c>'
        b5 = text.format('B5', 2, '45385')
        cases = [
            ('a cell beside the title', sheet1, '</t></is></c></row><row r="4">',
             '</t></is></c>' + text.format('B2', 2, 'ZZTITLEZZ') + '</row><row r="4">'),
            ('a code written as a number', sheet1, b5, '<c r="B5" s="3"><v>45385</v></c>'),
            ('a code with leading zeros written as a number (00811 as 811)', sheet1, text.format('B6', 2, '00811'),
             '<c r="B6" s="3"><v>811</v></c>'),
            ('No. written as text', sheet1, '<c r="A5" s="3"><v>1</v></c>', text.format('A5', 2, '1')),
            ('No. left out', sheet1, '<c r="A5" s="3"><v>1</v></c>', ''),
            ('a header not bold', sheet1, text.format('A4', 1, 'No.'), text.format('A4', 2, 'No.')),
            ('a code in bold', sheet1, b5, text.format('B5', 1, '45385')),
            ('the title in bold', sheet1, '<row r="2"><c r="A2" s="2"', '<row r="2"><c r="A2" s="1"'),
            ('a count written as text', sheet2, cell('B9'), text.format('B9', 2, '5')),
            ('a count left out', sheet2, cell('B10'), ''),
            ('a value written as a number', sheet2, cell('B2'), '<c r="B2" s="3"><v>1</v></c>'),
            ('a label not bold', sheet2, cell(f'A{evidence}'), cell(f'A{evidence}').replace(' s="1" ', ' s="2" ')),
            ('a cell beside the closing text', sheet2, cell(f'A{last - 2}') + '</row>',
             cell(f'A{last - 2}') + text.format(f'B{last - 2}', 2, 'ZZTITLEZZ') + '</row>'),
            ('the AMA line in bold', sheet2, cell(f'A{last - 1}'), cell(f'A{last - 1}').replace(' s="2" ', ' s="1" ')),
            ('a cell beside the diagnoses\' sentence', 'xl/worksheets/sheet3.xml', f'{NO_DIAGNOSES}</t></is></c></row>',
             f'{NO_DIAGNOSES}</t></is></c>' + text.format('B6', 2, 'x') + '</row>'),
        ]
        self.assertEqual(xlsx.problems(good), ())  # the control
        for label, part, old, new in cases:
            with self.subTest(plant=label):
                content = planted(good, part, old, new)
                self.assertNotEqual(content, good)
                self.assertEqual(xlsx.problems(content), ('cell-unexpected',))
        # the AMA line's row holds its one cell, so a cell beside it is the line check's too (ama-line)
        beside = planted(good, sheet2, cell(f'A{last - 1}') + '</row>',
                         cell(f'A{last - 1}') + text.format(f'B{last - 1}', 2, 'ZZTITLEZZ') + '</row>')
        self.assertEqual(xlsx.problems(beside), ('cell-unexpected', 'ama-line'))

    def test_every_cell_left_out_alone_is_refused_but_saved_free_text_the_writer_leaves_out_too(self):
        """Each cell of the writer's own file left out on its own (round 2, gate-0): refused, but for the cells the
        writer itself leaves out when their saved text prints nothing, which pass. About's Approved by value is no
        longer one of them: the writer never leaves it out (inject-1), so the gate requires it."""
        self.standard()
        good, _, _ = self.made()
        cells = cells_of(good)
        about = rows_of(cells['About this file'])
        self.assertEqual(about[12]['A'][1], 'Approved by')  # list index 11: after the marker and eleven fixed rows
        optional = {('Approved codes', f'{letter}{number}') for number in range(5, 10) for letter in 'CFH'}
        parts = dict(zip(xlsx.SHEET_NAMES, SHEET_PARTS))
        passed = []
        for sheet, sheet_cells in cells.items():
            for ref in sheet_cells:
                with self.subTest(sheet=sheet, cell=ref):
                    found = xlsx.problems(without_cells(good, parts[sheet], [ref]))
                    if (sheet, ref) in optional:
                        self.assertEqual(found, ())
                        passed.append(ref)
                    else:
                        self.assertIn('cell-unexpected', found)
        # every optional cell the file holds was tried: C and F on five rows, H on the agent's two (and About's
        # Approved by, B12, was refused above with every other About value)
        self.assertEqual(sorted(passed), sorted([*[f'{letter}{n}' for n in range(5, 10) for letter in 'CF'],
                                                 'H6', 'H8']))

    def test_cells_the_writer_always_writes_left_out_together_are_refused_for_that_alone(self):
        """Round 2's gate-0 plants (the finding's seven and its re-tester's), each the writer's own file but for the
        cells left out: refused with cell-unexpected alone - every code row reduced to No. with D's width too, since no D
        cell is left (gate-2)."""
        self.standard()
        good, _, _ = self.made()
        codes, about = rows_of(cells_of(good)['Approved codes']), rows_of(cells_of(good)['About this file'])
        row = {cells['A'][1]: number for number, cells in about.items()}
        pairs = sorted(number for number, cells in about.items() if 'B' in cells)
        counts = [number for number in pairs if about[number]['B'][0] == 'number']
        self.assertEqual(counts, [9, 10])
        sheet1, sheet2 = 'xl/worksheets/sheet1.xml', 'xl/worksheets/sheet2.xml'
        plants = {
            'every CPT code, B5 to B9: a file with no codes': (sheet1, [f'B{n}' for n in range(5, 10)]),
            'B5 alone': (sheet1, ['B5']),
            'K5 alone': (sheet1, ['K5']),
            'the header B4': (sheet1, ['B4']),
            "About's Report reference value": (sheet2, [f'B{row["Report reference"]}']),
            "About's Evidence sentence": (sheet2, [f'B{row["Evidence"]}']),
            "About's Evidence label": (sheet2, [f'A{row["Evidence"]}']),
            'every header but No.': (sheet1, [f'{letter}4' for letter in 'BCDEFGHIJK']),
            'every label of an About pair': (sheet2, [f'A{n}' for n in pairs]),
            'every About value but the two counts': (sheet2, [f'B{n}' for n in pairs if n not in counts]),
            'column G of every code row': (sheet1, [f'G{n}' for n in range(5, 10)]),
        }
        self.assertEqual(xlsx.problems(good), ())  # the control
        for label, (part, refs) in plants.items():
            with self.subTest(plant=label):
                self.assertEqual(xlsx.problems(without_cells(good, part, refs)), ('cell-unexpected',))
        reduced = without_cells(good, sheet1, [f'{letter}{n}' for n in range(5, 10) for letter in 'BCDEFGHIJK'
                                               if letter in codes[n]])
        self.assertEqual(xlsx.problems(reduced), ('cell-unexpected', 'attribute-unexpected'))

    def test_the_writers_own_files_that_leave_saved_free_text_out_pass(self):
        """The saved states in which the writer itself leaves a cell out (round 2, gate-0's re-test): a modifier the
        coding review wrote that prints nothing - U+1680 between zero-width spaces, kept by the real stage - and a
        member whose name prints nothing - U+1680 three times, which only an operator can set: the code row's F is
        left out, and About's Approved by, which the gate requires, reads the not-recorded words (inject-1). The gate
        passes both."""
        ogham, zero_width = ' ', '​'
        modifier = zero_width + ogham + zero_width
        enc = self.started(title=TITLE)
        round_ = self.code_round(enc, reader=f.reader_result([f.code('45385', 'ready', modifiers=[modifier])]),
                                 checker=f.checker_result([r.review('L1', '45385', 'agree')]))
        self.assertEqual(round_.state, models.CodingRound.DONE)
        self.assertEqual(round_.codes[0]['modifiers'], [modifier])  # kept by the real stage
        self.approve(round_, 'L1', self.reviewer)
        content, _, _ = self.made(enc)
        self.assertEqual(''.join(sorted(rows_of(cells_of(content)['Approved codes'])[5])), 'ABDEFGIJK')  # no C
        self.assertEqual(xlsx.problems(content), ())
        models.User.objects.filter(pk=self.reviewer.pk).update(display_name=ogham * 3)
        self.reviewer.refresh_from_db()
        enc = self.document()
        self.one(enc)
        content, _, _ = self.made(enc)
        about = rows_of(cells_of(content)['About this file'])
        self.assertEqual(''.join(sorted(rows_of(cells_of(content)['Approved codes'])[5])), 'ABCDEGIJK')  # no F
        self.assertEqual((about[12]['A'][1], about[12].get('B')), ('Approved by', ('text', 'Not recorded', 2)))
        self.assertEqual(xlsx.problems(content), ())

    def test_through_the_api_a_writer_that_leaves_every_code_out_makes_nothing(self):
        """End to end (round 2, gate-0, where such a file was stored and served): a writer whose file holds no CPT code
        is answered 503, with nothing stored and no export.created row."""
        self.standard()
        real = xlsx.write

        def no_codes(report, items, part=None):
            return without_cells(real(report, items, part), 'xl/worksheets/sheet1.xml',
                                 [f'B{n}' for n in range(5, 5 + len(report.rows))])
        client = self.client_for(self.reviewer)
        with mock.patch.object(xlsx, 'write', side_effect=no_codes) as written:
            made = client.post(f'/api/encounters/{self.enc.pk}/reports', data=json.dumps(
                {'kind': 'approved', 'fmt': 'xlsx', 'round': state.latest_round(self.enc).number}),
                content_type='application/json')
        self.assertEqual(written.call_count, 1)
        self.assertEqual(made.status_code, 503, made.content)
        self.assertFalse(models.ExportArtifact.objects.filter(encounter=self.enc).exists())
        self.assertFalse(models.AuditEvent.objects.filter(encounter=self.enc, event='export.created').exists())


class UnitsWidthGateTests(XlsxCase):
    """Column D's width in the gate (refutation round 2, gate-2): exactly the width the writer computes from the same
    file's D cells - 3.2.3's longest value plus two, at least 8 and at most 30 - never a range, so a file whose D is wider
    or narrower than its own values is refused for that alone, every other byte of it the writer's own."""

    D_COLUMN = re.compile(r'<col min="4" max="4" width="([0-9]+)" customWidth="1"/>')

    def width_of(self, content) -> str:
        return self.D_COLUMN.search(parts_of(content)['xl/worksheets/sheet1.xml'].decode('utf-8')).group(1)

    def rewidened(self, content, width) -> bytes:
        old = f'<col min="4" max="4" width="{self.width_of(content)}" customWidth="1"/>'
        return planted(content, 'xl/worksheets/sheet1.xml', old, f'<col min="4" max="4" width="{width}" customWidth="1"/>')

    def test_every_width_but_the_one_its_d_cells_give_is_refused(self):
        self.standard()
        good, _, _ = self.made()
        self.assertEqual(self.width_of(good), '18')  # D9 is the sixteen digits of 10**15, written as text, plus two
        for width in [*map(str, range(41)), '18.0', '018', ' 18', '18 ']:
            with self.subTest(width=width):
                self.assertEqual(xlsx.problems(self.rewidened(good, width)),
                                 () if width == '18' else ('attribute-unexpected',))

    def test_the_width_is_its_own_d_cells_in_every_shape_the_writer_makes(self):
        for label, units, width in (('one digit', 1, '8'), ('no units: Not given', None, '11'),
                                    ('eight digits', 12345678, '10'), ('fifteen digits, a number', 10 ** 15 - 1, '17'),
                                    ('forty digits, text', 10 ** 39, '30')):
            with self.subTest(shape=label):
                enc = self.document()
                self.one(enc, units=units)
                content, _, _ = self.made(enc)
                self.assertEqual(self.width_of(content), width)  # min(30, max(8, longest + 2)), written out
                self.assertEqual(xlsx.problems(content), ())
                for other in ('8', '17', '30'):
                    if other != width:
                        self.assertEqual(xlsx.problems(self.rewidened(content, other)), ('attribute-unexpected',))

    def test_the_widest_value_changed_with_the_width_left_is_refused(self):
        self.standard()
        good, _, _ = self.made()
        shorter = planted(good, 'xl/worksheets/sheet1.xml', '<t xml:space="preserve">1000000000000000</t>',
                          '<t xml:space="preserve">100000000000000</t>')  # D9 one digit shorter: D's longest is 15
        self.assertEqual(xlsx.problems(shorter), ('attribute-unexpected',))
        self.assertEqual(xlsx.problems(self.rewidened(shorter, '17')), ())  # as wide as the writer makes 15 digits


class LoggedTests(TestCase):
    def test_what_is_logged_is_a_fixed_name_or_a_type_never_a_value(self):
        self.assertEqual(xlsx.logged_name(xlsx.Refused('cell-too-long')), 'cell-too-long')
        self.assertEqual(xlsx.logged_name(xlsx.Refused('label-differs')), 'label-differs')
        self.assertEqual(xlsx.logged_name(xlsx.Refused('ZZTITLEZZ')), 'Refused')  # a name outside PROBLEMS
        self.assertEqual(xlsx.logged_name(xlsx.Refused()), 'Refused')
        self.assertEqual(xlsx.logged_name(xlsx.Refused('cell-too-long', 'ZZTITLEZZ')), 'Refused')
        self.assertEqual(xlsx.logged_name(xlsx.Refused(['cell-too-long'])), 'Refused')
        self.assertEqual(xlsx.logged_name(KeyError('ZZTITLEZZ')), 'KeyError')
        self.assertEqual(xlsx.logged_name(ValueError('ZZFILEZZ.pdf')), 'ValueError')
        self.assertEqual(len(xlsx.PROBLEMS), len(set(xlsx.PROBLEMS)))
        self.assertTrue(all(re.fullmatch('[a-z0-9-]+', name) for name in xlsx.PROBLEMS))


@override_settings(EXPORT_LIMIT_PER_MEMBER=(10_000, 600), EXPORT_LIMIT_PER_WORKSPACE=(10_000, 3600))
class AgreementTests(XlsxCase):
    """The Excel file against the approved PDF made from the same saved state (EXCEL-SPEC 5.3, L-EXACT's tests): one
    report object; every cell of the codes in the PDF's own words, and the differences exactly section 1's list; the
    stored pair; the insurance read as the PDF reads it; the agent marking of the decision, not of the member."""

    def setUp(self):
        super().setUp()
        self.client = self.client_for(self.reviewer)

    def make(self, enc, fmt):
        number = state.latest_round(enc).number
        made = self.client.post(f'/api/encounters/{enc.pk}/reports', data=json.dumps(
            {'kind': 'approved', 'fmt': fmt, 'round': number}), content_type='application/json')
        self.assertIn(made.status_code, (200, 201), made.content)
        got = self.client.get(made.json()['download_url'])
        self.assertEqual(got.status_code, 200)
        return made.json(), got.content

    def pdf_text(self, data: bytes) -> str:
        """Every page's text as pypdf extracts it, with its white space normalised the way the PDF prints it (ReportLab's
        strip and split): on the PDF's side only, where extraction adds its own."""
        return words(' '.join(r.pdf_pages(data)))

    def test_the_pdf_and_the_excel_file_are_drawn_from_one_report_object(self):
        self.standard()
        round_ = state.latest_round(self.enc)
        snap = exports.snapshot(self.enc, round_, state.current_decisions(round_), 'approved', self.reviewer, NOW)
        with mock.patch.object(pdf, 'render_report', wraps=pdf.render_report) as drawn, \
                mock.patch.object(xlsx, 'write', wraps=xlsx.write) as written:
            exports.render_pdf(snap, self.enc, round_)
            exports.render_xlsx(snap, self.enc, round_)
        self.assertEqual((drawn.call_count, written.call_count), (1, 1))
        self.assertEqual(drawn.call_args.args[0], written.call_args.args[0])  # a frozen dataclass: every field
        self.assertIs(written.call_args.args[1], snap['items'])
        self.assertIs(written.call_args.args[2], snap['release_3'])  # release 3's part, the one the report was drawn from

    def test_every_cell_of_the_codes_is_the_pdfs_own_words_and_the_differences_are_section_1s(self):
        round_ = r.write_round(self.enc, codes=[
            r.row('45385', 'ready', units=1, modifiers=[]),
            r.row('00811', 'ready', units=None, modifiers=None, evidence=[]),
            r.row('0001U', 'needs_review', units=0, modifiers=['59\n']),
            r.row('G0438', 'ready', units=12, modifiers=['25', ' 59']),
            r.row('45380', 'ready', units=2, modifiers=['a  b']),
            r.row('45378', 'ready', units=1, modifiers=['a  b']),
            r.row('43239', 'needs_answer', units=1)],
            citations={'L1': [{'text': 'removed with a cold snare', 'page': 2, 'source': 'reader'}]})
        users = {'L1': self.reviewer, 'L2': self.agent, 'L3': self.reviewer, 'L4': self.agent, 'L5': self.reviewer,
                 'L6': self.reviewer}
        for line in AGREEMENT_ORDER:
            self.approve(round_, line, users[line])
        by_line = dict(models.CodeDecision.objects.filter(round=round_).values_list('line', 'created_at'))
        moment = timezone.now() + timedelta(minutes=5)  # two requests, no decision between, one Prepared time
        with mock.patch.object(timezone, 'now', return_value=moment):
            _, pdf_data = self.make(self.enc, 'pdf')
            _, xlsx_data = self.make(self.enc, 'xlsx')
        text = self.pdf_text(pdf_data)
        own = pdf_rows(text)  # each cell is read in its own row of the PDF; E and J are printed once, in the strip
        self.assertEqual(len(own), 6)
        cells = cells_of(xlsx_data)
        codes = rows_of(cells['Approved codes'])
        self.assertEqual(max(codes), 6 + 7)  # the AMA's line and the marker after the six codes' empty row
        for number in range(5, 11):
            for letter, (kind, value, _) in codes[number].items():
                with self.subTest(cell=f'{letter}{number}'):
                    if kind == 'number':  # No. as the PDF's two digits, Units as written
                        shown = f'{int(value):02d}' if letter == 'A' else value
                    else:
                        self.assertEqual(value, words(value))  # C1-3: the word form, as the PDF prints it
                        # the PDF prints a no-break space as one (the report font has its glyph), and its text layer
                        # gives it back as a plain space (measured with pypdf): read so, it is the same word form
                        shown = words(pdf.displayable(value).replace('\u00a0', ' '))
                    self.assertIn(shown, text if letter in 'EJ' else own[number - 5])
        # each G cell is its own line's saved time, in the test's own words (refutation round 2, exact-0)
        self.assertEqual([codes[n]['I'][1] for n in range(5, 11)], [f'L{n}' for n in range(1, 7)])
        self.assertEqual([codes[n]['G'][1] for n in range(5, 11)],
                         [told(by_line[codes[n]['I'][1]]) for n in range(5, 11)])
        self.assertEqual([codes[n]['C'][1] for n in range(5, 11)], ['none', 'not given', '59', '25, 59', 'a b',
                                                                    'a  b'])
        # the sheet-only words: row 2 (a join of three PDF strings), the headers, the labels of the values the PDF
        # prints without one, and the Evidence sentence; Report format reads Excel where the PDF reads PDF
        row2 = codes[2]['A'][1]
        title, suffix, prepared = row2.split(' · ', 1)[0], row2.split(' · ')[1:3], row2.split(' · Prepared ', 1)[1]
        for piece in (title, ' · '.join(suffix), f'Prepared {prepared}'):
            self.assertIn(piece, text)
        about = rows_of(cells['About this file'])
        for number, row in sorted(about.items()):
            with self.subTest(about=number):
                if 'B' not in row:  # the marker, the closing title and text
                    self.assertIn(pdf.displayable(row['A'][1]), text)
                    continue
                label, (kind, value, _) = row['A'][1], row['B']
                if label in ('Evidence', 'Characters'):
                    continue
                if label == 'Report format':
                    self.assertEqual(value, 'Excel · cpt-studio-customer-export@3')
                    self.assertIn('PDF · cpt-studio-customer-export@3', text)
                    continue
                self.assertIn(f'{int(value):02d}' if kind == 'number' else pdf.displayable(value), text)
                if label not in ('Report', 'Status', 'Summary', 'Report reference'):  # the PDF's own label
                    self.assertIn(label.upper(), text.upper())

    def test_each_row_s_approval_time_is_its_own_in_the_practice_s_zone_as_its_pdf_row_prints_it(self):
        """Column G (refutation rounds 1 and 2, exact-1 and exact-0; DA-27): five approvals each a minute and an hour from
        the one before, saved out of row order, across midnight UTC on one day of the practice, which is in New York; both
        files made with Django's zone and the process's TZ set to Pacific time. Each G cell is its own line's approval, in
        New York's time, in the test's own words, exactly as that row of the PDF prints it."""
        zones.change(self.ws, 'America/New_York')
        codes = ('45385', '45380', '43239', '45378', '0001U')
        round_ = r.write_round(self.enc, codes=[r.row(code, 'ready') for code in codes])
        users = {'L1': self.reviewer, 'L2': self.agent, 'L3': self.reviewer, 'L4': self.reviewer, 'L5': self.agent}
        for line in NEW_YORK_ORDER:
            self.approve(round_, line, users[line])
        by_line = dict(models.CodeDecision.objects.filter(round=round_).values_list('line', 'created_at'))
        moments = [by_line[f'L{number}'] for number in range(1, 6)]  # row n's own line's saved time, in row order
        self.assertNotEqual(moments, sorted(moments))  # saved out of row order: another row's time shows
        utc = [moment.astimezone(dt_timezone.utc) for moment in moments]
        self.assertEqual(len({(moment.date(), moment.hour, moment.minute) for moment in utc}), 5)  # five minutes, hours
        self.assertEqual(len({moment.hour for moment in utc}), 5)
        self.assertEqual(len({moment.date() for moment in utc}), 2)  # midnight UTC between them ...
        self.assertEqual(len({moment.astimezone(NEW_YORK).date() for moment in moments}), 1)  # ... on one day there
        before = os.environ.get('TZ')
        try:
            os.environ['TZ'] = 'America/Los_Angeles'
            time.tzset()
            with timezone.override(PACIFIC):
                _, pdf_data = self.make(self.enc, 'pdf')
                _, xlsx_data = self.make(self.enc, 'xlsx')
        finally:
            if before is None:
                os.environ.pop('TZ', None)
            else:
                os.environ['TZ'] = before
            time.tzset()
        own = pdf_rows(self.pdf_text(pdf_data))
        rows = rows_of(cells_of(xlsx_data)['Approved codes'])
        self.assertEqual([rows[number]['B'][1] for number in range(5, 10)], list(codes))
        self.assertEqual([rows[number]['I'][1] for number in range(5, 10)], [f'L{number}' for number in range(1, 6)])
        self.assertEqual([rows[number]['G'][1] for number in range(5, 10)],
                         [told(by_line[rows[number]['I'][1]], NEW_YORK) for number in range(5, 10)])
        for index, moment in enumerate(moments):
            with self.subTest(row=index + 5):
                self.assertIn(told(moment, NEW_YORK), own[index])  # the PDF prints it on that row ...
                for other, elsewhere in enumerate(moments):  # ... and no other row's time
                    if other != index:
                        self.assertNotIn(told(elsewhere, NEW_YORK), own[index])

    def test_the_stored_pair_is_current_and_lists_the_same_codes_in_the_same_order(self):
        self.standard()
        pdf_row, pdf_data = self.make(self.enc, 'pdf')
        xlsx_row, xlsx_data = self.make(self.enc, 'xlsx')
        listed = {item['id']: item['current'] for item in self.client.get(f'/api/encounters/{self.enc.pk}').json()['reports']}
        self.assertEqual(listed, {pdf_row['id']: True, xlsx_row['id']: True})
        text = self.pdf_text(pdf_data)
        codes = rows_of(cells_of(xlsx_data)['Approved codes'])
        self.assertEqual(re.findall(r'(?<!\S)\d\d (\S+) Approved code', text), [codes[n]['B'][1] for n in range(5, 10)])
        strip = {row['A'][1]: row['B'][1] for row in rows_of(cells_of(xlsx_data)['About this file']).values()
                 if 'B' in row}
        for label in ('Date of service', 'Insurance', 'Specialty', 'Encounter', 'Approved by', 'Approval record',
                      'Review type'):
            self.assertIn(strip[label], text, label)

    def test_a_context_with_no_insurance_reads_not_recorded_as_the_pdf_does_not_the_snapshots_not_given(self):
        round_ = self.one()
        models.CodingRound.objects.filter(pk=round_.pk).update(context={'service_date': '2026-11-02'})
        round_.refresh_from_db()
        snap = exports.snapshot(self.enc, round_, state.current_decisions(round_), 'approved', self.reviewer, NOW)
        self.assertEqual(snap['insurance'], 'Not given')  # the snapshot's default, which neither file reads
        _, pdf_data = self.make(self.enc, 'pdf')
        _, xlsx_data = self.make(self.enc, 'xlsx')
        about = {row['A'][1]: row.get('B') for row in rows_of(cells_of(xlsx_data)['About this file']).values()}
        self.assertEqual(about['Insurance'], ('text', 'Not recorded', 2))
        text = self.pdf_text(pdf_data)
        start = text.index('DOCUMENT DATE OF SERVICE INSURANCE SPECIALTY ENCOUNTER')
        strip = text[start:text.index('APPROVED CODES', start)]  # up to the codes' heading
        self.assertIn('Not recorded', strip)
        self.assertNotIn('Not given', strip)

    def test_the_agent_marking_is_the_decisions_own_whatever_the_member_is_now(self):
        round_ = r.write_round(self.enc, codes=[r.row('45385', 'ready'), r.row('45380', 'ready')])
        self.approve(round_, 'L1', self.reviewer, kind=models.User.AGENT)  # recorded as an agent's by a human member
        self.approve(round_, 'L2', self.agent, kind=models.User.HUMAN)  # recorded as a human's by an agent member
        report, items = self.built()
        codes = rows_of(cells_of(xlsx.write(report, items, self.part))['Approved codes'])
        for number, row in enumerate(report.rows, start=5):
            with self.subTest(row=number):
                self.assertEqual(codes[number]['F'][1], row.label[len('Approved by '):])
                self.assertEqual(codes[number].get('H', (None, None))[1], row.details[2] if len(row.details) == 3 else None)
        self.assertEqual((codes[5]['F'][1], codes[5]['H'][1]), (self.reviewer.label(), physician_report.AGENT_LINE))
        self.assertEqual(codes[6]['F'][1], 'Reviewbot (automated agent)')
        self.assertNotIn('H', codes[6])
        text = self.pdf_text(self.make(self.enc, 'pdf')[1])
        self.assertIn(f'Approved by {self.reviewer.label()}', text)
        self.assertEqual(text.count(physician_report.AGENT_LINE), 2)  # its row, and the record's Review type


class ApprovalClockTests(TestCase):
    """The fixtures' approval clock on every date the suite may run (refutation round 2, exact-0: a zero-padded day was
    caught only on some dates, a rounded minute and another row's time on none). For each hour of a year from today's
    date: every approval precedes the run by weeks; each falls on a day and at an hour of one digit in Pacific time, which
    the fixtures' practice has, so one that is zero-padded shows; some of the first five has seconds past :30, so a time
    rounded to the minute shows; each fixture's order gives some row a time that is not the n-th earliest, so a row given
    another row's time shows; and the New York test's spread holds."""

    def test_on_every_date_each_wrong_form_of_column_g_shows_and_every_approval_precedes_the_run(self):
        start = datetime.combine(timezone.now().date(), datetime.min.time(), tzinfo=dt_timezone.utc)
        for hours in range(366 * 24):
            run = start + timedelta(hours=hours)
            moments = [approval_start(run) + number * APPROVAL_STEP for number in range(6)]
            self.assertLess(max(moments), run - timedelta(days=30), run)
            there = [moment.astimezone(PACIFIC) for moment in moments]
            self.assertTrue(all(moment.day < 10 and moment.hour % 12 < 10 for moment in there), run)
            self.assertTrue(any(moment.second >= 30 for moment in moments[:5]), run)
            for order in (STANDARD_ORDER, AGREEMENT_ORDER, NEW_YORK_ORDER):
                own = dict(zip(order, moments))
                rows = [own[f'L{number}'] for number in range(1, len(order) + 1)]
                self.assertNotEqual([told(moment) for moment in rows], [told(moment) for moment in sorted(rows)],
                                    (run, order))
            five = moments[:5]
            self.assertEqual(len({(moment.date(), moment.hour, moment.minute) for moment in five}), 5, run)
            self.assertEqual(len({moment.hour for moment in five}), 5, run)
            self.assertEqual(len({moment.date() for moment in five}), 2, run)
            self.assertEqual(len({moment.astimezone(NEW_YORK).date() for moment in five}), 1, run)


class TickingClock:
    """timezone.now for a test: each read is one millisecond after the last, from ``start``, so every saved time follows
    the one before (a decision made after a file is after it, as on a real clock) and the minute is the one chosen."""

    def __init__(self, start):
        self.at = start

    def __call__(self):
        self.at += timedelta(milliseconds=1)
        return self.at


@override_settings(EXPORT_LIMIT_PER_MEMBER=(10_000, 600), EXPORT_LIMIT_PER_WORKSPACE=(10_000, 3600))
class EvidenceSentenceTests(XlsxCase):
    """About's Evidence sentence names the PDFs its numbers refer to (refutation round 1, exact-0; the re-tester's three
    probes, here on a patched clock): an approved PDF that prints the file's report reference and whose codes table
    names exactly column I's lines, taken in the order of column A's numbers and counting any row a filter hides (round
    2, exact-1: Sort and Filter change the order and which rows show, and column A moves with its row). Approve L1, make
    the approved PDF, undo L1, approve L2, then make the Excel file and the approved PDF again - all through the API and,
    but in the control, within one UTC minute, where the Approval record (a count and a minute) the sentence used to
    name reads the same in both PDFs. Every PDF the sentence names must number row 5's line as its Evidence 01, with
    that line's quotation; and, sorted or filtered, every row's number its own code's entry."""

    LINE = re.compile(r'Line (L\d+) · Modifiers')
    QUOTES = {'L1': 'ALPHAQUOTE cold snare removal', 'L2': 'BRAVOQUOTE separate lesion removal'}

    def setUp(self):
        super().setUp()
        self.client = self.client_for(self.reviewer)

    def make(self, fmt):
        number = state.latest_round(self.enc).number
        made = self.client.post(f'/api/encounters/{self.enc.pk}/reports', data=json.dumps(
            {'kind': 'approved', 'fmt': fmt, 'round': number}), content_type='application/json')
        self.assertEqual(made.status_code, 201, made.content)  # made, never a stored copy answered again
        got = self.client.get(made.json()['download_url'])
        self.assertEqual(got.status_code, 200)
        return got.content

    def sequence(self, codes, *, new_minute=False):
        """(the first PDF, the Excel file, the second PDF) of the swap, each through the API on a ticking clock."""
        quotes = {line: [{'text': quote, 'page': 2, 'source': 'reader'}] for line, quote in self.QUOTES.items()}
        r.write_round(self.enc, codes=[r.row(code, 'ready', modifiers=modifiers) for code, modifiers in codes],
                      citations=quotes)
        clock = TickingClock((timezone.now() + timedelta(minutes=2)).replace(second=1, microsecond=0))
        with mock.patch.object(timezone, 'now', side_effect=clock):
            self.assertEqual(self.decide(self.enc, 'L1', codes[0][0], 'approve').status_code, 201)
            first = self.make('pdf')
            if new_minute:
                clock.at += timedelta(minutes=1)
            self.assertEqual(self.decide(self.enc, 'L1', codes[0][0], 'revoke').status_code, 201)
            self.assertEqual(self.decide(self.enc, 'L2', codes[1][0], 'approve').status_code, 201)
            book, second = self.make('xlsx'), self.make('pdf')
        moments = list(models.CodeDecision.objects.filter(encounter=self.enc).values_list('created_at', flat=True))
        moments += list(models.ExportArtifact.objects.filter(encounter=self.enc).values_list('created_at', flat=True))
        minutes = {moment.astimezone(dt_timezone.utc).replace(second=0, microsecond=0) for moment in moments}
        self.assertEqual(len(minutes), 2 if new_minute else 1)
        return first, book, second

    def about_of(self, book) -> dict:
        rows = rows_of(cells_of(book)['About this file']).values()
        return {row['A'][1]: row.get('B', (None, None))[1] for row in rows}

    def text_of(self, data: bytes) -> str:
        return r.pdf_words(data)

    def table(self, book) -> list:
        """The codes table's rows as Sort and Filter take them - row 4's headers over one row per code - each
        {column: value}, in the order the file holds them."""
        codes = rows_of(cells_of(book)['Approved codes'])
        return [{letter: cell[1] for letter, cell in codes[number].items()} for number in sorted(codes)
                if number >= 5 and 'I' in codes[number]]

    def named_by(self, book, rows, pdf_text) -> bool:
        """Whether the sentence names this PDF, for the table's ``rows`` however a member has sorted them and whichever a
        filter hides: the PDF prints the file's report reference, and its codes table names exactly column I's lines of
        every row, in the order of column A's numbers."""
        lines = [row['I'] for row in sorted(rows, key=lambda row: int(row['A']))]
        return self.about_of(book)['Report reference'] in pdf_text and self.LINE.findall(pdf_text) == lines

    def named(self, book, pdf_text) -> bool:
        return self.named_by(book, self.table(book), pdf_text)

    def entry(self, text, number) -> str:
        """The PDF's evidence entry numbered ``number`` ('01'), up to the next entry: its code and its quotation."""
        heads = list(re.finditer(r'(?<!\S)(\d\d) (\S+) / Approved by', text))
        found = [index for index, head in enumerate(heads) if head.group(1) == number]
        self.assertEqual(len(found), 1, number)
        end = heads[found[0] + 1].start() if found[0] + 1 < len(heads) else len(text)
        return text[heads[found[0]].start():end]

    def assert_named_pdfs_number_row_5s_line(self, book, texts):
        codes = rows_of(cells_of(book)['Approved codes'])
        code, line, number = codes[5]['B'][1], codes[5]['I'][1], codes[5]['K'][1]
        self.assertEqual(number, 'Evidence 01')
        named = [text for text in texts if self.named(book, text)]
        self.assertTrue(named, 'the sentence names no PDF at all')
        for text in named:
            self.assertEqual(re.findall(r'(?<!\S)01 (\S+) / Approved by', text), [code])
            self.assertIn(self.QUOTES[line], text)
            self.assertNotIn(self.QUOTES['L1' if line == 'L2' else 'L2'], text)
        return named

    def test_the_sentence_names_the_numbering_s_own_keys_never_the_approval_record(self):
        self.assertIn("this file's report reference", xlsx.EVIDENCE_NOTE)
        self.assertIn("names exactly column I's lines", xlsx.EVIDENCE_NOTE)
        # the order a sort cannot change, and the rows a filter hides (round 2, exact-1)
        self.assertIn("taken in the order of column A's numbers and counting any row a filter hides", xlsx.EVIDENCE_NOTE)
        self.assertNotIn('in this order', xlsx.EVIDENCE_NOTE)
        self.assertNotIn('Approval record', xlsx.EVIDENCE_NOTE)

    def test_two_codes_swapped_within_one_minute_only_the_pdf_that_numbers_them_so_is_named(self):
        first, book, second = self.sequence([('45385', ()), ('45380', ())])
        codes = rows_of(cells_of(book)['Approved codes'])
        self.assertEqual([codes[5][letter][1] for letter in 'BCIK'], ['45380', 'none', 'L2', 'Evidence 01'])
        about = self.about_of(book)
        self.assertEqual(about['Evidence'], xlsx.EVIDENCE_NOTE)
        texts = [self.text_of(first), self.text_of(second)]
        # the defect's own window: the Approval record reads the same in both PDFs, and the first numbers 45385 as 01
        self.assertTrue(all(about['Approval record'] in text for text in texts))
        self.assertEqual(re.findall(r'(?<!\S)01 (\S+) / Approved by', texts[0]), ['45385'])
        self.assertEqual(self.assert_named_pdfs_number_row_5s_line(book, texts), [texts[1]])

    def test_one_code_on_two_lines_within_one_minute_the_line_tells_the_pdfs_apart(self):
        first, book, second = self.sequence([('45385', ()), ('45385', ('59',))])
        codes = rows_of(cells_of(book)['Approved codes'])
        self.assertEqual([codes[5][letter][1] for letter in 'BCIK'], ['45385', '59', 'L2', 'Evidence 01'])
        texts = [self.text_of(first), self.text_of(second)]
        self.assertEqual(re.findall(r'(?<!\S)01 (\S+) / Approved by', texts[0]), ['45385'])  # the same code at 01 ...
        self.assertIn(self.QUOTES['L1'], texts[0])  # ... with the other line's quotation
        self.assertEqual(self.assert_named_pdfs_number_row_5s_line(book, texts), [texts[1]])

    def test_control_a_new_minute_between_the_files_the_sentence_still_names_only_the_second_pdf(self):
        first, book, second = self.sequence([('45385', ()), ('45380', ())], new_minute=True)
        texts = [self.text_of(first), self.text_of(second)]
        self.assertNotIn(self.about_of(book)['Approval record'], texts[0])  # here even the old key told them apart
        self.assertEqual(self.assert_named_pdfs_number_row_5s_line(book, texts), [texts[1]])

    # Round 2's exact-1: the table sorted or filtered as Excel does it (recalled, not measured: no Excel or LibreOffice
    # here) - Sort moves each row whole, its number in column A with it; Filter hides rows and moves none.
    THREE = {'L1': '45385', 'L2': '45380', 'L3': '00811'}
    THREE_QUOTES = {'L1': 'XRAYQUOTE first lesion removed with a snare', 'L2': 'YANKEEQUOTE second lesion biopsied',
                    'L3': 'ZULUQUOTE sedation given by the team'}

    def three(self, quoted):
        r.write_round(self.enc, codes=[r.row(self.THREE[line], 'ready', evidence=[]) for line in self.THREE],
                      citations={line: [{'text': self.THREE_QUOTES[line], 'page': 2, 'source': 'reader'}]
                                 for line in quoted})
        return TickingClock((timezone.now() + timedelta(minutes=2)).replace(second=1, microsecond=0))

    def approve_line(self, line):
        self.assertEqual(self.decide(self.enc, line, self.THREE[line], 'approve').status_code, 201)

    def assert_own_entries(self, rows, text):
        """Each row's K followed into the PDF: its own code's entry, under its own line's quotation (or No excerpt)."""
        for row in rows:
            if row['K'] != 'No excerpt':
                number = row['K'][len('Evidence '):]
                entry = self.entry(text, number)
                self.assertTrue(entry.startswith(f"{number} {row['B']} / Approved by"), entry[:40])
                self.assertIn(self.THREE_QUOTES[row['I']], entry)

    def test_sorted_on_cpt_code_the_sentence_still_names_the_pdf_made_with_the_file(self):
        """Sorted A to Z on column B, column I reads L3, L2, L1 where the PDF prints L1, L2, L3, so column I read top to
        bottom names no PDF; taken in column A's order it names the PDF made with the file, and every row's number is
        its own code's entry there."""
        clock = self.three(('L1', 'L2', 'L3'))
        with mock.patch.object(timezone, 'now', side_effect=clock):
            for line in self.THREE:
                self.approve_line(line)
            book, made_with_it = self.make('xlsx'), self.make('pdf')
        text = self.text_of(made_with_it)
        self.assertEqual(self.about_of(book)['Evidence'], xlsx.EVIDENCE_NOTE)
        self.assertTrue(self.named(book, text))  # the control: as made
        shown = sorted(self.table(book), key=lambda row: row['B'])
        self.assertEqual([row['I'] for row in shown], ['L3', 'L2', 'L1'])
        self.assertNotEqual([row['I'] for row in shown], self.LINE.findall(text))  # top to bottom: no PDF named
        self.assertTrue(self.named_by(book, shown, text))
        self.assert_own_entries(shown, text)

    def filtered(self, quoted):
        """(the Excel file, the earlier PDF's text, the later PDF's text): L2 and L3 approved and an approved PDF made;
        then L1 approved and the file and a second approved PDF made - one report reference for all three."""
        clock = self.three(quoted)
        with mock.patch.object(timezone, 'now', side_effect=clock):
            self.approve_line('L2')
            self.approve_line('L3')
            earlier = self.make('pdf')
            self.approve_line('L1')
            book, later = self.make('xlsx'), self.make('pdf')
        return book, self.text_of(earlier), self.text_of(later)

    def assert_only_the_later_pdf_is_named(self, book, earlier, later, shown):
        """The rows a filter shows are exactly the earlier PDF's lines, where row L2's Evidence 02 is another code's
        entry; counting the hidden row, the sentence names the later PDF alone, which numbers every row as its own."""
        rows = self.table(book)
        reference = self.about_of(book)['Report reference']
        self.assertTrue(reference in earlier and reference in later)
        self.assertEqual([row['I'] for row in shown], self.LINE.findall(earlier))  # the defect's window
        l2 = next(row for row in rows if row['I'] == 'L2')
        self.assertEqual((l2['B'], l2['K']), ('45380', 'Evidence 02'))
        self.assertTrue(self.entry(earlier, '02').startswith('02 00811 / Approved by'))  # another code's entry there
        self.assertEqual([text for text in (earlier, later) if self.named_by(book, rows, text)], [later])
        self.assert_own_entries(rows, later)

    def test_filtered_on_column_i_the_sentence_counts_the_hidden_row_and_names_only_the_later_pdf(self):
        book, earlier, later = self.filtered(('L1', 'L2', 'L3'))
        shown = [row for row in self.table(book) if row['I'] != 'L1']
        self.assert_only_the_later_pdf_is_named(book, earlier, later, shown)

    def test_filtered_to_the_rows_with_evidence_the_sentence_still_names_only_the_later_pdf(self):
        """The re-tester's variant: L1 has no quotation, and the filter on column K shows the rows with evidence."""
        book, earlier, later = self.filtered(('L2', 'L3'))
        rows = self.table(book)
        self.assertEqual([row['K'] for row in rows], ['No excerpt', 'Evidence 02', 'Evidence 03'])
        self.assert_only_the_later_pdf_is_named(book, earlier, later, [row for row in rows if row['K'] != 'No excerpt'])


# --- release 3's approved report (R3-17) and release 3.1's line (R4-7): the second writer (xlsx-writer@2, now @4) --------

class Release3Tests(TestCase):
    """The approved report of test_physician_report_r3's Scenario - one round coded with ICD-10 on: diagnoses (two
    approved, lettered A and B among themselves), each code line's pointers (the second check's beside them where they
    differ, a pointer to a diagnosis not approved, one naming no diagnosis), a CPT-line fact, a chosen answer's line, a
    corrected date of service and the answers this coding review used - is made, not refused (the first writer,
    xlsx-writer@1, refused every such report: agent-marking-differs), and holds exactly what the PDF prints of them, in
    the PDF's words: each
    code row's later lines in columns L to N, the approved diagnoses on the third sheet with the PDF's order sentence,
    About's corrected date and where the answers are with the addendum sentence - and none of the answers' questions,
    passages, readings or typed words, which are the PDF's alone (D-X-5)."""

    def setUp(self):
        self.snap, self.report = Scenario().report('approved')
        self.items, self.part = self.snap['items'], self.snap['release_3']

    def made(self):
        return xlsx.write(self.report, self.items, self.part)

    def test_the_report_is_made_passes_the_gate_and_every_cell_is_the_pdfs_own_words(self):
        self.assertIs(self.part['shown'], True)  # the control: a report that prints release 3's content
        content = self.made()
        self.assertEqual(xlsx.problems(content), ())
        got, want = cells_of(content), expected_cells(self.report, self.items)
        for sheet in xlsx.SHEET_NAMES:
            with self.subTest(sheet=sheet):
                self.assertEqual(got[sheet], want[sheet])

    def test_each_code_rows_later_lines_are_columns_l_to_n(self):
        codes = rows_of(cells_of(self.made())['Approved codes'])
        self.assertEqual([codes[n]['B'][1] for n in (5, 6, 7)], ['45385', '45380', 'Z1211'])
        self.assertEqual({letter: codes[5].get(letter) for letter in 'LMN'},
                         {'L': ('text', 'A K63.5 · B Z12.11', 2), 'M': ('text', 'B Z12.11 · A K63.5', 2), 'N': None})
        self.assertEqual({letter: codes[6].get(letter) for letter in 'LMN'},
                         {'L': ('text', 'not approved · D9 names no diagnosis', 2), 'M': None,
                          'N': ('text', physician_report.CHOSEN_LINE, 2)})
        self.assertEqual({letter: codes[7].get(letter) for letter in 'LMN'},
                         {'L': None, 'M': None, 'N': ('text', 'Z1211 also reads as ICD-10-CM Z12.11; if it was meant '
                                                              'as a diagnosis, it belongs with the diagnoses.', 2)})
        self.assertEqual([codes[4][letter][1] for letter in 'LMN'], ['Diagnoses', 'Second check suggests', 'Notes'])

    def test_the_third_sheet_lists_the_approved_diagnoses_in_the_pdfs_order_and_its_sentence(self):
        rows = rows_of(cells_of(self.made())['Approved diagnoses'])
        self.assertEqual(sorted(rows), [1, 2, 4, 5, 6, 8, 9, 10])
        # No. is the PDF's number of each row: after the three code rows, 4 and 5 (truth-0), as its evidence is numbered
        self.assertEqual([(rows[n]['A'][1], rows[n]['B'][1], rows[n]['C'][1], rows[n]['E'][1]) for n in (5, 6)],
                         [('4', 'A', 'K63.5', 'D1'), ('5', 'B', 'Z12.11', 'D2')])
        pdf_rows_ = self.report.diagnosis_rows
        self.assertEqual([row.code for row in pdf_rows_], ['A K63.5', 'B Z12.11'])
        self.assertEqual(pdf_rows_[0].evidence_ref, 'Evidence 04')  # the PDF's number of A's row, its evidence's too
        self.assertEqual(rows[5]['D'][1], 'Polyp of colon')
        self.assertIn('Official title: Polyp of colon', pdf_rows_[0].details)  # the PDF prints it so
        self.assertEqual(rows[5]['F'][1], 'FY2027')
        self.assertEqual(rows[5]['H'][1], pdf_rows_[0].details[0])  # when, as the PDF prints it
        self.assertEqual(rows[5]['J'][1], 'Valid for submission in ICD-10-CM FY2027 (date of service 2026-10-03).')
        self.assertTrue(rows[6]['J'][1].endswith('Checked when this page was opened.'))  # D2's note, checked on reading
        self.assertEqual(rows[8], {'A': ('text', physician_report.ORDER_SENTENCE, 2)})
        self.assertEqual((rows[9], rows[10]), ({'A': ('text', AMA, 2)}, {'A': ('text', SYNTHETIC, 1)}))
        for letter in 'GK':
            self.assertIn(letter, rows[5])

    def test_about_names_the_corrected_date_where_the_answers_are_and_the_format(self):
        about = {row['A'][1]: row.get('B') for row in rows_of(cells_of(self.made())['About this file']).values()}
        scope = {label: value for label, value, _ in self.report.scope}
        self.assertEqual(about['Date of service'], ('text', '3 Oct 2026', 2))  # the corrected date, as the strip
        self.assertEqual(about['Date of service correction'], ('text', scope['Date of service'], 2))
        self.assertEqual(about['Answers'], ('text', f'{ANSWERS} {physician_report.ADDENDUM}', 2))
        self.assertEqual(about['Report format'], ('text', 'Excel · cpt-studio-customer-export@4', 2))
        self.assertIn('2 diagnoses approved', about['Approval record'][1])

    def test_every_time_of_the_file_is_in_the_practice_s_zone_and_names_it(self):
        """DA-27: each approval of a code and of a diagnosis, the latest of them, the corrected date of service, the end
        of the coding review and when the report was prepared, on each sheet that says it, in both writers' files. The
        times of the anesthesia are the record's own words. The gate passes the file, and a report whose rows are of one
        zone and whose name is another's is refused, a diagnosis's row and the corrected date's among them."""
        for anesthesia in (True, False):
            with self.subTest(anesthesia=anesthesia):
                scenario = Scenario(anesthesia=anesthesia)
                scenario.encounter.workspace.time_zone = 'America/New_York'
                snap, report = scenario.report('approved')
                content = xlsx.write(report, snap['items'], snap['release_3'])
                self.assertEqual(xlsx.problems(content, writer=xlsx.writer(anesthesia)), ())
                cells = cells_of(content)
                codes, diagnoses = rows_of(cells['Approved codes']), rows_of(cells['Approved diagnoses'])
                self.assertEqual([codes[n]['G'][1] for n in (5, 6, 7)] + [diagnoses[n]['H'][1] for n in (5, 6)],
                                 ['20 Nov 2026, 3:00 AM EST'] * 5)
                everything = '\n'.join(value for sheet in cells.values() for _kind, value, _style in sheet.values())
                prepared, corrected = T0 + timedelta(hours=1), scenario.round.created_at - timedelta(minutes=20)
                self.assertEqual(Counter(re.findall(TIME, everything)),
                                 Counter(told(moment, NEW_YORK) for moment in [T0] * 7 + [prepared] * 3 + [corrected]))
                rest = re.sub(TIME, '', everything)
                self.assertNotIn('UTC', rest)
                self.assertEqual(re.findall(r'\d*:\d\d', rest), ['08:02', '08:29'] if anesthesia else [])
        broken = dataclasses.replace(report, zone='America/Los_Angeles')
        for name, field in (('approval-time-differs', 'rows'), ('diagnosis-differs', 'diagnosis_rows'),
                            ('correction-differs', None)):
            with self.subTest(refused=name):
                with self.assertRaises(xlsx.Refused) as caught:
                    xlsx.write(broken, snap['items'], snap['release_3'])
                self.assertEqual(caught.exception.args, (name,))
            if field:  # these rows told in the other zone too, so the next of the checks is reached
                broken = dataclasses.replace(broken, **{field: tuple(
                    dataclasses.replace(row, details=(told(T0),) + row.details[1:]) for row in getattr(broken, field))})

    def test_no_question_passage_reading_or_typed_answer_reaches_any_part(self):
        content = self.made()
        words_of_answers = (SNARE, CECUM, 'Biopsy taken.', 'No biopsy.', 'How was the polyp removed?',
                            'Was a biopsy taken?', 'Removed with a cold snare.', 'No second polyp.',
                            'Was there a second polyp?', 'The cecum was reached.', 'A 9 mm polyp was seen.',
                            'Stated in the impression.')
        printed_ = json.dumps([entry.__dict__ if hasattr(entry, '__dict__') else str(entry)
                               for entry in self.report.answers], default=str)
        self.assertIn('No second polyp.', printed_)  # the control: the PDF's report object carries them
        self.assertIn(SNARE, printed_)
        for name, data in parts_of(content).items():
            text = data.decode('utf-8')
            for words_ in words_of_answers:
                self.assertNotIn(words_, text, (name, words_))

    def test_without_its_part_of_the_snapshot_the_report_is_refused_never_laid_out_without_it(self):
        for part in (None, {}, {**self.part, 'shown': False}):
            with self.subTest(part=None if part is None else sorted(part)):
                with self.assertRaises(xlsx.Refused) as caught:
                    xlsx.write(self.report, self.items, part)
                self.assertEqual(caught.exception.args, ('line-notes-differ',))

    def test_each_release_3_assumption_broken_once_refuses_the_file_with_its_name(self):
        self.made()  # the control: as built, it is made
        report = self.report

        def row(index, **changes):
            rows = list(report.rows)
            rows[index] = dataclasses.replace(rows[index], **changes)
            return dataclasses.replace(report, rows=tuple(rows))

        def dx_row(index, **changes):
            rows = list(report.diagnosis_rows)
            rows[index] = dataclasses.replace(rows[index], **changes)
            return dataclasses.replace(report, diagnosis_rows=tuple(rows))

        def with_part(**changes):
            changed = copy.deepcopy({key: value for key, value in self.part.items() if key != 'diagnoses'})
            changed['diagnoses'] = [dict(item) for item in self.part['diagnoses']]
            changed.update(changes)
            return changed
        first, dx0 = report.rows[0], report.diagnosis_rows[0]
        lines = copy.deepcopy(self.part['lines'])
        lines['L1']['chosen'] = True
        unapproved = [dict(item) for item in self.part['diagnoses']]
        unapproved[0]['decided'] = None
        scope = list(report.scope)
        corrected_at = next(index for index, item in enumerate(scope) if item[0] == 'Date of service')
        cases = [
            (row(0, details=first.details[:2] + ('Diagnoses: A K63.5',) + first.details[3:]), self.part, 'line-notes-differ'),
            (row(0, details=first.details[:2] + first.details[3:]), self.part, 'line-notes-differ'),
            (row(0, details=first.details + ('Add the chosen reading to the record.',)), self.part, 'line-notes-differ'),
            (report, with_part(lines=lines), 'line-notes-differ'),
            (dataclasses.replace(report, diagnosis_rows=report.diagnosis_rows[:1]), self.part, 'diagnoses-do-not-match'),
            (report, with_part(diagnoses=self.part['diagnoses'][:1]), 'diagnoses-do-not-match'),
            (report, with_part(diagnoses=unapproved), 'diagnosis-not-approved'),
            (dx_row(0, details=tuple(line.replace('Polyp of colon', 'Polyp of the colon') for line in dx0.details)),
             self.part, 'diagnosis-differs'),
            (dx_row(0, code='K63.5'), self.part, 'diagnosis-differs'),
            (dx_row(0, details=dx0.details + ('A later line',)), self.part, 'diagnosis-differs'),
            (dx_row(0, evidence_ref='Evidence 01'), self.part, 'evidence-ref-differs'),
            (dataclasses.replace(report, diagnoses_heading=''), self.part, 'diagnoses-section-differs'),
            (dataclasses.replace(report, answers=()), self.part, 'answers-differ'),
            (dataclasses.replace(report, answers_title=''), self.part, 'answers-differ'),
            (report, with_part(used=[]), 'answers-differ'),
            (dataclasses.replace(report, scope=tuple(scope[:corrected_at] + scope[corrected_at + 1:])), self.part,
             'scope-differs'),
            (dataclasses.replace(report, scope=tuple(scope[:corrected_at] + [(scope[corrected_at][0], 'Corrected.', True)]
                                                     + scope[corrected_at + 1:])), self.part, 'correction-differs'),
            (report, with_part(corrected=None), 'scope-differs'),
        ]
        for broken, part, name in cases:
            with self.subTest(name=name, case=cases.index((broken, part, name))):
                with self.assertRaises(xlsx.Refused) as caught:
                    xlsx.write(broken, self.items, part)
                self.assertEqual(caught.exception.args, (name,))
                self.assertIn(name, xlsx.PROBLEMS)

    def test_more_than_four_pointers_and_a_human_and_an_agent_diagnosis_are_carried_as_the_pdf_prints_them(self):
        scenario = Scenario()
        scenario.round.codes[0]['diagnosis_pointers'] = ['D1', 'D2', 'D3', 'E1', 'D9']  # five: the claim's limit line
        scenario.current['D2'] = decided(kind=models.User.AGENT)
        snap, report = scenario.report('approved')
        content = xlsx.write(report, snap['items'], snap['release_3'])
        self.assertEqual(xlsx.problems(content), ())
        self.assertEqual(cells_of(content), expected_cells(report, snap['items']))
        codes = rows_of(cells_of(content)['Approved codes'])
        self.assertIn(physician_report.POINTERS_MANY, codes[5]['N'][1])
        diagnoses = rows_of(cells_of(content)['Approved diagnoses'])
        self.assertNotIn('I', diagnoses[5])
        self.assertEqual(diagnoses[6]['I'], ('text', physician_report.AGENT_LINE, 2))


class Release3ThroughTheApiTests(XlsxCase):
    """End to end (the rebase onto release 4's main, D544): a document whose round was stored with ICD-10 on - a code
    line pointing to a diagnosis, both approved - gets its approved Excel file through POST reports, made and stored,
    the pointer in column L and the diagnosis on the third sheet, as its approved PDF prints them. The first writer
    (xlsx-writer@1), carried onto release 3's reports unchanged, answered this request 503: the PDF's pointer line made
    every such row a shape it did not know (agent-marking-differs). And each diagnosis carries the number its approved
    PDF gives its row and its evidence (the independent refutation's truth-0)."""

    def test_an_approved_excel_file_of_a_document_coded_with_icd10_on_is_made_with_its_diagnosis(self):
        code_row = {**r.row('45385', 'ready'), 'diagnosis_pointers': ['D1']}
        round_ = r.write_round(self.enc, codes=[code_row], diagnoses=[r.diagnosis_row('D1', 'K63.5', 'ready')])
        models.CodingRound.objects.filter(pk=round_.pk).update(context={**round_.context, jobs.ICD10_KEY: 'on'})
        round_.refresh_from_db()
        self.approve(round_, 'L1', self.reviewer)
        models.CodeDecision.objects.create(encounter=self.enc, round=round_, line='D1', code='K63.5',
                                           action=models.CodeDecision.APPROVE, reviewer=self.reviewer,
                                           reviewer_kind=self.reviewer.actor_kind)
        client = self.client_for(self.reviewer)

        def post(fmt):
            return client.post(f'/api/encounters/{self.enc.pk}/reports', data=json.dumps(
                {'kind': 'approved', 'fmt': fmt, 'round': round_.number}), content_type='application/json')
        made = post('xlsx')
        self.assertEqual(made.status_code, 201, made.content)
        content = f.report_bytes(made.json()['id'])
        self.assertEqual(xlsx.problems(content), ())
        cells = cells_of(content)
        self.assertEqual(rows_of(cells['Approved codes'])[5]['L'], ('text', 'A K63.5', 2))
        diagnosis = rows_of(cells['Approved diagnoses'])[5]
        self.assertEqual((diagnosis['B'][1], diagnosis['C'][1], diagnosis['E'][1]), ('A', 'K63.5', 'D1'))
        about = {row['A'][1]: row.get('B') for row in rows_of(cells['About this file']).values()}
        self.assertEqual(about['Report format'], ('text', 'Excel · cpt-studio-customer-export@4', 2))
        event = models.AuditEvent.objects.get(encounter=self.enc, event='export.created')
        self.assertEqual(event.data['writer'], 'xlsx-writer@4')
        # the control: the approved PDF of the same saved state prints the pointer and the diagnosis
        pdf_made = post('pdf')
        self.assertEqual(pdf_made.status_code, 201, pdf_made.content)
        text = ' '.join(r.pdf_pages(f.report_bytes(pdf_made.json()['id'])))
        self.assertIn('Diagnoses: A K63.5', words(text))
        self.assertIn('K63.5', words(text))

    def approved_files(self, codes, diagnoses, citations=None):
        """(the approved Excel file's bytes, the approved PDF's text) of a round written with ICD-10 on and every line
        and diagnosis approved, both files made through POST reports with no decision between them."""
        round_ = r.write_round(self.enc, codes=codes, diagnoses=diagnoses, citations=citations)
        models.CodingRound.objects.filter(pk=round_.pk).update(context={**round_.context, jobs.ICD10_KEY: 'on'})
        round_.refresh_from_db()
        for row in round_.codes:
            self.approve(round_, row['line'], self.reviewer)
        for row in round_.diagnoses:
            models.CodeDecision.objects.create(encounter=self.enc, round=round_, line=row['line'], code=row['code'],
                                               action=models.CodeDecision.APPROVE, reviewer=self.reviewer,
                                               reviewer_kind=self.reviewer.actor_kind)
        client = self.client_for(self.reviewer)
        made = {}
        for fmt in ('xlsx', 'pdf'):
            made[fmt] = client.post(f'/api/encounters/{self.enc.pk}/reports', data=json.dumps(
                {'kind': 'approved', 'fmt': fmt, 'round': round_.number}), content_type='application/json')
            self.assertEqual(made[fmt].status_code, 201, made[fmt].content)
        self.assertEqual(models.CodeDecision.objects.filter(round=round_).count(),
                         len(round_.codes) + len(round_.diagnoses))  # no decision between the two files
        content = f.report_bytes(made['xlsx'].json()['id'])
        data = f.report_bytes(made['pdf'].json()['id'])
        return content, r.pdf_words(data)

    def test_each_diagnosis_is_numbered_as_the_approved_pdf_numbers_its_row_and_its_evidence(self):
        """Refutation of the second writer, truth-0: three approved codes and two approved diagnoses. The approved PDF
        of the same saved state numbers its Diagnoses rows on from the code rows - 04 and 05 - and their evidence with
        them ("Evidence 04"), so the third sheet's No. is that number: read from the PDF's own text, never from the
        writer. The second writer counted the third sheet from 1, so No. 1 named a CPT code's row and evidence in the
        PDF and a diagnosis in the file."""
        cited = {'L1': [{'text': 'removed with a cold snare', 'page': 2, 'source': 'reader'}]}
        content, text = self.approved_files(
            [{**r.row('45385', 'ready'), 'diagnosis_pointers': ['D1']}, r.row('45380', 'ready'),
             r.row('43239', 'ready')],
            [r.diagnosis_row('D1', 'K63.5', 'ready'), r.diagnosis_row('D2', 'Z12.11', 'ready')], cited)
        self.assertEqual(xlsx.problems(content), ())
        pdf_codes = re.findall(r'(?<!\S)(\d\d) (\d{5}) Approved code', text)
        pdf_diagnoses = re.findall(r'(?<!\S)(\d\d) ([A-L]) (\S+) ICD-10-CM diagnosis .*?(Evidence \d\d|No excerpt)',
                                   text)
        self.assertEqual(pdf_codes, [('01', '45385'), ('02', '45380'), ('03', '43239')])  # the control: 01 to 03
        self.assertEqual(pdf_diagnoses, [('04', 'A', 'K63.5', 'Evidence 04'), ('05', 'B', 'Z12.11', 'Evidence 05')])
        cells = cells_of(content)
        codes, diagnoses = rows_of(cells['Approved codes']), rows_of(cells['Approved diagnoses'])
        self.assertEqual([(codes[n]['A'], codes[n]['B'][1]) for n in (5, 6, 7)],
                         [(('number', str(int(number)), 3), code) for number, code in pdf_codes])
        self.assertEqual([(diagnoses[n]['A'], diagnoses[n]['B'][1], diagnoses[n]['C'][1]) for n in (5, 6)],
                         [(('number', str(int(number)), 3), letter, code) for number, letter, code, _ in pdf_diagnoses])


GI_ICD10_ON = override_settings(ICD10='on', AUTO_ANSWER='off', FEATURE_SPECIALTIES=('gastroenterology',))
MODEL_NAMES = re.compile(r'\b(?:claude|opus|gpt|gemini|fable|anthropic|openai)', re.IGNORECASE)


@GI_ICD10_ON
class PointerNameFilterTests(r.CustomerCase, TestCase):
    """The independent refutation of the Excel download, truth-1 (release 3's since R3-17; the Excel file inherits it):
    a diagnosis pointer that names no diagnosis was printed exactly as written - on the page, in both PDFs and in
    column L - so a vendor or model name the coding model wrote there reached all three, where every other text the
    coding review wrote passes the name filter (customer.shown). It passes the filter at the one place all three read it
    (customer.pointers_json), so they print "The system names no diagnosis" alike and the shipped scan finds nothing;
    the stored round and the operator console keep it as written. 'D9' beside it is the control, printed as written. The
    second check's pointers, naming another model where the reader's names one, read the same and are not shown
    beside them. Coded through the shipped job path (the fake coder answering the reader and the checker)."""

    def coded(self):
        ws = f.workspace('GI practice', slug=f.GI)
        user = f.member(ws)
        enc = f.encounter(ws, user, service_date='2026-10-05', insurance='medicare', title=TITLE)
        f.upload(enc, user, filename=FILE_NAME)
        stated = 'The note states it.'  # (the default's word "provider" is one the scan reads, softly, on any report)
        reader = f.reader_result([f.pointed(f.code('45385'), 'D1', 'claude-3-opus', 'D9')],
                                 diagnoses=[f.diagnosis('K63.5', reason=stated)])
        checker = f.checker_result([{**r.review('L1', '45385'), 'correct_diagnosis_pointers': ['D1', 'gpt-4o', 'D9']}],
                                   diagnosis_reviews=[f.dx_review('D1', 'K63.5', reason=stated)])
        fake = f.FakeCoder(reader=f.succeeded(r.dx_reader_message(reader)),
                           checker=f.succeeded(r.dx_checker_message(checker)))
        round_ = jobs.start_round(enc, enc.current_revision, models.CodingRound.UPLOAD, user)
        with mock.patch.object(fable_client, 'coder', return_value=fake):
            jobs.run_job(jobs.claim_next())
        round_.refresh_from_db()
        self.assertEqual((round_.state, customer.round_icd10_mode(round_)), (models.CodingRound.DONE, 'on'))
        return enc, user, round_

    def made(self, client, enc, kind, fmt):
        made = client.post(f'/api/encounters/{enc.pk}/reports', data=json.dumps(
            {'kind': kind, 'fmt': fmt, 'round': state.latest_round(enc).number}), content_type='application/json')
        self.assertEqual(made.status_code, 201, made.content)
        return client.get(made.json()['download_url']).content

    def test_a_pointer_naming_a_model_reads_the_system_on_the_page_in_both_pdfs_and_in_the_excel_file(self):
        enc, user, round_ = self.coded()
        self.assertEqual(round_.codes[0]['diagnosis_pointers'], ['D1', 'claude-3-opus', 'D9'])  # stored as written
        dangling = {(item['whose'], item['pointer']) for item in fable_result.dangling_pointers(round_.codes,
                                                                                               round_.diagnoses)}
        self.assertLessEqual({('reader', 'claude-3-opus'), ('second check', 'gpt-4o')}, dangling)  # the console's
        client = self.client_for(user)
        page = client.get(f'/api/encounters/{enc.pk}').json()
        draft = self.made(client, enc, 'draft', 'pdf')
        approve = client.post(f'/api/encounters/{enc.pk}/decisions', data=json.dumps(
            {'round': round_.number, 'line': 'L1', 'code': '45385', 'action': 'approve', 'note': '',
             'acknowledgement': r.ACKNOWLEDGEMENTS['human']}), content_type='application/json')
        self.assertEqual(approve.status_code, 201, approve.content)  # L1 approved, D1 left undecided
        approved, content = self.made(client, enc, 'approved', 'pdf'), self.made(client, enc, 'approved', 'xlsx')
        texts = {name: r.pdf_words(data) for name, data in (('draft', draft), ('approved', approved))}
        self.assertEqual(xlsx.problems(content), ())
        with self.subTest(surface='page'):
            self.assertEqual((page['codes'][0]['diagnoses'], page['codes'][0]['second_check_diagnoses']),
                             ([{'letter': 'A', 'line': 'D1', 'code': 'K63.5'},
                               {'letter': None, 'line': 'The system', 'code': None},
                               {'letter': None, 'line': 'D9', 'code': None}], None))
        with self.subTest(surface='draft.pdf'):
            self.assertIn('Diagnoses: A K63.5 · The system names no diagnosis · D9 names no diagnosis', texts['draft'])
        with self.subTest(surface='approved.pdf'):
            self.assertIn('Diagnoses: not approved · The system names no diagnosis · D9 names no diagnosis',
                          texts['approved'])
        with self.subTest(surface='approved.xlsx'):
            codes = rows_of(cells_of(content)['Approved codes'])
            self.assertEqual({letter: codes[5].get(letter) for letter in 'LM'},
                             {'L': ('text', 'not approved · The system names no diagnosis · D9 names no diagnosis', 2),
                              'M': None})
        for name, text in (('page', json.dumps(page)), *texts.items(),
                           *((part, data.decode('utf-8')) for part, data in parts_of(content).items())):
            with self.subTest(surface=name):
                self.assertIsNone(MODEL_NAMES.search(text))
        for name, text in texts.items():  # the second check's, naming another model, reads the same: not beside them
            with self.subTest(second_check=name):
                self.assertNotIn('Second check suggests:', text)
        sc = r.scan_customer()
        ctx = sc.scan_context(sc.quotations(page))
        with self.subTest(scan='approved.xlsx'):
            self.assertEqual(sc.scan_xlsx(sc.read_xlsx(content), ctx, 'approved.xlsx'), [])
        for name, data in (('draft.pdf', draft), ('approved.pdf', approved)):
            with self.subTest(scan=name):
                self.assertEqual(sc.scan_pdf(sc.read_pdf(data), ctx, name), [])


ZERO_WIDTH = chr(0x200B)


class PrintsNothingTests(TestCase):
    """The independent refutation of the second writer, inject-1: a value made only of characters a ReportLab Paragraph
    reads as white space - U+1680, which pdf.blank calls ink - passed _shown, but its cell text was empty, so the
    writer left out a cell the gate requires (About's Specialty; the third sheet's code, which a decision lets through:
    Python's strip keeps U+200B) and every request for that saved state answered 503. One test of an empty value now
    (physician_xlsx.prints_nothing: None, ink to no font, or laid out as nothing), held against two oracles that are not
    the writer - the PDF's own blank() and a real Paragraph's line break - for every Unicode space separator (Zs, Zl,
    Zp) and every character Python's str.strip and ReportLab's strip treat differently, each alone, three times, after
    and between zero-width spaces and inside a code-like word. The Scenario's report with the value as its specialty
    and as its first diagnosis's code is made and passes the gate, and both cells hold the text the PDF lays out or,
    where that prints nothing, the not-recorded words: as the PDF prints them where blank() says so; where only the
    Paragraph prints nothing (U+1680: the difference EXCEL-SPEC section 1 lists), the PDF prints nothing there."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        python = {point for point in range(0x110000) if not chr(point).strip()}
        cls.reportlab = {point for point in range(0x110000) if not rl_strip(chr(point))}
        separators = {point for point in range(0x110000) if unicodedata.category(chr(point)) in ('Zs', 'Zl', 'Zp')}
        cls.differ = python ^ cls.reportlab
        cls.points = sorted(separators | cls.differ)
        pdf.register_fonts()
        cls.style = pdf._styles()['strip_value']  # the strip's values, where the PDF prints the specialty

    def laid_out_nothing(self, value) -> bool:
        """A real Paragraph, given ``value`` as the PDF marks it up, lays out no line: read from its own line break."""
        para = Paragraph(pdf.markup(value), self.style)
        para.wrap(1000, 1000)
        return not para.blPara.lines

    def test_the_characters_are_every_separator_and_the_two_strips_differences(self):
        self.assertEqual(self.differ, {0xA0, 0x200B})  # Python's strip alone takes U+00A0, ReportLab's U+200B
        self.assertEqual(len(self.points), 20)  # Zs (17), U+2028, U+2029 and U+200B
        self.assertIn(0x1680, self.points)

    def values(self):
        for point in self.points:
            ch = chr(point)
            for value in (ch, ch * 3, ch + ZERO_WIDTH, ZERO_WIDTH + ch + ZERO_WIDTH, f'K6{ch}3.5'):
                yield point, value

    def test_one_test_of_an_empty_value_the_pdfs_blank_or_laid_out_as_nothing(self):
        differences = set()
        for point, value in self.values():
            with self.subTest(point=f'U+{point:04X}', value=ascii(value)):
                nothing = pdf.blank(value) or self.laid_out_nothing(value)
                self.assertEqual(xlsx.prints_nothing(value), nothing)
                self.assertEqual(xlsx.prints_nothing(value), xlsx.cell_text(value) == '' or pdf.blank(value))
                if nothing and not pdf.blank(value):
                    differences.add(point)
        self.assertIn(0x1680, differences)  # the finding's character: ink to the fonts, laid out as nothing
        self.assertLessEqual(differences, self.reportlab)  # only ever a character a Paragraph reads as white space

    def test_every_file_made_passes_the_gate_and_holds_what_the_pdf_prints_or_the_not_recorded_words(self):
        for point, value in self.values():
            with self.subTest(point=f'U+{point:04X}', value=ascii(value)):
                nothing = pdf.blank(value) or self.laid_out_nothing(value)  # the oracles, never the writer's test
                scenario = Scenario()
                scenario.encounter.workspace.category.name = value
                scenario.diagnoses[0]['code'] = value
                snap, report = scenario.report('approved')
                content = xlsx.write(report, snap['items'], snap['release_3'])
                self.assertEqual(xlsx.problems(content), ())
                want = ('text', report.not_recorded if nothing else printed(value), 2)
                cells = cells_of(content)
                about = {row['A'][1]: row.get('B') for row in rows_of(cells['About this file']).values()}
                self.assertEqual(about['Specialty'], want)
                listed = {row['E'][1]: row for number, row in rows_of(cells['Approved diagnoses']).items()
                          if number >= 5 and 'E' in row}
                decided = bool(value.strip())  # what a decision tests (state.decidable_code): Python's strip
                self.assertEqual('D1' in listed, decided)
                if decided:
                    self.assertEqual(listed['D1']['C'], want)


@GI_ICD10_ON
class PrintsNothingThroughTheApiTests(r.CustomerCase, TestCase):
    """End to end (inject-1, both of its inputs): a GI practice whose category name an operator set to U+1680 in the
    database (provision refuses it; nothing else sets it), and a document coded through the shipped job path whose
    model wrote its diagnosis's code as U+1680 U+200B - kept as written by the reader stage and decidable, Python's
    strip keeping U+200B - its line and its diagnosis approved through the decisions API. Both files are made: the
    Excel file passes the gate with the not-recorded words as the Specialty and as the code, where the approved PDF
    prints nothing (the difference EXCEL-SPEC section 1 lists). The second writer answered the Excel request 503
    (cell-unexpected) and stored nothing."""

    def test_a_specialty_and_an_approved_code_that_print_nothing_make_a_file_reading_not_recorded(self):
        ws = f.workspace('GI practice', slug=f.GI)
        models.Category.objects.filter(pk=ws.category_id).update(name=chr(0x1680))
        user = f.member(ws)
        enc = f.encounter(ws, user, service_date='2026-10-05', insurance='medicare', title=TITLE)
        f.upload(enc, user, filename=FILE_NAME)
        code, stated = chr(0x1680) + ZERO_WIDTH, 'The note states it.'
        reader = f.reader_result([f.pointed(f.code('45385'), 'D1')], diagnoses=[f.diagnosis(code, reason=stated)])
        checker = f.checker_result([r.review('L1', '45385')],
                                   diagnosis_reviews=[f.dx_review('D1', code, reason=stated)])
        fake = f.FakeCoder(reader=f.succeeded(r.dx_reader_message(reader)),
                           checker=f.succeeded(r.dx_checker_message(checker)))
        round_ = jobs.start_round(enc, enc.current_revision, models.CodingRound.UPLOAD, user)
        with mock.patch.object(fable_client, 'coder', return_value=fake):
            jobs.run_job(jobs.claim_next())
        round_.refresh_from_db()
        self.assertEqual((round_.state, customer.round_icd10_mode(round_)), (models.CodingRound.DONE, 'on'))
        self.assertEqual((round_.diagnoses[0]['code'], state.decidable_code(round_.diagnoses[0])), (code, code))
        client = self.client_for(user)
        for line, row_code, ack in (('L1', '45385', r.ACKNOWLEDGEMENTS['human']),
                                    ('D1', code, decisions.diagnosis_acknowledgement_for(user))):
            done = client.post(f'/api/encounters/{enc.pk}/decisions', data=json.dumps(
                {'round': round_.number, 'line': line, 'code': row_code, 'action': 'approve', 'note': '',
                 'acknowledgement': ack}), content_type='application/json')
            self.assertEqual(done.status_code, 201, done.content)
        made = {}
        for fmt in ('xlsx', 'pdf'):
            made[fmt] = client.post(f'/api/encounters/{enc.pk}/reports', data=json.dumps(
                {'kind': 'approved', 'fmt': fmt, 'round': round_.number}), content_type='application/json')
        self.assertEqual(made['xlsx'].status_code, 201, made['xlsx'].content)
        self.assertEqual(made['pdf'].status_code, 201, made['pdf'].content)
        content = f.report_bytes(made['xlsx'].json()['id'])
        self.assertEqual(xlsx.problems(content), ())
        cells = cells_of(content)
        about = {row['A'][1]: row.get('B') for row in rows_of(cells['About this file']).values()}
        self.assertEqual(about['Specialty'], ('text', 'Not recorded', 2))
        diagnosis = rows_of(cells['Approved diagnoses'])[5]
        self.assertEqual({letter: diagnosis.get(letter) for letter in 'ABCE'},
                         {'A': ('number', '2', 3), 'B': ('text', 'A', 2), 'C': ('text', 'Not recorded', 2),
                          'E': ('text', 'D1', 2)})
        data = f.report_bytes(made['pdf'].json()['id'])
        text = r.pdf_words(data)
        self.assertRegex(text, r'(?<!\S)02 A ICD-10-CM diagnosis')  # the PDF prints the letter and no code
        self.assertNotIn('Not recorded', text)  # nor the not-recorded words: the specialty prints nothing
