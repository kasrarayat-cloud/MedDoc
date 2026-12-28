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
from datetime import date
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
os.environ['DJANGO_SETTINGS_MODULE'] = 'cptstudio.settings'

import django  # noqa: E402

django.setup()

from dictation.agents import note, steps, visit_words  # noqa: E402
from dictation.jobs import UNITS_PER_USD  # noqa: E402
from dictation.models import DictationJob as Job  # noqa: E402
from dictation.speech import audio, elevenlabs, fake, transport  # noqa: E402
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
    nothing else. Of a document changed by hand the check asks at the first of the lines ``asks``, if there is one. The
    counts are made up from the characters."""

    def __init__(self, item, mistakes, asks=None):
        self.item, self.planted, self.checks, self.asks = item, {one['caught_by'][0] for one in mistakes}, 0, asks
        self.step_of = {told: step for step, agent in {**steps.AGENTS, **agents.OWN}.items()
                        for told in (agent.system, agent.system + agent.addendum, agent.visit)}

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
        said = [{'text': one['fact']} for one in self.item['facts']]
        return {'title': '', 'not_said': self.item['left_out'], 'sections': [
            {'title': 'What was said', 'as': 'list', 'lines': said}] if said else []}

    fix_note = write_note

    def check_note(self) -> dict:
        if self.asks is not None:
            return {'findings': [{'kind': note.UNCLEAR, 'line': one, 'note': 'A question of the script.'}
                                 for one in self.asks[:1]]}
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
                'unsupported': [{'words': words, 'why': 'planted'}] if judge.UNSUPPORTED in wrong else [],
                **({'doubts': [{'id': one['id'], 'answer': 'wrong' if one['id'] in wrong else 'right', 'words': words}
                               for one in self.item['doubts']]} if 'doubts' in self.item else {})}

    def ear(self) -> dict:
        return {'differences': []}


class Take(fake.FakeTransport):
    """The engine of a dry run for one take of a visit: it hears all its words, ``said``, in the first part sent."""

    def __init__(self, said):
        super().__init__(script=fake.script_of_lines([(voice and voice - 1, words) for voice, words in said]))

    def answer(self, request):
        answer, self.behaviour = super().answer(request), 'empty'
        return answer


def engine(job, scripted):
    """The app's own speech engine, or in a dry run the one that ``scripted`` makes."""
    return scripted() if job['dry'] else transport.LiveTransport(credentials_file=job['speech'])


def document(job) -> None:
    item, planted, spoken = job['item'], job['planted'], job['recording']
    whole, day = 'lines' in item, date.fromisoformat(job['recorded'])
    asker = agents.Asker(Scripted(item, planted['mistakes'] if planted else []) if job['dry']
                         else steps.Sender(credentials_file=job['coder']), Money(), item.get('first'), whole, day)
    said = given = agents.talk(item, bool(spoken)) if whole else item['dictation']
    if spoken and whole:
        given = asker.talk_heard([(engine(job, lambda: Take(take)), base64.b64decode(one)) for take, one in zip(
            agents.takes(item, True), spoken, strict=True)], item['breaks'])
        emit('transcript', text=[[one['voice'], one['text']] for one in given if 'text' in one])
    elif spoken:
        given = asker.transcript(engine(job, lambda: fake.FakeTransport(script=fake.script_from_text(said))),
                                 audio.wav_of_pcm(base64.b64decode(spoken)))
        emit('transcript', text=given)
    if planted:
        made = {'kind': agents.kind_of(planted['type']), 'note': planted['document'], 'heard': {},
                'found': [{'note': one} for one in planted.get('asked', ())], 'voices': planted.get('voices'),
                'not_said': planted['not_said'], 'corrected': False}
        for number, act in enumerate((act for one in planted['mistakes'] for act in one['edits']), 1):
            made['note'] = note.edited(made['note'], act, number)
    else:
        made = agents.write(asker, item['own'], given if whole else agents.sentences(given),
                            item['type'] if job['chosen'] else '')
    asked = {}
    if made['note'] is None:
        emit('document', kind=made['kind'].id, name=made['kind'].name, nothing=True)
    else:
        emit('document', kind=made['kind'].id, name=made['kind'].name, corrected=made['corrected'],
             lines=agents.printed(made['note']), beside=agents.beside(
                 made['not_said'], made['found'], made['heard'], made.get('voices')), waiting=len(made['found']))
        asked[agents.JUDGE] = agents.judge_text(item, made, day, bool(spoken)), lambda answer: judge.read(answer, item)
    if spoken:
        both = map(visit_words.talk, (said, given)) if whole else (said, given)
        asked[agents.EAR] = judge.ear_text(*both), judge.read_ear
    for who, (content, read) in asked.items():
        emit('request', who=who, text=f'{asker.told(who)}\n\n{content}\n')
        if not job['by_hand']:
            emit('answer', who=who, answer=asker.ask(who, content, read))


def changed(job) -> None:
    """The second reader alone, on a document that its doctor changed by hand (run.py run --changed)."""
    item, case = job['item'], job['changed']
    asker = agents.Asker(Scripted(item, [], case['asks']) if job['dry'] else steps.Sender(credentials_file=job['coder']),
                         Money(), whole='lines' in item, day=date.fromisoformat(job['recorded']))
    current, content, read = agents.changed(asker, item, case['acts'])
    emit('document', kind=current.kind.id, name=current.kind.name)
    emit('request', who='check', text=f'{asker.told(Job.CHECK_NOTE)}\n\n{content}\n')
    if not job['by_hand']:
        emit('answer', who='check', answer={'findings': asker.ask(Job.CHECK_NOTE, content, read)})


def listen(job) -> None:
    """One recording to the speech service, as a part of a visit, and what its answer is like (run.py listen)."""
    recording = elevenlabs.audio_of(audio.wav_of_pcm(base64.b64decode(job['recording'])))
    body = agents.Asker(None, Money(), whole=True).sent(
        engine(job, lambda: fake.FakeTransport(script=fake.load_script('visit_short'))), recording)
    emit('answer', who=agents.SPEECH, answer=body.decode('utf-8', 'backslashreplace'))  # kept before it is read
    emit('document', **agents.listened(body, recording))


def main() -> None:
    job = json.loads(sys.stdin.readline())
    emit('about', **agents.about())
    try:
        (changed if job.get('changed') else document if job['item'] else listen)(job)
        emit('end')
    except agents.Stopped as stopped:
        emit('stopped', step=stopped.step, kind=stopped.kind, said=stopped.said)


if __name__ == '__main__':
    main()
