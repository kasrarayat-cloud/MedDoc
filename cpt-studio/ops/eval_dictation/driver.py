"""The note writer's paid pairs, one at a time (lane T, T3; DS-34; V1-D-13; REV5 section 5.4). Run only by the lead.

    cd cpt-studio
    python -B -m ops.eval_dictation.driver next --criteria <file> --criteria-sha256 <hex> --scripts <folder> \\
        --run <folder> --credentials-file <coder's key file> --authorization-ref <the owner's recorded go>
    python -B -m ops.eval_dictation.driver read --run <folder> --step pair-1 --passed --by '<who read it>'
    python -B -m ops.eval_dictation.driver status --criteria <file> --criteria-sha256 <hex> --run <folder>

**The criteria file** (`dictation-note-criteria@1`, JSON) is committed before the first send and named by its sha256,
which the driver checks at start: without the file, or with another sha256, nothing runs. It holds the cap and the two
reserves (REV5 5.4: $15, $2.68 a pair, $1.34 a note), the must-act pass line (proposed 12 in a realistic note, 4 in a
short one), each script used (its template, its length, the sha256 of its transcript text, the words a correct note
leaves out, every plant with its expected outcome, and for a fit note its expected `fits` and `better_template`), the
pairs in order (a short and a realistic script each) and the single notes. The driver checks its shape; a person checks
its content, and reads each note against its script: the driver records that read, never makes it.

**One step at a time.** The steps are the pairs in order, then the single notes. `next` runs the next step only when
every earlier step's read is recorded as passed (a failed read stops the pairs: REV5 5.4), and only when the spend so
far plus the step's reserve fits under the cap. Each note's request is the product's own (dictation.note.request.build
over the released template, the other enabled template and lane N's answer schema); its free token count must give a
worst case within the note reserve, or nothing is sent, so the reserve stays a true bound. A send is never repeated: a
note whose send was made is a ledger row, whatever its outcome, and a step with any ledger row is not run again.

**What is recorded**, in the run folder: `ledger.jsonl`, one row per send (ids, counts, money, times, the fit answer and
its expectation, the must-act entries by reason, the flags, the gaps, the accounting failures, a table template's rows
and cells (lane B's B1: each cell read as the sentence it is); never a transcript word, an answer's text or a key),
`answers/<request sha256>.json` (each answer as its final message, which dictation.note.request.ReplayNoteWriter
reads, so every regression replays free), and `reads.json` (each step's read: passed or not, by whom, when, and the
sha256 of the reader's note file).

The money is priced by the product's own studio.fable.pricing (cost_usd of the reported usage; a send whose cost cannot
be priced counts at its reserve). The key file is read by the coder's own loader only when a note is counted or sent,
never printed, logged or stored.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[2]  # cpt-studio/
CRITERIA_FORMAT = 'dictation-note-criteria@1'
CRITERIA_KEYS = ('schema', 'cap_usd', 'pair_reserve_usd', 'note_reserve_usd', 'must_act_pass_line', 'scripts', 'pairs',
                 'singles')
SCRIPT_KEYS = ('template', 'length', 'transcript_sha256', 'left_out_words', 'plants', 'fit')
PLANT_KEYS = ('id', 'kind', 'expected')
FIT_KEYS = ('fits', 'better_template')
LENGTHS = ('short', 'realistic')
SCRIPT_ID = re.compile(r'[a-z0-9][a-z0-9_-]{0,63}\Z')
SHA = re.compile(r'[0-9a-f]{64}\Z')
MAX_CRITERIA_BYTES = 1024 * 1024
MAX_SCRIPT_BYTES = 256 * 1024
LEDGER, READS, ANSWERS = 'ledger.jsonl', 'reads.json', 'answers'
# SPEC 3.5's segments@1 text rule: a segment ends after '.', '?' or '!' followed by white space, and at a line break.
SENTENCE_END = re.compile(r'(?<=[.?!])\s+|\n+')
SET_ASIDE_REASONS = ('filler', 'spoken_command', 'self_correction', 'repetition', 'not_for_the_note', 'identifier',
                     'other')


class Refused(Exception):
    """The driver will not go on; the words say why (fixed words and ids, never a transcript or a key)."""


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _product():
    """Django set up, and the product's modules the driver uses (one implementation: the product's)."""
    if str(APP_ROOT) not in sys.path:
        sys.path.insert(0, str(APP_ROOT))
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'cptstudio.settings')
    import django
    from django.apps import apps
    if not apps.ready:
        django.setup()
    from dictation import library
    from dictation.note import request as note_request
    from dictation.note import schema as note_schema
    from studio.fable import pricing
    return library, note_request, note_schema, pricing


# --- the criteria --------------------------------------------------------------------------------------------------

def _money(value, name) -> Decimal:
    try:
        amount = Decimal(value) if isinstance(value, str) else None
    except InvalidOperation:
        amount = None
    if amount is None or not amount.is_finite() or amount <= 0:
        raise Refused(f'the criteria\'s {name} is not a positive amount of US dollars written as text')
    return amount


def _exact_keys(value, keys, where):
    if not isinstance(value, dict) or set(value) != set(keys):
        raise Refused(f'{where} does not hold exactly the keys {", ".join(keys)}')
    return value


@dataclass(frozen=True)
class Criteria:
    sha256: str
    cap: Decimal
    pair_reserve: Decimal
    note_reserve: Decimal
    pass_line: dict
    scripts: dict
    steps: tuple  # (step name, (script id, ...)) in order: pair-1, pair-2, ..., single-1, ...


def load_criteria(path, expected_sha256) -> Criteria:
    """The criteria file at ``path``, whose bytes must have the sha256 ``expected_sha256`` (the committed file the lead
    names), checked for shape; Refused otherwise, before anything else runs."""
    if not isinstance(expected_sha256, str) or not SHA.match(expected_sha256):
        raise Refused('no criteria sha256 was named: the driver runs only against its committed criteria file')
    try:
        raw = Path(path).read_bytes()
    except (OSError, TypeError):
        raise Refused('the criteria file cannot be read: the driver runs only against its committed criteria file') \
            from None
    if len(raw) > MAX_CRITERIA_BYTES:
        raise Refused('the criteria file is too large')
    if sha256_hex(raw) != expected_sha256:
        raise Refused('the criteria file is not the one named (its sha256 differs)')
    try:
        data = json.loads(raw.decode('utf-8'))
    except (UnicodeDecodeError, ValueError):
        raise Refused('the criteria file is not JSON') from None
    _exact_keys(data, CRITERIA_KEYS, 'the criteria')
    if data['schema'] != CRITERIA_FORMAT:
        raise Refused(f'the criteria\'s schema is not {CRITERIA_FORMAT}')
    cap = _money(data['cap_usd'], 'cap_usd')
    pair_reserve = _money(data['pair_reserve_usd'], 'pair_reserve_usd')
    note_reserve = _money(data['note_reserve_usd'], 'note_reserve_usd')
    if pair_reserve != 2 * note_reserve:
        raise Refused('the criteria\'s pair reserve is not two notes\' reserve')
    pass_line = _exact_keys(data['must_act_pass_line'], LENGTHS, 'the must-act pass line')
    if any(type(pass_line[length]) is not int or pass_line[length] < 0 for length in LENGTHS):
        raise Refused('the must-act pass line is not a whole number for each length')
    scripts = data['scripts']
    if not isinstance(scripts, dict) or not scripts:
        raise Refused('the criteria name no script')
    for script_id, script in scripts.items():
        where = f'script {script_id}'
        if not isinstance(script_id, str) or not SCRIPT_ID.match(script_id):
            raise Refused('a script id is not lowercase letters, digits, - and _')
        _exact_keys(script, SCRIPT_KEYS, where)
        if not isinstance(script['template'], str) or script['template'].count('@') != 1:
            raise Refused(f'{where} does not name a template as id@version')
        if script['length'] not in LENGTHS:
            raise Refused(f'{where}\'s length is not short or realistic')
        if not isinstance(script['transcript_sha256'], str) or not SHA.match(script['transcript_sha256']):
            raise Refused(f'{where} does not give its transcript\'s sha256')
        words = script['left_out_words']
        if not isinstance(words, list) or not all(isinstance(word, str) and word for word in words):
            raise Refused(f'{where}\'s left-out words are not a list of words')
        plants = script['plants']
        if not isinstance(plants, list):
            raise Refused(f'{where}\'s plants are not a list')
        for plant in plants:
            _exact_keys(plant, PLANT_KEYS, f'a plant of {where}')
            if not all(isinstance(plant[key], str) and plant[key] for key in PLANT_KEYS):
                raise Refused(f'a plant of {where} lacks its id, kind or expected outcome')
        fit = _exact_keys(script['fit'], FIT_KEYS, f'{where}\'s fit')
        if type(fit['fits']) is not bool or not isinstance(fit['better_template'], str):
            raise Refused(f'{where}\'s expected fit is not a fits flag and a template id')
    steps = []
    pairs, singles = data['pairs'], data['singles']
    if not isinstance(pairs, list) or not pairs or not isinstance(singles, list):
        raise Refused('the criteria\'s pairs and singles are not lists, or there is no pair')
    used = set()
    for number, pair in enumerate(pairs, 1):
        if not isinstance(pair, list) or len(pair) != 2:
            raise Refused(f'pair {number} is not two scripts')
        if [scripts.get(script_id, {}).get('length') for script_id in pair] != list(LENGTHS):
            raise Refused(f'pair {number} is not a short script then a realistic one')
        steps.append((f'pair-{number}', tuple(pair)))
        used.update(pair)
    for number, script_id in enumerate(singles, 1):
        if script_id not in scripts:
            raise Refused(f'single note {number} names no script of the criteria')
        steps.append((f'single-{number}', (script_id,)))
        used.add(script_id)
    if len(used) != sum(len(scripts_of) for _, scripts_of in steps):
        raise Refused('a script is used twice')
    if used != set(scripts):
        raise Refused('a script of the criteria is in no step')
    return Criteria(sha256=expected_sha256, cap=cap, pair_reserve=pair_reserve, note_reserve=note_reserve,
                    pass_line=dict(pass_line), scripts=scripts, steps=tuple(steps))


def reserve_of(criteria: Criteria, step: str) -> Decimal:
    return criteria.pair_reserve if step.startswith('pair-') else criteria.note_reserve


# --- the run folder ------------------------------------------------------------------------------------------------

def ledger_rows(run: Path) -> list:
    path = Path(run) / LEDGER
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]


def reads(run: Path) -> dict:
    path = Path(run) / READS
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(data, dict):
        raise Refused('reads.json is not an object')
    return data


def spent_usd(rows, criteria: Criteria) -> Decimal:
    """The spend so far: each send's priced cost; a send whose cost could not be priced at the note reserve."""
    total = Decimal(0)
    for row in rows:
        if row.get('sent'):
            cost = row.get('cost_usd')
            total += Decimal(cost) if isinstance(cost, str) else criteria.note_reserve
    return total


def next_step(criteria: Criteria, run: Path):
    """(the next step's name, its script ids), or Refused naming why nothing may run now."""
    done = {row['step'] for row in ledger_rows(run)}
    recorded = reads(run)
    for step, script_ids in criteria.steps:
        if step not in done:
            return step, script_ids
        read = recorded.get(step)
        if read is None:
            raise Refused(f'{step}\'s read is not recorded: the next step waits for it')
        if read.get('passed') is not True:
            raise Refused(f'{step}\'s read did not pass: the pairs stop (REV5 5.4)')
    raise Refused('every step has run')


def record_read(run: Path, step: str, *, passed: bool, by: str, note: bytes = b'', now=None) -> dict:
    """Step ``step``'s read, recorded once: passed or not, by whom, when, and the sha256 of the reader's note."""
    run = Path(run)
    if not any(row['step'] == step for row in ledger_rows(run)):
        raise Refused(f'{step} has not run, so there is nothing to read')
    recorded = reads(run)
    if step in recorded:
        raise Refused(f'{step}\'s read is already recorded; a read is never changed')
    if type(passed) is not bool or not isinstance(by, str) or not by.strip():
        raise Refused('a read needs passed or failed, and who read it')
    entry = {'passed': passed, 'by': by.strip(), 'at': (now or datetime.now(timezone.utc)).isoformat(),
             'note_sha256': sha256_hex(note)}
    recorded[step] = entry
    (run / READS).write_text(json.dumps(recorded, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    return entry


# --- what a note's answer shows (counts only) ----------------------------------------------------------------------

def segments_of(text: str) -> list:
    """The confirmed transcript's segments by SPEC 3.5's segments@1 text rule (each sentence end followed by white
    space, and each line break, ends a segment), as the product cuts a confirmed transcript (one press, no take
    boundary inside a typed text)."""
    return [part.strip() for part in SENTENCE_END.split(text) if part and part.strip()]


def _key(word: str) -> str:
    import unicodedata
    word = unicodedata.normalize('NFC', word)
    start, end = 0, len(word)
    while start < end and unicodedata.category(word[start]).startswith('P'):
        start += 1
    while end > start and unicodedata.category(word[end - 1]).startswith('P'):
        end -= 1
    return word[start:end].casefold()


def measures(answer, segments, template, script: dict, pass_line: dict) -> dict:
    """What one answer shows, as counts (REV5 5.4's measures): the fit answer and whether it is the expected one; the
    must-act entries (V1-D-20: each set-aside entry) by reason and against the pass line; the flags (facts answered
    partly or not dictated); the gaps (required sections with no sentence, or for a table no row); the accounting
    failures (sources not found as one run in their segment, words claimed by nothing or twice: SPEC 3.6's N2 and N6,
    read on their own here). A table template's answer (lane B's B1, T12: its `tables`, BUILD-PLAN 3.3) is read with
    its cells - a cell is a sentence (BP-2): its sources claimed as a sentence's are, a table holding a row fills its
    section - and its rows and cells are counted (`tables`, only for an answer that holds `tables`, so every other
    answer's measures keep their keys). A person still reads the note against its script; nothing here passes or
    fails a pair."""
    keys = {f'S{number}': [_key(word) for word in text.split()] for number, text in enumerate(segments, 1)}
    claims, unlocated = {}, 0

    def place(source, claim):
        nonlocal unlocated
        if not isinstance(source, dict) or source.get('segment') not in keys or not isinstance(source.get('words'), str):
            unlocated += 1
            return
        found = keys[source['segment']]
        if source['words'] == '':
            positions = range(len(found))
            start = 0
        else:
            wanted = [_key(word) for word in source['words'].split()]
            starts = [i for i in range(len(found) - len(wanted) + 1) if found[i:i + len(wanted)] == wanted]
            if not starts:
                unlocated += 1
                return
            free = [i for i in starts if all((source['segment'], i + j) not in claims for j in range(len(wanted)))]
            start = (free or starts)[0]
            positions = range(start, start + len(wanted))
        if claim:
            for index in positions:
                claims[(source['segment'], index)] = claims.get((source['segment'], index), 0) + 1

    sections = answer.get('sections') if isinstance(answer.get('sections'), list) else []
    filled = set()
    for section in sections:
        for item in section.get('items', []) if isinstance(section, dict) else []:
            for sentence in item.get('sentences', []) if isinstance(item, dict) else []:
                for source in sentence.get('sources', []) if isinstance(sentence, dict) else []:
                    place(source, True)
                filled.add(section.get('section'))
    tables = answer.get('tables') if isinstance(answer.get('tables'), dict) else None
    rows = cells = 0
    for key, table in (tables or {}).items():
        for row in table.get('rows', []) if isinstance(table, dict) and isinstance(table.get('rows'), list) else []:
            rows += 1
            for each in row.get('cells', []) if isinstance(row, dict) and isinstance(row.get('cells'), list) else []:
                cells += 1
                sources = each.get('sources') if isinstance(each, dict) else None
                for source in sources if isinstance(sources, list) else []:
                    place(source, True)
            filled.add(key)
    by_reason = {reason: 0 for reason in SET_ASIDE_REASONS}
    for entry in answer.get('set_aside', []) if isinstance(answer.get('set_aside'), list) else []:
        if isinstance(entry, dict):
            place(entry, True)
            reason = entry.get('why') if entry.get('why') in by_reason else 'other'
            by_reason[reason] += 1
    flags = {'partly': 0, 'not_dictated': 0}
    for fact in answer.get('facts', []) if isinstance(answer.get('facts'), list) else []:
        if isinstance(fact, dict) and fact.get('status') in flags:
            flags[fact['status']] += 1
        for source in (fact.get('sources', []) if isinstance(fact, dict) else []):
            place(source, False)
    every = [(label, index) for label, found in keys.items() for index in range(len(found))]
    fit = answer.get('template_fit') if isinstance(answer.get('template_fit'), dict) else {}
    expected = script['fit']
    must_act = sum(by_reason.values())
    line = pass_line[script['length']]
    counted = {} if tables is None else {'tables': {'rows': rows, 'cells': cells}}
    return {
        'fit': {'fits': fit.get('fits'), 'better_template': fit.get('better_template')},
        'fit_expected': dict(expected),
        'fit_matches': fit.get('fits') is expected['fits'] and fit.get('better_template') == expected['better_template'],
        'must_act': {'total': must_act, 'by_reason': by_reason},
        'pass_line': line, 'over_pass_line': must_act > line,
        'flags': flags,
        'gaps': sum(1 for section in template.sections if section.required and section.key not in filled),
        'accounting': {'unlocated_sources': unlocated,
                       'unclaimed_words': sum(1 for position in every if position not in claims),
                       'claimed_twice': sum(1 for count in claims.values() if count > 1)},
        'words': len(every),
        **counted,
    }


# --- one step ------------------------------------------------------------------------------------------------------

def run_next(criteria: Criteria, *, scripts_dir, run, writer, authorization_ref: str, now=None, clock=time.monotonic):
    """Run the next step (one pair, or one single note) through ``writer`` (the product's LiveNoteWriter, or a test's
    fake); its ledger rows. Refused, with nothing sent, when the criteria's order, a read, the cap, a script's text, a
    request's count or the authority says no."""
    library, note_request, note_schema, pricing = _product()
    if not isinstance(authorization_ref, str) or not authorization_ref.strip():
        raise Refused('no authority is named: the paid notes run only on the owner\'s recorded go (OB item 1)')
    run = Path(run)
    rows = ledger_rows(run)
    step, script_ids = next_step(criteria, run)
    spent = spent_usd(rows, criteria)
    reserve = reserve_of(criteria, step)
    if spent + reserve > criteria.cap:
        raise Refused(f'{step} would pass the cap: spent {spent} plus its reserve {reserve} is over {criteria.cap}')
    # every note of the step is built and counted before the first is sent, so a refusal sends nothing
    prepared = []
    for script_id in script_ids:
        script = criteria.scripts[script_id]
        path = Path(scripts_dir) / f'{script_id}.txt'
        try:
            raw = path.read_bytes()
        except OSError:
            raise Refused(f'the text of script {script_id} cannot be read') from None
        if len(raw) > MAX_SCRIPT_BYTES or sha256_hex(raw) != script['transcript_sha256']:
            raise Refused(f'the text of script {script_id} is not the one the criteria name (its sha256 differs)')
        segments = segments_of(raw.decode('utf-8'))
        template_id, _, version = script['template'].partition('@')
        try:
            template = library.load(template_id, int(version))
        except (ValueError, library.TemplateUnavailable):
            raise Refused(f'the template of script {script_id} cannot be used') from None
        # the criteria name no practice: a script is measured as its template's own category is offered it (D562)
        others = library.other_templates(template, template.specialty)
        request = note_request.build(template, others, segments,
                                     note_schema.answer_schema(template, tuple(other.id for other in others)))
        counted = writer.count_input_tokens(request)
        if type(counted) is not int or counted < 1:
            raise Refused(f'the request of script {script_id} could not be counted; nothing was sent')
        worst = note_request.worst_case_usd(counted)
        if worst > criteria.note_reserve:
            raise Refused(f'the worst case of script {script_id} ({worst}) is over the note reserve '
                          f'({criteria.note_reserve}); nothing was sent')
        prepared.append((script_id, script, template, segments, request, counted, worst))
    written = []
    answers = run / ANSWERS
    answers.mkdir(parents=True, exist_ok=True)
    for role, (script_id, script, template, segments, request, counted, worst) in zip(
            ('short', 'realistic') if len(prepared) == 2 else ('single',), prepared):
        started = clock()
        outcome = writer.send(request)
        seconds = round(clock() - started, 3)
        usage = dict(outcome.usage or {})
        cost = pricing.cost_usd(usage) if outcome.sent else Decimal(0)
        row = {'step': step, 'role': role, 'script': script_id, 'template': script['template'],
               'criteria_sha256': criteria.sha256, 'authorization_ref': authorization_ref.strip(),
               'request_sha256': request.sha256, 'state': outcome.state, 'sent': bool(outcome.sent),
               'failure_kind': outcome.failure_kind, 'stop_reason': outcome.stop_reason,
               'refused': outcome.failure_kind == 'declined', 'http_status': outcome.http_status,
               'counted_input_tokens': counted, 'worst_case_usd': str(worst),
               'input_tokens': usage.get('input_tokens'), 'output_tokens': usage.get('output_tokens'),
               'thinking_tokens': usage.get('thinking_tokens'), 'usage': usage,
               'cost_usd': None if cost is None else pricing.usd(cost), 'seconds': seconds,
               'latency_ms': outcome.latency_ms, 'at': (now or datetime.now(timezone.utc)).isoformat()}
        if isinstance(outcome.message, dict):
            (answers / f'{request.sha256}.json').write_text(json.dumps(outcome.message, ensure_ascii=False, indent=2)
                                                            + '\n', encoding='utf-8')
            row['answer_file'] = f'{ANSWERS}/{request.sha256}.json'
            text = note_request.answer_text(outcome.message)
            answer = None
            if text is not None and outcome.state == 'succeeded':
                try:
                    answer = json.loads(text)
                except ValueError:
                    answer = None
            row['readable'] = isinstance(answer, dict)
            if isinstance(answer, dict):
                row.update(measures(answer, segments, template, script, criteria.pass_line))
        with (run / LEDGER).open('a', encoding='utf-8') as ledger:
            ledger.write(json.dumps(row, sort_keys=True) + '\n')
        written.append(row)
    return written


# --- the command line ----------------------------------------------------------------------------------------------

def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog='python -B -m ops.eval_dictation.driver',
                                     description='The note writer\'s paid pairs, one step at a time.')
    commands = parser.add_subparsers(dest='command', required=True)
    step = commands.add_parser('next', help='run the next pair or single note')
    step.add_argument('--criteria', required=True)
    step.add_argument('--criteria-sha256', required=True)
    step.add_argument('--scripts', required=True)
    step.add_argument('--run', required=True)
    step.add_argument('--credentials-file', required=True)
    step.add_argument('--authorization-ref', required=True)
    read = commands.add_parser('read', help='record a step\'s read, once')
    read.add_argument('--run', required=True)
    read.add_argument('--step', required=True)
    verdict = read.add_mutually_exclusive_group(required=True)
    verdict.add_argument('--passed', action='store_true')
    verdict.add_argument('--failed', action='store_true')
    read.add_argument('--by', required=True)
    read.add_argument('--note-file')
    status = commands.add_parser('status', help='what has run, what was read, and the spend')
    status.add_argument('--criteria', required=True)
    status.add_argument('--criteria-sha256', required=True)
    status.add_argument('--run', required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == 'read':
            note = Path(args.note_file).read_bytes() if args.note_file else b''
            entry = record_read(Path(args.run), args.step, passed=bool(args.passed), by=args.by, note=note)
            print(f'{args.step}: read recorded ({"passed" if entry["passed"] else "failed"})')
            return 0
        criteria = load_criteria(args.criteria, args.criteria_sha256)
        if args.command == 'status':
            rows = ledger_rows(Path(args.run))
            print(f'steps run: {len({row["step"] for row in rows})} of {len(criteria.steps)}; '
                  f'sends: {sum(1 for row in rows if row.get("sent"))}; spent: {spent_usd(rows, criteria)} of '
                  f'{criteria.cap}; reads: {json.dumps(reads(Path(args.run)), sort_keys=True)}')
            return 0
        _, note_request, _, _ = _product()
        writer = note_request.LiveNoteWriter(credentials_file=args.credentials_file)
        for row in run_next(criteria, scripts_dir=args.scripts, run=args.run, writer=writer,
                            authorization_ref=args.authorization_ref):
            print(f'{row["step"]} {row["role"]} {row["script"]}: {row["state"]}, cost {row["cost_usd"]}, '
                  f'must-act {row.get("must_act", {}).get("total")}, fit as expected {row.get("fit_matches")}')
        return 0
    except Refused as exc:
        print(f'refused: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':  # pragma: no cover - the lead's entry
    raise SystemExit(main())
