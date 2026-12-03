"""Release 4.1 (D569; the owner's D568 and D561): official ICD-10-CM text for the second check, retrieved and never ruled.

In a round coded with ICD10=checker (D-F-4, the owner's D435), beside the list's facts (studio.reference.icd10cm), the
checker is given, for the release in force on the round's date of service:
(a) the ICD-10-CM Official Guidelines for Coding and Reporting's sections the lead's D569 names - I.A.12 (Excludes
    notes), I.B.4 to I.B.6 (signs and symptoms, integral or not), I.B.9 (combination codes), I.C.20 (external causes),
    I.C.21.c.3, c.4, c.5 and c.8 (status, history, screening, follow-up) and Section IV (outpatient services) - word for
    word from CMS's PDF of the release's fiscal year (GUIDELINES, committed under guidelines/ with the source's url,
    size and sha256: ops' guidelines_extract.py's output, each run of white space one space);
(b) for each diagnosis the first coder proposed whose code the release's list holds - valid or a header in the release
    in force, by the round's first lookup (studio.jobs._official_rows) - the Tabular List's instructional notes on its
    code's chain: its chapter's, its block's, its category's and every level down to the code itself (includes,
    inclusion terms, excludes1, excludes2, code first, use additional code, code also, notes, the seventh character's
    note and its characters' meanings), as CMS's XML writes them.

The Alphabetic Index entry a diagnosis was coded from is not given, and the reader is not asked to name one: the Index
lookup is deferred from release 4.1 (the lead's D592, D-R41-6 as amended), after the mandatory refutation
(wf_cd610696-393) found it giving wrong main terms, following cross-references into the wrong index or table row and
calling present entries absent - each inside a block headed as CMS's own words (RET-1 to RET-6, RET-8, RET-11). A
returning lookup must pass that refutation's cases as tests (the build record lists them).

Nothing the first coder wrote enters the block but a code the release's list holds, shown as the lists' facts show a
written code (studio.reference.icd10cm._shown: escaped, at most its WRITTEN_SHOWN characters); a diagnosis whose code
the list does not hold is left out, and the list's facts, before the block, say what the list says of it (the
refutation's ID-1). The heading states exactly what follows (HEADING, or HEADING_NOTES when Tabular notes follow;
INST-2). A part longer than MAX_PART_CHARS is not given at all (a line says so), never cut, so no official text is ever
given in part; a level is named "as given above" only when its notes are in the block (RET-9, ID-4); and the block,
with the line naming the diagnoses its bound leaves out, stays within MAX_BLOCK_CHARS.

Facts, never rules (D358, D568): nothing here holds, drops, adds, changes or annotates a line, nothing reads the note,
and nothing but the checker's request reads what it renders (studio.jobs is its one importer). The Table-and-Index
archives are CMS's own (TABLES: each pinned by size and sha256), placed by the installer in the files volume as
reference/<sha256>.zip (ops/install.py's icd10cm-tables phase, which finds each by its size and sha256 whatever its
file name), and held to their sha256 when read; an archive not installed - or a release with none - gives (b) nothing,
and the guidelines alone are given. A release's archive is read once a process: the first reads are serialized, so
the worker's threads reaching a cold archive together wait for one read, never parse it each (the refutation's INST-4:
four parses peaked over a gigabyte against the worker's 1,536 MB); and an archive found missing, or not the pinned file,
is looked for again as soon as its file changes, a read error on the next request - never a "not installed" kept for
the life of the process (INST-3). Whether a round's block was given the Tabular notes, and from which archive, is kept
on the round by studio.jobs, so every pass rebuilds the request first built (R3-6; ID-2).
"""
from __future__ import annotations

import functools
import hashlib
import io
import json
import logging
import os
import re
import threading
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Optional

from django.conf import settings

from studio.reference.icd10cm import _shown

log = logging.getLogger(__name__)

GUIDELINES_DIR = Path(__file__).resolve().parent / 'guidelines'
# the fiscal year's guidelines file (guidelines_extract.py's output; its 'source' names CMS's PDF by url and sha256)
GUIDELINES = {'FY2026': 'icd10cm-guidelines-fy2026.json', 'FY2027': 'icd10cm-guidelines-fy2027.json'}
# CMS's Table-and-Index archive of each release the installer installs (ops/install.py ICD10CM_FILES' versions): its
# members are named with the year the XML carries
TABLES = {
    'FY2026-October': {'name': '2026-code-tables-tabular-and-index.zip', 'size': 22074209,
                       'sha256': 'abfc45a54e4edc215cbaa2f0d18b30112db2bf9141857c9f8902390a495e6696', 'year': '2026',
                       'url': 'https://www.cms.gov/files/zip/2026-code-tables-tabular-and-index.zip'},
    'FY2026-April': {'name': 'april-1-2026-code-tables-tabular-index.zip', 'size': 22755010,
                     'sha256': 'c623e47143c156d1427fe7cd2bee7ac1ae6994bdd2196b9ec27d4a3219bcfd48', 'year': '2026',
                     'url': 'https://www.cms.gov/files/zip/april-1-2026-code-tables-tabular-index.zip'},
    'FY2027': {'name': '2027-code-tables-tabular-index.zip', 'size': 22059093,
               'sha256': '37baa476323714be16f95c9b2c96812bf6f3623d9f15188866e584dc529b0298', 'year': '2027',
               'url': 'https://www.cms.gov/files/zip/2027-code-tables-tabular-index.zip'},
}
MEMBER = 'Table and Index/icd10cm_tabular_{year}.xml'  # the Tabular List: the one member read (the Index deferred, D592)
NOTE_KINDS = (('includes', 'Includes'), ('inclusionTerm', 'Inclusion terms'), ('excludes1', 'Excludes1'),
              ('excludes2', 'Excludes2'), ('codeFirst', 'Code first'), ('useAdditionalCode', 'Use additional code'),
              ('codeAlso', 'Code also'), ('notes', 'Note'), ('sevenChrNote', 'Seventh character'))
# the seventh character's meanings (each <extension char="A">: its character, then its words), given after its note:
# without them the note ends "...from category S72:" with its list missing (the refutation's RET-11)
SEVENTH = ('sevenChrDef', 'Seventh characters')
MAX_PART_CHARS = 12000
HEADING = ("Official ICD-10-CM text for the date of service {day} (CMS's own words; the release in force, {release}): "
           "the Official Guidelines' sections below - reference, not advice.")
HEADING_NOTES = ("Official ICD-10-CM text for the date of service {day} (CMS's own words; the release in force, "
                 "{release}): the Official Guidelines' sections below, then, for each of the first coder's diagnoses "
                 "whose code this release's list holds, the Tabular List's instructional notes on its code under its "
                 "line, or a line saying they are not given - reference, not advice.")
GUIDELINES_LINE = 'ICD-10-CM Official Guidelines for Coding and Reporting {fy}, section {id}: {text}'
NOTES_HEAD = '{line} {code}, the Tabular List on its code:'
NOTES_NONE = '{line} {code}: the Tabular List has no such code.'
TOO_LONG = ('{line} {code}: the Tabular List on its code is longer than this block gives ({chars} characters) and is not '
            'given.')
GIVEN_ABOVE = '{name}: as given above'
OVER_BOUND = '{lines}: the Tabular List on its code not given - the block has reached its bound of {bound} characters.'
LABELS = (HEADING, HEADING_NOTES, GUIDELINES_LINE, NOTES_HEAD, NOTES_NONE, TOO_LONG, GIVEN_ABOVE, OVER_BOUND)
MAX_BLOCK_CHARS = 100000  # the whole block's bound, the line naming the diagnoses it leaves out included


def fiscal_year(version: str) -> Optional[str]:
    """'FY2026' for 'FY2026-October' or 'FY2026-April', 'FY2027' for 'FY2027'; None for anything else."""
    match = re.fullmatch(r'(FY[0-9]{4})(?:-[A-Za-z]+)?', version or '')
    return match.group(1) if match else None


@functools.lru_cache(maxsize=4)
def guidelines(fy: str) -> Optional[dict]:
    """The committed guidelines file of fiscal year ``fy``, or None when there is none."""
    name = GUIDELINES.get(fy)
    if name is None:
        return None
    return json.loads((GUIDELINES_DIR / name).read_text(encoding='utf-8'))


def _words(element) -> str:
    return ' '.join(''.join(element.itertext()).split())


def _notes(element) -> list:
    """[(label, [note, ...])] of ``element``'s own instructional notes, in NOTE_KINDS' order, the seventh character's
    meanings after its note."""
    out = []
    for kind, label in NOTE_KINDS:
        texts = [_words(note) for found in element.findall(kind) for note in found.findall('note')]
        if texts:
            out.append((label, texts))
        if kind == 'sevenChrNote':
            meanings = [f"{extension.get('char', '').strip()} {_words(extension)}".strip()
                        for found in element.findall(SEVENTH[0]) for extension in found.findall('extension')]
            if meanings:
                out.append((SEVENTH[1], meanings))
    return out


def parse_tables(members: dict) -> dict:
    """The compact reading of a Table-and-Index archive's Tabular List (``members``: {'tabular': its XML bytes}): the
    chain of every code (key: the code without its dot, upper case) - [(name, description, notes)] from its chapter
    down."""
    tabular = ET.fromstring(members['tabular'])
    chains = {}

    def walk(element, chain):
        for diag in element.findall('diag'):
            name = (diag.findtext('name') or '').strip()
            here = chain + [(name, ' '.join((diag.findtext('desc') or '').split()), _notes(diag))]
            chains[name.replace('.', '').upper()] = here
            walk(diag, here)
    for chapter in tabular.findall('chapter'):
        head = [(f"Chapter {(chapter.findtext('name') or '').strip()}",
                 ' '.join((chapter.findtext('desc') or '').split()), _notes(chapter))]
        for section in chapter.findall('section'):
            walk(section, head + [(f"Block {section.get('id', '')}", ' '.join((section.findtext('desc') or '').split()),
                                   _notes(section))])
    return {'chains': chains}


# The archives read in this process, by release (at most one each: TABLES' releases), and - by release - the state of
# the archive's file when it was last found missing or not the pinned file (_file_state), so it is read again only once
# that state changes. Written under _READING alone, which also serializes every read: one archive is parsed at a time,
# once (INST-4). A read error is not kept: the next request tries again (INST-3).
_READ: dict = {}
_MISSED: dict = {}
_READING = threading.Lock()


def _file_state(path: Path):
    """(device, inode, size, mtime_ns) of ``path``'s file, or None when there is none: a file installed, replaced or
    removed since gives another state."""
    try:
        found = os.stat(path)
    except FileNotFoundError:
        return None
    return (found.st_dev, found.st_ino, found.st_size, found.st_mtime_ns)


def tables(version: str) -> Optional[dict]:
    """The installed Table-and-Index archive of release ``version`` (TABLES), read and held to its pinned size and
    sha256: parse_tables' reading with the archive's 'sha256', or None - no pin for the release, no archive at
    STATE_DIR/reference/<sha256>.zip, one that is not the pinned file, or a read error (each logged). Read once a
    process: threads that reach a release's first read together wait for the one read (the lock), never parse it each;
    a missing or unpinned archive is read again once its file's state changes (installed, replaced), and a read error
    on the next call - nothing keeps "not installed" for the life of the process."""
    pinned = TABLES.get(version)
    if pinned is None:
        return None
    found = _READ.get(version)
    if found is not None:
        return found
    with _READING:
        found = _READ.get(version)
        if found is not None:  # read by the call this one waited for
            return found
        path = Path(settings.STATE_DIR) / 'reference' / f"{pinned['sha256']}.zip"
        try:
            state = _file_state(path)
        except OSError as exc:
            log.warning('the ICD-10-CM Table-and-Index archive of %s could not be read (%s); tried again on the next '
                        'request', version, type(exc).__name__)
            return None
        if version in _MISSED and _MISSED[version] == state:
            return None  # as it was found missing or not the pinned file, unchanged since
        found = _read(version, pinned, path, state)
        if found is not None:
            _READ[version] = found
            _MISSED.pop(version, None)
        return found


def _read(version: str, pinned: dict, path: Path, state) -> Optional[dict]:
    """The archive at ``path`` read and parsed, or None - missing or not the pinned file (its ``state`` kept in _MISSED,
    so it is not read again until that changes), or a read error (kept nowhere: tried again on the next call)."""
    if state is None:
        log.info('the ICD-10-CM Table-and-Index archive of %s is not installed', version)
        _MISSED[version] = None
        return None
    try:
        data = path.read_bytes()
    except FileNotFoundError:  # removed since its state was read
        _MISSED[version] = None
        return None
    except OSError as exc:
        log.warning('the ICD-10-CM Table-and-Index archive of %s could not be read (%s); tried again on the next '
                    'request', version, type(exc).__name__)
        return None
    if len(data) != pinned['size'] or hashlib.sha256(data).hexdigest() != pinned['sha256']:
        log.warning('the ICD-10-CM Table-and-Index archive of %s is not the pinned file: not read', version)
        _MISSED[version] = state
        return None
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            members = {'tabular': archive.read(MEMBER.format(year=pinned['year']))}
        del data
        return {**parse_tables(members), 'sha256': pinned['sha256']}
    except (KeyError, zipfile.BadZipFile, ET.ParseError) as exc:  # the pinned bytes themselves: the same every read
        log.warning('the ICD-10-CM Table-and-Index archive of %s could not be parsed (%s)', version, type(exc).__name__)
        _MISSED[version] = state
        return None


def _forget() -> None:
    """Everything this process read or found missing, forgotten (a new process; the tests)."""
    with _READING:
        _READ.clear()
        _MISSED.clear()


tables.cache_clear = _forget  # the name the tests (and functools' caches) use


def tabular_notes(found: dict, code: str, given: Optional[set] = None) -> Optional[list]:
    """The lines of ``code``'s chain in the Tabular List - each level's name, description and notes - or None when the
    Tabular List holds neither the code nor any code it begins with: a code with a seventh character or a placeholder X
    (S42.255A, W19.XXXA) reads the chain of the longest code it begins with that the List holds (S42.255, W19), whose
    notes the seventh character's own note and meanings are among. A level in ``given`` with notes is named "as given
    above" instead, and each level given here is added to ``given`` - the caller passes a copy, and keeps it only when
    the part is put in the block (checker_block), so a level is never named given above when it is not."""
    key = (code or '').replace('.', '').upper()
    while key and key not in found['chains']:
        key = key[:-1].rstrip('X')
    chain = found['chains'].get(key) if key else None
    if chain is None:
        return None
    lines = []
    for name, description, notes in chain:
        if given is not None and name in given and notes:
            lines.append(GIVEN_ABOVE.format(name=f'{name} {description}'))
            continue
        lines.append(f'{name} {description}')
        lines += [f'  {label}: ' + '; '.join(texts) for label, texts in notes]
        if given is not None:
            given.add(name)
    return lines


def checker_block(rows: list, version: str, day, found: Optional[dict] = None) -> str:
    """The checker's block for a round's diagnoses under the release ``version`` in force on ``day``: the heading,
    then the guidelines' sections of the release's fiscal year, then - when ``found`` (the release's archive as tables
    reads it) is given and ``rows`` is not empty - each row's Tabular notes under its line. ``rows``: [(its line, its
    code as the first coder wrote it, the code's dotted reading)] of the diagnoses whose code the release's list holds
    (studio.jobs._official_rows); each code is written as icd10cm._shown writes it, and the Tabular List read by its
    dotted reading. With no ``found`` or no row, the guidelines alone under HEADING; else HEADING_NOTES, which says the
    notes follow. A part longer than MAX_PART_CHARS is replaced by TOO_LONG; parts past the block's bound are left out,
    one OVER_BOUND line naming their lines, and the bound holds with that line. '' when the release has no guidelines
    file."""
    fy = fiscal_year(version)
    book = guidelines(fy) if fy else None
    if book is None:
        return ''
    values = {'day': day.isoformat() if day else 'not given', 'release': version}
    sections = [GUIDELINES_LINE.format(fy=fy, id=section['id'], text=section['text']) for section in book['sections']]
    lines = [HEADING_NOTES.format(**values)] + sections
    # room kept for the line that names every row left out, so the block never passes its bound with it (RET-9)
    reserve = len('\n' + OVER_BOUND.format(lines=', '.join(line for line, _, _ in rows), bound=MAX_BLOCK_CHARS))
    if found is None or not rows or len('\n'.join(lines)) + reserve > MAX_BLOCK_CHARS:
        return '\n'.join([HEADING.format(**values)] + sections)
    given, left_out = set(), []
    for line, code, dotted in rows:
        shown = _shown(code)
        levels = set(given)
        notes = tabular_notes(found, dotted, levels)
        if notes is None:
            part, kept = [NOTES_NONE.format(line=line, code=shown)], given
        else:
            part, kept = [NOTES_HEAD.format(line=line, code=shown)] + notes, levels
            chars = len('\n'.join(part))
            if chars > MAX_PART_CHARS:
                part, kept = [TOO_LONG.format(line=line, code=shown, chars=chars)], given
        if len('\n'.join(lines + part)) + reserve > MAX_BLOCK_CHARS:
            left_out.append(line)
            continue
        lines += part
        given = kept
    if left_out:
        lines.append(OVER_BOUND.format(lines=', '.join(left_out), bound=MAX_BLOCK_CHARS))
    return '\n'.join(lines)
