"""One made-up dictation through the app's own agents (dictation.agents.steps), one after the other, without a database.

There are no jobs here and no doctor between the steps, so this module walks the steps itself, and takes everything a
request is made of from the app: the agents, their instructions and rooms, how an answer is read, what a send costs and
counts. tests/test_dictation_eval.py holds that each request is the app's own to the byte.

Nothing is sent before ``money`` has it reserved (inside.py). An answer that cannot be read and a busy vendor are asked
once more, as the app does; every other end stops the dictation here."""
from __future__ import annotations

import hashlib
import time
from dataclasses import replace
from types import SimpleNamespace

from dictation import compose, library, views
from dictation import jobs as dictation_jobs
from dictation.agents import instructions, note, steps
from dictation.models import DictationJob as Job
from dictation.render import note_document, note_text
from dictation.speech import audio, contract, elevenlabs
from dictation.speech import pricing as speech_pricing
from django.conf import settings
from studio.fable import BUSY, CEILING, UNAVAILABLE, UNKNOWN, UNREADABLE, pricing
from studio.fable import client as fable_client
from studio.fable import result as fable_result
from studio.fable.document import canonical_text

from . import judge

SPEECH, JUDGE, EAR = 'speech', 'judge', 'ear'  # beside the app's steps (DictationJob's kinds)
OWN = {JUDGE: steps.Agent(judge.JUDGE, 'high', 24_000, addendum=judge.ADDENDUM),
       EAR: steps.Agent(judge.EAR, 'high', 12_000)}
CAP = 'cap'  # the run's money does not hold the send's worst case
NOT_COUNTED = 'the free token count brought no answer: a key that cannot be read, or no network'


class Stopped(Exception):
    """``step`` ended without an answer: ``kind`` says why (steps.ERRORS, or CAP), and ``said`` in the words the app
    keeps for its operator, the vendor's own among them."""

    def __init__(self, step, kind, said=''):
        self.step, self.kind, self.said = step, kind, said
        super().__init__(f'{step}: {kind}')


def about() -> dict:
    """What a run's figures hold for: each agent's model, effort, room and instruction, and the engine that listens."""
    return {'agents': {step: {'model': one.model, 'effort': one.effort, 'max_tokens': one.max_tokens,
                              'instruction': hashlib.sha256((one.system + one.addendum).encode()).hexdigest()[:16]}
                       for step, one in {**steps.AGENTS, **OWN}.items()},
            'versions': [steps.VERSION, judge.VERSION, f'{library.SCHEMA} release {library.RELEASE}'],
            'speech': [elevenlabs.MODEL, elevenlabs.ADAPTER_VERSION]}


def sentences(text) -> list:
    """``text`` cut into the numbered lines the agents read, as the app cuts the words a doctor confirms."""
    return [one['text'] for one in views.doctor_transcript(canonical_text(text), SimpleNamespace(words=[]))['segments']]


def signed_text(first) -> str:
    """The signed document ``first`` (items.py) as the agents of an addendum to it are given it: as it prints, without
    its header (note_text.without_header)."""
    return '\n'.join(printed(note.read_note(first, ())['note']))


class Asker:
    """Asks the agents and the speech engine for one dictation; ``first`` is the signed document it adds to, where it is
    an addendum. ``units`` is what it has cost as the app counts it, for the app's own limit
    (settings.DICTATION_CEILING_USD): the judge and the ear are the test's and count to the run's money alone."""

    def __init__(self, sender, money, first=None):
        self.sender, self.money, self.units, self.refusal = sender, money, 0, ''
        self.signed = [signed_text(first)] if first else []  # what an addendum is read beside (steps._signed)

    def told(self, step) -> str:
        """What ``step``'s agent is told: of an addendum one paragraph more (steps._ask)."""
        agent = OWN.get(step) or steps.AGENTS[step]
        return agent.system + agent.addendum if self.signed else agent.system

    def _paid(self, step, model, worst, send):
        """What ``send`` brings back - (its raw answer, a dictation.jobs.Outcome) - once its worst case is reserved."""
        if step not in OWN and self.units + worst > dictation_jobs.ceiling_units():
            raise Stopped(step, CEILING)
        if not self.money.reserve(step, model, worst):
            raise Stopped(step, CAP)
        started = time.monotonic()
        raw, outcome = send()
        self.refusal = outcome.error
        known = dictation_jobs.known_units(outcome)
        cost = worst if known is None else known
        self.units += 0 if step in OWN else cost
        self.money.settle(step, outcome, cost, round(time.monotonic() - started, 1))
        return raw, outcome

    def ask(self, step, content, read, room=None):
        """``read`` of what ``step``'s agent answers to ``content`` (steps.run: what is asked once more, and how)."""
        again = ''
        while True:
            try:
                return read(self._answer(
                    step, content if again in ('', BUSY) else instructions.once_more(content, again), room))
            except (note.Unreadable, judge.Unreadable) as unreadable:
                kind, why = UNREADABLE, str(unreadable)
                self.refusal = why
            except steps.Stopped as stopped:
                kind = why = stopped.kind
            if again or kind not in steps.ASKED_AGAIN:
                raise Stopped(step, kind, self.refusal)
            if kind == BUSY:
                time.sleep(steps.BUSY_SECONDS)
            again = why

    def _answer(self, step, content, room) -> dict:
        """The JSON object that ends the answer of ``step``'s agent (steps._ask)."""
        agent = OWN.get(step) or steps.AGENTS[step]
        request = steps.request_of(replace(agent, max_tokens=min(agent.max_tokens, room or agent.max_tokens),
                                           system=self.told(step)), content)
        counted = self.sender.count_input_tokens(request)
        if counted is None:
            self.refusal = getattr(getattr(self.sender, 'refused_count', None), 'detail', '') or NOT_COUNTED
            raise steps.Stopped(BUSY)

        def send():
            try:
                outcome = self.sender.send(request)
            except Exception as exc:  # noqa: BLE001 - a sender that raised may have sent: its outcome is unknown
                outcome = fable_client.unknown_outcome(exc)
            return outcome, steps._settled_as(outcome, agent.model)
        worst = steps._units(pricing.send_worst_case_usd(counted, request))
        outcome, _settled = self._paid(step, agent.model, worst, send)
        if outcome.state != 'succeeded':
            raise steps.Stopped({'unknown': UNKNOWN, 'not_sent': UNAVAILABLE}.get(outcome.state, outcome.failure_kind))
        found = fable_result.final_answer(''.join(
            block['text'] for block in outcome.message.get('content') or [] if isinstance(block, dict)
            and block.get('type') == 'text' and isinstance(block.get('text'), str)))
        if found is None or not isinstance(found[0], dict):
            raise note.Unreadable('no JSON object ends the answer')
        return found[0]

    def transcript(self, transport, wav) -> str:
        """What the app's speech engine writes for the recording ``wav`` (dictation.worker.stage_transcribe)."""
        recording = elevenlabs.audio_of(wav)
        if recording.frames < audio.MIN_FRAMES:
            raise Stopped(SPEECH, dictation_jobs.DOCUMENT)
        if recording.frames > int(settings.DICTATION_MAX_SECONDS) * audio.RATE:
            raise Stopped(SPEECH, dictation_jobs.TOO_LONG)
        request, rate = elevenlabs.build(recording), speech_pricing.rate_for(elevenlabs.MODEL)

        def send():
            try:
                answer = transport.send(request)
            except Exception:  # noqa: BLE001 - an engine that raised may have sent: its outcome is unknown
                answer = contract.Answer(sent=True, failure=contract.RAISED)
            outcome = elevenlabs.read(answer)
            seconds = outcome.usage.get('audio_duration_secs') if outcome.usage else None
            return None, outcome if seconds is None else replace(
                outcome, cost_units=speech_pricing.cost_units(seconds, rate))
        _raw, outcome = self._paid(SPEECH, elevenlabs.MODEL,
                                   speech_pricing.worst_case_units(recording.whole_seconds, rate), send)
        if outcome.state != 'succeeded':
            raise Stopped(SPEECH, outcome.failure_kind, outcome.error)
        try:
            return elevenlabs.transcript(outcome.response_bytes, duration_ms=recording.duration_ms).text
        except elevenlabs.Unreadable:
            raise Stopped(SPEECH, UNREADABLE) from None


# --- the steps --------------------------------------------------------------------------------------------------------

def _heard(answer):
    """The kind of document HEAR named (steps._hear)."""
    kind = library.find(answer.get('type'))
    if kind is None:
        name = note.words(answer.get('name', ''), note.TITLE_CHARS, "the document's name")
        if answer.get('type') != library.OTHER or not name or answer.get('kind') not in library.KINDS:
            raise note.Unreadable('the kind of document is not one of the list')
        kind = library.other(name, answer['kind'])
    return kind


def write(asker, own, texts, chosen='') -> dict:
    """The finished document of the dictation ``texts`` in a practice of the specialties ``own``, written as the type
    ``chosen`` where the doctor chose one: {'kind', 'picked', 'note', 'not_said', 'heard', 'found', 'corrected'},
    ``picked`` where an agent heard the kind, ``found`` what the doctor is asked and told beside it. An addendum's kind is
    not heard and its title is the page's."""
    labels, room, signed = steps._labels(texts), steps._room(*texts), asker.signed
    own_title = f"{library.ADDENDUM.name}: {signed[0].splitlines()[0]}" if signed else ''  # compose.own_title
    kind = library.ADDENDUM if signed else library.find(chosen)
    picked = kind is None  # compose.was_heard
    if picked:
        kind = asker.ask(Job.PICK_TYPE, instructions.hear_text(own, texts), _heard)

    def as_note(answer, before):  # steps._note_of
        return note.read_note({**answer, 'title': ''} if signed else answer, labels, *before)

    def noted(step, content, title, before=(), room=room):
        made = asker.ask(step, content, lambda answer: as_note(answer, before), room)
        made['note']['title'] = own_title or made['note']['title'] or title
        return made

    def checked(made, doubts=(), last=0):
        return note.with_doubts(asker.ask(Job.CHECK_NOTE, instructions.check_text(
            kind, texts, made['note'], made['not_said'], [], [one['note'] for one in doubts], signed, picked),
            lambda answer: note.read_findings(answer, made['note'], labels)), doubts, last + 1)

    made = noted(Job.WRITE_NOTE, instructions.write_text(kind, texts, signed, picked), library.title_of(kind, picked))
    found = checked(made)
    wrong = [one for one in found if one['kind'] != note.UNCLEAR]
    corrected = bool(wrong or compose.problems(made['note']))
    if corrected:
        before = made['note']
        written = [note.said(section, item) for section, item in note.lines(before)]
        made = noted(Job.FIX_NOTE, instructions.fix_text(
            kind, texts, before, made['not_said'], wrong + compose.print_findings(before), '', [], signed, picked),
            before['title'], (before, made['heard']), max(room, steps._room(*written, '')))
        doubts = note.carried([one for one in found if one['kind'] == note.UNCLEAR], before, made['note'])
        found = checked(made, doubts, max((int(one['id'][1:]) for one in found), default=0))
    return {'kind': kind, 'picked': picked, 'found': found, 'corrected': corrected, **made}


# --- what the judge is given of a document ----------------------------------------------------------------------------

def printed(made) -> list:
    """The lines of the note ``made`` as the review page and the files print them, without the typed header."""
    return note_text._body(made['title'], (), [
        SimpleNamespace(heading=note_document.capitals(section['title']), **compose._printed(section))
        for section in made['sections']])[:-1]


def beside(not_said, found=(), heard=None) -> list:
    """What the doctor is shown beside the document, in lines."""
    header = '; '.join(f'{name.replace("_", " ")} {value}' for name, value in (heard or {}).items() if value)
    return [*(f'Named as not said: {one}' for one in not_said),
            *(f"Waits for the doctor's answer: {one['note']}" for one in found),
            *([f"Heard for the page's header: {header}"] if header else [])]


def kind_of(type_id):
    """The library's kind of document ``type_id``, or the addendum, which is in no list of it; None for any other."""
    return library.ADDENDUM if type_id == library.ADDENDUM.id else library.find(type_id)


def in_words(type_id, kind=None) -> str:
    """The kind of document ``type_id`` for the judge: its name and when it is used; ``kind`` where it is at hand."""
    kind = kind or kind_of(type_id)
    if kind is None or kind.id == library.OTHER:
        return 'a document the library has no kind for' + (f', called: {kind.name}' if kind else '')
    when = 'what a doctor corrects in a signed document or adds to it' if kind.id == library.ADDENDUM.id else kind.when
    return f'{kind.name}: {when}'


def judge_text(item, made) -> str:
    """What the judge reads of the document ``made`` (write's, or a planted one) of ``item``."""
    return judge.judge_text(item, sentences(item['dictation']), in_words(made['kind'].id, made['kind']),
                            [in_words(one) for one in (item['type'], *item['also'])], printed(made['note']),
                            beside(made['not_said'], made['found'], made['heard']),
                            signed_text(item['first']) if 'first' in item else '', made.get('picked', False))
