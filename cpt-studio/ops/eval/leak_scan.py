"""The canary and sealed-id leak scan (FEATURES-SPEC R3-18, 8.2 A4, 8.4 before each pair; D-F-46, D-F-54): every canary
of every sealed document, and every sealed id, looked for on the surfaces where none may be - the test instance's logs,
the walk's logs, the export's audit and security rows, the repository's files, the lane folders and the briefs - in
the forms a leak takes: as written with case, white space and compatibility forms aside (NFKC); JSON-escaped (Python's
ensure_ascii writes U+00E9 as an escape), and a JSON-line log's escaped line break or tab read as the white space it
stands for; URL-encoded (a query string or an access log); a date's other common writings (a date canary written ISO
or US is looked for in both, padded or not, and as eight digits); and a long run of digits (a phone, a member id) as
its digits alone or with up to three non-word characters between any two of them (555-010-2468, +1 555 010 2468).

Ids and counts only: which canary (its document's id and its position, c1, c2 ...) was found how often on which surface,
never the canary or the text around it. A surface whose own name holds a canary or a sealed id is reported by its
index, its path withheld.

Command line (the lead's, before each pair and after the program):

    python -B ops/eval/leak_scan.py --canaries CANARIES.json [--ids IDS.json] [--text PATH ...] \
        [--export-audit EXPORT.json ...] [--all] [--out RESULT.json]

CANARIES.json is {"<doc id>": ["<canary>", ...], ...}, the seal's (never committed); IDS.json is {"ids": [...]}.
``--text`` scans a file, or every regular file under a folder (symlinks inside a folder are not followed; .git,
node_modules and __pycache__ are skipped unless ``--all``). A surface never read is never "nothing found" (finding
M-r1-falsegreen-7): a named path that is a symlink (never followed), missing, or neither a file nor a folder, a folder
that cannot be listed, a named folder holding no regular file, a file that cannot be read and a file over 64 MiB are
each listed as unread. ``--export-audit`` scans an export's ids-only parts: the audit rows' data, the security rows'
data and the instance block - read as the strings they hold, keys and values, so a stored line break is white space
and never the two characters JSON writes for it - and each run's error text, each row its own text; its content parts
(the document, quotes, answers, final messages) are the record itself, not a leak surface. The result names when it
was scanned (``scanned_at``, UTC), which the judge holds after the program's last paid run (A4). Exit 0 when every
surface was read and nothing is found, 1 when anything is found, 2 when a surface was not read or the scan could not
run.
"""
from __future__ import annotations

import argparse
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
    if parts:  # every writing of the same day, whichever way the canary was written
        year, month, day = parts
        found |= {f'{year:04d}-{month:02d}-{day:02d}', f'{year:04d}{month:02d}{day:02d}',
                  f'{month:02d}/{day:02d}/{year:04d}', f'{month}/{day}/{year:04d}',
                  f'{month:02d}-{day:02d}-{year:04d}', f'{month}-{day}-{year:04d}',
                  f'{month:02d}.{day:02d}.{year:04d}', f'{month}.{day}.{year:04d}'}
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


def leaves(value):
    """Every key and every scalar of a decoded JSON value, as strings, in order: what a row's data says, read as the
    strings it holds - never as its JSON text, where a kept line break is the two characters backslash and n."""
    if isinstance(value, dict):
        for key, item in value.items():
            yield str(key)
            yield from leaves(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from leaves(item)
    elif value is not None:
        yield str(value)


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


def _named(path: Path, everything: bool):
    """What one named --text path gives: (path, None) for each regular file to read, and (path, why) for each place
    that cannot be read - the named path a symlink (never followed), missing, or neither a file nor a folder; a folder
    that cannot be listed; a named folder holding no regular file; a file that cannot be checked."""
    try:
        if path.is_symlink():
            yield path, 'a symlink, not followed'
            return
        if not path.exists():
            yield path, 'missing'
            return
        if path.is_file():
            yield path, None
            return
        if not path.is_dir():
            yield path, 'neither a file nor a folder'
            return
    except OSError as exc:
        yield path, f'cannot be checked ({type(exc).__name__})'
        return
    unlisted, read = [], 0
    for root, folders, names in os.walk(path, followlinks=False, onerror=unlisted.append):
        if not everything:
            folders[:] = [name for name in folders if name not in SKIPPED_FOLDERS]
        for name in sorted(names):
            candidate = Path(root) / name
            try:
                regular = candidate.is_file() and not candidate.is_symlink()
            except OSError as exc:
                yield candidate, f'cannot be checked ({type(exc).__name__})'
                continue
            if regular:
                read += 1
                yield candidate, None
    for error in unlisted:
        yield Path(getattr(error, 'filename', None) or path), f'a folder that cannot be listed ({type(error).__name__})'
    if not read and not unlisted:
        yield path, 'a folder holding no regular file'


def export_audit_parts(export: dict) -> list:
    """The ids-only parts of an export (export_round.py), each its own text: the instance block, every security and
    audit row's data (its decoded strings, keys and values), every audit row's event and every run's error text."""
    parts = [' '.join(leaves(export.get('instance')))]
    for row in export.get('security_events') or []:
        parts.append(' '.join(leaves((row or {}).get('data'))))
    for encounter in export.get('encounters') or []:
        for row in (encounter or {}).get('audit') or []:
            parts.append(' '.join(leaves((row or {}).get('data'))))
            parts.append(str((row or {}).get('event') or ''))
        for run in (encounter or {}).get('runs') or []:
            parts.append(str((run or {}).get('error') or ''))
    return parts


def scan(canaries: dict, ids: list | None = None, *, texts=(), exports=(), everything: bool = False) -> dict:
    """Every secret over every surface; the hits and the unread surfaces, ids and counts only."""
    secrets = _secrets(canaries, ids or [])
    surfaces, hits, unread = [], [], []

    def look(surface_id, texts):
        # each text folded as it is and with a JSON string's escaped white space read as white space (a JSON-line log),
        # and the larger count of the two taken, so one place is never counted twice
        folded = [(fold(text), fold(_ESCAPED_SPACE.sub(' ', text))) for text in texts]
        for kind, doc_id, label, wanted, shapes in secrets:
            found = sum(max(count_in(one, wanted, shapes), count_in(two, wanted, shapes)) for one, two in folded)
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
        canaries = json.loads(Path(args.canaries).read_text(encoding='utf-8'))
        ids = json.loads(Path(args.ids).read_text(encoding='utf-8')).get('ids', []) if args.ids else []
        if not isinstance(canaries, dict):
            raise ValueError('the canaries file is a mapping of document ids to lists')
        out = scan(canaries, ids, texts=args.text, exports=args.export_audit, everything=args.all)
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
