"""Cost, time and throughput of the paid program (FEATURES-SPEC 8.3; D-X-77; decisions item 5, "Time and throughput").

- **Each run priced by the product's own** ``studio.fable.pricing.cost_usd`` (pricing.py:38-52, rates :18-19),
  recomputed from the raw usage of the run's final message - the bytes the API returned (ProviderRun.response_bytes,
  exported as ``message``), never the stored ``usage`` field - and compared with the console's figure
  (studio.spend.run_spend, exported beside the run). A sent run whose usage cannot be priced, or whose two figures
  differ, makes its document INVALID (8.2); its cost still counts toward the $20, at the worst case it was reserved at.
- **Per document:** its cost to the final state, its costliest round, tokens per pass (purpose), minutes to round 1
  and to the final state, the provider seconds it held a slot, and its peak reservation against the per-document
  ceiling (each send's worst case on top of what the document had spent).
- **The ceiling check of D-X-77 (4):** the running total plus the step's upper - the table's (acceptance-r3.json), or
  the costliest of its kind measured so far in this program if that is higher - at or under the program's $20, before
  each pair, before its second document, before every act that starts a round (the walk's answers or change), before
  any re-run and before any reserve pair. Advisory to the lead, who sends nothing it answers STOP to.
- **The time and throughput report** (8.3): mean, median and maximum cost and minutes for short and realistic
  documents, tokens per pass, the worst reservation against the per-document ceiling, documents a day with 4 provider
  slots, the monthly change at a volume the lead gives, and the format pair's paired comparison (flags off against
  on). The judge reads it for I8 and A8; the owner's install message carries it.

Command lines (outputs: ids, purposes, counts, dollars and minutes; never content):

    python -B ops/eval/report.py document --export EXPORT.json --encounter UUID --doc-id ID \
        --length short|realistic --pair FORMAT|P1|P2|P3|R1|R2 --arm off|on|checker --ledger LEDGER_DIR
    python -B ops/eval/report.py ceiling --ledger LEDGER_DIR --acceptance ops/eval/acceptance-r3.json --step STEP
    python -B ops/eval/report.py summary --ledger LEDGER_DIR --acceptance ops/eval/acceptance-r3.json \
        [--volume DOCUMENTS_A_MONTH] [--out THROUGHPUT.json]

LEDGER_DIR is made once, before the first ceiling check (step format_pair), and every command refuses (exit 2) a ledger
path that names no folder: a mistyped path, an unset variable or a file never reads as a ledger holding $0 (finding
M-r1-paidsafety-6). ``document`` writes the document's report into the ledger - one report per upload (pair, document,
arm and encounter), so an INVALID run's re-run on a fresh upload never writes over the attempt it replaces, and both
count toward the $20 (8.2; findings M-r1-falsegreen-4, M-r1-paidsafety-0); a later export of the same upload replaces
its own report, never with one holding fewer runs - and prints the stop rule's inputs: the document's cost, the
costliest round measured so far and the running total. ``ceiling`` prints GO or STOP (exit 0 or 3) and how many reports
it read. STEP is one of format_pair, pair, document, round, rerun, reserve_pair. Before each act that starts a round
(the walk's answers, or --change-found), the document is exported, ``document`` is run on that export, then ``ceiling
--step round``: a run never reported is not in the ledger.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

DOCUMENT_SCHEMA = 'cpt-studio-eval-cost@1'
THROUGHPUT_SCHEMA = 'cpt-studio-eval-throughput@1'
EXPORT_SCHEMA = 'cpt-studio-eval-export@1'
STEPS = ('format_pair', 'pair', 'document', 'round', 'rerun', 'reserve_pair')
LENGTHS = ('short', 'realistic')
ARMS = ('off', 'on', 'checker')
SETTLED = ('succeeded', 'failed')
TOKEN_KEYS = {'input': 'input_tokens', 'output': 'output_tokens', 'cache_write': 'cache_creation_input_tokens',
              'cache_read': 'cache_read_input_tokens'}
SLOTS = 4  # provider slots (settings.CONCURRENT_DOCUMENTS' default, the spec's "4 provider slots")
DAY_SECONDS = 86_400


class ReportInputError(ValueError):
    """An input the report will not read."""


def _pricing():
    """The product's own pricing module (one implementation, not a copy)."""
    try:
        from studio.fable import pricing
    except ImportError:  # run as a script from anywhere: cpt-studio/ is two folders up
        sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
        from studio.fable import pricing
    return pricing


def _list(value) -> list:
    return value if isinstance(value, list) else []


def _dict(value) -> dict:
    return value if isinstance(value, dict) else {}


def money(value) -> Decimal | None:
    """A stored money figure as an exact Decimal, or None when there is none or it is not a finite amount."""
    if value is None or isinstance(value, bool):
        return None
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None
    return amount if amount.is_finite() else None


def _when(value) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        return datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError:
        return None


def _seconds(start, end) -> float | None:
    one, two = _when(start), _when(end)
    if one is None or two is None:
        return None
    return round((two - one).total_seconds(), 3)


def tokens(usage) -> dict:
    """The tokens one answer used, summed over its attempts (usage.iterations), as pricing.cost_usd sums them."""
    usage = _dict(usage)
    parts = usage.get('iterations') if isinstance(usage.get('iterations'), list) and usage.get('iterations') else [usage]
    out = {name: 0 for name in TOKEN_KEYS}
    for part in parts:
        for name, key in TOKEN_KEYS.items():
            value = _dict(part).get(key)
            if isinstance(value, int) and not isinstance(value, bool) and value > 0:
                out[name] += value
    return out


def price_run(run: dict, pricing=None) -> dict:
    """One run's cost, recomputed from its final message's usage, beside the console's figure. ``priced`` is False when
    its cost cannot be known (a sent run still in flight or of unknown outcome, or a usage cost_usd will not price);
    ``agree`` is True when the recomputed cost equals the console's exactly. ``held`` is what it counts toward a running
    total: its cost, or the worst case it was reserved at when its cost is not known."""
    pricing = pricing or _pricing()
    state, sent, endpoint = run.get('state'), run.get('sent') is True, run.get('endpoint') or ''
    message = run.get('message') if isinstance(run.get('message'), dict) else None
    usage = _dict(message.get('usage')) if message else {}
    if state in ('not_sent', 'cancelled') or (state in SETTLED and not sent) or (not sent and not endpoint):
        cost = Decimal(0)
    elif state in SETTLED and usage:
        cost = pricing.cost_usd(usage)
    elif state == 'failed' and (run.get('http_status') or 0) >= 400 and not _dict(run.get('usage')):
        cost = Decimal(0)  # refused by the API before it answered: nothing billed (studio.spend.run_spend)
    else:
        cost = None
    console, reserve = money(run.get('console_cost')), money(run.get('console_reserve'))
    worst = money(run.get('worst_usd'))
    priced = cost is not None
    agree = priced and console is not None and cost == console
    problems = []
    if not priced:
        problems.append('unpriceable_usage')
    elif not agree:
        problems.append('cost_mismatch')
    held = cost if priced else (worst if worst is not None else reserve)
    return {'run': run.get('id'), 'round': run.get('round'), 'purpose': run.get('purpose'), 'state': state,
            'sent': sent, 'cost_usd': None if cost is None else str(cost), 'console_usd': None if console is None else str(console),
            'held_usd': None if held is None else str(held), 'worst_usd': None if worst is None else str(worst),
            'priced': priced, 'agree': agree, 'problems': problems, 'tokens': tokens(usage),
            'seconds': _seconds(run.get('started_at'), run.get('finished_at')),
            'started_at': run.get('started_at') if sent else None}


def document_report(export: dict, encounter_id: str, *, doc_id: str, length: str, pair: str, arm: str,
                    pricing=None) -> dict:
    """The cost and time of one document of the program, from its export."""
    if not isinstance(export, dict) or export.get('schema') != EXPORT_SCHEMA:
        raise ReportInputError(f'not an export of schema {EXPORT_SCHEMA}')
    if length not in LENGTHS or arm not in ARMS or not pair:
        raise ReportInputError('length, pair and arm are required: short|realistic, a pair name, off|on|checker')
    encounter = next((item for item in _list(export.get('encounters')) if item.get('id') == encounter_id), None)
    if encounter is None:
        raise ReportInputError('the export holds no such encounter')
    rounds = sorted([item for item in _list(encounter.get('rounds')) if isinstance(item, dict)],
                    key=lambda item: item.get('number') or 0)
    number_of = {item.get('id'): item.get('number') for item in rounds}
    runs = sorted([item for item in _list(encounter.get('runs')) if isinstance(item, dict)],
                  key=lambda item: (item.get('created_at') or '', item.get('id') or ''))
    priced = [dict(price_run(run, pricing), round=number_of.get(run.get('round'))) for run in runs]
    held_total = sum((money(item['held_usd']) or Decimal(0) for item in priced), Decimal(0))
    known = all(item['priced'] for item in priced)
    by_round = []
    for item in rounds:
        mine = [run for run in priced if run['round'] == item.get('number')]
        by_round.append({'number': item.get('number'), 'trigger': item.get('trigger'),
                         'automatic': bool(item.get('automatic_from')), 'state': item.get('state'),
                         'runs': len(mine),
                         'held_usd': str(sum((money(run['held_usd']) or Decimal(0) for run in mine), Decimal(0))),
                         'seconds_wall': _seconds(item.get('started_at'), item.get('finished_at')),
                         'seconds_provider': round(sum(run['seconds'] or 0 for run in mine), 3)})
    passes = {}
    for run in priced:
        totals = passes.setdefault(run['purpose'] or '?', {name: 0 for name in TOKEN_KEYS})
        for name in TOKEN_KEYS:
            totals[name] += run['tokens'][name]
    spent, peak = Decimal(0), Decimal(0)
    for run in priced:  # each send's worst case on top of what the document had spent before it (studio.jobs._send)
        worst = money(run['worst_usd'])
        if worst is not None:
            peak = max(peak, spent + worst)
        spent += money(run['held_usd']) or Decimal(0)
    upload = encounter.get('created_at')  # when the document was uploaded: an INVALID run's re-run is a later upload
    first = rounds[0] if rounds else {}
    last = rounds[-1] if rounds else {}
    problems = sorted({problem for run in priced for problem in run['problems']})
    costliest = max((money(item['held_usd']) for item in by_round), default=Decimal(0))
    return {'schema': DOCUMENT_SCHEMA, 'doc_id': doc_id, 'encounter': encounter_id, 'uploaded_at': upload,
            'length': length, 'pair': pair, 'arm': arm, 'runs': priced, 'rounds': by_round, 'passes': passes,
            'held_usd': str(held_total), 'cost_usd': str(held_total) if known else None,
            'costliest_round_usd': str(costliest), 'member_rounds': sum(1 for item in rounds if not item.get('automatic_from')),
            'minutes_to_round1': None if _seconds(upload, first.get('finished_at')) is None
            else round(_seconds(upload, first.get('finished_at')) / 60, 3),
            'minutes_to_final': None if _seconds(upload, last.get('finished_at')) is None
            else round(_seconds(upload, last.get('finished_at')) / 60, 3),
            'final_state': last.get('state'),
            'provider_seconds': round(sum(run['seconds'] or 0 for run in priced), 3),
            'peak_reserved_usd': str(peak), 'invalid': problems,
            'document_ceiling_usd': _dict(export.get('instance')).get('document_ceiling_usd')}


# --- the ledger: every document's report so far ---------------------------------------------------------------------

def ledger_name(report: dict) -> str:
    """One file per upload: its pair, document, arm and encounter. An INVALID run is re-run as that document's whole
    path on a fresh upload (8.2), reported with the same pair, document and arm, so the encounter is what keeps the
    attempt's report - and its cost - beside the re-run's."""
    safe = ''.join(char if char.isalnum() or char in '-_' else '_'
                   for char in f"{report['pair']}-{report['doc_id']}-{report['arm']}-{report['encounter']}")
    return f'{safe}.json'


def ledger_folder(value) -> Path:
    """The ledger's folder, which must exist: a path that names no folder (a mistyped one, an unset variable's '' -
    Path('') is the current folder - or a file) is refused, never read as an empty ledger holding $0."""
    folder = Path(value) if isinstance(value, (str, Path)) else None
    if folder is None or not str(value).strip() or not folder.is_dir():
        raise ReportInputError(f'no ledger folder at {str(value)!r}: make it once, before the first ceiling check')
    return folder


def read_ledger(folder) -> list:
    folder = ledger_folder(folder)
    reports = []
    for path in sorted(folder.glob('*.json')):
        value = json.loads(path.read_text(encoding='utf-8'))
        if isinstance(value, dict) and value.get('schema') == DOCUMENT_SCHEMA:
            reports.append(value)
    return reports


def latest_uploads(reports: list) -> list:
    """Each document's latest upload (per pair, document and arm, by when it was uploaded): what the per-document
    statistics count, once each, where the running total counts every upload."""
    latest = {}
    for report in reports:
        place = (report.get('pair'), report.get('doc_id'), report.get('arm'))
        mine = (str(report.get('uploaded_at') or ''), str(report.get('encounter') or ''))
        if place not in latest or mine > latest[place][0]:
            latest[place] = (mine, report)
    return [report for _, report in sorted(latest.values(), key=lambda item: item[0])]


def running_total(reports: list) -> Decimal:
    """Everything the program has sent so far, every document of every pair, an INVALID one included (8.2)."""
    return sum((money(report.get('held_usd')) or Decimal(0) for report in reports), Decimal(0))


def costliest(reports: list, kind: str) -> Decimal:
    """The costliest of a kind measured so far: a round, a document (also a re-run: a document's whole path again), or
    a pair (also a reserve pair)."""
    if kind == 'round':
        return max((money(item.get('held_usd')) or Decimal(0) for report in reports for item in _list(report.get('rounds'))),
                   default=Decimal(0))
    if kind in ('document', 'rerun'):
        return max((money(report.get('held_usd')) or Decimal(0) for report in reports), default=Decimal(0))
    if kind in ('pair', 'reserve_pair', 'format_pair'):
        pairs = {}
        for report in reports:
            if (report.get('pair') == 'FORMAT') == (kind == 'format_pair'):
                pairs[report.get('pair')] = pairs.get(report.get('pair'), Decimal(0)) + (money(report.get('held_usd')) or Decimal(0))
        return max(pairs.values(), default=Decimal(0))
    raise ReportInputError(f'a step is one of {", ".join(STEPS)}')


def ceiling_check(reports: list, acceptance: dict, step: str) -> dict:
    """D-X-77 (4): GO when the running total plus the step's upper - the table's, or the costliest of its kind measured
    so far if higher - is at or under the program's ceiling."""
    if step not in STEPS:
        raise ReportInputError(f'a step is one of {", ".join(STEPS)}')
    paid = _dict(_dict(acceptance).get('paid'))
    ceiling = money(paid.get('ceiling_usd'))
    table = money(_dict(paid.get('upper_usd')).get(step))
    if ceiling is None or table is None:
        raise ReportInputError('acceptance-r3.json names no ceiling or no upper figure for this step')
    total, measured = running_total(reports), costliest(reports, step)
    upper = max(table, measured)
    after = total + upper
    return {'step': step, 'reports': len(reports), 'running_total_usd': str(total), 'table_upper_usd': str(table),
            'costliest_measured_usd': str(measured), 'upper_usd': str(upper), 'after_usd': str(after),
            'ceiling_usd': str(ceiling), 'costliest_round_usd': str(costliest(reports, 'round')),
            'verdict': 'GO' if after <= ceiling else 'STOP'}


# --- the time and throughput report (8.3) ----------------------------------------------------------------------------

def _stats(values: list) -> dict | None:
    values = [value for value in values if value is not None]
    if not values:
        return None
    if isinstance(values[0], Decimal):
        mean = sum(values, Decimal(0)) / len(values)
        return {'n': len(values), 'mean': str(mean.quantize(Decimal('0.000001'))),
                'median': str(statistics.median(values)), 'max': str(max(values))}
    return {'n': len(values), 'mean': round(statistics.fmean(values), 3), 'median': round(statistics.median(values), 3),
            'max': round(max(values), 3)}


def summary(reports: list, *, volume: int | None = None) -> dict:
    """The 8.3 report over the ledger: the gate documents (arm on) by length, the format pair's paired comparison, the
    worst reservation, throughput with 4 provider slots and the monthly change at ``volume`` documents a month. The
    per-document figures count each document's latest upload once; the running total, the worst reservation and the
    INVALID documents read every upload, an INVALID attempt included."""
    every = reports
    reports = latest_uploads(every)
    gate = [report for report in reports if report.get('arm') == 'on' and report.get('pair') != 'FORMAT']
    by_length = {}
    for length in LENGTHS:
        mine = [report for report in gate if report.get('length') == length]
        passes = {}
        for report in mine:
            for purpose, counts in _dict(report.get('passes')).items():
                totals = passes.setdefault(purpose, {name: [] for name in TOKEN_KEYS})
                for name in TOKEN_KEYS:
                    totals[name].append(counts.get(name, 0))
        by_length[length] = {
            'documents': [report.get('doc_id') for report in mine],
            'cost_usd': _stats([money(report.get('held_usd')) for report in mine]),
            'minutes_to_round1': _stats([report.get('minutes_to_round1') for report in mine]),
            'minutes_to_final': _stats([report.get('minutes_to_final') for report in mine]),
            'tokens_per_pass_mean': {purpose: {name: round(statistics.fmean(values), 1) if values else None
                                               for name, values in counts.items()} for purpose, counts in passes.items()}}
    peaks = [(money(report.get('peak_reserved_usd')) or Decimal(0), money(report.get('document_ceiling_usd')))
             for report in every]
    worst = max(peaks, default=(Decimal(0), None), key=lambda item: item[0])
    provider = [report.get('provider_seconds') for report in gate if report.get('provider_seconds')]
    per_day = int(SLOTS * DAY_SECONDS / statistics.fmean(provider)) if provider else None
    off_rounds = [money(item.get('held_usd')) for report in reports if report.get('pair') == 'FORMAT'
                  and report.get('arm') == 'off' for item in _list(report.get('rounds'))[:1]]
    on_rounds = [money(item.get('held_usd')) for report in reports if report.get('pair') == 'FORMAT'
                 and report.get('arm') == 'on' for item in _list(report.get('rounds'))[:1]]
    mean_on = (sum((money(report.get('held_usd')) or Decimal(0) for report in gate), Decimal(0)) / len(gate)) if gate else None
    mean_off_round = (sum((value or Decimal(0) for value in off_rounds), Decimal(0)) / len(off_rounds)) if off_rounds else None
    member_rounds = statistics.fmean([report.get('member_rounds') or 0 for report in gate]) if gate else None
    monthly, why = None, None
    if volume is None:
        why = 'no volume was given (--volume, documents a month)'
    elif mean_on is None or mean_off_round is None:
        why = 'the gate documents or the format pair flags-off round are not in the ledger'
    else:
        baseline = mean_off_round * Decimal(str(member_rounds))
        monthly = str(((mean_on - baseline) * volume).quantize(Decimal('0.01')))
    return {
        'schema': THROUGHPUT_SCHEMA, 'documents': len(reports), 'uploads': len(every), 'gate_documents': len(gate),
        'by_length': by_length,
        'measured_documents': sorted({report.get('doc_id') for report in reports
                                      if report.get('held_usd') is not None and report.get('minutes_to_final') is not None}),
        'worst_reservation': {'peak_usd': str(worst[0]), 'ceiling_usd': None if worst[1] is None else str(worst[1]),
                              'share': None if not worst[1] else str((worst[0] / worst[1]).quantize(Decimal('0.0001')))},
        'documents_a_day_4_slots': per_day,
        'paired_round1': {'flags_off_mean_usd': _stats(off_rounds), 'flags_on_mean_usd': _stats(on_rounds)},
        'monthly_change': {'volume': volume, 'usd': monthly, 'why_not': why,
                           'formula': '(mean gate document cost - mean flags-off round x mean member rounds) x volume'},
        'running_total_usd': str(running_total(every)), 'costliest_round_usd': str(costliest(every, 'round')),
        'invalid_documents': sorted(report.get('doc_id') for report in every if report.get('invalid')),
        'note': 'measured on synthetic documents at effort high; replaces the estimates of section 0',
    }


# --- command line --------------------------------------------------------------------------------------------------------

def _read(path) -> dict:
    return json.loads(Path(path).read_text(encoding='utf-8'))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description='Cost, time and throughput of the paid program (content-free).')
    commands = parser.add_subparsers(dest='command', required=True)
    one = commands.add_parser('document')
    one.add_argument('--export', required=True)
    one.add_argument('--encounter', required=True)
    one.add_argument('--doc-id', required=True)
    one.add_argument('--length', required=True, choices=LENGTHS)
    one.add_argument('--pair', required=True)
    one.add_argument('--arm', required=True, choices=ARMS)
    one.add_argument('--ledger', required=True)
    gate = commands.add_parser('ceiling')
    gate.add_argument('--ledger', required=True)
    gate.add_argument('--acceptance', required=True)
    gate.add_argument('--step', required=True, choices=STEPS)
    total = commands.add_parser('summary')
    total.add_argument('--ledger', required=True)
    total.add_argument('--acceptance', required=True)
    total.add_argument('--volume', type=int)
    total.add_argument('--out')
    args = parser.parse_args(argv)
    try:
        if args.command == 'document':
            folder = ledger_folder(args.ledger)  # never made here: a mistyped path must not start a ledger at $0
            report = document_report(_read(args.export), args.encounter, doc_id=args.doc_id, length=args.length,
                                     pair=args.pair, arm=args.arm)
            target = folder / ledger_name(report)
            if target.exists():
                earlier = json.loads(target.read_text(encoding='utf-8'))
                if len(_list(_dict(earlier).get('runs'))) > len(report['runs']):
                    raise ReportInputError(f'{target.name} holds {len(earlier["runs"])} runs of this upload; '
                                           f'this export holds {len(report["runs"])}: an older export never replaces it')
            target.write_text(json.dumps(report, indent=2, sort_keys=True) + '\n', encoding='utf-8')
            reports = read_ledger(folder)
            print(json.dumps({'doc_id': report['doc_id'], 'document_usd': report['held_usd'],
                              'costliest_round_usd': str(costliest(reports, 'round')),
                              'running_total_usd': str(running_total(reports)), 'invalid': report['invalid']},
                             sort_keys=True))
            return 0
        if args.command == 'ceiling':
            answer = ceiling_check(read_ledger(args.ledger), _read(args.acceptance), args.step)
            print(json.dumps(answer, sort_keys=True))
            return 0 if answer['verdict'] == 'GO' else 3
        out = summary(read_ledger(args.ledger), volume=args.volume)
        text = json.dumps(out, indent=2, sort_keys=True) + '\n'
        if args.out:
            Path(args.out).write_text(text, encoding='utf-8')
        else:
            sys.stdout.write(text)
        return 0
    except (ReportInputError, OSError, ValueError, KeyError) as exc:
        print(f'no report: {type(exc).__name__}: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
