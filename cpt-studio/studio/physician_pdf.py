"""The physician PDF report: one saved encounter's coding summary as a searchable US Letter document.

This module only draws. It takes a PhysicianReport, whose every string was chosen from saved records by
studio.physician_report, and returns PDF bytes. It reads no database, opens no network connection, calls no
provider and decides nothing about codes: what appears is exactly what the report says.

Safety properties the tests pin:
- Every dynamic string is XML-escaped before it reaches ReportLab's paragraph markup, so source text can never
  become markup (an <img> or <a> tag in a quote is printed, not followed). No image is drawn and no remote
  resource is referenced; the fonts are the files in report_fonts/, embedded as subsets.
- A character the design font lacks is drawn in the bundled fallback font instead of a blank box, so an exact
  quotation stays exact.
- The output is deterministic: the same report renders to the same bytes (invariant mode; the PDF date is the
  report's own saved timestamp, never the clock).

Layout follows the owner-approved first-page design (handoff 2026-11-21, 01-APPROVED-MAIN-DESIGN.png) and the
evidence-page treatment for continuation pages; longer cases flow onto more pages instead of shrinking text.

Release 3.1 (R4-7): every page of every report carries the AMA's line (studio.ama.AMA_LINE), whole, on a line of its own
under the running footer, in the footer's face and colour at 7 pt - drawn with the running header and footer, outside
the body's frame, so the body lays out exactly as before, and drawn after them, so the running lines a reader takes
first stay the brand, CPT STUDIO, the status, the identity and the footer. The PDF's Subject names the code set as the
report's title does, "CPT® coding summary".
"""

from __future__ import annotations

import dataclasses
import io
import re
import time
import unicodedata
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import TimeStamp
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import (
    BaseDocTemplate,
    CondPageBreak,
    Flowable,
    Frame,
    KeepTogether,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

from . import ama

FONT_DIR = Path(__file__).resolve().parent / 'report_fonts'

DISPLAY = 'CPTReportDisplay'
BODY = 'CPTReportBody'
BODY_SEMI = 'CPTReportBodySemiBold'
MONO = 'CPTReportMono'
MONO_REGULAR = 'CPTReportMonoRegular'
FALLBACK = 'CPTReportFallback'

_FONT_FILES = {
    DISPLAY: 'CormorantGaramond-Medium.ttf',
    BODY: 'Manrope-Regular.ttf',
    BODY_SEMI: 'Manrope-SemiBold.ttf',
    MONO: 'IBMPlexMono-Medium.ttf',
    MONO_REGULAR: 'IBMPlexMono-Regular.ttf',
    FALLBACK: 'DejaVuSans.ttf',
}

# Design tokens (DESIGN-TOKENS.json of the handoff).
FOREST = colors.HexColor('#173F35')
INK = colors.HexColor('#1B2B27')
SECONDARY = colors.HexColor('#53645E')
IVORY = colors.HexColor('#F4F5F0')
RULE = colors.HexColor('#D8DFD9')
REVIEW_INK = colors.HexColor('#745216')
REVIEW_SURFACE = colors.HexColor('#FAF6E9')

PAGE_WIDTH, PAGE_HEIGHT = letter  # 612 x 792 pt, portrait
MARGIN_X = 36
CONTENT_WIDTH = PAGE_WIDTH - 2 * MARGIN_X
HEADER_RULE_Y = PAGE_HEIGHT - 120
FOOTER_RULE_Y = 43
FRAME_TOP = HEADER_RULE_Y - 18
FRAME_BOTTOM = FOOTER_RULE_Y + 14
FRAME_HEIGHT = FRAME_TOP - FRAME_BOTTOM
# Release 3.1 (R4-7): the AMA's line, under the footer's (FOOTER_RULE_Y - 15) and inside the page's bottom margin
AMA_LINE_Y = FOOTER_RULE_Y - 25
AMA_LINE_SIZE = 7

APPROVED = 'approved'
DRAFT = 'draft'


@dataclass(frozen=True)
class LabelledValue:
    """A labelled value; value None means nothing is saved there and the report prints its not-recorded text."""

    label: str
    value: str | None


@dataclass(frozen=True)
class EvidenceItem:
    quote: str
    locator: str | None = None


@dataclass(frozen=True)
class CodeRow:
    code: str
    caption: str                       # 'CPT suggestion' or 'Accepted code'
    label: str | None = None           # the line's leading words (its status, or who approved it)
    details: tuple[str, ...] = ()      # further saved facts of the line, one per printed line
    units: str | None = None
    status: str = ''                   # 'Review', 'Accepted', ...
    evidence_ref: str = ''             # 'Evidence 01'
    evidence: tuple[EvidenceItem, ...] = ()
    note: str | None = None            # a saved customer-safe explanation, if any
    units_shown: bool = True           # release 3: a diagnosis has no units, so its row draws no units column
    compact_code: bool = False         # release 3: a diagnosis's letter and code (up to ten characters) in a smaller face


@dataclass(frozen=True)
class AnswerEntry:
    """Release 3 (R3-17): one answer as a report lists it - its question, its fixed sentences (how it was found, used,
    chosen or answered, by whom and when; one per printed line), the document's own words it rests on, printed as
    quotations, and the coding review's reading of them, labelled as its own and never printed as a quotation."""

    question: str
    lines: tuple[str, ...] = ()
    evidence: tuple[EvidenceItem, ...] = ()
    reading: str | None = None


@dataclass(frozen=True)
class PhysicianReport:
    kind: str                                   # APPROVED or DRAFT
    status_line: str                            # 'DRAFT · REVIEW REQUIRED' / 'APPROVED · REVIEWED'
    identity_line: str                          # repeated in the header of every page
    report_ref: str                             # footer: report identifier and revision
    footer_note: str
    eyebrow: str
    title: str
    subtitle: str
    strip: tuple[LabelledValue, ...]
    metrics: tuple[tuple[str, str], ...]        # (value, label)
    codes_heading: str
    codes_side_note: str
    rows: tuple[CodeRow, ...]
    empty_rows_text: str
    review_title: str | None = None             # drafts with open items only
    review_items: tuple[str, ...] = ()
    record: tuple[LabelledValue, ...] = ()
    evidence_eyebrow: str = ''
    evidence_title: str = ''
    evidence_identity: str = ''
    no_evidence_text: str = ''
    scope: tuple[tuple[str, str, bool], ...] = ()   # (label, value, needs attention)
    closing_title: str = ''
    closing_text: str = ''
    document_title: str = ''                    # PDF metadata title
    not_recorded: str = 'Not recorded'
    units_missing: str = 'Not given'            # a line whose units the record does not hold
    notes_title: str = ''
    notes: tuple[str, ...] = ()                 # documentation notes (drafts)
    as_of: datetime | None = None               # the saved timestamp the PDF metadata carries (UTC)
    header_title: str = ''                      # the header's identity: the title (shortened to fit) ...
    header_suffix: str = ''                     # ... then this, always whole (encounter reference, coding review)
    # Release 3 (R3-17): drawn only when set, so a report without them draws what release 2 drew - with release 3.1's
    # AMA line and ® marks (R4-7), which every report carries.
    diagnoses_heading: str = ''                 # the Diagnoses section's heading; '' for none
    diagnoses_side_note: str = ''
    diagnoses_note: str = ''                    # the sentence under it: the order and pointers are a suggestion
    diagnosis_rows: tuple[CodeRow, ...] = ()    # numbered after the code rows; their evidence follows the codes'
    empty_diagnoses_text: str = ''
    answers_title: str = ''                     # the answers section's heading; '' for none
    answers_side_note: str = ''
    answers: tuple[AnswerEntry, ...] = ()
    answers_closing: str = ''                   # the sentence after the answers (the addendum)
    # Release 4.5 (the page warnings): the round's page check, drawn only when set - whatever release 3 prints - so a
    # report of a round with no check, or none found, draws what it drew before.
    page_checks_title: str = ''                 # the Page checks section's heading; '' for none
    page_checks_side_note: str = ''
    page_checks: tuple[str, ...] = ()           # its sentences, the server's words as the page shows them
    # Ruling DA-18: that an addendum was signed to the dictated note, and whether the codes were made with it, drawn above
    # them only when set.
    addenda_note: str = ''
    zone: str = ''                              # the zone its times are in, by name (DA-27): the Excel file's, never drawn


_registered = False


def register_fonts() -> None:
    global _registered, _DRAWN_INVISIBLE, _DRAWN_BLANK
    if _registered:
        return
    for name, filename in _FONT_FILES.items():
        pdfmetrics.registerFont(TTFont(name, str(FONT_DIR / filename)))
    pdfmetrics.registerFontFamily(BODY, normal=BODY, bold=BODY_SEMI, italic=BODY, boldItalic=BODY_SEMI)
    _DRAWN_INVISIBLE, _DRAWN_BLANK = _measure_invisible()
    _registered = True


def _outline_free(face, point: int) -> bool:
    glyph = face.charToGlyph.get(point)
    return bool(glyph) and face.glyphPos[glyph] == face.glyphPos[glyph + 1]


def _measure_invisible() -> tuple:
    """(invisible, blank): every character some report font draws with no outline and no advance, and every one it draws
    with no outline at all - wherever it is printed: in a report font that has a glyph for it, or in the fallback font
    for one that does not."""
    fallback = pdfmetrics.getFont(FALLBACK).face
    invisible, blank = set(), set()
    for name in (DISPLAY, BODY, BODY_SEMI, MONO, MONO_REGULAR):
        face = pdfmetrics.getFont(name).face
        for point in set(face.charToGlyph) | set(fallback.charToGlyph):
            drawer = face if _has(face.charToGlyph, point) else fallback
            if _outline_free(drawer, point):
                blank.add(point)
                if drawer.charWidths.get(point, drawer.defaultWidth) == 0:
                    invisible.add(point)
    return frozenset(invisible), frozenset(blank)


def blank(value) -> bool:
    """``value`` prints no ink: nothing, or only characters the report's fonts draw with no outline (a space; the blank
    Braille cell) once printed - judged on what is printed (displayable), so a space mark a font draws with ink (U+1680)
    is ink, and a space no font draws prints as a space."""
    return all(ch == ' ' or ord(ch) in _DRAWN_BLANK for ch in displayable(clean_text(value)))


# What never prints. Every control character is a separator in the stored text (a vertical tab, a form feed, the
# information separators and NEL break lines as str.splitlines reads them), so it becomes a space: deleting one would
# join the words or numbers on either side ("2\v3" must not print "23"). Invisible format characters - Unicode's
# default-ignorable code points: zero-width spaces and joiners, bidirectional marks, embeddings and isolates, variation
# selectors, the soft hyphen, tags - draw nothing and are deleted.
_CONTROLS = re.compile('[\x00-\x1f\x7f-\x9f\u2028\u2029]')
_INVISIBLE = re.compile('[\u00ad\u034f\u061c\u115f\u1160\u17b4\u17b5\u180b-\u180f\u200b-\u200f\u202a-\u202e'
                        '\u2060-\u206f\u3164\ufe00-\ufe0f\ufeff\uffa0\U0001bca0-\U0001bca3\U0001d173-\U0001d17a'
                        '\U000e0000-\U000e0fff]')
REPLACEMENT = '�'
RTL_CLASSES = ('R', 'AL')


# What the report's own fonts draw as nothing (no outline and no advance), measured from them when they load
# (register_fonts): U+FFFC, the object replacement character, and the interlinear annotation marks among them. And what
# they draw with no outline at all, whatever its advance (a space; U+2800, the blank Braille cell): text made only of
# those, or of white space, prints no ink (blank).
_DRAWN_INVISIBLE: frozenset = frozenset()
_DRAWN_BLANK: frozenset = frozenset()


def clean_text(value) -> str:
    """Printable form of a saved string: every control character (line breaks and tabs included) becomes a space;
    invisible format characters go, and so does every character the report's fonts draw as nothing (_DRAWN_INVISIBLE),
    so the display filter reads a name as the reader sees it; nothing else changes."""
    register_fonts()
    text = _INVISIBLE.sub('', _CONTROLS.sub(' ', ('' if value is None else str(value)).replace('\r\n', '\n')))
    if text.isascii():
        return text
    return ''.join(ch for ch in text if ord(ch) not in _DRAWN_INVISIBLE)


def _covered(font_name: str) -> dict:
    return getattr(pdfmetrics.getFont(font_name), 'face').charToGlyph


def _has(face: dict, point: int) -> bool:
    """``face`` (a font's character map) has a glyph of its own for ``point``: glyph 0 is .notdef, the blank box a font
    shows for a character it lacks (every report font maps U+FFFF to it)."""
    return bool(face.get(point))


def _drawable(ch: str, primary: dict) -> bool:
    """The report can draw ``ch`` as itself: one of its fonts has a glyph for it and it lies in the Basic Multilingual
    Plane (ReportLab's text layer cannot carry a character above U+FFFF, so search and copy would lose it)."""
    point = ord(ch)
    return point <= 0xFFFF and (_has(primary, point) or _has(_covered(FALLBACK), point))


def displayable(text: str, font: str = BODY) -> str:
    """``text`` with every character the report cannot draw replaced by U+FFFD - never a blank box that would also vanish
    from the text layer, and never another character: a compatibility form can change what the text says (circled 11
    and 12 would read 1112), can grow a field past its room (one ligature is eighteen letters) and can spell a name the
    display filter has already read. The one exception says the same: a space no font draws (U+3000, the ideographic
    space) prints as a space, so the words on either side stay apart. render_report says so on the report."""
    primary = _covered(font)
    return ''.join(ch if ch == ' ' or _drawable(ch, primary) else ' ' if unicodedata.category(ch) == 'Zs'
                   else REPLACEMENT for ch in text)


def markup(value, font: str = BODY) -> str:
    """Escape a saved string for paragraph markup; runs the font cannot draw use the fallback font."""
    register_fonts()
    text = displayable(clean_text(value), font)
    if not text:
        return ''
    primary = _covered(font)
    out: list[str] = []
    run: list[str] = []
    run_fallback = False

    def flush():
        if not run:
            return
        piece = escape(''.join(run))
        out.append(f'<font face="{FALLBACK}">{piece}</font>' if run_fallback else piece)
        run.clear()

    for ch in text:
        needs_fallback = ch != ' ' and not _has(primary, ord(ch))
        if needs_fallback != run_fallback:
            flush()
            run_fallback = needs_fallback
        run.append(ch)
    flush()
    return ''.join(out)


def _style(name, font, size, leading=None, color=INK, **kw) -> ParagraphStyle:
    return ParagraphStyle(name, fontName=font, fontSize=size, leading=leading or round(size * 1.35, 1),
                          textColor=color, **kw)


def _styles() -> dict:
    return {
        'eyebrow': _style('eyebrow', BODY_SEMI, 8, 11, SECONDARY, spaceAfter=10),
        'title': _style('title', DISPLAY, 35, 41, FOREST, spaceAfter=6),
        'subtitle': _style('subtitle', BODY, 11, 16, SECONDARY, spaceAfter=18),
        'strip_label': _style('strip_label', BODY_SEMI, 7.5, 10, SECONDARY),
        'strip_value': _style('strip_value', BODY_SEMI, 11, 14.5, INK),
        'metric_value': _style('metric_value', DISPLAY, 26, 30, FOREST),
        'metric_label': _style('metric_label', BODY, 10, 13, SECONDARY),
        'section': _style('section', BODY_SEMI, 8, 11, SECONDARY),
        'section_side': _style('section_side', BODY, 8.5, 11, SECONDARY, alignment=TA_RIGHT),
        'index': _style('index', MONO_REGULAR, 9, 12, SECONDARY),
        'code': _style('code', MONO, 22, 26, FOREST),
        'code_small': _style('code_small', MONO, 14, 18, FOREST),  # release 3: a diagnosis's "A K63.5" fits its column
        'caption': _style('caption', BODY, 8, 11, SECONDARY),
        'row_label': _style('row_label', BODY_SEMI, 12, 16, INK),
        'row_detail': _style('row_detail', BODY, 10.5, 14.5, SECONDARY),
        'units_label': _style('units_label', BODY_SEMI, 7, 10, SECONDARY),
        'units_value': _style('units_value', MONO, 14, 18, INK),
        'units_missing': _style('units_missing', BODY, 8.5, 11.5, SECONDARY, spaceBefore=3),
        'notes_title': _style('notes_title', BODY_SEMI, 8, 11, SECONDARY, spaceBefore=16, spaceAfter=4,
                              keepWithNext=1),
        'note_item': _style('note_item', BODY, 10.5, 15, INK, leftIndent=12, bulletIndent=0, spaceAfter=4,
                            bulletFontName=BODY, allowWidows=0, allowOrphans=0),  # no line alone at a page end
        'status_review': _style('status_review', BODY_SEMI, 10, 13, REVIEW_INK),
        'status_ok': _style('status_ok', BODY_SEMI, 10, 13, FOREST),
        'evidence_ref': _style('evidence_ref', BODY, 8.5, 11.5, SECONDARY),
        'empty': _style('empty', BODY, 11, 16, SECONDARY, spaceBefore=6, spaceAfter=10),
        'review_title': _style('review_title', BODY_SEMI, 12, 16, REVIEW_INK, spaceAfter=4),
        'review_body': _style('review_body', BODY, 11, 16, INK),
        'record_label': _style('record_label', BODY_SEMI, 8, 11, SECONDARY),
        'record_value': _style('record_value', BODY_SEMI, 11, 15, INK),
        'evidence_title': _style('evidence_title', DISPLAY, 30, 34, FOREST, spaceAfter=6),
        'identity': _style('identity', BODY, 9.5, 13.5, SECONDARY, spaceAfter=14),
        'code_heading': _style('code_heading', BODY_SEMI, 15, 19, FOREST),
        'quote': _style('quote', BODY, 12, 18, INK),
        'locator': _style('locator', MONO_REGULAR, 8, 11, SECONDARY, spaceBefore=9),
        'quote_long': _style('quote_long', BODY, 12, 18, INK, backColor=IVORY, borderColor=RULE, borderWidth=0.75,
                             borderPadding=(10, 14, 10, 14), spaceBefore=12, spaceAfter=12, leftIndent=14,
                             rightIndent=14, allowWidows=0, allowOrphans=0),
        'note': _style('note', BODY, 10, 14, SECONDARY, spaceBefore=6, spaceAfter=8),
        'scope_label': _style('scope_label', BODY_SEMI, 10, 13.5, INK),
        'scope_value': _style('scope_value', BODY, 10, 13.5, SECONDARY, alignment=TA_RIGHT),
        'scope_attention': _style('scope_attention', BODY, 10, 13.5, REVIEW_INK, alignment=TA_RIGHT),
        'closing_title': _style('closing_title', DISPLAY, 20, 25, FOREST, spaceBefore=18, spaceAfter=6),
        'closing_text': _style('closing_text', BODY, 10, 14.5, SECONDARY),
    }


class HorizontalRule(Flowable):
    def __init__(self, width=CONTENT_WIDTH, color=RULE, thickness=0.75, space_before=0, space_after=0):
        super().__init__()
        self.width = width
        self.color = color
        self.thickness = thickness
        self.space_before = space_before
        self.space_after = space_after

    def wrap(self, aW, aH):
        return self.width, self.space_before + self.thickness + self.space_after

    def draw(self):
        self.canv.setStrokeColor(self.color)
        self.canv.setLineWidth(self.thickness)
        y = self.space_after + self.thickness / 2
        self.canv.line(0, y, self.width, y)


def _p(text_markup: str, style: ParagraphStyle) -> Paragraph:
    return Paragraph(text_markup, style)


def _present(value) -> bool:
    return value is not None and not blank(value)


def _value_or_absent(value: str | None, report: PhysicianReport) -> str:
    return markup(value) if _present(value) else markup(report.not_recorded)


def _plain_table(rows, widths, extra=()) -> Table:
    table = Table(rows, colWidths=list(widths))
    table.setStyle(TableStyle([('FONTNAME', (0, 0), (-1, -1), BODY),  # never ReportLab's default Helvetica
        
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
        ('TOPPADDING', (0, 0), (-1, -1), 0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
        *extra,
    ]))
    return table


class _Pages:
    """Draws the running header and footer; the total page count comes from a first counting pass."""

    def __init__(self, report: PhysicianReport, total: int | None):
        self.report = report
        self.total = total

    def __call__(self, canv, doc):
        register_fonts()
        report = self.report
        right = PAGE_WIDTH - MARGIN_X
        canv.saveState()
        canv.setFillColor(FOREST)
        canv.rect(MARGIN_X, PAGE_HEIGHT - 3.5, CONTENT_WIDTH, 3.5, stroke=0, fill=1)
        _draw_text(canv, MARGIN_X, PAGE_HEIGHT - 66, 'QuillMD', DISPLAY, 19, FOREST)
        _draw_text(canv, MARGIN_X, PAGE_HEIGHT - 79, 'CPT STUDIO', BODY_SEMI, 6.8, SECONDARY, char_space=1.5)
        # Status and identity, repeated on every page.
        _draw_text(canv, right, PAGE_HEIGHT - 59, report.status_line, BODY_SEMI, 8,
                   REVIEW_INK if report.kind == DRAFT else FOREST, align='right')
        if report.header_title:
            suffix = f' · {report.header_suffix}' if report.header_suffix else ''
            budget = CONTENT_WIDTH * 0.62 - _text_width(suffix, BODY, 7.5)
            fitted = _fit(report.header_title, BODY, 7.5, budget)
            line = report.header_suffix if blank(fitted) else fitted + suffix  # no title left: no dangling separator
            _draw_text(canv, right, PAGE_HEIGHT - 72, line, BODY, 7.5, SECONDARY, align='right')
        else:
            _draw_text(canv, right, PAGE_HEIGHT - 72, report.identity_line, BODY, 7.5, SECONDARY, align='right',
                       max_width=CONTENT_WIDTH * 0.62)
        canv.setStrokeColor(RULE)
        canv.setLineWidth(0.75)
        canv.line(MARGIN_X, HEADER_RULE_Y, right, HEADER_RULE_Y)
        canv.line(MARGIN_X, FOOTER_RULE_Y, right, FOOTER_RULE_Y)
        _draw_text(canv, MARGIN_X, FOOTER_RULE_Y - 15, report.footer_note, BODY, 7.5, SECONDARY)
        page = canv.getPageNumber()
        number = f'{page:02d}' if self.total is None else f'{page:02d} of {self.total:02d}'
        _draw_text(canv, right, FOOTER_RULE_Y - 15, f'{clean_text(report.report_ref)}   /   {number}', MONO_REGULAR, 7.5,
                   SECONDARY, align='right')
        # release 3.1 (R4-7): the AMA's line, after the footer (module docstring)
        _draw_text(canv, MARGIN_X, AMA_LINE_Y, ama.AMA_LINE, BODY, AMA_LINE_SIZE, SECONDARY)
        canv.restoreState()


def _runs(text: str, font: str) -> list:
    """(font, text) runs of a canvas string: what ``font`` cannot draw goes to the fallback font, as markup() does."""
    primary = _covered(font)
    runs: list = []
    for ch in text:
        face = font if ch == ' ' or _has(primary, ord(ch)) else FALLBACK
        if runs and runs[-1][0] == face:
            runs[-1][1].append(ch)
        else:
            runs.append((face, [ch]))
    return [(face, ''.join(chars)) for face, chars in runs]


def _runs_width(runs, size) -> float:
    return sum(pdfmetrics.stringWidth(text, face, size) for face, text in runs)


def _text_width(text, font, size) -> float:
    return _runs_width(_runs(displayable(clean_text(text), font), font), size)


def _fit(text, font, size, max_width) -> str:
    """``text`` as printed, shortened with an ellipsis only when it is wider than ``max_width``."""
    text = displayable(clean_text(text), font)
    if _runs_width(_runs(text, font), size) <= max_width:
        return text
    while text and _runs_width(_runs(text + '…', font), size) > max_width:
        text = text[:-1]
    return text.rstrip() + '…'


def _draw_text(canv, x, y, text, font, size, color, align='left', max_width=None, char_space=0):
    """One canvas line with the fallback font for what ``font`` lacks; shortened with an ellipsis only when it cannot fit
    ``max_width`` (the header's identity line, which carries the document title the member typed)."""
    register_fonts()
    text = displayable(clean_text(text), font)
    runs = _runs(text, font)
    if max_width is not None and _runs_width(runs, size) > max_width:
        while text and _runs_width(_runs(text + '…', font), size) > max_width:
            text = text[:-1]
        runs = _runs(text.rstrip() + '…', font)
    width = _runs_width(runs, size) + char_space * max(len(text) - 1, 0)
    start = x - width if align == 'right' else x
    canv.setFillColor(color)
    for face, piece in runs:
        canv.setFont(face, size)
        canv.drawString(start, y, piece, charSpace=char_space)
        start += pdfmetrics.stringWidth(piece, face, size) + char_space * len(piece)


_STRIP_COLUMNS = (120, 96, 112, 118, 94)  # document, date of service, insurance, specialty, encounter: 540 pt


def _strip(report: PhysicianReport, s: dict) -> Flowable:
    if not report.strip:
        return Spacer(1, 1)
    labels = [_p(markup(item.label.upper(), BODY_SEMI), s['strip_label']) for item in report.strip]
    values = [_p(_value_or_absent(item.value, report), s['strip_value']) for item in report.strip]
    columns = len(report.strip)
    # Five fields get widths measured for their usual values ("Gastroenterology" is 93.5 pt at 11 pt), so a word is
    # not broken mid-word; any other count shares the width equally.
    widths = list(_STRIP_COLUMNS) if columns == len(_STRIP_COLUMNS) else [CONTENT_WIDTH / columns] * columns
    table = Table([labels, values], colWidths=widths)
    table.setStyle(TableStyle([('FONTNAME', (0, 0), (-1, -1), BODY),  # never ReportLab's default Helvetica
        
        ('BACKGROUND', (0, 0), (-1, -1), IVORY),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
        ('RIGHTPADDING', (0, 0), (-1, -1), 4),
        ('TOPPADDING', (0, 0), (-1, 0), 13),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 3),
        ('TOPPADDING', (0, 1), (-1, 1), 3),
        ('BOTTOMPADDING', (0, 1), (-1, 1), 13),
    ]))
    return table


def _metrics(report: PhysicianReport, s: dict) -> Flowable:
    if not report.metrics:
        return Spacer(1, 1)
    values = [_p(markup(value, DISPLAY), s['metric_value']) for value, _ in report.metrics]
    labels = [_p(markup(label), s['metric_label']) for _, label in report.metrics]
    columns = len(report.metrics)
    return _plain_table([values, labels], [CONTENT_WIDTH / columns] * columns,
                        [('VALIGN', (0, 0), (-1, -1), 'BOTTOM'), ('RIGHTPADDING', (0, 0), (-1, -1), 8),
                         ('BOTTOMPADDING', (0, 0), (-1, 0), 2)])


def _section_heading(left: str, right: str, s: dict) -> Table:
    return _plain_table([[_p(markup(left.upper(), BODY_SEMI), s['section']), _p(markup(right), s['section_side'])]],
                        [CONTENT_WIDTH * 0.6, CONTENT_WIDTH * 0.4],
                        [('VALIGN', (0, 0), (-1, -1), 'BOTTOM'), ('BOTTOMPADDING', (0, 0), (-1, -1), 2)])


_ROW_COLUMNS = (36, 104, 244, 54, 102)  # index, code, label, units, status: 540 pt


def _code_row(index: int, row: CodeRow, report: PhysicianReport, s: dict) -> list:
    """One code line as a single unsplittable row (never cut across pages). Units too long for their column (more than
    five characters) are printed in the line's details instead of being broken; a line taller than a page - stored values
    no layout can hold in one row - is printed as flowing paragraphs, the same facts in the same order."""
    units = clean_text(row.units).strip() if _present(row.units) else None
    long_units = units is not None and len(units) > 5
    details = [detail for detail in row.details if _present(detail)] + ([f'Units: {units}'] if long_units else [])
    code_cell = [_p(markup(row.code, MONO), s['code_small'] if row.compact_code else s['code']),
                 _p(markup(row.caption), s['caption'])]
    label_cell = [_p(_value_or_absent(row.label, report), s['row_label'])]
    label_cell += [_p(markup(detail), s['row_detail']) for detail in details]
    if not row.units_shown:
        units_cell = ''  # release 3: a diagnosis row, which has no units
    elif units is None:
        units_cell = [_p('UNITS', s['units_label']), _p(markup(report.units_missing), s['units_missing'])]
    elif long_units:
        units_cell = [_p('UNITS', s['units_label']), _p(markup('In the line'), s['units_missing'])]
    else:
        units_cell = [_p('UNITS', s['units_label']), _p(markup(units, MONO), s['units_value'])]
    status_style = s['status_ok'] if report.kind == APPROVED else s['status_review']
    status_cell = [_p(markup(row.status, BODY_SEMI), status_style)]
    if row.evidence_ref:
        status_cell.append(_p(markup(row.evidence_ref), s['evidence_ref']))
    table = Table([[_p(markup(f'{index:02d}', MONO_REGULAR), s['index']), code_cell, label_cell, units_cell,
                    status_cell]], colWidths=list(_ROW_COLUMNS))
    table.setStyle(TableStyle([('FONTNAME', (0, 0), (-1, -1), BODY),  # never ReportLab's default Helvetica
        
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 10),
        ('TOPPADDING', (0, 0), (-1, -1), 16),
        ('TOPPADDING', (0, 0), (0, 0), 24),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 16),
        ('LINEBELOW', (0, 0), (-1, -1), 0.75, RULE),
    ]))
    _, height = table.wrap(CONTENT_WIDTH, FRAME_HEIGHT)
    if height <= FRAME_HEIGHT * 0.9:
        return [table]
    head = (f'<font face="{MONO_REGULAR}" size="9" color="#53645E">{index:02d}</font>&nbsp;&nbsp;&nbsp;'
            f'<font face="{MONO}" size="16" color="#173F35">{markup(row.code, MONO)}</font>&nbsp;&nbsp;&nbsp;'
            f'{markup(row.caption)}')
    if not row.units_shown:
        units_part = ''
    elif units is not None and not long_units:
        units_part = f'Units: {units}'
    else:
        units_part = '' if long_units else f'Units: {report.units_missing}'
    tail = ' · '.join(part for part in (units_part, row.status, row.evidence_ref) if part)
    flow = [Spacer(1, 14), _p(head, s['row_label']), _p(_value_or_absent(row.label, report), s['row_label'])]
    flow += [_p(markup(detail), s['row_detail']) for detail in details]
    flow += [_p(markup(tail), s['row_detail']), HorizontalRule(space_before=12, space_after=0)]
    return flow


def _review_flow(report: PhysicianReport, s: dict) -> list:
    """Open items as one box when short; as flowing shaded paragraphs (which may continue overleaf) when long."""
    if not report.review_title:
        return []
    content = [_p(markup(report.review_title, BODY_SEMI), s['review_title'])]
    content += [_p(markup(item), s['review_body']) for item in report.review_items]
    box = Table([[content]], colWidths=[CONTENT_WIDTH])
    box.setStyle(TableStyle([('FONTNAME', (0, 0), (-1, -1), BODY),  # never ReportLab's default Helvetica
        
        ('BACKGROUND', (0, 0), (-1, -1), REVIEW_SURFACE),
        ('LEFTPADDING', (0, 0), (-1, -1), 16),
        ('RIGHTPADDING', (0, 0), (-1, -1), 16),
        ('TOPPADDING', (0, 0), (-1, -1), 14),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 16),
    ]))
    _, height = box.wrap(CONTENT_WIDTH, PAGE_HEIGHT)
    if height <= FRAME_HEIGHT * 0.5:
        return [Spacer(1, 32), box]
    title = ParagraphStyle('review_long_title', parent=s['review_title'], backColor=REVIEW_SURFACE,
                           borderPadding=(10, 16, 4, 16), leftIndent=16, rightIndent=16, keepWithNext=1)
    body = ParagraphStyle('review_long_body', parent=s['review_body'], backColor=REVIEW_SURFACE,
                          borderPadding=(4, 16, 4, 16), leftIndent=16, rightIndent=16, spaceAfter=6)
    return ([Spacer(1, 32), _p(markup(report.review_title, BODY_SEMI), title)]
            + [_p(markup(item), body) for item in report.review_items])


def _record(report: PhysicianReport, s: dict) -> list:
    if not report.record:
        return []
    labels = [_p(markup(item.label.upper(), BODY_SEMI), s['record_label']) for item in report.record]
    values = [_p(_value_or_absent(item.value, report), s['record_value']) for item in report.record]
    columns = len(report.record)
    table = _plain_table([labels, values], [CONTENT_WIDTH / columns] * columns,
                         [('RIGHTPADDING', (0, 0), (-1, -1), 12), ('BOTTOMPADDING', (0, 0), (-1, 0), 4)])
    _, height = table.wrap(CONTENT_WIDTH, FRAME_HEIGHT)
    if height <= FRAME_HEIGHT * 0.5:
        return [KeepTogether([Spacer(1, 22), table])]
    flow: list = [Spacer(1, 22)]  # e.g. very many reviewers with long names: the same pairs, flowing
    for label, value in zip(labels, values):
        flow += [label, value, Spacer(1, 6)]
    return flow


def _quote_block(item: EvidenceItem, s: dict) -> list:
    """An exact quotation and its locator in one ivory box that is never cut, so the locator (and the not-checked
    caveat where it applies) always sits with its quotation. A quotation too long for one box flows across pages with
    its locator FIRST, and no line of it is left alone at either end of a page."""
    quote = '“' + markup(item.quote) + '”'
    has_locator = _present(item.locator)
    cell = [_p(quote, s['quote'])]
    if has_locator:
        cell.append(_p(markup(item.locator, MONO_REGULAR), s['locator']))
    box = Table([[cell]], colWidths=[CONTENT_WIDTH])
    box.setStyle(TableStyle([('FONTNAME', (0, 0), (-1, -1), BODY),  # never ReportLab's default Helvetica
        
        ('BACKGROUND', (0, 0), (-1, -1), IVORY),
        ('BOX', (0, 0), (-1, -1), 0.75, RULE),
        ('LEFTPADDING', (0, 0), (-1, -1), 19),
        ('RIGHTPADDING', (0, 0), (-1, -1), 19),
        ('TOPPADDING', (0, 0), (-1, -1), 17),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 17),
    ]))
    _, height = box.wrap(CONTENT_WIDTH, PAGE_HEIGHT)
    if height <= FRAME_HEIGHT * 0.45:
        return [Spacer(1, 10), box]
    text = quote
    if has_locator:
        text = (f'<font face="{MONO_REGULAR}" size="8" color="#53645E">{markup(item.locator, MONO_REGULAR)}</font>'
                f'<br/>{quote}')
    return [_p(text, s['quote_long'])]


def _code_heading(index: int, row: CodeRow, s: dict) -> Table:
    text = markup(row.code, BODY_SEMI)
    if _present(row.label):
        text += '&nbsp;&nbsp;/&nbsp;&nbsp;' + markup(row.label, BODY_SEMI)
    heading = _plain_table([[_p(markup(f'{index:02d}', MONO_REGULAR), s['index']), _p(text, s['code_heading'])]],
                           [36, CONTENT_WIDTH - 36], [('VALIGN', (0, 0), (0, 0), 'MIDDLE'),
                                                      ('TOPPADDING', (0, 0), (-1, -1), 8)])
    return heading


def _evidence_flow(report: PhysicianReport, s: dict) -> list:
    # The evidence continues on a new page (the design's appendix page) unless more than half a page is left, so a
    # short case does not leave a page nearly empty.
    flow: list = [CondPageBreak(FRAME_HEIGHT * 0.5), Spacer(1, 22)]
    header = [_p(markup(report.evidence_eyebrow.upper(), BODY_SEMI), s['eyebrow']),
              _p(markup(report.evidence_title, DISPLAY), s['evidence_title']),
              _p(markup(report.evidence_identity), s['identity'])]
    header_height = sum(item.wrap(CONTENT_WIDTH, FRAME_HEIGHT)[1] + 20 for item in header)
    long_start = s['quote_long'].spaceBefore + 20 + 3 * s['quote_long'].leading  # spacing, its border, three lines
    # release 3: the diagnoses' evidence follows the codes', numbered on from them as their rows are
    for index, row in enumerate(report.rows + report.diagnosis_rows, start=1):
        # A heading is never left alone at the foot of a page. An unsplittable evidence box travels with it whole;
        # a long quotation (a paragraph, which can split) starts under it, and the page break before the heading
        # guarantees room for the heading and the first lines of that quotation.
        heading = _code_heading(index, row, s)
        _, heading_height = heading.wrap(CONTENT_WIDTH, FRAME_HEIGHT)
        blocks = [_quote_block(item, s) for item in row.evidence] or [[_p(markup(report.no_evidence_text), s['empty'])]]
        first = blocks[0]
        lead = header if index == 1 else []  # the section's title never stands alone above an empty page end
        if any(isinstance(f, Paragraph) for f in first):
            flow += [CondPageBreak(heading_height + 90 + (header_height if lead else 0)), *lead, heading, *first]
        else:
            flow += [CondPageBreak(130), KeepTogether([*lead, heading, *first])]
        for block in blocks[1:]:
            if any(isinstance(f, Paragraph) for f in block):
                # a long quotation starts only where its locator and two of its lines fit, so the locator never ends a
                # page with a single line under it
                flow.append(CondPageBreak(long_start))
            flow += block
        if _present(row.note):
            flow.append(_p(markup(row.note), s['note']))
        else:
            flow.append(Spacer(1, 12))
    return flow


def _notes_flow(report: PhysicianReport, s: dict) -> list:
    if not report.notes:
        return []
    items = [Paragraph(markup(note), s['note_item'], bulletText='–') for note in report.notes]
    title = _p(markup((report.notes_title or 'Notes').upper(), BODY_SEMI), s['notes_title'])
    rule = HorizontalRule(space_before=0, space_after=6)
    # The heading never ends a page alone: it starts only where it, its rule and the start of the first note fit, and the
    # note then flows on (a long first note does not move the whole section to a new page). A note splits only with two
    # lines on each side (no widow, no orphan), so a first note of three lines or fewer must fit whole, and a longer one
    # needs two of its lines (refutation round 4).
    first_height = items[0].wrap(CONTENT_WIDTH, FRAME_HEIGHT)[1]
    start = first_height if first_height <= 3.5 * s['note_item'].leading else 2 * s['note_item'].leading
    room = (s['notes_title'].spaceBefore + title.wrap(CONTENT_WIDTH, FRAME_HEIGHT)[1] + s['notes_title'].spaceAfter
            + rule.wrap(CONTENT_WIDTH, FRAME_HEIGHT)[1] + s['note_item'].spaceBefore + start)
    return [CondPageBreak(room), title, rule, *items]


def _scope_and_closing(report: PhysicianReport, s: dict) -> list:
    flow: list = []
    if report.scope:
        rows = [[_p(markup(label, BODY_SEMI), s['scope_label']),
                 _p(markup(value), s['scope_attention'] if attention else s['scope_value'])]
                for label, value, attention in report.scope]
        table = _plain_table(rows, [CONTENT_WIDTH * 0.45, CONTENT_WIDTH * 0.55],
                             [('TOPPADDING', (0, 0), (-1, -1), 7), ('BOTTOMPADDING', (0, 0), (-1, -1), 7)])
        flow += [Spacer(1, 14), _p('REVIEW SCOPE', s['section']), HorizontalRule(space_before=5, space_after=6),
                 table]
    if report.closing_title:
        flow += [_p(markup(report.closing_title, DISPLAY), s['closing_title']),
                 _p(markup(report.closing_text), s['closing_text'])]
    return [KeepTogether(flow)] if flow else []


def _diagnoses_flow(report: PhysicianReport, s: dict) -> list:
    """Release 3 (R3-17): the Diagnoses section after the codes - its heading, the sentence that the order and the
    pointers are the coding review's suggestion, and one row per diagnosis, numbered on from the code rows (their
    evidence follows the codes' under the same numbers). Nothing when the report has no such section."""
    if not report.diagnoses_heading:
        return []
    head = [Spacer(1, 26), _section_heading(report.diagnoses_heading, report.diagnoses_side_note, s)]
    if _present(report.diagnoses_note):
        head.append(_p(markup(report.diagnoses_note), s['note']))
    if not report.diagnosis_rows:
        return head + [HorizontalRule(space_before=6, space_after=6), _p(markup(report.empty_diagnoses_text), s['empty'])]
    start = len(report.rows) + 1
    rows = [_code_row(i, row, report, s) for i, row in enumerate(report.diagnosis_rows, start=start)]
    flow = [KeepTogether(head + rows[0])] if len(rows[0]) == 1 else head + rows[0]
    for row in rows[1:]:
        flow += row
    return flow


def _answer_block(entry: AnswerEntry, s: dict) -> list:
    """One answer: its question, its sentences, the document's words it rests on (each an exact quotation in its box,
    with its locator) and, apart and never as a quotation, the coding review's reading."""
    flow: list = [CondPageBreak(110), Spacer(1, 14), _p(markup(entry.question, BODY_SEMI), s['row_label'])]
    flow += [_p(markup(line), s['row_detail']) for line in entry.lines if _present(line)]
    for item in entry.evidence:
        flow += _quote_block(item, s)
    if _present(entry.reading):
        flow.append(_p(markup(entry.reading), s['note']))
    return flow


def _shaded(text: str, s: dict) -> Table:
    """One sentence in the shaded box of what a reader must not miss."""
    box = Table([[_p(markup(text), s['review_body'])]], colWidths=[CONTENT_WIDTH])
    box.setStyle(TableStyle([('FONTNAME', (0, 0), (-1, -1), BODY),  # never ReportLab's default Helvetica
                             ('BACKGROUND', (0, 0), (-1, -1), REVIEW_SURFACE),
                             ('LEFTPADDING', (0, 0), (-1, -1), 16), ('RIGHTPADDING', (0, 0), (-1, -1), 16),
                             ('TOPPADDING', (0, 0), (-1, -1), 12), ('BOTTOMPADDING', (0, 0), (-1, -1), 14)]))
    return box


def _answers_flow(report: PhysicianReport, s: dict) -> list:
    """Release 3 (R3-17): the answers section - the answers found in the document (a draft) or the answers the coding
    review used (an approved report) - and the sentence after them, in a shaded box. Nothing when the report has none."""
    if not report.answers_title:
        return []
    flow: list = [Spacer(1, 26), _section_heading(report.answers_title, report.answers_side_note, s),
                  HorizontalRule(space_before=6, space_after=2)]
    for entry in report.answers:
        flow += _answer_block(entry, s)
    if _present(report.answers_closing):
        flow += [Spacer(1, 18), _shaded(report.answers_closing, s)]
    return flow


def _page_checks_flow(report: PhysicianReport, s: dict) -> list:
    """Release 4.5: the Page checks section - its heading, then each sentence of the round's page check as a bullet
    (why it was not made or which pages were not read, then each warning). Nothing when the report has none."""
    if not report.page_checks_title:
        return []
    items = [Paragraph(markup(text), s['note_item'], bulletText='–') for text in report.page_checks if _present(text)]
    return [Spacer(1, 26), _section_heading(report.page_checks_title, report.page_checks_side_note, s),
            HorizontalRule(space_before=6, space_after=2), *items]


def _story(report: PhysicianReport) -> list:
    s = _styles()
    story: list = [
        _p(markup(report.eyebrow.upper(), BODY_SEMI), s['eyebrow']),
        _p(markup(report.title, DISPLAY), s['title']),
        _p(markup(report.subtitle), s['subtitle']),
        _strip(report, s),
        Spacer(1, 22),
        _metrics(report, s),
        Spacer(1, 22),
    ]
    if report.addenda_note:  # ruling DA-18: read before the codes, which were made with or without the addendum
        story += [_shaded(report.addenda_note, s), Spacer(1, 22)]
    heading = _section_heading(report.codes_heading, report.codes_side_note, s)
    if report.rows:
        rows = [_code_row(i, row, report, s) for i, row in enumerate(report.rows, start=1)]
        story.append(KeepTogether([heading, *rows[0]]) if len(rows[0]) == 1 else heading)
        story += rows[0][1:] if len(rows[0]) == 1 else rows[0]
        for flow in rows[1:]:
            story += flow
    else:
        story += [heading, HorizontalRule(space_before=6, space_after=6),
                  _p(markup(report.empty_rows_text), s['empty'])]
    story += _diagnoses_flow(report, s)  # release 3: nothing for a report without diagnoses
    story += _answers_flow(report, s)  # release 3: nothing for a report without answers
    story += _page_checks_flow(report, s)  # release 4.5: nothing for a report without page checks
    story += _review_flow(report, s)
    story += _record(report, s)
    if report.rows or report.diagnosis_rows:
        story += _evidence_flow(report, s)
    story += _notes_flow(report, s)
    story += _scope_and_closing(report, s)
    return story


def _canvas_maker(as_of: datetime | None):
    """A canvas whose PDF dates are the report's saved timestamp (or ReportLab's fixed invariant date)."""

    class ReportCanvas(Canvas):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            if as_of is not None:
                moment = as_of.astimezone(timezone.utc) if as_of.tzinfo else as_of.replace(tzinfo=timezone.utc)
                stamp = TimeStamp(invariant=True)
                seconds = int(moment.timestamp())
                stamp.t = seconds
                stamp.lt = time.gmtime(seconds)
                stamp.YMDhms = tuple(stamp.lt)[:6]
                stamp.dhh = stamp.dmm = 0
                stamp.tzname = 'UTC'
                self._doc._timeStamp = stamp

    return ReportCanvas


def _build(report: PhysicianReport, total: int | None) -> tuple[bytes, int]:
    register_fonts()
    buffer = io.BytesIO()
    doc = BaseDocTemplate(
        buffer, pagesize=letter, leftMargin=MARGIN_X, rightMargin=MARGIN_X,
        topMargin=PAGE_HEIGHT - FRAME_TOP, bottomMargin=FRAME_BOTTOM,
        title=clean_text(report.document_title), author='QuillMD CPT Studio', subject='CPT® coding summary',
        creator='QuillMD CPT Studio', producer='QuillMD CPT Studio', keywords='', invariant=1, pageCompression=1,
        initialFontName=BODY,
    )
    frame = Frame(MARGIN_X, FRAME_BOTTOM, CONTENT_WIDTH, FRAME_HEIGHT, id='body',
                  leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    doc.addPageTemplates([PageTemplate(id='report', frames=[frame], onPage=_Pages(report, total))])
    doc.build(_story(report), canvasmaker=_canvas_maker(report.as_of))
    return buffer.getvalue(), doc.page


def _strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from _strings(item)
    elif dataclasses.is_dataclass(value) and not isinstance(value, type):
        for item in dataclasses.fields(value):
            yield from _strings(getattr(value, item.name))


def notices(report: PhysicianReport) -> tuple:
    """Review-scope rows the printing itself requires: characters the report fonts cannot draw, and right-to-left text
    that is printed (in its stored order; a right-to-left letter no font draws prints as U+FFFD, so it is not one).
    CPT Studio's saved record keeps both exactly (a PDF of an earlier coding review stays listed, while the page shows
    only the latest one, so the notes name the record, not the page)."""
    rows = []
    texts = [clean_text(text) for text in _strings(report)]
    printed = [displayable(text) for text in texts]
    if any(shown.count(REPLACEMENT) > text.count(REPLACEMENT) for shown, text in zip(printed, texts)):
        rows.append(('Characters', 'Some cannot be drawn in this PDF and are shown as \ufffd; CPT Studio\'s saved '
                                   'record keeps every character', True))
    if any(unicodedata.bidirectional(ch) in RTL_CLASSES for text in printed for ch in text):
        rows.append(('Right-to-left text', 'Shown in its stored order, left to right; CPT Studio\'s saved record keeps it '
                                           'as written', True))
    return tuple(rows)


def render_report(report: PhysicianReport) -> bytes:
    """The report as PDF bytes. Two passes: the first counts pages so every footer can say 'n of total'."""
    register_fonts()
    extra = notices(report)
    if extra:
        report = dataclasses.replace(report, scope=tuple(report.scope) + extra)
    _, total = _build(report, None)
    data, pages = _build(report, total)
    if pages != total:  # footers are drawn outside the frame, so the flow cannot move between passes
        raise RuntimeError('page count changed between passes')
    return data


register_fonts()  # at import: a missing font or a broken ReportLab fails the image's system check, not a download
