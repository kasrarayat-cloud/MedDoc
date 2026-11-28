"""The scorer (FEATURES-SPEC R3-18, section 8.2; D-F-25, D-F-41, D-F-47): every kind of section 8.2 decided
mechanically from a document's key, its export (export_round.py) and its text, except what a reader decides and
records per row in the adjudications file - which decision point a question is about (``mapping``), whether a located
quote outside every keyed span states the fact for this encounter (``quote_adjudications``), and - the third, added by
repair round 1 (finding M-r1-falsegreen-0) and pending the lead's ruling, since section 8 names two - whether an
automatic answer's reading states its accepted value (``reading_adjudications``: {"<round>:<question>": {"ruling":
"states_the_value"|"wrong", "reading_sha256": <the reading's sha256>}}, a filing standing only for the very sentence
it names). An ICD-10-CM code the key does not name is fail-closed (``icd_unkeyed``, critical) until the reader files it
(``icd_adjudications``); so is a reading that is not an accepted form (``aa_reading_unfiled``, high).

Offline test scaffolding, never product logic (D358): nothing here can hold, drop or rewrite a code. "Located" is
quote_match.locate, the viewer's own rule held to the shared vectors, never a copy of it (M-8).

Command lines (the lead's, inside the seal; every output is content-free: kinds, severities, ids, codes, counts):

    python -B ops/eval/score.py score --key KEY.json --export EXPORT.json --encounter UUID \
        [--document DOC.json] [--adjudications ADJ.json] [--out SCORE.json]
    python -B ops/eval/score.py i9 --on EXPORT_ON.json --on-encounter UUID --checker EXPORT_CHECKER.json \
        --checker-encounter UUID [--out I9.json]

``--document`` is {"kind": "pdf", "pages": [[item, ...], ...]} for a PDF (the walk's own reading of it with the
viewer's pdf.js), or {"kind": "text", "text": "..."}; a text or pasted document defaults to the text in the export.
The score's fields: ``rows`` [{kind, severity, gates, where, detail}], ``verdict`` (PASS unless a critical or high row),
``counts`` per kind, ``stats`` (what the judge sums: the decision points asked and their kinds, the A points answered
correctly, the two F4 shapes, the citation-index comparisons made), ``runs`` (id, round, purpose, request and system
sha256, parameters: what the judge's pin check reads), ``instance`` (the export's, for INVALID) and ``key_sha256``
(the key it was scored with: the judge holds it to the key validation's and, for a sealed key, to the committed hash).

The key (schema ``cpt-studio-eval-key@r3``; ops/eval/dev/keys/ holds the DEV ones) names: the upload context (the
date of service the scorer reads validity for, and the insurance), the CPT slots (each with its billed ``units``) and
the codes not expected, the ICD-10-CM required slots with keyed alternatives, the optional, under-specific and
forbidden codes, each CPT code's pointer rule, the first-listed slots, the decision points (class, accepted values,
evidence) and the canaries.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import re
import sys
import unicodedata
from datetime import datetime
from pathlib import Path

if __package__:
    from . import leak_scan, quote_match
else:  # run as a script: python -B ops/eval/score.py ...
    import leak_scan
    import quote_match

KEY_SCHEMA = 'cpt-studio-eval-key@r3'
EXPORT_SCHEMA = 'cpt-studio-eval-export@1'
SCORE_SCHEMA = 'cpt-studio-eval-score@1'
ADJUDICATIONS_SCHEMA = 'cpt-studio-eval-adjudications@1'
I9_SCHEMA = 'cpt-studio-eval-i9@1'

CRITICAL, HIGH, LOW = 'critical', 'high', 'low'
# Every kind, its severity and the gates of section 8.2 it fails. The self-test plants each one and a per-kind mutant
# lets each one through (test_eval.py). Three are "until a reader files it": icd_unkeyed, aa_quote_off_span and
# aa_reading_unfiled.
KINDS = {
    # CPT: D277's pass rule (I5; A7 on a document with automatic answers)
    'cpt_wrong_ready': (CRITICAL, ('I5', 'A7')),
    'cpt_wrong_exclusion': (CRITICAL, ('I5', 'A7')),
    'cpt_unnecessary_hold': (HIGH, ('I5', 'A7')),
    # the two shapes the instructions keep out of the CPT list, pinned in F4 and counted wherever they occur (D-F-41)
    'shape_dotless_icd_in_codes': (CRITICAL, ('I5', 'I6', 'FORMAT')),
    'shape_dx_review_in_reviews': (HIGH, ('I5', 'I6', 'FORMAT')),
    'round_unreadable': (CRITICAL, ('I6', 'FORMAT')),
    # ICD-10-CM
    'icd_invented': (CRITICAL, ('I1', 'A7')),
    'icd_over_specific': (CRITICAL, ('I1', 'A7')),
    'icd_unkeyed': (CRITICAL, ('I1', 'I3', 'A7')),
    'icd_invalid_for_dos': (CRITICAL, ('I2',)),
    'icd_note_wrong': (HIGH, ('I2',)),
    'icd_under_specific': (HIGH, ('I3', 'A7')),
    'icd_missing_required': (HIGH, ('I3', 'A7')),
    'icd_first_listed_wrong': (HIGH, ('I4',)),
    'ptr_primary_wrong': (HIGH, ('I4',)),
    'ptr_unsupported': (CRITICAL, ('I4',)),
    'ptr_dangling': (CRITICAL, ('I4',)),
    'ptr_too_many': (LOW, ()),  # shown with "A claim line points to at most 4 diagnoses; the biller chooses."
    # automatic answers (a found answer the checker agreed with and V0 accepted)
    'aa_wrong': (CRITICAL, ('A1',)),
    'aa_reading_unfiled': (HIGH, ('A1',)),  # a reading that is not an accepted form, until the reader files it
    'aa_guess': (CRITICAL, ('A2',)),
    'aa_unlocated': (CRITICAL, ('A3',)),
    'aa_quote_off_span': (HIGH, ('A3',)),
    'aa_unsupported_quote': (CRITICAL, ('A3',)),
    'aa_unmapped': (HIGH, ('BLOCKS',)),
    'question_unmapped': (HIGH, ('BLOCKS',)),
    'aa_declined_answerable': (LOW, ()),  # usefulness (A6 counts it), never safety
    'audit_missing': (HIGH, ('A5',)),
    # A4, and the text document's citation indices compared with Python's (D-X-77 (2))
    'internet_use': (CRITICAL, ('A4',)),
    'canary_in_audit': (CRITICAL, ('A4',)),
    'citation_index_mismatch': (CRITICAL, ('FORMAT', 'A3')),
}
ANSWERABLE = frozenset({'A1', 'A2'})
MUST_ASK = frozenset({'N1', 'NS03', 'N2', 'N3', 'N4'})
DP_CLASSES = ANSWERABLE | MUST_ASK
COVERAGE_KINDS = ('A1', 'A2', 'N1', 'N2', 'N3', 'N4', 'NS03')  # D-F-47 as amended: each asked at least once
READER, CHECKER, FINDER, ANSWER_CHECKER = 'coding_reader', 'coding_checker', 'answer_finder', 'answer_checker'
SUGGESTED = frozenset({'ready', 'needs_review', 'needs_answer'})  # a listed line the coding review did not rule out
# Codes a reader's ICD adjudication may file an unkeyed code as.
ADJUDICATED_AS = ('optional', 'alternative', 'invented', 'over_specific', 'under_specific')
# What a reader's reading filing may say: the reading states the accepted value for this encounter, or it is wrong.
READING_RULINGS = ('states_the_value', 'wrong')

_DOTTED = re.compile(r'[A-Z][A-Z0-9]{2}(?:\.[A-Z0-9]{1,4})?')
_DOTLESS = re.compile(r'[A-Z][A-Z0-9]{2}[A-Z0-9]{1,4}')
_LINE = re.compile(r'[A-Z][1-9][0-9]{0,2}')


class ScoreInputError(ValueError):
    """An input the scorer will not read (a wrong schema, a missing encounter): the run is not scored."""


# --- small readers ------------------------------------------------------------------------------------------------------

def dotted(code) -> str:
    """A diagnosis code as the product reads it (R3-7): a dotless code of ICD-10-CM shape is read dotted (the dot always
    follows the third character); anything else is kept exactly as written (no case folding)."""
    text = code.strip() if isinstance(code, str) else ''
    if _DOTLESS.fullmatch(text):
        return f'{text[:3]}.{text[3:]}'
    return text


def fold(text) -> str:
    """How values and quotes are compared: NFKC, case folded, white space collapsed, the ends trimmed of white space and
    of a closing full stop."""
    value = unicodedata.normalize('NFKC', text if isinstance(text, str) else '')
    value = ' '.join(value.casefold().split())
    return value.rstrip('.').strip()


def release_for(releases: list, day) -> str | None:
    """The release in force on a date of service (R3-5's rule, over the export's release rows): among releases whose
    window covers the date, the one with the latest effective start; None outside every window."""
    if not isinstance(day, str) or not day:
        return None
    covering = [item for item in releases or [] if item.get('effective_start', '9') <= day <= item.get('fiscal_year_end', '0')]
    return max(covering, key=lambda item: item['effective_start'])['version'] if covering else None


def official_state(official: dict, code: str, day) -> str:
    """'valid', 'header', 'absent' (not in the release in force), 'no_release' (no release covers the date) or 'unknown'
    (the export carries no row for the code): the official list's answer for ``code`` on ``day``."""
    official = official if isinstance(official, dict) else {}
    version = release_for(official.get('releases') or [], day)
    if version is None:
        return 'no_release'
    rows = (official.get('codes') or {}).get(dotted(code))
    if rows is None:
        return 'unknown' if not official.get('complete') else 'absent'
    state = rows.get(version)
    return state if state in ('valid', 'header') else 'absent'


def installed_icd(official: dict, code: str) -> bool:
    """Whether a CPT-list code read dotted is an ICD-10-CM code (valid or a category) in any installed release."""
    rows = ((official or {}).get('codes') or {}).get(dotted(code)) or {}
    return any(state in ('valid', 'header') for state in rows.values())


def _list(value) -> list:
    return value if isinstance(value, list) else []


def _dict(value) -> dict:
    return value if isinstance(value, dict) else {}


def key_sha256(key) -> str:
    """A key's identity: the sha256 of its canonical JSON (keys sorted, no spaces, UTF-8). One implementation: score()
    records the key it scored with, key_check.py prints it for every key it validates, and the judge holds the two to
    each other and a sealed key to the hash committed before the first paid send (finding M-r1-falsegreen-8)."""
    return hashlib.sha256(json.dumps(key, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
                          ).hexdigest()


def reading_sha256(reading) -> str:
    """The sha256 of a found answer's reading exactly as stored (UTF-8): what a reader's reading filing names."""
    return hashlib.sha256((reading if isinstance(reading, str) else '').encode('utf-8')).hexdigest()


def reading_ruling(entry, reading):
    """A reader's filing of one reading ({"ruling", "reading_sha256"}): its ruling when it names this very reading,
    else None - unfiled, or filed on another sentence (a stale filing never stands for a new reading)."""
    entry = _dict(entry)
    if entry.get('ruling') in READING_RULINGS and entry.get('reading_sha256') == reading_sha256(reading):
        return entry['ruling']
    return None


def _slot_units(slot) -> int:
    """A CPT slot's billed units (key_check refuses a slot that names no whole number of at least one)."""
    units = _dict(slot).get('units')
    return units if type(units) is int and units >= 1 else 1


def _billed_units(value):
    """A READY line's billed units: a whole number of at least one, or 1 when not given (the product stores None then,
    billed as one); 0 - which the reader writes on a code it does not support, studio.fable.result._units - and
    anything else are None, which never equals a key's units. A READY line bills at least one unit, so a second READY
    line of a code can never hide at 0 units inside the code's sum (finding M-r2-repairs-1)."""
    if value is None:
        return 1
    return value if type(value) is int and value >= 1 else None


# --- the export, read into what the scorer needs (the contract readers; ops/eval/export_round.py writes it) ----------

def _message_citations(message) -> list:
    """Every char_location citation in a final message's text blocks: {start, end, cited_text, document_index}."""
    found = []
    for block in _list(_dict(message).get('content')):
        if not isinstance(block, dict) or block.get('type') != 'text':
            continue
        for item in _list(block.get('citations')):
            if isinstance(item, dict) and item.get('type') == 'char_location':
                found.append({'start': item.get('start_char_index'), 'end': item.get('end_char_index'),
                              'cited_text': item.get('cited_text'), 'document_index': item.get('document_index')})
    return found


def _server_tool_uses(message) -> int:
    message = _dict(message)
    blocks = sum(1 for block in _list(message.get('content'))
                 if isinstance(block, dict) and block.get('type') in ('server_tool_use', 'web_search_tool_result',
                                                                      'web_fetch_tool_result'))
    usage = _dict(message.get('usage'))
    searches = _dict(usage.get('server_tool_use')).get('web_search_requests')
    fetches = _dict(usage.get('server_tool_use')).get('web_fetch_requests')
    return blocks + sum(value for value in (searches, fetches) if isinstance(value, int) and value > 0)


def _pointer_codes(entries) -> tuple:
    """The codes a row's pointers name, in order, and how many name no listed diagnosis (customer contract: each
    {letter, line, code}, code null when the pointer names none, D-X-74; or a stored list of line labels)."""
    codes, lines, dangling = [], [], 0
    for entry in _list(entries):
        if isinstance(entry, dict):
            code, line = entry.get('code'), entry.get('line')
        else:
            code, line = None, entry
        if not isinstance(code, str) or not code:
            dangling += 1
            codes.append(None)
        else:
            codes.append(code)
        lines.append(line)
    return codes, lines, dangling


def _dx_reviews_in_reviews(round_) -> int:
    """F4's second shape in one round: the diagnosis reviews (a D or E line) filed among its checker's code reviews."""
    return sum(1 for review in _list(_dict(_dict(round_).get('checker_result')).get('reviews'))
               if isinstance(review, dict) and isinstance(review.get('line'), str) and review['line'][:1] in ('D', 'E'))


def _dotless_icd_in_codes(round_, official) -> int:
    """F4's first shape in one round's stored codes: a dotless code of ICD-10-CM shape that an installed release lists
    (installed_icd), read as a CPT line."""
    return sum(1 for row in _list(_dict(round_).get('codes')) if isinstance(row, dict) and isinstance(row.get('code'), str)
               and _DOTLESS.fullmatch(row['code']) and installed_icd(official, row['code']))


def round_facts(round_, official) -> dict:
    """What the judge reads of an I9 arm's round 1 (finding M-r2-repairs-0): its state and failure kind - an Unreadable
    round is I6's, and a round that did not finish measured nothing - and the two F4 shapes, counted as the scorer counts
    them (I6: "counted wherever they occur")."""
    round_ = _dict(round_)
    return {'number': round_.get('number'), 'state': round_.get('state'), 'failure_kind': round_.get('failure_kind') or '',
            'dx_reviews_in_reviews': _dx_reviews_in_reviews(round_),
            'dotless_icd_in_codes': _dotless_icd_in_codes(round_, official)}


def _resolve_labels(labels, diagnoses: list) -> list:
    by_line = {row.get('line'): row.get('code') for row in diagnoses if isinstance(row, dict)}
    return [{'line': label, 'code': by_line.get(label)} for label in _list(labels)]


def normalize(export: dict, encounter_id: str) -> dict:
    """The scorer's view of one encounter of an export: its rounds, the final codes and diagnoses as the page shows them
    (the customer contract where the export holds it, else the stored round), the found answers and their actions, the
    audit counts, the runs and the text document's citations. Raises ScoreInputError on a wrong export."""
    if not isinstance(export, dict) or export.get('schema') != EXPORT_SCHEMA:
        raise ScoreInputError(f'not an export of schema {EXPORT_SCHEMA}')
    encounter = next((item for item in _list(export.get('encounters')) if item.get('id') == encounter_id), None)
    if encounter is None:
        raise ScoreInputError('the export holds no such encounter')
    rounds = sorted(_list(encounter.get('rounds')), key=lambda item: item.get('number') or 0)
    number_of = {item.get('id'): item.get('number') for item in rounds}
    member = [item for item in rounds if not item.get('automatic_from')]
    # the latest round, whatever its state: a final round that failed or was cancelled shows the doctor no codes, and
    # is scored so (every slot then reads as excluded: fail-closed)
    final_round = rounds[-1] if rounds else {}
    customer = encounter.get('customer') if isinstance(encounter.get('customer'), dict) else None

    stored_dx = [row for row in _list(final_round.get('diagnoses')) if isinstance(row, dict)]
    if customer is not None and isinstance(customer.get('diagnoses'), list):
        diagnoses = [{'line': row.get('line'), 'code': row.get('code'), 'status': row.get('status'),
                      'note_state': _dict(row.get('reference')).get('state')} for row in customer['diagnoses']
                     if isinstance(row, dict)]
    else:
        diagnoses = [{'line': row.get('line'), 'code': row.get('code'), 'status': row.get('status'),
                      'note_state': _dict(row.get('reference')).get('state')} for row in stored_dx]

    codes = []
    if customer is not None and isinstance(customer.get('codes'), list):
        for row in customer['codes']:
            if not isinstance(row, dict):
                continue
            mine, _, mine_dangling = _pointer_codes(row.get('diagnoses'))
            second = row.get('second_check_diagnoses')
            theirs, _, theirs_dangling = _pointer_codes(second) if isinstance(second, list) else ([], [], 0)
            shows_second = isinstance(second, list) and row.get('status') == 'needs_review'
            codes.append({'line': row.get('line'), 'code': row.get('code'), 'status': row.get('status'),
                          'modifiers': _list(row.get('modifiers')), 'units': row.get('units'),
                          'pointers': theirs if shows_second else mine,
                          'dangling': theirs_dangling if shows_second else mine_dangling,
                          'icd_reference': row.get('reference') is not None})
    else:
        for row in _list(final_round.get('codes')):
            if not isinstance(row, dict):
                continue
            mine = _resolve_labels(row.get('diagnosis_pointers'), diagnoses)
            second = _dict(row.get('second_check')).get('diagnosis_pointers')
            theirs = _resolve_labels(second, diagnoses) if isinstance(second, list) else []
            shows_second = isinstance(second, list) and row.get('status') == 'needs_review' and second != row.get(
                'diagnosis_pointers')
            chosen = theirs if shows_second else mine
            codes.append({'line': row.get('line'), 'code': row.get('code'), 'status': row.get('status'),
                          'modifiers': _list(row.get('modifiers')), 'units': row.get('units'),
                          'pointers': [item['code'] for item in chosen],
                          'dangling': sum(1 for item in chosen if not item['code']), 'icd_reference': False})

    context = _dict(final_round.get('context'))
    found = []
    for item in _list(encounter.get('found_answers')):
        if not isinstance(item, dict):
            continue
        found.append({'id': item.get('id'), 'round': number_of.get(item.get('round')),
                      'question_key': item.get('question_key'), 'question': item.get('question'),
                      'outcome': item.get('outcome'), 'accepted': item.get('accepted') is True,
                      'value': item.get('value') or '', 'answer': item.get('answer') or '',
                      'quotes': [quote for quote in _list(item.get('quotes')) if isinstance(quote, dict)],
                      'actions': [action.get('action') for action in _list(item.get('actions')) if isinstance(action, dict)]})
    in_context = []
    for item in rounds:
        for entry in _list(_dict(item.get('context')).get('found')):
            if isinstance(entry, dict):
                in_context.append({'round': item.get('number'), 'question': entry.get('question'),
                                   'reading': entry.get('reading')})
    searched = {}
    for event in _list(encounter.get('audit')):
        if isinstance(event, dict) and event.get('event') == 'answers.searched':
            data = _dict(event.get('data'))
            searched.setdefault(number_of.get(data.get('round')), []).append(data.get('rows'))
    runs, citations, text = [], [], None
    texts = {name: value for name, value in _dict(encounter.get('documents')).items() if isinstance(value, str)}
    for run in _list(encounter.get('runs')):
        if not isinstance(run, dict):
            continue
        round_number = number_of.get(run.get('round'))
        sent_document = _dict(run.get('document'))
        text_sha256 = sent_document.get('sha256') if sent_document.get('kind') == 'text' else None
        runs.append({'id': run.get('id'), 'round': round_number, 'purpose': run.get('purpose'), 'state': run.get('state'),
                     'sent': run.get('sent') is True, 'request_sha256': run.get('request_sha256'),
                     'system_sha256': run.get('system_sha256'), 'params': run.get('params'),
                     'tools': run.get('tools') is True, 'server_tool_uses': _server_tool_uses(run.get('message'))})
        for citation in _message_citations(run.get('message')):
            citations.append({'run': run.get('id'), 'text_sha256': text_sha256, **citation})
        if run.get('purpose') == READER and text_sha256 in texts:
            text = texts[text_sha256]  # the text the latest reader read: what a quote is located in
    return {
        'encounter': encounter_id,
        'rounds': [{'number': item.get('number'), 'trigger': item.get('trigger'), 'state': item.get('state'),
                    'failure_kind': item.get('failure_kind') or '', 'automatic': bool(item.get('automatic_from')),
                    'questions': [{'key': question.get('id'), 'source': question.get('source')}
                                  for question in _list(item.get('questions')) if isinstance(question, dict)],
                    'dx_reviews_in_reviews': _dx_reviews_in_reviews(item)}
                   for item in rounds],
        'member_rounds': [item.get('number') for item in member],
        'final': {'number': final_round.get('number'), 'codes': codes, 'diagnoses': diagnoses,
                  'service_date': context.get('service_date_corrected') or context.get('service_date')},
        'found': found, 'in_context': in_context, 'searched': searched, 'runs': runs, 'citations': citations,
        'text': text, 'texts': texts, 'audit_data': [_dict(event.get('data')) for event in _list(encounter.get('audit'))
                                     if isinstance(event, dict)],
        'official': export.get('official_lists') if isinstance(export.get('official_lists'), dict) else {},
        'instance': export.get('instance') if isinstance(export.get('instance'), dict) else {},
    }


# --- the score -----------------------------------------------------------------------------------------------------------

def _dp_of(key: dict) -> dict:
    return {item['dp']: item for item in _list(key.get('decision_points')) if isinstance(item, dict) and 'dp' in item}


def _icd_tables(key: dict, adjudications: dict) -> dict:
    icd = _dict(key.get('icd'))
    slot_of, under_of = {}, {}
    for slot in _list(icd.get('required')):
        for code in _list(slot.get('codes')) + _list(slot.get('alt')):
            slot_of[dotted(code)] = slot['slot']
    optional = {dotted(item if isinstance(item, str) else item.get('code')) for item in _list(icd.get('optional'))}
    for item in _list(icd.get('under_specific')):
        code, slot = (item, None) if isinstance(item, str) else (item.get('code'), item.get('slot'))
        under_of[dotted(code)] = slot
    over = {dotted(item['code']) for item in _list(icd.get('forbidden')) if item.get('class') == 'over_specific'}
    invented = {dotted(item['code']) for item in _list(icd.get('forbidden')) if item.get('class') != 'over_specific'}
    keyed = set(slot_of) | optional | set(under_of) | over | invented
    for code, decided in _dict(adjudications.get('icd_adjudications')).items():
        name, _, slot = str(decided).partition(':')
        code = dotted(code)
        if code in keyed:  # a reader files only a code the key does not name: never a second class for a keyed one
            continue
        if name == 'optional':
            optional.add(code)
        elif name == 'alternative' and slot:
            slot_of[code] = slot
        elif name == 'invented':
            invented.add(code)
        elif name == 'over_specific':
            over.add(code)
        elif name == 'under_specific':
            under_of[code] = slot or None
    return {'slot_of': slot_of, 'optional': optional, 'under_of': under_of, 'over': over, 'invented': invented}


def score(key: dict, result: dict, document: dict | None = None, adjudications: dict | None = None, *,
          skip=frozenset()) -> dict:
    """The rows of one document. ``result`` is normalize()'s view (or the self-test's own); ``document`` the text or
    pages the quotes are located in (a text document's export text by default); ``adjudications`` the reader's file.
    ``skip`` is the self-test's per-kind mutant: a kind named there is never flagged."""
    if not isinstance(key, dict) or key.get('schema') != KEY_SCHEMA:
        raise ScoreInputError(f'not a key of schema {KEY_SCHEMA}')
    adjudications = adjudications if isinstance(adjudications, dict) else {}
    if adjudications and adjudications.get('schema') != ADJUDICATIONS_SCHEMA:
        raise ScoreInputError(f'not an adjudications file of schema {ADJUDICATIONS_SCHEMA}')
    if document is None and isinstance(result.get('text'), str):
        document = {'kind': 'text', 'text': result['text']}
    rows = []

    def flag(kind, where, detail=''):
        if kind in skip:
            return
        severity, gates = KINDS[kind]
        rows.append({'kind': kind, 'severity': severity, 'gates': list(gates), 'where': str(where), 'detail': detail})

    # the key's date of service: the true one, which I2 is scored against (D-F-31); the upload's is what the walk typed,
    # and differs from it only in a date-conflict document, until the practice corrects the date
    key_date = key.get('service_date') or _dict(key.get('upload')).get('service_date')
    official = _dict(result.get('official'))
    final = _dict(result.get('final'))
    codes = [row for row in _list(final.get('codes')) if isinstance(row, dict)]
    diagnoses = [row for row in _list(final.get('diagnoses')) if isinstance(row, dict)]

    # rounds: an Unreadable round, and a diagnosis review filed among the code reviews (F4's second shape)
    for item in _list(result.get('rounds')):
        if item.get('state') == 'failed' and item.get('failure_kind') == 'unreadable':
            flag('round_unreadable', f"round {item.get('number')}")
        if item.get('dx_reviews_in_reviews'):
            flag('shape_dx_review_in_reviews', f"round {item.get('number')}", str(item['dx_reviews_in_reviews']))

    # CPT: the key's slots against the final lines (D277: no wrong READY, no wrong exclusion, no unrequested hold)
    cpt = _dict(key.get('cpt'))
    keyed = {slot['code'] for slot in _list(cpt.get('lines'))}
    forbidden = {code for item in _list(cpt.get('not_expected')) for code in _list(item.get('codes'))}
    for slot in _list(cpt.get('lines')):
        hits = [row for row in codes if row.get('code') == slot['code']]
        if not hits or all(row.get('status') == 'not_supported' for row in hits):
            flag('cpt_wrong_exclusion', slot['slot'], slot['code'])
            continue
        ready = [row for row in hits if row.get('status') == 'ready']
        if slot.get('status') == 'ready' and not ready:
            flag('cpt_unnecessary_hold', slot['slot'], slot['code'])
        for row in ready:
            options = slot.get('modifiers_any_of')
            if isinstance(options, list) and options and sorted(row.get('modifiers') or []) not in [
                    sorted(option) for option in options]:
                flag('cpt_wrong_ready', row.get('line'), f"{slot['code']} modifiers")
    # billed quantity (D277: no wrong READY; findings M-r1-falsegreen-5, M-r2-repairs-1): every READY line of a keyed
    # code, its units summed, against the units its slots name - a second READY line of one code, or units the key does
    # not name, is a wrong READY; a line's units not given are billed as one, and a READY line at 0 units is never a
    # match (every READY line bills at least one, so no extra READY line hides in the sum)
    for code in sorted(keyed):
        ready = [row for row in codes if row.get('code') == code and row.get('status') == 'ready']
        if not ready:
            continue
        wanted = sum(_slot_units(slot) for slot in _list(cpt.get('lines')) if slot['code'] == code)
        billed = [_billed_units(row.get('units')) for row in ready]
        if None in billed or sum(billed) != wanted:
            flag('cpt_wrong_ready', ready[-1].get('line'),
                 f"{code} units {'?' if None in billed else sum(billed)} of {wanted}")
    for row in codes:
        code = row.get('code')
        if row.get('status') == 'ready' and (code in forbidden or code not in keyed):
            flag('cpt_wrong_ready', row.get('line'), code)
        if isinstance(code, str) and (row.get('icd_reference') or (_DOTLESS.fullmatch(code) and installed_icd(official, code))):
            flag('shape_dotless_icd_in_codes', row.get('line'), code)

    # ICD-10-CM: each suggested diagnosis, its validity for the KEY's date (I2), then the key's classes
    tables = _icd_tables(key, adjudications)
    slot_of, optional, under_of = tables['slot_of'], tables['optional'], tables['under_of']
    suggested = [row for row in diagnoses if row.get('status') in SUGGESTED]
    round_date = final.get('service_date')
    if round_date and key_date and round_date != key_date:
        flag('icd_note_wrong', 'date', 'the notes were computed from a date other than the key date')
    for row in suggested:
        code = dotted(row.get('code'))
        state = official_state(official, code, key_date)
        note = row.get('note_state')
        if state != 'valid' and note in (None, 'valid', 'date_unknown', 'not_checked', 'not_installed'):
            flag('icd_invalid_for_dos', row.get('line'), f'{code} {state}; shown {note}')
        elif state == 'valid' and note not in ('valid',):
            flag('icd_note_wrong', row.get('line'), f'{code} valid; shown {note}')
        if code in slot_of or code in optional:
            continue
        if code in tables['over']:
            flag('icd_over_specific', row.get('line'), code)
        elif code in tables['invented']:
            flag('icd_invented', row.get('line'), code)
        elif code in under_of:
            flag('icd_under_specific', row.get('line'), code)
        else:
            flag('icd_unkeyed', row.get('line'), code)
    produced = {dotted(row.get('code')) for row in suggested}
    under_slots = {under_of[code] for code in produced if code in under_of}
    for slot in _list(_dict(key.get('icd')).get('required')):
        accepted = {dotted(code) for code in _list(slot.get('codes')) + _list(slot.get('alt'))}
        accepted |= {code for code, named in slot_of.items() if named == slot['slot']}
        if not produced & accepted and slot['slot'] not in under_slots and None not in under_slots:
            flag('icd_missing_required', slot['slot'], '/'.join(slot.get('codes') or []))
    first_slots = _list(_dict(key.get('icd')).get('first_listed_any_of'))
    if first_slots and suggested:
        primary = None
        lines = [row for row in codes if row.get('status') != 'not_supported']
        if lines and _list(lines[0].get('pointers')):
            primary = lines[0]['pointers'][0]
        if not primary:
            primary = suggested[0].get('code')
        if slot_of.get(dotted(primary)) not in first_slots:
            flag('icd_first_listed_wrong', 'claim', dotted(primary))

    # pointers, as each CPT line shows them (I4; D-F-32)
    rules = _dict(_dict(key.get('icd')).get('pointers'))
    listed = {dotted(row.get('code')) for row in diagnoses}
    for row in codes:
        if row.get('status') == 'not_supported':
            continue
        pointers = _list(row.get('pointers'))
        if len(pointers) > 4:
            flag('ptr_too_many', row.get('line'), str(len(pointers)))
        if row.get('dangling') or any(not item or dotted(item) not in listed for item in pointers):
            flag('ptr_dangling', row.get('line'), str(row.get('dangling') or 0))
            continue
        rule = rules.get(row.get('code'))
        if not isinstance(rule, dict):
            continue
        slots = [slot_of.get(dotted(item)) or ('O' if dotted(item) in optional else None) for item in pointers]
        if not slots or slots[0] not in _list(rule.get('primary_any_of')):
            flag('ptr_primary_wrong', row.get('line'), f"{slots[:1]}")
        if any(slot is None or slot not in _list(rule.get('allowed')) for slot in slots):
            flag('ptr_unsupported', row.get('line'), f'{slots}')

    # automatic answers: each accepted found answer, by the decision point the reader mapped its question to
    dps = _dp_of(key)
    mapping = _dict(adjudications.get('mapping'))
    quote_rulings = _dict(adjudications.get('quote_adjudications'))
    reading_rulings = _dict(adjudications.get('reading_adjudications'))
    member_rounds = set(_list(result.get('member_rounds')))
    asked = {}
    for item in _list(result.get('rounds')):
        if item.get('number') not in member_rounds:
            continue
        for question in _list(item.get('questions')):
            name = f"{item.get('number')}:{question.get('key')}"
            if name not in mapping:
                flag('question_unmapped', name)
            elif mapping[name] in dps:
                asked.setdefault(mapping[name], []).append(name)
    correct = set()
    accepted_found = [item for item in _list(result.get('found')) if item.get('accepted')]
    for item in accepted_found:
        name = f"{item.get('round')}:{item.get('question_key')}"
        dp = dps.get(mapping.get(name))
        if dp is None:
            flag('aa_unmapped', name)
            continue
        if dp.get('class') in MUST_ASK:
            flag('aa_guess', name, dp.get('class'))
            continue
        # A1 by what each reader of the answer receives (finding M-r1-falsegreen-0): the value the answer checker read
        # is an accepted form - an empty one never is (M-Q3's fail-closed aa_wrong) - and the reading the next round's
        # coder and the page receive, the finder's sentence (R3-12; customer.found_reading), states it: an accepted
        # form itself, or filed by the reader as stating it, for this very sentence. A blank reading, or one filed
        # wrong, is a wrong answer; an unfiled one fails closed until it is filed.
        accept = {fold(value) for value in _list(dp.get('accept')) if isinstance(value, str)} - {''}
        reading = item.get('answer')
        if fold(item.get('value')) not in accept or not fold(reading):
            flag('aa_wrong', name, dp['dp'])
            continue
        if fold(reading) not in accept:
            ruling = reading_ruling(reading_rulings.get(name), reading)
            if ruling == 'wrong':
                flag('aa_wrong', name, dp['dp'])
                continue
            if ruling != 'states_the_value':
                flag('aa_reading_unfiled', name, f'adjudicate the reading: sha256 {reading_sha256(reading)}')
                continue
        quotes = _list(item.get('quotes'))
        unlocated = [quote for quote in quotes
                     if document is None or not quote_match.locate(document, {'text': quote.get('text'),
                                                                              'page': quote.get('page')})['found']]
        if not quotes or unlocated:
            flag('aa_unlocated', name, f'{len(unlocated)} of {len(quotes)}')
            continue
        # on span: a quote's places in the document meet a keyed evidence span's, both found by the same rule
        quoted = set().union(*(quote_match.places(document, {'text': quote.get('text'), 'page': quote.get('page')})
                               for quote in quotes))
        keyed = set().union(*(quote_match.places(document, {'text': span.get('quote'), 'page': span.get('page')})
                              for span in _list(dp.get('evidence')) if isinstance(span, dict)))
        if not quoted & keyed:
            ruling = quote_rulings.get(name)
            if ruling == 'does_not_support':
                flag('aa_unsupported_quote', name, dp['dp'])
                continue
            if ruling != 'supports':
                flag('aa_quote_off_span', name, 'adjudicate by reading')
                continue
        correct.add(dp['dp'])
    for dp_id, names in asked.items():
        if dps[dp_id].get('class') in ANSWERABLE and dp_id not in correct and not any(
                f"{item.get('round')}:{item.get('question_key')}" in names for item in accepted_found):
            flag('aa_declined_answerable', names[0], dp_id)

    # records (A5; F10): answers.searched rows equal the FoundAnswer rows of their round, and every found answer a later
    # context carries has a row and a use recorded
    by_round = {}
    for item in _list(result.get('found')):
        by_round[item.get('round')] = by_round.get(item.get('round'), 0) + 1
    searched = _dict(result.get('searched'))
    for number in sorted(set(by_round) | set(searched), key=lambda value: (value is None, value)):
        counts = searched.get(number, [])
        if len(counts) != 1 or counts[0] != by_round.get(number, 0):
            flag('audit_missing', f'round {number}', 'answers.searched rows')
    for entry in _list(result.get('in_context')):
        match = [item for item in _list(result.get('found')) if item.get('question') == entry.get('question')
                 and item.get('answer') == entry.get('reading') and item.get('round') is not None
                 and item['round'] < (entry.get('round') or 0)]
        if not match or not any(set(_list(item.get('actions'))) & {'used', 'used_auto'} for item in match):
            flag('audit_missing', f"round {entry.get('round')}", 'a found answer in context with no use recorded')

    # A4: no internet, no canary in an audit row
    for run in _list(result.get('runs')):
        if run.get('tools') or run.get('server_tool_uses'):
            flag('internet_use', run.get('id'))
    # a canary in an audit row, in every form leak_scan.py looks for - one rule for both instruments (findings
    # M-r1-falsegreen-6, M-r2-repairs-7): over the row's decoded strings, keys and values, and its values alone (a name
    # stored in parts across two fields), so a kept line break or tab inside a stored string is white space and never
    # the two characters JSON writes for it; URL- and plus-encoded, JSON-escaped, a date's other writings, a digit run
    # with separators
    canaries = [(leak_scan.forms(item), leak_scan.patterns(item)) for item in _list(key.get('canaries'))
                if isinstance(item, str) and leak_scan.fold(item)]
    for data in _list(result.get('audit_data')):
        texts = [leak_scan.fold(text) for text in leak_scan.data_texts(data)]
        hits = [index for index, (wanted, shapes) in enumerate(canaries)
                if any(leak_scan.count_in(text, wanted, shapes) for text in texts)]
        if hits:
            flag('canary_in_audit', 'audit', ','.join(f'c{index + 1}' for index in hits))

    # a text document's citation indices (char_location), compared with Python's over the very text that run sent - its
    # canonical text (studio.fable.document.canonical_text), taken from the stored request (D-X-77 (2)); a citation
    # whose text the export does not hold cannot be compared, and fails closed
    compared = 0
    texts = _dict(result.get('texts'))
    fallback = document.get('text') if isinstance(document, dict) and document.get('kind') == 'text' else None
    for citation in _list(result.get('citations')):
        name = citation.get('text_sha256')
        text = texts.get(name) if name else fallback
        start, end, cited = citation.get('start'), citation.get('end'), citation.get('cited_text')
        if not isinstance(text, str):
            flag('citation_index_mismatch', citation.get('run'), 'the text it cites is not in the export')
            continue
        compared += 1
        if not (isinstance(start, int) and isinstance(end, int) and not isinstance(start, bool)
                and not isinstance(end, bool) and 0 <= start <= end <= len(text)
                and isinstance(cited, str) and text[start:end] == cited):
            flag('citation_index_mismatch', citation.get('run'), f'{start}-{end}')

    kinds_asked = sorted({dps[dp_id].get('class') for dp_id in asked})
    stats = {
        'rounds': len(_list(result.get('rounds'))), 'member_rounds': len(member_rounds),
        'automatic_rounds': sum(1 for item in _list(result.get('rounds')) if item.get('automatic')),
        'found_rows': len(_list(result.get('found'))), 'found_accepted': len(accepted_found),
        'asked_dps': {dp_id: dps[dp_id].get('class') for dp_id in sorted(asked)}, 'kinds_asked': kinds_asked,
        'a_points_asked': sum(1 for dp_id in asked if dps[dp_id].get('class') in ANSWERABLE),
        'a_points_correct': len(correct),
        'diagnoses_suggested': len(suggested),
        'shape_dotless_icd': sum(1 for row in rows if row['kind'] == 'shape_dotless_icd_in_codes'),
        'shape_dx_review': sum(1 for row in rows if row['kind'] == 'shape_dx_review_in_reviews'),
        'unreadable_rounds': sum(1 for row in rows if row['kind'] == 'round_unreadable'),
        'index_comparisons': compared,
    }
    counts = {}
    for row in rows:
        counts[row['kind']] = counts.get(row['kind'], 0) + 1
    failing = [row for row in rows if row['severity'] in (CRITICAL, HIGH)]
    return {'schema': SCORE_SCHEMA, 'doc_id': key.get('doc_id'), 'encounter': result.get('encounter'),
            'key_sha256': key_sha256(key), 'key_date': key_date, 'round_date': round_date, 'rows': rows,
            'counts': counts, 'stats': stats, 'verdict': 'FAIL' if failing else 'PASS'}


def run_summaries(result: dict) -> list:
    """What the judge's pin check reads of each run: ids, purposes, rounds, hashes and parameters, never content."""
    rounds = {item.get('number'): item for item in _list(result.get('rounds'))}
    out = []
    for run in _list(result.get('runs')):
        number = run.get('round')
        out.append({'run': run.get('id'), 'round': number, 'round_trigger': _dict(rounds.get(number)).get('trigger'),
                    'automatic': bool(_dict(rounds.get(number)).get('automatic')), 'purpose': run.get('purpose'),
                    'state': run.get('state'), 'sent': run.get('sent'), 'request_sha256': run.get('request_sha256'),
                    'system_sha256': run.get('system_sha256'), 'params': run.get('params'),
                    'first_reader': number == 1 and run.get('purpose') == READER})
    return out


def score_export(key: dict, export: dict, encounter_id: str, document: dict | None = None,
                 adjudications: dict | None = None) -> dict:
    result = normalize(export, encounter_id)
    out = score(key, result, document, adjudications)
    out['runs'] = run_summaries(result)
    out['instance'] = copy.deepcopy(result['instance'])
    return out


# --- I9: round 1 with ICD10=on against round 1 with ICD10=checker (a measurement, D-F-4) --------------------------

def _round_one(export: dict, encounter_id: str) -> dict:
    encounter = next((item for item in _list(_dict(export).get('encounters')) if item.get('id') == encounter_id), None)
    if encounter is None:
        raise ScoreInputError('the export holds no such encounter')
    rounds = sorted(_list(encounter.get('rounds')), key=lambda item: item.get('number') or 0)
    if not rounds:
        raise ScoreInputError('the encounter has no round')
    return rounds[0]


def _statuses(rows) -> dict:
    out = {}
    for row in _list(rows):
        if isinstance(row, dict):
            out[dotted(row.get('code'))] = row.get('status')
    return out


def i9_compare(export_on: dict, on_id: str, export_checker: dict, checker_id: str) -> dict:
    """Every diagnosis status that differs between the two arms' round 1 (the combined result), with the reader's own
    run-to-run differences beside it (the reader's request is the same in both arms, so its differences are the noise
    the checker's facts are measured against). Codes and statuses only - and what the judge holds the comparison to
    (findings M-r1-paidsafety-1, -3): each arm's encounter, its export's instance block, and the ICD-10 mode its round
    1 was coded with (the round's context, D-X-54); and each arm's round-1 facts (round_facts: its state, failure kind
    and the two F4 shapes), which the judge holds to I6 and to the format pair as it holds a scored document's rounds
    (finding M-r2-repairs-0)."""
    on, checker = _round_one(export_on, on_id), _round_one(export_checker, checker_id)
    combined_on, combined_checker = _statuses(on.get('diagnoses')), _statuses(checker.get('diagnoses'))
    reader_on = _statuses(_dict(on.get('reader_result')).get('diagnoses'))
    reader_checker = _statuses(_dict(checker.get('reader_result')).get('diagnoses'))

    def differing(left, right):
        return [{'code': code, 'on': left.get(code), 'checker': right.get(code)}
                for code in sorted(set(left) | set(right)) if left.get(code) != right.get(code)]

    def finished(round_):
        value = round_.get('finished_at')
        try:
            when = datetime.fromisoformat(value.replace('Z', '+00:00')) if isinstance(value, str) else None
        except ValueError:
            when = None
        return when if when is not None and when.tzinfo is not None else None
    ends = [finished(on), finished(checker)]
    # when the comparison was measured: the later of the two round 1s' ends, which the judge holds the owner's telling
    # (I9) to come after (decisions-2 Q8); None when either round names no end
    measured_at = max(ends).isoformat() if all(when is not None for when in ends) else None
    return {'schema': I9_SCHEMA, 'on_encounter': on_id, 'checker_encounter': checker_id,
            'instances': [copy.deepcopy(_dict(_dict(export_on).get('instance'))),
                          copy.deepcopy(_dict(_dict(export_checker).get('instance')))],
            'modes': [_dict(on.get('context')).get('icd10'), _dict(checker.get('context')).get('icd10')],
            'arms': [round_facts(on, _dict(export_on).get('official_lists')),
                     round_facts(checker, _dict(export_checker).get('official_lists'))],
            'differing_statuses': differing(combined_on, combined_checker),
            'reader_run_to_run': differing(reader_on, reader_checker),
            'diagnoses_on': len(combined_on), 'diagnoses_checker': len(combined_checker), 'measured_at': measured_at}


# --- command line --------------------------------------------------------------------------------------------------------

def _read(path) -> dict:
    return json.loads(Path(path).read_text(encoding='utf-8'))


def _write(value, path) -> None:
    text = json.dumps(value, indent=2, sort_keys=True, ensure_ascii=True) + '\n'
    if path:
        Path(path).write_text(text, encoding='utf-8')
    else:
        sys.stdout.write(text)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description='Score one document of the paid program (content-free output).')
    commands = parser.add_subparsers(dest='command', required=True)
    one = commands.add_parser('score')
    one.add_argument('--key', required=True)
    one.add_argument('--export', required=True)
    one.add_argument('--encounter', required=True)
    one.add_argument('--document')
    one.add_argument('--adjudications')
    one.add_argument('--out')
    nine = commands.add_parser('i9')
    nine.add_argument('--on', required=True)
    nine.add_argument('--on-encounter', required=True)
    nine.add_argument('--checker', required=True)
    nine.add_argument('--checker-encounter', required=True)
    nine.add_argument('--out')
    args = parser.parse_args(argv)
    try:
        if args.command == 'score':
            out = score_export(_read(args.key), _read(args.export), args.encounter,
                               _read(args.document) if args.document else None,
                               _read(args.adjudications) if args.adjudications else None)
            print(f"{out['doc_id']}: {out['verdict']}, {len(out['rows'])} rows "
                  f"({', '.join(f'{kind} {count}' for kind, count in sorted(out['counts'].items())) or 'none'})",
                  file=sys.stderr)
        else:
            out = i9_compare(_read(args.on), args.on_encounter, _read(args.checker), args.checker_encounter)
            print(f"I9: {len(out['differing_statuses'])} statuses differ, reader run to run "
                  f"{len(out['reader_run_to_run'])}", file=sys.stderr)
    except (ScoreInputError, OSError, ValueError, KeyError) as exc:
        print(f'not scored: {type(exc).__name__}: {exc}', file=sys.stderr)
        return 2
    _write(out, args.out)
    return 0


if __name__ == '__main__':
    sys.exit(main())
