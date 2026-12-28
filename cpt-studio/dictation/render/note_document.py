"""The note document, note-document@5: the one document the three renderings draw from.

build(composition, signature) makes it: note_pdf, note_docx and note_text read a NoteDocument and nothing else. It
refuses, making nothing, when a line it would print cannot be printed exactly as signed (NotPrintable) or its zone cannot
be loaded (printzone.ZoneUnavailable). Each renderer checks its document again first (verified), so with the zone patched
away no renderer returns bytes.

``composition`` is dictation.compose.composition's, made again inside the signing transaction with every act of the
doctor's applied. It holds:
    'title'     the note's title;
    'identity'  exactly two lines, the patient's and the date of birth's, each {'key', 'label', 'text'}: they print on
                page 1 and in every running header of the PDF and the Word file, and never in the coding text;
    'header'    the lines under the title, each {'key', 'label', 'text'}, its key one of HEADER_KEYS, each at most once,
                the date of service and the clinician required; the clinician's text is the name to print and nothing
                else; 'addendum_to', an addendum's alone, names the signed document it adds to;
    'sections'  the body in order, each {'title', 'numbered', 'columns', 'rows', 'items'}: 'columns' its table's column
                titles and 'rows' that table's rows, each a list of one text per column, '' an empty cell (both empty
                where it holds no table); then 'items', the paragraphs printed after the table, numbered from 1 when
                'numbered'. A section holds at least one row or one item; its title '' prints no heading.
``signature`` is the NoteSignature being signed (saved or not yet): its id (the note's reference and, in the hand-off,
the encounter's client key), its PrintName row (the name to print: the clinician line must be it and the signature line
is it, never the account's name), its signing time (the server's, printed in the zone the dictation was started in and
named, "9:30 PM PST", never UTC), the PracticeDetails row it names, or none (the lines under the practice's name:
details_lines) and its dictation: that zone (Dictation.time_zone, DA-27) and its practice (the letterhead, Workspace.name,
and whether the practice is synthetic-only).

What every renderer prints, and nothing more: the letterhead; the title; the identity lines (the PDF and the Word file
only); the header lines, each "<label>: <text>" (printed_line); each section's heading in capitals, its table, its items;
the signature line last ("Electronically signed by <name to print> on 14 Jan 2027 at 9:30 PM PST"). No logo, and no mark
of who or what wrote a line.

A table's row is one line in the coding text (printed_row: "Column: words; Column: words", its empty cells left out) and
a row of cells in the two files, whose columns one rule shares (column_widths): the same words in each.

Printable (printable_problem): a non-blank string with no white space at its ends, which prints ink, equals its canonical
text (CRLF, CR, NUL, NFC: studio.fable.document.canonical_text), passes the PDF's own filters unchanged
(studio.physician_pdf.clean_text and displayable, for each font the PDF draws it in) and holds only characters Word's XML
allows, and no right-to-left letter (RIGHT_TO_LEFT: the PDF has no bidirectional layout). Anything else is refused, never
altered: a refusal is the doctor's sentence at signing, a silent change would be a printed note that is not the signed one.

No database query, no clock, no locale and no process time zone: the same inputs give an equal document in any process.
"""
from __future__ import annotations

import re
import unicodedata
import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime

from studio import physician_pdf
from studio.fable.document import canonical_text

from .. import printzone

VERSION = 'note-document@5'
NOTE_VERSION = 1  # the signed note's own version: a signed note is never changed
IDENTITY_KEYS = ('patient', 'date_of_birth')
HEADER_KEYS = ('date_of_service', 'place_of_service', 'clinician', 'referring_clinician', 'addendum_to')
REQUIRED_HEADER_KEYS = ('date_of_service', 'clinician')
ROW_SEPARATOR = '; '  # between a row line's cells
NAME_TO_PRINT_MAX = 120
# The fonts the PDF draws text in (note_pdf): every printed string must be drawable, as itself, in each.
PDF_FONTS = (physician_pdf.BODY, physician_pdf.BODY_SEMI)
SYNTHETIC_LINE = 'Synthetic data - Not for clinical use'
MARK = 'QuillMD Dictation Studio'
SEPARATOR = ' \u00b7 '  # the running header's separator, as the house report's header draws it
# Letters written right to left (Unicode bidirectional classes R and AL: Hebrew, Arabic, ...) and Arabic digits (AN:
# "Room 3 15" typed in Arabic-Indic digits is drawn "Room 15 3" by a browser, which reorders AN runs around a space or a
# hyphen). ReportLab draws text in its stored order with no bidirectional layout, so a run of them would print in another
# order than the page shows it.
RIGHT_TO_LEFT = ('R', 'AL', 'AN')
# The note's reference: 'DS-' and five characters of Crockford's base32 from the signature's id ("DS-7Q2K9").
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
class Section:
    """One section: its title in capitals, as every rendering prints it ('' prints none); its table's column titles and
    rows, each row one text per column ('' an empty cell), both empty where it holds no table; then its paragraphs,
    numbered from 1 when ``numbered``."""
    heading: str
    numbered: bool
    columns: tuple
    rows: tuple
    items: tuple


@dataclass(frozen=True)
class NoteDocument:
    """Everything the renderings print, as text, and the signing moment the PDF is dated by."""
    version: str
    letterhead: str  # Workspace.name
    details: tuple  # the lines under it: the practice's address, phone and fax (details_lines), or none
    title: str
    identity: tuple  # (Line patient, Line date_of_birth): page 1 and every running header; never the coding text
    header: tuple  # Lines: date of service, place of service, clinician, referring clinician, addendum to (as composed)
    sections: tuple
    signature_line: str  # "Electronically signed by <name to print> on 14 Jan 2027 at 9:30 PM PST"
    signed_day: str  # "14 Jan 2027": the zone's date of the signing (the footers' date)
    signed_at: datetime  # the signing moment, aware (the PDF's own date, in the zone)
    zone: str = field(repr=False)  # the name of the zone those times are in, as the dictation has it; never printed
    reference: str  # "DS-7Q2K9"
    note_version: int
    synthetic: bool  # Workspace.synthetic_only: the footers carry SYNTHETIC_LINE
    running_header: tuple  # the PDF's and the Word file's running header, two lines (identity; title and date of service)


def printed_line(label: str, text: str) -> str:
    """How every rendering prints a labelled line (and how the page shows it): "<label>: <text>"."""
    return f'{label}: {text}'


def details_lines(details) -> tuple:
    """The lines that print under the practice's name: its address, then its phone and fax on one line; nothing for what
    is empty. ``details`` is a PracticeDetails row, or None where the practice set none."""
    if details is None:
        return ()
    reach = SEPARATOR.join(printed_line(label, text)
                           for label, text in (('Phone', details.phone), ('Fax', details.fax)) if text)
    return tuple(line for line in (*details.address.split('\n'), reach) if line)


def printed_row(columns, cells) -> str:
    """A table's row on one line: each cell that is not empty as a labelled line under its column's title, in column
    order, joined by "; "."""
    return ROW_SEPARATOR.join(printed_line(title, text) for title, text in zip(columns, cells) if text)


def column_widths(total: int, count: int) -> list:
    """The widths of a table's ``count`` columns in a table ``total`` wide (whole units: the PDF's points, the Word
    file's twips): the one rule both files draw a table's columns by - an equal share each, in whole units, the last
    column taking what is left, so the columns add up to ``total`` exactly and never to a fraction more (ReportLab will
    not split a table wider than its frame across pages)."""
    share = total // count
    return [share] * (count - 1) + [total - share * (count - 1)]


def capitals(text: str) -> str:
    """A section's heading as every rendering prints it: each Latin letter that has one capital as that capital, every
    other character as it is. The micro sign, a Greek letter and a ligature stay: the capital of 50 µg would read 50 MG."""
    return ''.join(ch.upper() if len(ch.upper()) == 1 and unicodedata.name(ch, '').startswith('LATIN ') else ch
                   for ch in text)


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
    # ReportLab's paragraph joins every run of white space into one space (a no-break space aside), so two spaces, or any
    # other white space, would print other than signed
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


def reference(signature_id) -> str:
    """The note's reference, "DS-" and five characters of Crockford's base32 from the first 25 bits of its id."""
    if not isinstance(signature_id, uuid.UUID):
        raise NotPrintable('the signature has no id')
    bits = signature_id.int >> (128 - 25)
    return 'DS-' + ''.join(_REFERENCE_ALPHABET[(bits >> shift) & 31] for shift in (20, 15, 10, 5, 0))


def download_name(document: NoteDocument, fmt: str) -> str:
    """The generic name a signed note's file carries: "QuillMD-note-DS-7Q2K9-v1.pdf" (or .docx). It names the note's
    reference and version only, never the patient, the doctor or a date."""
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


def _line(raw, part: str) -> Line:
    raw = _mapping(raw, part)
    key, label, text = raw.get('key'), raw.get('label'), raw.get('text')
    if not isinstance(key, str):
        raise NotPrintable(f'{part} has no key')
    _printable(label, f'{part} label')
    _printable(text, f'{part} text')
    return Line(key=key, label=label, text=text, printed=_printable(printed_line(label, text), part))


def _identity(raw) -> tuple:
    lines = tuple(_line(item, 'an identity line') for item in _sequence(raw, 'the identity lines'))
    if tuple(line.key for line in lines) != IDENTITY_KEYS:
        raise NotPrintable('the identity lines are not the patient and the date of birth, in that order')
    return lines


def _header(raw) -> tuple:
    lines = tuple(_line(item, 'a header line') for item in _sequence(raw, 'the header lines'))
    keys = [line.key for line in lines]
    if any(key not in HEADER_KEYS for key in keys) or len(set(keys)) != len(keys):
        raise NotPrintable('a header line is not one of the header lines, or is given twice')
    if any(key not in keys for key in REQUIRED_HEADER_KEYS):
        raise NotPrintable('the date of service or the clinician line is missing')
    return lines


def _whole(section: Section) -> Section:
    """``section`` when every rendering can print it: one text per column in each row, every string it prints
    printable (each row's one line included), and something to print."""
    if not section.rows and not section.items:
        raise NotPrintable('a section holds nothing')
    if section.heading != '':
        _printable(section.heading, 'a section heading')
    for title in section.columns:
        _printable(title, 'a column title')
    for row in section.rows:
        if not isinstance(row, tuple) or len(row) != len(section.columns):
            raise NotPrintable("a table's row is not one cell per column")
        for cell in row:
            if cell != '':
                _printable(cell, 'a cell')
        _printable(printed_row(section.columns, row), 'a row')
    for item in section.items:
        _printable(item, 'a paragraph')
    return section


def _section(raw) -> Section:
    raw = _mapping(raw, 'a section')
    title = raw.get('title')
    if not isinstance(title, str):
        raise NotPrintable('a section has no title')
    return _whole(Section(
        heading=capitals(title), numbered=raw.get('numbered') is True,
        columns=tuple(_sequence(raw.get('columns'), "a table's columns")),
        rows=tuple(tuple(_sequence(row, "a table's row")) for row in _sequence(raw.get('rows'), "a table's rows")),
        items=tuple(_sequence(raw.get('items'), "a section's paragraphs"))))


def _name_to_print(signature) -> str:
    """The PrintName row's name, by the rules on its stored form (the name's route and compose.name_problem hold them
    first; this refuses again rather than print a name they would refuse)."""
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


def _signing(signed_at, zone) -> tuple:
    """(the signature line's time, the date) of ``signed_at`` in ``zone``, from printzone alone: "9:30 PM PST" and
    "14 Jan 2027". ZoneUnavailable when the zone cannot be loaded; a naive time is refused."""
    if not isinstance(signed_at, datetime) or signed_at.tzinfo is None or signed_at.utcoffset() is None:
        raise NotPrintable('the signing time is not an aware time')
    day = printzone.day(signed_at, zone)
    stamp = printzone.stamp(signed_at, zone)
    if not stamp.startswith(day + ', '):
        raise NotPrintable('the print zone gave a time this document cannot read')
    return stamp[len(day) + 2:], day


def signature_line(name: str, signed_at: datetime, zone: str) -> str:
    """"Electronically signed by <name> on 14 Jan 2027 at 9:30 PM PST": the line the coder looks for, its time in ``zone``
    and named."""
    time_text, day = _signing(signed_at, zone)
    return f'Electronically signed by {name} on {day} at {time_text}'


def day_in(text: str) -> str:
    """The day that the signature line at the end of the signed ``text`` names; '' where it has none."""
    line = re.search(r'\nElectronically signed by .* on (\d{1,2} [A-Z][a-z]{2} \d{4}) at [^\n]*\Z', text)
    return line[1] if line else ''


def parts(composition) -> tuple:
    """(title, identity lines, header lines, sections) of ``composition``, each checked as build checks it, with nothing
    of a signature: what the review page's text (note_text.shown) prints and build starts from."""
    composition = _mapping(composition, 'the composition')
    title = _printable(composition.get('title'), 'the title')
    sections = tuple(_section(raw) for raw in _sequence(composition.get('sections'), 'the sections'))
    if not sections:
        raise NotPrintable('the note has no section')
    return title, _identity(composition.get('identity')), _header(composition.get('header')), sections


def build(composition, signature) -> NoteDocument:
    """The note document of ``composition`` signed as ``signature`` (the module says what each holds)."""
    title, identity, header, sections = parts(composition)
    dictation = getattr(signature, 'dictation', None)
    workspace = getattr(dictation, 'workspace', None)
    letterhead = _printable(getattr(workspace, 'name', None), 'the letterhead')
    details = tuple(_printable(line, "the letterhead's details")
                    for line in details_lines(getattr(signature, 'practice_details', None)))
    synthetic = getattr(workspace, 'synthetic_only', None)
    if not isinstance(synthetic, bool):
        raise NotPrintable("the practice's synthetic mark is not known")
    name = _name_to_print(signature)
    clinician = next(line for line in header if line.key == 'clinician')
    if clinician.text != name:
        raise NotPrintable('the clinician line is not the name to print')
    signed_at, zone = getattr(signature, 'signed_at', None), getattr(dictation, 'time_zone', None)
    line = _printable(signature_line(name, signed_at, zone), 'the signature line')
    _, day = _signing(signed_at, zone)
    service = next(line_ for line_ in header if line_.key == 'date_of_service')
    running = (_printable(SEPARATOR.join(item.printed for item in identity), 'the running header'),
               _printable(SEPARATOR.join((title, service.printed)), 'the running header'))
    return NoteDocument(version=VERSION, letterhead=letterhead, title=title, identity=identity, header=header,
                        sections=sections, signature_line=line, signed_day=day, signed_at=signed_at, zone=zone,
                        reference=reference(getattr(signature, 'pk', None)), note_version=NOTE_VERSION,
                        synthetic=synthetic, running_header=running, details=details)


def _strings(document: NoteDocument):
    """Every string ``document`` prints but its sections' (_whole)."""
    yield document.letterhead
    yield from document.details
    yield document.title
    for line in document.identity + document.header:
        yield line.label
        yield line.text
        yield line.printed
    yield document.signature_line
    yield document.signed_day
    yield from document.running_header


def verified(document) -> NoteDocument:
    """``document`` checked again before a renderer draws it: build's own type, version and shape, every string still
    printable, and its signature line and date given again by its zone now (so with the zone unavailable no renderer
    returns bytes, and a document whose times were made otherwise is refused)."""
    if not isinstance(document, NoteDocument) or document.version != VERSION:
        raise NotPrintable('not a note document of this version')
    if tuple(line.key for line in document.identity) != IDENTITY_KEYS or not document.sections:
        raise NotPrintable('the note document is not whole')
    for section in document.sections:
        _whole(section)
    for text in _strings(document):
        _printable(text, 'a line of the note document')
    time_text, day = _signing(document.signed_at, document.zone)
    if day != document.signed_day or not document.signature_line.endswith(f' on {day} at {time_text}'):
        raise NotPrintable("the note document's time is not its zone's")
    return document
