"""The canary and sealed-id leak scan (FEATURES-SPEC R3-18, 8.2 A4, 8.4 before each pair; D-F-46, D-F-54): every canary
of every sealed document, and every sealed id, looked for on the surfaces where none may be - the test instance's logs,
the walk's logs, the export's audit and security rows, the repository's files, the lane folders and the briefs - in
the forms a leak takes: as written with case, white space and compatibility forms aside (NFKC); JSON-escaped (Python's
ensure_ascii writes U+00E9 as an escape), and a JSON-line log's escaped line break or tab read as the white space it
stands for; URL-encoded (a query string or an access log); a date's other common writings (a date canary written ISO
or US is looked for in both, its month and its day each padded or not, and as eight digits; finding M-r2-repairs-7);
and a long run of digits (a phone, a member id) as its digits alone or with up to three non-word characters between any
two of them (555-010-2468, +1 555 010 2468).

Ids and counts only: which canary (its document's id and its position, c1, c2 ...) was found how often on which surface,
never the canary or the text around it. A surface whose own name holds a canary or a sealed id is reported by its
index, its path withheld.

Command line (the lead's, before each pair and after the program):

    python -B ops/eval/leak_scan.py --canaries CANARIES.json [--ids IDS.json] [--text PATH ...] \
        [--export-audit EXPORT.json ...] [--all] [--out RESULT.json]

CANARIES.json is {"<doc id>": ["<canary>", ...], ...}, the seal's (never committed); IDS.json is {"ids": [...]}.
``--text`` scans a file, or every regular file under a folder (.git, node_modules and __pycache__ are skipped unless
``--all``). A surface never read is never "nothing found" (findings M-r1-falsegreen-7, M-r2-repairs-4): a named path
that is a symlink (never followed), missing, or neither a file nor a folder, a folder that cannot be listed, a named
folder holding no regular file, a file that cannot be read and a file over 64 MiB are each listed as unread; so is
every entry inside a folder that is not a regular file - a symlink to a file or a folder (never followed) or a dangling
one, a FIFO, a socket, a device - each listed with its name checked, unless it is a symlink whose target the same walk
reads where it lies (a regular file or a folder under the named folder, outside the skipped ones: a log rotation's
'current' link), which is listed with its name checked and no unread row. ``--export-audit`` scans an export's ids-only
parts: the audit rows' data, the security rows' data and the instance block - read as the strings they hold, keys and
values, and their values alone (a name stored in parts across two fields: finding M-r2-repairs-7), so a stored line
break is white space and never the two characters JSON writes for it - and each run's error text, each row its own text;
its content parts (the document, quotes, answers, final messages) are the record itself, not a leak surface. The result
names when it was scanned (``scanned_at``, UTC), which the judge holds after the program's last paid run (A4), and the
sha256 of the canaries file it looked for (``canaries_sha256``), which the judge holds to the sealed one the acceptance
file commits (gate.canaries_sha256; finding M-r2-repairs-6). Exit 0 when every surface was read and nothing is found,
1 when anything is found, 2 when a surface was not read or the scan could not run.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote, quote_plus

RESULT_SCHEMA = 'cpt-studio-eval-leak-scan@1'
MAX_BYTES = 64 * 1024 * 1024
SKIPPED_FOLDERS = frozenset({'.git', 'node_modules', '__pycache__'})
ISO_DATE = re.compile(r'(\d{4})-(\d{1,2})-(\d{1,2})')
US_DATE = re.compile(r'(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})')
MIN_DIGITS = 7
MAX_SEPARATORS = 3  # non-word characters a digit run is looked for with between any two of its digits
_ESCAPED_SPACE = re.compile(r'\\[nrtbf]|\\u000[9a-dA-D]')  # JSON's escaped white space, as a JSON-line log writes it
READ_WHERE_IT_LIES = 'a symlink whose target this walk reads where it lies'  # listed, its name checked, never unread


def fold(text: str) -> str:
    """NFKC, case folded, every run of white space one space."""
    return ' '.join(unicodedata.normalize('NFKC', text).casefold().split())


def _date_parts(secret: str):
    """(year, month, day) of a secret written as a date - ISO (1955-05-16) or US (05/16/1955, 5-16-1955, 05.16.1955) -
    or None."""
    match = ISO_DATE.fullmatch(secret)
    if match:
        year, month, day = (int(part) for part in match.groups())
    else:
        match = US_DATE.fullmatch(secret)
        if match is None:
            return None
        month, day, year = (int(part) for part in match.groups())
    return (year, month, day) if 1 <= month <= 12 and 1 <= day <= 31 else None


def forms(secret: str) -> set:
    """The folded forms a canary or a sealed id is looked for in (a digit run's separated writings: patterns())."""
    secret = secret.strip()
    found = {fold(secret)}
    found.add(fold(json.dumps(secret, ensure_ascii=True)[1:-1]))
    found.add(fold(quote(secret, safe='')))
    found.add(fold(quote_plus(secret, safe='')))
    parts = _date_parts(secret)
    if parts:  # every writing of the same day, whichever way the canary was written: ISO and US, the month and the
        # day each padded or not (finding M-r2-repairs-7: 1955-5-16 is the day 1955-05-16 is), and eight digits
        year, month, day = parts
        months, days = {f'{month:02d}', f'{month}'}, {f'{day:02d}', f'{day}'}
        found.add(f'{year:04d}{month:02d}{day:02d}')
        found |= {f'{year:04d}-{one}-{two}' for one in months for two in days}
        found |= {f'{one}{mark}{two}{mark}{year:04d}' for one in months for two in days for mark in '/-.'}
    digits = ''.join(char for char in secret if char.isdigit())
    if len(digits) >= MIN_DIGITS and digits != secret:
        found.add(digits)
    return {item for item in found if item}


def patterns(secret: str) -> list:
    """A long run of digits (a phone, a member id: at least MIN_DIGITS) looked for with up to MAX_SEPARATORS non-word
    characters between any two of its digits - 555-010-2468, 555.010.2468, +1 555 010 2468, (555)010-2468 - a structure,
    never a list of punctuations; [] for anything else."""
    digits = [char for char in fold(secret) if char.isdigit()]
    if len(digits) < MIN_DIGITS:
        return []
    return [re.compile(f'[^\\w]{{0,{MAX_SEPARATORS}}}'.join(re.escape(char) for char in digits))]


def count_in(text: str, wanted: set, shapes=()) -> int:
    """How often a secret occurs in a folded text: every place one of its forms or patterns matches, left to right,
    places that overlap counted once."""
    spans = []
    for form in wanted:
        at = text.find(form)
        while at >= 0:
            spans.append((at, at + len(form)))
            at = text.find(form, at + len(form))
    for pattern in shapes:
        spans.extend(match.span() for match in pattern.finditer(text) if match.end() > match.start())
    total, reach = 0, -1
    for start, end in sorted(spans):
        if start >= reach:
            total += 1
        reach = max(reach, end)
    return total


def leaves(value, keys=True):
    """Every key (unless ``keys`` is False) and every scalar of a decoded JSON value, as strings, in order: what a row's
    data says, read as the strings it holds - never as its JSON text, where a kept line break is the two characters
    backslash and n. Read both ways, a name stored in parts across two fields ({"given": ..., "family": ...}) is found
    in the values alone, where its keys no longer stand between its parts (finding M-r2-repairs-7)."""
    if isinstance(value, dict):
        for key, item in value.items():
            if keys:
                yield str(key)
            yield from leaves(item, keys)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from leaves(item, keys)
    elif value is not None:
        yield str(value)


def data_texts(value) -> tuple:
    """One row's data as the two texts a canary is looked for in: its keys and values, and its values alone."""
    return ' '.join(leaves(value)), ' '.join(leaves(value, keys=False))


def _secrets(canaries: dict, ids: list) -> list:
    """(kind, doc id or None, label, forms, patterns) for every canary and sealed id."""
    out = []
    for doc_id, values in sorted((canaries or {}).items()):
        for index, value in enumerate(values if isinstance(values, list) else []):
            if isinstance(value, str) and value.strip():
                out.append(('canary', doc_id, f'c{index + 1}', forms(value), patterns(value)))
    for index, value in enumerate(ids or []):
        if isinstance(value, str) and value.strip():
            out.append(('id', None, f'i{index + 1}', forms(value), patterns(value)))
    return out


def _read_where_it_lies(link: Path, top: Path, everything: bool) -> bool:
    """Whether a symlink inside the named folder ``top`` leads where the same walk reads: its strict target under
    ``top`` - outside the skipped folders unless ``everything`` - and a regular file or a folder."""
    try:
        target = link.resolve(strict=True)
        inside = target.relative_to(top.resolve(strict=True))
        kind = target.is_file() or target.is_dir()
    except (OSError, ValueError, RuntimeError):  # dangling, a loop, outside the named folder
        return False
    return kind and (everything or not any(part in SKIPPED_FOLDERS for part in inside.parts))


def _named(path: Path, everything: bool):
    """What one named --text path gives: (path, None) for each regular file to read, and (path, why) for each place
    that cannot be read - the named path a symlink (never followed), missing, or neither a file nor a folder; a folder
    that cannot be listed; a named folder holding no regular file; a file that cannot be checked; an entry inside the
    folder that is not a regular file (a symlink, a FIFO, a socket, a device: finding M-r2-repairs-4) - and
    (path, READ_WHERE_IT_LIES) for a symlink whose target the walk reads anyway (listed, its name checked)."""
    try:
        if path.is_symlink():
            yield path, 'a symlink, not followed'
            return
        if path.is_file():
            yield path, None
            return
        if not path.is_dir():
            yield path, 'neither a file nor a folder' if path.exists() else 'missing'
            return
    except OSError as exc:
        yield path, f'cannot be checked ({type(exc).__name__})'
        return
    unlisted, read = [], 0
    for root, folders, names in os.walk(path, followlinks=False, onerror=unlisted.append):
        if not everything:
            folders[:] = [name for name in folders if name not in SKIPPED_FOLDERS]
        for name in sorted(folders):  # a symlink to a folder: os.walk lists it here and never walks it
            candidate = Path(root) / name
            if candidate.is_symlink():
                yield candidate, (READ_WHERE_IT_LIES if _read_where_it_lies(candidate, path, everything)
                                  else 'a symlink, not followed')
        for name in sorted(names):
            candidate = Path(root) / name
            try:
                link = candidate.is_symlink()
                regular = not link and candidate.is_file()
            except OSError as exc:
                yield candidate, f'cannot be checked ({type(exc).__name__})'
                continue
            if regular:
                read += 1
                yield candidate, None
            elif link:  # to a file, or dangling: never followed, its name checked
                yield candidate, (READ_WHERE_IT_LIES if _read_where_it_lies(candidate, path, everything)
                                  else 'a symlink, not followed')
            else:  # a FIFO, a socket, a device
                yield candidate, 'neither a file nor a folder'
    for error in unlisted:
        yield Path(getattr(error, 'filename', None) or path), f'a folder that cannot be listed ({type(error).__name__})'
    if not read and not unlisted:
        yield path, 'a folder holding no regular file'


def export_audit_parts(export: dict) -> list:
    """The ids-only parts of an export (export_round.py), each its own text: the instance block, every security and
    audit row's data (its decoded strings, keys and values), every audit row's event and every run's error text."""
    parts = [data_texts(export.get('instance'))]
    for row in export.get('security_events') or []:
        parts.append(data_texts((row or {}).get('data')))
    for encounter in export.get('encounters') or []:
        for row in (encounter or {}).get('audit') or []:
            parts.append(data_texts((row or {}).get('data')))
            parts.append(str((row or {}).get('event') or ''))
        for run in (encounter or {}).get('runs') or []:
            parts.append(str((run or {}).get('error') or ''))
    return parts


def scan(canaries: dict, ids: list | None = None, *, texts=(), exports=(), everything: bool = False) -> dict:
    """Every secret over every surface; the hits and the unread surfaces, ids and counts only."""
    secrets = _secrets(canaries, ids or [])
    surfaces, hits, unread = [], [], []

    def look(surface_id, texts):
        # each place a text, or the texts it is read as (a row's data: keys and values, values alone); each folded as
        # it is and with a JSON string's escaped white space read as white space (a JSON-line log), and the largest
        # count of a place's readings taken, so one place is never counted twice
        folded = [[fold(variant) for one in ((item,) if isinstance(item, str) else item)
                   for variant in (one, _ESCAPED_SPACE.sub(' ', one))] for item in texts]
        for kind, doc_id, label, wanted, shapes in secrets:
            found = sum(max(count_in(variant, wanted, shapes) for variant in variants) for variants in folded)
            if found:
                hits.append({'surface': surface_id, 'kind': kind, 'doc_id': doc_id, 'secret': label, 'count': found})

    def surface(path_text):
        surface_id = f's{len(surfaces) + 1}'
        named = any(count_in(fold(path_text), wanted, shapes) for _, _, _, wanted, shapes in secrets)
        surfaces.append({'id': surface_id, 'path': '(withheld: its name holds a secret)' if named else path_text,
                         'name_holds_a_secret': named})
        return surface_id

    for given in texts:
        for path, why in list(_named(Path(given), everything)):
            surface_id = surface(str(path))
            if why == READ_WHERE_IT_LIES:
                continue  # its target is read where it lies, in this same walk
            if why is not None:
                unread.append({'surface': surface_id, 'why': why})
                continue
            try:
                size = path.stat().st_size
                if size > MAX_BYTES:
                    unread.append({'surface': surface_id, 'why': 'larger than 64 MiB'})
                    continue
                look(surface_id, [path.read_bytes().decode('utf-8', 'replace')])
            except OSError as exc:
                unread.append({'surface': surface_id, 'why': type(exc).__name__})
    for given in exports:
        surface_id = surface(f'{given} (audit, security, instance, run errors)')
        try:
            look(surface_id, export_audit_parts(json.loads(Path(given).read_text(encoding='utf-8'))))
        except (OSError, ValueError) as exc:
            unread.append({'surface': surface_id, 'why': type(exc).__name__})
    for item in surfaces:
        if item['name_holds_a_secret']:
            hits.append({'surface': item['id'], 'kind': 'name', 'doc_id': None, 'secret': 'in its name', 'count': 1})
    return {'schema': RESULT_SCHEMA, 'secrets': len(secrets), 'surfaces': surfaces, 'hits': hits, 'unread': unread,
            'leaks': sum(item['count'] for item in hits), 'scanned_at': datetime.now(timezone.utc).isoformat()}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description='Look for canaries and sealed ids where none may be (ids and counts out).')
    parser.add_argument('--canaries', required=True)
    parser.add_argument('--ids')
    parser.add_argument('--text', action='append', default=[])
    parser.add_argument('--export-audit', action='append', default=[])
    parser.add_argument('--all', action='store_true')
    parser.add_argument('--out')
    args = parser.parse_args(argv)
    try:
        raw = Path(args.canaries).read_bytes()  # read once: its sha256 is the very bytes scanned for
        canaries = json.loads(raw.decode('utf-8'))
        ids = json.loads(Path(args.ids).read_text(encoding='utf-8')).get('ids', []) if args.ids else []
        if not isinstance(canaries, dict):
            raise ValueError('the canaries file is a mapping of document ids to lists')
        out = scan(canaries, ids, texts=args.text, exports=args.export_audit, everything=args.all)
        out['canaries_sha256'] = hashlib.sha256(raw).hexdigest()  # held by the judge to gate.canaries_sha256 (A4)
    except (OSError, ValueError, AttributeError) as exc:
        print(f'not scanned: {type(exc).__name__}', file=sys.stderr)
        return 2
    text = json.dumps(out, indent=2, sort_keys=True) + '\n'
    if args.out:
        Path(args.out).write_text(text, encoding='utf-8')
    else:
        sys.stdout.write(text)
    print(f"{out['secrets']} secrets over {len(out['surfaces'])} surfaces: {out['leaks']} found, "
          f"{len(out['unread'])} unread", file=sys.stderr)
    return 1 if out['leaks'] else (2 if out['unread'] else 0)  # an unread surface is never "nothing found"


if __name__ == '__main__':
    sys.exit(main())
