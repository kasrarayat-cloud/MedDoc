"""The note document, note-document@3 (lane R; SPEC 3.8 and DS-25 as revision 5 shrinks them; V1-D-3, V1-D-19, V1-D-26;
lane B's table sections, BUILD-PLAN 3.8 and T5; release 4.5's bold value marks and side emphasis, the lead's D958).

build(composition, signature) makes the one document the three renderings draw from - note_pdf, note_docx and note_text
read a NoteDocument and nothing else - and refuses, making nothing, when a line it would print cannot be printed exactly
as signed (NotPrintable) or the print zone cannot be loaded (printzone.ZoneUnavailable). Each renderer checks its
document again first (verified), so with the zone patched away no renderer returns bytes.

What build reads, and from where:
- ``composition``: lane N's compose(dictation), made again inside the signing transaction with every [Edit] applied
  (V1-D-19), never the typed form as started. A mapping holding (other keys are ignored):
    'print_title'     the template's printed title (text);
    'identity_lines'  exactly two lines, in this order: {'key': 'patient', ...} and {'key': 'date_of_birth', ...}, each
                      {'key', 'label', 'text'}; they print on page 1 and in every running header of the PDF and the Word
                      file, and never in the coding text (SPEC:1419-1420);
    'header_lines'    the lines under the title, each {'key', 'label', 'text'}, keys from HEADER_KEYS, each at most once,
                      'date_of_service' and 'endoscopist' required; the endoscopist line's text is the name to print and
                      nothing else (V1-D-3);
    'sections'        the body, in order: {'key', 'title', 'shape': 'paragraphs' | 'numbered', 'items': [{'blocks':
                      [{'kind': 'sentence' | 'fixed', 'text'}, ...]}, ...]}; an item of a numbered section that is a
                      fixed line alone says 'numbered': False and prints without a number (laneINT2 repair 3: the one
                      line its button showed, never "3. Other interventions: not done."), the numbered items keeping
                      1, 2, ... in order. A 'sentence' block is one of the note's
                      sentences (dictated, put back or typed by the doctor); a 'fixed' block is a fixed line: "Not
                      documented.", a fixed answer line ("Sedation: not done.") or V1-D-26's "Moderate sedation:
                      documented in the <procedure> note of this session.". Every section and item holds at least one
                      block; a section left out of the print is left out of the composition. A section of shape
                      'table' (a table template's: the lead's D777, BUILD-PLAN 3.8) also names its 'columns', [{'key',
                      'title'}, ...] in order, and its rows come first among its items: each {'row': True, 'blocks':
                      [...]}, every block a sentence under one of its columns ('column': that column's key) - one
                      that a column holds alone may also name its bold run, 'strong': [i, j] (STRONG, below); its other
                      items - what was said there that is no row's values, and its fixed lines - follow (BP-6);
    'service_date', 'insurance'  read by the hand-off (dictation.handoff), never printed here.
- ``signature``: the NoteSignature being signed (saved or not yet): its id (the note's reference and, in the hand-off,
  the encounter's client key), its PrintName row (the name to print: the endoscopist line must be it and the signature
  line is it - never User.display_name, the username or label(), V1-D-3), its signing time (the server's, printed in
  the print zone and named, "9:30 PM PST", never UTC) and its dictation's practice (the letterhead, Workspace.name, and
  whether the practice is synthetic-only).

What every renderer prints from it, and nothing more: the letterhead; the title; the identity lines (PDF and Word only);
the header lines; each section's heading in capitals, then its items - an item's run of sentences as one paragraph, each
fixed line as its own, a numbered section's items numbered from 1 as text; the signature line last ("Electronically
signed by <name to print> on 14 Jan 2027 at 9:30 PM PST"). No logo, no letter form, no organ subheading, no tidy
underline, no "your wording", no tag (V1-D-2, -3, -8). A printed line is "<label>: <text>" (printed_line).

A table section (TableSection) prints its heading, then its table - its column titles, then each row - then its items.
A row's cells are read by one rule (row_cells: each column's blocks, their texts joined by one space, '' for a column
the row says nothing under), and a row prints as one line, BP-11's (printed_row: each non-empty cell "<title>: <its
text>", in column order, joined by "; "): the ONE row line, which the coding text, the shown text, lane N's review lines
and printed lines, the line check's note and the hand-off's paste all print and read, and the page rebuilds from the
grid it draws (N12). The PDF and the Word file draw a real table (BUILD-PLAN T5): its column titles as a header row,
then each row's cells, exactly the words of its line - what is drawn of a row is what its line prints, so every
rendering holds the same values. verified holds a document's table to that: each row a Row of one cell per column,
whose line is printed_row's of its column titles and its cells. The two files share one rule for a table's columns
(column_widths). Version 2 prints a note without a table exactly as version 1 did.

STRONG (version 3; the lead's D958, release 4.5 - Fable's option (d) and its interim side emphasis). A row's cell may
print a run of its own words BOLD: lane N names it (dictation.note.checks.Evaluation.cell_strong, the one place that
decides it) as a block's 'strong', [i, j] - the cell's words i to j, 0-based, counted by the one space its text joins
them with - and a Row holds it as ``strong``: () for a row with no bold run, else one entry per cell in column order,
None or (i, j). The cell's words never change and none moves: a bold run is only how some of them print (cell_pieces,
the one function that splits a cell into its regular and bold pieces, which both files draw by), and the joining words
around it keep the body's weight and size. A run is read only where one block alone is a column's cell (lane N never
composes two blocks in one column); in the first column it must open the cell - the words that name what the next
rows share, said on their own, such as a leg - and such a row is drawn with a heavier rule above it (rule_above, the one
rule both files and the page draw it by). Nothing else changes: the coding text, every row line and the shown text are
the cells' plain words, and a note with no bold run builds exactly the document version 2 built but for its version
name and its rows' empty ``strong`` (its PDF, Word file and coding text are version 2's, byte for byte). A run outside
its cell, in a cell of two blocks, or in the first column not at its start is refused (NotPrintable), never altered.

Printable (printable_problem, N11's rule as printed): a non-blank string with no white space at its ends, which prints ink,
equals its canonical text (CRLF, CR, NUL, NFC: studio.fable.document.canonical_text), passes the PDF's own filters
unchanged (studio.physician_pdf.clean_text and displayable, for each font the PDF draws it in) and holds only characters
Word's XML allows, and no right-to-left letter (RIGHT_TO_LEFT: the PDF has no bidirectional layout). Anything else is
refused, never altered: a refusal is the doctor's sentence at signing, a silent change would be a printed note that is
not the signed one.

No database query, no clock, no locale and no process time zone: the same inputs give an equal document in any process.
"""
from __future__ import annotations

import unicodedata
import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime

from studio import physician_pdf
from studio.fable.document import canonical_text

from .. import printzone

VERSION = 'note-document@3'
NOTE_VERSION = 1  # the signed note's own version: v1 has no addenda (SPEC 3.9)
IDENTITY_KEYS = ('patient', 'date_of_birth')
HEADER_KEYS = ('date_of_service', 'place_of_service', 'endoscopist', 'referring_clinician')
REQUIRED_HEADER_KEYS = ('date_of_service', 'endoscopist')
TABLE = 'table'  # a table template's section (dictation.library's @4; the lead's D777)
SHAPES = ('paragraphs', 'numbered', TABLE)
SENTENCE, FIXED = 'sentence', 'fixed'
ROW_SEPARATOR = '; '  # between a row line's cells (BP-11: "Title: words; Title: words")
NAME_TO_PRINT_MAX = 120  # V1-D-3
TITLE_MAX = 60  # the template format's print_title (SPEC 3.7)
# The fonts the PDF draws text in (note_pdf): every printed string must be drawable, as itself, in each.
PDF_FONTS = (physician_pdf.BODY, physician_pdf.BODY_SEMI)
SYNTHETIC_LINE = 'Synthetic data - Not for clinical use'
MARK = 'QuillMD Dictation Studio'
SEPARATOR = ' \u00b7 '  # the running header's separator, as the house report's header draws it
# Letters written right to left (Unicode bidirectional classes R and AL: Hebrew, Arabic, ...) and Arabic digits (AN:
# ID-2 of the review repair - "Room 3 15" typed in Arabic-Indic digits is drawn "Room 15 3" by a browser, which
# reorders AN runs around a space or a hyphen). ReportLab draws text in its stored order with no bidirectional
# layout, so a run of them would print in another order than the page shows it.
RIGHT_TO_LEFT = ('R', 'AL', 'AN')
# The note's reference: 'DS-' and five characters of Crockford's base32 from the signature's id (SPEC 3.8, "DS-7Q2K9").
_REFERENCE_ALPHABET = '0123456789ABCDEFGHJKMNPQRSTVWXYZ'


class NotPrintable(ValueError):
    """The composition or the signature holds something this document cannot print exactly as signed: nothing is made.
    ``reason`` is a fixed phrase naming the part (never its text); the sign view answers with its own sentence."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True)
class Line:
    """A labelled line: ``printed`` is exactly what every rendering prints, "<label>: <text>"."""
    key: str
    label: str
    text: str
    printed: str


@dataclass(frozen=True)
class Paragraph:
    """One printed paragraph of an item: a run of the doctor's sentences joined by one space, or one fixed line."""
    kind: str  # SENTENCE (a run of sentences) or FIXED
    text: str


@dataclass(frozen=True)
class Item:
    """An item of a section: ``number`` is its printed number in a numbered section ("1."), '' in a paragraphs one."""
    number: str
    paragraphs: tuple


@dataclass(frozen=True)
class Section:
    key: str
    heading: str  # the section's title in capitals, as all three renderings print it
    numbered: bool
    items: tuple


@dataclass(frozen=True)
class Row:
    """A table's row: ``cells`` each column's text in column order ('' for a column the row says nothing under:
    row_cells), ``text`` the one line it prints as (printed_row) and ``strong`` its bold runs (version 3, STRONG in the
    module): () for none, else one per cell in column order, None or (i, j) - the cell's words i to j printed bold."""
    cells: tuple
    text: str
    strong: tuple = ()


@dataclass(frozen=True)
class TableSection(Section):
    """A table section (shape 'table'): its heading and its items as a Section's - what was said there that is no row's
    values, printed after its table (BP-6) - and its table: ``columns`` its column titles in order, ``rows`` its
    Rows."""
    columns: tuple = ()
    rows: tuple = ()


@dataclass(frozen=True)
class NoteDocument:
    """note-document@3: everything the renderings print, as text, and the signing moment the PDF is dated by (a table
    section a TableSection: its column titles and its Rows, then its items; a Row's bold runs its ``strong``)."""
    version: str
    letterhead: str  # Workspace.name
    title: str  # the template's print title
    identity: tuple  # (Line patient, Line date_of_birth): page 1 and every running header; never the coding text
    header: tuple  # Lines: date of service, place of service, endoscopist, referring clinician (as composed)
    sections: tuple
    signature_line: str  # "Electronically signed by <name to print> on 14 Jan 2027 at 9:30 PM PST"
    signed_day: str  # "14 Jan 2027": the print zone's date of the signing (the footers' date)
    signed_at: datetime  # the signing moment, aware (the PDF's own date, in the print zone)
    reference: str  # "DS-7Q2K9"
    note_version: int
    synthetic: bool  # Workspace.synthetic_only: the footers carry SYNTHETIC_LINE
    running_header: tuple  # the PDF's and the Word file's running header, two lines (identity; title and date of service)


def printed_line(label: str, text: str) -> str:
    """How every rendering prints a labelled line (and how the page shows it): "<label>: <text>"."""
    return f'{label}: {text}'


def row_cells(columns, blocks) -> tuple:
    """A table row's cells, one text per column key of ``columns``, in their order: the texts of the row's ``blocks``
    ({'column', 'text', ...}, in their order) under that column, joined by one space - '' for a column the row says
    nothing under. The one reading of a row's cells: lane R's document and lane N's composition both read a row by
    it."""
    return tuple(' '.join(block['text'] for block in blocks if block.get('column') == column) for column in columns)


def printed_row(cells) -> str:
    """BP-11's row line: each non-empty cell of ``cells`` ((title, text) pairs, in column order) printed as a labelled
    line ("<title>: <text>", printed_line), joined by "; " - "Vein and segment: <his words>; Diameter: <his words>".
    The ONE row line (the module): every reader of a row prints it by this function, never by a copy."""
    return ROW_SEPARATOR.join(printed_line(title, text) for title, text in cells if text)


def cell_words(text: str) -> list:
    """A cell's words as a bold run counts them (STRONG): its text split at each space - lane N joins a cell's words
    by one space, and the printable rule refuses any other white space in it."""
    return text.split(' ')


def strong_problem(text, strong, first: bool) -> str | None:
    """Why ``strong`` cannot be the bold run of a cell printing ``text`` (a fixed phrase), or None when it can (STRONG):
    None, or a pair of whole numbers (i, j) with 0 <= i <= j < the cell's word count; in the first column (``first``)
    a run that opens the cell, i == 0."""
    if strong is None:
        return None
    if isinstance(strong, (str, bytes)) or not isinstance(strong, Sequence) or len(strong) != 2 \
            or any(type(at) is not int for at in strong):
        return 'a bold run is not two word numbers'
    if not isinstance(text, str) or not text:
        return 'a bold run in a cell of no words'
    i, j = strong
    if not 0 <= i <= j < len(cell_words(text)):
        return 'a bold run outside its cell'
    if first and i != 0:
        return "a bold run in a table's first column that does not open its cell"
    return None


def cell_pieces(text: str, strong) -> list:
    """The ONE split of a cell into what prints regular and what prints bold (STRONG): [(bold, text), ...] in order,
    whose texts joined are ``text`` exactly - [(False, text)] with no run; with (i, j), the words before it and the space
    after them, the run, then the space before the words after it and those words (each piece only when it holds a
    character). The joining spaces print in the regular face, so the run is exactly its words."""
    if strong is None:
        return [(False, text)]
    words = cell_words(text)
    i, j = strong
    out = []
    if i > 0:
        out.append((False, ' '.join(words[:i]) + ' '))
    out.append((True, ' '.join(words[i:j + 1])))
    if j + 1 < len(words):
        out.append((False, ' ' + ' '.join(words[j + 1:])))
    return out


def rule_above(row) -> bool:
    """Whether ``row`` is drawn with a heavier rule above it (STRONG): its first cell has a bold run - the words that
    name what the next rows share, said on their own, which open it. The ONE rule: the PDF, the Word file and the
    page draw it by."""
    return bool(row.strong) and row.strong[0] is not None


def column_widths(total: int, count: int) -> list:
    """The widths of a table's ``count`` columns in a table ``total`` wide (whole units: the PDF's points, the Word
    file's twips): the one rule both files draw a table's columns by - an equal share each, in whole units, the last
    column taking what is left, so the columns add up to ``total`` exactly and never to a fraction more (ReportLab will
    not split a table wider than its frame across pages)."""
    share = total // count
    return [share] * (count - 1) + [total - share * (count - 1)]


def _xml_allowed(text: str) -> bool:
    """Every character is one XML 1.0 allows in a Word part (tab, line feed and carriage return are refused before)."""
    return all(0x20 <= ord(ch) <= 0xD7FF or 0xE000 <= ord(ch) <= 0xFFFD or 0x10000 <= ord(ch) <= 0x10FFFF
               for ch in text)


def printable_problem(text) -> str | None:
    """Why ``text`` cannot be printed exactly as signed (a fixed phrase), or None when it can (the module's rule)."""
    if not isinstance(text, str):
        return 'not text'
    if not text or text != text.strip():
        return 'blank, or white space at an end'
    if canonical_text(text) != text:
        return 'not canonical text'
    if physician_pdf.clean_text(text) != text:
        return "changed by the PDF's filter"
    if any(physician_pdf.displayable(text, font) != text for font in PDF_FONTS):
        return 'a character the report fonts cannot draw'
    if not _xml_allowed(text):
        return "a character Word's XML does not allow"
    if any(unicodedata.bidirectional(ch) in RIGHT_TO_LEFT for ch in text):
        return 'right-to-left text, which the PDF would show in another order'
    # ID-4 (the review repair): ReportLab's paragraph joins every run of white space into one space (a no-break space
    # aside), so two spaces, or any other white space, would print other than signed
    if '  ' in text or any(ch.isspace() and ch not in ' \u00a0' for ch in text):
        return 'white space the PDF would print as one space'
    if physician_pdf.blank(text):
        return 'prints no ink'
    return None


def _printable(text, part: str) -> str:
    problem = printable_problem(text)
    if problem is not None:
        raise NotPrintable(f'{part}: {problem}')
    return text


def _checked(text, part: str, strict: bool) -> str:
    """``text`` as it prints: refused by the printable rule when ``strict`` (build, inside the signing transaction); else
    only refused when it is not text at all - the review's lines (note_text.shown_lines with strict False) lay out a
    draft exactly as build would print it while it still holds a must-act item (lane N's N11 and typed-field items keep
    such a draft from being signed), so the page can show the doctor what to change (DICT-R-2)."""
    if strict:
        return _printable(text, part)
    if not isinstance(text, str):
        raise NotPrintable(f'{part}: not text')
    return text


def reference(signature_id) -> str:
    """The note's reference, "DS-" and five characters of Crockford's base32 from the first 25 bits of its id."""
    if not isinstance(signature_id, uuid.UUID):
        raise NotPrintable('the signature has no id')
    bits = signature_id.int >> (128 - 25)
    return 'DS-' + ''.join(_REFERENCE_ALPHABET[(bits >> shift) & 31] for shift in (20, 15, 10, 5, 0))


def download_name(document: NoteDocument, fmt: str) -> str:
    """The generic name a signed note's file carries (SPEC 3.8): "QuillMD-note-DS-7Q2K9-v1.pdf" (or .docx). It names
    the note's reference and version only, never the patient, the doctor or a date."""
    if fmt not in ('pdf', 'docx'):
        raise ValueError('A note file is a pdf or a docx.')
    return f'QuillMD-note-{document.reference}-v{document.note_version}.{fmt}'


def _mapping(value, part: str) -> Mapping:
    if not isinstance(value, Mapping):
        raise NotPrintable(f'{part} is not a mapping')
    return value


def _sequence(value, part: str) -> Sequence:
    if isinstance(value, (str, bytes)) or not isinstance(value, Sequence):
        raise NotPrintable(f'{part} is not a list')
    return value


def _line(raw, part: str, strict: bool = True) -> Line:
    raw = _mapping(raw, part)
    key, label, text = raw.get('key'), raw.get('label'), raw.get('text')
    if not isinstance(key, str):
        raise NotPrintable(f'{part} has no key')
    _checked(label, f'{part} label', strict)
    _checked(text, f'{part} text', strict)
    return Line(key=key, label=label, text=text, printed=_checked(printed_line(label, text), part, strict))


def _identity(raw, strict: bool = True) -> tuple:
    lines = tuple(_line(item, 'an identity line', strict) for item in _sequence(raw, 'the identity lines'))
    if tuple(line.key for line in lines) != IDENTITY_KEYS:
        raise NotPrintable('the identity lines are not the patient and the date of birth, in that order')
    return lines


def _header(raw, strict: bool = True) -> tuple:
    lines = tuple(_line(item, 'a header line', strict) for item in _sequence(raw, 'the header lines'))
    keys = [line.key for line in lines]
    if any(key not in HEADER_KEYS for key in keys) or len(set(keys)) != len(keys):
        raise NotPrintable('a header line is not one of the header lines, or is given twice')
    if any(key not in keys for key in REQUIRED_HEADER_KEYS):
        raise NotPrintable('the date of service or the endoscopist line is missing')
    return lines


def runs(kinds) -> list:
    """The paragraphs an item's blocks print as, in order, from the blocks' kinds: [(kind, [block index, ...]), ...] -
    each run of consecutive sentence blocks one paragraph (their texts joined by one space), each fixed block a
    paragraph of its own. The one grouping rule: _item prints by it, and note_text.shown_lines names by it the blocks
    each printed line holds."""
    out = []
    for index, kind in enumerate(kinds):
        if kind == SENTENCE and out and out[-1][0] == SENTENCE:
            out[-1][1].append(index)
        else:
            out.append((kind, [index]))
    return out


def _item(raw, number: str, strict: bool = True) -> Item:
    blocks = _sequence(_mapping(raw, 'an item').get('blocks'), "an item's blocks")
    if not blocks:
        raise NotPrintable('an item holds nothing')
    kinds, texts = [], []
    for block in blocks:
        block = _mapping(block, 'a block')
        kind, text = block.get('kind'), _checked(block.get('text'), 'a block', strict)
        if kind not in (SENTENCE, FIXED):
            raise NotPrintable('a block is neither a sentence nor a fixed line')
        kinds.append(kind)
        texts.append(text)
    paragraphs = []
    for kind, indexes in runs(kinds):
        if kind == SENTENCE:
            paragraphs.append(Paragraph(SENTENCE, _checked(' '.join(texts[index] for index in indexes), 'a paragraph',
                                                           strict)))
        else:
            paragraphs.append(Paragraph(FIXED, texts[indexes[0]]))
    return Item(number=number, paragraphs=tuple(paragraphs))


def _columns(raw, strict: bool = True) -> tuple:
    """(keys, titles) of a table section's 'columns', in order: at least one, each {'key', 'title'} with a key no other
    column has; each title as it prints (its header)."""
    if isinstance(raw, (str, bytes)) or not isinstance(raw, Sequence) or not raw:
        raise NotPrintable("a table's columns are not named, or one is named twice")
    columns = [_mapping(column, 'a column') for column in raw]
    keys = tuple(column.get('key') for column in columns)
    if any(not isinstance(key, str) or not key for key in keys) or len(set(keys)) != len(keys):
        raise NotPrintable("a table's columns are not named, or one is named twice")
    return keys, tuple(_checked(column.get('title'), 'a column title', strict) for column in columns)


def _row(raw, keys: tuple, titles: tuple, strict: bool = True) -> Row:
    """A table's row: its blocks, each a sentence under one of its table's columns, read as its cells (row_cells), its
    one line (printed_row) and its bold runs (STRONG: a block's 'strong', read only where that block alone is its
    column's cell - one carried by a cell of two blocks is refused, as is a run strong_problem refuses; the structure is
    never relaxed, so the review's layout refuses what build refuses)."""
    blocks = _sequence(_mapping(raw, 'a row').get('blocks'), "a row's blocks")
    if not blocks:
        raise NotPrintable('an item holds nothing')
    read, runs = [], {}
    for block in blocks:
        block = _mapping(block, 'a block')
        if block.get('kind') != SENTENCE or block.get('column') not in keys:
            raise NotPrintable("a row's block is not a sentence under one of its table's columns")
        read.append({'column': block['column'], 'text': _checked(block.get('text'), 'a cell', strict)})
        if block.get('strong') is not None:
            runs[block['column']] = block['strong']
    cells = tuple(_checked(text, 'a cell', strict) if text else text for text in row_cells(keys, read))
    strong = ()
    if runs:
        counts = {key: sum(1 for each in read if each['column'] == key) for key in runs}
        if any(count != 1 for count in counts.values()):
            raise NotPrintable('a bold run in a cell of two blocks')
        for at, (key, text) in enumerate(zip(keys, cells)):
            problem = strong_problem(text, runs.get(key), at == 0)
            if problem is not None:
                raise NotPrintable(problem)
        strong = tuple(tuple(runs[key]) if key in runs else None for key in keys)
    return Row(cells=cells, text=_checked(printed_row(zip(titles, cells)), 'a row', strict), strong=strong)


def _sections(raw, strict: bool = True) -> tuple:
    sections, keys = [], set()
    for entry in _sequence(raw, 'the sections'):
        entry = _mapping(entry, 'a section')
        key, title, shape = entry.get('key'), entry.get('title'), entry.get('shape')
        if not isinstance(key, str) or not key or key in keys:
            raise NotPrintable('a section has no key, or its key is given twice')
        keys.add(key)
        if shape not in SHAPES:
            raise NotPrintable('a section is not paragraphs, numbered or a table')
        heading = _checked(_checked(title, 'a section title', strict).upper(), 'a section heading', strict)
        raw_items = _sequence(entry.get('items'), "a section's items")
        if not raw_items:
            raise NotPrintable('a section holds nothing')
        numbered = shape == 'numbered'
        columns, titles = _columns(entry.get('columns'), strict) if shape == TABLE else ((), ())
        items, rows, counted = [], [], 0
        for item in raw_items:
            if isinstance(item, Mapping) and item.get('row') is True:
                # a table's rows come first, then what was said there that is no row's values (BP-6)
                if shape != TABLE or items:
                    raise NotPrintable('a row outside a table, or after its paragraphs')
                rows.append(_row(item, columns, titles, strict))
            # an item that says 'numbered': False (a fixed line alone) takes no number; the others count from 1
            elif numbered and not (isinstance(item, Mapping) and item.get('numbered') is False):
                counted += 1
                items.append(_item(item, f'{counted}.', strict))
            else:
                items.append(_item(item, '', strict))
        items = tuple(items)
        if shape == TABLE:
            sections.append(TableSection(key=key, heading=heading, numbered=False, items=items, columns=titles,
                                         rows=tuple(rows)))
        else:
            sections.append(Section(key=key, heading=heading, numbered=numbered, items=items))
    if not sections and strict:  # a draft with nothing printed yet is still shown (lane N's must-act empty_note)
        raise NotPrintable('the note has no section')
    return tuple(sections)


def _name_to_print(signature) -> str:
    """The PrintName row's name, by V1-D-3's rules on its stored form (lane A's route and lane N's sign hold them first;
    this refuses again rather than print a name they would refuse)."""
    row = getattr(signature, 'print_name', None)
    name = getattr(row, 'name', None)
    _printable(name, 'the name to print')
    if ' '.join(unicodedata.normalize('NFC', name).split()) != name:
        raise NotPrintable('the name to print is not stored normalised')
    if len(name) > NAME_TO_PRINT_MAX or not any(ch.isalnum() for ch in name):
        raise NotPrintable('the name to print is too long or holds no letter or digit')
    signer = getattr(signature, 'signed_by', None)
    username = getattr(signer, 'username', None)
    if isinstance(username, str) and username and name.casefold() == username.casefold():
        raise NotPrintable("the name to print is the account's username")
    return name


def _signing(signed_at) -> tuple:
    """(the signature line's time, the print zone's date) of ``signed_at``, from printzone alone: "9:30 PM PST" and
    "14 Jan 2027". ZoneUnavailable when the zone cannot be loaded; a naive time is refused."""
    if not isinstance(signed_at, datetime) or signed_at.tzinfo is None or signed_at.utcoffset() is None:
        raise NotPrintable('the signing time is not an aware time')
    day = printzone.day(signed_at)
    stamp = printzone.stamp(signed_at)
    if not stamp.startswith(day + ', '):
        raise NotPrintable('the print zone gave a time this document cannot read')
    return stamp[len(day) + 2:], day


def signature_line(name: str, signed_at: datetime) -> str:
    """"Electronically signed by <name> on 14 Jan 2027 at 9:30 PM PST": the line the coder looks for (D3 section 10),
    in the print zone and named."""
    time_text, day = _signing(signed_at)
    return f'Electronically signed by {name} on {day} at {time_text}'


def parts(composition, *, strict: bool = True) -> tuple:
    """(title, identity lines, header lines, sections) of ``composition``, each checked as build checks it, with
    nothing of a signature: what note_text.shown_text prints and build starts from. With ``strict`` False every
    structural rule still holds and only the printable rule is not applied (see _checked): the same objects, the same
    text, for a draft the review must still show."""
    composition = _mapping(composition, 'the composition')
    title = _checked(composition.get('print_title'), 'the title', strict)
    if strict and len(title) > TITLE_MAX:
        raise NotPrintable('the title is too long')
    return (title, _identity(composition.get('identity_lines'), strict),
            _header(composition.get('header_lines'), strict), _sections(composition.get('sections'), strict))


def build(composition, signature) -> NoteDocument:
    """The note document of ``composition`` signed as ``signature`` (the module says what each holds)."""
    title, identity, header, sections = parts(composition)
    dictation = getattr(signature, 'dictation', None)
    workspace = getattr(dictation, 'workspace', None)
    letterhead = _printable(getattr(workspace, 'name', None), 'the letterhead')
    synthetic = getattr(workspace, 'synthetic_only', None)
    if not isinstance(synthetic, bool):
        raise NotPrintable("the practice's synthetic mark is not known")
    name = _name_to_print(signature)
    endoscopist = next(line for line in header if line.key == 'endoscopist')
    if endoscopist.text != name:
        raise NotPrintable('the endoscopist line is not the name to print')
    signed_at = getattr(signature, 'signed_at', None)
    line = _printable(signature_line(name, signed_at), 'the signature line')
    _, day = _signing(signed_at)
    service = next(line_ for line_ in header if line_.key == 'date_of_service')
    running = (_printable(SEPARATOR.join(item.printed for item in identity), 'the running header'),
               _printable(SEPARATOR.join((title, service.printed)), 'the running header'))
    return NoteDocument(version=VERSION, letterhead=letterhead, title=title, identity=identity, header=header,
                        sections=sections, signature_line=line, signed_day=day, signed_at=signed_at,
                        reference=reference(getattr(signature, 'pk', None)), note_version=NOTE_VERSION,
                        synthetic=synthetic, running_header=running)


def _strings(document: NoteDocument):
    yield document.letterhead
    yield document.title
    for line in document.identity + document.header:
        yield line.label
        yield line.text
        yield line.printed
    for section in document.sections:
        yield section.heading
        if isinstance(section, TableSection):  # its column titles, every cell that is not empty, every row's line
            yield from section.columns
            for row in section.rows:
                yield from (text for text in row.cells if text != '')
                yield row.text
        for item in section.items:
            for paragraph in item.paragraphs:
                yield paragraph.text
    yield document.signature_line
    yield document.signed_day
    yield from document.running_header


def _tables_whole(document) -> None:
    """Each table of ``document`` as build makes one: its column titles and its rows tuples, each row a Row of one cell
    per column, whose line is printed_row's of the titles and the cells - so the PDF and the Word file, which draw the
    cells under the titles, print exactly the line the coding text prints, and no cell is drawn under no title - and
    whose bold runs (STRONG) are () or one per cell, each one strong_problem allows."""
    for section in document.sections:
        if not isinstance(section, TableSection):
            continue
        if not isinstance(section.columns, tuple) or not isinstance(section.rows, tuple) \
                or not all(isinstance(row, Row) and isinstance(row.cells, tuple) for row in section.rows):
            raise NotPrintable("a table's rows are not rows")
        for row in section.rows:
            if len(row.cells) != len(section.columns):
                raise NotPrintable("a table's row has more or fewer cells than its table has columns")
            if row.text != printed_row(zip(section.columns, row.cells)):
                raise NotPrintable("a table's row does not print as its cells under its column titles")
            if not isinstance(row.strong, tuple) or (row.strong and len(row.strong) != len(row.cells)):
                raise NotPrintable("a table's row has more or fewer bold runs than cells")
            for at, (text, run) in enumerate(zip(row.cells, row.strong)):
                problem = strong_problem(text, run, at == 0)
                if problem is not None:
                    raise NotPrintable(problem)


def verified(document) -> NoteDocument:
    """``document`` checked again before a renderer draws it: build's own type, version and shape (a table's rows its
    cells under its column titles and its bold runs inside them: _tables_whole), every string still printable (a table's column titles, cells and row
    lines among them), and its signature line and date given again by the print zone now (so with the zone unavailable
    no renderer returns bytes, and a document whose times were made otherwise is refused)."""
    if not isinstance(document, NoteDocument) or document.version != VERSION:
        raise NotPrintable('not a note document of this version')
    if tuple(line.key for line in document.identity) != IDENTITY_KEYS or not document.sections:
        raise NotPrintable('the note document is not whole')
    _tables_whole(document)
    for text in _strings(document):
        _printable(text, 'a line of the note document')
    time_text, day = _signing(document.signed_at)
    if day != document.signed_day or not document.signature_line.endswith(f' on {day} at {time_text}'):
        raise NotPrintable("the note document's time is not the print zone's")
    return document
