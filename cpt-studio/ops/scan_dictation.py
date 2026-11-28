#!/usr/bin/env python3
"""Dictation Studio's own hygiene scan (DS-32, as revision 5's V1-D-14 corrects it).

    python3 ops/scan_dictation.py --page [--root CPT_STUDIO_DIR]
    python3 ops/scan_dictation.py --answer ANSWER.json [--own-text TEXT_FILE ...]

What the dictating doctor is shown never names the speech service or its models, and carries none of what the shared
customer denylist keeps off every customer surface (ops/verification/customer-denylist.json, read through
ops/scan_customer.py, its one reader, and never edited: V1-D-14).

- The speech service's and its models' names are this scan's own list (SPEECH_NAMES), never the shared file's
  provider_name rules and never studio.customer.NAMES or JOINED_NAMES: CPT Studio's coding review replaces those names at
  runtime (studio/customer.py), so a name added there would change what every practice reads, and the shared file is
  applied by the customer scan and ops/walk.cjs to CPT Studio's own surfaces. The two-word "eleven labs" is not listed:
  in the runtime filter it would turn "eleven labs were drawn" into "the system were drawn".
- --page reads the dictation page's template and its three static files whole, on the shared list's 'bundle' surface,
  with this scan's names.
- --answer reads one Dictation API answer (JSON): every key and string value on the shared list's 'json' surface (its
  forbidden keys included), with this scan's names. A string that is part of the dictation's own words (its transcript,
  its note, its typed fields: the --own-text files) is a quotation of the doctor and is exempt, as the customer scan
  exempts the document's own words; keys are always read.

It prints each hit's rule, severity, surface and place (never the text around it) and exits 1 on any hard hit, 0 when
there is none. No step is added to ops/walk.cjs (release 3's lane M's).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import scan_customer  # noqa: E402 - the shared denylist's one reader: its patterns, allowed strings and forbidden keys

# (rule id, pattern, case-sensitive): ASCII-only as the shared list is read; a case-sensitive rule reads a capitalized name
# joined to a word by its case alone, as the shared provider_name_joined does
SPEECH_NAMES = (
    ('speech_service_name', r'(?<![a-z0-9])(?:elevenlabs|eleven_labs|eleven-labs|xi-api-key)(?![a-z0-9])', False),
    ('speech_service_joined', r'ElevenLabs(?=[A-Z])|(?<=[a-z])ElevenLabs|(?<=[a-z])Elevenlabs', True),
    ('speech_model_id', r'\bscribe[_-]?v\d', False),
)
NAME_RULES = [(rule, re.compile(source, re.ASCII if case_sensitive else re.ASCII | re.IGNORECASE))
              for rule, source, case_sensitive in SPEECH_NAMES]
PAGE_FILES = ('dictation/templates/dictation/page.html', 'dictation/static/dictation/dictation.js',
              'dictation/static/dictation/dictation-worklet.js', 'dictation/static/dictation/dictation.css')


def name_hits(text, surface: str, where: str, own_text: str = '') -> list:
    """This scan's own names in one string; a string that is part of the dictation's own words is exempt (never on the
    page's own files)."""
    raw = text if isinstance(text, str) else ('' if text is None else str(text))
    if not raw.strip():
        return []
    if surface != 'bundle' and own_text and raw in own_text:
        return []
    return [{'id': rule, 'severity': 'hard', 'surface': surface, 'where': where}
            for rule, regex in NAME_RULES for _ in regex.finditer(raw)]


def scan_page(root) -> list:
    """Every hit on the page's own files, each read whole."""
    ctx = scan_customer.scan_context()
    hits = []
    for name in PAGE_FILES:
        text = (Path(root) / name).read_text(encoding='utf-8')
        scan_customer.scan_text(text, ctx, 'bundle', name, hits)
        hits += name_hits(text, 'bundle', name)
    return hits


def scan_answer(answer, own_text=()) -> list:
    """Every hit in one Dictation API answer (see the module)."""
    text = '\n'.join(piece for piece in own_text if isinstance(piece, str) and piece)
    ctx = scan_customer.scan_context(document_text=text)
    hits = scan_customer.scan_json(answer, ctx)

    def walk(value, where):
        if isinstance(value, str):
            hits.extend(name_hits(value, 'json', where, text))
        elif isinstance(value, list):
            for index, item in enumerate(value):
                walk(item, f'{where}[{index}]')
        elif isinstance(value, dict):
            for key, item in value.items():
                hits.extend(name_hits(key, 'json', f'{where}.{key} (key)'))
                walk(item, f'{where}.{key}')
    walk(answer, '$')
    return hits


def hard(hits: list) -> list:
    return [hit for hit in hits if hit['severity'] == 'hard']


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description='Dictation Studio: no speech service or model name, and nothing the shared '
                                                 'customer denylist forbids, on the page or in an answer.')
    parser.add_argument('--page', action='store_true', help="scan the page's template and its three static files")
    parser.add_argument('--root', default=str(HERE.parent), help='the cpt-studio folder (default: this tree)')
    parser.add_argument('--answer', action='append', default=[], help='a Dictation API answer saved as JSON (repeatable)')
    parser.add_argument('--own-text', action='append', default=[],
                        help="a file holding the dictation's own words (transcript, note, typed fields), exempt as quotes")
    args = parser.parse_args(argv)
    if not args.page and not args.answer:
        parser.error('nothing to scan: give --page or --answer')
    hits = scan_page(args.root) if args.page else []
    own = [Path(name).read_text(encoding='utf-8') for name in args.own_text]
    for name in args.answer:
        hits += [{**hit, 'where': f'{name}:{hit["where"]}'}
                 for hit in scan_answer(json.loads(Path(name).read_text(encoding='utf-8')), own)]
    for hit in hits:
        print(json.dumps({key: hit[key] for key in ('id', 'severity', 'surface', 'where')}))
    print(f'scan_dictation: {len(hard(hits))} hard, {len(hits) - len(hard(hits))} soft')
    return 1 if hard(hits) else 0


if __name__ == '__main__':
    sys.exit(main())
