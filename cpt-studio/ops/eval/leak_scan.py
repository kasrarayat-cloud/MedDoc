"""The canary and sealed-id leak scan (FEATURES-SPEC R3-18, 8.2 A4, 8.4 before each pair; D-F-46, D-F-54): every canary
of every sealed document, and every sealed id, looked for on the surfaces where none may be - the test instance's logs,
the walk's logs, the export's audit and security rows, the repository's files, the lane folders and the briefs - in
the forms a leak takes: as written with case, white space and compatibility forms aside (NFKC); JSON-escaped (Python's
ensure_ascii writes U+00E9 as an escape); URL-encoded (a query string or an access log); a date's other common
writings; and a long run of digits (a phone, a member id) as its digits alone.

Ids and counts only: which canary (its document's id and its position, c1, c2 ...) was found how often on which surface,
never the canary or the text around it. A surface whose own name holds a canary or a sealed id is reported by its
index, its path withheld.

Command line (the lead's, before each pair and after the program):

    python -B ops/eval/leak_scan.py --canaries CANARIES.json [--ids IDS.json] [--text PATH ...] \
        [--export-audit EXPORT.json ...] [--all] [--out RESULT.json]

CANARIES.json is {"<doc id>": ["<canary>", ...], ...}, the seal's (never committed); IDS.json is {"ids": [...]}.
``--text`` scans a file, or every regular file under a folder (symlinks are not followed; .git, node_modules and
__pycache__ are skipped unless ``--all``; a file over 64 MiB is listed as unread). ``--export-audit`` scans an export's
ids-only parts: the audit rows' data, the security rows' data, the instance block and each run's error text - its
content parts (the document, quotes, answers, final messages) are the record itself, not a leak surface. Exit 0 when
nothing is found, 1 when anything is, 2 when the scan could not run.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import unicodedata
from pathlib import Path
from urllib.parse import quote, quote_plus

RESULT_SCHEMA = 'cpt-studio-eval-leak-scan@1'
MAX_BYTES = 64 * 1024 * 1024
SKIPPED_FOLDERS = frozenset({'.git', 'node_modules', '__pycache__'})
ISO_DATE = re.compile(r'(\d{4})-(\d{2})-(\d{2})')
MIN_DIGITS = 7


def fold(text: str) -> str:
    """NFKC, case folded, every run of white space one space."""
    return ' '.join(unicodedata.normalize('NFKC', text).casefold().split())


def forms(secret: str) -> set:
    """The folded forms a canary or a sealed id is looked for in."""
    secret = secret.strip()
    found = {fold(secret)}
    found.add(fold(json.dumps(secret, ensure_ascii=True)[1:-1]))
    found.add(fold(quote(secret, safe='')))
    found.add(fold(quote_plus(secret, safe='')))
    match = ISO_DATE.fullmatch(secret)
    if match:
        year, month, day = match.groups()
        found |= {f'{month}/{day}/{year}', f'{int(month)}/{int(day)}/{year}', f'{year}{month}{day}',
                  f'{month}-{day}-{year}', f'{month}.{day}.{year}'}
    digits = ''.join(char for char in secret if char.isdigit())
    if len(digits) >= MIN_DIGITS and digits != secret:
        found.add(digits)
    return {item for item in found if item}


def count_in(text: str, wanted: set) -> int:
    """Occurrences (left to right, without overlap) of every distinct form in a folded text."""
    total = 0
    for form in wanted:
        at = text.find(form)
        while at >= 0:
            total += 1
            at = text.find(form, at + len(form))
    return total


def _secrets(canaries: dict, ids: list) -> list:
    """(kind, doc id or None, label, forms) for every canary and sealed id."""
    out = []
    for doc_id, values in sorted((canaries or {}).items()):
        for index, value in enumerate(values if isinstance(values, list) else []):
            if isinstance(value, str) and value.strip():
                out.append(('canary', doc_id, f'c{index + 1}', forms(value)))
    for index, value in enumerate(ids or []):
        if isinstance(value, str) and value.strip():
            out.append(('id', None, f'i{index + 1}', forms(value)))
    return out


def _files(path: Path, everything: bool):
    if path.is_symlink():
        return
    if path.is_file():
        yield path
        return
    for root, folders, names in os.walk(path, followlinks=False):
        if not everything:
            folders[:] = [name for name in folders if name not in SKIPPED_FOLDERS]
        for name in sorted(names):
            candidate = Path(root) / name
            if candidate.is_file() and not candidate.is_symlink():
                yield candidate


def export_audit_text(export: dict) -> str:
    """The ids-only parts of an export (export_round.py), as one text: audit and security rows' data, the instance
    block, each run's error text."""
    parts = [json.dumps(export.get('instance'), ensure_ascii=False, sort_keys=True)]
    for row in export.get('security_events') or []:
        parts.append(json.dumps((row or {}).get('data'), ensure_ascii=False, sort_keys=True))
    for encounter in export.get('encounters') or []:
        for row in (encounter or {}).get('audit') or []:
            parts.append(json.dumps((row or {}).get('data'), ensure_ascii=False, sort_keys=True))
            parts.append(str((row or {}).get('event') or ''))
        for run in (encounter or {}).get('runs') or []:
            parts.append(str((run or {}).get('error') or ''))
    return '\n'.join(parts)


def scan(canaries: dict, ids: list | None = None, *, texts=(), exports=(), everything: bool = False) -> dict:
    """Every secret over every surface; the hits and the unread surfaces, ids and counts only."""
    secrets = _secrets(canaries, ids or [])
    surfaces, hits, unread = [], [], []

    def look(surface_id, text):
        folded = fold(text)
        for kind, doc_id, label, wanted in secrets:
            found = count_in(folded, wanted)
            if found:
                hits.append({'surface': surface_id, 'kind': kind, 'doc_id': doc_id, 'secret': label, 'count': found})

    def surface(path_text):
        surface_id = f's{len(surfaces) + 1}'
        named = any(count_in(fold(path_text), wanted) for _, _, _, wanted in secrets)
        surfaces.append({'id': surface_id, 'path': '(withheld: its name holds a secret)' if named else path_text,
                         'name_holds_a_secret': named})
        return surface_id

    for given in texts:
        for path in _files(Path(given), everything):
            surface_id = surface(str(path))
            try:
                size = path.stat().st_size
                if size > MAX_BYTES:
                    unread.append({'surface': surface_id, 'why': 'larger than 64 MiB'})
                    continue
                look(surface_id, path.read_bytes().decode('utf-8', 'replace'))
            except OSError as exc:
                unread.append({'surface': surface_id, 'why': type(exc).__name__})
    for given in exports:
        surface_id = surface(f'{given} (audit, security, instance, run errors)')
        try:
            look(surface_id, export_audit_text(json.loads(Path(given).read_text(encoding='utf-8'))))
        except (OSError, ValueError) as exc:
            unread.append({'surface': surface_id, 'why': type(exc).__name__})
    for item in surfaces:
        if item['name_holds_a_secret']:
            hits.append({'surface': item['id'], 'kind': 'name', 'doc_id': None, 'secret': 'in its name', 'count': 1})
    return {'schema': RESULT_SCHEMA, 'secrets': len(secrets), 'surfaces': surfaces, 'hits': hits, 'unread': unread,
            'leaks': sum(item['count'] for item in hits)}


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
    return 1 if out['leaks'] else 0


if __name__ == '__main__':
    sys.exit(main())
