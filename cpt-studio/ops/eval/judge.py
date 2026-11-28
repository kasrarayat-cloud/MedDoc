"""The paid program's judge (FEATURES-SPEC 8.2; D-F-25, D-F-47, D-F-53, D-F-54; D-X-76, D-X-77): it reads
acceptance-r3.json and, per document of the format pair and the gate pairs, its score (score.py), its cost (report.py)
and its key's validation (key_check.py), with the walk's evidence and the time and throughput report, and answers each
gate PASS, FAIL, INVALID or INSUFFICIENT exactly as section 8.2 says:

- **INVALID** (run again, as that document's whole path on a fresh upload; never a pass): a run whose request is not
  a committed pin (a gate or reserve document's round-1 reader request against its precomputed sha256; every other
  sent request's system text and parameters against the template pins); a usage that cannot be priced, or a recomputed
  cost that is not the console's; a key that failed validation (or whose ICD-10-CM codes were not checked); an instance
  that is not the synthetic test instance named in the acceptance file.
- **The ICD-10 gates**, over the three gate pairs: I1-I6 from the scores' rows; I7 from the walk's evidence; I8 when
  every gate document's cost and minutes are measured and the owner was told; I9, a measurement, when the format pair's
  comparison was run for both documents and reported.
- **The auto-answer gates:** coverage first - every decision-point kind (A1, A2, N1, N2, N3, N4 and an ns-03-type
  trap) asked at least once across the gate pairs, else INSUFFICIENT, never a pass; A1-A5 and A7 from the rows (A5 also
  needs the walk's change of a found answer on a DEV document); A6 at least half of the asked A points answered
  correctly, 0 of 0 FAIL; A8 measured and told. A row a reader has not yet filed (a question not mapped to a decision
  point) blocks the verdict: FAIL until it is filed.
- Order: INVALID over FAIL over INSUFFICIENT over PASS.

It judges nothing until the acceptance file is final, tracked, unmodified, and committed before the program's first paid
send (thresholds committed before the first paid send and never moved at run time). Every verdict states that the keys
are AI-made: the weaker kind of accuracy proof (D-F-54).

Command lines:

    python -B ops/eval/judge.py judge --input JUDGE_INPUT.json [--out VERDICT.json]
    python -B ops/eval/judge.py pins --tree <integrated worktree>/cpt-studio --acceptance ops/eval/acceptance-r3.json

JUDGE_INPUT.json (schema cpt-studio-eval-judge-input@1) names the acceptance file and the worktree it is committed in,
the format pair's documents ({doc_id, score, cost, key_check}) with the walk's evidence and the two I9 comparisons, the
gate pairs' documents in the committed order, the throughput report, and the DECISIONS rows recording what the owner
was told ({"I8": ..., "I9": ..., "A8": ...}). ``pins`` prints the sha256 of each system text the acceptance file names
(module:NAME, read from the integrated tree) for the lead to enter as the template pins. Exit 0 when every gate of
both features is PASS, 1 otherwise, 2 when nothing could be judged.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

if __package__:
    from . import score as scoring
else:  # run as a script: python -B ops/eval/judge.py ...
    import score as scoring

ACCEPTANCE_SCHEMA = 'cpt-studio-eval-acceptance@r3'
INPUT_SCHEMA = 'cpt-studio-eval-judge-input@1'
VERDICT_SCHEMA = 'cpt-studio-eval-verdict@1'
PASS, FAIL, INVALID, INSUFFICIENT = 'PASS', 'FAIL', 'INVALID', 'INSUFFICIENT'
ORDER = (INVALID, FAIL, INSUFFICIENT, PASS)
FAILING = ('critical', 'high')
ICD_GATES = ('I1', 'I2', 'I3', 'I4', 'I5', 'I6')
ROW_AA_GATES = ('A1', 'A2', 'A3', 'A4', 'A5', 'A7')
LIVE_WEB_PORTS = (9150, 9151)
SHARED_TREE = Path('/opt/meddoc-pro')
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
    one, two = _when(committed), _when(first_send_at)
    if one is None:
        out['why'] = 'the acceptance file has no commit time'
        return out
    if two is not None and not one < two:
        out['why'] = 'the acceptance file was committed after the first paid send: thresholds are fixed before it'
        return out
    out['ok'] = True
    return out


# --- INVALID ---------------------------------------------------------------------------------------------------------

def invalid_reasons(doc: dict, acceptance: dict, *, sealed: bool) -> list:
    """Why one document's runs cannot be judged (8.2's INVALID), as reasons naming ids only."""
    reasons = []
    score, cost, check = _dict(doc.get('score_data')), _dict(doc.get('cost_data')), _dict(doc.get('key_check_data'))
    doc_id = doc.get('doc_id')
    keys = [item for item in _list(check.get('keys')) if item.get('doc_id') == doc_id]
    if not keys or not keys[0].get('ok') or not keys[0].get('icd_checked'):
        reasons.append('the key failed validation, or its ICD-10-CM codes were not checked')
    if not cost:
        reasons.append('no cost report: its runs are not shown priced')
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
    wanted = _dict(acceptance.get('instance'))
    instance = _dict(score.get('instance'))
    port = instance.get('instance_port')
    low, high = (_list(wanted.get('port_range')) + [None, None])[:2]
    if instance.get('synthetic_only') is not True or not wanted.get('db_name') \
            or instance.get('db_name') != wanted.get('db_name') or port in LIVE_WEB_PORTS \
            or not isinstance(port, int) or low is None or high is None or not low <= port <= high \
            or (wanted.get('release_sha') and instance.get('release_sha') != wanted.get('release_sha')):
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


def judge(bundle: dict, acceptance: dict, provenance: dict) -> dict:
    """The verdicts (see the module's docstring). ``bundle`` holds the read inputs: format_pair and gate_pairs with
    each document's score_data, cost_data and key_check_data, the walk evidence, the I9 comparisons, the throughput
    report and owner_told."""
    out = {'schema': VERDICT_SCHEMA, 'acceptance': provenance, 'weaker_proof': WEAKER_PROOF, 'invalid': []}
    if not provenance.get('ok'):
        raise JudgeInputError(f"not judged: {provenance.get('why')}")
    walk = _dict(bundle.get('walk'))
    told = _dict(bundle.get('owner_told'))

    # the format pair: not gate evidence, the precondition of P1 (8.4 step 3; D-X-77 (2))
    fmt_docs = _list(_dict(bundle.get('format_pair')).get('documents'))
    fmt_why, fmt_invalid = [], False
    for doc in fmt_docs:
        reasons = invalid_reasons(doc, acceptance, sealed=False)
        if reasons:
            fmt_invalid = True
            out['invalid'].append({'doc_id': doc.get('doc_id'), 'pair': 'FORMAT', 'why': reasons})
        for row in _failing_rows(_dict(doc.get('score_data')), 'FORMAT'):
            fmt_why.append(f"{doc.get('doc_id')}: {row['kind']} at {row['where']}")
    realistic = _dict(_dict(acceptance.get('format_pair')).get('realistic')).get('doc_id')
    a5_doc = next((doc for doc in fmt_docs if doc.get('doc_id') == realistic), None)
    if a5_doc is None or not _dict(_dict(a5_doc.get('score_data')).get('stats')).get('index_comparisons'):
        fmt_why.append('the A5 text document\'s citation indices were not compared with Python\'s')
    if walk.get('a5_found_answer_changed') is not True:
        fmt_why.append('the walk did not change a found answer and see the new round and the record (A5, on DEV)')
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
    measured = set(_list(_dict(bundle.get('throughput')).get('measured_documents')))
    unmeasured = [doc.get('doc_id') for doc in gate_docs if doc.get('doc_id') not in measured]
    icd['I8'] = {'verdict': PASS if not unmeasured and told.get('I8') else FAIL,
                 'rows': [f'{name}: not measured' for name in unmeasured] + ([] if told.get('I8') else ['not told'])}
    nine = _list(bundle.get('i9'))
    icd['I9'] = {'verdict': PASS if len(nine) >= 2 and told.get('I9') else FAIL,
                 'rows': [] if len(nine) >= 2 and told.get('I9') else ['run on both format documents and reported']}
    icd_verdict = INVALID if any_invalid else worst(item['verdict'] for item in icd.values())
    if short_of_pairs and icd_verdict == PASS:
        icd_verdict = FAIL
    out['icd'] = {'gates': icd, 'verdict': icd_verdict,
                  'note': 'judged on the gate pairs in the committed order' + (
                      f'; only {len(gate_docs)} of {expected} gate documents' if short_of_pairs else '')}

    cover = coverage(scores)
    answers = {}
    for gate in ROW_AA_GATES:
        rows = []
        for score in scores:
            if gate == 'A7' and not _dict(score.get('stats')).get('found_accepted'):
                continue  # A7 reads the documents that had automatic answers
            rows += [f"{score.get('doc_id')}: {row['kind']} at {row['where']}" for row in _failing_rows(score, gate)]
        answers[gate] = {'verdict': FAIL if rows else PASS, 'rows': rows}
    if not any(_dict(score.get('stats')).get('found_accepted') for score in scores):
        answers['A7'] = {'verdict': FAIL, 'rows': ['no gate document had an automatic answer: A7 cannot be shown']}
    if walk.get('a5_found_answer_changed') is not True:
        answers['A5']['verdict'] = FAIL
        answers['A5']['rows'].append('A5 is proven on a DEV document in the format pair and the walk: not shown')
    asked = sum(_dict(score.get('stats')).get('a_points_asked') or 0 for score in scores)
    correct = sum(_dict(score.get('stats')).get('a_points_correct') or 0 for score in scores)
    answers['A6'] = a6(asked, correct)
    answers['A8'] = {'verdict': PASS if not unmeasured and told.get('A8') else FAIL,
                     'rows': [] if not unmeasured and told.get('A8') else ['measured and told before turn-on']}
    blocked = [f"{score.get('doc_id')}: {row['kind']} at {row['where']}" for score in scores
               for row in _failing_rows(score, 'BLOCKS')]
    verdicts = [item['verdict'] for item in answers.values()] + [cover['verdict']]
    if blocked:
        verdicts.append(FAIL)
    aa_verdict = INVALID if any_invalid else worst(verdicts)
    if short_of_pairs and aa_verdict == PASS:
        aa_verdict = FAIL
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
    bundle = {'format_pair': {'documents': documents(fmt.get('documents'), 'FORMAT')},
              'walk': _read(fmt.get('walk'), base) or {}, 'i9': [_read(item, base) for item in _list(fmt.get('i9'))],
              'gate_pairs': [{'pair': pair.get('pair'), 'documents': documents(pair.get('documents'), pair.get('pair'))}
                             for pair in _list(spec.get('gate_pairs'))],
              'throughput': _read(spec.get('throughput'), base) or {}, 'owner_told': _dict(spec.get('owner_told'))}
    return bundle, acceptance, acceptance_path, spec.get('repo')


def first_send(bundle: dict):
    """The program's earliest sent run, over every document's cost report."""
    times = []
    for doc in _list(_dict(bundle.get('format_pair')).get('documents')) + [
            doc for pair in _list(bundle.get('gate_pairs')) for doc in _list(pair.get('documents'))]:
        for run in _list(_dict(doc.get('cost_data')).get('runs')):
            when = _when(run.get('started_at')) if run.get('started_at') else None
            if when is not None:
                times.append(when)
    return min(times).isoformat() if times else None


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
    args = parser.parse_args(argv)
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
    return 0 if out['icd']['verdict'] == PASS and out['auto_answer']['verdict'] == PASS else 1


if __name__ == '__main__':
    sys.exit(main())
