"""The agents' sends, one job each (dictation.agents). The worker alone imports this module: it loads the AI library.

    pick_type (HEAR) -> write_note (WRITE) -> check_note (CHECK) -> fix_note (FIX), when CHECK found something to
    correct -> check_note once more -> the doctor's review

A visit recorded whole goes the same way with instructions of its own (visit_words): its agents read what everybody in the
room said, line by line with its voice, and the writer says who it takes each voice for. That claim is kept beside the
note, for the check, the correction and the doctor; no code asks who speaks.

The dictation is `writing` throughout. A step stores what it made, ends its own job and queues the next step in ONE
transaction under the dictation's lock (_ending), so a worker that dies never leaves half a step and nothing is sent
twice: a job sends once.

Each send keeps the house's discipline (dictation.jobs): the doctor's own job with Dictation still on for them, no hold, the
live gate, the free token count, the worst case inside the dictation's ceiling, the run reserved, marked sending with its
audit row, sent once, settled once.

A step that gets no answer never loses what there is: without HEAR's the doctor chooses the kind; without WRITE's the
dictation fails with its reason and can be tried again, or keeps the note it had (so too where the writer of a visit says
that nothing in it belongs in a note); without CHECK's or FIX's the note is shown as it stands with what was found before,
and says that it was not checked or not changed; a check that this very note has had stands, where one more was asked for and
not made. What stopped the step is the dictation's `failure_kind` until the doctor's next act. An answer whose shape cannot be read, and a vendor too busy to answer, are tried once more by a second job (params
`again`: why, which the agent is told); nothing else is ever sent again by itself.

A doubt CHECK raised that only the doctor can settle ("unclear") goes with the note into its next draft until it is
answered, and what the doctor decided is told to every later check and correction.

Logs, audit rows and job records hold ids, counts and fixed words, never the dictation's or the note's; the one
exception is the name HEAR gives a document no type fits, kept on its own job and deleted with the dictation.
"""
from __future__ import annotations

import contextlib
import hashlib
import logging
import time
from dataclasses import dataclass, replace
from decimal import ROUND_CEILING, Decimal

from django.conf import settings
from django.db import connection, transaction
from django.utils import timezone

from studio import audit
from studio import jobs as house_jobs
from studio.fable import (BUSY, CEILING, DECLINED, FAILED, HOLD, TOO_LONG, UNAVAILABLE, UNKNOWN, UNREADABLE, catalog,
                          pricing)
from studio.fable import client as fable_client
from studio.fable import result as fable_result
from studio.models import Membership

from .. import access, compose, library, printzone, visit
from .. import jobs as dictation_jobs
from ..models import Dictation, DictationJob, DictationRun, NoteEdit
from ..render import note_text
from . import instructions, note, visit_words

log = logging.getLogger(__name__)

Job, Run = DictationJob, DictationRun
VERSION = 'dictation-agents@7'  # DictationRun.adapter_version: raised with each change of an instruction or an agent
BUSY_SECONDS = 15  # the wait before a busy vendor is asked once more
VISIT_ROOM = 16_000  # the least a visit's writer and corrector may use: how long they think of one was never measured
OPUS = 'claude-opus-5-6'
HAIKU = 'claude-haiku-5-5'


@dataclass(frozen=True)
class Agent:
    system: str
    effort: str
    max_tokens: int
    model: str = OPUS
    addendum: str = ''  # what its instruction says besides, of an addendum to a signed document alone
    visit: str = ''  # its whole instruction for a visit recorded whole, in the place of `system`
    visit_tokens: int = 0  # the most it may use for one; 0: as many as for a dictation


# HEAR reads the whole library and answers one name: the small model hears it as well at a fortieth of the price (D1305)
AGENTS = {Job.PICK_TYPE: Agent(instructions.HEAR, 'low', 8_000, HAIKU, visit=visit_words.HEAR),
          Job.WRITE_NOTE: Agent(instructions.WRITE, 'high', 24_000, addendum=instructions.WRITE_ADDENDUM,
                                visit=visit_words.WRITE, visit_tokens=64_000),
          Job.CHECK_NOTE: Agent(instructions.CHECK, 'high', 12_000, addendum=instructions.CHECK_ADDENDUM,
                                visit=visit_words.CHECK, visit_tokens=40_000),
          Job.FIX_NOTE: Agent(instructions.FIX, 'medium', 24_000, addendum=instructions.WRITE_ADDENDUM,
                              visit=visit_words.FIX, visit_tokens=64_000)}

# DictationJob.error: fixed words only, one sentence per way a step ends without an answer
ERRORS = {
    UNAVAILABLE: 'Note writing is unavailable for this dictation; nothing was sent.',
    HOLD: 'A hold on note sends stands; nothing was sent.',
    CEILING: 'This dictation has reached its limit; nothing was sent.',
    BUSY: 'The request could not be counted or placed; nothing was sent.',
    UNREADABLE: 'The answer could not be read, twice.',
    DECLINED: 'The model declined to answer.',
    TOO_LONG: 'The answer reached its length limit.',
    UNKNOWN: 'The outcome of a send of this dictation is not known; it waits for an operator.',
    dictation_jobs.RECONCILE: 'An earlier send of this dictation waits for an operator; nothing was sent.',
    FAILED: 'The send failed.',
    dictation_jobs.NOTHING: 'The writer found nothing in the talk that belongs in a note.',
}
ASKED_AGAIN = {UNREADABLE: 'The answer could not be read; it is asked for once more.',
               BUSY: 'The vendor was busy; it is asked once more.'}
NOT_WAITING = 'The dictation is not waiting for this step; nothing was changed.'


class Stopped(Exception):
    """The step ends without an answer: ``kind`` is one of ERRORS."""

    def __init__(self, kind):
        self.kind = kind if kind in ERRORS else FAILED
        super().__init__(self.kind)


class Gone(Exception):
    """The dictation or the job moved on meanwhile: this step changes nothing."""


# --- the step's one closing transaction -----------------------------------------------------------------------------------

@contextlib.contextmanager
def _ending(job, *, state=Job.SUCCEEDED, error='', result=None):
    """The locked dictation, still `writing`, with ``job`` ended here; Gone, nothing written, when either moved on."""
    with transaction.atomic():
        locked = Dictation.objects.select_for_update().select_related('workspace').filter(pk=job.dictation_id).first()
        if locked is None or locked.state != Dictation.WRITING or not Job.objects.filter(
                pk=job.pk, state=Job.RUNNING).update(state=state, error=error, result=result or {},
                                                     finished_at=timezone.now()):
            raise Gone()
        yield locked


def _queue(locked, kind, job, **params):
    return Job.objects.create(dictation=locked, kind=kind, requested_by_id=job.requested_by_id, params=params)


def _move(locked, state, failure_kind=''):
    locked.state, locked.failure_kind, locked.last_change_at = state, failure_kind, timezone.now()
    locked.save(update_fields=['state', 'failure_kind', 'last_change_at'])


def _without_answer(locked, job, kind):
    """Where a dictation goes when ``job`` gave no answer (the module); ``kind`` says why."""
    draft = compose.live_draft(locked)
    if draft is not None and job.kind != Job.PICK_TYPE:
        if job.kind == Job.WRITE_NOTE:  # the note it had stays, as the document it is
            locked.template_id, locked.template_version = draft.template_id, draft.template_version
            locked.template_sha256 = draft.template_sha256
            locked.save(update_fields=['template_id', 'template_version', 'template_sha256'])
        elif job.kind == Job.CHECK_NOTE:
            current = compose.read(locked, draft)
            if current.checked != 'done':  # one more that was asked for takes nothing from the check the note has had
                NoteEdit.objects.create(draft=draft, op={'op': 'check', 'state': 'failed', 'findings': current.waiting(),
                                                         'decided': current.decided})
        return _move(locked, Dictation.REVIEW, kind)
    if job.kind == Job.PICK_TYPE and kind != UNKNOWN:
        return _move(locked, Dictation.CHOOSING)
    return _move(locked, Dictation.FAILED, kind)


def abandon(job, kind):
    """The dictation of a step that died (dictation.worker), still `writing`: as a step that got no answer."""
    with transaction.atomic():
        locked = Dictation.objects.select_for_update().filter(pk=job.dictation_id, state=Dictation.WRITING).first()
        if locked is not None:
            _without_answer(locked, job, kind)


def run(job):
    """Run one step's claimed job. It ends its own job; a job left running met an error the loop records."""
    dictation = Dictation.objects.select_related('workspace').filter(pk=job.dictation_id).first()
    try:
        if dictation is None or dictation.state != Dictation.WRITING:
            raise Gone()
        try:
            return STEPS[job.kind](job, dictation)
        except note.Unreadable as unreadable:
            log.info('dictation %s: the answer of %s job %s could not be read (%s)', dictation.pk, job.kind, job.pk,
                     unreadable)
            kind, why = UNREADABLE, str(unreadable)
        except Stopped as stopped:
            kind = why = stopped.kind
        if kind in ASKED_AGAIN and not job.params.get('again'):
            if kind == BUSY:
                time.sleep(BUSY_SECONDS)
            with _ending(job, state=Job.FAILED, error=ASKED_AGAIN[kind], result={'failure_kind': kind}) as locked:
                _queue(locked, job.kind, job, **{**job.params, 'again': why})
            return
        with _ending(job, state=Job.UNKNOWN if kind == UNKNOWN else Job.FAILED, error=ERRORS[kind],
                     result={'failure_kind': kind}) as locked:
            _without_answer(locked, job, kind)
    except Gone:
        Job.objects.filter(pk=job.pk, state=Job.RUNNING).update(state=Job.CANCELLED, error=NOT_WAITING,
                                                              finished_at=timezone.now())


# --- one send ---------------------------------------------------------------------------------------------------------------

class Sender(fable_client.LiveCoder):
    """The coder's live client; an error event inside a stream keeps the usage the stream reported before it, so an
    overload costs the dictation what it cost, not its whole worst case."""

    def client(self):
        made = super().client()
        opened = made.beta.messages.stream
        self.stream = None

        @contextlib.contextmanager
        def stream(**params):
            with opened(**params) as live:
                self.stream = live
                yield live
        made.beta.messages.stream = stream
        return made

    def send(self, request):
        self.stream = None
        outcome = super().send(request)
        if outcome.state == 'failed' and outcome.message is None and self.stream is not None:
            outcome = replace(outcome, usage=_reported_usage(self.stream))
        return outcome


def _reported_usage(stream) -> dict:
    """The usage ``stream`` reported before its error: none was billed when no message had begun; {} - not known, so the
    run counts at its worst case - once the model had begun to write, which no usage count tells."""
    try:
        snapshot = stream.current_message_snapshot
    except AssertionError:  # the SDK asserts a snapshot: no message had begun
        snapshot = None
    if snapshot is None:
        return {'input_tokens': 0, 'output_tokens': 0}
    if getattr(snapshot, 'content', None):
        return {}
    try:
        return snapshot.usage.model_dump(mode='json', exclude_none=True)
    except Exception:  # noqa: BLE001 - an unreadable usage counts as not known
        return {}


def sender():
    """The configured sender, or None while notes are disabled (settings.NOTE_MODE)."""
    if settings.NOTE_MODE == 'live':
        return Sender()
    return fable_client.ReplayCoder(settings.NOTE_REPLAY_DIR) if settings.NOTE_MODE == 'replay' else None


def request_of(agent, content) -> fable_client.Request:
    if agent.effort not in catalog.current(agent.model).efforts:
        raise ValueError(f'{agent.model} takes no effort {agent.effort!r}')
    fallback = fable_client.fallback_params(agent.model)
    params = {'model': agent.model, 'max_tokens': agent.max_tokens, 'system': agent.system,
              'messages': [{'role': 'user', 'content': [{'type': 'text', 'text': content}]}],
              'output_config': {'effort': agent.effort}, **fallback}
    return fable_client.Request(params=params, stored=params,
                                sha256=hashlib.sha256(fable_client.canonical(params)).hexdigest(),
                                attempts=1 + fable_client.fallback_attempts(fallback.get('fallbacks')))


def _allowed(job, dictation, mode) -> bool:
    """The doctor's own job, Dictation still on for them, of a visit their confirmation that everybody on it had agreed,
    and, live, the live gate: synthetic patients only, attested by the doctor, under the owner's recorded go
    (NOTE_AUTHORIZATION_REF)."""
    author = dictation.author_id
    if author is None or job.requested_by_id != author:
        return False
    membership = (Membership.objects.filter(user_id=author, workspace_id=dictation.workspace_id, active=True)
                  .select_related('user', 'workspace').first())
    if membership is None or not access.on_for(membership) or not visit.agreed(dictation):
        return False
    return mode != 'live' or bool(settings.SYNTHETIC_ONLY and settings.NOTE_AUTHORIZATION_REF
                                  and dictation.attested_at is not None and dictation.attested_by_id == author)


def _units(amount) -> int:
    return int((Decimal(amount) * dictation_jobs.UNITS_PER_USD).to_integral_value(rounding=ROUND_CEILING))


def _settled_as(outcome, model) -> dictation_jobs.Outcome:
    usage = dict(outcome.usage) if isinstance(outcome.usage, dict) else {}
    cost = pricing.cost_usd(usage, model) if outcome.sent and usage else None
    return dictation_jobs.Outcome(
        state=outcome.state, sent=bool(outcome.sent), failure_kind=outcome.failure_kind or '',
        http_status=outcome.http_status, vendor_code=outcome.error_type or '', hold=outcome.hold or '',
        response_bytes=bytes(outcome.response_bytes or b''), request_id=outcome.request_id or '',
        response_id=outcome.response_id or '', returned_model=outcome.returned_model or '', usage=usage,
        usage_basis=pricing.USAGE_BASIS if usage else '', cost_units=None if cost is None else _units(cost),
        latency_ms=outcome.latency_ms, error=outcome.error or '')


def _room(*texts) -> int:
    """The tokens the writer or the corrector may use, thinking among them, for as many words as ``texts`` hold: the notes of
    dictations took 5 to 11 tokens a word and at most 1,900 of thinking (measured 2026-12-24). A room no larger than the
    words need keeps a send whose outcome is never known, which counts at its worst case, from using up the dictation's
    limit. Of a visit it is never under VISIT_ROOM (_ask)."""
    return max(8_000, 5_000 + 12 * sum(len(text.split()) for text in texts))


def _ask(job, dictation, transcript, content, room=None):
    """The answer of ``job``'s agent to ``content``: (its run, the JSON object it ends with). ``room``: the tokens it may
    use where it needs fewer than its most. Stopped, Gone or note.Unreadable otherwise."""
    agent, workspace, using = AGENTS[job.kind], dictation.workspace, sender()
    most, told = agent.max_tokens, agent.system + agent.addendum if dictation.adds_to_id else agent.system
    if visit.is_visit(dictation):
        most, told, room = agent.visit_tokens or most, agent.visit, room and max(room, VISIT_ROOM)
    agent = replace(agent, max_tokens=min(most, room or most), system=told)
    if job.params.get('again') not in (None, BUSY):
        content = instructions.once_more(content, job.params['again'])
    names = {'dictation': str(dictation.pk), 'job': job.pk, 'read': job.kind}
    if using is None or not _allowed(job, dictation, using.mode):
        raise Stopped(UNAVAILABLE)
    if house_jobs.standing_holds().exists():  # the coder's own hold is this account's too
        raise Stopped(HOLD)
    request, worst = request_of(agent, content), Decimal(0)
    if using.endpoint:
        audit.record(workspace, 'dictation.note_counting', request_sha256=request.sha256, **names)
        counted = using.count_input_tokens(request)
        if counted is None:
            audit.record(workspace, 'dictation.note_count_failed', **names)
            raise Stopped(BUSY)
        worst = pricing.send_worst_case_usd(counted, request)
    try:
        run_ = dictation_jobs.reserve_run(
            dictation, job.kind, _units(worst), job=job, requested_by=job.requested_by, request_sha256=request.sha256,
            request_body=request.stored, text_sha256=transcript.sha256, requested_model=agent.model,
            adapter_version=VERSION, authorization_ref=settings.NOTE_AUTHORIZATION_REF if using.endpoint else '',
            worst_case_basis=f'counted input; max_tokens {agent.max_tokens}; {request.attempts} attempts'
            if using.endpoint else 'replay: nothing billed')
        run_ = dictation_jobs.mark_sending(run_, sent=bool(using.endpoint), event='dictation.note_sending',
                                           mode=using.mode, request_sha256=request.sha256, read=job.kind)
    except dictation_jobs.SendRefused as refused:
        raise Stopped(refused.kind) from None
    except (dictation_jobs.DictationGone, dictation_jobs.StageCancelled):
        raise Gone() from None
    started = time.monotonic()
    try:
        outcome = using.send(request)
    except Exception as exc:  # noqa: BLE001 - a sender that raised may have sent: its outcome is unknown
        log.error('the sender raised while sending dictation run %s (%s)', run_.pk, type(exc).__name__)
        outcome = fable_client.unknown_outcome(exc, sent=bool(using.endpoint))
    if not connection.in_atomic_block:
        connection.close_if_unusable_or_obsolete()  # a send takes minutes
    settled = dictation_jobs.settle(run_, _settled_as(outcome, agent.model))
    audit.record(workspace, 'dictation.note_finished', dictation=str(dictation.pk), run=str(run_.pk), read=job.kind,
                 state=outcome.state, http_status=outcome.http_status, failure_kind=outcome.failure_kind,
                 usage=dict(outcome.usage or {}), seconds=round(time.monotonic() - started, 1))
    if settled.dictation_id != dictation.pk:  # discarded while the send was out: its answer was not kept
        raise Gone()
    if outcome.state == 'unknown' or settled.state != outcome.state:
        raise Stopped(UNKNOWN)
    if outcome.state != 'succeeded':
        raise Stopped(UNAVAILABLE if outcome.state == 'not_sent' else outcome.failure_kind)
    texts = [block.get('text') for block in outcome.message.get('content') or [] if isinstance(block, dict)
             and block.get('type') == 'text' and isinstance(block.get('text'), str)]
    found = fable_result.final_answer(''.join(texts))
    if found is None or not isinstance(found[0], dict):
        raise note.Unreadable('no JSON object ends the answer')
    return settled, found[0]


# --- the steps ----------------------------------------------------------------------------------------------------------------

def _words(dictation):
    """(the transcript the note is written from, its lines (visit.words_of), what an agent is given of them: a dictation's
    words, a visit's lines with its breaks between them); Stopped without one."""
    transcript, lines = visit.words_of(dictation)
    if not lines:
        raise Stopped(UNAVAILABLE)
    return transcript, lines, (visit_words.with_breaks(lines, visit.breaks(transcript)) if visit.is_visit(dictation)
                               else _texts(lines))


def _texts(lines) -> list:
    return [one['text'] for one in lines]


def _signed(dictation) -> list:
    """What an addendum is read beside (compose.signed_beside), as it was printed but for the headers."""
    return [note_text.without_header(text) for text in compose.signed_beside(dictation)]


def _day(dictation):
    """The day ``dictation`` was recorded on, in its own zone (printzone); None, and its agents are told no day, where the
    zone's data cannot be loaded: nothing stops for it."""
    try:
        return printzone.local(dictation.created_at, dictation.time_zone).date()
    except printzone.ZoneUnavailable:
        return None


def _note_of(dictation, answer, lines, before=None) -> dict:
    """The note an agent answered (note.read_note), from ``lines`` or as a correction of the one ``before``
    (compose.Current), which may also name the doctor's request as a source; beside a visit's, who it took each voice for
    (visit_words.read_voices). A voice that a correction does not name, and a field of the header it leaves empty, stay as
    ``before`` had them. An addendum's title is not the agent's to give (compose.own_title): one given all the same is not
    read, so no answer is refused for it."""
    known = [*_labels(lines), *([note.BY_REQUEST] if before is not None and before.asked else [])]
    made = note.read_note({**answer, 'title': ''} if dictation.adds_to_id else answer, known,
                          *(() if before is None else (before.note, before.heard)))
    if visit.is_visit(dictation):
        said = answer.get('voices')
        made['voices'] = visit_words.read_voices(
            {**({} if before is None else before.voices), **(said if isinstance(said, dict) else {})},
            sorted({one['voice'] for one in lines} - {None}))
    return made


def _labels(texts) -> list:
    return [f'S{number}' for number in range(1, len(texts) + 1)]


def _hear(job, dictation):
    transcript, _lines, given = _words(dictation)
    words = visit_words if visit.is_visit(dictation) else instructions
    _run, answer = _ask(job, dictation, transcript, words.hear_text(access.specialties(dictation.workspace), given))
    kind = library.find(answer.get('type'))
    if kind is None:
        name = note.words(answer.get('name', ''), note.TITLE_CHARS, "the document's name")
        if answer.get('type') != library.OTHER or not name or answer.get('kind') not in library.KINDS:
            raise note.Unreadable('the kind of document is not one of the list')
        kind = library.other(name, answer['kind'])
    sure = answer.get('sure') is True
    with _ending(job, result={'type': kind.id, 'name': kind.name, 'kind': kind.kind, 'sure': sure}) as locked:
        locked.template_id, locked.template_version, locked.template_sha256 = kind.id, kind.version, kind.sha256
        locked.save(update_fields=['template_id', 'template_version', 'template_sha256'])
        _queue(locked, Job.WRITE_NOTE, job)
        audit.record(locked.workspace, 'dictation.type_heard', dictation=str(locked.pk), job=job.pk, template=kind.id,
                     version=kind.version, sure=sure)


def _store(job, dictation, run_, transcript, kind, made, *, checks, before=None, corrects=False):
    """The note ``made`` (note.read_note) as the dictation's live draft, the older one (``before``) replaced, and its CHECK
    queued (``checks``: how many it may still have). The typed header's edits go with it and the doubts still open; and
    where it ``corrects`` the older one, what the doctor decided of that and, until the CHECK is made, what the corrector
    was told was wrong. A line the doctor had typed and their request in writing changed is the agent's now: that it was theirs
    until then is told among what they decided, or a doubt it settled would be asked once more."""
    title = made['note']['title'] or (before.note['title'] if corrects else compose.first_title(dictation, kind))
    made['note']['title'] = compose.own_title(dictation) or title
    found, decided = before.doubts() if before is not None else [], []
    if corrects:
        found, decided = found + [dict(one, earlier=True) for one in before.wrong()], before.decided
        if before.asked:
            made['changed'] = {'asked': before.asked, **note.difference(before.note, made['note'])}
            was, now = ({(section['title'], note.said(section, item)): (section, item) for section, item in note.lines(each)
                         if item['by'] == note.DOCTOR} for each in (before.note, made['note']))
            decided = [*decided, *(compose.told("Until the request listed next, the doctor's typed line", *was[one])
                                   for one in was if one not in now),
                       f'Asked in writing: {before.asked}']  # also where the note stays: "she is new, leave it"
    with _ending(job) as locked:
        draft = compose.keep(locked, made, kind, run=run_, transcript=transcript, before=before, found=found, decided=decided)
        _queue(locked, Job.CHECK_NOTE, job, draft=draft.pk, checks=checks)
        audit.record(locked.workspace, 'dictation.note_drafted', dictation=str(locked.pk), run=str(run_.pk),
                     draft=draft.pk, read=job.kind)


def _write(job, dictation):
    transcript, lines, given = _words(dictation)
    kind, whole = compose.kind_of(dictation), visit.is_visit(dictation)
    draft = compose.live_draft(dictation)  # one asked for anew: the doctor has not settled what was said by asking for it
    last = compose.was_heard(dictation, kind), _day(dictation)
    content = (visit_words.write_text(kind, given, *last) if whole
               else instructions.write_text(kind, given, _signed(dictation), *last))
    run_, answer = _ask(job, dictation, transcript, content, _room(*_texts(lines)))
    if whole and answer.get('sections') == []:  # an answer it was told to give: asked again, it could give no other
        raise Stopped(dictation_jobs.NOTHING)
    _store(job, dictation, run_, transcript, kind, _note_of(dictation, answer, lines), checks=2,
           before=compose.read(dictation, draft) if draft is not None else None)


def _draft_of(job, dictation):
    draft = compose.live_draft(dictation)
    if draft is None or draft.pk != job.params.get('draft'):
        raise Gone()
    return draft, compose.read(dictation, draft)


def _check(job, dictation):
    """``checks`` counts the checks this note may still have: with one more left, what is found goes to FIX first."""
    transcript, lines, given = _words(dictation)
    draft, current = _draft_of(job, dictation)
    last = compose.was_heard(dictation, current.kind), _day(dictation)
    read = current.note, current.not_said, current.decided, [one['note'] for one in current.doubts()]
    content = (visit_words.check_text(current.kind, given, current.voices, *read, *last) if visit.is_visit(dictation)
               else instructions.check_text(current.kind, given, *read, _signed(dictation), *last))
    _run, answer = _ask(job, dictation, transcript, content)
    found = note.with_doubts(note.read_findings(answer, current.note, _labels(lines)), current.doubts(), current.last + 1)
    wrong = [one for one in found if one['kind'] != note.UNCLEAR]
    correct = job.params.get('checks', 1) > 1 and bool(wrong or compose.problems(current.note))
    with _ending(job) as locked:
        NoteEdit.objects.create(draft=draft, op={'op': 'check', 'state': 'done', 'findings': found,
                                                 'decided': current.decided})
        if correct:
            _queue(locked, Job.FIX_NOTE, job, draft=draft.pk)
        else:
            _move(locked, Dictation.REVIEW)
        audit.record(locked.workspace, 'dictation.note_checked', dictation=str(locked.pk), draft=draft.pk,
                     findings=len(found), correcting=correct)


def _fix(job, dictation):
    transcript, lines, given = _words(dictation)
    _draft, current = _draft_of(job, dictation)
    last = compose.was_heard(dictation, current.kind), _day(dictation)
    read = (current.note, current.not_said, current.wrong() + compose.print_findings(current.note), current.asked,
            current.decided)
    content = (visit_words.fix_text(current.kind, given, current.voices, *read, *last) if visit.is_visit(dictation)
               else instructions.fix_text(current.kind, given, *read, _signed(dictation), *last))
    written = [note.said(section, item) for section, item in note.lines(current.note)]
    run_, answer = _ask(job, dictation, transcript, content,
                        max(_room(*_texts(lines)), _room(*written, current.asked)))
    _store(job, dictation, run_, transcript, current.kind, _note_of(dictation, answer, lines, current), checks=1,
           before=current, corrects=True)


STEPS = {Job.PICK_TYPE: _hear, Job.WRITE_NOTE: _write, Job.CHECK_NOTE: _check, Job.FIX_NOTE: _fix}
