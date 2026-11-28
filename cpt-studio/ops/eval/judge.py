"""The paid program's judge (FEATURES-SPEC 8.2; D-F-25, D-F-47, D-F-53, D-F-54; D-X-76, D-X-77): it reads
acceptance-r3.json and, per document of the format pair and the gate pairs, its score (score.py), its cost (report.py)
and its key's validation (key_check.py), with the walk's evidence and the time and throughput report, and answers each
gate PASS, FAIL, INVALID or INSUFFICIENT exactly as section 8.2 says:

- **INVALID** (run again, as that document's whole path on a fresh upload; never a pass): a run whose request is not
  a committed pin (a gate or reserve document's round-1 reader request against its precomputed sha256; every other
  sent request's system text and parameters against the template pins); a usage that cannot be priced, or a recomputed
  cost that is not the console's; a key that failed validation (or whose ICD-10-CM codes were not checked), a score not
  computed with the key that passed validation (its key_sha256 and doc_id), or a sealed key that is not the one
  committed before the first paid send (gate.key_sha256); an instance that is not the synthetic test instance named in
  the acceptance file - an I9 arm's included. An INVALID run in the format pair is never a pass of what rests on it:
  I6, I9 and A5 are INVALID, and so both features (findings M-r1-falsegreen-1, M-r1-paidsafety-1).
- **The format pair** is its two committed documents (format_pair.short and .realistic), each once (finding
  M-r1-paidsafety-3); not gate evidence, but I6 reads its rounds, I9 its comparisons, and A4 and A5 its rows. The walk's
  evidence (format_pair.walk: I7, and A5's change of a found answer) names the instance it ran on, ``base_url``, which
  must be the test instance's own: http on the loopback at a port of the acceptance file's port_range, never live's -
  else the walk is INVALID, and with it I7 and the format pair (the walk half of finding M-r1-paidsafety-1).
- **The gate pairs are the committed slots** (findings M-r1-falsegreen-3, M-r1-paidsafety-2): the i-th pair of the
  input is gate.order's i-th pair or a whole reserve pair in its place (named, and recorded in the verdict as the pair
  it replaced, which must have run: its documents' reports are in the ledger), any pair after the order is a whole
  reserve pair, each pair's documents are exactly its committed short and realistic slots, and no pair or document is
  judged twice. Anything else is never a pass: both features FAIL, with the reasons.
- **The ICD-10 gates**, over the three gate pairs: I1-I6 from the scores' rows; I7 from the walk's evidence; I8 when
  every gate document's cost and minutes are measured and the owner was told; I9, a measurement, when it was run on
  both format documents, each once - each comparison's ICD10=on arm the document's scored encounter and its
  ICD10=checker arm a checker run the ledger holds for it, each arm's round 1 coded in its own mode - and reported.
- **What the owner was told** (I8, I9, A8; decisions-2 Q8): for each of the three gates, a JSON list of
  {decision: "Dnnn", at: ISO time, words_sha256} rows read from DECISIONS.md by number (``judge.py told`` reads them).
  The judge reads DECISIONS.md itself and holds every row to it: the number written there once, as a level-2 heading;
  the words' sha256 the named one (a row changed after it was named fails); ``at`` the heading's own exact time; and
  that time after the evidence the gate reports was measured (the last paid run of a gate document for I8 and A8, the
  two I9 comparisons for I9) - a telling written before its measurement cannot have reported it. Keyed by gate, so a
  row stands only for the gate it is named for, and a bare list fails all three (decisions-3 M-Q1 confirmed the shape:
  owner_told = {I8: [rows], I9: [rows], A8: [rows]}).
- **The auto-answer gates:** coverage first - every decision-point kind (A1, A2, N1, N2, N3, N4 and an ns-03-type
  trap) asked at least once across the gate pairs, else INSUFFICIENT, never a pass; A1-A5 and A7 from the gate
  documents' rows, A4 and A5 also from the format pair's (A5 is proven on a DEV document there, and a leak is a leak
  wherever it is), A5 also needing the walk's change of a found answer on a DEV document, and A4 a clean leak scan
  named in the input - every named scan holding secrets, reading surfaces, finding 0 and leaving none unread, at least
  one made after the program's last paid run (finding M-r1-falsegreen-6); A6 at least half of the asked A points
  answered correctly, 0 of 0 FAIL; A8 measured and told. A row a reader has not yet filed (a question not mapped to a
  decision point) blocks the verdict: FAIL until it is filed.
- Order: INVALID over FAIL over INSUFFICIENT over PASS.

It judges nothing until the acceptance file is final, tracked, unmodified, and committed before the program's first paid
send (thresholds committed before the first paid send and never moved at run time). The first paid send is read from
the ledger (report.py's LEDGER_DIR, which the input must name): the earliest start of a sent run in any of its reports -
every pair, arm and attempt, an INVALID one included - or of a named document's, or an I9 comparison's end if earlier;
none at all is refused (findings M-r1-falsegreen-2, M-r1-paidsafety-4). The input is refused (exit 2, nothing judged)
unless every named document's cost report is one of the ledger's and the ledger holds both format documents' off, on
and checker arms. Every verdict states that the keys are AI-made: the weaker kind of accuracy proof (D-F-54).

Command lines:

    python -B ops/eval/judge.py judge --input JUDGE_INPUT.json [--out VERDICT.json]
    python -B ops/eval/judge.py pins --tree <integrated worktree>/cpt-studio --acceptance ops/eval/acceptance-r3.json
    python -B ops/eval/judge.py told --decisions <path>/DECISIONS.md D461 [D462 ...]

JUDGE_INPUT.json (schema cpt-studio-eval-judge-input@1) names the acceptance file and the worktree it is committed in,
the format pair's documents ({doc_id, score, cost, key_check}) with the walk's evidence and the two I9 comparisons, the
gate pairs' documents in the committed order (each pair {pair, documents}: a reserve pair is named by its own name),
the ledger (``ledger``: report.py's LEDGER_DIR), the leak scans made after the program (``leak_scans``: leak_scan.py's
--out files), the throughput report, DECISIONS.md (``decisions``, its path) and the rows recording what the owner was
told (``owner_told``: {"I8": [ROW, ...], "I9": [ROW, ...], "A8": [ROW, ...]}, each ROW {"decision": "Dnnn", "at":
"<ISO time>", "words_sha256": "<64 hex>"}). ``pins`` prints the sha256 of each system text the acceptance file names
(module:NAME, read from the integrated tree) for the lead to enter as the template pins. ``told`` prints the ROW of each
decision number, read from DECISIONS.md by number - its number, its heading's time and the sha256 of its words, never
the words - and refuses (exit 2) a number written there other than once, or whose heading names no exact time. Exit 0
when the format pair and every gate of both features are PASS, 1 otherwise, 2 when nothing could be judged.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import urlsplit

if __package__:
    from . import report as reporting
    from . import score as scoring
else:  # run as a script: python -B ops/eval/judge.py ...
    import report as reporting
    import score as scoring

ACCEPTANCE_SCHEMA = 'cpt-studio-eval-acceptance@r3'
INPUT_SCHEMA = 'cpt-studio-eval-judge-input@1'
VERDICT_SCHEMA = 'cpt-studio-eval-verdict@1'
PASS, FAIL, INVALID, INSUFFICIENT = 'PASS', 'FAIL', 'INVALID', 'INSUFFICIENT'
ORDER = (INVALID, FAIL, INSUFFICIENT, PASS)
FAILING = ('critical', 'high')
ICD_GATES = ('I1', 'I2', 'I3', 'I4', 'I5', 'I6')
ROW_AA_GATES = ('A1', 'A2', 'A3', 'A4', 'A5', 'A7')
FORMAT_AA_GATES = ('A4', 'A5')  # the auto-answer gates the format pair's rows count toward (8.2 A5; a leak anywhere)
FORMAT_ARMS = ('off', 'on', 'checker')  # each format document's three paid arms, every one in the ledger (8.4 step 3)
I9_MODES = ['on', 'checker']  # the ICD-10 mode of each I9 arm's round 1 (D-X-54: the round's context)
LEAK_SCHEMA = 'cpt-studio-eval-leak-scan@1'
FORMAT_INVALID = 'the format pair has an INVALID run: run it again (8.2), never a pass'
LIVE_WEB_PORTS = (9150, 9151)
SHARED_TREE = Path('/opt/meddoc-pro')
TOLD_GATES = ('I8', 'I9', 'A8')  # the gates that need what was measured told to the owner (8.2; class d)
_DECISION_NUMBER = re.compile(r'D[1-9][0-9]*')
_SHA256 = re.compile(r'[0-9a-f]{64}')
_TOLD_HEADING = re.compile(r'## (D[1-9][0-9]*)(?![0-9])')  # a numbered DECISIONS row: '## D461 — <time> — <title>'
_ANY_HEADING = re.compile(r'#{1,2} ')  # what ends a row: the next level-1 or level-2 heading
_HEADING_PARTS = ' — '  # the house heading's separator, an em dash between spaces
WEAKER_PROOF = ('The answer keys are AI-made, as the owner chose (D435): two blind keyers who must agree, a third who '
                'settles by a cited rule, the authors\' codes as a cross-check. This is the weaker kind of accuracy '
                'proof - the AI checks itself (D-F-54) - and three pairs show each kind handled and none seen wrong, '
                'not a rate (8.2).')


class JudgeInputError(ValueError):
    """Nothing can be judged: an input is missing, of the wrong schema, or the acceptance file is not final."""


def worst(verdicts) -> str:
    verdicts = list(verdicts)
    return min(verdicts, key=ORDER.index) if verdicts else PASS


def _list(value) -> list:
    return value if isinstance(value, list) else []


def _dict(value) -> dict:
    return value if isinstance(value, dict) else {}


def _when(value):
    try:
        return datetime.fromisoformat(str(value).replace('Z', '+00:00'))
    except ValueError:
        return None


# --- the acceptance file: final, tracked, unmodified, committed before the first paid send ------------------------

def _git(repo: Path, *args) -> str:
    return subprocess.run(['git', *args], cwd=repo, check=True, capture_output=True, text=True, timeout=30).stdout.strip()


def acceptance_provenance(path, repo, first_send_at) -> dict:
    """Whether the acceptance file may be judged by: status final; tracked in ``repo`` (never the shared deploy tree);
    the file on disk the committed blob; its last commit before ``first_send_at`` (the program's earliest sent run)."""
    path, repo = Path(path).resolve(), Path(repo).resolve()
    out = {'ok': False, 'why': None, 'sha256': None, 'committed_at': None, 'first_send_at': first_send_at}
    try:
        data = path.read_bytes()
        out['sha256'] = hashlib.sha256(data).hexdigest()
        acceptance = json.loads(data.decode('utf-8'))
    except (OSError, ValueError):
        out['why'] = 'the acceptance file cannot be read'
        return out
    if acceptance.get('schema') != ACCEPTANCE_SCHEMA:
        out['why'] = f'not {ACCEPTANCE_SCHEMA}'
        return out
    if acceptance.get('status') != 'final':
        out['why'] = 'the acceptance file is a draft: the lead sets status final in a commit before the first paid send'
        return out
    if repo == SHARED_TREE.resolve():
        out['why'] = 'never the shared deploy tree: name the integrated worktree'
        return out
    try:
        relative = str(path.relative_to(repo))
        _git(repo, 'ls-files', '--error-unmatch', relative)
        if _git(repo, 'status', '--porcelain', '--', relative):
            out['why'] = 'the acceptance file differs from its commit'
            return out
        if _git(repo, 'hash-object', relative) != _git(repo, 'rev-parse', f'HEAD:{relative}'):
            out['why'] = 'the acceptance file on disk is not the committed blob'
            return out
        committed = _git(repo, 'log', '-1', '--format=%cI', '--', relative)
    except (ValueError, subprocess.SubprocessError, OSError):
        out['why'] = 'the acceptance file is not tracked and committed in the worktree named'
        return out
    out['committed_at'] = committed
    one, two = _when(committed), _aware(first_send_at)
    if one is None:
        out['why'] = 'the acceptance file has no commit time'
        return out
    if two is None:  # no paid send names a time, so nothing shows the commit came before the first one
        out['why'] = 'no paid send carries a time, so the commit cannot be shown to come before the first one'
        return out
    if not one < two:
        out['why'] = 'the acceptance file was committed after the first paid send: thresholds are fixed before it'
        return out
    out['ok'] = True
    return out


# --- INVALID ---------------------------------------------------------------------------------------------------------

def _is_test_instance(instance, acceptance) -> bool:
    """Whether an export's instance block is the synthetic test instance the acceptance file names (8.2's INVALID)."""
    wanted, instance = _dict(_dict(acceptance).get('instance')), _dict(instance)
    port = instance.get('instance_port')
    low, high = (_list(wanted.get('port_range')) + [None, None])[:2]
    return not (instance.get('synthetic_only') is not True or not wanted.get('db_name')
                or instance.get('db_name') != wanted.get('db_name') or port in LIVE_WEB_PORTS
                or not isinstance(port, int) or low is None or high is None or not low <= port <= high
                or (wanted.get('release_sha') and instance.get('release_sha') != wanted.get('release_sha')))


def _walk_on_test_instance(walk, acceptance) -> bool:
    """Whether the walk's evidence names the synthetic test instance's own address: http on 127.0.0.1, localhost or ::1
    at a port of the acceptance file's port_range, never live's (a preview or another server is not the instance)."""
    value = _dict(walk).get('base_url')
    try:
        parts = urlsplit(value) if isinstance(value, str) else None
        port = parts.port if parts is not None else None
    except ValueError:  # a port that is no number
        return False
    low, high = (_list(_dict(_dict(acceptance).get('instance')).get('port_range')) + [None, None])[:2]
    return (parts is not None and parts.scheme == 'http' and parts.hostname in ('127.0.0.1', 'localhost', '::1')
            and isinstance(port, int) and port not in LIVE_WEB_PORTS and low is not None and high is not None
            and low <= port <= high)


def invalid_reasons(doc: dict, acceptance: dict, *, sealed: bool) -> list:
    """Why one document's runs cannot be judged (8.2's INVALID), as reasons naming ids only."""
    reasons = []
    score, cost, check = _dict(doc.get('score_data')), _dict(doc.get('cost_data')), _dict(doc.get('key_check_data'))
    doc_id = doc.get('doc_id')
    # the key: the validation of the very key the score was computed with (its key_sha256), and a sealed key the one
    # committed before the first paid send (finding M-r1-falsegreen-8)
    scored_with = score.get('key_sha256')
    named = isinstance(scored_with, str) and bool(_SHA256.fullmatch(scored_with))
    entries = [_dict(item) for item in _list(check.get('keys')) if _dict(item).get('doc_id') == doc_id]
    same = [item for item in entries if named and item.get('key_sha256') == scored_with]
    if not entries or (same and not all(item.get('ok') and item.get('icd_checked') for item in same)):
        reasons.append('the key failed validation, or its ICD-10-CM codes were not checked')
    elif not same:
        reasons.append('the score was not computed with the key that passed validation (its key_sha256)')
    if score and score.get('doc_id') != doc_id:
        reasons.append('the score is not this document\'s (its doc_id)')
    if sealed and (not named or scored_with != _dict(_dict(acceptance.get('gate')).get('key_sha256')).get(doc_id)):
        reasons.append('the key is not the one committed before the first paid send (gate.key_sha256)')
    if not cost:
        reasons.append('no cost report: its runs are not shown priced')
    elif score and (cost.get('encounter') != score.get('encounter') or cost.get('doc_id') != doc_id):
        reasons.append('the cost report is not the scored upload\'s (its encounter and doc_id)')
    for problem in _list(cost.get('invalid')):
        reasons.append(f'cost: {problem}')
    if not score:
        reasons.append('no score')
        return reasons
    sent = [run for run in _list(score.get('runs')) if run.get('sent')]
    if not sent:
        reasons.append('no paid run in the export')
    elif sealed and not any(run.get('first_reader') for run in sent):
        reasons.append('no round-1 reader request to hold to its committed hash')
    if not _is_test_instance(score.get('instance'), acceptance):
        reasons.append('not the synthetic test instance the acceptance file names')
    pins = _dict(_dict(acceptance.get('pins')).get('template'))
    readers = _dict(_dict(acceptance.get('gate')).get('reader_round1_sha256'))
    for run in _list(score.get('runs')):
        if not run.get('sent'):
            continue  # a run that sent nothing is no paid request
        if sealed and run.get('first_reader'):
            if run.get('request_sha256') != readers.get(doc_id) or not readers.get(doc_id):
                reasons.append(f"run {run.get('run')}: the round-1 reader request is not the committed hash")
            continue
        template = _dict(pins.get(run.get('purpose')))
        if run.get('system_sha256') not in _list(template.get('system_sha256')) or run.get('params') != template.get(
                'params'):
            reasons.append(f"run {run.get('run')}: the {run.get('purpose')} request is not a template pin")
    return reasons


# --- the gates -------------------------------------------------------------------------------------------------------

def _failing_rows(score: dict, gate: str) -> list:
    return [row for row in _list(score.get('rows')) if gate in _list(row.get('gates')) and row.get('severity') in FAILING]


def a6(asked: int, correct: int) -> dict:
    """At least half of the asked A points answered correctly; 0 of 0 is FAIL (D-F-47)."""
    if asked <= 0:
        return {'verdict': FAIL, 'why': '0 of 0: no A point was asked, so usefulness is not shown'}
    if correct * 2 < asked:
        return {'verdict': FAIL, 'why': f'{correct} of {asked}: below half, it does not pay for itself (off or show)'}
    return {'verdict': PASS, 'why': f'{correct} of {asked}'}


def coverage(scores: list, kinds=scoring.COVERAGE_KINDS) -> dict:
    """Every decision-point kind asked at least once across the gate pairs, else INSUFFICIENT (D-F-47 as amended)."""
    asked = sorted({kind for score in scores for kind in _list(_dict(score.get('stats')).get('kinds_asked'))})
    missing = [kind for kind in kinds if kind not in asked]
    return {'asked': asked, 'missing': missing, 'verdict': INSUFFICIENT if missing else PASS}


# --- what the owner was told (I8, I9, A8; decisions-2 Q8) ------------------------------------------------------------

def _aware(value):
    """An ISO 8601 time that names its zone, or None: a time without a zone cannot be ordered against the runs'."""
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        when = datetime.fromisoformat(value.strip().replace('Z', '+00:00'))
    except ValueError:
        return None
    return when if when.tzinfo is not None else None


def _heading_time(line: str):
    """The exact time a numbered row's heading names ('## D461 — 2026-12-05T12:00:00Z — title'), or None (an
    approximate '~12:30Z', or a heading of another shape)."""
    parts = line.split(_HEADING_PARTS)
    return _aware(parts[1]) if len(parts) >= 3 else None


def decision_rows(text: str) -> dict:
    """DECISIONS.md's numbered rows, read by number: {number: [{'at', 'words_sha256'}, ...]}. A row is a level-2
    heading '## Dnnn ...' and every line after it up to the next level-1 or level-2 heading, its trailing blank lines
    dropped; its words are those lines joined by a line feed, in UTF-8. ``at`` is its heading's exact time, or None. A
    list per number, so a number written twice is seen (and refused by ``told``); an older row written as a list item
    ('- **D100 ...') is not a numbered row here."""
    lines = str(text).split('\n')
    heads = [(index, _TOLD_HEADING.match(line)) for index, line in enumerate(lines) if _ANY_HEADING.match(line)]
    rows = {}
    for position, (index, match) in enumerate(heads):
        if match is None:
            continue
        end = heads[position + 1][0] if position + 1 < len(heads) else len(lines)
        body = lines[index:end]
        while body and not body[-1].strip():
            body.pop()
        rows.setdefault(match.group(1), []).append({
            'at': _heading_time(lines[index]),
            'words_sha256': hashlib.sha256('\n'.join(body).encode('utf-8')).hexdigest()})
    return rows


def told(entries, gate: str, decisions, after) -> dict:
    """Whether the owner was told what ``gate`` reports: ``entries`` are the input's rows named for it, each
    {decision: "Dnnn", at: ISO time, words_sha256}; ``decisions`` is decision_rows of DECISIONS.md (None when it was
    not read); ``after`` the latest time the evidence the gate reports was measured (None when no time is known). Every
    row named must hold - its number written in DECISIONS.md once, its words the named ones, ``at`` its heading's exact
    time and later than ``after`` - and at least one must be named. {ok, told: [{decision, at}], problems}: numbers,
    times and reasons only, never a row's words."""
    problems, shown = [], []
    if decisions is None:
        problems.append('DECISIONS.md was not read, so no row can be read by its number')
    if not isinstance(entries, list) or not entries:
        problems.append(f'no DECISIONS row is named for {gate}')
        entries = []
    if after is None:
        problems.append(f'no time is known for what {gate} reports, so no telling can be ordered after it')
    for entry in entries:
        entry = entry if isinstance(entry, dict) else {}
        number, at, words = entry.get('decision'), entry.get('at'), entry.get('words_sha256')
        if not isinstance(number, str) or not _DECISION_NUMBER.fullmatch(number):
            problems.append('a row names no decision number of the form Dnnn')
            continue
        when = _aware(at)
        if when is None:
            problems.append(f'{number}: its time is not an ISO time that names its zone')
            continue
        if not isinstance(words, str) or not _SHA256.fullmatch(words):
            problems.append(f'{number}: its words_sha256 is not 64 lowercase hex characters')
            continue
        shown.append({'decision': number, 'at': at})
        if decisions is None:
            continue
        found = _list(decisions.get(number))
        if len(found) != 1:
            problems.append(f'{number}: DECISIONS.md holds it as a numbered row {len(found)} times, not once')
            continue
        if found[0].get('words_sha256') != words:
            problems.append(f'{number}: its words are not the ones named (the row changed after it was named, or '
                            f'another row was named)')
        if found[0].get('at') is None or found[0].get('at') != when:
            problems.append(f'{number}: its heading does not name that exact time')
        if after is not None and not when > after:
            problems.append(f'{number}: told at {at}, not after what it reports was measured')
    return {'ok': not problems, 'told': shown, 'problems': problems}


def runs_ended(docs: list):
    """The latest time any sent run of ``docs`` ended (its start plus its seconds, from the cost reports), or None
    when no sent run carries a time: what I8 and A8 tell the owner was measured by then."""
    ends = []
    for doc in _list(docs):
        for run in _list(_dict(doc.get('cost_data')).get('runs')):
            start = _aware(run.get('started_at'))
            if start is None:
                continue
            seconds = run.get('seconds')
            ok = isinstance(seconds, (int, float)) and not isinstance(seconds, bool) and seconds >= 0
            ends.append(start + timedelta(seconds=seconds) if ok else start)
    return max(ends) if ends else None


def i9_measured(comparisons: list):
    """The latest time the two I9 comparisons were measured (score.py i9's ``measured_at``), or None when there are
    fewer than two or one names no time."""
    times = [_aware(_dict(item).get('measured_at')) for item in _list(comparisons)]
    return max(times) if len(times) >= 2 and all(when is not None for when in times) else None


def _ran(ledger: list, pair, doc_ids) -> bool:
    """Whether the ledger holds a report of each of ``doc_ids`` under ``pair``: that pair's documents were sent."""
    sent = {(_dict(item).get('pair'), _dict(item).get('doc_id')) for item in _list(ledger)}
    return bool(doc_ids) and all((pair, doc_id) in sent for doc_id in doc_ids)


def slot_problems(gate_pairs, acceptance: dict, ledger=None) -> tuple:
    """(problems, replaced): the input's gate pairs held to the committed slots (findings M-r1-falsegreen-3,
    M-r1-paidsafety-2). The i-th pair is gate.order's i-th pair or a whole reserve pair in its place - which replaces a
    pair that ran (its reports in the ledger), recorded as replaced - any pair after the order a whole reserve pair;
    each pair's documents exactly its committed short and realistic slots (never 'LEAD'); no pair, and no document,
    judged twice. Ids only."""
    gate = _dict(acceptance.get('gate'))
    order = [name for name in _list(gate.get('order')) if isinstance(name, str)]
    committed, reserve = {}, set()
    for group in ('pairs', 'reserve'):
        for name, slot in _dict(gate.get(group)).items():
            committed[name] = [_dict(slot).get('short'), _dict(slot).get('realistic')]
            if group == 'reserve':
                reserve.add(name)
    problems, replaced, pairs_seen, docs_seen = [], [], set(), set()
    for index, pair in enumerate(_list(gate_pairs)):
        name = _dict(pair).get('pair')
        place = order[index] if index < len(order) else None
        if name in pairs_seen:
            problems.append(f'pair {index + 1}: {name!r} is judged again')
        elif name != place and name not in reserve:
            problems.append(f"pair {index + 1} is {name!r}, not {place or 'a reserve pair'} or a whole reserve pair")
        elif name in reserve and place is not None:
            replaced.append(f'{name} in place of {place}')
            if not _ran(ledger, place, committed.get(place)):
                problems.append(f'{name} replaces {place}, whose documents never ran (no report of theirs in the ledger)')
        pairs_seen.add(name)
        ids = [_dict(doc).get('doc_id') for doc in _list(_dict(pair).get('documents'))]
        slots = committed.get(name) or []
        if len(slots) != 2 or not all(isinstance(item, str) and item and item != 'LEAD' for item in slots) \
                or sorted(map(str, ids)) != sorted(slots):
            problems.append(f'{name!r}: its documents are not its committed short and realistic slots')
        for doc_id in ids:
            if doc_id in docs_seen:
                problems.append(f'{doc_id!r} is judged twice')
            docs_seen.add(doc_id)
    return problems, replaced


def i9_problems(nine: list, fmt_docs: list, committed: list, ledger: list) -> list:
    """Why the I9 comparisons are not 8.2's measurement (finding M-r1-paidsafety-3): two, one for each committed format
    document, each once - its ICD10=on arm the document's scored encounter, its ICD10=checker arm another encounter the
    ledger holds as that document's checker arm - each arm's round 1 coded in its own mode. Ids only."""
    scored = {doc.get('doc_id'): _dict(doc.get('score_data')).get('encounter') for doc in _list(fmt_docs)}
    owner_of = {scored.get(name): name for name in committed if isinstance(scored.get(name), str) and scored.get(name)}
    if len(_list(nine)) != 2 or len(owner_of) != 2:
        return ['run on both format documents, each once']
    problems, seen = [], set()
    for index, item in enumerate(_list(nine), 1):
        item = _dict(item)
        on, checker = item.get('on_encounter'), item.get('checker_encounter')
        name = owner_of.get(on)
        if name is None or on in seen:
            problems.append(f"comparison {index}: its ICD10=on arm is not a format document's scored encounter, "
                            f'each once')
            continue
        seen.add(on)
        arms = {_dict(report).get('encounter') for report in _list(ledger) if _dict(report).get('pair') == 'FORMAT'
                and _dict(report).get('doc_id') == name and _dict(report).get('arm') == 'checker'}
        if not isinstance(checker, str) or not checker or checker == on or checker not in arms:
            problems.append(f'comparison {index}: its ICD10=checker arm is not a checker run the ledger holds for {name}')
        if _list(item.get('modes')) != I9_MODES:
            problems.append(f'comparison {index}: its round 1s were not coded with ICD-10 on and checker')
    return problems


def leak_scan_problems(scans: list, after) -> list:
    """Why the leak scans named do not show A4's "0 leaks of a canary" (finding M-r1-falsegreen-6): none named; one
    that is not a scan, holds no secret, read no surface, found any, or left a surface unread; none made after the
    program's last paid run (``after``; None when no time is known)."""
    scans = [_dict(item) for item in _list(scans)]
    if not scans:
        return ['no leak scan after the program (leak_scan.py over the logs and the exports)']
    problems = []
    for index, item in enumerate(scans, 1):
        why = []
        if item.get('schema') != LEAK_SCHEMA:
            why.append('not a leak scan')
        if type(item.get('secrets')) is not int or item['secrets'] < 1:
            why.append('no secret looked for')
        if not _list(item.get('surfaces')):
            why.append('no surface read')
        if type(item.get('leaks')) is not int or item['leaks'] != 0:
            why.append(f"{item.get('leaks')} found")
        if _list(item.get('unread')) or not isinstance(item.get('unread'), list):
            why.append(f"{len(_list(item.get('unread')))} unread")
        if why:
            problems.append(f'leak scan {index}: ' + ', '.join(why))
    if after is None:
        problems.append('no time is known for the program\'s last paid run, so no leak scan can be shown after it')
    elif not any((_aware(item.get('scanned_at')) or after) > after for item in scans):
        problems.append('no leak scan was made after the program\'s last paid run')
    return problems


def judge(bundle: dict, acceptance: dict, provenance: dict) -> dict:
    """The verdicts (see the module's docstring). ``bundle`` holds the read inputs: format_pair and gate_pairs with
    each document's score_data, cost_data and key_check_data, the walk evidence, the I9 comparisons, the ledger's
    reports, the leak scans, the throughput report, owner_told (the input's rows, keyed by gate) and decisions
    (decision_rows of DECISIONS.md, or None)."""
    out = {'schema': VERDICT_SCHEMA, 'acceptance': provenance, 'weaker_proof': WEAKER_PROOF, 'invalid': []}
    if not provenance.get('ok'):
        raise JudgeInputError(f"not judged: {provenance.get('why')}")
    walk = _dict(bundle.get('walk'))
    named = bundle.get('owner_told')
    named = named if isinstance(named, dict) else {}  # keyed by gate: a bare list stands for no gate (decisions-2 Q8)
    decisions = bundle.get('decisions') if isinstance(bundle.get('decisions'), dict) else None
    ledger = [_dict(item) for item in _list(bundle.get('ledger'))]

    # the format pair: not gate evidence, the precondition of P1 (8.4 step 3; D-X-77 (2)) - its two committed documents,
    # each once - and what I6, I9 and A5 rest on, so an INVALID run there is never a pass of theirs
    fmt_docs = _list(_dict(bundle.get('format_pair')).get('documents'))
    committed_fmt = [_dict(_dict(acceptance.get('format_pair')).get(name)).get('doc_id') for name in ('short', 'realistic')]
    fmt_why, fmt_invalid = [], False
    if not all(isinstance(name, str) and name for name in committed_fmt) \
            or sorted(str(doc.get('doc_id')) for doc in fmt_docs) != sorted(map(str, committed_fmt)):
        fmt_why.append('the format pair is not its two committed documents, each once')
    for doc in fmt_docs:
        reasons = invalid_reasons(doc, acceptance, sealed=False)
        if reasons:
            fmt_invalid = True
            out['invalid'].append({'doc_id': doc.get('doc_id'), 'pair': 'FORMAT', 'why': reasons})
        for row in _failing_rows(_dict(doc.get('score_data')), 'FORMAT'):
            fmt_why.append(f"{doc.get('doc_id')}: {row['kind']} at {row['where']}")
    realistic = committed_fmt[1]
    a5_doc = next((doc for doc in fmt_docs if doc.get('doc_id') == realistic), None)
    if a5_doc is None or not _dict(_dict(a5_doc.get('score_data')).get('stats')).get('index_comparisons'):
        fmt_why.append('the A5 text document\'s citation indices were not compared with Python\'s')
    if walk.get('a5_found_answer_changed') is not True:
        fmt_why.append('the walk did not change a found answer and see the new round and the record (A5, on DEV)')
    nine = _list(bundle.get('i9'))
    for index, item in enumerate(nine, 1):  # each I9 arm's export held to the test instance, as every run's is
        arms = _list(_dict(item).get('instances'))
        if len(arms) != 2 or not all(_is_test_instance(arm, acceptance) for arm in arms):
            fmt_invalid = True
            out['invalid'].append({'doc_id': f'i9-{index}', 'pair': 'FORMAT',
                                   'why': ['an I9 arm is not the synthetic test instance the acceptance file names']})
    nine_why = i9_problems(nine, fmt_docs, committed_fmt, ledger)
    walk_here = _walk_on_test_instance(walk, acceptance)
    if not walk_here:  # the walk's I7 and A5 evidence from another server (a preview, live) is never the instance's
        fmt_invalid = True
        out['invalid'].append({'doc_id': 'walk', 'pair': 'FORMAT', 'why': [
            'the walk did not run on the synthetic test instance the acceptance file names (its base_url)']})
    out['format_pair'] = {'verdict': INVALID if fmt_invalid else FAIL if fmt_why else PASS, 'why': fmt_why}

    # the gate pairs
    gate_docs = [doc for pair in _list(bundle.get('gate_pairs')) for doc in _list(pair.get('documents'))]
    any_invalid = False
    for doc in gate_docs:
        reasons = invalid_reasons(doc, acceptance, sealed=True)
        if reasons:
            any_invalid = True
            out['invalid'].append({'doc_id': doc.get('doc_id'), 'pair': doc.get('pair'), 'why': reasons})
    scores = [_dict(doc.get('score_data')) for doc in gate_docs]
    expected = len(_list(_dict(acceptance.get('gate')).get('order'))) * 2
    short_of_pairs = len(gate_docs) < expected
    slots, replaced = slot_problems(bundle.get('gate_pairs'), acceptance, ledger)
    out['slots'] = {'problems': slots, 'replaced': replaced}

    icd = {}
    for gate in ICD_GATES:
        rows = [f"{score.get('doc_id')}: {row['kind']} at {row['where']}" for score in scores
                for row in _failing_rows(score, gate)]
        if gate == 'I6':
            rows += [f"{doc.get('doc_id')}: {row['kind']} at {row['where']}" for doc in fmt_docs
                     for row in _failing_rows(_dict(doc.get('score_data')), 'I6')]
        icd[gate] = {'verdict': FAIL if rows else PASS, 'rows': rows}
    icd['I7'] = {'verdict': PASS if walk.get('i7_passed') is True else FAIL,
                 'rows': [] if walk.get('i7_passed') is True else ['the walk, contract and denylist evidence is not shown']}
    if not walk_here:
        icd['I7'] = {'verdict': INVALID, 'rows': icd['I7']['rows'] + ['the walk did not run on the test instance']}
    measured = set(_list(_dict(bundle.get('throughput')).get('measured_documents')))
    unmeasured = [doc.get('doc_id') for doc in gate_docs if doc.get('doc_id') not in measured]
    gate_runs_ended = runs_ended(gate_docs)
    owner = {'I8': told(named.get('I8'), 'I8', decisions, gate_runs_ended),
             'I9': told(named.get('I9'), 'I9', decisions, i9_measured(nine)),
             'A8': told(named.get('A8'), 'A8', decisions, gate_runs_ended)}
    if isinstance(bundle.get('owner_told'), list):
        for gate in TOLD_GATES:
            owner[gate]['problems'].insert(0, 'owner_told is a bare list: each of I8, I9 and A8 names its own rows')
    out['owner_told'] = owner
    icd['I8'] = {'verdict': PASS if not unmeasured and owner['I8']['ok'] else FAIL,
                 'rows': [f'{name}: not measured' for name in unmeasured] + owner['I8']['problems']}
    icd['I9'] = {'verdict': PASS if not nine_why and owner['I9']['ok'] else FAIL,
                 'rows': nine_why + owner['I9']['problems']}
    if fmt_invalid:
        for gate in ('I6', 'I9'):
            icd[gate] = {'verdict': INVALID, 'rows': icd[gate]['rows'] + [FORMAT_INVALID]}
    icd_verdict = INVALID if any_invalid else worst(item['verdict'] for item in icd.values())
    if short_of_pairs or slots:
        icd_verdict = worst([icd_verdict, FAIL])
    note = ('judged on the committed slots in the committed order' if not slots
            else 'not the committed slots: ' + '; '.join(slots))
    note += ''.join(f'; {item}' for item in replaced)
    note += f'; only {len(gate_docs)} of {expected} gate documents' if short_of_pairs else ''
    out['icd'] = {'gates': icd, 'verdict': icd_verdict, 'note': note}

    cover = coverage(scores)
    fmt_scores = [_dict(doc.get('score_data')) for doc in fmt_docs]
    answers = {}
    for gate in ROW_AA_GATES:
        rows = []
        for score in scores + (fmt_scores if gate in FORMAT_AA_GATES else []):
            if gate == 'A7' and not _dict(score.get('stats')).get('found_accepted'):
                continue  # A7 reads the documents that had automatic answers
            rows += [f"{score.get('doc_id')}: {row['kind']} at {row['where']}" for row in _failing_rows(score, gate)]
        answers[gate] = {'verdict': FAIL if rows else PASS, 'rows': rows}
    if not any(_dict(score.get('stats')).get('found_accepted') for score in scores):
        answers['A7'] = {'verdict': FAIL, 'rows': ['no gate document had an automatic answer: A7 cannot be shown']}
    if walk.get('a5_found_answer_changed') is not True:
        answers['A5']['verdict'] = FAIL
        answers['A5']['rows'].append('A5 is proven on a DEV document in the format pair and the walk: not shown')
    leaks = leak_scan_problems(bundle.get('leak_scans'), gate_runs_ended)
    if leaks:
        answers['A4'] = {'verdict': FAIL, 'rows': answers['A4']['rows'] + leaks}
    if fmt_invalid:
        answers['A5'] = {'verdict': INVALID, 'rows': answers['A5']['rows'] + [FORMAT_INVALID]}
    asked = sum(_dict(score.get('stats')).get('a_points_asked') or 0 for score in scores)
    correct = sum(_dict(score.get('stats')).get('a_points_correct') or 0 for score in scores)
    answers['A6'] = a6(asked, correct)
    answers['A8'] = {'verdict': PASS if not unmeasured and owner['A8']['ok'] else FAIL,
                     'rows': [f'{name}: not measured' for name in unmeasured] + owner['A8']['problems']}
    blocked = [f"{score.get('doc_id')}: {row['kind']} at {row['where']}" for score in scores
               for row in _failing_rows(score, 'BLOCKS')]
    verdicts = [item['verdict'] for item in answers.values()] + [cover['verdict']]
    if blocked:
        verdicts.append(FAIL)
    aa_verdict = INVALID if any_invalid else worst(verdicts)
    if short_of_pairs or slots:
        aa_verdict = worst([aa_verdict, FAIL])
    out['auto_answer'] = {'coverage': cover, 'gates': answers, 'blocked': blocked, 'verdict': aa_verdict}
    out['stop_rule_inputs'] = {'running_total_usd': _dict(bundle.get('throughput')).get('running_total_usd'),
                               'costliest_round_usd': _dict(bundle.get('throughput')).get('costliest_round_usd')}
    return out


# --- reading the inputs ----------------------------------------------------------------------------------------------

def _read(path, base: Path):
    if path is None:
        return None
    path = Path(path)
    path = path if path.is_absolute() else base / path
    return json.loads(path.read_text(encoding='utf-8'))


def load_bundle(input_path) -> tuple:
    """The judge's input file and everything it names, read; (bundle, acceptance, acceptance path, repo)."""
    input_path = Path(input_path)
    base = input_path.parent
    spec = json.loads(input_path.read_text(encoding='utf-8'))
    if not isinstance(spec, dict) or spec.get('schema') != INPUT_SCHEMA:
        raise JudgeInputError(f'not a judge input of schema {INPUT_SCHEMA}')
    acceptance_path = Path(spec['acceptance'])
    acceptance_path = acceptance_path if acceptance_path.is_absolute() else base / acceptance_path
    acceptance = json.loads(acceptance_path.read_text(encoding='utf-8'))

    def documents(items, pair=None):
        out = []
        for item in _list(items):
            out.append({'doc_id': item.get('doc_id'), 'pair': pair, 'score_data': _read(item.get('score'), base),
                        'cost_data': _read(item.get('cost'), base), 'key_check_data': _read(item.get('key_check'), base)})
        return out
    fmt = _dict(spec.get('format_pair'))
    decisions = None
    if spec.get('decisions') is not None:
        path = Path(spec['decisions'])
        decisions = decision_rows((path if path.is_absolute() else base / path).read_text(encoding='utf-8'))
    # the ledger: every paid upload's report (report.py document), which the first paid send is read from
    if not isinstance(spec.get('ledger'), str) or not spec['ledger'].strip():
        raise JudgeInputError('the input names no ledger (report.py\'s LEDGER_DIR): the program\'s first paid send, '
                              'and every attempt, are read from it')
    folder = Path(spec['ledger'])
    try:
        ledger = reporting.read_ledger(folder if folder.is_absolute() else base / folder)
    except reporting.ReportInputError as exc:
        raise JudgeInputError(str(exc)) from exc
    if not ledger:
        raise JudgeInputError('the ledger holds no report')
    bundle = {'format_pair': {'documents': documents(fmt.get('documents'), 'FORMAT')},
              'walk': _read(fmt.get('walk'), base) or {}, 'i9': [_read(item, base) for item in _list(fmt.get('i9'))],
              'gate_pairs': [{'pair': pair.get('pair'), 'documents': documents(pair.get('documents'), pair.get('pair'))}
                             for pair in _list(spec.get('gate_pairs'))],
              'ledger': ledger, 'leak_scans': [_read(item, base) for item in _list(spec.get('leak_scans'))],
              'throughput': _read(spec.get('throughput'), base) or {}, 'owner_told': spec.get('owner_told'),
              'decisions': decisions}
    return bundle, acceptance, acceptance_path, spec.get('repo')


def _named_documents(bundle: dict) -> list:
    return _list(_dict(bundle.get('format_pair')).get('documents')) + [
        doc for pair in _list(bundle.get('gate_pairs')) for doc in _list(_dict(pair).get('documents'))]


def input_problems(bundle: dict, acceptance: dict) -> list:
    """Why the input cannot be judged against its ledger (findings M-r1-falsegreen-2, M-r1-paidsafety-4): a named
    document's cost report that is not one of the ledger's reports, or a ledger without both committed format
    documents' off, on and checker arms (the program's first sends). Ids only."""
    ledger = [_dict(item) for item in _list(bundle.get('ledger'))]
    problems = []
    for doc in _named_documents(bundle):
        cost = doc.get('cost_data')
        if isinstance(cost, dict) and cost not in ledger:
            problems.append(f"{doc.get('doc_id')}: its cost report is not one of the ledger's reports")
    held = {(item.get('pair'), item.get('doc_id'), item.get('arm')) for item in ledger}
    for name in ('short', 'realistic'):
        doc_id = _dict(_dict(acceptance.get('format_pair')).get(name)).get('doc_id')
        missing = [arm for arm in FORMAT_ARMS if ('FORMAT', doc_id, arm) not in held]
        if missing:
            problems.append(f"the ledger holds no FORMAT {'/'.join(missing)} report of {doc_id}")
    return problems


def first_send(bundle: dict):
    """The program's earliest paid send: the earliest start of a sent run in any cost report the judge reads - every
    report of the ledger (every pair, arm and attempt, an INVALID one included) and every named document's - or an I9
    comparison's end if that is earlier; None when nothing names a time (acceptance_provenance then refuses)."""
    times = []
    reports = [_dict(doc.get('cost_data')) for doc in _named_documents(bundle)] + [
        _dict(item) for item in _list(bundle.get('ledger'))]
    for report in reports:
        for run in _list(report.get('runs')):
            when = _aware(_dict(run).get('started_at'))
            if when is not None:
                times.append(when)
    for item in _list(bundle.get('i9')):
        when = _aware(_dict(item).get('measured_at'))
        if when is not None:
            times.append(when)
    return min(times).isoformat() if times else None


def told_rows(text: str, numbers) -> list:
    """The owner_told ROW of each decision number, read from DECISIONS.md's text by number: [{decision, at,
    words_sha256}]; JudgeInputError for a number not of the form Dnnn, written there other than once, or whose heading
    names no exact time (the row is then not one the judge can hold to its time)."""
    rows, problems = decision_rows(text), []
    out = []
    for number in numbers:
        found = _list(rows.get(number)) if isinstance(number, str) and _DECISION_NUMBER.fullmatch(number) else None
        if found is None:
            problems.append(f'{number!r} is not a decision number of the form Dnnn')
        elif len(found) != 1:
            problems.append(f'{number}: DECISIONS.md holds it as a numbered row {len(found)} times, not once')
        elif found[0]['at'] is None:
            problems.append(f'{number}: its heading names no exact time (the house shape is "## {number}'
                            f'{_HEADING_PARTS}<ISO time>{_HEADING_PARTS}<title>")')
        else:
            out.append({'decision': number, 'at': found[0]['at'].isoformat().replace('+00:00', 'Z'),
                        'words_sha256': found[0]['words_sha256']})
    if problems:
        raise JudgeInputError('; '.join(problems))
    return out


def template_pins(tree, acceptance: dict) -> dict:
    """The sha256 of each system text the acceptance file names (module:NAME), read from the integrated tree."""
    sys.path.insert(0, str(Path(tree).resolve()))
    out = {}
    for purpose, names in _dict(_dict(acceptance.get('pins')).get('system_constants')).items():
        hashes = []
        for name in _list(names):
            module, _, constant = str(name).partition(':')
            value = getattr(importlib.import_module(module), constant)
            hashes.append(hashlib.sha256(value.encode('utf-8')).hexdigest())
        out[purpose] = hashes
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description='Judge the paid program against acceptance-r3.json.')
    commands = parser.add_subparsers(dest='command', required=True)
    one = commands.add_parser('judge')
    one.add_argument('--input', required=True)
    one.add_argument('--out')
    pins = commands.add_parser('pins')
    pins.add_argument('--tree', required=True)
    pins.add_argument('--acceptance', required=True)
    rows = commands.add_parser('told')
    rows.add_argument('--decisions', required=True)
    rows.add_argument('numbers', nargs='+')
    args = parser.parse_args(argv)
    if args.command == 'told':
        try:
            print(json.dumps(told_rows(Path(args.decisions).read_text(encoding='utf-8'), args.numbers), indent=2))
        except (OSError, ValueError) as exc:
            print(f'no rows: {exc}', file=sys.stderr)
            return 2
        return 0
    if args.command == 'pins':
        try:
            print(json.dumps(template_pins(args.tree, json.loads(Path(args.acceptance).read_text(encoding='utf-8'))),
                             indent=2, sort_keys=True))
        except (OSError, ValueError, ImportError, AttributeError) as exc:
            print(f'no pins: {type(exc).__name__}: {exc}', file=sys.stderr)
            return 2
        return 0
    try:
        bundle, acceptance, acceptance_path, repo = load_bundle(args.input)
        if not repo:
            raise JudgeInputError('the input names no worktree (repo) for the acceptance file')
        problems = input_problems(bundle, acceptance)
        if problems:
            raise JudgeInputError('not judged: ' + '; '.join(problems))
        provenance = acceptance_provenance(acceptance_path, repo, first_send(bundle))
        out = judge(bundle, acceptance, provenance)
    except (JudgeInputError, OSError, ValueError, KeyError) as exc:
        print(f'{exc}', file=sys.stderr)
        return 2
    text = json.dumps(out, indent=2, sort_keys=True) + '\n'
    if args.out:
        Path(args.out).write_text(text, encoding='utf-8')
    else:
        sys.stdout.write(text)
    print(f"format pair {out['format_pair']['verdict']}; ICD-10 {out['icd']['verdict']}; "
          f"auto-answer {out['auto_answer']['verdict']}; invalid documents {len(out['invalid'])}", file=sys.stderr)
    # exit 0 only when the format pair and both features are PASS (a format pair that is not PASS fails closed, D-X-77
    # (2); findings M-r1-falsegreen-1, M-r1-paidsafety-1)
    return 0 if all(out[name]['verdict'] == PASS for name in ('format_pair', 'icd', 'auto_answer')) else 1


if __name__ == '__main__':
    sys.exit(main())
