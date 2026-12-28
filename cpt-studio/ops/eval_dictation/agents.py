"""One made-up dictation, or one visit recorded whole, through the app's own agents (dictation.agents.steps), one after
the other, without a database.

There are no jobs here and no doctor between the steps, so this module walks the steps itself, and takes everything a
request is made of from the app: the agents, their instructions and rooms, how an answer is read, what a send costs and
counts. tests/test_dictation_eval.py holds that each request is the app's own to the byte.

Nothing is sent before ``money`` has it reserved (inside.py). An answer that cannot be read and a busy vendor are asked
once more, as the app does; every other end stops the dictation here."""
from __future__ import annotations

import hashlib
import json
import time
from dataclasses import replace
from itertools import pairwise
from types import SimpleNamespace

from dictation import compose, library, views, visit
from dictation import jobs as dictation_jobs
from dictation.agents import instructions, note, steps, visit_words
from dictation.models import Dictation
from dictation.models import DictationJob as Job
from dictation.render import note_document, note_text
from dictation.speech import audio, contract, elevenlabs
from dictation.speech import pricing as speech_pricing
from studio.fable import BUSY, CEILING, UNAVAILABLE, UNKNOWN, UNREADABLE, pricing
from studio.fable import client as fable_client
from studio.fable import result as fable_result
from studio.fable.document import canonical_text

from . import judge

SPEECH, JUDGE, EAR = 'speech', 'judge', 'ear'  # beside the app's steps (DictationJob's kinds)
OWN = {JUDGE: steps.Agent(judge.JUDGE, 'high', 24_000, addendum=judge.ADDENDUM, visit=judge.JUDGE + judge.VISIT,
                          visit_tokens=64_000),
       EAR: steps.Agent(judge.EAR, 'high', 12_000, visit=judge.EAR + judge.EAR_VISIT, visit_tokens=40_000)}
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
                              'of a visit': one.visit_tokens or one.max_tokens, 'instruction': hashlib.sha256(
                                  (one.system + one.addendum + one.visit).encode()).hexdigest()[:16]}
                       for step, one in {**steps.AGENTS, **OWN}.items()},
            'versions': [steps.VERSION, judge.VERSION, f'{library.SCHEMA} release {library.RELEASE}'],
            'speech': [elevenlabs.MODEL, elevenlabs.ADAPTER_VERSION]}


def sentences(text) -> list:
    """``text`` cut into the numbered lines the agents read, as the app cuts the words a doctor confirms."""
    return [one['text'] for one in views.doctor_transcript(canonical_text(text), SimpleNamespace(words=[]))['segments']]


def takes(item, truly=False) -> list:
    """What was said in each take of the visit ``item``, [(voice, words), ...]; ``truly``: by who spoke it, also where
    the item has a line under another's number on purpose."""
    at = [0, *(one['after'] for one in item['breaks']), len(item['lines'])]
    return [[(one[-1] if truly and len(one) > 2 else one[0], one[1]) for one in item['lines'][first:last]]
            for first, last in pairwise(at)]


def numbered(parts) -> list:
    """The lines of a visit heard in ``parts``, [(voice, words), ...] each, as the app keeps them: one row of labels,
    and in each part new numbers for its voices, in the order they are heard (dictation.worker._transcribe_visit)."""
    lines, voices = [], 0
    for said in parts:
        numbers = {}
        for voice, words in said:
            if voice is not None:
                numbers.setdefault(voice, voices + len(numbers) + 1)
            lines.append({'label': f'S{len(lines) + 1}', 'text': words, 'voice': numbers.get(voice)})
        voices += len(numbers)
    return lines


def talk(item, truly=False) -> list:
    """The visit ``item`` as its agents are given it: its lines with the breaks between them (steps._words)."""
    return visit_words.with_breaks(numbered(takes(item, truly)), item['breaks'])


def signed_text(first) -> str:
    """The signed document ``first`` (items.py) as the agents of an addendum to it are given it: as it prints, without
    its header (note_text.without_header)."""
    return '\n'.join(printed(note.read_note(first, ())['note']))


class Asker:
    """Asks the agents and the speech engine for one dictation; ``first`` is the signed document it adds to, where it is
    an addendum, ``whole`` says that it is a visit, and ``day`` is the one it was recorded on (steps._day). ``units`` is
    what it has cost as the app counts it, for the app's own limit (jobs.ceiling_units): the judge and the ear are the
    test's and count to the run's money alone."""

    def __init__(self, sender, money, first=None, whole=False, day=None):
        self.sender, self.money, self.units, self.refusal = sender, money, 0, ''
        self.signed = [signed_text(first)] if first else []  # what an addendum is read beside (steps._signed)
        self.whole, self.day = whole, day
        # what the app's functions called here ask of a dictation's row, of which there is none
        self.row = SimpleNamespace(adds_to_id=bool(first),
                                   recorded_as=Dictation.VISIT if whole else Dictation.DICTATED)

    def told(self, step) -> str:
        """What ``step``'s agent is told: of an addendum one paragraph more, of a visit words of its own (steps._ask).
        """
        agent = OWN.get(step) or steps.AGENTS[step]
        return agent.visit if self.whole else agent.system + agent.addendum if self.signed else agent.system

    def _paid(self, step, model, worst, send):
        """What ``send`` brings back - (its raw answer, a dictation.jobs.Outcome) - once its worst case is reserved."""
        if step not in OWN and self.units + worst > dictation_jobs.ceiling_units(self.row):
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
        most = agent.max_tokens
        if self.whole:
            most, room = agent.visit_tokens or most, room and max(room, steps.VISIT_ROOM)
        request = steps.request_of(replace(agent, max_tokens=min(most, room or most), system=self.told(step)), content)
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

    def sent(self, transport, recording) -> bytes:
        """The speech engine's answer to ``recording`` (elevenlabs.audio_of), a dictation's or a part of a visit's."""
        request = elevenlabs.build(recording, contract.Options(voices=self.whole))
        rate = speech_pricing.rate_for(elevenlabs.MODEL)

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
        return outcome.response_bytes

    def _heard(self, transport, recording):
        try:
            return elevenlabs.transcript(self.sent(transport, recording), duration_ms=recording.duration_ms,
                                         visit=self.whole)
        except elevenlabs.Unreadable:
            raise Stopped(SPEECH, UNREADABLE) from None

    def _fits(self, frames):
        """Stopped at a recording longer than the app makes one (views, dictation.visit.max_seconds)."""
        if frames > visit.max_seconds(self.row) * audio.RATE:
            raise Stopped(SPEECH, dictation_jobs.TOO_LONG)

    def transcript(self, transport, wav) -> str:
        """What the app's speech engine writes for the recording ``wav`` (dictation.worker.stage_transcribe)."""
        recording = elevenlabs.audio_of(wav)
        if recording.frames < audio.MIN_FRAMES:
            raise Stopped(SPEECH, dictation_jobs.DOCUMENT)
        self._fits(recording.frames)
        return self._heard(transport, recording).text

    def talk_heard(self, sounds, breaks) -> list:
        """What the agents are given of a visit whose takes are ``sounds``, [(its engine, its samples), ...], with
        ``breaks`` between them, written down part after part as the app does (dictation.worker._transcribe_visit). A
        part that brings no answer stops it here; the app asks for it again and in the end goes on without it."""
        self._fits(sum(len(samples) for _engine, samples in sounds) // audio.BLOCK)
        parts, gaps, count = [], [], 0
        for gap, (engine, samples) in zip((None, *breaks), sounds, strict=True):
            def read(first, last, samples=samples):
                return [samples[first * audio.BLOCK:last * audio.BLOCK]]
            gaps += [{**gap, 'after': count}] if gap else []
            for first, last in audio.parts_of(0, len(samples) // audio.BLOCK, read):
                if last - first < audio.MIN_FRAMES:
                    continue
                recording = elevenlabs.audio_of(audio.wav_of(read(first, last)))
                heard = self._heard(engine, recording)
                parts.append([(voice, heard.text[line.char_start:line.char_end])
                              for line, voice in contract.lines_of(heard.text, heard.words)])
                count += len(parts[-1])
                if heard.vendor_duration_ms is not None:  # where the answer ends, or its last word if that is later
                    ends = max(heard.vendor_duration_ms, 0, *(word.end_ms or 0 for word in heard.words))
                    if ends < recording.duration_ms - 1000:
                        gaps.append({'after': count, 'why': visit.UNREAD, 'seconds': audio.whole_seconds(
                            last - first - ends * audio.RATE // 1000)})
        if not count:
            raise Stopped(SPEECH, dictation_jobs.DOCUMENT if any(one['why'] == visit.UNREAD for one in gaps)
                          else dictation_jobs.NOTHING)
        return visit_words.with_breaks(numbered(parts), gaps)


def listened(body, recording) -> dict:
    """What the speech service's answer ``body`` to ``recording``, sent as a part of a visit, is like, in numbers alone:
    what nobody has seen of an answer with voices, and what the app makes of it (elevenlabs.transcript)."""
    ours = {'seconds of the recording': recording.duration_ms / 1000}
    try:
        heard = elevenlabs.transcript(body, duration_ms=recording.duration_ms, visit=True)
    except elevenlabs.Unreadable as why:
        return {**ours, 'the app can read it': f'no: {why}'}
    told, lines = json.loads(body), contract.lines_of(heard.text, heard.words)
    texts = [one['text'] for one in told['words'] if one['type'] != elevenlabs.ITEM_SPACING]
    return {**ours, 'seconds it names': heard.vendor_duration_ms and heard.vendor_duration_ms / 1000,
            'the app can read it': 'yes', 'its items': len(told['words']), 'spaces among them': len(
                told['words']) - len(texts), 'its items rebuild its text': 'yes' if ''.join(
                one['text'] for one in told['words']) == told['text'] else 'no',
            'items without a text': sum(not one['text'] for one in told['words']),
            'words with a space inside': sum(len(one.split()) > 1 for one in texts),
            'words that stand only in its text or only in its items': heard.unplaced,
            'words without a voice': sum(one.voice is None for one in heard.words),
            'voices': len({one.voice for one in heard.words} - {None}), 'lines the app makes of it': len(lines),
            'lines without a voice': sum(voice is None for _line, voice in lines)}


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


def write(asker, own, given, chosen='') -> dict:
    """The finished document of what was said, ``given`` as the agents get it (a dictation's sentences, a visit's talk),
    in a practice of the specialties ``own``, written as the type ``chosen`` where the doctor chose one: {'kind',
    'picked', 'note', 'not_said', 'heard', 'found', 'corrected'}, ``picked`` where an agent heard the kind, ``found``
    what the doctor is asked and told beside it, and of a visit 'voices', who each was taken for. An addendum's kind is
    not heard and its title is the page's. 'note' is None where the writer of a visit found nothing in it for one
    (steps._write)."""
    whole, signed = asker.whole, asker.signed
    words = visit_words if whole else instructions
    lines = [one for one in given if 'text' in one] if whole else given
    texts = steps._texts(lines) if whole else given
    labels, room = steps._labels(texts), steps._room(*texts)
    own_title = f"{library.ADDENDUM.name}: {signed[0].splitlines()[0]}" if signed else ''  # compose.own_title
    kind = library.ADDENDUM if signed else library.find(chosen)
    picked = kind is None  # compose.was_heard
    if picked:
        kind = asker.ask(Job.PICK_TYPE, words.hear_text(own, given), _heard)
    last = (*(() if whole else (signed,)), picked, asker.day)  # with which each text ends

    def as_note(answer, before):
        if whole and before is None and answer.get('sections') == []:
            return None
        return steps._note_of(asker.row, answer, lines, before)

    def noted(step, content, title, before=None, room=room):
        made = asker.ask(step, content, lambda answer: as_note(answer, before), room)
        if made:
            made['note']['title'] = own_title or made['note']['title'] or title
        return made

    def as_it_stands(made):  # and with which CHECK's and FIX's begin, after what was said
        return (*([made['voices']] if whole else []), made['note'], made['not_said'])

    def checked(made, doubts=(), highest=0):
        return note.with_doubts(asker.ask(Job.CHECK_NOTE, words.check_text(
            kind, given, *as_it_stands(made), [], [one['note'] for one in doubts], *last),
            lambda answer: note.read_findings(answer, made['note'], labels)), doubts, highest + 1)

    made = noted(Job.WRITE_NOTE, words.write_text(kind, given, *last), library.title_of(kind, picked))
    if made is None:
        return {'kind': kind, 'picked': picked, 'note': None}
    found = checked(made)
    wrong = [one for one in found if one['kind'] != note.UNCLEAR]
    corrected = bool(wrong or compose.problems(made['note']))
    if corrected:
        before = made['note']
        written = [note.said(section, item) for section, item in note.lines(before)]
        made = noted(Job.FIX_NOTE, words.fix_text(
            kind, given, *as_it_stands(made), wrong + compose.print_findings(before), '', [], *last), before['title'],
            SimpleNamespace(asked='', **made), max(room, steps._room(*written, '')))
        doubts = note.carried([one for one in found if one['kind'] == note.UNCLEAR], before, made['note'])
        found = checked(made, doubts, max((int(one['id'][1:]) for one in found), default=0))
    return {'kind': kind, 'picked': picked, 'found': found, 'corrected': corrected, **made}


def changed(asker, item, acts) -> tuple:
    """(the document ``item`` (changed/) once its doctor has made ``acts`` on the page after a check that found nothing,
    what the second reader is asked of it when they press "Check again", how its answer is read): compose.read and
    steps._check, of a document whose kind the doctor chose."""
    whole = asker.whole
    given = talk(item) if whole else item['said']
    made = steps._note_of(asker.row, {**item, 'not_said': [], 'heard': {}}, given, None)
    current = compose.Current(draft=SimpleNamespace(answer=made), kind=library.find(item['type']), note=made['note'],
                              not_said=made['not_said'], heard=made['heard'], fields={})

    def read(answer):
        return note.with_doubts(note.read_findings(answer, current.note, steps._labels(given)), current.doubts(),
                                current.last + 1)

    for act in ({'op': 'check', 'findings': []}, *acts):
        if act['op'] == 'check':
            act = {'op': 'check', 'state': 'done', 'findings': read(act), 'decided': current.decided}
        compose.apply(current, act)
    stands = (current.note, current.not_said, current.decided, [one['note'] for one in current.doubts()])
    return current, (visit_words.check_text(current.kind, given, current.voices, *stands, False, asker.day) if whole
                     else instructions.check_text(current.kind, given, *stands, asker.signed, False, asker.day)), read


# --- what the judge is given of a document ----------------------------------------------------------------------------

def printed(made) -> list:
    """The lines of the note ``made`` as the review page and the files print them, without the typed header."""
    return note_text._body(made['title'], (), [
        SimpleNamespace(heading=note_document.capitals(section['title']), **compose._printed(section))
        for section in made['sections']])[:-1]


def beside(not_said, found=(), heard=None, voices=None) -> list:
    """What the doctor is shown beside the document, in lines."""
    header = '; '.join(f'{name.replace("_", " ")} {value}' for name, value in (heard or {}).items() if value)
    return [*(f'Named as not said: {one}' for one in not_said),
            *(f"Waits for the doctor's answer: {one['note']}" for one in found),
            *([f"Heard for the page's header: {header}"] if header else []),
            *([visit_words.who(voices)] if voices else [])]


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


def judge_text(item, made, day, truly=False) -> str:
    """What the judge reads of the document ``made`` (write's, or a planted one) of ``item``, recorded on ``day``. A
    visit's talk stands there as its agents were given it, or ``truly`` by who spoke, where they were given what an
    engine heard: the numbers of that one's voices would name others there."""
    said = visit_words.talk(talk(item, truly)) if 'lines' in item else sentences(item['dictation'])
    return judge.judge_text(item, instructions.recorded_on(day), said, in_words(made['kind'].id, made['kind']),
                            [in_words(one) for one in (item['type'], *item['also'])], printed(made['note']),
                            beside(made['not_said'], made['found'], made['heard'],
                                   None if truly else made.get('voices')),
                            signed_text(item['first']) if 'first' in item else '', made.get('picked', False))
