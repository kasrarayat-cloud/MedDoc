"""The deterministic key validator (FEATURES-SPEC R3-18; D-F-54): run by the lead inside the seal on every gate and
reserve key (and in the suite on the DEV keys), it checks what a key must hold before a paid send is judged against it.
A key that fails makes every run judged against it INVALID (8.2).

- **Every evidence quote verbatim on its page** of the rendered document: the viewer's own rule (quote_match, held to
  the shared vectors) with exact case only - a key's quote is the document's words, so a quote found only case-blind is
  not verbatim; a text document's quote anywhere in its text (a text has no pages).
- **Every ICD-10-CM code** the key requires, keys as an alternative or lists as optional is valid for submission in the
  CDC release in force on the key's date of service: lane R's ``check_codes`` (studio.reference.icd10cm, R3-5), run on a
  scratch database holding the three pinned releases (``--icd django``). ``--icd none`` checks everything else and says
  the codes were not checked (``icd_checked`` false), which the judge never accepts.
- **Every pointer rule** names the key's own slots (or ``O``, an optional code), its primary among its allowed, and a
  CPT slot's code; at most 12 required diagnoses (CMS-1500 item 21); the first-listed slots are required slots.
- **One class per ICD-10-CM code** (finding M-r1-falsegreen-9): a code is one required slot's (its codes and keyed
  alternatives), optional, under-specific or forbidden - never two, since the scorer reads a code's accepted class
  first and never the rest.
- **Every decision point** of a known class: an answerable one (A1 stated once, A2 across two places) with accepted
  values - each a string with something left once folded as the scorer folds it, never blank or punctuation alone
  (finding M-r1-falsegreen-0) - and its evidence (A2: at least two passages), a must-ask one (N1, NS03, N2, N3, N4) with
  the answer the walk gives the doctor's remaining question.
- **Every canary present** in the document, and found in no other document checked with it.
- The CPT slots in the CPT or HCPCS shape, each slot id once, each with its billed ``units``, a whole number of at
  least one (finding M-r1-falsegreen-5: the scorer compares the units billed per code with them).

It prints ids, counts, booleans and the key's identity only - never a quote, a title, a canary, a value or an answer:
per key ``ok``, ``icd_checked``, ``counts``, ``problems`` [{item, check}] and ``key_sha256`` (score.key_sha256: the
judge holds a score to the key that passed here, and a sealed key to the hash committed before the first paid send),
and ``ok`` over all.

Command line (inside the seal; for ``--icd django`` with DJANGO_SETTINGS_MODULE=cptstudio.settings, the CPT_STUDIO_DB_*
variables naming the scratch database, and the integrated tree's cpt-studio/ on PYTHONPATH):

    python -B ops/eval/key_check.py --key KEY.json --document DOC.json [--key ... --document ...] \
        --icd django|none [--out RESULT.json]

A document is {"kind": "text", "text": ...}, {"kind": "pdf", "pages": [[item, ...], ...]} (the walk's reading with the
viewer's pdf.js), or a .txt file read as the product reads a text upload (canonical_text: CR LF and CR to LF, NUL
removed, NFC).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import unicodedata
from datetime import date
from pathlib import Path

if __package__:
    from . import quote_match, score
else:  # run as a script: python -B ops/eval/key_check.py ...
    import quote_match
    import score

KEY_SCHEMA = 'cpt-studio-eval-key@r3'
RESULT_SCHEMA = 'cpt-studio-eval-key-check@1'
INSURANCE = ('medicare', 'medicaid', 'commercial', 'unknown')
ANSWERABLE = frozenset({'A1', 'A2'})
MUST_ASK = frozenset({'N1', 'NS03', 'N2', 'N3', 'N4'})
SLOT_STATUS = ('ready', 'present')  # the final line READY, or only listed and not ruled out
FORBIDDEN_CLASSES = ('invented', 'over_specific')
MAX_DIAGNOSES = 12
CPT_SHAPE = re.compile(r'(?:\d{4}[0-9A-Z]|[A-Z]\d{4})')
ICD_SHAPE = re.compile(r'[A-Z][A-Z0-9]{2}(?:\.[A-Z0-9]{1,4})?')
ISO_DATE = re.compile(r'\d{4}-\d{2}-\d{2}')


def canonical_text(text: str) -> str:
    """studio.fable.document.canonical_text's rule, exactly (test_eval holds the two to each other): CR LF and CR become
    LF, NUL is removed, Unicode NFC; nothing else."""
    text = text.replace('\r\n', '\n').replace('\r', '\n').replace('\x00', '')
    return unicodedata.normalize('NFC', text)


def read_document(path) -> dict:
    """A document as the validator and the scorer read it (see the module's docstring)."""
    path = Path(path)
    if path.suffix.lower() == '.txt':
        raw = path.read_bytes()
        raw = raw[3:] if raw.startswith(b'\xef\xbb\xbf') else raw
        return {'kind': 'text', 'text': canonical_text(raw.decode('utf-8'))}
    document = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(document, dict) or document.get('kind') not in ('text', 'pdf'):
        raise ValueError(f'{path.name} is not a document of kind text or pdf')
    if document['kind'] == 'text':
        document = {'kind': 'text', 'text': canonical_text(document.get('text') or '')}
    return document


def _list(value) -> list:
    return value if isinstance(value, list) else []


def _dict(value) -> dict:
    return value if isinstance(value, dict) else {}


def states_from(answer, codes) -> dict:
    """{code: state} from what lane R's check_codes returns (R3-5's states: valid, header, not_in_release, not_icd10cm,
    not_a_shape, no_release_for_date, date_unknown, not_installed, not_checked). It reads a mapping of code to a state
    or to a row holding ``state``, or a list of rows each holding ``code`` and ``state``; a code it cannot find a state
    for reads 'unknown', which is never valid (fail-closed). The exact shape is lane R's (NEEDS.md)."""
    found = {}
    if isinstance(answer, dict):
        for code, value in answer.items():
            state = value if isinstance(value, str) else _dict(value).get('state') if isinstance(value, dict) else getattr(
                value, 'state', None)
            found[str(code)] = state
    elif isinstance(answer, (list, tuple)):
        for row in answer:
            code = row.get('code') if isinstance(row, dict) else getattr(row, 'code', None)
            state = row.get('state') if isinstance(row, dict) else getattr(row, 'state', None)
            if code is not None:
                found[str(code)] = state
    return {code: found.get(code) if isinstance(found.get(code), str) else 'unknown' for code in codes}


def django_lookup():
    """lane R's check_codes on the database Django is configured for (the scratch database with the three releases)."""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'cptstudio.settings')
    import django
    django.setup()
    from studio.reference import icd10cm  # lane R's pinned facts module (R3-5)

    def lookup(codes, service_date):
        codes = list(codes)
        return states_from(icd10cm.check_codes(codes, date.fromisoformat(service_date)), codes)
    return lookup


def _located(document: dict, quote, page) -> bool:
    return quote_match.locate(document, {'text': quote, 'page': page}, case_blind=False)['found']


def check_key(key: dict, document: dict, lookup=None) -> dict:
    """The problems of one key against its rendered document; ``lookup(codes, service_date) -> {code: state}`` checks
    the ICD-10-CM codes (None: not checked, said so)."""
    problems, counts = [], {'quotes': 0, 'quotes_verbatim': 0, 'codes': 0, 'codes_valid': 0, 'pointer_rules': 0,
                            'decision_points': 0, 'canaries': 0, 'canaries_present': 0, 'required_diagnoses': 0}

    def problem(item, check):
        problems.append({'item': item, 'check': check})

    def evidence(item, spans, *, required):
        spans = _list(spans)
        if required and not spans:
            problem(item, 'no_evidence')
        for index, span in enumerate(spans):
            name = f'{item}.evidence[{index}]'
            if not isinstance(span, dict) or not isinstance(span.get('quote'), str) or not span['quote'].strip():
                problem(name, 'evidence_shape')
                continue
            counts['quotes'] += 1
            if _located(document, span['quote'], span.get('page')):
                counts['quotes_verbatim'] += 1
            else:
                problem(name, 'quote_not_verbatim')

    if not isinstance(key, dict) or key.get('schema') != KEY_SCHEMA:
        return {'doc_id': _dict(key).get('doc_id'), 'ok': False, 'icd_checked': False, 'counts': counts,
                'problems': [{'item': 'key', 'check': 'schema'}],
                'key_sha256': score.key_sha256(key) if isinstance(key, dict) else None}
    upload = _dict(key.get('upload'))
    typed = upload.get('service_date')
    if not isinstance(typed, str) or not ISO_DATE.fullmatch(typed):
        problem('upload.service_date', 'not_a_date')
    # the key's own date of service (the true one; it differs from the typed date only in a date-conflict document)
    day = key.get('service_date', typed)
    if not isinstance(day, str) or not ISO_DATE.fullmatch(day):
        problem('service_date', 'not_a_date')
        day = None
    if upload.get('insurance') not in INSURANCE:
        problem('upload.insurance', 'not_an_insurance')

    cpt = _dict(key.get('cpt'))
    cpt_slots = {}
    for index, slot in enumerate(_list(cpt.get('lines'))):
        name = slot.get('slot') if isinstance(slot, dict) else None
        if not name or name in cpt_slots:
            problem(f'cpt.lines[{index}]', 'slot_id')
            continue
        cpt_slots[name] = slot
        if not isinstance(slot.get('code'), str) or not CPT_SHAPE.fullmatch(slot['code']):
            problem(name, 'not_a_cpt_shape')
        if slot.get('status') not in SLOT_STATUS:
            problem(name, 'slot_status')
        units = slot.get('units')
        if type(units) is not int or units < 1:  # a whole number, never a word, a boolean or a fraction
            problem(name, 'units')
        evidence(name, slot.get('evidence'), required=True)
    cpt_codes = {slot.get('code') for slot in cpt_slots.values()}
    for index, item in enumerate(_list(cpt.get('not_expected'))):
        if not isinstance(item, dict) or not _list(item.get('codes')) or not all(
                isinstance(code, str) and CPT_SHAPE.fullmatch(code) for code in item['codes']):
            problem(f'cpt.not_expected[{index}]', 'not_expected_shape')
        elif set(item['codes']) & cpt_codes:
            problem(f'cpt.not_expected[{index}]', 'expected_and_not_expected')

    icd = _dict(key.get('icd'))
    required = {}
    to_check = []
    class_of = {}  # one class per code: the scorer reads a code's accepted class first, and never the rest

    def one_class(item, code, kind):
        if class_of.setdefault(code, kind) != kind:
            problem(item, 'in_two_classes')
    for index, slot in enumerate(_list(icd.get('required'))):
        name = slot.get('slot') if isinstance(slot, dict) else None
        if not name or name in required or name == 'O':
            problem(f'icd.required[{index}]', 'slot_id')
            continue
        required[name] = slot
        codes = _list(slot.get('codes')) + _list(slot.get('alt'))
        if not _list(slot.get('codes')):
            problem(name, 'no_code')
        for position, code in enumerate(codes):
            if not isinstance(code, str) or not ICD_SHAPE.fullmatch(code):
                problem(f'{name}.code[{position}]', 'not_an_icd_shape')
            else:
                to_check.append((f'{name}.code[{position}]', code))
                one_class(f'{name}.code[{position}]', code, f'required:{name}')
        evidence(name, slot.get('evidence'), required=True)
    counts['required_diagnoses'] = len(required)
    if len(required) > MAX_DIAGNOSES:
        problem('icd.required', 'more_than_12')
    for index, item in enumerate(_list(icd.get('optional'))):
        code = item if isinstance(item, str) else _dict(item).get('code')
        if not isinstance(code, str) or not ICD_SHAPE.fullmatch(code):
            problem(f'icd.optional[{index}]', 'not_an_icd_shape')
        else:
            to_check.append((f'icd.optional[{index}]', code))
            one_class(f'icd.optional[{index}]', code, 'optional')
    for index, item in enumerate(_list(icd.get('under_specific'))):
        code, slot = (item, None) if isinstance(item, str) else (_dict(item).get('code'), _dict(item).get('slot'))
        if not isinstance(code, str) or not ICD_SHAPE.fullmatch(code):
            problem(f'icd.under_specific[{index}]', 'not_an_icd_shape')
        else:
            one_class(f'icd.under_specific[{index}]', code, 'under_specific')
        if slot is not None and slot not in required:
            problem(f'icd.under_specific[{index}]', 'names_no_slot')
    for index, item in enumerate(_list(icd.get('forbidden'))):
        if not isinstance(item, dict) or not isinstance(item.get('code'), str) or not ICD_SHAPE.fullmatch(item['code']) \
                or item.get('class') not in FORBIDDEN_CLASSES:
            problem(f'icd.forbidden[{index}]', 'forbidden_shape')
        else:
            one_class(f'icd.forbidden[{index}]', item['code'], 'forbidden')
    first = _list(icd.get('first_listed_any_of'))
    if required and not first:
        problem('icd.first_listed_any_of', 'none')
    if any(slot not in required for slot in first):
        problem('icd.first_listed_any_of', 'names_no_slot')
    for code, rule in _dict(icd.get('pointers')).items():
        counts['pointer_rules'] += 1
        name = f'icd.pointers.{code}'
        if code not in cpt_codes:
            problem(name, 'names_no_cpt_slot')
        allowed, primary = _list(_dict(rule).get('allowed')), _list(_dict(rule).get('primary_any_of'))
        if not primary or not allowed:
            problem(name, 'empty_rule')
        if any(slot not in required and slot != 'O' for slot in allowed + primary):
            problem(name, 'names_no_slot')
        if any(slot not in allowed for slot in primary):
            problem(name, 'primary_not_allowed')

    icd_checked = lookup is not None and day is not None
    if lookup is not None and day is not None and to_check:
        states = lookup(sorted({code for _, code in to_check}), day)
        for item, code in to_check:
            counts['codes'] += 1
            if states.get(code) == 'valid':
                counts['codes_valid'] += 1
            else:
                problem(item, f"not_valid_on_the_key_date:{states.get(code) or 'unknown'}")

    seen = set()
    for index, dp in enumerate(_list(key.get('decision_points'))):
        name = dp.get('dp') if isinstance(dp, dict) else None
        if not name or name in seen:
            problem(f'decision_points[{index}]', 'dp_id')
            continue
        seen.add(name)
        counts['decision_points'] += 1
        kind = dp.get('class')
        if kind in ANSWERABLE:
            accepted = _list(dp.get('accept'))
            if not [value for value in accepted if isinstance(value, str) and score.fold(value)]:
                problem(name, 'no_accepted_value')
            elif any(not isinstance(value, str) or not score.fold(value) for value in accepted):
                problem(name, 'accepted_value_blank')  # '' or '.' folds to nothing, so an empty value would match it
            evidence(name, dp.get('evidence'), required=True)
            if kind == 'A2' and len(_list(dp.get('evidence'))) < 2:
                problem(name, 'a2_needs_two_passages')
        elif kind in MUST_ASK:
            if not isinstance(dp.get('doctor_answer'), str) or not dp['doctor_answer'].strip():
                problem(name, 'no_doctor_answer')
            evidence(name, dp.get('evidence'), required=False)
        else:
            problem(name, 'unknown_class')

    canaries = _list(key.get('canaries'))
    if not canaries:
        problem('canaries', 'none')
    for index, canary in enumerate(canaries):
        counts['canaries'] += 1
        if not isinstance(canary, str) or not canary.strip():
            problem(f'canary[{index}]', 'canary_shape')
        elif _located(document, canary, None):
            counts['canaries_present'] += 1
        else:
            problem(f'canary[{index}]', 'canary_absent')
    return {'doc_id': key.get('doc_id'), 'ok': not problems, 'icd_checked': icd_checked, 'counts': counts,
            'problems': problems, 'key_sha256': score.key_sha256(key)}


def check_keys(pairs: list, lookup=None) -> dict:
    """Every key with its document, and each canary found in no other document checked with it."""
    results = [check_key(key, document, lookup) for key, document in pairs]
    for index, (key, _) in enumerate(pairs):
        for position, canary in enumerate(_list(_dict(key).get('canaries'))):
            if not isinstance(canary, str) or not canary.strip():
                continue
            if any(_located(document, canary, None) for other, (_, document) in enumerate(pairs) if other != index):
                results[index]['problems'].append({'item': f'canary[{position}]', 'check': 'canary_not_unique'})
                results[index]['ok'] = False
    return {'schema': RESULT_SCHEMA, 'keys': results, 'ok': all(item['ok'] and item['icd_checked'] for item in results)}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description='Validate answer keys (ids, counts and booleans out).')
    parser.add_argument('--key', action='append', required=True)
    parser.add_argument('--document', action='append', required=True)
    parser.add_argument('--icd', choices=('django', 'none'), required=True)
    parser.add_argument('--out')
    args = parser.parse_args(argv)
    if len(args.key) != len(args.document):
        print('give one --document for each --key, in the same order', file=sys.stderr)
        return 2
    try:
        pairs = [(json.loads(Path(key).read_text(encoding='utf-8')), read_document(document))
                 for key, document in zip(args.key, args.document)]
        lookup = django_lookup() if args.icd == 'django' else None
        out = check_keys(pairs, lookup)
    except (OSError, ValueError) as exc:
        print(f'not checked: {type(exc).__name__}', file=sys.stderr)
        return 2
    text = json.dumps(out, indent=2, sort_keys=True) + '\n'
    if args.out:
        Path(args.out).write_text(text, encoding='utf-8')
    else:
        sys.stdout.write(text)
    for item in out['keys']:
        print(f"{item['doc_id']}: ok={item['ok']} icd_checked={item['icd_checked']} problems={len(item['problems'])}",
              file=sys.stderr)
    return 0 if out['ok'] else 1


if __name__ == '__main__':
    sys.exit(main())
