"""Importers for public CMS reference files (ARCHITECTURE 5.5).

Only code-keyed facts are stored; descriptor text is never read into a row - no CPT descriptor, and no HCPCS code's.
The one text kept is CMS's own long descriptor of a HCPCS Level II modifier - its definition (release 3.2, D499 and
D503 (2): public CMS data, never AMA content), never its short descriptor, an abbreviation (refutation round 2, F-r2-0-1
and F-r2-1-0) -, and a file holding a modifier of CPT's shape - one that begins with a digit - is refused whole, so no
CPT modifier's definition is ever stored.
The archive is read once and its sha256 must equal the expected value before
it is opened, so the bytes that were verified are the bytes that are parsed.
Any row that does not match the expected layout refuses the whole import.

Release 3.2 (D503) adds two kinds, read only by studio.reference.cms_facts for the second check's facts block:
- HCPCS_MODIFIERS: the modifier records of a quarter's Alpha-Numeric HCPCS file (HCPC<year>_<Mon>_ANWEB*.txt, record
  layout HCPC<year>_recordlayout.txt: record id 7 is a modifier's first line, 8 its next lines), one row per modifier
  with its long descriptor, the date it was added and its termination date, as the file states them;
- PTP: a quarter's NCCI practitioner procedure-to-procedure edit files (the version's parts, each a zip of its own,
  each file named by CMS with the version the source is declared as, read as one source whose sha256 is that of a
  manifest naming each part and its sha256), one row per column 1 code
  holding, for each column 2 code, every edit row of the pair as the file states it - its effective and deletion dates
  and its modifier indicator, the rows deleted before the quarter among them (the file's history: refutation round 1,
  F-r1-1-0) - and one row holding the modifier indicator legend as the file's header states it.
  CMS serves these files only through the AMA's End User Point and Click Agreement, which nobody has accepted for CPT
  Studio (D503's record), so their layout is read from CMS's public description of it - the FAQ's columns: column 1,
  column 2, the effective date, the deletion date (column E) and the modifier indicator (column F) - and from the
  public quarterly changes file's header (its legend cell); the parser refuses any other header, so a real file that
  differs is refused, never read wrongly.
"""
from __future__ import annotations

import csv
import hashlib
import io
import re
import zipfile
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Callable, Optional

from django.db import transaction
from django.utils import timezone

from studio.models import ReferenceCodeFact, ReferenceSource
from studio.reference.store import MUE, PFS

PUBLISHER = 'Centers for Medicare & Medicaid Services (CMS)'
# A statement of fact, never a claim of permission (owner, 2026-11-01; HARNESS.md 11.6): no AMA licence is held, and
# whether CPT Studio's use of CPT content needs one is the owner's open decision (D4), not something this note settles.
LICENSE_NOTE = ('CPT codes are copyright the American Medical Association; descriptors are not imported or displayed. '
                'CPT Studio holds no AMA licence; whether its use of CPT content needs one is an open owner decision.')
# Release 3.2 (D503): the two kinds the second check's facts read beside the MUE table (studio.reference.cms_facts)
PTP = 'cms-ptp-practitioner'
HCPCS_MODIFIERS = 'cms-hcpcs-modifiers'
SCOPE_NOTES = {
    PFS: 'Medicare Physician Fee Schedule indicators (not a CPT edition; not payer-specific)',
    MUE: 'Medicare NCCI practitioner MUE values (units per day; not every payer)',
    PTP: ('Medicare NCCI practitioner procedure-to-procedure edits: column 1 and column 2 codes, effective and '
          'deletion dates, modifier indicator (not every payer)'),
    HCPCS_MODIFIERS: ('HCPCS Level II modifiers and their CMS long descriptors (no HCPCS code descriptor and no CPT '
                      'modifier is imported)'),
}
# Statements of fact, as LICENSE_NOTE is, for the two kinds whose files differ from it
LICENSE_NOTES = {
    PTP: (LICENSE_NOTE + ' CMS serves the PTP edit files only through the AMA\'s End User Point and Click Agreement; '
          'whether to accept it is the owner\'s decision.'),
    HCPCS_MODIFIERS: ('HCPCS Level II modifiers and their descriptors are CMS public use data (the HCPCS quarterly '
                      'update); no CPT code, descriptor or modifier is imported.'),
}
MAX_ARCHIVE_BYTES = 128 * 1024 * 1024
MAX_MEMBER_BYTES = 64 * 1024 * 1024
HEADER_SEARCH_ROWS = 40
MONTHS = ('JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC')

CODE = re.compile(r'[0-9A-Z]{5}')
MODIFIER = re.compile(r'(?:[0-9A-Z]{2})?')
SHA256 = re.compile(r'[0-9a-f]{64}')
RELEASE = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]{0,38}')

PFS_MEMBER = re.compile(r'PPRRVU(?P<year>[0-9]{4})_(?P<month>[A-Za-z]{3})_nonQPP\.csv', re.IGNORECASE)
# fact name -> (column header: the last two header rows joined, pattern for the cell)
PFS_COLUMNS = {
    'status': ('STATUS CODE', re.compile(r'[A-Z]')),
    'global_days': ('GLOB DAYS', re.compile(r'[0-9]{3}|[A-Z]{3}')),
    'mult_proc': ('MULT PROC', re.compile(r'[0-9]')),
    'endo_base': ('ENDO BASE', re.compile(r'(?:[0-9A-Z]{5})?')),
    'pctc': ('PCTC IND', re.compile(r'[0-9]')),
}

MUE_MEMBER = re.compile(
    r'MCR_MUE_PractitionerServices_Eff_(?P<month>[0-9]{2})-(?P<day>[0-9]{2})-(?P<year>[0-9]{4})\.csv', re.IGNORECASE)
# column -> header with all whitespace removed, upper-cased ('HCPCS/\nCPT Code' -> 'HCPCS/CPTCODE')
MUE_COLUMNS = {'code': 'HCPCS/CPTCODE', 'value': 'PRACTITIONERSERVICESMUEVALUES',
               'mai': 'MUEADJUDICATIONINDICATOR', 'rationale': 'MUERATIONALE'}
MAI = re.compile(r'([1-3])\s+(\S.*)', re.DOTALL)
UNITS = re.compile(r'[0-9]{1,6}')

# Release 3.2 (D503): the Alpha-Numeric HCPCS file - 'HCPC2026_JAN_ANWEB_01122026.txt', 'HCPC2026_APR_ANWEB.txt' - and
# its record layout (HCPC<year>_recordlayout.txt): 320 positions, the July and October 2026 files with each record's
# trailing blanks cut. A modifier's records: positions 1-3 blank, 4-5 the modifier, 6-10 a sequence number, 11 the
# record id (7 its first line, 8 each next line, which carries no detail), 12-91 the long descriptor, its first line
# also 92-119 its short descriptor (field 8, never read), 269-276 the date it was added and 285-292 its termination date
# (YYYYMMDD; blank: none).
HCPCS_MEMBER = re.compile(r'HCPC(?P<year>[0-9]{4})_(?P<month>[A-Za-z]{3})_ANWEB(?:_[0-9]{8})?\.txt', re.IGNORECASE)
HCPCS_RECORD = 320
HCPCS_FIRST, HCPCS_NEXT = '7', '8'
HCPCS_SEQUENCE = re.compile(r'[0-9]{5}')
# A Level II modifier begins with a letter. CPT's modifiers (Level I) are two digits, and CPT's Category II modifiers a
# digit and a letter: AMA content either way, so a file holding a modifier that does not begin with a letter is refused
# whole (D503: never a CPT modifier's definition).
LEVEL_II_MODIFIER = re.compile(r'[A-Z][0-9A-Z]')
HCPCS_TEXT = re.compile(r'[\x20-\x7e]*')  # what a modifier's record may hold: printable ASCII, no control character
YYYYMMDD = re.compile(r'[0-9]{8}')

# Release 3.2 (D503): a quarter's NCCI practitioner PTP edit files - one text member per part (the version's own name,
# 'ccipra', the version and the part: 'ccipra-v323r0-f1.txt', as CMS's page names each part's zip), tab-separated, its
# header row naming 'Column 1' and 'Column 2' first, then the effective date, the deletion date ('*=no data') and the
# modifier indicator, whose header cell states the legend; any other column (the 1996 mark, the rationale) is not read.
# Read from CMS's public description, never from the files themselves (module docstring): a header that differs
# refuses the import, and so does a part whose name gives no version or another than the declared release (refutation
# round 2, F-r2-1-1) - a member named otherwise is refused, never read.
PTP_MEMBER = re.compile(r'[^/]*ccipra-(?P<version>v[0-9]+r[0-9]+)-[^/]*\.txt', re.IGNORECASE)
PTP_PARTS = 8  # a version's parts, at most (CMS publishes four)
PTP_EFFECTIVE, PTP_DELETION, PTP_MODIFIER = 'EFFECTIVE DATE', 'DELETION DATE', 'MODIFIER'
# the legend's words, whitespace and the space CMS writes after a sign aside ('1= allowed' in the changes file)
PTP_LEGEND = re.compile(r'0 ?= ?not allowed 1 ?= ?allowed 9 ?= ?not applicable', re.IGNORECASE)
PTP_INDICATORS = ('0', '1', '9')
PTP_NO_DATE = ('', '*')  # a deletion date the file gives as none ('*=no data')
# the row that keeps the file's own legend: a key no code can have (a code is five letters or digits)
PTP_LEGEND_ROW = '#legend'


class ReferenceImportError(Exception):
    """The file or its declared metadata cannot be imported; nothing was written."""


@dataclass(frozen=True)
class ParsedTable:
    member: str
    rows: tuple[tuple[str, str, dict], ...]  # (code, modifier, facts)


@dataclass(frozen=True)
class Declared:
    kind: str
    key: str
    sha256: str
    release: str
    url: str
    effective_start: date
    effective_end: date
    retrieved_at: datetime


def source_key(kind: str, release: str) -> str:
    """'cms-pfs' + 'RVU26D' -> 'cms-pfs-rvu26d'; '2026-Q4' -> '...-2026q4'."""
    if not isinstance(release, str) or not RELEASE.fullmatch(release):
        raise ReferenceImportError(f'Release {release!r} must be 1-39 letters, digits, dots, dashes or underscores.')
    return f'{kind}-{re.sub(r"[^a-z0-9]", "", release.lower())}'


# --- shared reading ---------------------------------------------------------------

def _read_verified(zip_path, expected_sha256: str) -> bytes:
    path = Path(zip_path)
    if not path.is_file():
        raise ReferenceImportError(f'{path} is not a readable file.')
    with path.open('rb') as handle:
        data = handle.read(MAX_ARCHIVE_BYTES + 1)
    if len(data) > MAX_ARCHIVE_BYTES:
        raise ReferenceImportError(f'{path.name} is larger than {MAX_ARCHIVE_BYTES} bytes.')
    actual = hashlib.sha256(data).hexdigest()
    if actual != expected_sha256:
        raise ReferenceImportError(f'{path.name} has sha256 {actual}, not the expected {expected_sha256}; refused.')
    return data


def _member_text(data: bytes, pattern: re.Pattern, description: str) -> tuple[str, str]:
    """(member name, decoded text) of the one member matching ``pattern``."""
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as exc:
        raise ReferenceImportError(f'Not a valid zip archive: {exc}') from exc
    with archive:
        names = [info for info in archive.infolist() if pattern.fullmatch(info.filename)]
        if len(names) != 1:
            found = ', '.join(info.filename for info in names) or 'none'
            raise ReferenceImportError(f'Expected exactly one {description} in the archive; found {found}.')
        info = names[0]
        if info.file_size > MAX_MEMBER_BYTES:
            raise ReferenceImportError(f'{info.filename} is larger than {MAX_MEMBER_BYTES} bytes.')
        try:
            with archive.open(info) as handle:
                raw = handle.read(MAX_MEMBER_BYTES + 1)
        except (zipfile.BadZipFile, RuntimeError, OSError) as exc:
            raise ReferenceImportError(f'{info.filename} could not be read: {exc}') from exc
    if len(raw) > MAX_MEMBER_BYTES:
        raise ReferenceImportError(f'{info.filename} is larger than {MAX_MEMBER_BYTES} bytes.')
    # CMS publishes these tables as ISO-8859-1.
    return info.filename, raw.removeprefix(b'\xef\xbb\xbf').decode('iso-8859-1')


def _rows(text: str, member: str) -> list[list[str]]:
    try:
        return list(csv.reader(io.StringIO(text, newline=''), strict=True))
    except csv.Error as exc:
        raise ReferenceImportError(f'{member} is not valid CSV: {exc}') from exc


def _squeeze(cell: str) -> str:
    return ' '.join(cell.split()).upper()


def _column_index(names: list[str], wanted: str, member: str) -> int:
    hits = [index for index, name in enumerate(names) if name == wanted]
    if len(hits) != 1:
        raise ReferenceImportError(f'{member}: expected one column {wanted!r}, found {len(hits)}.')
    return hits[0]


def _cell(row: list[str], index: int) -> str:
    return row[index].strip()


def _refuse_row(member: str, number: int, problem: str):
    raise ReferenceImportError(f'{member} row {number}: {problem}; nothing was imported.')


# --- CMS PFS relative value file (PPRRVU, non-QPP) ------------------------------------

def parse_pfs(data: bytes, effective_start: date) -> ParsedTable:
    member, text = _member_text(data, PFS_MEMBER, 'PPRRVU<year>_<Mon>_nonQPP.csv table')
    match = PFS_MEMBER.fullmatch(member)
    month = match['month'].upper()
    if (int(match['year']), MONTHS.index(month) + 1 if month in MONTHS else 0) != (effective_start.year,
                                                                                    effective_start.month):
        raise ReferenceImportError(f'{member} is the {match["month"]} {match["year"]} release; the declared effective '
                                   f'start {effective_start.isoformat()} is not in that month.')
    rows = _rows(text, member)
    header = next((i for i, row in enumerate(rows[:HEADER_SEARCH_ROWS])
                   if len(row) > 1 and _squeeze(row[0]) == 'HCPCS' and _squeeze(row[1]) == 'MOD'), None)
    if not header:
        raise ReferenceImportError(f'{member}: no two-row header block ending in HCPCS / MOD was found in the first '
                                   f'{HEADER_SEARCH_ROWS} rows.')
    above = rows[header - 1] + [''] * (len(rows[header]) - len(rows[header - 1]))
    names = [_squeeze(f'{upper} {lower}') for upper, lower in zip(above, rows[header])]
    columns = {fact: _column_index(names, name, member) for fact, (name, _) in PFS_COLUMNS.items()}
    width = len(rows[header])
    parsed, seen = [], set()
    for number, row in enumerate(rows[header + 1:], start=header + 2):
        if not any(cell.strip() for cell in row):
            continue
        if len(row) != width:
            _refuse_row(member, number, f'{len(row)} cells where the header has {width}')
        code, modifier = _cell(row, 0), _cell(row, 1)
        if not CODE.fullmatch(code):
            _refuse_row(member, number, f'code {code!r} is not five letters or digits')
        if not MODIFIER.fullmatch(modifier):
            _refuse_row(member, number, f'modifier {modifier!r} is not two letters or digits')
        if (code, modifier) in seen:
            _refuse_row(member, number, f'{code} {modifier or "(no modifier)"} appears twice')
        seen.add((code, modifier))
        facts = {}
        for fact, (name, pattern) in PFS_COLUMNS.items():
            value = _cell(row, columns[fact])
            if not pattern.fullmatch(value):
                _refuse_row(member, number, f'{name} value {value!r} is not in the expected format')
            facts[fact] = value or None
        parsed.append((code, modifier, facts))
    if not parsed:
        raise ReferenceImportError(f'{member} has no data rows.')
    return ParsedTable(member=member, rows=tuple(parsed))


# --- CMS NCCI practitioner services MUE table -----------------------------------------

def parse_mue(data: bytes, effective_start: date) -> ParsedTable:
    member, text = _member_text(data, MUE_MEMBER, 'MCR_MUE_PractitionerServices_Eff_<MM-DD-YYYY>.csv table')
    match = MUE_MEMBER.fullmatch(member)
    try:
        stated = date(int(match['year']), int(match['month']), int(match['day']))
    except ValueError as exc:
        raise ReferenceImportError(f'{member} does not name a valid effective date.') from exc
    if stated != effective_start:
        raise ReferenceImportError(f'{member} is effective {stated.isoformat()}; the declared effective start is '
                                   f'{effective_start.isoformat()}.')
    rows = _rows(text, member)
    wanted = set(MUE_COLUMNS.values())
    header = next((i for i, row in enumerate(rows[:HEADER_SEARCH_ROWS])
                   if wanted <= {''.join(cell.split()).upper() for cell in row}), None)
    if header is None:
        raise ReferenceImportError(f'{member}: the MUE header row was not found in the first '
                                   f'{HEADER_SEARCH_ROWS} rows.')
    names = [''.join(cell.split()).upper() for cell in rows[header]]
    columns = {field: _column_index(names, name, member) for field, name in MUE_COLUMNS.items()}
    width = len(rows[header])
    parsed, seen, labels = [], set(), {}
    for number, row in enumerate(rows[header + 1:], start=header + 2):
        if not any(cell.strip() for cell in row):
            continue
        if len(row) != width:
            _refuse_row(member, number, f'{len(row)} cells where the header has {width}')
        code = _cell(row, columns['code'])
        if not CODE.fullmatch(code):
            _refuse_row(member, number, f'code {code!r} is not five letters or digits')
        if code in seen:
            _refuse_row(member, number, f'{code} appears twice')
        seen.add(code)
        value = _cell(row, columns['value'])
        if not UNITS.fullmatch(value):
            _refuse_row(member, number, f'MUE value {value!r} is not a whole number of units')
        indicator = MAI.fullmatch(_cell(row, columns['mai']))
        if indicator is None:
            _refuse_row(member, number,
                        f'adjudication indicator {_cell(row, columns["mai"])!r} is not "<1|2|3> <label>"')
        digit, label = int(indicator[1]), ' '.join(indicator[2].split())
        if labels.setdefault(digit, label) != label:
            _refuse_row(member, number, f'indicator {digit} is labelled {label!r} here and {labels[digit]!r} earlier')
        facts = {'value': int(value), 'mai': {'indicator': digit, 'label': label},
                 'rationale': ' '.join(_cell(row, columns['rationale']).split())}
        parsed.append((code, '', facts))
    if not parsed:
        raise ReferenceImportError(f'{member} has no data rows.')
    return ParsedTable(member=member, rows=tuple(parsed))


def _calendar_date(value: str, member: str, number: int, name: str) -> Optional[date]:
    """A YYYYMMDD field as a date; None when it is blank; the whole import refused when it is no calendar date."""
    value = value.strip()
    if not value:
        return None
    if not YYYYMMDD.fullmatch(value):
        _refuse_row(member, number, f'{name} {value!r} is not a YYYYMMDD date')
    try:
        return date(int(value[:4]), int(value[4:6]), int(value[6:]))
    except ValueError:
        _refuse_row(member, number, f'{name} {value!r} is not a calendar date')


# --- CMS Alpha-Numeric HCPCS file: its Level II modifiers (release 3.2, D503) ------------

def parse_hcpcs_modifiers(data: bytes, effective_start: date) -> ParsedTable:
    """The modifier records of a quarter's Alpha-Numeric HCPCS file (HCPCS_MEMBER, the record layout above): one row
    per modifier, keyed by the modifier as the file writes it, holding its long descriptor - its lines' text joined,
    each run of white space one space -, the date it was added and its termination date (ISO; None for none), as the
    file states them. No other record is read: no HCPCS code, no code's descriptor, no short descriptor, no pricing.

    The long descriptor is the modifier's definition, the fact D503 (2) names. The short descriptor (the layout's field
    8, "28 characters or less") is CMS's abbreviation of it, and an abbreviation can drop the very condition that tells
    a right modifier from a wrong one (XU's "non-overlapping", AS's non-physician assistant, KX's medical policy) or
    name a payment effect where the definition names that condition (G7's): refutation round 1 kept it (F-r1-0-1), and
    refutation round 2 took it back (F-r2-0-1, F-r2-1-0). The long descriptor is read the same way for every modifier,
    whatever its words - one that speaks of payment, liability or billing as part of its definition, as TC's and GA's
    do, is kept as CMS wrote it (refutation round 1's F-r1-0-1, a residual recorded for the lead) -, so nothing chooses
    among definitions or cuts one by its words or by modifier (D497, D358).

    Refused whole: a file whose name's month is not the declared start's; a modifier that does not begin with a letter
    (CPT's shape: LEVEL_II_MODIFIER); a modifier's record out of its layout - longer than the record, a character that
    is not printable ASCII, a sequence number that is not five digits, a next line before its first line or of another
    modifier, a next line with detail, a modifier written twice, no added date, a date that is no calendar date -; a
    record with no HCPCS code that is not a modifier's; two lines of a descriptor that meet with no space on either side
    (where they join cannot be told); a modifier with no descriptor; and a file with no modifier."""
    member, text = _member_text(data, HCPCS_MEMBER, 'HCPC<year>_<Mon>_ANWEB[_<MMDDYYYY>].txt file')
    match = HCPCS_MEMBER.fullmatch(member)
    month = match['month'].upper()
    if (int(match['year']), MONTHS.index(month) + 1 if month in MONTHS else 0) != (effective_start.year,
                                                                                    effective_start.month):
        raise ReferenceImportError(f'{member} is the {match["month"]} {match["year"]} file; the declared effective '
                                   f'start {effective_start.isoformat()} is not in that month.')
    records, current = {}, None
    for number, line in enumerate(text.split('\r\n'), start=1):
        if '\r' in line or '\n' in line:
            _refuse_row(member, number, 'a line ends otherwise than with CR LF')
        if not line.strip():
            current = None
            continue
        if line[:3] != '   ':  # a HCPCS code's record (its code in positions 1-5): never read
            current = None
            continue
        if len(line) > HCPCS_RECORD:
            _refuse_row(member, number, f'{len(line)} positions where the record has {HCPCS_RECORD}')
        if not HCPCS_TEXT.fullmatch(line):
            _refuse_row(member, number, 'a character that is not printable ASCII')
        if len(line) < 11 or line[10] not in (HCPCS_FIRST, HCPCS_NEXT):
            _refuse_row(member, number, 'a record with no HCPCS code that is not a modifier record (record id 7 or 8)')
        modifier = line[3:5]
        if not LEVEL_II_MODIFIER.fullmatch(modifier):
            _refuse_row(member, number, f'modifier {modifier!r} is not a Level II modifier (a letter first); a '
                                        "modifier of CPT's shape refuses the whole file")
        if not HCPCS_SEQUENCE.fullmatch(line[5:10]):
            _refuse_row(member, number, f'sequence number {line[5:10]!r} is not five digits')
        if line[10] == HCPCS_FIRST:
            if modifier in records:
                _refuse_row(member, number, f'modifier {modifier} appears twice')
            record = line.ljust(HCPCS_RECORD)
            added = _calendar_date(record[268:276], member, number, 'added date')
            if added is None:
                _refuse_row(member, number, f'modifier {modifier} has no added date')
            records[modifier] = {'number': number, 'chunks': [line[11:91]], 'added': added,
                                 'terminated': _calendar_date(record[284:292], member, number, 'termination date')}
            current = modifier
        else:
            if current != modifier:
                _refuse_row(member, number, f'a next line of modifier {modifier} that does not follow its first line')
            if line[91:].strip():
                _refuse_row(member, number, f'a next line of modifier {modifier} carries detail')
            records[modifier]['chunks'].append(line[11:91])
    rows = []
    for modifier, record in records.items():
        chunks = record['chunks']
        if any(len(left) == 80 and left[-1] != ' ' and right[:1] not in ('', ' ')
               for left, right in zip(chunks, chunks[1:])):
            _refuse_row(member, record['number'], f'two lines of modifier {modifier}\'s descriptor meet with no space')
        descriptor = ' '.join(' '.join(chunks).split())
        if not descriptor:
            _refuse_row(member, record['number'], f'modifier {modifier} has no descriptor')
        terminated = record['terminated']
        rows.append((modifier, '', {'descriptor': descriptor, 'added': record['added'].isoformat(),
                                    'terminated': terminated.isoformat() if terminated else None}))
    if not rows:
        raise ReferenceImportError(f'{member} holds no modifier record.')
    return ParsedTable(member=member, rows=tuple(rows))


# --- CMS NCCI practitioner procedure-to-procedure edits (release 3.2, D503) ---------------

def _named_column(names: list[str], name: str, member: str) -> int:
    """The one column whose squeezed header is ``name`` or begins with it and a space (a header that goes on to state
    its legend: 'DELETION DATE *=NO DATA', 'MODIFIER INDICATOR 0=NOT ALLOWED ...')."""
    hits = [index for index, found in enumerate(names) if found == name or found.startswith(f'{name} ')]
    if len(hits) != 1:
        raise ReferenceImportError(f'{member}: expected one column headed {name!r}, found {len(hits)}.')
    return hits[0]


def parse_ptp_part(data: bytes, effective_start: date, effective_end: date, release: str) -> tuple[str, str, list]:
    """One part of a quarter's PTP edit files: (its member, the modifier indicator legend as its header cell states it -
    the words after 'Modifier' (and 'Indicator'), each run of white space one space -, and every edit row that was in
    effect on some day up to effective_end as (column 1, column 2, effective date, deletion date or None, indicator as
    written)). An edit is in effect from its effective date up to, and not on, its deletion date (CMS's FAQ: an active
    edit has an effective date and no deletion date). The file is the edits' history as well as the quarter's edits
    (CMS's FAQ: its "effective dates and deletion dates ... include historical information"; refutation round 1,
    F-r1-1-0), so a row deleted before the window's first day is kept, its dates applied when it is read, and the newest
    version answers every earlier date of service (studio.reference.cms_facts); a row effective after the window's last
    day, or deleted on or before the day it began (never in effect: CMS deletes an edit back to its first day that
    way, with indicator 9), is not kept.

    Refused whole, before its rows are read: a member whose name gives another CMS version than ``release`` (the
    version the source is declared as; compared without regard to case) - a superseded quarter's file declared as the
    newest, or one part of another version among the parts, would otherwise be read under the declared release, the
    version a round's block names and the one newest_ptp reads for every date up to its window's end (refutation round
    2, F-r2-1-1). Refused whole too: no header row naming 'Column 1' and 'Column 2' first; not exactly one effective
    date, deletion date and modifier column; a legend that is not 0, 1 and 9 as PTP_LEGEND reads them; a row of another
    width; a code that is not five letters or digits; an effective date missing or no calendar date; a deletion date
    neither '*', blank nor a calendar date; an indicator that is not 0, 1 or 9; and a part with no data row."""
    member, text = _member_text(data, PTP_MEMBER,
                                "NCCI practitioner PTP edit file (a .txt named 'ccipra-<version>-<part>')")
    version = PTP_MEMBER.fullmatch(member)['version']
    if version.lower() != release.lower():
        raise ReferenceImportError(f'{member} is CMS version {version}, not the declared release {release}; '
                                   'nothing was imported.')
    try:
        rows = list(csv.reader(io.StringIO(text, newline=''), delimiter='\t', strict=True))
    except csv.Error as exc:
        raise ReferenceImportError(f'{member} is not valid tab-separated text: {exc}') from exc
    header = next((i for i, row in enumerate(rows[:HEADER_SEARCH_ROWS])
                   if len(row) > 1 and _squeeze(row[0]) == 'COLUMN 1' and _squeeze(row[1]) == 'COLUMN 2'), None)
    if header is None:
        raise ReferenceImportError(f"{member}: no header row naming 'Column 1' and 'Column 2' was found in the first "
                                   f'{HEADER_SEARCH_ROWS} rows.')
    names = [_squeeze(cell) for cell in rows[header]]
    for name in ('COLUMN 1', 'COLUMN 2'):
        _column_index(names, name, member)
    effective = _column_index(names, PTP_EFFECTIVE, member)
    deletion = _named_column(names, PTP_DELETION, member)
    indicator_column = _named_column(names, PTP_MODIFIER, member)
    words = rows[header][indicator_column].split()
    words = words[1:]  # 'Modifier'
    if words[:1] and words[0].upper() == 'INDICATOR':
        words = words[1:]
    legend = ' '.join(words)
    if not PTP_LEGEND.fullmatch(legend):
        raise ReferenceImportError(f'{member}: the modifier column states the legend {legend!r}, not 0, 1 and 9 as '
                                   'expected; nothing was imported.')
    width, kept, read = len(rows[header]), [], 0
    for number, row in enumerate(rows[header + 1:], start=header + 2):
        if not any(cell.strip() for cell in row):
            continue
        if len(row) != width:
            _refuse_row(member, number, f'{len(row)} cells where the header has {width}')
        first, second = _cell(row, 0), _cell(row, 1)
        for code in (first, second):
            if not CODE.fullmatch(code):
                _refuse_row(member, number, f'code {code!r} is not five letters or digits')
        start = _calendar_date(_cell(row, effective), member, number, 'effective date')
        if start is None:
            _refuse_row(member, number, 'no effective date')
        written = _cell(row, deletion)
        end = None if written in PTP_NO_DATE else _calendar_date(written, member, number, 'deletion date')
        indicator = _cell(row, indicator_column)
        if indicator not in PTP_INDICATORS:
            _refuse_row(member, number, f'modifier indicator {indicator!r} is not 0, 1 or 9')
        read += 1
        if start <= effective_end and (end is None or end > start):
            kept.append((first, second, start, end, indicator))
    if not read:
        raise ReferenceImportError(f'{member} has no data rows.')
    return member, legend, kept


def parse_ptp(parts: list, effective_start: date, effective_end: date, release: str) -> ParsedTable:
    """A quarter's PTP edit files read as one table (parse_ptp_part on each part, every part's member the ``release``
    version's own file): one row per column 1 code, holding
    {column 2 code: [[effective date, deletion date or None, indicator], ...]} - every kept row of the pair, oldest
    first, none merged or dropped - and the PTP_LEGEND_ROW row, {'legend': the legend the parts' headers state}.
    Refused whole: parts stating different legends, one member read twice, and an edit row written twice."""
    members, legends, edits, seen = [], set(), {}, set()
    for data in parts:
        member, legend, kept = parse_ptp_part(data, effective_start, effective_end, release)
        if member in members:
            raise ReferenceImportError(f'{member} is in two of the parts given.')
        members.append(member)
        legends.add(legend)
        for first, second, start, end, indicator in kept:
            if (first, second, start, end, indicator) in seen:
                raise ReferenceImportError(f'{member}: the edit {first}/{second} effective {start.isoformat()} '
                                           'appears twice; nothing was imported.')
            seen.add((first, second, start, end, indicator))
            edits.setdefault(first, {}).setdefault(second, []).append(
                [start.isoformat(), end.isoformat() if end else None, indicator])
    if len(legends) != 1:
        raise ReferenceImportError(f'The parts state different modifier legends: {sorted(legends)}.')
    rows = [(first, '', {second: sorted(found, key=lambda edit: (edit[0], edit[1] or '9999-12-31', edit[2]))
                         for second, found in sorted(seconds.items())})
            for first, seconds in sorted(edits.items())]
    rows.append((PTP_LEGEND_ROW, '', {'legend': legends.pop()}))
    return ParsedTable(member=', '.join(members), rows=tuple(rows))


# --- import -----------------------------------------------------------------------

def _declare(kind, expected_sha256, release, url, effective_start, effective_end, retrieved_at) -> Declared:
    sha = expected_sha256.strip().lower() if isinstance(expected_sha256, str) else ''
    if not SHA256.fullmatch(sha):
        raise ReferenceImportError('The expected sha256 must be 64 hexadecimal characters.')
    if not (isinstance(url, str) and url.startswith('https://') and len(url) <= 400
            and not any(c.isspace() for c in url)):
        raise ReferenceImportError('The source URL must be an https:// URL of at most 400 characters.')
    for name, value in (('effective start', effective_start), ('effective end', effective_end)):
        if not isinstance(value, date) or isinstance(value, datetime):
            raise ReferenceImportError(f'The {name} must be a date.')
    if effective_start > effective_end:
        raise ReferenceImportError('The effective start is after the effective end.')
    if not isinstance(retrieved_at, datetime) or not timezone.is_aware(retrieved_at):
        raise ReferenceImportError('The retrieval time must be a timezone-aware datetime.')
    return Declared(kind=kind, key=source_key(kind, release), sha256=sha, release=release, url=url,
                    effective_start=effective_start, effective_end=effective_end, retrieved_at=retrieved_at)


def _confirm_existing(existing: ReferenceSource, declared: Declared) -> ReferenceSource:
    if existing.sha256 != declared.sha256:
        raise ReferenceImportError(f'{existing.key} is already loaded from a different file '
                                   f'(sha256 {existing.sha256}); refusing to replace it with {declared.sha256}.')
    differences = [f'{name} {getattr(existing, name)} (installed) vs {getattr(declared, name)} (declared)'
                   for name in ('kind', 'release', 'url', 'effective_start', 'effective_end')
                   if getattr(existing, name) != getattr(declared, name)]
    if differences:
        raise ReferenceImportError(f'{existing.key} is already loaded from this file with different metadata: '
                                   + '; '.join(differences) + '.')
    return existing


def _refuse_conflicts(declared: Declared):
    same_file = ReferenceSource.objects.filter(sha256=declared.sha256).first()
    if same_file is not None:
        raise ReferenceImportError(f'This file (sha256 {declared.sha256}) is already loaded as {same_file.key}.')
    overlap = ReferenceSource.objects.filter(kind=declared.kind, effective_start__lte=declared.effective_end,
                                             effective_end__gte=declared.effective_start).first()
    if overlap is not None:
        raise ReferenceImportError(
            f'{overlap.key} ({overlap.effective_start.isoformat()} to {overlap.effective_end.isoformat()}) already '
            f'covers part of {declared.effective_start.isoformat()} to {declared.effective_end.isoformat()}; two '
            'sources of one kind may not cover the same date.')


def _import(declared: Declared, zip_path, parse: Callable[[bytes, date], ParsedTable], title: str) -> ReferenceSource:
    data = _read_verified(zip_path, declared.sha256)
    return _store(declared, lambda: parse(data, declared.effective_start), title)


def _store(declared: Declared, parse: Callable[[], ParsedTable], title: str, *, scope_note: str = '',
           title_member: bool = True) -> ReferenceSource:
    """The source and its rows, in one transaction: an existing key with the same file and metadata is returned as it
    is (nothing parsed), the same file under another key or an overlapping window of the kind refused, and only then
    the verified bytes parsed (``parse``) and written."""
    with transaction.atomic():
        existing = ReferenceSource.objects.filter(key=declared.key).first()
        if existing is not None:
            return _confirm_existing(existing, declared)
        _refuse_conflicts(declared)
        table = parse()
        source = ReferenceSource.objects.create(
            key=declared.key, kind=declared.kind, publisher=PUBLISHER,
            title=f'{title} ({table.member})' if title_member else title,
            release=declared.release, url=declared.url, sha256=declared.sha256, retrieved_at=declared.retrieved_at,
            effective_start=declared.effective_start, effective_end=declared.effective_end,
            license_note=LICENSE_NOTES.get(declared.kind, LICENSE_NOTE),
            scope_note=scope_note or SCOPE_NOTES[declared.kind], row_count=len(table.rows))
        ReferenceCodeFact.objects.bulk_create(
            [ReferenceCodeFact(source=source, code=code, modifier=modifier, facts=facts)
             for code, modifier, facts in table.rows], batch_size=5000)
    return source


def import_cms_pfs(zip_path, *, expected_sha256, release, url, effective_start, effective_end,
                   retrieved_at) -> ReferenceSource:
    """Load a CMS PFS relative value file (RVUyyX zip, PPRRVU non-QPP table): status, global days,
    multiple procedure, endoscopic base and PC/TC indicators per (code, modifier)."""
    declared = _declare(PFS, expected_sha256, release, url, effective_start, effective_end, retrieved_at)
    return _import(declared, zip_path, parse_pfs, 'Medicare Physician Fee Schedule relative value file')


def import_cms_mue_practitioner(zip_path, *, expected_sha256, release, url, effective_start, effective_end,
                                retrieved_at) -> ReferenceSource:
    """Load a CMS NCCI practitioner services MUE table: MUE value, adjudication indicator and rationale per code."""
    declared = _declare(MUE, expected_sha256, release, url, effective_start, effective_end, retrieved_at)
    return _import(declared, zip_path, parse_mue, 'Medicare NCCI practitioner services MUE table')


def import_cms_hcpcs_modifiers(zip_path, *, expected_sha256, release, url, effective_start, effective_end,
                               retrieved_at) -> ReferenceSource:
    """Load the Level II modifiers of a quarter's Alpha-Numeric HCPCS file (release 3.2, D503): each modifier's CMS
    long descriptor, added date and termination date (parse_hcpcs_modifiers); nothing else of the file."""
    declared = _declare(HCPCS_MODIFIERS, expected_sha256, release, url, effective_start, effective_end, retrieved_at)
    return _import(declared, zip_path, parse_hcpcs_modifiers, 'CMS HCPCS Level II modifiers (Alpha-Numeric HCPCS file)')


def ptp_manifest(names, shas) -> str:
    """The manifest a quarter's PTP parts are one source by: one line per part, '<file name> <sha256>', in the order of
    the names - so the same files give the same source sha256 whatever order they are given in."""
    return ''.join(f'{name} {sha}\n' for name, sha in sorted(zip(names, shas)))


def import_cms_ptp_practitioner(zip_paths, *, expected_sha256s, release, url, effective_start, effective_end,
                                retrieved_at) -> ReferenceSource:
    """Load a quarter's NCCI practitioner PTP edit files (release 3.2, D503): every part, each a zip checked against
    its own expected sha256 before it is opened, read as one source (parse_ptp) whose sha256 is that of ptp_manifest
    over the parts' file names and hashes, each part named in its scope note. One to PTP_PARTS parts, none given
    twice, and each part's file the ``release`` version's own (CMS's name for it states the version: refutation round
    2, F-r2-1-1)."""
    paths = list(zip_paths) if isinstance(zip_paths, (list, tuple)) else []
    given = list(expected_sha256s) if isinstance(expected_sha256s, (list, tuple)) else []
    if not paths or len(paths) != len(given) or len(paths) > PTP_PARTS:
        raise ReferenceImportError(f'Give every part of the PTP edit files, one to {PTP_PARTS}, each with its '
                                   'expected sha256.')
    shas = [sha.strip().lower() if isinstance(sha, str) else '' for sha in given]
    if not all(SHA256.fullmatch(sha) for sha in shas):
        raise ReferenceImportError('Each expected sha256 must be 64 hexadecimal characters.')
    names = [Path(path).name for path in paths]
    if len(set(names)) != len(names) or len(set(shas)) != len(shas):
        raise ReferenceImportError('A part of the PTP edit files is given twice.')
    manifest = ptp_manifest(names, shas)
    declared = _declare(PTP, hashlib.sha256(manifest.encode('ascii')).hexdigest(), release, url, effective_start,
                        effective_end, retrieved_at)
    parts = [_read_verified(path, sha) for path, sha in zip(paths, shas)]
    scope_note = f'{SCOPE_NOTES[PTP]}. Its files: ' + '; '.join(manifest.strip().split('\n')) + '.'
    return _store(declared, lambda: parse_ptp(parts, effective_start, effective_end, release),
                  f'Medicare NCCI practitioner PTP edits ({len(parts)} files)', scope_note=scope_note,
                  title_member=False)


IMPORTERS = {PFS: import_cms_pfs, MUE: import_cms_mue_practitioner, HCPCS_MODIFIERS: import_cms_hcpcs_modifiers,
             PTP: import_cms_ptp_practitioner}
# the kinds whose importer takes one file; PTP's takes its parts (import_cms_ptp_practitioner)
ONE_FILE_KINDS = (PFS, MUE, HCPCS_MODIFIERS)
