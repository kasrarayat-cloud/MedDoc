"""The write_note stage (lane T, T2; BUILD-PLAN 2.2 and 2.4; SPEC 3.6; DS-22; V1-D-9, V1-D-22, V1-D-23; DS-D-11, -12).

write_note(job, *, now) is called by lane W's dictation loop for a claimed `write_note` DictationJob. One call sends at
most once, and nothing is ever sent again automatically (SPEC 3.6; the house rule, ARCHITECTURE.md). In order:

1. The dictation still waits for its note (state `writing`), the job is its own doctor's, and Dictation is on for him
   (dictation.access.on_for, read now). Otherwise nothing is written or sent.
2. A job sends once: a job that already has a run is never sent again (a crash between claim and settle leaves that run
   for an operator or the stale sweep, never for a resend).
3. The template (the job's `template_id` and `template_version` for "Write it again", else the dictation's), enabled
   and loaded (dictation.library); the doctor's confirmed transcript; the writer of NOTE_MODE (disabled sends nothing).
4. No hold stands: an Anthropic DictationHold, or the coder's own standing hold (DS-D-11: the note writer obeys both).
5. No earlier send of this dictation has an unknown outcome an operator has not settled (DS-D-12): an `unknown` run,
   speech or note, blocks every new send of its dictation.
6. Live only, the live gate (dictation.note.request.live_gate_problem: SYNTHETIC_ONLY, NOTE_AUTHORIZATION_REF, the
   dictation attested by its own doctor, the request his).
7. The request (dictation.note.request.for_draft), then, live only, its free token count, the audit row
   `dictation.note_counting` written BEFORE it is asked (the count hands the whole request to the vendor's endpoint,
   as the coder's provider.counting row records: studio/jobs.py); no count, nothing sent (`busy`).
8. Under the dictation's lock (select_for_update, the lock Discard and lane W's mark_sending take): still `writing`, no
   other send in flight, no unknown run; the dictation's spend so far (speech and notes: dictation.jobs.spent_usd) plus
   this send's worst case within DICTATION_CEILING_USD; then the run reserved (dictation.jobs.reserve_run) and given its
   request, BEFORE any network traffic.
9. Marked `sending` (dictation.jobs.mark_sending, under the lock), sent once, settled once (dictation.jobs.settle; when
   that cannot be recorded, the run is set `unknown` here, as the house's _settle_unrecorded does).
10. A succeeded answer read by lane N's dictation.note.schema.read_answer and stored as the dictation's NoteDraft (any
    older draft replaced), the dictation to `review`, in one transaction. An unreadable answer (N1), a refusal, a
    max_tokens stop, the ceiling and every definite failure end the dictation `failed` with the kind V1-D-9's Try again
    or Discard reads; an unknown outcome waits for an operator.

Returns a NoteOutcome, which lane W's loop settles the job with (its `state` is DictationJob's terminal state). Every
record it writes - DictationJob.error words, the audit rows, the log lines - holds ids, kinds, states, counts and
hashes only: never a transcript word, a typed field, the name to print or a key.
"""
from __future__ import annotations

import hashlib
import logging
from dataclasses import dataclass
from decimal import Decimal
from typing import Optional

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from studio import audit
from studio import jobs as house_jobs
from studio.fable import BUSY, CEILING, DECLINED, FAILED, HOLD, TOO_LONG, UNAVAILABLE, UNKNOWN, UNREADABLE
from studio.fable import pricing
from studio.models import Membership

from dictation import access, library
from dictation import jobs as dictation_jobs
from dictation.models import (Dictation, DictationHold, DictationJob, DictationRun, NoteDraft, TranscriptVersion)
from dictation.note import request as note_request
from dictation.note import schema as note_schema

log = logging.getLogger(__name__)

# DictationJob.error: fixed words only, one sentence per way a write ends.
ERRORS = {
    UNAVAILABLE: 'The note was not written: note writing is unavailable for this dictation; nothing was sent.',
    HOLD: 'The note was not written: a hold on note sends stands; nothing was sent.',
    CEILING: 'The note was not written: this dictation has reached its limit; nothing was sent.',
    BUSY: 'The note was not written: its request could not be counted; nothing was sent.',
    UNREADABLE: 'The note writer\'s answer could not be read; nothing was stored.',
    DECLINED: 'The note writer declined to write the note.',
    TOO_LONG: 'The note could not be finished: the answer reached its length limit.',
    UNKNOWN: 'The outcome of a send of this dictation is not known; it waits for an operator.',
    FAILED: 'The note send failed.',
}
NOT_WAITING = 'The dictation is not waiting for its note; nothing was written or sent.'
IN_FLIGHT = 'Another send of this dictation is in flight; nothing was sent.'
ALREADY_RAN = 'This job already made a send; it is never sent again.'
NOT_RESERVED = 'The note run could not be reserved; nothing was sent.'
NOT_STARTED = 'The note run could not be marked sending; nothing was sent.'
UNRECORDED = ('The answer arrived but its outcome could not be recorded (logged). The request may have reached the '
              'vendor and been billed: it is recorded with an unknown outcome.')
UNSENT_RESERVATION = 'Nothing was sent: the stage stopped after reserving this note run and before sending it.'
# The run outcomes a dictation's failed note reads: studio.fable's kinds, imported, never copied (SPEC 3.6 Failures).
OUTCOME_KINDS = frozenset({DECLINED, TOO_LONG, BUSY, HOLD, FAILED, UNKNOWN, UNAVAILABLE})


@dataclass(frozen=True)
class NoteOutcome:
    """What one write_note call did, for lane W's loop: ``state`` is DictationJob's terminal state (`succeeded`,
    `failed`, `unknown`: this call's send may have reached the vendor; `cancelled`: nothing to do); ``failure_kind`` is
    '' on success, else one of studio.fable's kinds; ``error`` fixed words for DictationJob.error."""
    state: str
    failure_kind: str = ''
    run_id: Optional[str] = None
    draft_id: Optional[int] = None
    error: str = ''

    def result(self) -> dict:
        """DictationJob.result: ids and the kind only."""
        return {'run': self.run_id, 'draft': self.draft_id, 'failure_kind': self.failure_kind}


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _failed(dictation, kind, *, run=None, job_state=DictationJob.FAILED, mark=True) -> NoteOutcome:
    """The write ends without a draft: the dictation (still `writing`) to `failed` with ``kind``, unless ``mark`` is
    False (the dictation is not this call's to change)."""
    if mark:
        Dictation.objects.filter(pk=dictation.pk, state=Dictation.WRITING).update(state=Dictation.FAILED,
                                                                                 failure_kind=kind)
    return NoteOutcome(state=job_state, failure_kind=kind, run_id=str(run.pk) if run is not None else None,
                       error=ERRORS[kind])


def _author_membership(dictation):
    if dictation.author_id is None:
        return None
    return (Membership.objects.filter(user_id=dictation.author_id, workspace_id=dictation.workspace_id, active=True)
            .select_related('user', 'workspace').first())


def note_hold_stands() -> bool:
    """Whether a hold stops note sends: an Anthropic DictationHold no release names, or the coder's own standing
    InterpreterHold (DS-D-11)."""
    if DictationHold.objects.filter(account=DictationRun.ANTHROPIC, release__isnull=True).exists():
        return True
    return house_jobs.standing_holds().exists()


def unknown_run_stands(dictation) -> bool:
    """Whether a send of ``dictation`` (speech or note) has an unknown outcome no operator has settled (DS-D-12)."""
    return DictationRun.objects.filter(dictation_id=dictation.pk, state=DictationRun.UNKNOWN,
                                       reconciled_at__isnull=True).exists()


def send_in_flight(dictation) -> bool:
    return DictationRun.objects.filter(dictation_id=dictation.pk,
                                       state__in=(DictationRun.RESERVED, DictationRun.SENDING)).exists()


def confirmed_transcript(dictation):
    """The doctor's latest confirmed transcript of ``dictation`` (kind doctor), or None."""
    return (TranscriptVersion.objects.filter(dictation_id=dictation.pk, kind=TranscriptVersion.DOCTOR)
            .order_by('-id').first())


def _template_for(job, dictation):
    """The template this job writes in: the job's own (Write it again as another template) or the dictation's; None
    when it is not the library's current version of it (a retired version: Try again moves it on), it cannot be loaded,
    or it is the dictation's own but not the version it recorded at start. D640 (1): never checked against the
    practice's CURRENT specialties - the dictation holds the note type it was started with (or written again in), and an
    operator's specialty change never stops a dictation already started (DESIGN 3.4)."""
    params = job.params if isinstance(job.params, dict) else {}
    template_id = params.get('template_id', dictation.template_id)
    version = params.get('template_version', dictation.template_version)
    if not library.is_current(template_id, version):
        return None
    try:
        template = library.load(template_id, version)
    except library.TemplateUnavailable as exc:
        log.warning('dictation %s: its note template cannot be used (%s)', dictation.pk, exc.reason)
        return None
    if (template.id, template.version) == (dictation.template_id, dictation.template_version) \
            and template.sha256 != dictation.template_sha256:
        log.warning('dictation %s: its note template is not the one recorded at its start', dictation.pk)
        return None
    return template


def _settle_reservation(run):
    """A reservation never marked sending, once its stage stopped: recorded not sent (the house's _settle_reservation;
    the stale sweep settles it if this write fails too)."""
    try:
        DictationRun.objects.filter(pk=run.pk, state=DictationRun.RESERVED).update(
            state=DictationRun.NOT_SENT, sent=False, error=UNSENT_RESERVATION, finished_at=timezone.now())
    except Exception:  # noqa: BLE001 - logged; the sweep settles a reservation whose stage no longer runs
        log.error('dictation run %s could not be settled as not sent after its stage stopped', run.pk)


def _settle_unrecorded(run, outcome):
    """A run still `sending` whose outcome could not be recorded: unknown (or not sent, when nothing was sent), with
    only small fields (the house's _settle_unrecorded); left `sending` for the stale sweep when even that fails."""
    unsent = outcome.state == 'not_sent' and not outcome.sent
    try:
        DictationRun.objects.filter(pk=run.pk, state=DictationRun.SENDING).update(
            state=DictationRun.NOT_SENT if unsent else DictationRun.UNKNOWN, sent=bool(outcome.sent),
            http_status=outcome.http_status, finished_at=timezone.now(),
            error='Nothing was sent; its record could not be written (logged).' if unsent else UNRECORDED)
    except Exception:  # noqa: BLE001 - logged
        log.error('dictation run %s could not be settled after its outcome failed to record', run.pk)


def _usage_basis(outcome, usage) -> str:
    """Where a run's usage came from: the final message's, or (FAIL3-R2-1) what a stream reported before the error event
    that ended it - the writer's outcome of an error inside a stream carries no message and the stream's status."""
    if not usage:
        return ''
    if outcome.state == 'failed' and outcome.message is None and outcome.http_status == 200:
        return 'the usage the stream reported before its error event'
    return 'the API\'s usage of the final message'


def _settled_as(outcome) -> dictation_jobs.Outcome:
    """The writer's outcome (studio.fable.client's Outcome) as lane W's settle takes one (dictation.jobs.Outcome, which
    it alone records: the join of 2026-12-02 met lane W's settle refusing any other record, which the contract's
    stand-in had taken): its state, sent mark, kind, status, hold, stored bytes and ids, its latency and error words;
    its usage as the API reported it, priced by studio.fable.pricing into whole units of $0.00000001 (DS-D-43) when the
    request was sent and the usage can be priced, else no cost (the run then counts at its reserve). The answer itself
    is read from the writer's own outcome (step 10), never from this record."""
    usage = dict(outcome.usage) if isinstance(outcome.usage, dict) else {}
    cost = pricing.cost_usd(usage) if outcome.sent and usage else None
    return dictation_jobs.Outcome(
        state=outcome.state, sent=bool(outcome.sent), failure_kind=outcome.failure_kind or '',
        http_status=outcome.http_status, vendor_code=outcome.error_type or '', hold=outcome.hold or '',
        response_bytes=bytes(outcome.response_bytes or b''), request_id=outcome.request_id or '',
        response_id=outcome.response_id or '', returned_model=outcome.returned_model or '', usage=usage,
        usage_basis=_usage_basis(outcome, usage),
        cost_units=None if cost is None else note_request.usd_units(cost), latency_ms=outcome.latency_ms,
        error=outcome.error or '')


def _store_draft(dictation, run, transcript, template, answer, now):
    """The answer stored as the dictation's draft, any older one replaced, the dictation to `review`: one transaction
    under the dictation's lock; None (nothing stored) when the dictation no longer waits for its note."""
    with transaction.atomic():
        locked = Dictation.objects.select_for_update().filter(pk=dictation.pk).first()
        if locked is None or locked.state != Dictation.WRITING:
            return None
        NoteDraft.objects.filter(dictation_id=locked.pk, replaced_at__isnull=True).update(replaced_at=now)
        draft = NoteDraft.objects.create(
            dictation=locked, run=run, transcript=transcript, template_id=template.id,
            template_version=template.version, template_sha256=template.sha256, answer=answer,
            answer_sha256=_sha256(note_request.canonical(answer)))
        locked.state, locked.failure_kind = Dictation.REVIEW, ''
        locked.save(update_fields=['state', 'failure_kind'])
    return draft


def write_note(job, *, now):
    """Run one write_note job at ``now`` (an injected aware datetime); the NoteOutcome lane W's loop settles the job
    with (see the module)."""
    dictation = Dictation.objects.select_related('workspace').filter(pk=job.dictation_id).first()
    if dictation is None or dictation.state != Dictation.WRITING:
        return NoteOutcome(state=DictationJob.CANCELLED, error=NOT_WAITING)
    workspace = dictation.workspace
    # 1. the doctor's own job, and Dictation on for him now
    if job.requested_by_id is None or job.requested_by_id != dictation.author_id:
        return _failed(dictation, UNAVAILABLE)
    membership = _author_membership(dictation)
    if membership is None or not access.on_for(membership):
        return _failed(dictation, UNAVAILABLE)
    # 2. a job sends once
    earlier = list(DictationRun.objects.filter(job_id=job.pk).values_list('state', flat=True))
    if earlier:
        log.warning('write_note job %s already made a send; it is not sent again', job.pk)
        if any(state in (DictationRun.RESERVED, DictationRun.SENDING) for state in earlier):
            # that send may still be going on in another thread: its outcome is that thread's to record
            return NoteOutcome(state=DictationJob.CANCELLED, error=ALREADY_RAN)
        kind = UNKNOWN if DictationRun.UNKNOWN in earlier else FAILED
        _failed(dictation, kind)
        return NoteOutcome(state=DictationJob.FAILED, failure_kind=kind, error=ALREADY_RAN)
    # 3. the template, the confirmed transcript, the writer
    template = _template_for(job, dictation)
    transcript = confirmed_transcript(dictation)
    writer = note_request.writer()
    if template is None or transcript is None or writer is None:
        return _failed(dictation, UNAVAILABLE)
    # 4. holds; 5. an unknown send of this dictation
    if note_hold_stands():
        return _failed(dictation, HOLD)
    if unknown_run_stands(dictation):
        return _failed(dictation, UNKNOWN)
    if send_in_flight(dictation):  # another job of this dictation is mid-send: not this call's dictation to change
        return NoteOutcome(state=DictationJob.CANCELLED, error=IN_FLIGHT)
    # 6. the live gate
    if writer.mode == note_request.LIVE:
        problem = note_request.live_gate_problem(dictation, job.requested_by)
        if problem:
            log.warning('dictation %s: the note was not sent (the live gate refused)', dictation.pk)
            return _failed(dictation, UNAVAILABLE)
    # 7. the request and its count
    try:
        request = note_request.for_draft(dictation, transcript, template)
    except note_request.RequestRefused as exc:
        log.warning('dictation %s: no note request could be built (%s)', dictation.pk, exc.reason)
        return _failed(dictation, UNAVAILABLE)
    counted = None
    worst = Decimal(0)
    if writer.endpoint:
        audit.record(workspace, 'dictation.note_counting', dictation=str(dictation.pk), job=str(job.pk),
                     request_sha256=request.sha256)
        counted = writer.count_input_tokens(request)
        if type(counted) is not int or counted < 1:
            log.warning('dictation %s: the note request could not be counted; nothing was sent', dictation.pk)
            audit.record(workspace, 'dictation.note_count_failed', dictation=str(dictation.pk), job=str(job.pk))
            return _failed(dictation, BUSY)
        worst = note_request.worst_case_usd(counted)
    units = note_request.usd_units(worst)
    ceiling = Decimal(settings.DICTATION_CEILING_USD)
    # 8. reserved under the dictation's lock, before any network traffic
    reserve_failed = False
    with transaction.atomic():
        locked = Dictation.objects.select_for_update().filter(pk=dictation.pk).first()
        if locked is None or locked.state != Dictation.WRITING:
            return NoteOutcome(state=DictationJob.CANCELLED, error=NOT_WAITING)
        if unknown_run_stands(locked):
            return _failed(locked, UNKNOWN)
        if send_in_flight(locked):
            return NoteOutcome(state=DictationJob.CANCELLED, error=IN_FLIGHT)
        spent = dictation_jobs.spent_usd(locked)
        if spent + worst > ceiling:
            log.info('dictation %s: the note send was refused at the ceiling (spent %s, worst case %s)', locked.pk,
                     spent, worst)
            return _failed(locked, CEILING)
        try:
            with transaction.atomic():
                run = dictation_jobs.reserve_run(locked, DictationRun.WRITE_NOTE, units)
                given = DictationRun.objects.filter(pk=run.pk, state=DictationRun.RESERVED, sent=False).update(
                    job=job, account=DictationRun.ANTHROPIC, adapter_version=note_request.REQUEST_VERSION,
                    request_sha256=request.sha256, request_body=request.params, text_sha256=request.text_sha256,
                    requested_model=note_request.NOTE_MODEL,
                    authorization_ref=settings.NOTE_AUTHORIZATION_REF if writer.mode == note_request.LIVE else '',
                    requested_by_id=job.requested_by_id, worst_case_units=units,
                    worst_case_basis=('counted input' if counted else 'replay: nothing billed')
                    + f'; max_tokens {note_request.NOTE_MAX_TOKENS}; one attempt; studio.fable.pricing rates')
                if given != 1:  # the reservation is not one unsent `reserved` row: undo it, send nothing
                    raise RuntimeError('the reserved note run is not reserved')
        except Exception as exc:  # noqa: BLE001 - nothing was sent; the type alone is logged
            log.error('dictation %s: the note run could not be reserved (%s); nothing was sent', locked.pk,
                      type(exc).__name__)
            reserve_failed = True
    if reserve_failed:
        outcome = _failed(dictation, FAILED)
        return NoteOutcome(state=outcome.state, failure_kind=FAILED, error=NOT_RESERVED)
    # 9. marked sending under the lock, sent once, settled once
    try:
        dictation_jobs.mark_sending(run)
    except Exception as exc:  # noqa: BLE001 - nothing was sent
        log.error('dictation run %s could not be marked sending (%s); nothing was sent', run.pk, type(exc).__name__)
        _settle_reservation(run)
        outcome = _failed(dictation, FAILED, run=run)
        return NoteOutcome(state=outcome.state, failure_kind=FAILED, run_id=str(run.pk), error=NOT_STARTED)
    audit.record(workspace, 'dictation.note_sending', dictation=str(dictation.pk), run=str(run.pk), mode=writer.mode,
                 request_sha256=request.sha256)
    try:
        outcome = writer.send(request)
    except Exception as exc:  # noqa: BLE001 - a writer that raised may have sent: its outcome is unknown
        from studio.fable import client as fable_client
        log.error('the note writer raised while sending dictation run %s (%s)', run.pk, type(exc).__name__)
        outcome = fable_client.unknown_outcome(exc, sent=bool(writer.endpoint))
    try:
        with transaction.atomic():
            settled = dictation_jobs.settle(run, _settled_as(outcome))
    except Exception as exc:  # noqa: BLE001 - the run must not stay `sending`
        log.error('the outcome of dictation run %s could not be recorded (%s)', run.pk, type(exc).__name__)
        _settle_unrecorded(run, outcome)
        return _failed(dictation, UNKNOWN, run=run, job_state=DictationJob.UNKNOWN if outcome.sent
                       else DictationJob.FAILED)
    if getattr(settled, 'state', None) != outcome.state:
        # lane W's settle records what it cannot write as its own site 2 does (the run `unknown`, or `not sent`), or
        # leaves a run another settled meanwhile, and returns the run as stored rather than raising: the outcome was
        # not recorded, so it ends here as a settle that raised does (step 9), and no answer is read from it (the join
        # of 2026-12-02)
        log.error('the outcome of dictation run %s was not recorded as it came back', run.pk)
        return _failed(dictation, UNKNOWN, run=run, job_state=DictationJob.UNKNOWN if outcome.sent
                       else DictationJob.FAILED)
    audit.record(workspace, 'dictation.note_finished', dictation=str(dictation.pk), run=str(run.pk),
                 state=outcome.state, http_status=outcome.http_status, failure_kind=outcome.failure_kind,
                 usage=dict(outcome.usage or {}), latency_ms=outcome.latency_ms)
    # 10. the answer
    if outcome.state == 'succeeded':
        raw = note_request.answer_text(outcome.message)
        answer = None
        if raw is not None:
            try:
                answer = note_schema.read_answer(raw)
            except Exception as exc:  # noqa: BLE001 - N1: the draft is unreadable; nothing is stored or resent
                log.info('dictation %s: the note answer was not readable (%s)', dictation.pk, type(exc).__name__)
                answer = None
        if not isinstance(answer, dict):
            return _failed(dictation, UNREADABLE, run=run)
        try:
            draft = _store_draft(dictation, run, transcript, template, answer, now)
        except Exception as exc:  # noqa: BLE001 - the answer stays in its run; the doctor may Try again or Discard
            log.error('dictation %s: the note draft of run %s could not be stored (%s)', dictation.pk, run.pk,
                      type(exc).__name__)
            return _failed(dictation, FAILED, run=run)
        if draft is None:
            return NoteOutcome(state=DictationJob.CANCELLED, run_id=str(run.pk), error=NOT_WAITING)
        audit.record(workspace, 'dictation.note_drafted', dictation=str(dictation.pk), run=str(run.pk),
                     draft=draft.pk)
        return NoteOutcome(state=DictationJob.SUCCEEDED, run_id=str(run.pk), draft_id=draft.pk)
    if outcome.state == 'unknown':
        return _failed(dictation, UNKNOWN, run=run, job_state=DictationJob.UNKNOWN)
    if outcome.state == 'not_sent':
        return _failed(dictation, UNAVAILABLE, run=run)
    kind = outcome.failure_kind if outcome.failure_kind in OUTCOME_KINDS else FAILED
    return _failed(dictation, kind, run=run)
