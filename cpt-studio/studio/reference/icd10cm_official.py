"""Release 4.1 (D569; the owner's D568 and D561): official ICD-10-CM text for the second check, retrieved and never ruled.

In a round coded with ICD10=checker (D-F-4, the owner's D435), beside the list's facts (studio.reference.icd10cm), the
checker is given, for the release in force on the round's date of service:
(a) the ICD-10-CM Official Guidelines for Coding and Reporting's sections the lead's D569 names - I.A.12 (Excludes
    notes), I.B.4 to I.B.6 (signs and symptoms, integral or not), I.B.9 (combination codes), I.C.20 (external causes),
    I.C.21.c.3, c.4, c.5 and c.8 (status, history, screening, follow-up) and Section IV (outpatient services) - word for
    word from CMS's PDF of the release's fiscal year (GUIDELINES, committed under guidelines/ with the source's url,
    size and sha256: ops' guidelines_extract.py's output, each run of white space one space);
(b) for every diagnosis the first coder proposed, the Tabular List's instructional notes on its code's chain - its
    chapter's, its block's, its category's and every level down to the code itself (includes, inclusion terms,
    excludes1, excludes2, code first, use additional code, code also, notes, the seventh character's note) - as CMS's
    XML writes them;
(c) for every such diagnosis, the Alphabetic Index entry it was coded from, as the first coder named it (its
    "index_entry": the main term, then each subterm, comma-separated): the main term - in the Index, else the External
    Cause Index; "Neoplasm, ..." the Neoplasm Table - with its first level of subterms (bounded: a main term with more
    than MAX_SUBTERMS lists the named one alone), each deeper level of the named path, and each cross-reference the
    path's last term makes followed once (a Neoplasm Table row and the rows under it, or the main term it names).

Facts, never rules (D358, D568): nothing here holds, drops, adds, changes or annotates a line, nothing reads the note -
the Index entry is the one the first coder named, as it named it - and nothing but the checker's request reads what it
renders (studio.jobs is its one importer). The Table-and-Index archives are CMS's own (TABLES: each pinned by name, size
and sha256), placed by the installer in the files volume as reference/<sha256>.zip (ops/install.py's icd10cm-tables
phase), read once a process and held to their sha256; an archive not installed - or a release with none - gives (b) and
(c) nothing, and the guidelines alone are given. A part longer than MAX_PART_CHARS is not given at all (a line says so),
never cut, so no official text is ever given in part.
"""
from __future__ import annotations

import functools
import hashlib
import io
import json
import logging
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Optional

from django.conf import settings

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
MEMBER = 'Table and Index/icd10cm_{kind}_{year}.xml'  # kind: tabular, index, eindex, neoplasm
NOTE_KINDS = (('includes', 'Includes'), ('inclusionTerm', 'Inclusion terms'), ('excludes1', 'Excludes1'),
              ('excludes2', 'Excludes2'), ('codeFirst', 'Code first'), ('useAdditionalCode', 'Use additional code'),
              ('codeAlso', 'Code also'), ('notes', 'Note'), ('sevenChrNote', 'Seventh character'))
TABLE_COLUMNS = {2: 'Malignant Primary', 3: 'Malignant Secondary', 4: 'Ca in situ', 5: 'Benign',
                 6: 'Uncertain Behavior', 7: 'Unspecified Behavior'}
MAX_SUBTERMS = 60
MAX_PART_CHARS = 12000
HEADING = ("Official ICD-10-CM text for the date of service {day} (CMS's own words; the release in force, {release}): "
           "the Official Guidelines' sections below, and for each of the first coder's diagnoses the Tabular List's "
           "instructional notes on its code and the Alphabetic Index entry it was coded from, as the first coder named "
           "it - reference, not advice.")
GUIDELINES_LINE = 'ICD-10-CM Official Guidelines for Coding and Reporting {fy}, section {id}: {text}'
NOTES_HEAD = '{line} {code}, the Tabular List on its code:'
NOTES_NONE = '{line} {code}: the Tabular List has no such code.'
INDEX_HEAD = '{line} {code}, the {index} entry the first coder named ("{entry}"):'
INDEX_NONE = '{line} {code}: the first coder named no Index entry the Index holds ("{entry}").'
TOO_LONG = '{line} {code}: {what} is longer than this block gives ({chars} characters) and is not given.'
SEVERAL = 'Several main terms begin with these words, and the named path chooses none of them: {titles}'
GIVEN_ABOVE = '{name}: as given above'
OVER_BOUND = '{line} {code}: not given - the block has reached its bound of {bound} characters.'
LABELS = (HEADING, GUIDELINES_LINE, NOTES_HEAD, NOTES_NONE, INDEX_HEAD, INDEX_NONE, TOO_LONG, SEVERAL, GIVEN_ABOVE,
          OVER_BOUND)
MAX_BLOCK_CHARS = 100000  # the whole block's bound: a diagnosis's parts past it are not given (a line says so)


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


def _normal(text: str) -> str:
    """A title as the lookups compare it: its nonessential modifiers in parentheses dropped, lower case, one space."""
    return ' '.join(re.sub(r'\([^)]*\)', ' ', text or '').lower().split()).strip(' ,')


def _title(element) -> str:
    title = element.find('title')
    if title is None:
        return ''
    return ' '.join(' '.join(part.strip() for part in title.itertext()).split())


def _index_node(element) -> dict:
    node = {'title': _title(element), 'children': [_index_node(child) for child in element.findall('term')]}
    for key in ('code', 'see', 'seeAlso', 'manif'):
        found = element.find(key)
        if found is not None and ''.join(found.itertext()).strip():
            node[key] = ' '.join(''.join(found.itertext()).split())
    cells = {int(cell.get('col')): ' '.join(''.join(cell.itertext()).split()) for cell in element.findall('cell')}
    if cells:
        node['cells'] = cells
    return node


def _notes(element) -> list:
    """[(label, [note, ...])] of ``element``'s own instructional notes, in NOTE_KINDS' order."""
    out = []
    for kind, label in NOTE_KINDS:
        texts = [' '.join(''.join(note.itertext()).split()) for found in element.findall(kind)
                 for note in found.findall('note')]
        if texts:
            out.append((label, texts))
    return out


def parse_tables(members: dict) -> dict:
    """The compact reading of a Table-and-Index archive's four XML members (``members``: kind -> bytes): the Tabular
    List's chain of every code (key: the code without its dot, upper case) - [(name, description, notes)] from its
    chapter down -, and the Alphabetic Index's, the External Cause Index's and the Neoplasm Table's main terms, each a
    tree of terms, keyed by _normal(title) and, where that differs, by the title's first comma part."""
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
    out = {'chains': chains}
    for kind in ('index', 'eindex', 'neoplasm'):
        mains = {}
        root = ET.fromstring(members[kind])
        for letter in root.findall('letter'):
            for main in letter.findall('mainTerm'):
                node = _index_node(main)
                for key in {_normal(node['title']), _normal(node['title'].split(',')[0])}:
                    mains.setdefault(key, []).append(node)
        out[kind] = mains
    return out


@functools.lru_cache(maxsize=3)
def tables(version: str) -> Optional[dict]:
    """The installed Table-and-Index archive of release ``version`` (TABLES), read and held to its pinned size and
    sha256 once a process: parse_tables' reading, or None - no pin for the release, no archive at
    STATE_DIR/reference/<sha256>.zip, or one that is not the pinned file (logged)."""
    pinned = TABLES.get(version)
    if pinned is None:
        return None
    path = Path(settings.STATE_DIR) / 'reference' / f"{pinned['sha256']}.zip"
    try:
        data = path.read_bytes()
    except OSError:
        log.info('the ICD-10-CM Table-and-Index archive of %s is not installed', version)
        return None
    if len(data) != pinned['size'] or hashlib.sha256(data).hexdigest() != pinned['sha256']:
        log.warning('the ICD-10-CM Table-and-Index archive of %s is not the pinned file: not read', version)
        return None
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        members = {kind: archive.read(MEMBER.format(kind=kind, year=pinned['year']))
                   for kind in ('tabular', 'index', 'eindex', 'neoplasm')}
    return parse_tables(members)


def _line(node: dict, depth: int, table: bool = False) -> str:
    parts = [node['title']]
    if table and node.get('cells'):
        parts.append('; '.join(f'{TABLE_COLUMNS[col]} {value}' for col, value in sorted(node['cells'].items())
                               if col in TABLE_COLUMNS))
    for key, word in (('code', ''), ('manif', ''), ('see', '- see '), ('seeAlso', '- see also ')):
        if key in node:
            parts.append(f'{word}{node[key]}' if key != 'manif' else f'[{node[key]}]')
    return '  ' * depth + ' '.join(part for part in parts if part)


def _level(node: dict, depth: int, named: Optional[str], table: bool) -> list:
    """``node``'s line, then its subterms' lines a level deeper - all of them, or the one ``named`` alone when it has
    more than MAX_SUBTERMS."""
    lines = [_line(node, depth, table)]
    children = node['children']
    if len(children) > MAX_SUBTERMS:
        kept = [child for child in children if named is not None and _normal(child['title']) == _normal(named)]
        lines += [_line(child, depth + 1, table) for child in kept]
        lines.append('  ' * (depth + 1) + f'({len(children) - len(kept)} more subterms not listed)')
    else:
        lines += [_line(child, depth + 1, table) for child in children]
    return lines


def _main_and_path(mains: dict, parts: list):
    """The main term the longest leading comma parts name, and the subterm parts left; (None, parts) when none. Where
    several main terms share those words (a title's first comma part: "Fracture" begins "Fracture, burst", "Fracture,
    pathological" and "Fracture, traumatic"), the one whose title is exactly those words, else the one alone whose
    subterms hold the next named part; with neither, ([candidates], rest) - the lookup then names them and gives no
    entry, never one chosen by its place in the file."""
    for cut in range(len(parts), 0, -1):
        key = _normal(', '.join(parts[:cut]))
        found = mains.get(key)
        if not found:
            continue
        rest = parts[cut:]
        if len(found) == 1:
            return found[0], rest
        exact = [node for node in found if _normal(node['title']) == key]
        nexts = [node for node in found if rest and any(_normal(child['title']) == _normal(rest[0])
                                                        for child in node['children'])]
        if len(exact) == 1:
            return exact[0], rest
        if len(nexts) == 1:
            return nexts[0], rest
        return list(found), rest
    return None, parts


def index_entry(found: dict, entry: str, code: str) -> tuple:
    """(the index's name, its lines) for the entry the first coder named, or (None, []): the External Cause Index
    first for an external cause code (V00-Y99), the Alphabetic Index first otherwise, the Neoplasm Table for an entry
    that begins "Neoplasm"; the main term's level, each named subterm's level down the path, and the path's last
    term's cross-references followed once."""
    parts = [part.strip() for part in (entry or '').split(',') if part.strip()]
    if not parts:
        return None, []
    order = ['eindex', 'index'] if re.match(r'[V-Y]', code or '') else ['index', 'eindex']
    if _normal(parts[0]).startswith('neoplasm'):
        order = ['neoplasm'] + order
    names = {'index': 'Alphabetic Index', 'eindex': 'External Cause Index', 'neoplasm': 'Neoplasm Table'}
    for kind in order:
        main, rest = _main_and_path(found[kind], parts)
        if main is None and kind == 'neoplasm':
            main, rest = (found['neoplasm'].get('neoplasm') or [None])[0], parts[1:]
        if main is None:
            continue
        if isinstance(main, list):  # several main terms begin so, and the named path chooses none of them
            return names[kind], [SEVERAL.format(titles='; '.join(node['title'] for node in main))]
        table = kind == 'neoplasm'
        lines = _level(main, 0, rest[0] if rest else None, table)
        last, depth = main, 0
        for part in rest:
            node = next((child for child in last['children'] if _normal(child['title']) == _normal(part)), None)
            if node is None:
                break
            last, depth = node, depth + 1
            lines += _level(node, depth, None, table)[1:] if node['children'] else []
        for key in ('see', 'seeAlso'):
            target = last.get(key)
            if not target:
                continue
            target_parts = [part.strip() for part in target.split(',')]
            if _normal(target_parts[0]).startswith('neoplasm'):
                row = (found['neoplasm'].get('neoplasm') or [None])[0]
                for part in target_parts[1:]:
                    nxt = next((child for child in (row or {}).get('children', ())
                                if _normal(child['title']) == _normal(part)), None)
                    if nxt is None:
                        break
                    row = nxt
                if row is not None:
                    lines += [f'{key}: Neoplasm Table'] + _level(row, 1, None, True)
            else:
                hop, _ = _main_and_path(found['index'], target_parts)
                if isinstance(hop, dict):
                    lines += [f'{key}: ' + _line(hop, 0)]
        return names[kind], lines
    return None, []


def tabular_notes(found: dict, code: str, given: Optional[set] = None) -> Optional[list]:
    """The lines of ``code``'s chain in the Tabular List - each level's name, description and notes - or None when the
    Tabular List holds neither the code nor any code it begins with: a code with a seventh character or a placeholder X
    (S42.255A, W19.XXXA) reads the chain of the longest code it begins with that the List holds (S42.255, W19), whose
    notes the seventh character's own note is among."""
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


def checker_block(rows: list, version: str, day) -> str:
    """The checker's block for a round's diagnoses ``rows`` - [(line, code, the index entry its read named or None)] -
    under the release ``version`` in force on ``day``: HEADING, the guidelines' sections of the release's fiscal year,
    then each row's Tabular notes and Index entry (from the installed archive; none installed, none given). '' when
    the release has no guidelines file."""
    fy = fiscal_year(version)
    book = guidelines(fy) if fy else None
    if book is None:
        return ''
    lines = [HEADING.format(day=day.isoformat() if day else 'not given', release=version)]
    lines += [GUIDELINES_LINE.format(fy=fy, id=section['id'], text=section['text']) for section in book['sections']]
    found = tables(version)
    if found is None:
        return '\n'.join(lines)
    given = set()
    for line, code, entry in rows:
        notes = tabular_notes(found, code, given)
        parts = [_bounded(([NOTES_HEAD.format(line=line, code=code)] + notes) if notes
                          else [NOTES_NONE.format(line=line, code=code)], line, code, 'the Tabular List on its code')]
        if entry:
            index, entry_lines = index_entry(found, entry, code)
            if index is None:
                parts.append([INDEX_NONE.format(line=line, code=code, entry=' '.join(entry.split()))])
            else:
                parts.append(_bounded([INDEX_HEAD.format(line=line, code=code, index=index,
                                                         entry=' '.join(entry.split()))] + entry_lines,
                                      line, code, 'the Index entry'))
        for part in parts:
            if len('\n'.join(lines + part)) > MAX_BLOCK_CHARS:
                lines.append(OVER_BOUND.format(line=line, code=code, bound=MAX_BLOCK_CHARS))
                break
            lines += part
    return '\n'.join(lines)


def _bounded(part: list, line: str, code: str, what: str) -> list:
    chars = len('\n'.join(part))
    return part if chars <= MAX_PART_CHARS else [TOO_LONG.format(line=line, code=code, what=what, chars=chars)]
