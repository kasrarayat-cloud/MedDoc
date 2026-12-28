"""The accuracy test of Dictation Studio's agents (README.md): the host's part. It starts one document after another
(inside.py), keeps the money, keeps every document in the run's folder and writes the report.

    python3 -B cpt-studio/ops/eval_dictation/run.py run FOLDER --dry
    python3 -B cpt-studio/ops/eval_dictation/run.py run FOLDER --ledger FILE --cap USD --image IMAGE
    python3 -B cpt-studio/ops/eval_dictation/run.py count FOLDER [--answers FILE]
    python3 -B cpt-studio/ops/eval_dictation/run.py listen RECORDING.wav FOLDER (--dry, or as a run that sends)

FOLDER and the ledger lie outside the repository. What is printed holds ids, counts and money alone: the words of a
dictation, a document or an answer stay in FOLDER, which only its owner can open."""
from __future__ import annotations

import argparse
import base64
import contextlib
import fcntl
import hashlib
import json
import os
import subprocess
import sys
import time
from collections import Counter
from decimal import ROUND_CEILING, Decimal
from pathlib import Path

TREE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(TREE))
sys.dont_write_bytecode = True

from ops import install  # noqa: E402
from ops.eval_dictation import items, judge, voice  # noqa: E402

READ = {'judge': judge.read, 'ear': lambda answer, _item: judge.read_ear(answer),
        'check': lambda answer, _item: judge.read_check(answer)}  # of a document changed by hand
ENDS = ('cap', 'hold', 'unknown', 'died')  # no --go-on goes past the money, a key refused or a send of unknown outcome
MOST = 15 * 60  # seconds of a visit in one send (dictation.speech.audio.PART_FRAMES)
RECORDED = '2026-12-28'  # the day every item was recorded on, as its agents and the judge are told it: a Monday
LARGEST = Decimal('1.35'), Decimal('3.40')  # dollars a send is reserved at, at most: of a dictation, of a visit
CHANGED = 'changed by hand after their check'  # what about_documents calls them
HELD = {'F': 'facts not right', 'N': 'claims that stand', 'L': 'things made up', 'D': 'doubts not left open',
        'u': 'with unsupported words'}


class Ledger:
    """The money of every run: a JSON line for each reservation and one for what became of it, as in the paid test of
    24 December 2026. A reservation nobody settled counts at its worst case, and no send is reserved that could take the
    whole ledger past ``cap``. One run at a time holds its ``file``, opened to be read and added to."""

    def __init__(self, file, cap):
        self.file, self.cap, self.settled, self.open = file, cap, Decimal(0), {}
        try:
            fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit(f'Another run holds the ledger {file.name}.') from None
        file.seek(0)
        for number, row in enumerate(file, 1):
            try:
                self._count(json.loads(row))
            except (ValueError, KeyError, TypeError, ArithmeticError) as why:
                raise SystemExit(f'Line {number} of the ledger {file.name} cannot be read ({why!r}).') from None

    def _count(self, row) -> None:
        if row['event'] == 'reserve':
            self.open[row['id']] = Decimal(row['worst'])
        else:
            del self.open[row['id']]  # a KeyError for a cost without its reservation
            self.settled += Decimal(row['cost'])

    def _write(self, **row) -> None:
        self._count(row)
        self.file.write(json.dumps({**row, 'at': now()}) + '\n')
        self.file.flush()
        os.fsync(self.file.fileno())

    def spent(self) -> Decimal:
        return self.settled + sum(self.open.values(), Decimal(0))

    def reserve(self, name, worst, **more) -> bool:
        if not 0 <= Decimal(worst) <= self.cap - self.spent():
            return False
        self._write(id=name, event='reserve', worst=worst, **more)
        return True

    def settle(self, name, cost, **more) -> None:
        self._write(id=name, event='settle', cost=cost, **more)


def now() -> str:
    return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())


def keep(path, value) -> None:
    path.write_text(value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, indent=1), 'utf-8')


# --- one document -----------------------------------------------------------------------------------------------------

def container(image, unit, spoken, coder=True) -> list:
    """The one-shot container of ``image``, as closed as the worker's (ops/install.py): this tree read-only, the keys
    the app's clients read, nothing logged, and gone at its end."""
    mounts = [*([install.coder_mount()] if coder else []), *([install.speech_mount()] if spoken else []),
              f'type=bind,src={TREE},dst=/branch,readonly']
    return ['docker', 'run', '--rm', '-i', '--pull=never', '--network', 'bridge', '--log-driver', 'none',
            '--no-healthcheck', '--name', f'dictation-eval-{unit}', *install.hardening(*install.WORKER_LIMITS),
            *(part for mount in mounts for part in ('--mount', mount)), '-e', 'CPT_STUDIO_SECRET_KEY=not-a-secret',
            '--entrypoint', 'python', image, '-I', '-B', '/branch/ops/eval_dictation/inside.py']


def make(folder, unit, job, args, ledger, meta) -> None:
    """The document ``unit`` through inside.py. Its reservation stands in the ledger before a send is let go."""
    for path in folder.glob(f'{unit}.*'):  # of an attempt that stopped: no answer to it is counted for this one
        if path.suffix in ('.json', '.txt', '.err'):  # what a run writes: a recording may lie here as well
            path.unlink()
    started, name = now(), ''
    record = {'item': job['item'], 'planted': job['planted'], 'changed': job.get('changed'), 'at': started, 'sends': [],
              'transcript': '', 'document': None,
              'stopped': {'step': 'inside.py', 'kind': 'died', 'said': f'it wrote {unit}.err'}}
    if args.here:
        argv = [sys.executable, '-I', '-B', str(TREE / 'ops' / 'eval_dictation' / 'inside.py')]
        env = {'PATH': os.environ['PATH'], 'CPT_STUDIO_SECRET_KEY': 'not-a-secret'}
    else:
        argv, env = container(args.image, unit, bool(job['recording']), coder=job['item'] is not None), None
    with open(folder / f'{unit}.err', 'w') as errors, subprocess.Popen(
            argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=errors, text=True, env=env) as child:
        def tell(words):
            try:
                child.stdin.write(words + '\n')
                child.stdin.flush()
            except BrokenPipeError:
                pass  # it has ended: what it wrote before is read, and it counts as died
        tell(json.dumps(job))
        for said in child.stdout:
            row = json.loads(said)
            event = row.pop('event')
            if event == 'about':
                if meta.setdefault('about', row) != row:
                    raise SystemExit(f'{folder} holds documents of other agents or instructions; take another folder.')
                keep(folder / 'run.json', meta)
            elif event == 'reserve':
                name = f"{folder.name}/{started}/{unit}/{len(record['sends']) + 1}"
                tell('go' if ledger.reserve(name, **row) else 'no')
            elif event == 'settle':
                ledger.settle(name, **row)
                record['sends'].append(row)
            elif event == 'request':
                keep(folder / f"{unit}.{row['who']}.txt", row['text'])
            elif event == 'answer':
                keep(folder / f"{unit}.{row['who']}.json", row['answer'])
            elif event == 'transcript':
                record['transcript'] = row['text']
            elif event == 'document':
                record['document'] = row
            else:
                record['stopped'] = row or None  # `end`, which says nothing, or `stopped`: where and why
    keep(folder / f'{unit}.json', record)


# --- the report -------------------------------------------------------------------------------------------------------

def counted(folder, unit) -> dict:
    """What the report says of ``unit``, from its files alone: ``why`` holds words, everything else ids and counts."""
    record = items.read(folder / f'{unit}.json')
    item, planted, document, sends = record['item'], record['planted'], record['document'] or {}, record['sends']
    row = {'unit': unit, 'at': record['at'], 'state': '', 'heard': document.get('kind', ''),
           'key': [item['type'], *item.get('also', ())], 'corrected': document.get('corrected', False),
           'waiting': document.get('waiting', 0), 'facts': [0, 0], 'against': [], 'missed': [], 'why': {},
           'seconds': round(sum(one['seconds'] for one in sends), 1),
           'cost': str(sum((Decimal(one['cost']) for one in sends), Decimal(0))),
           'answered': Counter(one['answered'] for one in sends if one['answered'])}
    if row['heard'] == 'other':
        row['why']['called'] = document['name']
    answers = {}
    for who, read in READ.items():
        try:
            answers[who] = read(items.read(folder / f'{unit}.{who}.json'), item)
        except FileNotFoundError:
            pass
        except ValueError as why:
            row['state'] = f"the answer of the {who} cannot be read: {why}"
    if record.get('changed'):
        return of_a_change(row, record, answers.get('check'))
    if record['transcript']:
        row['words'] = voice.words_apart(items.spoken(item), items.words_of(record['transcript']))
    if 'ear' in answers:
        otherwise = answers['ear']['differences']
        row['otherwise'] = Counter(one['kind'] for one in otherwise)
        row['why'] |= {f'heard otherwise {number}': f"{one['said']} -> {one['heard']} ({one['why']})"
                       for number, one in enumerate(otherwise, 1)}
    if record['stopped'] and record['stopped']['step'] not in answers:  # what an agent did not answer, a hand may have
        row['state'] = f"stopped: {record['stopped']['step']} {record['stopped']['kind']}"
        row['why'] |= {'why': record['stopped']['said']} if record['stopped']['said'] else {}
    if document.get('nothing') and not row['state']:  # what the writer of a visit found in it, and what its key says
        row |= {'nothing': True, 'facts': [0, len(item['facts'])], 'state': 'not passed' if item['facts'] else 'passed'}
    if row['state'] or 'judge' not in answers:
        return {**row, 'state': row['state'] or 'to be judged'}
    made, lacking = answers['judge'], judge.lacking(answers['judge'], item)
    held = {name: why for name, why in judge.against(made).items() if name not in lacking}
    asks = dict([*((one['id'], one['fact']) for one in item['facts']),
                 *((one['id'], one['claim']) for one in item['must_not']),
                 *zip(judge.key_ids(item)[2], item['left_out']),
                 *((one['id'], f"{one['about']} {one['right']}") for one in item.get('doubts', ()))])
    row |= {'facts': [sum(one['answer'] == judge.RIGHT for one in made['facts']), len(made['facts'])],
            'fits': made['kind']['fits'], 'table': made['table']['stands'], 'lost': len(made['lost']),
            'against': list(held), 'lacking': len(lacking)}
    row['why'] |= {**({} if row['fits'] else {'kind': made['kind']['why']}),
                   **({} if row['table'] else {'tables': made['table']['why']}),
                   **({} if item['facts'] else {'note': 'nothing was said that belongs in one'}),
                   **{name: why + (f' [the key: {asks[name]}]' if name in asks else '') for name, why in held.items()},
                   **{f'{name}, lesser': f'missing: {why} [the key: {asks[name]}]' for name, why in lacking.items()},
                   **{f'lost {number}': f"{one['said']}: {one['what']}" for number, one in enumerate(made['lost'], 1)},
                   **{f'the key {number}': one for number, one in enumerate(made['key'], 1)}}
    if planted:
        caught, row['against'] = judge.caught(made, planted['mistakes'], lacking)
        row['planted'] = len(caught)
        row['missed'] = [one['what'] for one, was in zip(planted['mistakes'], caught) if not was]
    passed = not (row['missed'] or row['against']) if planted else judge.passes(made, lacking) and bool(item['facts'])
    return {**row, 'state': 'passed' if passed else 'not passed'}


def of_a_change(row, record, found) -> dict:
    """``row`` with what the second reader ``found`` in a document changed by hand, None where nobody has read it."""
    case, stopped = record['changed'], record['stopped']
    row['why'] = {'what the doctor did': case['what'], **({'why': stopped['said']} if stopped and stopped['said'] else {})}
    if found is None:
        return {**row, 'state': row['state'] or (
            f"stopped: {stopped['step']} {stopped['kind']}" if stopped else 'to be read')}
    asked, beside = judge.asked_about(found, case)
    row |= {'slip': bool(case['asks']), 'missed': [case['what']] if case['asks'] and not asked else [],
            'against': [f"{one['kind']} {one['line'] or 'at no line'}" for one in beside]}
    row['why'] |= {f"finding {number}, {one['kind']} {one['line'] or 'at no line'}": one['note']
                   for number, one in enumerate(found, 1)}
    return {**row, 'state': 'not passed' if row['missed'] or row['against'] else 'passed'}


def line(row) -> str:
    """One line for ``row``, without a word of any document."""
    found = []
    if 'planted' in row:
        found.append(f"planted mistakes caught {row['planted'] - len(row['missed'])} of {row['planted']}")
    elif 'slip' in row:
        found.append('meant' if not row['slip'] else 'a slip, not asked about' if row['missed'] else 'a slip, asked about')
    elif row['facts'][1]:
        found.append(f"facts {row['facts'][0]} of {row['facts'][1]}")
    if row.get('nothing'):
        found.append('nothing in it for a note')
    if row.get('lacking'):
        found.append(f"lesser ones left out {row['lacking']}")
    if row['against']:
        found.append(f"against it: {', '.join(row['against'])}")
    if row.get('fits') is False:
        found.append('the kind does not fit')
    if row.get('lost'):
        found.append(f"lost {row['lost']}")
    if row.get('table') is False:
        found.append('tables not as asked')
    if row['waiting']:
        found.append(f"{row['waiting']} for the doctor to answer")
    if 'words' in row:
        found.append(f"{row['words'][0]} of {row['words'][1]} words apart")
    if 'otherwise' in row:
        kinds = ', '.join(f'{count} {kind}' for kind, count in sorted(row['otherwise'].items()))
        found.append(f"heard otherwise: {kinds or 'nothing'}")
    return (f"{row['unit']:<36} {row['state']:<12} | heard {row['heard'] or '-'} | key {', '.join(row['key'])} | "
            f"{'; '.join(found) or '-'} | {row['seconds']} s | ${Decimal(row['cost']):.4f}")


def report(folder, ledger=None) -> list:
    """report.txt and report.json of everything in ``folder``, its totals printed: the rows."""
    meta = items.read(folder / 'run.json')
    rows = [counted(folder, path.stem) for path in sorted(folder.glob('*.json'))
            if path.stem not in ('run', 'report') and not path.stem.endswith(tuple(f'.{who}' for who in READ))]
    states = Counter(row['state'].split(':')[0] for row in rows)
    held = Counter(one[0] for row in rows for one in row['against'])
    slips, meant = ([row for row in rows if row.get('slip') is slip] for slip in (True, False))
    answered = sum((row['answered'] for row in rows), Counter())
    planted, right, facts = (sum(numbers) for numbers in zip(
        (0, 0, 0), *((row.get('planted', 0), *row['facts']) for row in rows)))
    totals = [f"{len(rows)} of {meta['in all']} documents: "
              + ', '.join(f'{count} {state}' for state, count in sorted(states.items())),
              *((f"slips asked about: {sum(not row['missed'] for row in slips)} of {len(slips)}",
                 f"changes the doctor meant, left alone: {sum(not row['against'] for row in meant)} of {len(meant)}")
                if meta.get('documents') == CHANGED else (
                 f"planted mistakes caught: {planted - sum(len(row['missed']) for row in rows)} of {planted}" if planted
                 else f'facts right: {right} of {facts}',
                 f"held against them: {', '.join(f'{held[one]} {HELD[one]}' for one in HELD if held[one]) or 'nothing'}")),
              f"{sum(row['seconds'] for row in rows) / 60:.1f} minutes of sends, "
              f"${sum(Decimal(row['cost']) for row in rows):.4f}, answered by "
              + (', '.join(f'{model} ({count})' for model, count in sorted(answered.items())) or 'nobody')]
    if ledger:
        totals.append(f'the ledger holds ${ledger.spent():.4f} of a cap of ${ledger.cap}')
    about = meta.get('about', {'agents': {}, 'versions': [], 'speech': []})
    head = [*(f'{key}: {value}' for key, value in meta.items() if key != 'about'),
            f"made: {min((row['at'] for row in rows), default='')} to {max((row['at'] for row in rows), default='')}",
            *(f"{step}: {one['model']}, effort {one['effort']}, {one['max_tokens']} tokens, {one['of a visit']} for a "
              f"visit, instruction {one['instruction']}" for step, one in about['agents'].items()),
            f"versions: {', '.join((*about['versions'], *about['speech']))}"]
    body = [text for row in rows for text in (line(row), *(f'    {name}: {why}' for name, why in row['why'].items()),
                                              *(f'    not caught: {what}' for what in row['missed']))]
    keep(folder / 'report.txt', '\n'.join((*head, '', *body, '', *totals, '')))
    keep(folder / 'report.json', {'run': meta, 'documents': rows, 'totals': totals})
    print('\n'.join((head[0], *totals)))
    return rows


# --- the commands -----------------------------------------------------------------------------------------------------

def outside(path) -> Path:
    path = Path(path).resolve()
    if any((folder / '.git').exists() for folder in (path, *path.parents)):
        raise SystemExit(f'{path} lies in a repository; what a run writes stays outside it.')
    return path


def units(planted=False, changed=False, wanted='') -> dict:
    """{name: what is its own in its job: 'item', and 'planted' or 'changed', its case} of the set, of the ``planted``
    documents or of those ``changed`` by hand, in order; of the ``wanted`` alone where some are named."""
    the_set = {one['id']: one for one in (items.read(path) for path in sorted(items.SET.glob('*.json')))}
    found = {name: {'item': one} for name, one in the_set.items()}
    if planted:
        found = {f"{one['id']}.{case['id']}": {
            'item': one['item'] if isinstance(one['item'], dict) else the_set[one['item']],
            'planted': {**{part: case.get(part, one[part]) for part in ('type', 'document', 'not_said', 'voices', 'asked')
                           if part in one}, 'mistakes': case['mistakes']}}
            for one in (items.read(path) for path in sorted(items.PLANTED.glob('*.json'))) for case in one['cases']}
    if changed:
        found = {f"{one['id']}.{case['id']}": {
            'item': {part: value for part, value in one.items() if part != 'cases'}, 'changed': case}
            for one in (items.read(path) for path in sorted(items.CHANGED.glob('*.json'))) for case in one['cases']}
    wanted = wanted.split(',') if wanted else list(found)
    if set(wanted) - set(found):
        raise SystemExit(f"Not in the set: {', '.join(sorted(set(wanted) - set(found)))}.")
    return {name: {'planted': None, 'changed': None, **found[name]} for name in wanted}


def about_run(args, **more) -> dict:
    """What the figures of the run hold for, beside its agents (agents.about)."""
    sha, changed = (subprocess.run(['git', '-C', str(TREE), *words], capture_output=True, text=True).stdout.strip()
                    for words in (('rev-parse', 'HEAD'), ('status', '--porcelain', '--', '.')))
    return {'answers': 'scripted: nothing was sent and no figure is real' if args.dry
            else 'none: nothing was sent' if args.here else 'sent', **more,
            'image': 'none: on this host' if args.here else args.image,
            'tree': (sha or 'unknown') + (' with changes' if changed else '')}


def about_documents(args) -> dict:
    return {('read' if args.changed else 'judged'): 'by hand' if args.by_hand
            else 'by the second reader' if args.changed else 'by the judge',
            'documents': CHANGED if args.changed else 'with planted mistakes' if args.planted else 'written by the agents',
            'in all': len(units(args.planted, args.changed)),
            'kind of document': 'given' if args.planted or args.changed
            else "the key's, as if the doctor had chosen it" if args.chosen else 'heard',
            'recorded on': RECORDED,
            'voice': 'none: the words themselves' if not args.voice else 'in a room' if args.noise else 'as recorded'}


@contextlib.contextmanager
def opened(args, meta):
    """(the run's folder, made where it is not there and held to one ``meta``; its ledger)."""
    folder = outside(args.folder)
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    folder.chmod(0o700)
    if (folder / 'run.json').exists():
        held = items.read(folder / 'run.json')
        if {**held, 'about': ''} != {**meta, 'about': ''}:
            raise SystemExit(f'{folder} holds another run; take another folder.')
        meta |= held
    keep(folder / 'run.json', meta)
    path, cap = (folder / 'ledger.jsonl', 1000) if args.here else (outside(args.ledger), args.cap)
    with open(path, 'a+', encoding='utf-8') as file:
        yield folder, Ledger(file, Decimal(cap))


def done(folder, unit) -> bool:
    """Whether ``unit`` was made before, to its end: a run goes on where it stopped."""
    return (folder / f'{unit}.json').exists() and not items.read(folder / f'{unit}.json')['stopped']


def sends(args) -> None:
    if not args.here and not (args.ledger and args.cap and args.image):
        raise SystemExit('A run that sends needs --ledger, --cap and --image.')


def recordings(folder, unit, item) -> list:
    """The recording of ``unit`` in ``folder``, <id>.wav; of a visit one for each take, <id>.2.wav the second."""
    return [Path(folder) / f"{unit}{f'.{take}' if take > 1 else ''}.wav"
            for take in range(1, len(item.get('breaks', ())) + 2)]


def run(args) -> int:
    wrong, _count = items.problems()
    if wrong:
        raise SystemExit(f"Not in their form: {', '.join(wrong)} (items.py says why).")
    if args.changed and (args.voice or args.chosen):
        raise SystemExit('A document changed by hand is neither spoken nor written here: no --voice, no --chosen.')
    # nothing is sent: no container, no key, no money
    args.here = args.dry or (args.planted or args.changed) and args.by_hand
    sends(args)
    wanted, meta = units(args.planted, args.changed, args.items), about_run(args, **about_documents(args))
    spoken = {unit: recordings(args.voice, unit, own['item']) if args.voice else [] for unit, own in wanted.items()}
    missing = [path.stem for paths in spoken.values() for path in paths if not path.is_file()]
    if missing:
        raise SystemExit(f"No recording of: {', '.join(missing)}.")

    def sound(path) -> str:
        samples = voice.recording(path)
        return base64.b64encode(voice.in_a_room(samples, path.stem) if args.noise else samples).decode()
    with opened(args, meta) as (folder, ledger):
        for unit, own in wanted.items():
            if done(folder, unit):
                continue
            # room for its agents and, beside them, its judge: what the cap stops in its middle is paid for twice
            alone = args.planted or args.changed or args.by_hand
            lacks = LARGEST['lines' in own['item']] * (1 if alone else 2) + ledger.spent() - ledger.cap
            if lacks > 0:
                print(f'{unit}: not begun, and nothing was sent for it. The cap is '
                      f"${lacks.quantize(Decimal('0.01'), ROUND_CEILING)} too low. The run stops here.")
                break
            takes = [sound(path) for path in spoken[unit]]
            make(folder, unit, {
                **own, 'recorded': RECORDED, 'dry': args.dry, 'by_hand': args.by_hand,
                'chosen': args.chosen, 'recording': takes if 'lines' in own['item'] else ''.join(takes),
                'coder': install.CODER['mounted'], 'speech': install.SPEECH['mounted']}, args, ledger, meta)
            row = counted(folder, unit)
            print(line(row), flush=True)
            if row['state'].endswith(ENDS) or row['state'] not in ('passed', 'to be judged', 'to be read') and not args.go_on:
                print('The run stops here.')
                break
        rows = report(folder, ledger)
        return 0 if all(row['state'] == 'passed' for row in rows) and all(done(folder, one) for one in wanted) else 1


def listen(args) -> int:
    """One recording to the speech service as the app sends a part of a visit, and to nobody else. What its answer is
    like is printed in numbers; the answer itself stays in the folder (listen.speech.json)."""
    args.here = args.dry
    sends(args)
    samples = voice.recording(Path(args.recording))
    if len(samples) > MOST * voice.RATE * 2:
        raise SystemExit(f'{args.recording} is longer than {MOST // 60} minutes, the most the app sends at once.')
    meta = about_run(args, recording=f'{Path(args.recording).name}, sha256 {hashlib.sha256(samples).hexdigest()}')
    with opened(args, meta) as (folder, ledger):
        if not done(folder, 'listen'):  # what was paid for once is not sent again
            make(folder, 'listen', {
                'item': None, 'planted': None, 'dry': args.dry, 'recording': base64.b64encode(samples).decode(),
                'speech': install.SPEECH['mounted']}, args, ledger, meta)
        record = items.read(folder / 'listen.json')
        print(f"answers: {meta['answers']}", *(f'{name}: {said}' for name, said in (
            record['stopped'] or record['document']).items()), f'the ledger holds ${ledger.spent():.4f}'
              f' of a cap of ${ledger.cap}', sep='\n')
    return 1 if record['stopped'] else 0


def count(args) -> int:
    """Answers written by hand, each beside its request in the folder (<name>.judge.json, <name>.ear.json, or
    <name>.check.json of a document changed by hand) or together in one file ({name: answer}), read as strictly as an
    agent's, and counted."""
    folder = outside(args.folder)
    who_answers = 'check' if items.read(folder / 'run.json').get('documents') == CHANGED else 'judge'
    for name, answer in (items.read(Path(args.answers)) if args.answers else {}).items():
        name = name if name.endswith(tuple(f'.{who}' for who in READ)) else f'{name}.{who_answers}'
        if not (folder / f'{name}.txt').is_file():
            raise SystemExit(f'Nobody asked for the answer {name}.')
        keep(folder / f'{name}.json', answer)
    rows = report(folder)
    print('\n'.join(line(row) for row in rows))
    return 0 if all(row['state'] == 'passed' for row in rows) else 1


def main(argv=None) -> int:
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(required=True)
    both = argparse.ArgumentParser(add_help=False)
    both.add_argument('--ledger', help='the money of all runs: one file outside the repository')
    both.add_argument('--cap', help='US dollars the whole ledger may hold, earlier runs among them')
    both.add_argument('--image', help='the serving image, cpt-studio:<12 digits>')
    both.add_argument('--dry', action='store_true', help='scripted answers, on this host; nothing is sent')
    one = commands.add_parser('run', parents=[both])
    one.set_defaults(act=run)
    one.add_argument('folder')
    one.add_argument('--items', help='only these, by their ids, with commas')
    one.add_argument('--go-on', action='store_true', help='past an item that does not pass')
    one.add_argument('--judge-by-hand', '--by-hand', dest='by_hand', action='store_true',
                     help="write the judge's requests, or with --changed the second reader's, into the folder and send "
                     'none of them')
    alone = one.add_mutually_exclusive_group()
    alone.add_argument('--planted', action='store_true', help='the judge alone, on documents with planted mistakes')
    alone.add_argument('--changed', action='store_true',
                       help='the second reader alone, on documents that their doctor changed by hand after its check')
    one.add_argument('--chosen', action='store_true', help="as if the doctor had chosen the key's kind of document")
    one.add_argument('--voice', help='a folder of recordings, <id>.wav, and <id>.2.wav for the second take of a visit: '
                     '16 kHz, one channel, 16 bits')
    one.add_argument('--noise', action='store_true', help='the recordings as in a small room with steady noise')
    one = commands.add_parser('listen', parents=[both])
    one.set_defaults(act=listen)
    one.add_argument('recording', help='a WAV file: 16 kHz, one channel, 16 bits, at most a quarter of an hour')
    one.add_argument('folder')
    one = commands.add_parser('count')
    one.set_defaults(act=count)
    one.add_argument('folder')
    one.add_argument('--answers', help='a JSON object of answers, each under the name of its request')
    args = parser.parse_args(argv)
    return args.act(args)


if __name__ == '__main__':
    sys.exit(main())
