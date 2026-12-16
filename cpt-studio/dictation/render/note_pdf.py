"""The PDF of a signed note, note-pdf@3 (lane R; SPEC 3.8, DS-25 as revision 5 shrinks it; V1-D-3, V1-D-19, V1-D-26;
lane B's table sections, BUILD-PLAN 3.8 and T5; release 4.5's bold value marks and side emphasis, the lead's D958).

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
- A table section holding a row (version 2) is one ReportLab Table (_table): its heading, drawn as every heading is,
  across the table's first row; the column titles as its header row in the semibold face, drawn again at the top of
  each later page the table runs on (the heading is not); each row's cells in column order, each exactly the cell's
  words as one wrapped paragraph of the body's size (a word too wide for its column printed smaller, never split:
  LOSS-3 of B1's refutation, word_sizes), an empty cell drawn empty; thin rules (TABLE_RULE) above and
  below the header row, between the rows and the columns and below the last row on each page, no fill; its columns by
  note_document.column_widths, the table exactly as wide as the column of text - then its items. A heading is kept with
  what follows it (keepWithNext), which would carry a whole table that does not fit the rest of a page on to the next;
  inside the table the heading is kept with the column titles and the first row alone, and the rows that fit stay. A
  section holding no row prints its heading and items as any section. How a table splits across pages was measured on
  ReportLab 4.5.1 (the build log's S3): a row taller than its frame raises LayoutError unless the table splits within
  the row, and ReportLab's own splitInRow then draws the header row again under rows already on the page; so _Table
  moves a row that fits a page whole to the next page and splits within a row only one that cannot fit a page, which
  then prints across pages, every word in its order - a row too tall for a page never stops a Sign. A note without a
  table prints exactly as version 1 printed it.
- Version 3 (the lead's D958; note_document's STRONG): a cell's bold run - note_document.cell_pieces, the one split -
  is drawn in the semibold face (house.BODY_SEMI) by an explicit face around its words, so a run the fallback font
  draws still nests inside it; the joining words keep the body's face and size. Its words are measured in the face
  they print in (word_sizes and too_wide take the run), so a bold word too wide for its column prints smaller exactly
  as a regular one does, and lane N prints a cell plain where its bold words would fit at no size. A row whose first
  cell has a bold run (note_document.rule_above: a leg said on its own that opens it) has a heavier rule above it
  (SIDE_RULE), drawn on its own row line, so it falls where the row starts on any page. A note with no bold run prints
  exactly as version 2 printed it, byte for byte.
- From page 2, a running header: the identity lines, then the title and the date of service. It is wrapped, never
  shortened: a long name prints whole.
- The footer of every page: the note's reference, its version and the print zone's date of the signing; "Synthetic data
  - Not for clinical use" while the practice is synthetic-only; the mark "QuillMD Dictation Studio"; "Page n of N".
- Deterministic: ReportLab's invariant mode, and the PDF's own date is the signing moment in the print zone with its
  offset ("D:20270114213000-08'00'"), never the clock and never UTC; its /ID is seeded by that moment too, never by
  SOURCE_DATE_EPOCH. Metadata: title "Clinical note", author, creator
  and producer "QuillMD Dictation Studio", no patient data.
- At most 30 pages: the first of two passes counts them, and a note of 31 or more is refused (TooManyPages) before any
  byte is returned, so nothing is stored - the counting pass stops at page 31. There is no preview mode; over_cap is
  the counting pass alone, which lane N reads before Sign for a table note (LOSS-2 of B1's refutation).
"""
from __future__ import annotations

import hashlib
import io

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import TimeStamp
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import (BaseDocTemplate, Flowable, Frame, FrameBreak, NextPageTemplate, PageTemplate, Paragraph,
                                Spacer, Table, TableStyle)

from studio import physician_pdf as house

from .. import printzone
from . import note_document

VERSION = 'note-pdf@3'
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
# A table (BUILD-PLAN 3.8): its rules as thin as the column's other rules (points); a cell's text CELL_SIDE points from
# its sides, CELL_TOP from the rule above it and CELL_BOTTOM from the rule below; its heading's row as far from what is
# above and below it as a heading paragraph is (the heading style's spaceBefore and spaceAfter)
TABLE_RULE = 0.6
# version 3 (D958): the heavier rule above a row whose first cell opens with a bold run (note_document.rule_above)
SIDE_RULE = 1.5
CELL_SIDE = 4
CELL_TOP = 2
CELL_BOTTOM = 3
HEADING_BEFORE = 11
HEADING_AFTER = 2
# LOSS-3 of B1's refutation: a word wider than its cell's column prints smaller - the largest half point down to
# MIN_CELL_SIZE at which it fits - and is never split across lines (so never across a page, and a word holding a digit
# never at all); a word that fits at no size down to MIN_CELL_SIZE is lane N's must-act item before Sign (too_wide)
CELL_SIZE = 10
MIN_CELL_SIZE = 6
SIZE_STEP = 0.5


class TooManyPages(Exception):
    """The note would print on more than MAX_PAGES pages: no bytes are returned (SPEC 3.8). Raised inside ReportLab's
    build by the counting pass (_Pages), which re-raises it with its own words added, so it takes them."""

    def __init__(self, *words):
        super().__init__(*(words or (f'The note would print on more than {MAX_PAGES} pages.',)))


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
        'heading': _style('heading', house.BODY_SEMI, 10, 13, spaceBefore=HEADING_BEFORE, spaceAfter=HEADING_AFTER,
                          keepWithNext=1),
        'body': _style('body', house.BODY, 10, 14, spaceAfter=2),
        # the hanging indent holds a number up to "999." (21.2 points in the body font) clear of its text
        'item': _style('item', house.BODY, 10, 14, spaceAfter=2, leftIndent=NUMBER_INDENT, bulletIndent=0,
                       bulletFontName=house.BODY, bulletFontSize=10),
        'more': _style('more', house.BODY, 10, 14, spaceAfter=2, leftIndent=NUMBER_INDENT),
        'signature': _style('signature', house.BODY, 10, 14, spaceBefore=16),
        'running': _style('running', house.BODY, 8, 10.5),
        # a table's heading, its column titles and its cells (version 2): the heading's face and size, its spacing the
        # padding of its row; the body's size, no space between paragraphs in a cell
        'table_heading': _style('table_heading', house.BODY_SEMI, 10, 13),
        'column': _style('column', house.BODY_SEMI, 10, 14),
        'cell': _style('cell', house.BODY, 10, 14),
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
        if self.total is None and canv.getPageNumber() > MAX_PAGES:
            # the counting pass stops at the page past the cap (LOSS-2 of B1's refutation: lane N counts a table note's
            # pages before Sign, so a note far past the cap costs a cap's worth of layout, never its whole length)
            raise TooManyPages()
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


class _Table(Table):
    """A table section's table, split across pages as a note's table is split (the module; measured on ReportLab 4.5.1,
    the pinned version): between rows, the rows that fit staying on the page and the rest - the column titles first
    (repeatRows) - starting the next page, never drawn under them on the same page (FrameBreak); within a row
    (ReportLab's own _splitRows, the call its split makes) only when the rows above the first row (the heading's, the
    column titles') and that row cannot fit a whole frame, where ReportLab would otherwise raise LayoutError."""

    def split(self, availWidth, availHeight):
        parts = super().split(availWidth, availHeight)  # between rows only: a table made with splitInRow 0
        if len(parts) > 1:
            return [parts[0], FrameBreak(), *parts[1:]]
        # the rows ReportLab never splits a table before or in (its own reading of repeatRows), and the first row
        above = self.repeatRows if isinstance(self.repeatRows, int) else max(self.repeatRows) + 1
        frame = getattr(self, '_frame', None)  # the frame asking (platypus sets it for the split)
        if parts or sum(self._rowHeights[:above + 1]) <= (availHeight if frame is None else frame._height):
            return parts  # whole, or a first row that fits a page: the next page takes it whole
        return self._splitRows(availHeight, doInRowSplit=1)


def cell_width(columns: int, index: int) -> float:
    """The width a cell's words print in (points): its column's share of the table (note_document.column_widths) less
    the cell's two sides."""
    return note_document.column_widths(int(CONTENT_WIDTH), columns)[index] - 2 * CELL_SIDE


def _word_width(word: str, size: float, font: str = house.BODY) -> float:
    return Paragraph(house.markup(word, font), _style('measure', font, size, size)).minWidth()


def _faces(text: str, strong) -> list:
    """Each word of a cell's ``text`` (note_document.cell_words) with the face it prints in: the body's, and the
    semibold face for the words of its bold run ``strong`` (None: none) - version 3, D958."""
    return [(word, house.BODY_SEMI if strong is not None and strong[0] <= at <= strong[1] else house.BODY)
            for at, word in enumerate(note_document.cell_words(text))]


def word_sizes(text: str, width: float, strong=None):
    """LOSS-3: [(word, size)], each word of a cell's ``text`` (its words joined by one space: BP-4, or as he typed it)
    with the size it prints at in a column ``width`` points wide - CELL_SIZE when it fits, else the largest half point
    down to MIN_CELL_SIZE at which it fits - or None when a word fits at no size down to MIN_CELL_SIZE (lane N's
    must-act item before Sign). A cell whose words all fit is measured once and printed exactly as before. With
    ``strong`` (version 3, D958: the cell's bold run (i, j)) each word is measured in the face it prints in - its run's
    in the semibold face - so a bold word is never measured narrower than it prints."""
    if strong is None:
        words = text.split(' ')
        if _word_width(text, CELL_SIZE) <= width:  # the widest word of the cell fits: nothing changes
            return [(word, CELL_SIZE) for word in words]
        faced = [(word, house.BODY) for word in words]
    else:
        faced = _faces(text, strong)
        if all(_word_width(word, CELL_SIZE, font) <= width for word, font in faced):
            return [(word, CELL_SIZE) for word, _ in faced]
    sized = []
    for word, font in faced:
        size = CELL_SIZE
        while _word_width(word, size, font) > width:
            size -= SIZE_STEP
            if size < MIN_CELL_SIZE:
                return None
        sized.append((word, size))
    return sized


def too_wide(text: str, columns: int, index: int, strong=None) -> str:
    """The first word of a cell's ``text`` that fits its column (the ``index``-th of ``columns``) at no size down to
    MIN_CELL_SIZE, or '' - lane N's must-act item before Sign (LOSS-3), so render never meets one. With ``strong``
    (version 3: its bold run) each word measured in the face it prints in."""
    width = cell_width(columns, index)
    if word_sizes(text, width, strong) is not None:
        return ''
    return next(word for word, font in _faces(text, strong) if _word_width(word, MIN_CELL_SIZE, font) > width)


def _cell(text: str, width: float, styles, strong=None):
    """A cell's paragraph: exactly as before when its words fit; else each word too wide printed at its size
    (word_sizes), none split. A word that fits at no size is refused (lane N's too_wide item stands before Sign).
    Version 3 (D958): a cell with a bold run ``strong`` draws its pieces (note_document.cell_pieces) word by word, the
    run's words in the semibold face by an explicit face around each (so a fallback run nests inside it) and every word
    at its size; the joining words in the body's face. A cell with no run is drawn exactly as version 2 drew it."""
    sizes = word_sizes(text, width, strong)
    if sizes is None:
        raise note_document.NotPrintable('a word too wide for its column')
    if strong is None:
        if all(size == CELL_SIZE for _, size in sizes):
            return _p(text, styles['cell'])
        return Paragraph(' '.join(house.markup(word, house.BODY) if size == CELL_SIZE
                                  else f'<font size="{size:g}">{house.markup(word, house.BODY)}</font>'
                                  for word, size in sizes), styles['cell'])
    drawn = []
    for (word, size), (_, font) in zip(sizes, _faces(text, strong)):
        attributes = (f' face="{font}"' if font != house.BODY else '') + (f' size="{size:g}"' if size != CELL_SIZE
                                                                          else '')
        marked = house.markup(word, font)
        drawn.append(f'<font{attributes}>{marked}</font>' if attributes else marked)
    return Paragraph(' '.join(drawn), styles['cell'])


def _table(section, styles) -> Table:
    """A table section's table (the module): its heading's row, the column titles' row, then each Row's cells (version
    3: each with its bold run, and a heavier rule above each row note_document.rule_above names)."""
    width = len(section.columns)
    heading = [_p(section.heading, styles['table_heading'])] + [[] for _ in range(width - 1)]
    head = [_p(title, styles['column']) for title in section.columns]
    rows = [[_cell(text, cell_width(width, at), styles, row.strong[at] if row.strong else None) if text else []
             for at, text in enumerate(row.cells)] for row in section.rows]
    # repeatRows (1,): the column titles' row alone is drawn again on each page; ReportLab splits the table neither
    # before nor in it, so the heading stays with the column titles and the first row
    table = _Table([heading, head] + rows, colWidths=note_document.column_widths(int(CONTENT_WIDTH), width),
                   repeatRows=(1,), spaceAfter=6)
    table.setStyle(TableStyle([
        # the cells' own face: without it ReportLab's table names its default face, Helvetica, in the PDF (measured on
        # 4.5.1), though every cell is a paragraph in the report's faces or empty
        ('FONTNAME', (0, 0), (-1, -1), house.BODY),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('SPAN', (0, 0), (-1, 0)),
        ('LEFTPADDING', (0, 0), (-1, 0), 0),
        ('RIGHTPADDING', (0, 0), (-1, 0), 0),
        ('TOPPADDING', (0, 0), (-1, 0), HEADING_BEFORE),
        ('BOTTOMPADDING', (0, 0), (-1, 0), HEADING_AFTER),
        ('LEFTPADDING', (0, 1), (-1, -1), CELL_SIDE),
        ('RIGHTPADDING', (0, 1), (-1, -1), CELL_SIDE),
        ('TOPPADDING', (0, 1), (-1, -1), CELL_TOP),
        ('BOTTOMPADDING', (0, 1), (-1, -1), CELL_BOTTOM),
        ('LINEABOVE', (0, 1), (-1, 1), TABLE_RULE, INK),
        ('LINEBELOW', (0, 1), (-1, 1), TABLE_RULE, INK),  # the column titles' own, drawn again with them on each page
        ('INNERGRID', (0, 1), (-1, -1), TABLE_RULE, INK),
        ('LINEBELOW', (0, -1), (-1, -1), TABLE_RULE, INK),
        # below the part of a row split across pages, on each page that part ends: ReportLab rules a split between rows
        # itself (INNERGRID across the split, its _splitLineCmds) but not a split within a row, and it carries only
        # these 'inrow' rows' commands into every later part of the table ('splitlast' reaches the first part alone)
        ('LINEBELOW', (0, 'inrowsplitstart'), (-1, 'inrowsplitstart'), TABLE_RULE, INK),
    ] + [
        # version 3 (D958): the heavier rule above a row a leg said on its own opens (note_document.rule_above) - the
        # table's row k + 2, after its heading's row and the column titles' row
        ('LINEABOVE', (0, number + 2), (-1, number + 2), SIDE_RULE, INK)
        for number, row in enumerate(section.rows) if note_document.rule_above(row)
    ]))
    return table


def _story(document, styles) -> list:
    story = [NextPageTemplate('later'),
             _p(document.letterhead, styles['letterhead']),
             _Rule(space_before=2, space_after=2),
             _p(document.title, styles['title'])]
    story += [_p(line.printed, styles['line']) for line in document.identity]
    story += [_p(line.printed, styles['line']) for line in document.header]
    story += [Spacer(1, 6), _Rule(space_before=2, space_after=4)]
    for section in document.sections:
        if isinstance(section, note_document.TableSection) and section.rows:
            story.append(_table(section, styles))  # its heading in its first row (the module)
        else:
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


def over_cap(document) -> bool:
    """Whether ``document`` would print on more than MAX_PAGES pages: render's own counting pass, stopped at the page
    past the cap; no bytes are made. Lane N reads it before Sign (LOSS-2 of B1's refutation: a table note too long to
    print is a must-act item, never a refusal at Sign)."""
    try:
        _build(note_document.verified(document), None)
    except TooManyPages:
        return True
    return False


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
