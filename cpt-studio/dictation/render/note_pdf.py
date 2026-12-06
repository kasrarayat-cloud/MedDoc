"""The PDF of a signed note, note-pdf@1 (lane R; SPEC 3.8, DS-25 as revision 5 shrinks it; V1-D-3, V1-D-19, V1-D-26).

render(document) gives the PDF's bytes, drawn from the note document alone (note_document.verified first: with the print
zone unavailable no bytes are returned). ReportLab, pinned (requirements.txt), on the physician PDF's own fonts and
helpers, imported and never edited: register_fonts, markup (which escapes every string for paragraph markup and draws
what the body font lacks in the fallback font), and the font names. Every printed string passed N11's printable rule in
note_document, so markup's filters change nothing in it and the PDF prints exactly the signed words.

- US Letter, 0.75-inch margins, one column, no fills, no image (no logo: V1-D-3), black text (a note is filed and
  faxed).
- Page 1: the letterhead (Workspace.name), the title, the identity lines (patient, date of birth: V1-D-19's, with every
  [Edit] applied), the header lines, then the body: each section's heading in capitals, its items (a numbered section's
  numbers drawn as text), each paragraph as written; the signature line last.
- From page 2, a running header: the identity lines, then the title and the date of service. It is wrapped, never
  shortened: a long name prints whole.
- The footer of every page: the note's reference, its version and the print zone's date of the signing; "Synthetic data
  - Not for clinical use" while the practice is synthetic-only; the mark "QuillMD Dictation Studio"; "Page n of N".
- Deterministic: ReportLab's invariant mode, and the PDF's own date is the signing moment in the print zone with its
  offset ("D:20270114213000-08'00'"), never the clock and never UTC; its /ID is seeded by that moment too, never by
  SOURCE_DATE_EPOCH. Metadata: title "Clinical note", author, creator
  and producer "QuillMD Dictation Studio", no patient data.
- At most 30 pages: the first of two passes counts them, and a note of 31 or more is refused (TooManyPages) before any
  byte is returned, so nothing is stored. There is no preview mode.
"""
from __future__ import annotations

import hashlib
import io

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import TimeStamp
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import BaseDocTemplate, Flowable, Frame, NextPageTemplate, PageTemplate, Paragraph, Spacer

from studio import physician_pdf as house

from .. import printzone
from . import note_document

VERSION = 'note-pdf@1'
MAX_PAGES = 30
PAGE_WIDTH, PAGE_HEIGHT = letter  # 612 x 792 points
MARGIN = 54  # 0.75 inch
CONTENT_WIDTH = PAGE_WIDTH - 2 * MARGIN
FOOTER_RULE_Y = MARGIN + 22
FRAME_BOTTOM = FOOTER_RULE_Y + 8
RUNNING_GAP = 12  # between the running header's rule and the body on pages 2 onward
NUMBER_INDENT = 26  # a numbered item's text, right of its number
INK = colors.black
METADATA_TITLE = 'Clinical note'


class TooManyPages(Exception):
    """The note would print on more than MAX_PAGES pages: no bytes are returned (SPEC 3.8)."""

    def __init__(self):
        super().__init__(f'The note would print on more than {MAX_PAGES} pages.')


class _Rule(Flowable):
    """A thin black rule across the column (a line, not a fill)."""

    def __init__(self, space_before=0, space_after=0):
        super().__init__()
        self.space_before, self.space_after = space_before, space_after

    def wrap(self, available_width, available_height):
        return CONTENT_WIDTH, self.space_before + 0.6 + self.space_after

    def draw(self):
        self.canv.setStrokeColor(INK)
        self.canv.setLineWidth(0.6)
        y = self.space_after
        self.canv.line(0, y, CONTENT_WIDTH, y)


def _style(name, font, size, leading, **kw) -> ParagraphStyle:
    return ParagraphStyle(name, fontName=font, fontSize=size, leading=leading, textColor=INK, **kw)


def _styles() -> dict:
    return {
        'letterhead': _style('letterhead', house.BODY_SEMI, 15, 19, spaceAfter=4),
        'title': _style('title', house.BODY_SEMI, 12.5, 16, spaceBefore=8, spaceAfter=4),
        'line': _style('line', house.BODY, 10, 13.5),
        'heading': _style('heading', house.BODY_SEMI, 10, 13, spaceBefore=11, spaceAfter=2, keepWithNext=1),
        'body': _style('body', house.BODY, 10, 14, spaceAfter=2),
        # the hanging indent holds a number up to "999." (21.2 points in the body font) clear of its text
        'item': _style('item', house.BODY, 10, 14, spaceAfter=2, leftIndent=NUMBER_INDENT, bulletIndent=0,
                       bulletFontName=house.BODY, bulletFontSize=10),
        'more': _style('more', house.BODY, 10, 14, spaceAfter=2, leftIndent=NUMBER_INDENT),
        'signature': _style('signature', house.BODY, 10, 14, spaceBefore=16),
        'running': _style('running', house.BODY, 8, 10.5),
    }


def _p(text: str, style: ParagraphStyle, **kw) -> Paragraph:
    return Paragraph(house.markup(text, style.fontName), style, **kw)


def _running_paragraphs(document, styles) -> list:
    return [_p(line, styles['running']) for line in document.running_header]


def _running_height(document, styles) -> float:
    return sum(paragraph.wrap(CONTENT_WIDTH, PAGE_HEIGHT)[1] for paragraph in _running_paragraphs(document, styles))


class _Pages:
    """Draws each page's running header (from page 2) and footer; ``total`` comes from the first, counting pass."""

    def __init__(self, document, styles, total, running: bool):
        self.document, self.styles, self.total, self.running = document, styles, total, running

    def __call__(self, canv, doc):
        house.register_fonts()
        document = self.document
        right = PAGE_WIDTH - MARGIN
        canv.saveState()
        canv.setFillColor(INK)
        canv.setStrokeColor(INK)
        canv.setLineWidth(0.6)
        if self.running:
            top = PAGE_HEIGHT - MARGIN
            for paragraph in _running_paragraphs(document, self.styles):
                _, height = paragraph.wrap(CONTENT_WIDTH, PAGE_HEIGHT)
                top -= height
                paragraph.drawOn(canv, MARGIN, top)
            canv.line(MARGIN, top - 4, right, top - 4)
        canv.line(MARGIN, FOOTER_RULE_Y, right, FOOTER_RULE_Y)
        canv.setFont(house.BODY, 7.5)
        label = f'Note {document.reference}, version {document.note_version}, signed {document.signed_day}'
        canv.drawString(MARGIN, FOOTER_RULE_Y - 11, label)
        page = canv.getPageNumber()
        canv.drawRightString(right, FOOTER_RULE_Y - 11,
                             f'Page {page}' if self.total is None else f'Page {page} of {self.total}')
        if document.synthetic:
            canv.drawString(MARGIN, FOOTER_RULE_Y - 21, note_document.SYNTHETIC_LINE)
        canv.drawRightString(right, FOOTER_RULE_Y - 21, note_document.MARK)
        canv.restoreState()


def _pdf_date(signed_at) -> TimeStamp:
    """ReportLab's timestamp of the signing moment in the print zone, with that zone's own offset: the PDF's
    CreationDate and ModDate read "D:20270114213000-08'00'"."""
    moment = printzone.local(signed_at)
    minutes = int(moment.utcoffset().total_seconds()) // 60
    sign = -1 if minutes < 0 else 1
    stamp = TimeStamp(invariant=True)
    stamp.t = int(signed_at.timestamp())
    stamp.lt = moment.timetuple()
    stamp.YMDhms = (moment.year, moment.month, moment.day, moment.hour, moment.minute, moment.second)
    stamp.dhh, stamp.dmm = sign * (abs(minutes) // 60), abs(minutes) % 60
    stamp.tzname = moment.tzname()
    return stamp


def _canvas_maker(stamp: TimeStamp):
    """A canvas dated by ``stamp``, whose PDF /ID is seeded by the signing moment too: ReportLab seeds it with the
    timestamp it read when the document was made - its invariant date, or SOURCE_DATE_EPOCH from the environment - so the
    bytes would follow an environment variable rather than the note."""
    class NoteCanvas(Canvas):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self._doc._timeStamp = stamp
            signature = hashlib.md5(usedforsecurity=False)  # the /ID's digest, as ReportLab begins it
            signature.update(b'a reportlab document')
            signature.update(ascii(stamp.t).encode('ascii'))
            self._doc.signature = signature

    return NoteCanvas


def _story(document, styles) -> list:
    story = [NextPageTemplate('later'),
             _p(document.letterhead, styles['letterhead']),
             _Rule(space_before=2, space_after=2),
             _p(document.title, styles['title'])]
    story += [_p(line.printed, styles['line']) for line in document.identity]
    story += [_p(line.printed, styles['line']) for line in document.header]
    story += [Spacer(1, 6), _Rule(space_before=2, space_after=4)]
    for section in document.sections:
        story.append(_p(section.heading, styles['heading']))
        for item in section.items:
            for index, paragraph in enumerate(item.paragraphs):
                if not item.number:
                    story.append(_p(paragraph.text, styles['body']))
                elif index == 0:
                    story.append(_p(paragraph.text, styles['item'], bulletText=item.number))
                else:
                    story.append(_p(paragraph.text, styles['more']))
    story.append(_p(document.signature_line, styles['signature']))
    return story


def _build(document, total) -> tuple:
    house.register_fonts()
    styles = _styles()
    buffer = io.BytesIO()
    doc = BaseDocTemplate(
        buffer, pagesize=letter, leftMargin=MARGIN, rightMargin=MARGIN, topMargin=MARGIN, bottomMargin=FRAME_BOTTOM,
        title=METADATA_TITLE, author=note_document.MARK, subject=METADATA_TITLE, creator=note_document.MARK,
        producer=note_document.MARK, keywords='', invariant=1, pageCompression=1, initialFontName=house.BODY)
    first_top = PAGE_HEIGHT - MARGIN
    later_top = first_top - _running_height(document, styles) - 4 - RUNNING_GAP
    first = Frame(MARGIN, FRAME_BOTTOM, CONTENT_WIDTH, first_top - FRAME_BOTTOM, id='first', leftPadding=0,
                  rightPadding=0, topPadding=0, bottomPadding=0)
    later = Frame(MARGIN, FRAME_BOTTOM, CONTENT_WIDTH, later_top - FRAME_BOTTOM, id='later', leftPadding=0,
                  rightPadding=0, topPadding=0, bottomPadding=0)
    doc.addPageTemplates([PageTemplate(id='first', frames=[first], onPage=_Pages(document, styles, total, False)),
                          PageTemplate(id='later', frames=[later], onPage=_Pages(document, styles, total, True))])
    doc.build(_story(document, styles), canvasmaker=_canvas_maker(_pdf_date(document.signed_at)))
    return buffer.getvalue(), doc.page


def render(document) -> bytes:
    """The PDF of ``document`` (see the module). Two passes: the first counts the pages (and refuses more than
    MAX_PAGES), so every footer can say "Page n of N"."""
    document = note_document.verified(document)
    _, total = _build(document, None)
    if total > MAX_PAGES:
        raise TooManyPages()
    data, pages = _build(document, total)
    if pages != total:  # the footers are drawn outside the frames, so the flow cannot move between the passes
        raise RuntimeError('page count changed between passes')
    return data
