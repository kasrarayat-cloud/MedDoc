"""The part of a run that needs the app: one document, in a one-shot container of the serving image with this tree
mounted read-only (run.py), or on the host for what sends nothing.

The first line of its input is one JSON object, what to do; its output is JSON lines. Before each send it writes what
the send may cost at most and waits for the next line: only "go" lets it send, which run.py says once the reservation
stands in the ledger. A key is read by the app's own client alone, from the path it is given, when it counts or
sends."""
from __future__ import annotations

import base64
import json
import os
import sys
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
os.environ['DJANGO_SETTINGS_MODULE'] = 'cptstudio.settings'

import django  # noqa: E402

django.setup()

from dictation.agents import note, steps  # noqa: E402
from dictation.jobs import UNITS_PER_USD  # noqa: E402
from dictation.models import DictationJob as Job  # noqa: E402
from dictation.speech import audio, fake, transport  # noqa: E402
from ops.eval_dictation import agents, judge  # noqa: E402
from studio.fable import client as fable_client  # noqa: E402


def emit(event, **values) -> None:
    print(json.dumps({'event': event, **values}), flush=True)


class Money:
    def reserve(self, step, model, worst) -> bool:
        emit('reserve', step=step, model=model, worst=str(Decimal(worst) / UNITS_PER_USD))
        return sys.stdin.readline() == 'go\n'

    def settle(self, step, outcome, cost, seconds) -> None:
        emit('settle', step=step, state=outcome.state, failure=outcome.failure_kind, status=outcome.http_status,
             cost=str(Decimal(cost) / UNITS_PER_USD), seconds=seconds, answered=outcome.returned_model,
             input=outcome.usage.get('input_tokens'), output=outcome.usage.get('output_tokens'))


class Scripted:
    """The answers of a dry run, made of the key instead of by a model: the writer's document holds every fact, the
    first check finds something so that the corrector is asked too, and the judge holds against it what was planted and
    nothing else. The counts are made up from the characters."""

    def __init__(self, item, mistakes):
        self.item, self.planted, self.checks = item, {one['caught_by'][0] for one in mistakes}, 0
        self.step_of = {agent.system + more: step for step, agent in {**steps.AGENTS, **agents.OWN}.items()
                        for more in ('', agent.addendum)}

    def count_input_tokens(self, request) -> int:
        return len(fable_client.canonical(request.params)) * 4 // 15

    def send(self, request):
        answer = json.dumps(getattr(self, self.step_of[request.params['system']])())
        return fable_client.message_outcome({
            'type': 'message', 'role': 'assistant', 'model': request.params['model'], 'stop_reason': 'end_turn',
            'content': [{'type': 'text', 'text': answer}], 'usage': {
                'input_tokens': self.count_input_tokens(request), 'output_tokens': len(answer) * 4 // 15}}, sent=True)

    def pick_type(self) -> dict:
        return {'type': self.item['type'], 'name': 'A document of the script', 'kind': 'report', 'sure': True}

    def write_note(self) -> dict:
        return {'title': '', 'not_said': self.item['left_out'], 'sections': [{
            'title': 'What was said', 'as': 'list', 'lines': [{'text': one['fact']} for one in self.item['facts']]}]}

    fix_note = write_note

    def check_note(self) -> dict:
        self.checks += 1
        return {'findings': [{'kind': 'changed', 'line': 'N1', 'note': 'A finding of the script.'}][self.checks - 1:]}

    def judge(self) -> dict:
        words, wrong, (facts, claims, unsaid) = 'of the script', self.planted, judge.key_ids(self.item)
        return {'kind': {'fits': True, 'why': ''}, 'table': {'stands': True, 'why': ''}, 'lost': [], 'key': [],
                'facts': [{'id': one, 'answer': 'wrong' if one in wrong else 'right', 'words': words,
                           'part': 'planted' if one in wrong else ''} for one in facts],
                'must_not': [{'id': one, 'stands': one in wrong, 'words': words} for one in claims],
                'left_out': [{'id': one, 'answer': 'made_up' if one in wrong else 'named', 'words': words}
                             for one in unsaid],
                'unsupported': [{'words': words, 'why': 'planted'}] if judge.UNSUPPORTED in wrong else []}

    def ear(self) -> dict:
        return {'differences': []}


def main() -> None:
    job = json.loads(sys.stdin.readline())
    item, planted, spoken = job['item'], job['planted'], job['recording']
    asker = agents.Asker(Scripted(item, planted['mistakes'] if planted else []) if job['dry']
                         else steps.Sender(credentials_file=job['coder']), Money(), item.get('first'))
    emit('about', **agents.about())
    try:
        text = item['dictation']
        if spoken:
            engine = fake.FakeTransport(script=fake.script_from_text(text)) if job['dry'] \
                else transport.LiveTransport(credentials_file=job['speech'])
            text = asker.transcript(engine, audio.wav_of_pcm(base64.b64decode(spoken)))
            emit('transcript', text=text)
        if planted:
            made = {'kind': agents.kind_of(planted['type']), 'note': planted['document'], 'found': [], 'heard': {},
                    'not_said': planted['not_said'], 'corrected': False}
            for number, act in enumerate((act for one in planted['mistakes'] for act in one['edits']), 1):
                made['note'] = note.edited(made['note'], act, number)
        else:
            made = agents.write(asker, item['own'], agents.sentences(text), item['type'] if job['chosen'] else '')
        emit('document', kind=made['kind'].id, name=made['kind'].name, corrected=made['corrected'],
             lines=agents.printed(made['note']),
             beside=agents.beside(made['not_said'], made['found'], made['heard']), waiting=len(made['found']))
        asked = {agents.JUDGE: (agents.judge_text(item, made), lambda answer: judge.read(answer, item))}
        if spoken:
            asked[agents.EAR] = judge.ear_text(item['dictation'], text), judge.read_ear
        for who, (content, read) in asked.items():
            emit('request', who=who, text=f'{asker.told(who)}\n\n{content}\n')
            if not job['by_hand']:
                emit('answer', who=who, answer=asker.ask(who, content, read))
        emit('end')
    except agents.Stopped as stopped:
        emit('stopped', step=stopped.step, kind=stopped.kind, said=stopped.said)


if __name__ == '__main__':
    main()
