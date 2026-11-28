"""Loading the official ICD-10-CM code lists into DiagnosisRelease and DiagnosisCode (RELEASE-3 R3-3; D-F-2, D-F-3,
D-F-50; D-X-46 to D-X-49). Not pinned (D-X-46): what the coder can be told is rendered by studio.reference.icd10cm
alone, so a fix to the reading here never re-pins a request.

Written new from R3-3's stated rules and CDC's two format guides (the codes file and the order file); nothing here is
ported from QuillMD's code (D-X-47, D440). "Reuse" is the same official archives with the same pins (D-F-2): each
archive's URL, size and sha256, the path and sha256 of its two members, its counts and its window arrive by argument
(Pins) from ops/install.py's ICD10CM_FILES, so no count sits in a product module (D-X-46).

    import_release(path, pins, *, expected_delta=None, no_earlier=False, check=False) -> Outcome
        1. the archive read once (read_archive): an absolute path, a regular file opened without following a link, read
           no further than its pinned size, its sha256 the pinned one; only its two pinned members are opened, each by
           its exact path and checked against its own sha256;
        2. the codes file (parse_codes): strict UTF-8; fixed width - the code in columns 1-7 ([A-Z][A-Z0-9]{2,6}, read
           dotted after its third character), a space, its title from column 9; no code twice; each title of 1 to 400
           characters with no control character;
        3. the order file (parse_order): order number, code, flag, short title and title in their columns (ORDER_LINE,
           the flag in its column); no code twice;
        4. cross-checks: the order file's valid codes (flag 1) are exactly the codes file's, each with the same title;
           the valid and header counts are the pinned ones; at least MIN_VALID_CODES valid codes; the window inside its
           fiscal year (pins_problem; the table's own constraints too);
        5. a release installed under this version with the same pins is verified row by row and nothing is written;
           other pins, or other rows, are refused: nothing is ever rewritten or deleted;
        6. the delta against the release in force before this one - added, removed (deleted outright, or headers
           now), headers now valid, titles revised (of codes valid in both: the codes addenda's revisions; a header's
           title, or a title changed as a code becomes or stops being a header, is not one) - held to
           ``expected_delta`` (added, removed, revised: the release's own codes addenda counts, D-X-48) when given;
           ``no_earlier`` requires that no earlier release is installed (the first release has no delta);
        7. unless ``check``, one transaction under the importer's own advisory lock: the release, its rows in batches
           of BATCH, and one SecurityEvent reference.icd10cm_imported (version, counts, hashes, URL) - never an
           AuditEvent, which needs a workspace, and an import belongs to none (D-F-50). With ``check`` nothing is
           written (R3-3's --check).

Every refusal raises IcdImportError, each one before anything is written.
"""
from __future__ import annotations

import dataclasses
import datetime as dt
import hashlib
import io
import os
import re
import stat
import unicodedata
import zipfile
import zlib
from urllib.parse import unquote, urlsplit

from django.db import connection, transaction
from django.utils import timezone

from studio import models, security_events

MAX_ARCHIVE_BYTES = 64 * 1024 * 1024  # an official archive is about 2.2 MB
MAX_MEMBER_BYTES = 64 * 1024 * 1024  # its order file is about 14.7 MB
MIN_VALID_CODES = 70_000  # R3-3 step 4: a release with fewer valid codes is not a whole codes file
BATCH = 5_000  # R3-3 step 6: the code rows are written in batches of this many
TITLE_CHARS, SHORT_TITLE_CHARS = 400, 60  # DiagnosisCode.title, DiagnosisCode.short_title
NAME_CHARS = 200  # DiagnosisRelease.archive_name, codes_member, order_member
# 'CPTICD': the importer's own lock (R3-3 step 6), held for its transaction - apart from the provider slots' keys
# (studio.jobs, 0x435054535455 + n), the maintenance's (0x4350544D4E54) and provisioning's (0x4350545350524F56)
LOCK_KEY = 0x435054494344
EVENT = 'reference.icd10cm_imported'
VERSION_RE = re.compile(r'FY([0-9]{4})(?:-[A-Za-z]{1,20})?')
SHA256_RE = re.compile(r'[0-9a-f]{64}')
CODE_RE = re.compile(r'[A-Z][A-Z0-9]{2,6}')
# R3-3 step 3: the order number (5 digits), the code (padded to 7), the flag (1 valid for submission, 0 a header), the
# short title (60 columns) and the title, a space between each; the flag stands in FLAG_COLUMN (from 0)
ORDER_LINE = re.compile(r'([0-9]{5}) ([A-Z0-9]{3,7}) *([01]) (.{60}) (.+)')
FLAG_COLUMN = 14
UNPRINTED = frozenset(('Cc', 'Zl', 'Zp'))  # no title holds a control character, or a line or paragraph separator
OFFICIAL_URL = re.compile(models.ICD10CM_OFFICIAL_URL)
# who publishes a host's archives, and the page that states the dates each release is used for (a release's
# source_note: facts only, never a permission)
PUBLISHERS = {'cdc.gov': ('the National Center for Health Statistics of the Centers for Disease Control and Prevention',
                          'https://www.cdc.gov/nchs/icd/icd-10-cm/files.html'),
              'cms.gov': ('the Centers for Medicare & Medicaid Services',
                          'https://www.cms.gov/medicare/coding-billing/icd-10-codes')}


class IcdImportError(Exception):
    """The archive, its pins or the installed releases refuse the import; nothing was written."""


@dataclasses.dataclass(frozen=True)
class Pins:
    """One release as ops/install.py's ICD10CM_FILES pins it, and the time its archive was downloaded."""
    version: str
    fiscal_year: int
    effective_start: dt.date
    url: str
    archive_size: int
    archive_sha256: str
    codes_member: str
    codes_sha256: str
    order_member: str
    order_sha256: str
    valid_count: int
    header_count: int
    retrieved_at: dt.datetime

    @property
    def fiscal_year_end(self) -> dt.date:
        return dt.date(self.fiscal_year, 9, 30)

    @property
    def archive_name(self) -> str:
        return unquote(urlsplit(self.url).path.rsplit('/', 1)[-1])

    def identity(self) -> dict:
        """The release row's fields these pins fix: what an installed release must equal for an import to be a rerun.
        The download time is not one of them (the same bytes downloaded again are the same release)."""
        return {'version': self.version, 'fiscal_year': self.fiscal_year, 'effective_start': self.effective_start,
                'fiscal_year_end': self.fiscal_year_end, 'archive_url': self.url, 'archive_name': self.archive_name,
                'archive_size': self.archive_size, 'archive_sha256': self.archive_sha256,
                'codes_member': self.codes_member, 'codes_sha256': self.codes_sha256,
                'order_member': self.order_member, 'order_sha256': self.order_sha256,
                'valid_count': self.valid_count, 'header_count': self.header_count}


@dataclasses.dataclass(frozen=True)
class Row:
    """One order-file line: its order number, whether it is valid for submission (flag 1), and its two titles."""
    order_number: int
    valid: bool
    short_title: str
    title: str


@dataclasses.dataclass(frozen=True)
class Outcome:
    """What one import did: the release's counts and hashes, the rows written now (0 on a rerun and on a check),
    whether the release was installed already, whether this was a check, and the delta when one was read."""
    release: str
    rows: int
    valid: int
    headers: int
    written: int
    already_loaded: bool
    checked: bool
    archive_sha256: str
    codes_sha256: str
    order_sha256: str
    delta: dict | None

    def as_dict(self) -> dict:
        return dataclasses.asdict(self)

    def sentence(self) -> str:
        """The import's one line for its log: counts, what was written, the delta. Counts, names and hashes only."""
        if self.already_loaded:
            what = 'installed already with these pins, every row the same; nothing was written'
        elif self.checked:
            what = 'checked; nothing was written'
        else:
            what = f'loaded, {self.written} rows written'
        if self.delta is None:
            said = 'no release before it is installed, so it has no delta'
        else:
            said = (f'against {self.delta["against"]}: {self.delta["added"]} added, {self.delta["removed"]} removed '
                    f'({self.delta["removed_deleted"]} deleted, {self.delta["removed_now_headers"]} now headers), '
                    f'{self.delta["headers_now_valid"]} headers now valid, {self.delta["revised"]} titles revised')
        return (f'{self.release}: {self.rows} rows ({self.valid} valid, {self.headers} headers), archive sha256 '
                f'{self.archive_sha256}; {what}; {said}.')


# --- the pins ---------------------------------------------------------------------------------------------------------

def pins_problem(pins) -> str:
    """'' when ``pins`` can name an official release (R3-2, R3-3), else why not."""
    version = pins.version if isinstance(pins.version, str) else ''
    match = VERSION_RE.fullmatch(version)
    if match is None or len(version) > 60:
        return f'{version!r} is no release name (FY<year>, or FY<year>-<month>).'
    if type(pins.fiscal_year) is not int or int(match.group(1)) != pins.fiscal_year:
        return f'{version} is not a release of fiscal year {pins.fiscal_year!r}.'
    if not 2000 <= pins.fiscal_year <= 2999:
        return f'Fiscal year {pins.fiscal_year} is no ICD-10-CM year.'
    start = pins.effective_start
    if not isinstance(start, dt.date) or isinstance(start, dt.datetime):
        return 'The effective start is no date.'
    if not dt.date(pins.fiscal_year - 1, 10, 1) <= start <= pins.fiscal_year_end:
        return (f'{start.isoformat()} is outside fiscal year {pins.fiscal_year} ({pins.fiscal_year - 1}-10-01 to '
                f'{pins.fiscal_year_end.isoformat()}).')
    url = pins.url if isinstance(pins.url, str) else ''
    if not OFFICIAL_URL.match(url) or any(character.isspace() for character in url) \
            or len(url) > security_events.DATA_TEXT_CHARS:
        return (f'The archive URL must be an https address on a cdc.gov or cms.gov host, of at most '
                f'{security_events.DATA_TEXT_CHARS} characters; refused.')
    if not pins.archive_name.lower().endswith('.zip') or len(pins.archive_name) > NAME_CHARS:
        return 'The archive URL names no zip file.'
    if type(pins.archive_size) is not int or not 0 < pins.archive_size <= MAX_ARCHIVE_BYTES:
        return f'The archive size must be 1 to {MAX_ARCHIVE_BYTES} bytes.'
    for label, value in (('archive', pins.archive_sha256), ('codes member', pins.codes_sha256),
                         ('order member', pins.order_sha256)):
        if not isinstance(value, str) or not SHA256_RE.fullmatch(value):
            return f'The {label} sha256 must be 64 lower-case hexadecimal characters.'
    for label, value in (('codes', pins.codes_member), ('order', pins.order_member)):
        if not _member_name(value):
            return f'The {label} member must be a relative path inside the archive, of at most {NAME_CHARS} characters.'
    if pins.codes_member == pins.order_member:
        return 'The codes member and the order member must differ.'
    for label, value in (('valid', pins.valid_count), ('header', pins.header_count)):
        if type(value) is not int or value < 0:
            return f'The {label} count must be a whole number.'
    moment = pins.retrieved_at
    if not isinstance(moment, dt.datetime) or timezone.is_naive(moment):
        return 'The download time must be a date and time with its UTC offset.'
    if moment > timezone.now():
        return 'The download time is in the future.'
    return ''


def _member_name(value) -> bool:
    return (isinstance(value, str) and 0 < len(value) <= NAME_CHARS and value.isprintable()
            and not value.startswith('/') and '\\' not in value and '..' not in value.split('/'))


def source_note(url) -> str:
    """A release's source_note: who publishes its archive, and where the dates it is used for are stated."""
    host = urlsplit(url).hostname or ''
    for domain, (publisher, page) in PUBLISHERS.items():
        if host == domain or host.endswith('.' + domain):
            return f'Published by {publisher}; the dates each release is used for are stated at {page}.'
    return ''


# --- step 1: the archive ----------------------------------------------------------------------------------------------

def read_archive(path, pins) -> tuple:
    """(codes member, order member) bytes of the archive at ``path`` (R3-3 step 1): read once, through a descriptor
    opened without following a link (and without blocking on anything but a regular file), a regular file of exactly
    the pinned size, read no further than that, its sha256 the pinned one; then only the two pinned members are opened,
    each by its exact path and checked against its own sha256."""
    name = os.fspath(path)
    if not os.path.isabs(name):
        raise IcdImportError('Give the archive as an absolute path.')
    try:
        descriptor = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | getattr(os, 'O_CLOEXEC', 0))
    except OSError as exc:
        raise IcdImportError(f'The archive could not be opened as a regular file that is not a link '
                             f'({type(exc).__name__}).') from None
    chunks = []
    try:
        info = os.fstat(descriptor)
        if not stat.S_ISREG(info.st_mode):
            raise IcdImportError('The archive is not a regular file.')
        if info.st_size != pins.archive_size:
            raise IcdImportError(f'The archive is {info.st_size} bytes, not the pinned {pins.archive_size}; refused.')
        left = pins.archive_size + 1
        while left > 0:
            chunk = os.read(descriptor, min(left, 1 << 20))
            if not chunk:
                break
            chunks.append(chunk)
            left -= len(chunk)
    finally:
        os.close(descriptor)
    data = b''.join(chunks)
    if len(data) != pins.archive_size:
        raise IcdImportError(f'The archive changed while it was read ({len(data)} bytes, not {pins.archive_size}).')
    if hashlib.sha256(data).hexdigest() != pins.archive_sha256:
        raise IcdImportError('The archive is not the pinned file: its sha256 differs; refused.')
    return _member(data, pins.codes_member, pins.codes_sha256), _member(data, pins.order_member, pins.order_sha256)


def _member(data, name, expected) -> bytes:
    """One pinned member's bytes: opened by its exact path, never another, and checked against its own sha256."""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            try:
                info = archive.getinfo(name)
            except KeyError:
                raise IcdImportError(f'The archive holds no member {name!r}.') from None
            if info.flag_bits & 0x1:
                raise IcdImportError(f'{name} is encrypted.')
            if info.file_size > MAX_MEMBER_BYTES:
                raise IcdImportError(f'{name} is larger than {MAX_MEMBER_BYTES} bytes.')
            with archive.open(info) as handle:
                raw = handle.read(MAX_MEMBER_BYTES + 1)
    except IcdImportError:
        raise
    except (zipfile.BadZipFile, zipfile.LargeZipFile, zlib.error, EOFError, OSError, RuntimeError, ValueError,
            NotImplementedError) as exc:
        raise IcdImportError(f'{name} could not be read from the archive ({type(exc).__name__}).') from None
    if len(raw) > MAX_MEMBER_BYTES:
        raise IcdImportError(f'{name} is larger than {MAX_MEMBER_BYTES} bytes.')
    if hashlib.sha256(raw).hexdigest() != expected:
        raise IcdImportError(f'{name} is not the pinned member: its sha256 differs; refused.')
    return raw


# --- steps 2 and 3: the two files -------------------------------------------------------------------------------------

def _text(raw, member) -> str:
    """A member's text: strict UTF-8; one byte-order mark at its start is the encoding's, not a record, and dropped."""
    try:
        text = raw.decode('utf-8')
    except UnicodeDecodeError as exc:
        raise IcdImportError(f'{member} is not UTF-8 (its byte {exc.start}).') from None
    return text.removeprefix('\N{ZERO WIDTH NO-BREAK SPACE}')


def _records(text):
    """(line number, line) of each record: lines split at LF alone - a CR before it dropped -, never at the other breaks
    str.splitlines knows; a line of nothing but spaces holds no record and is passed over."""
    for number, line in enumerate(text.split('\n'), start=1):
        line = line.removesuffix('\r')
        if line.strip(' '):
            yield number, line


def _dot(raw) -> str:
    """A code as the files write it ('K2100') read dotted ('K21.00'): the dot always follows the third character."""
    return f'{raw[:3]}.{raw[3:]}' if len(raw) > 3 else raw


def _title(value, member, number, limit) -> str:
    title = value.rstrip(' ')
    if (not title or title[0] == ' ' or len(title) > limit
            or any(unicodedata.category(character) in UNPRINTED for character in title)):
        raise IcdImportError(f'{member} line {number}: a title is 1 to {limit} characters, begins with no space and '
                             'holds no control character.')
    return title


def parse_codes(text, member) -> dict:
    """{dotted code: title} of a codes file (R3-3 step 2)."""
    codes = {}
    for number, line in _records(text):
        raw = line[:7].rstrip(' ')
        if len(line) < 9 or line[7] != ' ' or not CODE_RE.fullmatch(raw):
            raise IcdImportError(f'{member} line {number} is not a codes-file record: a code in columns 1-7, a space, '
                                 'its title from column 9.')
        code = _dot(raw)
        if code in codes:
            raise IcdImportError(f'{member} line {number} lists {code} again.')
        codes[code] = _title(line[8:], member, number, TITLE_CHARS)
    return codes


def parse_order(text, member) -> dict:
    """{dotted code: Row} of an order file (R3-3 step 3)."""
    rows = {}
    for number, line in _records(text):
        match = ORDER_LINE.fullmatch(line)
        if match is None or match.start(3) != FLAG_COLUMN or not CODE_RE.fullmatch(match.group(2)):
            raise IcdImportError(f'{member} line {number} is not an order-file record: an order number, a code, a flag, '
                                 'a short title and a title in their columns.')
        code = _dot(match.group(2))
        if code in rows:
            raise IcdImportError(f'{member} line {number} lists {code} again.')
        rows[code] = Row(int(match.group(1)), match.group(3) == '1',
                         _title(match.group(4), member, number, SHORT_TITLE_CHARS),
                         _title(match.group(5), member, number, TITLE_CHARS))
    return rows


# --- step 4: the cross-checks -----------------------------------------------------------------------------------------

def cross_check(codes, rows, pins) -> None:
    """R3-3 step 4: the order file's valid codes are exactly the codes file's, each with the same title, in the pinned
    numbers, and a whole release's worth."""
    valid = {code for code, row in rows.items() if row.valid}
    if valid != codes.keys():
        raise IcdImportError(f'The order file and the codes file disagree: {len(valid - codes.keys())} valid code(s) '
                             f'only in the order file, {len(codes.keys() - valid)} only in the codes file; refused.')
    differing = sum(1 for code in valid if rows[code].title != codes[code])
    if differing:
        raise IcdImportError(f'{differing} valid code(s) carry another title in the order file than in the codes file; '
                             'refused.')
    headers = len(rows) - len(valid)
    if len(valid) != pins.valid_count or headers != pins.header_count:
        raise IcdImportError(f'The archive holds {len(valid)} valid codes and {headers} headers, not the pinned '
                             f'{pins.valid_count} and {pins.header_count}; refused.')
    if len(valid) < MIN_VALID_CODES:
        raise IcdImportError(f'{len(valid)} valid codes: a whole release holds at least {MIN_VALID_CODES}; refused.')


# --- steps 5 and 6: the installed releases ------------------------------------------------------------------------------

def installed(pins, rows):
    """The release installed under this version, when every pin and every row is the same (R3-3 step 5), or None when
    none is; any difference, and another release for the same fiscal year and start, is refused."""
    existing = models.DiagnosisRelease.objects.filter(version=pins.version).first()
    if existing is None:
        clash = models.DiagnosisRelease.objects.filter(fiscal_year=pins.fiscal_year,
                                                       effective_start=pins.effective_start).first()
        if clash is not None:
            raise IcdImportError(f'{clash.version} is installed for fiscal year {pins.fiscal_year} from '
                                 f'{pins.effective_start.isoformat()}; an installed release is never replaced.')
        return None
    differs = sorted(name for name, value in pins.identity().items() if getattr(existing, name) != value)
    if differs:
        raise IcdImportError(f'{pins.version} is installed with other pins ({", ".join(differs)}); an installed release '
                             'is never changed.')
    stored = {code: Row(order_number, valid, short_title, title) for code, valid, order_number, short_title, title
              in existing.codes.values_list('code', 'valid', 'order_number', 'short_title', 'title')}
    if stored != rows:
        raise IcdImportError(f"{pins.version} is installed with these pins, but its rows differ from the archive's; "
                             'nothing was written.')
    return existing


def earlier_release(pins):
    """The installed release in force the day before this one starts (the latest that starts before it), or None."""
    return (models.DiagnosisRelease.objects.filter(effective_start__lt=pins.effective_start)
            .exclude(version=pins.version).order_by('-effective_start').first())


def delta(earlier, rows) -> dict:
    """This release's rows against an earlier installed release's (its rows read in one statement; R3-3 step 7): codes
    valid now and not then (added) - of them, headers then (headers_now_valid) -; valid then and not now (removed) - of
    them, gone (removed_deleted) or headers now (removed_now_headers) -; codes valid in both whose title differs
    (revised). Like added and removed, revised counts valid codes alone, as the codes addenda the expected delta comes
    from do (their Revise lines): a header's title, or a title changed as a code becomes or stops being a header, is no
    revision (CDC's FY2026: 38 Revise lines in the codes addenda; 45 in the order addenda, which count 7 headers too)."""
    before = {code: (valid, title) for code, valid, title in earlier.codes.values_list('code', 'valid', 'title')}
    was_valid = {code for code, (valid, _ignored) in before.items() if valid}
    now_valid = {code for code, row in rows.items() if row.valid}
    added, removed = now_valid - was_valid, was_valid - now_valid
    return {'against': earlier.version, 'added': len(added), 'removed': len(removed),
            'removed_deleted': len(removed - rows.keys()), 'removed_now_headers': len(removed & rows.keys()),
            'headers_now_valid': len(added & before.keys()),
            'revised': sum(1 for code in was_valid & now_valid if before[code][1] != rows[code].title)}


def held_delta(pins, rows, expected, no_earlier):
    """The delta against the release before this one, held to ``expected`` (added, removed, revised) when given
    (D-X-48), or None when no release before it is installed - which ``no_earlier`` requires."""
    earlier = earlier_release(pins)
    if earlier is None:
        if expected is not None:
            raise IcdImportError(f'No release before {pins.version} is installed, so there is no delta to compare with '
                                 'the expected one; refused.')
        return None
    if no_earlier:
        raise IcdImportError(f'{earlier.version} is installed before {pins.version}: give the expected delta against '
                             'it (its addenda counts); refused.')
    found = delta(earlier, rows)
    if expected is not None and [found['added'], found['removed'], found['revised']] != list(expected):
        raise IcdImportError(f'The delta against {earlier.version} is {found["added"]} added, {found["removed"]} '
                             f'removed and {found["revised"]} titles revised, not the expected {expected[0]}, '
                             f'{expected[1]} and {expected[2]}; refused.')
    return found


# --- step 7: the write ------------------------------------------------------------------------------------------------

def write_release(pins, rows):
    """The release, its rows in batches of BATCH, and its one SecurityEvent (D-F-50), inside the caller's
    transaction."""
    release = models.DiagnosisRelease.objects.create(**pins.identity(), retrieved_at=pins.retrieved_at,
                                                     source_note=source_note(pins.url))
    models.DiagnosisCode.objects.bulk_create(
        [models.DiagnosisCode(release=release, code=code, valid=row.valid, order_number=row.order_number,
                              short_title=row.short_title, title=row.title) for code, row in rows.items()],
        batch_size=BATCH)
    security_events.record(EVENT, version=pins.version, rows=len(rows), valid=pins.valid_count,
                           headers=pins.header_count, archive_sha256=pins.archive_sha256,
                           codes_sha256=pins.codes_sha256, order_sha256=pins.order_sha256, url=pins.url)
    return release


def import_release(path, pins, *, expected_delta=None, no_earlier=False, check=False) -> Outcome:
    """Steps 1 to 7 (the module docstring): an Outcome, or IcdImportError with nothing written."""
    problem = pins_problem(pins)
    if problem:
        raise IcdImportError(problem)
    expected = None
    if expected_delta is not None:
        expected = list(expected_delta)
        if no_earlier:
            raise IcdImportError('Give the expected delta, or that no earlier release is installed, not both.')
        if len(expected) != 3 or not all(type(count) is int and count >= 0 for count in expected):
            raise IcdImportError('The expected delta is three whole numbers: added, removed, titles revised.')
    codes_raw, order_raw = read_archive(path, pins)
    codes = parse_codes(_text(codes_raw, pins.codes_member), pins.codes_member)
    rows = parse_order(_text(order_raw, pins.order_member), pins.order_member)
    cross_check(codes, rows, pins)
    with transaction.atomic():
        if not check:
            with connection.cursor() as cursor:
                cursor.execute('SELECT pg_advisory_xact_lock(%s)', [LOCK_KEY])
        existing = installed(pins, rows)
        found = held_delta(pins, rows, expected, no_earlier)
        written = 0
        if existing is None and not check:
            write_release(pins, rows)
            written = len(rows)
    return Outcome(release=pins.version, rows=len(rows), valid=pins.valid_count, headers=pins.header_count,
                   written=written, already_loaded=existing is not None, checked=check,
                   archive_sha256=pins.archive_sha256, codes_sha256=pins.codes_sha256, order_sha256=pins.order_sha256,
                   delta=found)
