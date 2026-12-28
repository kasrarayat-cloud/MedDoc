"""The approved report as an Excel file (owner direction D437, 2026-11-26: it amends D388 for Excel only).

One small .xlsx per approved report, laid out from the report object the approved PDF is drawn from
(studio.physician_report.build), so its lines and values are the PDF's by construction. Every string the sheet splits
into columns is rebuilt from the saved row with the PDF module's own helpers and compared whole: a report this layout
cannot carry exactly (a row shape a later release gives the PDF, at the start, inside or at the end of a string) raises
Refused, and studio.exports answers that the file could not be made and stores nothing (EXCEL-SPEC 3.2.2, D-X-4).

What it holds: on its first sheet, "Approved codes", one row per approved code in the PDF's order and words (rows 1 to
4 frozen: the synthetic marker, the title row with the Prepared time, an empty row, the headers); on its second, "About
this file", the report's facts with the PDF's own labels. What it never holds: the document's title, the uploaded
file's name, a quotation or a reason (D-X-5, D-X-6); its report reference and its lines tie it to its PDF.
"Synthetic data · Not for billing or claims" is the first and the last row of each sheet, as the PDF prints it on every
page, and the AMA's line (studio.ama, release 3.1's R4-7) is the row above that last one on every sheet, as the PDF
prints it under the running footer of every page.

Release 3's approved report (R3-17), the second writer (WRITER, D-X-29; columns and sheets appended, never reordered,
D-X-26): each code row also holds, in columns L to N, the lines the PDF prints under it - its diagnoses as pointers
(letter and code, "not approved", or the line that names none), the second check's where they differ, and the claim's
limit, its CPT-line fact and a chosen answer's sentence; a third sheet, "Approved diagnoses", lists the approved
diagnoses in the PDF's order, each under the number the PDF gives its row (numbered on from the code rows, as its
evidence is) - letter, code, official title, line, release, who approved and when, the official list's note - and the
PDF's sentence on the order and the pointers; About adds the corrected date of service and, where the PDF
lists the answers this coding review used, that they are in the PDF, with its addendum sentence. The answers' questions,
passages and typed words, like quotations and reasons, are the PDF's alone. A report with none of release 3's content
gives the same file with columns L to N empty and the third sheet saying it lists no diagnosis.

The anesthesia build's S6, the third writer (ANESTHESIA_WRITER, @3; columns appended, never reordered, D-X-26), for an
anesthesia round's report alone (the lead's D1152: its snapshot part's 'anesthesia_round', exports.release_3_snapshot):
each code row also holds, in columns O to R, the anesthesia lines the PDF prints under it
(physician_report._anesthesia_words) - the line's anesthesia details in the PDF's words, its minutes as a number, CMS's
base units of its code as a number (a Medicare claim's), and the second check's details where they differ - each line
rebuilt from its cells and compared whole, so a line this layout cannot carry refuses the file (line-notes-differ); a
line of it with none of them leaves O to R empty but their headers. Every other report's file is WRITER's, @2 - main
2a9ff087's, byte for byte until DA-27 (tests/test_live_category_parity.py): columns A to N, and a line printing an
anesthesia line refuses it (line-notes-differ), never drops it.

DA-27: the times are the PDF's, in the report's own zone (PhysicianReport.zone), and each cell names it, so the two
headings "Approved at" name none and their columns are wide enough for the longest. With that WRITER is @4 and
ANESTHESIA_WRITER @5; the rest of either's file is as it was. A copy an earlier writer made stays listed and is served as it
was made; a new request makes the file again (exports.current_export).

An addendum signed to the dictated note (ruling DA-18): the PDF's sentence, that the codes were made with or without it,
opens the title row of the codes sheet and of the diagnoses', which stays in sight whatever is scrolled, and has a row on
About. Every other report's file is byte for byte as before, so the writers keep their names.

A text cell is the PDF's printed form of its value: clean_text, then the white space a ReportLab Paragraph prints
(ReportLab's own strip and split, so the two cannot drift), then only the characters XML 1.0 forbids replaced by U+FFFD
(an "About" row then says so); never cut (a cell over 32,767 UTF-16 units refuses the file). Every text cell is an
inline string with a quote prefix and no formula exists anywhere; numbers are only No., Units of one to fifteen digits,
an anesthesia line's minutes and its code's CMS base units, and About's two counts, so a code keeps its leading
zeros. Eight parts, no metadata part, the zip's entries stored with
a fixed time: the same report gives the same bytes, and nothing reads the clock, the locale or the server's time zone.

problems() is the gate every made file passes before it is stored (exports.render_xlsx): a closed world, which
accepts only the package this writer makes - the zip laid out as _package lays it out, the five constant parts the
design's bytes (pinned by digest), each worksheet only the elements, attributes, values and namespaces the writer
writes, in its own serialization - and refuses everything else. The codes sheet's world is one writer's: the one the
caller names (exports.render_xlsx: the round's own, writer()), or with none named the one its used range names - A to
N, WRITER's, or A to R, ANESTHESIA_WRITER's (the lead's D1152) - and everything in it is held to that one. It and
Refused answer fixed names from PROBLEMS, never a value. This module reads only the report and the snapshot items it is
given (release 3's part of the snapshot among them), calls nothing outside the process and writes nothing; at import it
only defines constants.
"""
from __future__ import annotations

import hashlib
import io
import re
import struct
import xml.etree.ElementTree as ET
import zipfile
import zlib
from xml.sax.saxutils import escape

from reportlab.platypus.paragraph import split as _rl_split, strip as _rl_strip

from . import ama, models, physician_report
from . import physician_pdf as pdf

MEDIA_TYPE = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
# release 3 appends its sheet (D-X-26): the first two keep their places, their names and their parts
SHEET_NAMES = ('Approved codes', 'About this file', 'Approved diagnoses')
PARTS = ('[Content_Types].xml', '_rels/.rels', 'xl/workbook.xml', 'xl/_rels/workbook.xml.rels', 'xl/styles.xml',
         'xl/worksheets/sheet1.xml', 'xl/worksheets/sheet2.xml', 'xl/worksheets/sheet3.xml')
CELL_LIMIT = 32767  # a cell's text, in UTF-16 code units (Excel's limit)
# D-X-29: changed by any release that changes the bytes write() makes - every report's file but an anesthesia round's
# (@2: release 3's content and release 3.1's line; @4: DA-27's times)
WRITER = 'xlsx-writer@4'
# an anesthesia round's report alone, columns O to R (@3: the anesthesia build's S6; @5: DA-27's times)
ANESTHESIA_WRITER = 'xlsx-writer@5'
ZIP_TIME = (1980, 1, 1, 0, 0, 0)

MAIN = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
RELS = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
TYPES_NS = 'http://schemas.openxmlformats.org/package/2006/content-types'
PACKAGE_RELS = 'http://schemas.openxmlformats.org/package/2006/relationships'
HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'

BOLD, TEXT, NUMBER = 1, 2, 3  # the cellXfs a cell names
# The ® names the code set (release 3.1, R4-7); L to N are release 3's, O to R the anesthesia build's (S6), each
# appended (D-X-26) - O to R in ANESTHESIA_WRITER's file alone (the lead's D1152: code_columns)
HEADERS = ('No.', 'CPT® code', 'Modifiers', 'Units', 'Date of service', 'Approved by', 'Approved at',
           'Review type', 'Line', 'Encounter', 'Evidence in the PDF', 'Diagnoses', 'Second check suggests', 'Notes',
           'Anesthesia details', 'Anesthesia minutes', 'CMS base units (Medicare)', "Second check's anesthesia details")
WIDTHS = (6, 11, 16, None, 16, 28, 26, 56, 7, 11, 18, 30, 30, 60, 60, 12, 14, 60)  # None: D's follows its values
# The codes sheet's last column: N in every report's file (WRITER's: main 2a9ff087's fourteen columns), R in an
# anesthesia round's (ANESTHESIA_WRITER's)
LAST_CODE_COLUMN, LAST_ANESTHESIA_COLUMN = 'N', 'R'
ABOUT_WIDTHS = (34, 100)
# The third sheet (release 3, R3-17): one row per approved diagnosis, as the PDF's Diagnoses section lists it; its No.
# is the PDF's number of that row, which continues the code rows' (a report of three codes numbers its diagnoses 4, 5..)
DX_HEADERS = ('No.', 'Letter', 'ICD-10-CM code', 'Official title', 'Line', 'ICD-10-CM release', 'Approved by',
              'Approved at', 'Review type', 'Official list note', 'Encounter')
DX_WIDTHS = (6, 8, 15, 50, 7, 18, 28, 26, 56, 60, 11)
DX_TITLE = 'Approved diagnoses (ICD-10-CM)'
NO_DIAGNOSES = 'This report lists no diagnosis.'  # a report the PDF draws with no Diagnoses section
# The prefixes of the lines the PDF prints under a code row and a diagnosis row (physician_report._line_words and
# _diagnosis_row): the cell holds what follows them, and the whole line is rebuilt from the cell and compared
POINTERS_PREFIX, SECOND_PREFIX, TITLE_PREFIX = 'Diagnoses: ', 'Second check suggests: ', 'Official title: '
CORRECTION_LABEL = 'Date of service correction'  # About's label for the review scope's corrected date (the PDF's own
# label, Date of service, already names the strip's date there)
ANSWERS_LABEL = 'Answers'
ADDENDUM_LABEL = 'Addendum'
ANSWERS_NOTE = 'The answers this coding review used are in the approved PDF, not in this file.'
# Keyed to what decides the numbering and what both files print (refutation round 1, exact-0): the report reference
# names the document and its coding review, and the lines in order give each code its number there - so every PDF the
# sentence names numbers each line as this file does. The Approval record (a count and a minute) named another code's.
# The order is column A's numbers, which move with their rows, and a hidden row still counts (round 2, exact-1): Sort
# and Filter change the rows' order and which are shown, so "in this order" named no PDF, or an earlier one.
EVIDENCE_NOTE = ("Quotations and reasons are not in this file. Column K's evidence numbers refer to any approved PDF "
                 "that prints this file's report reference and whose codes table names exactly column I's lines (the "
                 "Line under each code), taken in the order of column A's numbers and counting any row a filter hides; "
                 "that PDF prints any quotation that was saved.")
CHARACTERS_NOTE = ("Some cannot be held in a spreadsheet and are shown as �; CPT Studio's saved record keeps every "
                   'character')
MODIFIERS_PREFIX = 'Modifiers: '
FORMAT_PREFIX = 'PDF · '
STRIP_LABELS = ('Document', 'Date of service', 'Insurance', 'Specialty', 'Encounter')
SCOPE_LABELS = ('Source document', 'Coding review', 'Source excerpts', 'Prepared', 'Report format')
RECORD_LABELS = ('Approved by', 'Approval record')
REVIEW_TYPE = 'Review type'

# Every field of the report object, as the file treats it (EXCEL-SPEC 3.2.1): placed in a cell, checked by the shape
# check, used for the words of a value the record does not hold, or left out (with why, in the spec's table). A field a
# later release adds fails tests/test_physician_xlsx.py until it is put in one of these.
REPORT_PLACED = ('status_line', 'report_ref', 'footer_note', 'title', 'subtitle', 'strip', 'metrics', 'rows', 'record',
                 'scope', 'closing_title', 'closing_text', 'header_suffix',
                 # release 3 (R3-17): the third sheet's rows and its sentence, and the answers' addendum on About
                 'diagnosis_rows', 'diagnoses_note', 'empty_diagnoses_text', 'answers_closing',
                 'addenda_note')  # ruling DA-18: the title rows and About
REPORT_CHECKED = ('kind', 'empty_rows_text', 'review_title', 'review_items', 'notes_title', 'notes',
                  'diagnoses_heading', 'answers_title', 'answers')
REPORT_USED = ('not_recorded', 'units_missing', 'zone')
REPORT_LEFT_OUT = ('identity_line', 'eyebrow', 'codes_heading', 'codes_side_note', 'evidence_eyebrow', 'evidence_title',
                   'evidence_identity', 'no_evidence_text', 'document_title', 'as_of', 'header_title',
                   'diagnoses_side_note', 'answers_side_note',
                   # release 4.5: the page check's section stays the PDF's (the plan's: Excel prints nothing of it)
                   'page_checks_title', 'page_checks_side_note', 'page_checks')
ROW_PLACED = ('code', 'label', 'details', 'units', 'evidence_ref')
ROW_CHECKED = ('caption', 'status', 'units_shown', 'compact_code')
ROW_LEFT_OUT = ('evidence', 'note')

# Every fixed problem name the shape check, the cell rules and the gate give: what Refused carries and what
# exports.render_xlsx logs (logged_name). Never a value.
PROBLEMS = (
    # the shape check (write)
    'report-not-approved', 'report-has-no-rows', 'rows-do-not-match-items', 'report-holds-draft-parts',
    'line-not-approved', 'code-differs', 'units-differ', 'caption-differs', 'status-differs', 'label-differs',
    'approval-time-differs', 'line-and-modifiers-differ', 'agent-marking-differs', 'evidence-ref-differs',
    'strip-differs', 'record-differs', 'scope-differs', 'report-format-differs', 'metrics-differ',
    # release 3's content (R3-17): a code row's lines, the diagnoses, the sections
    'line-notes-differ', 'row-kind-differs', 'diagnoses-do-not-match', 'diagnosis-not-approved', 'diagnosis-differs',
    'diagnoses-section-differs', 'answers-differ', 'correction-differs',
    # the cell rules (write)
    'cell-too-long',
    # the gate (problems)
    'not-a-zip', 'zip-damaged', 'parts-differ', 'entry-not-stored', 'entry-time-differs', 'doctype-or-entity',
    'not-utf8', 'not-xml', 'root-differs', 'child-order', 'formula', 'cell-type', 'cell-style', 'row-order',
    'cell-reference', 'dimension', 'styles-count', 'attribute-missing', 'pane', 'ignored-errors',
    'cell-text-too-long', 'sheet-names', 'synthetic-marker', 'unreadable',
    # the gate's closed world (refutation round 1, record-2, record-3, opens-0)
    'zip-not-canonical', 'constant-part-differs', 'namespace', 'comment-or-instruction', 'element-unexpected',
    'attribute-unexpected', 'text-unexpected', 'cell-text-escape', 'not-canonical',
    # the closed world's rows and their cells (the round's check, X1-11)
    'row-numbers', 'cell-unexpected',
    # release 3.1's line (R4-7): the row above each sheet's closing marker is the AMA's line, exactly
    'ama-line',
)

# The attributes each element must carry (EXCEL-SPEC 3.2.4): the writer writes them, the gate checks them, and
# tests/test_physician_xlsx.py holds both to this one table. 'r:' is the relationships namespace.
REQUIRED_ATTRIBUTES = {
    # marked required by ECMA-376 (recalled, not measured)
    'dimension': ('ref',), 'sheetView': ('workbookViewId',), 'sheetFormatPr': ('defaultRowHeight',),
    'sz': ('val',), 'name': ('val',), 'family': ('val',),
    'pageMargins': ('left', 'right', 'top', 'bottom', 'header', 'footer'), 'ignoredError': ('sqref',),
    'sheet': ('name', 'sheetId', 'r:id'), 'cellStyle': ('xfId',), 'Relationship': ('Id', 'Type', 'Target'),
    'Default': ('Extension', 'ContentType'), 'Override': ('PartName', 'ContentType'),
    # col's min and max are the schema's; its width and customWidth, with the rest, this design's
    'col': ('min', 'max', 'width', 'customWidth'),
    'pane': ('ySplit', 'topLeftCell', 'activePane', 'state'), 'selection': ('pane', 'activeCell', 'sqref'),
    'row': ('r',), 'c': ('r', 's'), 'xf': ('numFmtId', 'fontId', 'fillId', 'borderId'),
}
ROOTS = {'[Content_Types].xml': f'{{{TYPES_NS}}}Types', '_rels/.rels': f'{{{PACKAGE_RELS}}}Relationships',
         'xl/workbook.xml': f'{{{MAIN}}}workbook', 'xl/_rels/workbook.xml.rels': f'{{{PACKAGE_RELS}}}Relationships',
         'xl/styles.xml': f'{{{MAIN}}}styleSheet', 'xl/worksheets/sheet1.xml': f'{{{MAIN}}}worksheet',
         'xl/worksheets/sheet2.xml': f'{{{MAIN}}}worksheet', 'xl/worksheets/sheet3.xml': f'{{{MAIN}}}worksheet'}
# The worksheets, each with what the gate holds it to: the first sheet's codes, About, release 3's diagnoses (in PARTS'
# order, the workbook's sheets in SHEET_NAMES' order)
CODES, ABOUT, DIAGNOSES = 'codes', 'about', 'diagnoses'
SHEETS = (('xl/worksheets/sheet1.xml', CODES), ('xl/worksheets/sheet2.xml', ABOUT),
          ('xl/worksheets/sheet3.xml', DIAGNOSES))
WORKSHEET_CHILDREN = ('dimension', 'sheetViews', 'sheetFormatPr', 'cols', 'sheetData', 'pageMargins', 'ignoredErrors')
STYLE_CHILDREN = ('fonts', 'fills', 'borders', 'cellStyleXfs', 'cellXfs', 'cellStyles')

_XML_ILLEGAL = re.compile('[\ud800-\udfff￾￿]')  # what XML 1.0 forbids that clean_text leaves
_ESCAPE_RUN = re.compile('_(?=x[0-9A-Fa-f]{4}_)')  # an underscore that starts a run SpreadsheetML reads as escaped
_ESCAPED = re.compile('_x([0-9A-Fa-f]{4})_')
_NUMBER = re.compile('0|[1-9][0-9]{0,14}')
_UNITS_NUMBER = re.compile('[0-9]{1,15}')  # Excel holds fifteen significant digits (recalled)
_REF = re.compile('([A-Z]{1,3})([1-9][0-9]*)')
_DIGITS = re.compile('[0-9]+')


class Refused(Exception):
    """The report cannot be carried exactly; the one argument is a name from PROBLEMS."""


def words(text: str) -> str:
    """``text`` with the white space a ReportLab Paragraph prints: its ends stripped and every run between words one
    space, by ReportLab's own strip and split (a no-break space stays inside its word, as the PDF keeps it)."""
    return ' '.join(_rl_split(_rl_strip(text)))


def xml_safe(text: str) -> str:
    """``text`` with each character XML 1.0 forbids that clean_text leaves (a surrogate, U+FFFE, U+FFFF) replaced by
    U+FFFD, what the PDF prints for them; nothing else is changed."""
    return _XML_ILLEGAL.sub(pdf.REPLACEMENT, text)


def cell_text(value) -> str:
    """A value as a text cell holds it: xml_safe(words(clean_text(value)))."""
    return xml_safe(words(pdf.clean_text(value)))


def prints_nothing(value) -> bool:
    """``value`` prints nothing where the PDF prints it: None; ink to none of the report's fonts (pdf.blank); or laid
    out as nothing at all - only characters a ReportLab Paragraph reads as white space, by its own strip and split
    (cell_text). Of ReportLab's white space, U+1680 is the one character pdf.blank calls ink on the report's fonts
    (they draw it) - and a Paragraph never draws it, so a value of it alone prints nothing in the PDF and its cell would
    be empty. The one test of an empty value (refutation of the second writer, inject-1): _shown gives the not-recorded
    words for exactly these, so every value it keeps makes a cell, and the writer never leaves out a cell the gate
    requires; a value pdf.blank calls blank reads the not-recorded words here as in the PDF."""
    return value is None or pdf.blank(value) or not cell_text(value)


def utf16_units(text: str) -> int:
    return len(text) + sum(1 for ch in text if ord(ch) > 0xFFFF)


def decoded(text: str) -> str:
    """A <t>'s text as a spreadsheet reads it: every _xHHHH_ run the character it names."""
    return _ESCAPED.sub(lambda match: chr(int(match.group(1), 16)), text)


def logged_name(exc) -> str:
    """What exports.render_xlsx logs for ``exc``: a Refused's fixed problem name, 'Refused' for one carrying anything
    else, and the type's name for any other error - never an argument's value."""
    if isinstance(exc, Refused):
        name = exc.args[0] if len(exc.args) == 1 else None
        return name if isinstance(name, str) and name in PROBLEMS else 'Refused'
    return type(exc).__name__


# --- the shape check: the file is exact or it is not made -------------------------------------------------------------

def _shown(value, report) -> str:
    """A value the gate requires, as the PDF prints it (physician_pdf._value_or_absent): the not-recorded words when it
    prints nothing (prints_nothing) - a labelled value of the strip or the record, and a diagnosis's code."""
    return report.not_recorded if prints_nothing(value) else value


def release_3(snapshot_part) -> tuple:
    """(the code lines' release-3 parts by line, the approved diagnoses, the corrected date, the answers used) of the
    snapshot's 'release_3' (exports.release_3_snapshot), read exactly as physician_report.build reads it: nothing at all
    unless it says it is shown, which is release 2's report (U-Q4)."""
    r3 = snapshot_part if isinstance(snapshot_part, dict) else {}
    if not r3.get('shown'):
        return {}, [], None, []
    return r3.get('lines') or {}, r3.get('diagnoses') or [], r3.get('corrected'), r3.get('used') or []


def anesthesia_report(snapshot_part) -> bool:
    """Whether the snapshot's 'release_3' part is an anesthesia round's (its 'anesthesia_round', which
    exports.release_3_snapshot writes for an anesthesia round alone - the lead's D1152): then the file is
    ANESTHESIA_WRITER's, columns O to R; read whatever 'shown' says."""
    return isinstance(snapshot_part, dict) and snapshot_part.get('anesthesia_round') is True


def writer(anesthesia: bool) -> str:
    """The writer an approved report's file is made by (D-X-29), and the world its gate holds it to: ANESTHESIA_WRITER
    for an anesthesia round's report, WRITER - main 2a9ff087's file - for every other (the lead's D1152)."""
    return ANESTHESIA_WRITER if anesthesia else WRITER


def code_columns(wide: bool) -> int:
    """How many columns the codes sheet has: eighteen, A to R, in an anesthesia round's file (``wide``); fourteen, A to
    N, in every other."""
    return ord(LAST_ANESTHESIA_COLUMN if wide else LAST_CODE_COLUMN) - ord('A') + 1  # one letter: A is the first


def line_parts(extra) -> tuple:
    """(Diagnoses, Second check suggests, [the other lines]) of a code line's release-3 part: the words the PDF prints
    after each of the first two lines' prefixes, and its later lines whole, in its order - the claim's limit, the
    CPT-line fact, a chosen answer's sentence - each built with physician_report's own helpers."""
    if not extra:
        return '', '', []
    pointers, second = extra.get('pointers') or (), extra.get('second') or ()
    rest = [physician_report.POINTERS_MANY] if len(pointers) > 4 or len(second) > 4 else []
    rest += [extra['fact']] if extra.get('fact') else []
    rest += [physician_report.CHOSEN_LINE] if extra.get('chosen') else []
    return (' · '.join(physician_report._pointer_words(item) for item in pointers),
            ' · '.join(physician_report._pointer_words(item) for item in second), rest)


def _line_words(parts) -> list:
    """The lines the PDF prints under a code row, rebuilt from line_parts' cells: what proves the split is whole."""
    pointers, second, rest = parts
    return ([POINTERS_PREFIX + pointers] if pointers else []) + ([SECOND_PREFIX + second] if second else []) + rest


def anesthesia_parts(item) -> tuple:
    """(the line's anesthesia details in words, its minutes, its code's CMS base units, the second check's details in
    words) of a snapshot item - the cells O to R hold, '' or None where it has none - built with physician_report's own
    helpers (the anesthesia build's S6)."""
    mine = item.get(physician_report.customer.fable_result.ANESTHESIA_BLOCK)
    theirs = item.get('second_check_anesthesia')
    minutes = mine.get('minutes') if isinstance(mine, dict) else None
    return (physician_report.anesthesia_details(mine) if isinstance(mine, dict) else '',
            minutes if type(minutes) is int and minutes >= 0 else None,
            item.get('base_units') if type(item.get('base_units')) is int else None,
            physician_report.anesthesia_details(theirs) if isinstance(theirs, dict) else '')


def _anesthesia_lines(parts) -> list:
    """The anesthesia lines the PDF prints under a code row, rebuilt from anesthesia_parts' cells: what proves the
    split is whole (the minutes are inside the details' words too, so the number is the words' own)."""
    details, _minutes, base_units, second = parts
    return (([physician_report.ANESTHESIA_PREFIX + details] if details else [])
            + ([f'{physician_report.BASE_UNITS_PREFIX}{base_units}'] if base_units is not None else [])
            + ([physician_report.SECOND_ANESTHESIA_PREFIX + second] if second else []))


def _diagnosis_words(dx, zone) -> tuple:
    """The lines the PDF prints on an approved diagnosis's row, rebuilt from the third sheet's cells (when it was
    approved, its official title, its line and release, the official list's note, the agent's marking), in
    physician_report._diagnosis_row's order: what proves those cells are the row whole."""
    decision = dx['decided']
    words_ = [physician_report.when(decision.created_at, zone), TITLE_PREFIX + dx['title'] if dx.get('title') else None,
              f'Line {dx["line"]}' + (f' · ICD-10-CM {dx["release"]}' if dx.get('release') else ''),
              (dx.get('reference') or {}).get('text') or None]
    if decision.reviewer_kind == models.User.AGENT:
        words_.append(physician_report.AGENT_LINE)
    return tuple(item for item in words_ if item)


def check(report, items, snapshot_part=None) -> None:
    """Refused unless every string the layout splits is exactly what the PDF module's helpers make from the saved row
    (EXCEL-SPEC 3.2.2); the helpers are read at call time, so one a later release renames raises here. Release 3
    (R3-17): ``snapshot_part`` is the snapshot's 'release_3' - each code row's later lines are those its line's part
    prints and the split rebuilds them whole; each diagnosis row is _diagnosis_row's own and the third sheet's cells
    rebuild it whole; the sections, the corrected date and the answers are where its part says they are. A report
    holding release 3's content given no part (or the wrong one) is refused, never laid out without it."""
    extras, diagnoses, corrected, used = release_3(snapshot_part)
    wide = anesthesia_report(snapshot_part)  # the lead's D1152: O to R in an anesthesia round's file alone
    if report.kind != pdf.APPROVED:
        raise Refused('report-not-approved')
    if not report.rows:
        raise Refused('report-has-no-rows')
    if len(report.rows) != len(items):
        raise Refused('rows-do-not-match-items')
    if report.review_title is not None or report.review_items or report.notes:
        raise Refused('report-holds-draft-parts')
    for number, (row, item) in enumerate(zip(report.rows, items), start=1):
        decision = item['decided']
        if decision is None or decision.action != models.CodeDecision.APPROVE:
            raise Refused('line-not-approved')
        if row.code != item['code']:
            raise Refused('code-differs')
        if row.units != (str(item['units']) if item['units'] is not None else None):
            raise Refused('units-differ')
        if row.caption != 'Approved code':
            raise Refused('caption-differs')
        if row.status != 'Approved':
            raise Refused('status-differs')
        if row.units_shown is not True or row.compact_code is not False:
            raise Refused('row-kind-differs')
        if row.label != 'Approved by ' + physician_report._label(decision.reviewer):
            raise Refused('label-differs')
        agent = decision.reviewer_kind == models.User.AGENT
        base = 3 if agent else 2
        if (len(row.details) < base or (agent and row.details[2] != physician_report.AGENT_LINE)
                or (not agent and physician_report.AGENT_LINE in row.details[2:])):
            raise Refused('agent-marking-differs')
        if row.details[0] != physician_report.when(decision.created_at, report.zone):
            raise Refused('approval-time-differs')
        modifiers = physician_report._modifier_words(item['modifiers'])
        if not modifiers.startswith(MODIFIERS_PREFIX) or row.details[1] != f'Line {item["line"]} · {modifiers}':
            raise Refused('line-and-modifiers-differ')
        extra = extras.get(item['line'])
        lines = physician_report._line_words(extra) + physician_report._anesthesia_words(item)
        # every other report's file has no O to R (the lead's D1152): a line printing an anesthesia line refuses it
        rebuilt = _line_words(line_parts(extra)) + (_anesthesia_lines(anesthesia_parts(item)) if wide else [])
        if list(row.details[base:]) != lines or rebuilt != lines:
            raise Refused('line-notes-differ')
        if row.evidence_ref not in (f'Evidence {number:02d}', 'No excerpt'):
            raise Refused('evidence-ref-differs')
    if len(report.diagnosis_rows) != len(diagnoses):
        raise Refused('diagnoses-do-not-match')
    for position, (row, dx) in enumerate(zip(report.diagnosis_rows, diagnoses), start=len(items) + 1):
        decision = dx.get('decided')
        if decision is None or decision.action != models.CodeDecision.APPROVE:
            raise Refused('diagnosis-not-approved')
        want = physician_report._diagnosis_row(dx, physician_report.APPROVED, position, {}, False, zone=report.zone)
        shape = ('code', 'caption', 'label', 'details', 'units', 'status', 'units_shown', 'compact_code')
        if (any(getattr(row, name) != getattr(want, name) for name in shape)
                or _diagnosis_words(dx, report.zone) != row.details):
            raise Refused('diagnosis-differs')
        if row.evidence_ref not in (f'Evidence {position:02d}', 'No excerpt'):
            raise Refused('evidence-ref-differs')
    section = bool(diagnoses or any(extra.get('pointers') or extra.get('second') for extra in extras.values()))
    if (report.diagnoses_heading != (physician_report.DX_HEADING if section else '')
            or (not section and (report.diagnoses_note or report.empty_diagnoses_text))):
        raise Refused('diagnoses-section-differs')
    if bool(report.answers) != bool(used) or bool(report.answers_title) != bool(report.answers) or (
            report.answers_closing and not report.answers):
        raise Refused('answers-differ')
    if tuple(item.label for item in report.strip) != STRIP_LABELS:
        raise Refused('strip-differs')
    labels = tuple(item.label for item in report.record)
    if labels not in (RECORD_LABELS, RECORD_LABELS + (REVIEW_TYPE,)):
        raise Refused('record-differs')
    if tuple(item[0] for item in report.scope) != SCOPE_LABELS[:4] + (('Date of service',) if corrected else ()) \
            + SCOPE_LABELS[4:]:
        raise Refused('scope-differs')
    if corrected and tuple(report.scope[4]) != physician_report._corrected_scope(corrected, report.zone):
        raise Refused('correction-differs')
    if not isinstance(report.scope[-1][1], str) or not report.scope[-1][1].startswith(FORMAT_PREFIX):
        raise Refused('report-format-differs')
    metrics = report.metrics
    if (len(metrics) != 3 or metrics[0][0] != f'{len(report.rows):02d}' or not isinstance(metrics[1][0], str)
            or not _DIGITS.fullmatch(metrics[1][0])):
        raise Refused('metrics-differ')


# --- the layout -------------------------------------------------------------------------------------------------------

class _Sheet:
    """One worksheet's rows: {row number: [(column, xml)]}, in order; empty rows are never written."""

    def __init__(self, layout):
        self.layout, self.rows, self.next = layout, [], 1

    def row(self, *cells):
        """The next row: each cell (column 1.., kind 'text' or 'number', value, style); one with no text writes no
        cell."""
        out = []
        for column, kind, value, style in cells:
            ref = f'{_column(column)}{self.next}'
            if kind == 'number':
                out.append((column, f'<c r="{ref}" s="{NUMBER}"><v>{value}</v></c>'))
                continue
            text = self.layout.text(value)
            if text:
                out.append((column, f'<c r="{ref}" s="{style}" t="inlineStr"><is><t xml:space="preserve">'
                                    f'{escape(_ESCAPE_RUN.sub("_x005F_", text))}</t></is></c>'))
        self.rows.append((self.next, [xml for _, xml in sorted(out)]))
        self.next += 1

    def skip(self):
        self.next += 1

    def close(self, footer):
        """Every sheet's last two rows (release 3.1, R4-7): the AMA's line, then the synthetic marker."""
        self.row((1, 'text', ama.AMA_LINE, TEXT))
        self.row((1, 'text', footer, BOLD))

    @property
    def last(self) -> int:
        return self.rows[-1][0]


class _Layout:
    """The three sheets of one report; ``replaced`` once any cell's text had a character XML forbids."""

    def __init__(self, report, items, snapshot_part=None):
        self.report, self.items, self.replaced = report, items, False
        self.extras, self.diagnoses, self.corrected, _ = release_3(snapshot_part)
        self.wide = anesthesia_report(snapshot_part)  # O to R: an anesthesia round's file alone (the lead's D1152)

    def text(self, value) -> str:
        printed = words(pdf.clean_text(value))
        text = xml_safe(printed)
        if text != printed:
            self.replaced = True
        if utf16_units(text) > CELL_LIMIT:
            raise Refused('cell-too-long')  # never cut: a cut value is a wrong value (D-X-12)
        return text

    def title_row(self, title):
        """Row 2 of the two sheets that list codes, one of the four rows that never scroll away: the title, after the
        PDF's sentence on a signed addendum when it says one."""
        return (1, 'text', f'{self.report.addenda_note} {title}' if self.report.addenda_note else title, TEXT)

    def codes(self):
        report = self.report
        strip = {item.label: item.value for item in report.strip}
        service, encounter = _shown(strip['Date of service'], report), _shown(strip['Encounter'], report)
        prepared = report.scope[3][1]
        sheet = _Sheet(self)
        sheet.row((1, 'text', report.footer_note, BOLD))
        sheet.row(self.title_row(f'{report.title} · {report.header_suffix} · Prepared {prepared}'))
        sheet.skip()  # an empty row, so Sort and Filter find the table on its own (C1-4)
        sheet.row(*[(column, 'text', header, BOLD)
                    for column, header in enumerate(HEADERS[:code_columns(self.wide)], start=1)])
        widest = 0
        for number, (row, item) in enumerate(zip(report.rows, self.items), start=1):
            decision = item['decided']
            if row.units is None:
                units = (4, 'text', report.units_missing, TEXT)
            elif _UNITS_NUMBER.fullmatch(row.units):
                units = (4, 'number', str(int(row.units)), NUMBER)
            else:
                units = (4, 'text', row.units, TEXT)  # more digits than Excel holds: the text, as stored
            widest = max(widest, len(units[2] if units[1] == 'number' else self.text(units[2])))
            agent = row.details[2] if decision.reviewer_kind == models.User.AGENT else None
            pointers, second, rest = line_parts(self.extras.get(item['line']))
            later = ()
            if self.wide:  # the anesthesia build's S6, an anesthesia round's file alone (the lead's D1152)
                details, minutes, base_units, second_details = anesthesia_parts(item)
                later = ((15, 'text', details, TEXT),
                         *(((16, 'number', str(minutes), NUMBER),) if minutes is not None else ()),
                         *(((17, 'number', str(base_units), NUMBER),) if base_units is not None else ()),
                         (18, 'text', second_details, TEXT))
            sheet.row((1, 'number', str(number), NUMBER), (2, 'text', row.code, TEXT),
                      (3, 'text', physician_report._modifier_words(item['modifiers'])[len(MODIFIERS_PREFIX):], TEXT),
                      units, (5, 'text', service, TEXT),
                      (6, 'text', physician_report._label(decision.reviewer), TEXT),
                      (7, 'text', physician_report.when(decision.created_at, report.zone), TEXT),
                      (8, 'text', agent, TEXT), (9, 'text', item['line'], TEXT), (10, 'text', encounter, TEXT),
                      (11, 'text', row.evidence_ref, TEXT), (12, 'text', pointers, TEXT), (13, 'text', second, TEXT),
                      (14, 'text', ' '.join(rest), TEXT), *later)
        sheet.skip()
        sheet.close(report.footer_note)
        return sheet, units_width(widest)

    def diagnosis_sheet(self):
        """The third sheet: the approved diagnoses in the PDF's order, then the PDF's sentence under its Diagnoses
        section (the order and pointers are the coding review's suggestion; with none approved, its sentence saying so
        first), or that the report lists none."""
        report = self.report
        strip = {item.label: item.value for item in report.strip}
        encounter = _shown(strip['Encounter'], report)
        sheet = _Sheet(self)
        sheet.row((1, 'text', report.footer_note, BOLD))
        sheet.row(self.title_row(f'{DX_TITLE} · {report.header_suffix} · Prepared {report.scope[3][1]}'))
        sheet.skip()  # as on the first sheet (C1-4)
        sheet.row(*[(column, 'text', header, BOLD) for column, header in enumerate(DX_HEADERS, start=1)])
        # No. is the PDF's number of the row: the PDF numbers its Diagnoses rows, and their evidence, on from the code
        # rows (physician_pdf._diagnoses_flow, _evidence_flow; check() holds each row's Evidence NN to it), so the
        # number names the same row in both files (refutation of the second writer, truth-0: it counted from 1 here)
        for number, dx in enumerate(self.diagnoses, start=len(report.rows) + 1):
            decision = dx['decided']
            agent = physician_report.AGENT_LINE if decision.reviewer_kind == models.User.AGENT else None
            # the code is the coding review's, which can print nothing and still be approved (a decision tests it with
            # Python's strip, which keeps U+200B): then the not-recorded words, never a missing cell (inject-1)
            sheet.row((1, 'number', str(number), NUMBER), (2, 'text', dx.get('letter'), TEXT),
                      (3, 'text', _shown(dx['code'], report), TEXT), (4, 'text', dx.get('title'), TEXT),
                      (5, 'text', dx['line'], TEXT),
                      (6, 'text', dx.get('release'), TEXT),
                      (7, 'text', physician_report._label(decision.reviewer), TEXT),
                      (8, 'text', physician_report.when(decision.created_at, report.zone), TEXT), (9, 'text', agent, TEXT),
                      (10, 'text', (dx.get('reference') or {}).get('text'), TEXT), (11, 'text', encounter, TEXT))
        sheet.skip()
        if not report.diagnoses_heading:
            note = NO_DIAGNOSES
        elif report.diagnosis_rows:
            note = report.diagnoses_note
        else:
            note = f'{report.empty_diagnoses_text} {report.diagnoses_note}'
        sheet.row((1, 'text', note, TEXT))
        sheet.close(report.footer_note)
        return sheet

    def about(self):
        report = self.report
        scope = {label: value for label, value, _ in report.scope}
        sheet = _Sheet(self)
        pair = (lambda label, value: sheet.row((1, 'text', label, BOLD), (2, 'text', value, TEXT)))
        sheet.row((1, 'text', report.footer_note, BOLD))
        pair('Report', report.title)
        pair('Status', report.status_line)
        pair('Summary', report.subtitle)
        for item in report.strip[1:]:  # the strip's Document is the title (D-X-6)
            pair(item.label, _shown(item.value, report))
        for value, label in report.metrics[:2]:
            sheet.row((1, 'text', label, BOLD), (2, 'number', str(int(value)), NUMBER))
        pair(report.metrics[2][1], report.metrics[2][0])
        for item in report.record:
            pair(item.label, _shown(item.value, report))
        pair('Coding review', scope['Coding review'])  # the Source document is the file's name, the excerpts the PDF's
        if report.addenda_note:
            pair(ADDENDUM_LABEL, report.addenda_note)
        pair('Prepared', scope['Prepared'])
        if self.corrected:  # release 3: the review scope's corrected date (the strip's Date of service is the new one)
            pair(CORRECTION_LABEL, scope['Date of service'])
        pair('Report format', 'Excel · ' + scope['Report format'][len(FORMAT_PREFIX):])
        pair('Report reference', report.report_ref)
        return sheet, pair

    def sheets(self):
        report = self.report
        codes, widest = self.codes()
        diagnoses = self.diagnosis_sheet()
        about, pair = self.about()
        if self.replaced:  # any sheet's text, the third's included: every cell but the constants below is laid out
            pair('Characters', CHARACTERS_NOTE)
        if report.answers:  # release 3: their questions, passages and typed words are the PDF's (D-X-5)
            pair(ANSWERS_LABEL, ANSWERS_NOTE + (f' {report.answers_closing}' if report.answers_closing else ''))
        pair('Evidence', EVIDENCE_NOTE)
        about.skip()
        about.row((1, 'text', report.closing_title, BOLD))
        about.row((1, 'text', report.closing_text, TEXT))
        about.close(report.footer_note)
        widths = tuple(widest if width is None else width for width in WIDTHS[:code_columns(self.wide)])
        return (_worksheet(codes, LAST_ANESTHESIA_COLUMN if self.wide else LAST_CODE_COLUMN, widths, selected=True,
                           frozen=True),
                _worksheet(about, 'B', ABOUT_WIDTHS, selected=False, frozen=False),
                _worksheet(diagnoses, 'K', DX_WIDTHS, selected=False, frozen=True))


def units_width(longest: int) -> int:
    """Column D's width: its longest value plus two, at least 8 and at most 30 (C1-8), so a number never shows as
    ########."""
    return min(30, max(8, longest + 2))


def _column(number: int) -> str:
    out = ''
    while number:
        number, rest = divmod(number - 1, 26)
        out = chr(65 + rest) + out
    return out


def _view(selected: bool, frozen: bool) -> str:
    """A worksheet's sheetView: the first sheet is the one shown (tabSelected); the two tables freeze rows 1 to 4."""
    pane = ('<pane ySplit="4" topLeftCell="A5" activePane="bottomLeft" state="frozen"/><selection pane="bottomLeft" '
            'activeCell="A5" sqref="A5"/>') if frozen else ''
    opening = '<sheetView tabSelected="1" workbookViewId="0"' if selected else '<sheetView workbookViewId="0"'
    return f'<sheetViews>{opening}>{pane}</sheetView></sheetViews>' if pane else f'<sheetViews>{opening}/></sheetViews>'


def _worksheet(sheet, last_column, widths, *, selected, frozen) -> bytes:
    used = f'A1:{last_column}{sheet.last}'
    cols = ''.join(f'<col min="{n}" max="{n}" width="{width}" customWidth="1"/>' for n, width in enumerate(widths, 1))
    data = ''.join(f'<row r="{number}">{"".join(cells)}</row>' for number, cells in sheet.rows)
    return (f'{HEAD}<worksheet xmlns="{MAIN}" xmlns:r="{RELS}"><dimension ref="{used}"/>{_view(selected, frozen)}'
            f'<sheetFormatPr defaultRowHeight="15"/><cols>{cols}</cols><sheetData>{data}</sheetData>'
            '<pageMargins left="0.7" right="0.7" top="0.75" bottom="0.75" header="0.3" footer="0.3"/>'
            f'<ignoredErrors><ignoredError sqref="{used}" numberStoredAsText="1"/></ignoredErrors></worksheet>'
            ).encode('utf-8')


# --- the package ------------------------------------------------------------------------------------------------------

def _constant_parts() -> dict:
    sheet_type = 'application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml'
    rel = f'{RELS}/'
    return {
        '[Content_Types].xml': (
            f'{HEAD}<Types xmlns="{TYPES_NS}">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            f'<Override PartName="/xl/worksheets/sheet1.xml" ContentType="{sheet_type}"/>'
            f'<Override PartName="/xl/worksheets/sheet2.xml" ContentType="{sheet_type}"/>'
            f'<Override PartName="/xl/worksheets/sheet3.xml" ContentType="{sheet_type}"/>'
            '<Override PartName="/xl/styles.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/></Types>'),
        '_rels/.rels': (
            f'{HEAD}<Relationships xmlns="{PACKAGE_RELS}">'
            f'<Relationship Id="rId1" Type="{rel}officeDocument" Target="xl/workbook.xml"/></Relationships>'),
        'xl/workbook.xml': (
            f'{HEAD}<workbook xmlns="{MAIN}" xmlns:r="{RELS}"><bookViews><workbookView/></bookViews><sheets>'
            f'<sheet name="{SHEET_NAMES[0]}" sheetId="1" r:id="rId1"/><sheet name="{SHEET_NAMES[1]}" sheetId="2" '
            f'r:id="rId2"/><sheet name="{SHEET_NAMES[2]}" sheetId="3" r:id="rId4"/></sheets></workbook>'),
        'xl/_rels/workbook.xml.rels': (
            f'{HEAD}<Relationships xmlns="{PACKAGE_RELS}">'
            f'<Relationship Id="rId1" Type="{rel}worksheet" Target="worksheets/sheet1.xml"/>'
            f'<Relationship Id="rId2" Type="{rel}worksheet" Target="worksheets/sheet2.xml"/>'
            f'<Relationship Id="rId3" Type="{rel}styles" Target="styles.xml"/>'
            f'<Relationship Id="rId4" Type="{rel}worksheet" Target="worksheets/sheet3.xml"/></Relationships>'),
        'xl/styles.xml': (
            f'{HEAD}<styleSheet xmlns="{MAIN}">'
            '<fonts count="2"><font><sz val="11"/><name val="Calibri"/><family val="2"/></font>'
            '<font><b/><sz val="11"/><name val="Calibri"/><family val="2"/></font></fonts>'
            '<fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/>'
            '</fill></fills><borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'
            '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
            '<cellXfs count="4"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
            '<xf numFmtId="0" fontId="1" fillId="0" borderId="0" xfId="0" applyFont="1" quotePrefix="1"/>'
            '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0" quotePrefix="1"/>'
            '<xf numFmtId="1" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/></cellXfs>'
            '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>'),
    }


def _package(sheet1: bytes, sheet2: bytes, sheet3: bytes) -> bytes:
    parts = {name: data.encode('utf-8') for name, data in _constant_parts().items()}
    parts['xl/worksheets/sheet1.xml'], parts['xl/worksheets/sheet2.xml'] = sheet1, sheet2
    parts['xl/worksheets/sheet3.xml'] = sheet3
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w') as archive:
        for name in PARTS:
            info = zipfile.ZipInfo(name, date_time=ZIP_TIME)
            info.compress_type = zipfile.ZIP_STORED  # the bytes depend on no zlib build (R4 section 6)
            info.external_attr = 0o600 << 16
            info.create_system = 3
            archive.writestr(info, parts[name])
    return buffer.getvalue()


def write(report, items, snapshot_part=None) -> bytes:
    """The Excel file of the approved ``report`` (physician_report.build's), its snapshot ``items`` and its snapshot's
    'release_3' (``snapshot_part``): the shape check, the layout, then the package. Refused when the report cannot be
    carried exactly or a cell would be over the limit."""
    check(report, items, snapshot_part)
    return _package(*_Layout(report, items, snapshot_part).sheets())


# --- the gate: what every made file is checked for before it is stored ------------------------------------------------
# A closed world (refutation round 1: record-2, record-3, opens-0). The gate accepts only the package this writer makes
# and refuses everything else, rather than looking for shapes it knows to be bad: the zip laid out byte for byte as
# _package lays it out; the five parts that never vary the design's own bytes, pinned here by digest (a comparison with
# _constant_parts() would compare the writer with itself, and pass a writer whose constant changed); each worksheet
# holding only MAIN's elements where the writer puts them, with exactly the attributes and values it writes - its rows
# numbered as _Layout numbers a sheet of as many rows, and each row's cells only in the columns, of the types and in
# the styles _Layout gives that row (the round's check, X1-11), every cell it always writes there present and column
# D as wide as the writer makes it for the D cells the sheet holds (round 2, gate-0 and gate-2) - no namespace but the
# two it declares, no comment, instruction or stray text, and its bytes its tree written as the writer writes one.
# Beside them, the checks of what the file holds (no formula, a string or a number in every cell, the order of rows
# and cells, the used range, the frozen pane, the markers) name their own problems.
# A fresh render of the same snapshot compared with the stored bytes was weighed and not built: the writer is
# deterministic, but a second render runs the same code, so it can fail only on a writer that is not, never on one that
# is wrong - and a wrong writer is the only way a shape outside this world reaches the gate.

XML_SPACE = '{http://www.w3.org/XML/1998/namespace}space'
# The five constant parts' sha256, so a change to any of them is made deliberately in two places (and with WRITER,
# D-X-29); tests/test_physician_xlsx.py holds _constant_parts() to these. xlsx-writer@2 changed three of them (the third
# sheet's content type, its sheet and its relationship, rId4 so the styles keep rId3); .rels and the styles are @1's.
CONSTANT_PART_SHA256 = {
    '[Content_Types].xml': 'ae1263fa95833838820b94c4d908a641e82ecafcdd56d5efbf5c08f88db925a5',
    '_rels/.rels': '9f96bb683e71c45171c7ae310bf6c37fb5a834bb9738497ac7084c42ac9c2d9a',
    'xl/workbook.xml': '44883ca6751300b57fb2d2a515a3fa3e440069860e0248cc545384c396cc649e',
    'xl/_rels/workbook.xml.rels': '872d43ae8ff0c7a83b98425fa6783a4990fe89504f6fefd5a6cd482072e47063',
    'xl/styles.xml': '5b529111427ae0e4f3c0077594286a679f9980635e550fc13ede4fb6561554d6',
}
# _package's zip, as zipfile writes it: version 2.0, made on Unix, stored, dated ZIP_TIME, the writer's mode.
_LOCAL_ENTRY = struct.Struct('<4sHHHHHIIIHH')
_CENTRAL_ENTRY = struct.Struct('<4sHHHHHHIIIHHHHHII')
_END_RECORD = struct.Struct('<4sHHHHIIH')
ZIP_VERSION, ZIP_MADE_BY, ZIP_MODE = 20, (3 << 8) | 20, 0o600 << 16
ZIP_DOS_TIME, ZIP_DOS_DATE = 0, (1 << 5) | 1  # ZIP_TIME, 1980-01-01 00:00:00, as a zip stores it
_ROW_NUMBER = re.compile('[1-9][0-9]*')
_TEXT_STYLE = re.compile(f'[{BOLD}{TEXT}]')
# How many rows _Layout writes on About: 22 (the marker, the report's facts by check()'s labels, Evidence, the closing
# two, the AMA's line and the marker), one more for each of a Review type, the corrected date (release 3), the
# Characters row, the Answers row (release 3) and the Addendum row (ruling DA-18).
ABOUT_ROWS = (22, 23, 24, 25, 26, 27)
# The cells _Layout writes, by (t, s): a text cell in bold, a text cell, a number (X1-11, one level down from the rows).
_BOLD_CELL, _TEXT_CELL, _NUMBER_CELL = ('inlineStr', str(BOLD)), ('inlineStr', str(TEXT)), (None, str(NUMBER))
_CODE_CELLS = {'A': (_NUMBER_CELL,), 'D': (_NUMBER_CELL, _TEXT_CELL),
               **{column: (_TEXT_CELL,) for column in 'BCEFGHIJKLMN'}}
# and in an anesthesia round's file alone (ANESTHESIA_WRITER's; the lead's D1152) the anesthesia build's S6 columns: the
# details and the second check's as text, the minutes and the base units as numbers
_ANESTHESIA_CODE_CELLS = {**_CODE_CELLS, **{column: (_TEXT_CELL,) for column in 'OR'},
                          **{column: (_NUMBER_CELL,) for column in 'PQ'}}
# What the writer always writes there (refutation round 2, gate-0): every column of a code row but C, F and H, whose
# text is saved free text that can print nothing. About's values are all always there: the strip's and the record's
# read the not-recorded words when they print nothing (_shown, prints_nothing; inject-1), Approved by among them.
# L to N (release 3) hold a line's pointers and notes, and O to R (the anesthesia build's S6) its anesthesia lines,
# which it may not have
_CODE_ROW_ALWAYS = frozenset('ABDEGIJK')
# A diagnosis row of the third sheet (release 3): its number, then text; always its number, code (the not-recorded words
# when the coding review's code prints nothing: inject-1), line, approval time and encounter - its letter (none from the
# 13th on), title, release, member's name, agent marking and note may print nothing
_DX_CELLS = {'A': (_NUMBER_CELL,), **{column: (_TEXT_CELL,) for column in 'BCDEFGHIJK'}}
_DX_ROW_ALWAYS = frozenset('ACEHK')
# the codes sheet's as WRITER writes it (main 2a9ff087's); an anesthesia round's file has O to R too (_sheet_world)
LAST_COLUMNS = {CODES: LAST_CODE_COLUMN, ABOUT: 'B', DIAGNOSES: 'K'}
SHEET_WIDTHS = {CODES: WIDTHS[:code_columns(False)], ABOUT: ABOUT_WIDTHS, DIAGNOSES: DX_WIDTHS}


def _sheet_world(kind: str, wide: bool) -> tuple:
    """(the last column, the widths) of a worksheet of ``kind`` in a file of WRITER's or - ``wide`` - of
    ANESTHESIA_WRITER's (the lead's D1152): the codes sheet A to R in the second, every other sheet the same in both."""
    if kind == CODES and wide:
        return LAST_ANESTHESIA_COLUMN, WIDTHS
    return LAST_COLUMNS[kind], SHEET_WIDTHS[kind]


def _local(tag) -> str:
    return tag.rsplit('}', 1)[-1] if isinstance(tag, str) else ''


def _attribute(name: str) -> str:
    return f'{{{RELS}}}{name[2:]}' if name.startswith('r:') else name


def _main(name: str) -> str:
    return f'{{{MAIN}}}{name}'


def _laid_out(content: bytes) -> bool:
    """Whether ``content`` is laid out exactly as _package lays out the eight parts: from its first byte, each part's
    local entry (stored, dated ZIP_TIME, no extra field, no data descriptor, its own CRC), then the central directory
    naming the same entries with the writer's mode and no extra field or comment, then the end record with no comment,
    ending the file - so no byte is anywhere the writer puts none (a comment, an extra field, a gap, bytes after the
    end)."""
    offset, entries = 0, []
    for name in PARTS:
        if offset + _LOCAL_ENTRY.size > len(content):
            return False
        (signature, version, flags, method, dos_time, dos_date, crc, size, length, name_length,
         extra_length) = _LOCAL_ENTRY.unpack_from(content, offset)
        start = offset + _LOCAL_ENTRY.size + name_length + extra_length
        body = content[start:start + size]
        if ((signature, version, flags, method, dos_time, dos_date, extra_length, length)
                != (b'PK\x03\x04', ZIP_VERSION, 0, 0, ZIP_DOS_TIME, ZIP_DOS_DATE, 0, size)
                or content[offset + _LOCAL_ENTRY.size:start] != name.encode('ascii')
                or len(body) != size or zlib.crc32(body) != crc):
            return False
        entries.append((name.encode('ascii'), offset, crc, size))
        offset = start + size
    directory = offset
    for raw_name, local, crc, size in entries:
        if offset + _CENTRAL_ENTRY.size > len(content):
            return False
        fields = _CENTRAL_ENTRY.unpack_from(content, offset)
        end = offset + _CENTRAL_ENTRY.size + fields[10]
        wanted = (b'PK\x01\x02', ZIP_MADE_BY, ZIP_VERSION, 0, 0, ZIP_DOS_TIME, ZIP_DOS_DATE, crc, size, size,
                  0, 0, 0, 0, ZIP_MODE, local)
        if fields[:10] + fields[11:] != wanted or content[offset + _CENTRAL_ENTRY.size:end] != raw_name:
            return False
        offset = end
    return (len(content) == offset + _END_RECORD.size and _END_RECORD.unpack_from(content, offset)
            == (b'PK\x05\x06', 0, 0, len(PARTS), len(PARTS), offset - directory, directory, 0))


def _declarations(data: bytes) -> tuple:
    """(every namespace a part declares, as (prefix, uri, on its root), in order; whether it holds a comment or a
    processing instruction) - neither of which a parsed tree shows."""
    declared, aside, started = [], False, False
    for event, payload in ET.iterparse(io.BytesIO(data), events=('start', 'start-ns', 'comment', 'pi')):
        if event == 'start-ns':
            declared.append((*payload, not started))
        elif event == 'start':
            started = True
        else:
            aside = True
    return declared, aside


def _attributes(element, wanted, add) -> None:
    """``element`` carries exactly ``wanted`` - (name, a value or a pattern) pairs - in that order: a missing one is
    attribute-missing; another, another order or another value is attribute-unexpected."""
    names = [name for name, _ in wanted]
    if any(name not in element.attrib for name in names):
        add('attribute-missing')
    present = [(name, value) for name, value in element.attrib.items() if name in names]
    expected = [(name, want) for name, want in wanted if name in element.attrib]
    if (len(present) != len(element.attrib) or [name for name, _ in present] != [name for name, _ in expected]
            or not all(want.fullmatch(value) if isinstance(want, re.Pattern) else value == want
                       for (_, value), (_, want) in zip(present, expected))):
        add('attribute-unexpected')


def _skeleton(kind: str, last_row: int, units: str = '', wide: bool = False) -> tuple:
    """A worksheet of ``kind`` as the writer writes it but for its rows: (MAIN's tag, its attributes, its children -
    None for sheetData, whose rows _rows_shape reads); ``units`` is column D's width of the codes sheet, as _units_width
    reads it from the rows; ``wide``: in an anesthesia round's file (_sheet_world, the lead's D1152)."""
    last_column, widths = _sheet_world(kind, wide)
    used = f'A1:{last_column}{last_row}'
    cols = tuple(('col', (('min', str(n)), ('max', str(n)), ('width', units if width is None else str(width)),
                          ('customWidth', '1')), ())
                 for n, width in enumerate(widths, start=1))
    frozen = (('pane', (('ySplit', '4'), ('topLeftCell', 'A5'), ('activePane', 'bottomLeft'), ('state', 'frozen')), ()),
              ('selection', (('pane', 'bottomLeft'), ('activeCell', 'A5'), ('sqref', 'A5')), ()))
    view = {CODES: ('sheetView', (('tabSelected', '1'), ('workbookViewId', '0')), frozen),
            ABOUT: ('sheetView', (('workbookViewId', '0'),), ()),
            DIAGNOSES: ('sheetView', (('workbookViewId', '0'),), frozen)}[kind]
    margins = (('left', '0.7'), ('right', '0.7'), ('top', '0.75'), ('bottom', '0.75'), ('header', '0.3'),
               ('footer', '0.3'))
    return ('worksheet', (), (
        ('dimension', (('ref', used),), ()), ('sheetViews', (), (view,)),
        ('sheetFormatPr', (('defaultRowHeight', '15'),), ()), ('cols', (), cols), ('sheetData', (), None),
        ('pageMargins', margins, ()),
        ('ignoredErrors', (), (('ignoredError', (('sqref', used), ('numberStoredAsText', '1')), ()),))))


def _units_width(rows) -> str:
    """Column D's width as the writer computes it (_Layout.codes, units_width) from this sheet's own D cells, so it is
    the width of exactly these values and no other (refutation round 2, gate-2): the longest of the code rows' - between
    the headers and the AMA's line above the closing marker - a number's digits or a text cell's text as the writer
    wrote it."""
    longest = 0
    for row in rows[3:-2]:
        for cell in row:
            ref = _REF.fullmatch(cell.get('r') or '')
            if ref is None or ref.group(1) != 'D':
                continue
            if 't' in cell.attrib:
                value = decoded(cell.findtext(f'{_main("is")}/{_main("t")}') or '')
            else:
                value = cell.findtext(_main('v')) or ''
            longest = max(longest, len(value))
    return str(units_width(longest))


def _row_numbers(kind: str, count: int) -> tuple | None:
    """The numbers _Layout gives the rows of a worksheet of ``kind`` that has ``count`` of them, None for a count it
    never writes (the round's check, X1-11). Every sheet ends with the AMA's line and the marker (release 3.1). The codes
    sheet, with at least one code: 1 and 2 (the marker, the title), 4 to ``count`` - 1 (the headers, then one row per
    code), then ``count`` + 1 and ``count`` + 2 - row 3 and the row after the codes are its empty rows. About, with
    ABOUT_ROWS rows: 1 to ``count`` - 4, then ``count`` - 2 to ``count`` + 1 (the closing title and text, the line and
    the marker, after its one empty row). The diagnoses (release 3), with any number of them: 1 and 2, 4 to ``count``
    - 2 (the headers, then one row per diagnosis), then ``count`` to ``count`` + 2 (the sentence, the line, the marker)
    - row 3 and the row after the diagnoses are its empty rows."""
    if kind == CODES:
        return (1, 2, *range(4, count), count + 1, count + 2) if count >= 6 else None
    if kind == ABOUT:
        return (*range(1, count - 3), count - 2, count - 1, count, count + 1) if count in ABOUT_ROWS else None
    return (1, 2, *range(4, count - 1), count, count + 1, count + 2) if count >= 6 else None


def _row_cells(kind: str, count: int, index: int, wide: bool = False) -> tuple:
    """({column: the cells, by (t, s), the writer may put there}, the columns it always fills) for the row at
    ``index`` of a worksheet of ``kind`` with ``count`` rows, as _Layout writes it (X1-11) - ``wide``, in an anesthesia
    round's file, its codes sheet's O to R too (the lead's D1152). The writer leaves a text
    cell out only when its text prints nothing, which only saved free text can do (U+1680 is ink to pdf.blank and white
    space to ReportLab's strip and split): a code row's modifiers (C), its member's name (F) and its agent marking,
    which a human's approval leaves empty (H) - and release 3's L to N, a line's pointers and notes, which it may not
    have; a diagnosis's letter, title, release, member's name, agent marking and note. Every other cell it writes is
    always there - the constants, the codes, the times, the lines, the references, the counts, the AMA's line, and
    every value About pairs with a label - so the gate requires it (refutation round 2, gate-0: a file with no CPT codes
    was stored and served). A value the gate requires that can print nothing - the strip's and the record's (a
    category name, members' names) and a diagnosis's code, the coding review's - reads the not-recorded words instead
    (_shown, prints_nothing): the second writer kept one pdf.blank calls ink and left its cell out, and the gate
    refused its own writer's file for that saved state every time (the independent refutation, inject-1)."""
    if index in (0, count - 1):  # the markers, whose text the marker check reads
        return {'A': (_BOLD_CELL,)}, {'A'}
    if index == count - 2:  # the AMA's line (release 3.1), whose text the line check reads
        return {'A': (_TEXT_CELL,)}, {'A'}
    if kind in (CODES, DIAGNOSES):
        headers = 'ABCDEFGHIJKLMNOPQR'[:code_columns(wide)] if kind == CODES else 'ABCDEFGHIJK'
        if index == 1:  # the title
            return {'A': (_TEXT_CELL,)}, {'A'}
        if index == 2:  # the headers
            return dict.fromkeys(headers, (_BOLD_CELL,)), set(headers)
        if kind == DIAGNOSES and index == count - 3:  # the Diagnoses section's sentence
            return {'A': (_TEXT_CELL,)}, {'A'}
        if kind == CODES:
            return (_ANESTHESIA_CODE_CELLS if wide else _CODE_CELLS), _CODE_ROW_ALWAYS
        return _DX_CELLS, _DX_ROW_ALWAYS
    if index == count - 4:  # the closing title
        return {'A': (_BOLD_CELL,)}, {'A'}
    if index == count - 3:  # the closing text
        return {'A': (_TEXT_CELL,)}, {'A'}
    if index in (8, 9):  # the two counts
        return {'A': (_BOLD_CELL,), 'B': (_NUMBER_CELL,)}, {'A', 'B'}
    return {'A': (_BOLD_CELL,), 'B': (_TEXT_CELL,)}, {'A', 'B'}  # a label and its value


def _shaped(element, shape, add) -> None:
    """``element`` is ``shape``'s: its tag, exactly its attributes, and exactly its children, each shaped in turn."""
    tag, attributes, children = shape
    if element.tag != _main(tag):
        add('element-unexpected')
        return
    _attributes(element, attributes, add)
    if children is None:
        _rows_shape(element, add)
        return
    if len(element) != len(children):
        add('element-unexpected')
    for child, expected in zip(element, children):
        _shaped(child, expected, add)


def _rows_shape(data, add) -> None:
    """sheetData holds rows of cells only, as the writer writes them: a row its number alone; a text cell its reference,
    a text style and t="inlineStr" and one <is> holding one <t xml:space="preserve">; a number cell its reference and
    the number style and one <v>."""
    for row in data:
        if row.tag != _main('row') or not len(row):
            add('element-unexpected')
            continue
        _attributes(row, (('r', _ROW_NUMBER),), add)
        for cell in row:
            if cell.tag != _main('c'):
                add('element-unexpected')
                continue
            text = 't' in cell.attrib
            _attributes(cell, (('r', _REF), ('s', _TEXT_STYLE), ('t', 'inlineStr')) if text
                        else (('r', _REF), ('s', str(NUMBER))), add)
            inner = list(cell)
            if [child.tag for child in inner] != [_main('is' if text else 'v')]:
                add('element-unexpected')
                continue
            _attributes(inner[0], (), add)
            if text:
                shown = list(inner[0])
                if [child.tag for child in shown] != [_main('t')]:
                    add('element-unexpected')
                    continue
                _attributes(shown[0], ((XML_SPACE, 'preserve'),), add)
                inner = shown
            if len(inner[0]):
                add('element-unexpected')


def _written(element, root: bool = True) -> str:
    """``element`` as the writer writes an element of a worksheet: MAIN's names unprefixed, its attributes in order
    (xml:space as such), its text escaped as escape() escapes it, an element with no text and no child closed on
    itself; the root declares MAIN and the relationships namespace, as _worksheet does."""
    attributes = (f' xmlns="{MAIN}" xmlns:r="{RELS}"' if root else '') + ''.join(
        f' {"xml:space" if name == XML_SPACE else name}="{escape(value, {chr(34): "&quot;"})}"'
        for name, value in element.attrib.items())
    inner = (escape(element.text) if element.text else '') + ''.join(_written(child, False) for child in element)
    tag = _local(element.tag)
    return f'<{tag}{attributes}>{inner}</{tag}>' if inner else f'<{tag}{attributes}/>'


def _cells(sheet, add) -> tuple:
    """(first row, last row, every cell's decoded text by reference) of a worksheet's sheetData, after its order, types
    and styles are checked; the used range as (last column number, last row). Every tag is compared with MAIN's: an
    element of another namespace is not SpreadsheetML's, whatever its local name."""
    data = sheet.find(_main('sheetData'))
    rows = [] if data is None else list(data)
    texts, last_row, last_col, previous = {}, 0, 0, 0
    for row in rows:
        number = row.get('r')
        if row.tag != _main('row') or not number or not _DIGITS.fullmatch(number) or int(number) <= previous:
            add('row-order')
            continue
        previous, column_before = int(number), 0
        for cell in row:
            ref = _REF.fullmatch(cell.get('r') or '')
            if cell.tag != _main('c') or ref is None or ref.group(2) != number:
                add('cell-reference')
                continue
            column = _column_number(ref.group(1))
            if column <= column_before:
                add('cell-reference')
            column_before = column
            last_row, last_col = max(last_row, int(number)), max(last_col, column)
            kind, style, children = cell.get('t'), cell.get('s'), list(cell)
            if kind == 'inlineStr':
                inline = children[0] if len(children) == 1 and children[0].tag == _main('is') else None
                shown = list(inline) if inline is not None else []
                if len(shown) != 1 or shown[0].tag != _main('t') or len(shown[0]) or not shown[0].text:
                    add('cell-type')
                    continue
                if style not in (str(BOLD), str(TEXT)):
                    add('cell-style')
                text = decoded(shown[0].text)
                if _ESCAPE_RUN.sub('_x005F_', text) != shown[0].text:  # a run the writer would have escaped
                    add('cell-text-escape')
                if utf16_units(text) > CELL_LIMIT:
                    add('cell-text-too-long')
                texts[cell.get('r')] = text
            elif kind is None:
                value = children[0] if len(children) == 1 and children[0].tag == _main('v') else None
                if value is None or len(value) or not _NUMBER.fullmatch(value.text or ''):
                    add('cell-type')
                    continue
                if style != str(NUMBER):
                    add('cell-style')
            else:
                add('cell-type')
    first = rows[0] if rows else None
    last = rows[-1] if rows else None
    return first, last, texts, (last_col, last_row)


def _column_number(letters: str) -> int:
    number = 0
    for letter in letters:
        number = number * 26 + ord(letter) - 64
    return number


def _range(text) -> tuple | None:
    found = re.fullmatch('A1:([A-Z]{1,3})([1-9][0-9]*)', text or '')
    return (_column_number(found.group(1)), int(found.group(2))) if found else None


def _marker(row, texts) -> bool:
    if row is None or len(row) != 1:
        return False
    ref = row[0].get('r') or ''
    return ref == f'A{row.get("r")}' and texts.get(ref) == physician_report.SYNTHETIC_FOOTER


def _ama_line(row, texts) -> bool:
    """``row`` is the AMA's line as the writer writes it above each sheet's closing marker (release 3.1, R4-7): one
    cell, in column A, holding studio.ama.AMA_LINE exactly."""
    if row is None or len(row) != 1:
        return False
    ref = row[0].get('r') or ''
    return ref == f'A{row.get("r")}' and texts.get(ref) == ama.AMA_LINE


def _worksheet_problems(sheet, data: bytes, kind: str, add, wide: bool = False) -> None:
    if [child.tag for child in sheet] != [_main(name) for name in WORKSHEET_CHILDREN]:
        add('child-order')
    if any(_local(element.tag) == 'f' for element in sheet.iter()):
        add('formula')
    for element in sheet.iter():
        if not element.tag.startswith(f'{{{MAIN}}}') or any(
                name.startswith('{') and name != XML_SPACE for name in element.attrib):
            add('namespace')
        if element.tail or (element.text and element.tag not in (_main('t'), _main('v'))):
            add('text-unexpected')
    head, tail, texts, used = _cells(sheet, add)
    table = sheet.find(_main('sheetData'))
    rows = [] if table is None else list(table)
    numbers = _row_numbers(kind, len(rows))  # held to the writer's own numbering, never only to an ascending one
    if numbers is None or [row.get('r') for row in rows] != [str(number) for number in numbers]:
        add('row-numbers')
    for index, row in enumerate(rows):  # each cell only in a column the writer fills in that row, as it writes it there
        allowed, always = _row_cells(kind, len(rows), index, wide)
        filled = set()
        for cell in row:
            ref = _REF.fullmatch(cell.get('r') or '')
            column = ref.group(1) if ref else ''
            filled.add(column)
            if (cell.get('t'), cell.get('s')) not in allowed.get(column, ()):
                add('cell-unexpected')
        if not always <= filled:
            add('cell-unexpected')
    last_row = int(tail.get('r')) if tail is not None and _DIGITS.fullmatch(tail.get('r') or '') else used[1]
    _shaped(sheet, _skeleton(kind, last_row, _units_width(rows) if kind == CODES else '', wide), add)
    dimension = sheet.find(_main('dimension'))
    covered = _range(dimension.get('ref')) if dimension is not None else None
    if covered is None or covered[0] < used[0] or covered[1] < used[1]:
        add('dimension')
    ignored = sheet.findall(f'{_main("ignoredErrors")}/{_main("ignoredError")}')
    if not ignored or not any(_range(item.get('sqref')) == used and item.get('numberStoredAsText') == '1'
                              for item in ignored):
        add('ignored-errors')
    if kind in (CODES, DIAGNOSES):
        pane = sheet.find(f'{_main("sheetViews")}/{_main("sheetView")}/{_main("pane")}')
        if pane is None or (pane.get('state'), pane.get('ySplit'), pane.get('topLeftCell')) != ('frozen', '4', 'A5'):
            add('pane')
    if not (_marker(head, texts) and _marker(tail, texts)) or head is tail:
        add('synthetic-marker')
    if len(rows) < 2 or not _ama_line(rows[-2], texts):
        add('ama-line')
    if data != (HEAD + _written(sheet)).encode('utf-8'):
        add('not-canonical')


def _wide(roots, writer) -> bool:
    """Whether the file is held to ANESTHESIA_WRITER's world (the lead's D1152): ``writer``'s, when the caller names
    one; with none named, the codes sheet's used range ending in its last column, R (anything else is held to WRITER's,
    A to N, and fails it)."""
    if writer is not None:
        return writer == ANESTHESIA_WRITER
    codes = roots.get(SHEETS[0][0])
    dimension = codes.find(_main('dimension')) if codes is not None else None
    covered = _range(dimension.get('ref')) if dimension is not None else None
    return covered is not None and covered[0] == code_columns(True)


def _inspect(content, add, writer=None) -> None:
    if not isinstance(content, (bytes, bytearray)) or not bytes(content[:4]) == b'PK\x03\x04':
        add('not-a-zip')
        return
    content = bytes(content)
    try:
        archive = zipfile.ZipFile(io.BytesIO(content))
    except (zipfile.BadZipFile, OSError, ValueError, EOFError):
        add('not-a-zip')
        return
    with archive:
        infos = archive.infolist()
        if tuple(info.filename for info in infos) != PARTS:
            add('parts-differ')
        for info in infos:
            if info.compress_type != zipfile.ZIP_STORED:
                add('entry-not-stored')
            if info.date_time != ZIP_TIME:
                add('entry-time-differs')
        if not _laid_out(content):
            add('zip-not-canonical')
        try:
            damaged = archive.testzip() is not None
        except Exception:  # noqa: BLE001 - an entry that cannot be read is a damaged zip
            damaged = True
        if damaged:
            add('zip-damaged')
            return
        roots, raw = {}, {}
        for info in infos:
            data = archive.read(info)
            if b'<!DOCTYPE' in data or b'<!ENTITY' in data:
                add('doctype-or-entity')
                continue
            if info.filename in CONSTANT_PART_SHA256 and hashlib.sha256(data).hexdigest() != CONSTANT_PART_SHA256[
                    info.filename]:
                add('constant-part-differs')
            try:
                data.decode('utf-8')
            except UnicodeDecodeError:
                add('not-utf8')
                continue
            try:
                roots[info.filename] = ET.fromstring(data)
                declared, aside = _declarations(data)
            except ET.ParseError:
                add('not-xml')
                continue
            raw[info.filename] = data
            if aside:
                add('comment-or-instruction')
            if info.filename.startswith('xl/worksheets/') and declared != [('', MAIN, True), ('r', RELS, True)]:
                add('namespace')
    for name, root in roots.items():
        if root.tag != ROOTS.get(name):
            add('root-differs')
        for element in root.iter():
            needed = REQUIRED_ATTRIBUTES.get(_local(element.tag), ())
            if any(_attribute(attribute) not in element.attrib for attribute in needed):
                add('attribute-missing')
    styles = roots.get('xl/styles.xml')
    if styles is not None:
        if [child.tag for child in styles] != [_main(name) for name in STYLE_CHILDREN]:
            add('child-order')
        formats = styles.find(_main('cellXfs'))
        if formats is None or formats.get('count') != '4' or len(formats) != 4:
            add('styles-count')
    workbook = roots.get('xl/workbook.xml')
    names = tuple(sheet.get('name') for sheet in workbook.iter(_main('sheet'))) if workbook is not None else ()
    if names != SHEET_NAMES:
        add('sheet-names')
    wide = _wide(roots, writer)
    for name, kind in SHEETS:
        if name in roots and roots[name].tag == ROOTS[name]:
            _worksheet_problems(roots[name], raw[name], kind, add, wide)


def problems(content, writer=None) -> tuple:
    """The gate (EXCEL-SPEC 3.2.5): the fixed names of what is wrong with ``content`` as this writer's file, () when
    nothing is - a closed world, so () means the package is exactly one this writer makes (the section's comment says
    what is compared). It matches parsed tags and laid-out bytes, never a byte search for a name (one for '<f' would
    match <font> and <fill>), and it never answers a value. ``writer`` (the lead's D1152): the world the file is held to
    - ANESTHESIA_WRITER's, columns A to R, or any other's, A to N; not given, the one its codes sheet's used range
    names (_wide)."""
    found = []

    def add(name):
        if name not in found:
            found.append(name)
    try:
        _inspect(content, add, writer)
    except Exception:  # noqa: BLE001 - whatever cannot be read is a problem, never a pass
        add('unreadable')
    return tuple(found)
