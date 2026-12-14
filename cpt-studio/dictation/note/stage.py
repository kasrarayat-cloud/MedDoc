"""The write_note stage (lane T, T2; BUILD-PLAN 2.2 and 2.4; SPEC 3.6; DS-22; V1-D-9, V1-D-22, V1-D-23; DS-D-11, -12).

write_note(job, *, now) is called by lane W's dictation loop for a claimed `write_note` DictationJob. One call sends at
most once, and nothing is ever sent again automatically (SPEC 3.6; the house rule, ARCHITECTURE.md section 2, Truth rule
2) - with one narrow exception, D700's, which that rule names (step 10): an EMPTY answer for words the doctor dictated
is written again once, by a write_note job the stage queues itself, never a second time. AND TWO NAMED EXCEPTIONS BY THE
OWNER'S D889 (lane B's B6k: "then add it" - his standing D568, independent reads that must agree and a Fable referee for
their disagreements), each a read of its own beside the writer's one send, never a resend of it: a TABLE note's draft is
stored with ONE check_table job queued in the same transaction (dictation.note.labels.check_table), which sends the
TABLE CHECKER's note-blind read of the doctor's labelled dictation once and - only for the cells it disagrees with -
the REFEREE's read once; neither is sent again automatically but by the owner's D894 (lane B's B6l: "do your
recommend" - a checker or referee read that was made and failed is sent ONCE more in the same job, and a table draft whose
check was lost with its job is queued ONCE more; every re-send through every gate a first send passes, never over an
unknown outcome, never a second re-send: dictation.note.labels) (a valid checker read of the same words and note type is
reused by a Write it again, sending nothing). A table note's writer send reserves the checker's worst case WITH its
own (steps 7-8: both counted, both inside DICTATION_CEILING_USD), so a note is never written that its check could not
afford. In order:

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
7. The request (dictation.note.request.for_draft; the automatic write again's in its text form, D734, below), then,
   live only, its free token count, the audit row `dictation.note_counting` written BEFORE it is asked (the count hands
   the whole request to the vendor's endpoint, as the coder's provider.counting row records: studio/jobs.py); no count,
   nothing sent (`busy`). For a template with a table section (lane B's B6k, the owner's D889) the table checker's
   request too (dictation.note.labels.build_check: the same labelled dictation, never the note), counted the same way -
   its own `dictation.note_counting` row first, `read` table_check - and no count of it is the same `busy`.
8. Under the dictation's lock (select_for_update, the lock Discard and lane W's mark_sending take): still `writing`, no
   other send in flight, no unknown run; the dictation's spend so far (speech and notes: dictation.jobs.spent_usd) plus
   this send's worst case - and, for a table note, the checker's worst case with it (B6k) - within
   DICTATION_CEILING_USD; then the run reserved (dictation.jobs.reserve_run) at its own worst case and given its request,
   BEFORE any network traffic.
9. Marked `sending` (dictation.jobs.mark_sending, under the lock), sent once, settled once (dictation.jobs.settle; when
   that cannot be recorded, the run is set `unknown` here, as the house's _settle_unrecorded does).
10. A succeeded answer read by lane N's dictation.note.schema.read_answer (the automatic write again's after one
    surrounding code fence is stripped, at most, D734) and stored as the dictation's NoteDraft (any older draft
    replaced), the dictation to `review`, in one transaction - a table note's with its check_table job queued in it (B6k:
    the doctor reads the note while the check runs; Sign waits for it). An unreadable answer (N1), a refusal, a
    max_tokens stop, the ceiling and every definite failure end the dictation `failed` with the kind V1-D-9's Try again
    or Discard reads; an unknown outcome waits for an operator.
    D700, the house rule's one exception: a succeeded answer that is EMPTY (empty_answer: an answer whose review would
    hold no sentence and no set-aside entry - no sentence in any item of any section, and no set-aside entry the review
    locates in the confirmed transcript; its facts are not read) for a confirmed transcript with words, in the note
    type the writer finds it fits (checks.misfit, the review's own reading), is not stored - unless this job is itself
    that write again, or that write again could not fit the ceiling (the dictation's spend, this answer's cost counted,
    plus the worst case step 7 counted for this same request, past DICTATION_CEILING_USD: step 8 would refuse it). Its
    run stays recorded as every run is (its cost counted against the dictation's spend and DICTATION_CEILING_USD), the
    dictation stays `writing`, and under the dictation's lock ONE write_note job is queued - exactly what the doctor's
    Write it again queues (dictation.views_note.write_again: his job, in the template this one wrote in) - its params
    naming the empty run (EMPTY_RETRY_OF), with an audit row of its own, `dictation.note_empty_retry`. That job meets
    every guard of a send as any write_note job does (steps 1-9: on_for, the template, holds, unknown runs, the live
    gate, the free count, the ceiling, the lock), and the doctor's Discard wins over it as over any; its own empty
    answer is stored as any answer is, so the doctor sees empty_note (Write it again, or discard it). Round 1 of D700's
    refutation set its edges: an empty MISFIT is stored as today, so its fit item puts the choice of note type to the
    doctor (V1-D-21) rather than the stage asking again in the type the writer rejected; an empty answer whose write
    again the ceiling would refuse is stored as today (empty_note), never queued to fail; and a write again that ends
    without an answer - refused by a guard, declined, too long, failed, or of unknown outcome - ends the dictation as
    any write_note does (Try again or Discard; an unknown outcome waits for an operator), not with the empty answer it
    replaced, deliberately: the doctor's own Write it again after empty_note would have met the same end, and that
    answer held nothing to review. Round 2 read a set-aside entry as the review locates one: an entry the review
    locates nowhere (an unknown or blank segment label, words its segment does not hold as one run) is dropped from the
    review, so an answer of such entries alone gets exactly an empty answer's review and is EMPTY too. Round 3 (the
    lead's D712) kept that reading and says what it reads: a set-aside entry the review locates - a word or a mark of
    punctuation, such as "..." - is one it shows on its list (under its reason: Filler for one set aside as filler), so
    that answer is stored with empty_note, as every answer was before D700. Why: on 2026-12-06 two of seven
    live notes were valid but empty for perfectly heard short dictations, the writer's output almost all thinking -
    against its own instructions (dictation.note.prompt NOTE_SYSTEM: account for every word, by a sentence or set_aside;
    say for each fact whether the dictation states it) - and one Write it again gave a full note for the same request.
    Nothing forces content (no schema minimum: forcing it could push the writer to invent).
    D734: that write again is sent in the TEXT FORM (dictation.note.request.text_form): the same request without
    output_config.format (its effort kept), the same answer schema written into the system text instead. Why: paid lab
    sends found the EMPTY answer's cause - under the json_schema format the writer sometimes ends its turn right after
    thinking (its thinking had planned the full note), and the format then closes the answer as the minimal valid JSON
    (fits true, every list empty), in about 20-40% of sends, at every effort and with every instruction tried; without
    the format, the schema in the system text, 16 of 16 sends wrote the full note (the lead's D727-D734). Its answer is
    its one text block with ONE surrounding code fence stripped at most (text_form_answer), read by the same read_answer
    and the same checks; anything else is the unreadable answer it always was. No format holds that answer to the
    template any more, so the same reader also reads it with the template (read_answer's template and
    other_template_ids: the template's section and fact keys, and only the request's other templates in
    better_template - what the format allowed a first send's answer): an answer the format could not have given is the
    unreadable answer too, never a draft the review cannot read (dictation.note.checks refuses those keys); the answer
    stored is the one read as every answer is. Its own EMPTY answer is stored, never sent again. The ceiling it must
    fit at its queueing is its own request's: that text form, counted there as step 7 counts a request (its
    `dictation.note_counting` row first) and never while a hold stands (step 4) - with no count, or a hold, nothing is
    queued and the answer is stored as before D700; its audit row names the form. The first send - its request, its
    count and its reading - is exactly as before.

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
from dictation.models import (Dictation, DictationHold, DictationJob, DictationRun, NoteDraft, NoteEdit,
                               TranscriptVersion)
from dictation.note import checks
from dictation.note import labels as note_labels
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
# IDEN-4 of B1's refutation: a write waiting in a version of its note type the library has since retired fails in its
# own words - never `unavailable`, whose page sentence says "try again later" - because Try again (Write it again in its
# own type) writes it in the current version at once; said only where all of that is so (_retired)
RETIRED = 'retired'
ERRORS[RETIRED] = ('The note was not written: its note type has a newer version, which Try again writes it in; nothing '
                   'was sent.')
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
# D700: the params key of the write_note job step 10 queues after an empty answer, naming the empty run; a job that
# holds it is that write again, whose own empty answer is stored as any answer is (never written again by itself)
EMPTY_RETRY_OF = 'empty_retry_of'


def _written_again(job) -> bool:
    """D700: whether ``job`` is the stage's own automatic write again of an EMPTY answer (its params name the empty run,
    EMPTY_RETRY_OF): sent in the text form, its answer read through text_form_answer (D734), and its own empty answer
    stored as any answer is. A doctor's job (Write it again, Try again, his confirm's) never names one."""
    params = job.params if isinstance(job.params, dict) else {}
    return bool(params.get(EMPTY_RETRY_OF))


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


def _retired(job, dictation, transcript, writer) -> bool:
    """IDEN-4 of B1's refutation: whether this job, which _template_for refused, stops only because it waits in a
    version of the dictation's OWN note type that a newer version has replaced - the one case RETIRED's words are true
    of: the page's Try again writes the dictation's own type again at the library's current version
    (views_note.write_again), so that version must be newer and load, and nothing Try again meets at once may stand (a
    hold, an unknown send, another send of the dictation). Any other job fails `unavailable`, as before: a job in
    another type than the dictation's own (no Try again writes that type; the repair's own suite run found `retired`
    said for one: tests.test_dictation_stage, tests.test_dictation_template_doors), a version the library went back
    from (no newer one), or one of those standing.

    CHECK-1 of its second refutation (the lead's D792 (4)): "now" is said only where Try again's own write would go
    now - steps 6 to 8 of its job, judged here for the request it would send (the current version's, the doctor's own
    form): live, the live gate passes; the request builds; live, it is counted as step 7 counts a request (the audit row
    `dictation.note_counting` written BEFORE it is asked, `dictation.note_count_failed` when no count comes back: then
    not now) - the free count of exactly the request Try again sends at once, as D734's queueing counts the write again
    it queues - and the dictation's spend plus that request's worst case is within DICTATION_CEILING_USD (step 8's own
    test). Nothing is sent or reserved here. Where any of it does not hold, the plain words: `unavailable`."""
    params = job.params if isinstance(job.params, dict) else {}
    template_id = params.get('template_id', dictation.template_id)
    version = params.get('template_version', dictation.template_version)
    current = library.current(template_id)
    if not (template_id == dictation.template_id and current is not None and type(version) is int
            and current[1] > version and not note_hold_stands() and not unknown_run_stands(dictation)
            and not send_in_flight(dictation)):
        return False
    template = library.current_record(template_id)
    if template is None:
        return False
    if writer.mode == note_request.LIVE and note_request.live_gate_problem(dictation, job.requested_by):
        return False
    try:
        request = note_request.for_draft(dictation, transcript, template)
    except note_request.RequestRefused:
        return False
    worst = Decimal(0)
    if writer.endpoint:
        audit.record(dictation.workspace, 'dictation.note_counting', dictation=str(dictation.pk), job=str(job.pk),
                     request_sha256=request.sha256)
        counted = writer.count_input_tokens(request)
        if type(counted) is not int or counted < 1:
            audit.record(dictation.workspace, 'dictation.note_count_failed', dictation=str(dictation.pk),
                         job=str(job.pk))
            return False
        worst = note_request.worst_case_usd(counted)
        # lane B's B6k: Try again's table note reserves its checker's worst case with its own (step 8)
        checker = _checker_worst(dictation, dictation.workspace, job, writer, template, transcript)
        if checker is None:
            return False
        worst += checker
    return dictation_jobs.spent_usd(dictation) + worst <= Decimal(settings.DICTATION_CEILING_USD)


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


def _store_draft(dictation, run, transcript, template, answer, now, labels_record=None, job=None, checker=None):
    """The answer stored as the dictation's draft, any older one replaced, the dictation to `review`: one transaction
    under the dictation's lock; None (nothing stored) when the dictation no longer waits for its note. With the PARKED
    check over each row on, a table template's draft is stored with its labels record (the lead's D828 (1): which read
    labels it, or why none does), appended to its act log by nobody in the same transaction; as it ships (rows checked by
    eye) none is made or stored."""
    with transaction.atomic():
        locked = Dictation.objects.select_for_update().filter(pk=dictation.pk).first()
        if locked is None or locked.state != Dictation.WRITING:
            return None
        NoteDraft.objects.filter(dictation_id=locked.pk, replaced_at__isnull=True).update(replaced_at=now)
        draft = NoteDraft.objects.create(
            dictation=locked, run=run, transcript=transcript, template_id=template.id,
            template_version=template.version, template_sha256=template.sha256, answer=answer,
            answer_sha256=_sha256(note_request.canonical(answer)))
        if labels_record is not None:
            NoteEdit.objects.create(draft=draft, created_by=None, op=labels_record)
        if note_labels.tables_of(template) and not checks.AUTOMATIC_ROW_CHECK:
            # lane B's B6k (the owner's D889): the table checker's job, queued with the draft it checks - claimed as the
            # line check is (the doctor waits at Sign), after this job ends (one job of a dictation at a time)
            # lane B's B6n (the lead's D899, round 15's R15-GATE-5): with the checker read's worst case its send reserves
            # (``checker``: counted at this writer's send and reserved with its own) - the lost check's re-queue gate
            # reads it (labels._check_worst)
            DictationJob.objects.create(dictation=locked, kind=DictationJob.CHECK_TABLE,
                                        requested_by_id=job.requested_by_id if job is not None else None,
                                        params={'draft': draft.pk, **({note_labels.CHECKER_WORST: str(checker)}
                                                                      if checker is not None else {})})
        locked.state, locked.failure_kind = Dictation.REVIEW, ''
        locked.save(update_fields=['state', 'failure_kind'])
    return draft


LABELS_COUNTED = 'dictation.note_labels_counted'


def _count_labels(workspace, dictation, run, draft, template, answer, transcript):
    """Lane B's B6o (the lead's D906 (3); the owner's Fable answer D905: "log every disagreement so you learn the real
    rate"): a LABELLED table draft just stored gets ONE audit row of counts only - `dictation.note_labels_counted`: the
    sources of its answer by kind and those whose tags failed by kind (checks.label_counts) - no word, no position, no
    label; never a record in the draft's act log (an op the replay does not know makes a draft unreadable). Every other
    note writes none. A count that cannot be made writes nothing, and the stored draft is never touched by it."""
    if not (note_labels.tables_of(template) and not checks.AUTOMATIC_ROW_CHECK and note_schema.labelled_answer(answer)):
        return
    try:
        counts = checks.label_counts(answer, transcript.segments)
    except Exception as exc:  # noqa: BLE001 - the draft is stored; the count is the operator's, never the doctor's
        log.error('dictation %s: the labels of draft %s could not be counted (%s)', dictation.pk, draft.pk,
                  type(exc).__name__)
        return
    audit.record(workspace, LABELS_COUNTED, dictation=str(dictation.pk), run=str(run.pk), draft=draft.pk, **counts)


def _checker_worst(dictation, workspace, job, writer, template, transcript) -> Optional[Decimal]:
    """Lane B's B6k (the owner's D889): the table checker's worst case, reserved with the writer's (steps 7-8): Decimal(0)
    for a template with no table section, a checker request that cannot be built (the check then ends not made: every
    row is the doctor's to check) or a writer with no endpoint (replay); live, its free count, the audit row
    `dictation.note_counting` (read table_check) written BEFORE it is asked - None when no count comes back (then
    `dictation.note_count_failed`, read table_check): nothing is sent."""
    if not note_labels.tables_of(template) or checks.AUTOMATIC_ROW_CHECK or not writer.endpoint:
        return Decimal(0)  # as it ships the check runs while rows are checked by eye (the parked check's own tests: none)
    try:
        request = note_labels.build_check(template, transcript.segments)
    except note_request.RequestRefused:
        return Decimal(0)
    audit.record(workspace, 'dictation.note_counting', dictation=str(dictation.pk), job=str(job.pk),
                 request_sha256=request.sha256, read=note_labels.TABLE_CHECK)
    counted = writer.count_input_tokens(request)
    if type(counted) is not int or counted < 1:
        audit.record(workspace, 'dictation.note_count_failed', dictation=str(dictation.pk), job=str(job.pk),
                     read=note_labels.TABLE_CHECK)
        return None
    return pricing.worst_case_usd(counted, note_labels.CHECK_MAX_TOKENS, attempts=1)


def empty_answer(answer, segments) -> bool:
    """D700: whether a stored answer (lane N's read_answer) is EMPTY for the confirmed transcript whose ``segments``
    (TranscriptVersion.segments) its request was built from: an answer whose review would hold no sentence and no
    set-aside entry - no sentence in any item of any section, and no set-aside entry the review locates
    (dictation.note.checks: the entry's segment named and its words found there as one run of word keys, blank words
    the whole segment, checks.occurrences; an entry located nowhere - an unknown or blank segment label, words its
    segment does not hold as one run - is dropped from the review, checks.Evaluation._claim; its kept_as is never
    located). Step 10's one reading of an empty answer. Round 1 of D700's refutation: an item holding no sentence prints
    nothing (the checks print sentences only), and its facts are not read - NOTE_SYSTEM accounts for each word by a
    sentence or set_aside alone, so an answer of facts only accounts for no word and prints nothing, as an empty one.
    Round 2: a set-aside entry is read as the review locates it, not as a list entry - an answer whose entries the
    review locates nowhere gets exactly an empty answer's review, so it is EMPTY too. Round 3 (the lead's D712) says
    what that reads: an entry the review locates is one it shows on its list, a word or a mark of punctuation alone
    (such as "...", whose key is empty: no word for _words), so that answer is stored with empty_note, as every answer
    was before D700. When the checks cannot read the transcript (never one the doctor's confirm stored: the review could
    not read it either), any entry counts and the answer is stored as today. Its template_fit is not read here: step 10
    reads it (checks.misfit)."""
    if any(item['sentences'] for section in answer['sections'] for item in section['items']):
        return False
    if not answer['set_aside']:
        return True
    try:
        transcript = checks.Transcript.read(segments)
    except checks.Unreadable:
        return False
    return not any(checks.occurrences(transcript, {'segment': entry['segment'], 'words': entry['words']})
                   for entry in answer['set_aside'])


def _words(transcript) -> int:
    """How many words the confirmed transcript holds, read from the segments its request was built from (step 7): a
    token of punctuation only has no word's key (dictation.note.checks.word_key) and is none. It answers whether there
    were words to account for, not what the review shows: a set-aside entry locating a mark of punctuation alone is
    still one the review shows (empty_answer; the lead's D712)."""
    try:
        texts = note_request.segment_texts(transcript.segments)
    except note_request.RequestRefused:  # not reached: step 7 built the request from these very segments
        return 0
    return sum(1 for text in texts for token in text.split() if checks.word_key(token))


def _text_form_worst(dictation, workspace, job, writer, request) -> Optional[Decimal]:
    """D734 (step 10): the worst case of the write again's own request - the TEXT FORM of ``request``, this send's
    (dictation.note.request.text_form), which is what the write again sends - for the ceiling at its queueing. Never
    while a hold stands (step 4: a hold stops every note send and every count). Live, it is counted as step 7 counts a
    request: the audit row `dictation.note_counting` (this job's, the text form's sha256) written BEFORE it is asked,
    then the free token count; with no endpoint (replay) nothing is counted and it is Decimal(0), as at step 7. None -
    nothing can be queued, the answer is stored as any answer is - when a hold stands or no count comes back (then
    `dictation.note_count_failed`, as step 7 writes it)."""
    if note_hold_stands():
        log.info('dictation %s: the empty answer of note job %s is not written again: a hold on note sends stands',
                 dictation.pk, job.pk)
        return None
    again = note_request.text_form(request)
    if not writer.endpoint:
        return Decimal(0)
    audit.record(workspace, 'dictation.note_counting', dictation=str(dictation.pk), job=str(job.pk),
                 request_sha256=again.sha256)
    counted = writer.count_input_tokens(again)
    if type(counted) is not int or counted < 1:
        log.warning('dictation %s: the write again\'s request could not be counted; it is not queued', dictation.pk)
        audit.record(workspace, 'dictation.note_count_failed', dictation=str(dictation.pk), job=str(job.pk))
        return None
    return note_request.worst_case_usd(counted)


def _write_again(dictation, workspace, job, run, template, answer, words, *, writer, request,
                 ceiling, checker=Decimal(0)) -> Optional[NoteOutcome]:
    """D700 (step 10): the one write again of ``run``'s EMPTY answer, in one transaction under the dictation's lock
    while it still waits for its note: ONE write_note job queued as the doctor's Write it again queues one (his, in
    the template ``run`` was written in), its params naming ``run`` (EMPTY_RETRY_OF), and its audit row (ids, counts
    and hashes only, and the form the write again is sent in: D734's text form). Nothing is stored and the dictation
    stays `writing`; nothing is queued (or counted) when it no longer waits. None - nothing queued, the answer stored
    as any answer is (step 10) - when the write again's own request has no worst case (_text_form_worst: a hold stands,
    or its count failed) or could not fit the ceiling: the dictation's spend now (``run``'s cost counted) plus that
    worst case, of the TEXT FORM of ``request`` (the request the write again sends, D734), past ``ceiling`` - step 8's
    own test, which would refuse it (round 1 of D700's refutation: a write again queued to fail there left the doctor
    a failed dictation and no draft)."""
    try:
        if not Dictation.objects.filter(pk=dictation.pk, state=Dictation.WRITING).exists():
            return NoteOutcome(state=DictationJob.CANCELLED, run_id=str(run.pk), error=NOT_WAITING)
        worst = _text_form_worst(dictation, workspace, job, writer, request)
        if worst is None:
            return None
        worst += checker  # lane B's B6k: a table note's write again reserves its checker's worst case with its own
        with transaction.atomic():
            locked = Dictation.objects.select_for_update().filter(pk=dictation.pk).first()
            if locked is None or locked.state != Dictation.WRITING:
                return NoteOutcome(state=DictationJob.CANCELLED, run_id=str(run.pk), error=NOT_WAITING)
            spent = dictation_jobs.spent_usd(locked)
            if spent + worst > ceiling:
                log.info('dictation %s: the empty answer of note run %s is not written again: it could not fit the '
                         'ceiling (spent %s, worst case %s)', locked.pk, run.pk, spent, worst)
                return None
            again = DictationJob.objects.create(
                dictation=locked, kind=DictationJob.WRITE_NOTE, requested_by_id=job.requested_by_id,
                params={'template_id': template.id, 'template_version': template.version, EMPTY_RETRY_OF: str(run.pk)})
            audit.record(workspace, 'dictation.note_empty_retry', dictation=str(locked.pk), job=str(job.pk),
                         run=str(run.pk), retry_job=str(again.pk), template=template.id, version=template.version,
                         words=words, sections=len(answer['sections']),
                         answer_sha256=_sha256(note_request.canonical(answer)), form=note_request.TEXT_FORM)
    except Exception as exc:  # noqa: BLE001 - the answer stays in its run; the doctor may Try again or Discard
        log.error('dictation %s: the write again of note run %s could not be queued (%s)', dictation.pk, run.pk,
                  type(exc).__name__)
        return _failed(dictation, FAILED, run=run)
    log.info('dictation %s: note run %s answered an empty note; it is written again once (job %s)', dictation.pk,
             run.pk, again.pk)
    return NoteOutcome(state=DictationJob.SUCCEEDED, run_id=str(run.pk))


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
    if template is None and transcript is not None and writer is not None \
            and _retired(job, dictation, transcript, writer):
        return _failed(dictation, RETIRED)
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
    # 7. the request and its count (D734: the automatic write again's request is the text form of the same request)
    written_again = _written_again(job)
    try:
        request = note_request.for_draft(dictation, transcript, template)
        if written_again:
            request = note_request.text_form(request)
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
    # lane B's B6k (the owner's D889): a table note's checker - its worst case reserved with the writer's
    checker = _checker_worst(dictation, workspace, job, writer, template, transcript)
    if checker is None:
        log.warning('dictation %s: the table check request could not be counted; nothing was sent', dictation.pk)
        return _failed(dictation, BUSY)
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
        if spent + worst + checker > ceiling:
            log.info('dictation %s: the note send was refused at the ceiling (spent %s, worst case %s, the table '
                     'checker\'s %s)', locked.pk, spent, worst, checker)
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
        if written_again:  # D734: the text form's answer, ONE surrounding code fence stripped at most
            raw = note_request.text_form_answer(raw)
        answer = None
        if raw is not None:
            try:
                answer = note_schema.read_answer(raw)
                if written_again:  # D734: held to the template as the json_schema format holds a first send's answer
                    note_schema.read_answer(raw, template=template, other_template_ids=request.other_template_ids)
            except Exception as exc:  # noqa: BLE001 - N1: the draft is unreadable; nothing is stored or resent
                log.info('dictation %s: the note answer was not readable (%s)', dictation.pk, type(exc).__name__)
                answer = None
        if not isinstance(answer, dict):
            return _failed(dictation, UNREADABLE, run=run)
        # D700: an empty answer for words the doctor dictated, in the note type the writer finds it fits, is written
        # again once, by itself - never a second time, and never when that write again could not fit the ceiling (its
        # own request's worst case: the text form of this one, D734)
        if empty_answer(answer, transcript.segments) and not checks.misfit(answer['template_fit'], template.id) \
                and not written_again:
            words = _words(transcript)
            if words:
                again = _write_again(dictation, workspace, job, run, template, answer, words, writer=writer,
                                     request=request, ceiling=ceiling, checker=checker)
                if again is not None:
                    return again
        # the lead's D828 (1): a table template's draft is labelled before it is stored - one read of his whole
        # dictation, note-blind (dictation.note.labels): a valid read of the same words reused, else made, and once
        # more at once when it was not a full read; its record stored with the draft. The lead's D833 (B): never while
        # a table note's rows are checked by eye (checks.AUTOMATIC_ROW_CHECK off, as it ships) - the writer's one send
        labels_record = None
        if checks.AUTOMATIC_ROW_CHECK and note_labels.tables_of(template):
            labels_record = note_labels.for_draft(dictation, job, writer, transcript, template,
                                                  purpose=DictationRun.WRITE_NOTE,
                                                  still=lambda locked: locked.state == Dictation.WRITING)
        try:
            draft = _store_draft(dictation, run, transcript, template, answer, now, labels_record, job, checker=checker)
        except Exception as exc:  # noqa: BLE001 - the answer stays in its run; the doctor may Try again or Discard
            log.error('dictation %s: the note draft of run %s could not be stored (%s)', dictation.pk, run.pk,
                      type(exc).__name__)
            return _failed(dictation, FAILED, run=run)
        if draft is None:
            return NoteOutcome(state=DictationJob.CANCELLED, run_id=str(run.pk), error=NOT_WAITING)
        audit.record(workspace, 'dictation.note_drafted', dictation=str(dictation.pk), run=str(run.pk),
                     draft=draft.pk)
        _count_labels(workspace, dictation, run, draft, template, answer, transcript)
        return NoteOutcome(state=DictationJob.SUCCEEDED, run_id=str(run.pk), draft_id=draft.pk)
    if outcome.state == 'unknown':
        return _failed(dictation, UNKNOWN, run=run, job_state=DictationJob.UNKNOWN)
    if outcome.state == 'not_sent':
        return _failed(dictation, UNAVAILABLE, run=run)
    kind = outcome.failure_kind if outcome.failure_kind in OUTCOME_KINDS else FAILED
    return _failed(dictation, kind, run=run)
