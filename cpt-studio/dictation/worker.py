"""Dictation's own loop in the worker process (lane W owns this module; BUILD-PLAN 2.2; SPEC 3.4, DS-20; D-DB-19;
V1-D-22). studio/jobs.py is not edited: its patterns are copied here.

- start(stopping, done=None): called by studio/management/commands/run_worker.py before the coder's jobs.work(...),
  whatever the switch says (the sweeps run while it is off). It starts the loop thread - each tick: dictation.sweeps.run
  (F2's), the stale sweep, the waiting hand-offs (dictation.handoff.hand_off_waiting: a note signed while its practice's
  uploads were paused, FAIL-1 of the review repair), the vendor-copy drain, then a beat of its own WorkerBeat row
  (studio.jobs.beat with
  name='dictation') - and CONCURRENT_DICTATIONS dictation threads, each claiming one DictationJob at a time. Returns
  the threads run_worker joins (with the loop's own stop as `.stop`). They end when the worker stops (``stopping``) or
  run_worker's loop has returned (``done``), each after its current job. The dictation threads claim nothing before the
  loop's first tick has run the startup sweep (a job claimed but not yet marked live must never meet that sweep).
- tick(now): one pass at ``now``: the sweeps, whatever the switch says; the stale sweep; the drain; and, with
  ``claims``, every claimable job run in this thread (run_worker --once, through drain(), and the tests).

CLAIMS ASK THE SWITCH, AND NOTHING ELSE DOES BUT A VISIT'S PARTS (below). A dictation thread claims only DictationJob
rows (the coder claims Job rows of its STAGES' kinds, studio/jobs.py claim_next: neither ever sees the other's table) and
only a job whose dictation's author passes dictation.access.on_for (the global switch, the practice's access, the
practice open, a person who may dictate, and V1-D-23's fifth condition); any other job stays queued. A closed practice's
queued job is cancelled. One job of a dictation runs at a time.

THE AGENTS' STEPS (dictation.agents.steps; the owner's D1304): `pick_type`, `write_note`, `check_note` and `fix_note` run
here, each its own job that ends itself and queues the next in one transaction. The dictation is `writing` throughout. A
step that dies, or that the stale sweep settles, leaves its dictation as a step without an answer does
(steps.abandon): the doctor chooses the kind, or reads the note as it stands, or tries again. A note that was begun is
finished before another is written: the steps after the first are claimed ahead of the rest.

THE TRANSCRIPTION JOB (SPEC 3.4's send discipline, step by step): the dictation read; the live gate (a live engine
only: dictation.speech.client.live_gate); the WAV built from the stored segments in index order, each opened by its
own format through dictation.audio_store (never by the switch), and its length re-measured from its samples against
the uploads' total the server counted (`storage` when they differ: a browser's figure is never used), then stored and
the segment files removed after the WAV's row commits, `unavailable` while the recording's key cannot be had; under
100 ms `document`, over DICTATION_MAX_SECONDS `too_long`, nothing sent; the request built (pure); a succeeded run of
the same request reused, never resent; a readable rate (else `unavailable`) and the worst case from the samples; a
send slot taken without waiting; the run RESERVED before any send
(dictation.jobs.reserve_run: the ceiling, the reconcile rule and the holds, under the dictation's lock); then the
dictation's lock taken again, the dictation and the run read again, and `sending` written under it with the
`dictation.speech_sending` row (dictation.jobs.mark_sending, V1-D-22); ONE send; any exception after the send began is
an unknown outcome; the slot released; a fresh database connection; the outcome settled in one transaction
(dictation.jobs.settle: holds, the no_id row); the `dictation.speech_finished` row; on success the answer parsed (a
parse failure fails the stage `unreadable` while the run stays succeeded) and stored as the machine TranscriptVersion;
the vendor's duration more than 1,000 ms over ours marks the run (`duration_mismatch`).

A VISIT (dictation.visit) is transcribed by the same one job, in parts, one after another, each a run of its own under the
discipline above. A part is a take, or a stretch of a take that is longer than a quarter of an hour
(dictation.speech.audio.parts_of); it never joins two takes, and one under 100 ms is not sent. Its sound is read back from
the stored pieces, which stay as they are, and only one part's is held at a time. A part whose answer is stored is never
sent again, so Try again sends what is missing. An hour's visit is many sends, so each part asks the switch as the claim
did: switched off in between, the job goes back to the queue and goes on from there once it is on again. While the service
is busy a part is sent again by itself, twice (BUSY_WAITS). An answer that cannot be read, or a refusal of its sound,
fails the visit the first time; at the second (PART_TRIES) the part is passed over, a break in the transcript that says
how long it was. Any other failure of a part is the visit's; one with an unknown outcome is sent again by nobody but the
doctor (dictation.jobs.reserve_run). So is one that was answered and brought nothing: a job the worker died in before it
could say so ends with that when it is run again. An answer that covers over 1,000 ms less than was sent is kept, the rest
of the part is a break too, and its run is marked as a longer one's. The parts make one transcript: lines, each with its
voice (contract.lines_of), the voices numbered as they are first heard, a later part's going on where the part before
ended, for nothing here can say that two of them are one person. How many words only one of the service's two copies has,
its text or its list of words, stands beside them (`unplaced`). Nobody confirms a visit's words, so the transaction that
stores them queues what confirming queues for a dictation. Where nothing was said on any part it ends `nothing`, or
`document` where some of it was not written down.

THE STALE SWEEP (sites 3 and 4 of V1-D-22's no_id row; the coder's `_settle_in_flight` and mark_stale's orphans): a
running job no thread of this process runs, older than STALE_JOB_SECONDS (every one at the loop's first tick: one
worker process runs), has its runs settled - `sending` to `unknown` with its no_id row (a speech run), `reserved` to
`not_sent` - and its dictation, still in the stage's state, failed; but a transcribe job whose speech run already
SUCCEEDED (the answer paid for and stored, the transcript not yet) is queued again instead, and the stage reuses that
answer, never resending it (FAIL-6 of the review repair; the coder's MONEY-2 rule), and sends the parts of a visit that
are still missing. It is queued so until it was started STAGE_RUNS times, or a send of its own has an unknown outcome:
then it fails, and the doctor's Try again goes on from the same stored answers. A run left `sending` or `reserved`
older than STALE_RUNNING_SECONDS with no running job of its dictation started before it is settled the same way.

THE DRAIN (V1-D-22): only while DICTATION_VENDOR_DELETE is `delete`, and only for queue rows that name a transcription
id (never a no_id row) with no done row: one DELETE each, a few a tick; a confirming answer (200, 204, or 404: the
vendor holds no such transcript) writes the done row and a `dictation.vendor_copy_deleted` SecurityEvent in one
transaction; any other answer leaves the row for a later tick, and a 401 or 403 (a key that cannot delete) ends the
tick's drain. Under `hold` nothing is sent (F2's sweep events count the rows waiting).

LIVENESS (D-DB-19, scoped). Each tick catches and logs its own failure in fixed words, step by step, and the next tick
runs. A dictation thread or the loop that dies - an exception its own loop could not catch - stops ONLY the dictation
loop: the loop's own stop is set (every dictation thread ends after its current job and the loop ends), a kept log line
and a SecurityEvent `dictation.loop_stopped` (fixed words and the process id) are written, the worker's own stop is NOT
touched, so the coding threads go on, and Dictation's beat is left to go stale, so "Transcribing" can say processing is
paused. Recovery is a restart of the worker by hand.

Logs, audit rows and security events hold ids, counts, sha256 values and fixed words only: never a transcript's word,
a typed field, a file name or a key.
"""
from __future__ import annotations

import contextlib
import dataclasses
import logging
import os
import threading
import time
from datetime import timedelta

from django.conf import settings
from django.db import IntegrityError, close_old_connections, connection, transaction
from django.db.models import Case, OuterRef, Q, Subquery, Value, When
from django.utils import timezone

from studio import audit, file_crypto, legal_hold, security_events
from studio import jobs as house_jobs
from studio import models as house

from . import access, audio_store, handoff, jobs, sweeps, visit
from . import models as dm
from .agents import steps
from .speech import audio, client, contract, elevenlabs, pricing
# The live sender, loaded at the worker's start (DS-18), as run_worker loads the coder's: a release that cannot load it
# stops here, never at a dictation. The web never imports this module (tests/test_web_process.py).
from .speech import transport  # noqa: F401

log = logging.getLogger(__name__)

Job, Run = dm.DictationJob, dm.DictationRun
LOOP_BEAT = 'dictation'  # WorkerBeat.name of the dictation loop (studio.jobs.beat; 20 characters at most)
TICK_SECONDS = 30  # the loop's tick; its beat is read as paused after studio.jobs.WORKER_SILENT_SECONDS (120)
POLL_SECONDS = 1.0  # a dictation thread with nothing to claim looks again after this long
START_DELAY_SECONDS = 2.0  # the first pass waits this long, watching its stops: a worker that stops at once never starts
STALE_JOB_SECONDS = 900  # a running dictation job no thread of this process runs is taken for dead after this long
CLAIM_BATCH = 20  # queued jobs a claim looks at, oldest first
DRAIN_BATCH = 5  # vendor-copy deletes a tick sends at most
DONE_STATUSES = (200, 204, 404)
STOP_STATUSES = (401, 403)
REQUEUE_SECONDS = 2
STAGE_RUNS = 3  # a transcription the worker died in is started again by itself until it was started this often
BUSY_WAITS = (5, 15)  # seconds after which a busy part of a visit is sent again by itself, a new run each time
UNHEARD = (jobs.UNREADABLE, jobs.DOCUMENT)  # what counts against a part of a visit
PART_TRIES = 2  # so many of them, and the part is passed over
SLOT_KEY = 0x444354534C54  # 'DCTSLT': slot n is the advisory lock SLOT_KEY + n, apart from the coder's and maintenance's
CLOSED_JOB_ERROR = 'The practice was closed before this stage started; nothing was sent.'
UNEXPECTED_ERROR = 'The {kind} stage failed unexpectedly; the error was logged.'
ORPHANED_SENDING = ('The stage that sent this request ended without recording its outcome. The request may have reached '
                    'the vendor and been billed: it is recorded with an unknown outcome.')
ORPHANED_RESERVATION = 'Nothing was sent: the stage that reserved this request ended before sending it.'
IN_FLIGHT_SENDING = 'The worker stopped while the request was in flight.'
IN_FLIGHT_RESERVED = 'The worker stopped before sending.'


class StorageProblem(Exception):
    """The stored audio could not be read back unchanged, or does not match its uploads: the stage fails `storage`."""


class KeyAway(StorageProblem):
    """The recording can be neither opened nor stored now, for want of its key: the stage fails `unavailable`, for
    nothing is wrong with the recording, and it need not be recorded again."""


def _problem(error) -> StorageProblem:
    """What the store's refusal ends the stage with."""
    away = isinstance(error, file_crypto.KeyUnavailable) or getattr(error, 'reason', '') == 'no_key'
    return (KeyAway if away else StorageProblem)(audio_store.why(error))


def _no_recording(dictation, problem):
    """The stage's end where its recording cannot be opened or stored. The log says why: to the doctor, a key that is
    away reads as a speech service that is switched off does. A dictation discarded meanwhile took its files and their
    key with it: nothing is wrong, and nothing is told."""
    if not dm.Dictation.objects.filter(pk=dictation.pk).exists():
        raise jobs.StageCancelled('The dictation was discarded while it was transcribed.') from None
    log.error('dictation %s: its recording could not be opened or stored (%s)', dictation.pk, problem)
    _fail(dictation, jobs.UNAVAILABLE if isinstance(problem, KeyAway) else jobs.STORAGE)


# --- the jobs this process runs, never swept (studio/jobs.py `_live`) -------------------------------------------------

_LIVE: dict = {}
_LIVE_LOCK = threading.Lock()


@contextlib.contextmanager
def _live(job_id):
    with _LIVE_LOCK:
        _LIVE[job_id] = _LIVE.get(job_id, 0) + 1
    try:
        yield
    finally:
        with _LIVE_LOCK:
            left = _LIVE.get(job_id, 0) - 1
            if left > 0:
                _LIVE[job_id] = left
            else:
                _LIVE.pop(job_id, None)


def _live_ids() -> set:
    with _LIVE_LOCK:
        return set(_LIVE)


# --- send slots (studio/jobs.py `_take_slot`, `_release_slot`) ----------------------------------------------------------

_SENDS_LOCK = threading.Lock()
_sends_in_flight = 0


def _uncount_send():
    global _sends_in_flight
    with _SENDS_LOCK:
        _sends_in_flight = max(_sends_in_flight - 1, 0)


def _take_slot() -> int:
    """One of CONCURRENT_DICTATIONS send slots, taken without waiting (this process's count and a session advisory lock
    of SLOT_KEY + n); Requeue when none is free."""
    global _sends_in_flight
    limit = int(settings.CONCURRENT_DICTATIONS)
    with _SENDS_LOCK:
        if _sends_in_flight >= limit:
            raise jobs.Requeue('every dictation send slot is in use')
        _sends_in_flight += 1
    try:
        with connection.cursor() as cursor:
            for index in range(limit):
                cursor.execute('SELECT pg_try_advisory_lock(%s)', [SLOT_KEY + index])
                if cursor.fetchone()[0]:
                    return index
    except BaseException:
        _uncount_send()
        raise
    _uncount_send()
    raise jobs.Requeue('every dictation send slot is in use')


def _release_slot(index: int) -> bool:
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT pg_advisory_unlock(%s)', [SLOT_KEY + index])
            held = bool(cursor.fetchone()[0])
    except Exception:  # noqa: BLE001 - the session that held the lock ended, and the lock with it
        log.exception('dictation send slot %s could not be released', index)
        held = False
    finally:
        _uncount_send()
    return held


def _fresh_connection():
    """After a send of up to minutes, a broken or old connection is replaced before the outcome is written (never inside
    a transaction)."""
    if not connection.in_atomic_block:
        connection.close_if_unusable_or_obsolete()


def _close_connection():
    if not connection.in_atomic_block:
        connection.close()


# --- claims ---------------------------------------------------------------------------------------------------------------

def _membership(dictation):
    if dictation.author_id is None:
        return None
    return (house.Membership.objects.select_related('user', 'workspace')
            .filter(user_id=dictation.author_id, workspace_id=dictation.workspace_id).first())


def claim_next(now=None):
    """Claim the next claimable queued DictationJob (see the module), or None: a check or a correction of a note already
    written first, then the short reading of a kind of document, then the rest oldest first; one job of
    a dictation at a time, the switch and the closed-practice rule hold for every candidate alike. D640 (2): a closed
    practice's queued work is cancelled first, whatever its switch, so V2's switch filter never hides work from the
    closed-practice rule and the practice's disposal never waits on it."""
    now = now or timezone.now()
    with transaction.atomic():
        Job.objects.filter(state=Job.QUEUED, dictation__workspace__closed_at__isnull=False).update(
            state=Job.CANCELLED, error=CLOSED_JOB_ERROR, finished_at=now)  # D640 (2): before the switch filter
        # the verifier's V2 (round 5's D5FAIL-5): the queued work of a practice whose switch is off is never a candidate
        # - read through the switch's one reading (access.switch_rows) - so it never heads the batch and stalls every
        # practice's younger work; on_for still decides each claim below. Only the job rows are locked (of=self).
        switch = Subquery(access.switch_rows(OuterRef('dictation__workspace_id')).values('on')[:1])
        candidates = list(Job.objects.select_for_update(skip_locked=True, of=('self',)).filter(state=Job.QUEUED)
                          .annotate(switch_on=switch).filter(switch_on=True)
                          .order_by(Case(When(kind__in=(Job.CHECK_NOTE, Job.FIX_NOTE), then=Value(0)),
                                         When(kind=Job.PICK_TYPE, then=Value(1)), default=Value(2)),
                                    'created_at', 'id')
                          [:CLAIM_BATCH])
        for job in candidates:
            dictation = dm.Dictation.objects.select_for_update(skip_locked=True).filter(pk=job.dictation_id).first()
            if dictation is None:
                continue  # locked by another claim or stage, or being deleted: looked at again later
            if house.Workspace.objects.filter(pk=dictation.workspace_id, closed_at__isnull=False).exists():
                Job.objects.filter(pk=job.pk).update(state=Job.CANCELLED, error=CLOSED_JOB_ERROR, finished_at=now)
                continue
            if Job.objects.filter(dictation_id=dictation.pk, state=Job.RUNNING).exists():
                continue  # one job of a dictation at a time
            membership = _membership(dictation)
            if membership is None or not access.on_for(membership):
                continue  # the switch decides claims: the job stays queued
            Job.objects.filter(pk=job.pk).update(state=Job.RUNNING, started_at=now, attempts=job.attempts + 1)
            job.refresh_from_db()
            return job
    return None


def run_job(job, *, now=None):
    """Run one claimed job and record how it ended (only the worker's columns). A step of the agents ends its own job;
    what is recorded here is then the end of a job nothing else ended."""
    now = now or timezone.now()
    queued_again = False
    state, error, result = Job.SUCCEEDED, '', {}
    try:
        if job.kind == Job.TRANSCRIBE:
            result = stage_transcribe(job, now=now)
        elif job.kind in steps.STEPS:
            steps.run(job)
        else:  # another release's kind
            _abandon(job, jobs.FAILED_KIND)
            raise jobs.StageFailure(jobs.FAILED_KIND, 'This job names no dictation stage.')
    except jobs.Requeue as exc:
        state, result, queued_again = Job.QUEUED, {'requeued': str(exc)}, True
    except jobs.StageCancelled as exc:
        state, error = Job.CANCELLED, str(exc)
    except dm.Dictation.DoesNotExist:  # discarded between two of the stage's transactions, and this job with it
        state = Job.CANCELLED
    except jobs.StageFailure as exc:
        state = Job.UNKNOWN if exc.kind == jobs.UNKNOWN_KIND else Job.FAILED
        error, result = exc.text, {'failure_kind': exc.kind}
    except Exception as exc:  # noqa: BLE001 - logged; recorded with fixed words
        # the error's type only, never its message or traceback: a database error's message can carry the statement's
        # literals, the dictated words among them (ACC-2 of the review repair)
        log.error('dictation job %s failed unexpectedly (%s)', job.pk, type(exc).__name__)
        state, error = Job.FAILED, UNEXPECTED_ERROR.format(kind=job.kind)
        _abandon(job, jobs.FAILED_KIND)
    mine = Job.objects.filter(pk=job.pk, state=Job.RUNNING)  # only while the job is still this thread's to end
    if queued_again:
        mine.update(state=Job.QUEUED, started_at=None, attempts=max(job.attempts - 1, 0), result=result)
        time.sleep(REQUEUE_SECONDS)
    else:
        mine.update(state=state, error=error, result=result, finished_at=timezone.now())
    return state


def _abandon(job, kind):
    """The dictation of a job that ended without settling it, still in its stage's state: failed with ``kind``, or, of an
    agent's step, as that step without an answer leaves it."""
    if job.kind == Job.TRANSCRIBE:
        dm.Dictation.objects.filter(pk=job.dictation_id, state=dm.Dictation.TRANSCRIBING).update(
            state=dm.Dictation.FAILED, failure_kind=kind)
    elif job.kind in steps.STEPS:
        steps.abandon(job, kind)
    else:
        dm.Dictation.objects.filter(pk=job.dictation_id, state=dm.Dictation.WRITING).update(
            state=dm.Dictation.FAILED, failure_kind=kind)


# --- the transcription stage ----------------------------------------------------------------------------------------------

def _fail(dictation, kind):
    dm.Dictation.objects.filter(pk=dictation.pk).update(state=dm.Dictation.FAILED, failure_kind=kind[:30])
    raise jobs.StageFailure(kind, jobs.transcription_text(kind, visit.is_visit(dictation)))


def _digits(text):
    """A list of whole numbers from 'n,n,...' ('' is none), or None for any other shape."""
    if text in (None, ''):
        return []
    parts = str(text).split(',')
    if not all(part.isascii() and part.isdigit() for part in parts):
        return None
    return [int(part) for part in parts]


def take_starts_ms(dictation) -> tuple:
    """The starts, in the recording's milliseconds, of every take after the first (segments@1's press boundaries), from
    the segments' X-Dictation-Presses and -Prerolls (lane A stores them; read here as each take's press and applied
    pre-roll in samples, relative to its segment, the take starting at press minus pre-roll). Anything that does not
    read cleanly gives no boundary at all, never a guessed one."""
    starts, base = [], 0
    for size, presses, prerolls in (dm.AudioSegment.objects.filter(dictation_id=dictation.pk).order_by('index')
                                    .values_list('size', 'presses', 'prerolls')):
        pressed, rolled = _digits(presses), _digits(prerolls)
        if pressed is None or rolled is None or len(pressed) != len(rolled):
            return ()
        for press, preroll in zip(pressed, rolled):
            start = base + press - preroll
            if start < 0 or press > size // audio.BLOCK:
                return ()
            starts.append(start)
        base += size // audio.BLOCK
    if any(later < earlier for earlier, later in zip(starts, starts[1:])):
        return ()
    return tuple(sample * 1000 // audio.RATE for sample in starts[1:])


def _stored_wav(dictation, expected) -> tuple:
    """(the stored WAV's bytes, its WavInfo), holding ``expected`` bytes of sound; StorageProblem otherwise."""
    try:
        data = audio_store.read_wav(dictation, dictation.wav_name, dictation.wav_sha256)
        info = audio.read_wav(data)
    except (audio_store.StoreRefused, audio.AudioRefused, OSError) as exc:
        raise _problem(exc) from None
    if info.data_bytes != expected:
        raise StorageProblem('the stored WAV does not hold the uploads\' total')
    return bytes(data), info


def _stored_piece(dictation, segment) -> bytes:
    """A stored segment's bytes, its digest and its size checked; StorageProblem otherwise."""
    try:
        data = audio_store.read_segment(dictation, segment.stored_name, segment.sha256)
    except (audio_store.StoreRefused, OSError) as exc:
        raise _problem(exc) from None
    if len(data) != segment.size:
        raise StorageProblem('a segment does not hold its recorded size')
    return bytes(data)


def _the_wav(dictation, *, now):
    """(the WAV's bytes, its WavInfo): the stored WAV, or the WAV built now from the stored segments, stored, and the
    segment files removed after its row commits (see the module). StorageProblem when anything does not match."""
    segments = list(dm.AudioSegment.objects.filter(dictation_id=dictation.pk).order_by('index'))
    expected = sum(segment.size for segment in segments)  # the uploads' total, as the server counted each upload
    if not segments:
        raise StorageProblem('the dictation has no segment')
    if dictation.wav_name:
        return _stored_wav(dictation, expected)
    if any(segment.removed_at is not None for segment in segments):
        raise StorageProblem('a segment file was removed and no WAV is stored')
    parts = [(segment.index, _stored_piece(dictation, segment)) for segment in segments]
    try:
        wav = audio.build_wav(parts)
        info = audio.read_wav(wav)
    except audio.AudioRefused as exc:
        raise StorageProblem(type(exc).__name__) from None
    if info.data_bytes != expected:
        raise StorageProblem('the WAV does not hold the uploads\' total')
    built_meanwhile = False
    with transaction.atomic():
        locked = jobs._locked(dictation.pk)
        if locked.wav_name:
            built_meanwhile = True
        else:
            try:
                stored = audio_store.store_wav(locked, wav)
            except (audio_store.StoreRefused, file_crypto.FileCryptoError, OSError) as exc:
                raise _problem(exc) from None
            if stored.sha256 != contract.sha256_hex(wav) or stored.size != len(wav):
                raise StorageProblem('the stored WAV does not read back as written')
            dm.Dictation.objects.filter(pk=locked.pk).update(wav_name=stored.name, wav_sha256=stored.sha256,
                                                             wav_size=stored.size, audio_ms=info.duration_ms)
    dictation.refresh_from_db()
    if built_meanwhile:
        return _the_wav(dictation, now=now)
    for segment in segments:  # the WAV's row has committed: only now the segment files go (their rows stay)
        try:
            audio_store.remove_file(dictation, segment.stored_name)
        except Exception as exc:  # noqa: BLE001 - logged by type; its row names it still, so no orphan sweep takes it
            log.warning('a segment file of dictation %s could not be removed (%s): it goes with the dictation\'s audio',
                        dictation.pk, type(exc).__name__)
            continue
        dm.AudioSegment.objects.filter(pk=segment.pk).update(removed_at=now)
    return wav, info


def _reused(dictation, request):
    return (Run.objects.filter(dictation_id=dictation.pk, purpose=Run.TRANSCRIBE, state=Run.SUCCEEDED,
                               request_sha256=request.sha256).order_by('created_at').first())


def _may_send(dictation, engine, requester):
    """The stage ended where nothing of ``dictation`` may be sent now: its practice closed, speech off, or the live gate's
    refusal; for a visit also Dictation switched off, until it is on again."""
    if house.Workspace.objects.filter(pk=dictation.workspace_id, closed_at__isnull=False).exists() or engine is None:
        _fail(dictation, jobs.UNAVAILABLE)
    if engine.calls_vendor and client.live_gate(dictation, requester):
        log.info('dictation %s: the live gate refused the send', dictation.pk)
        _fail(dictation, jobs.UNAVAILABLE)
    if visit.is_visit(dictation) and not access.on_for(_membership(dictation)):
        raise jobs.Requeue('Dictation is switched off for its doctor')


def stage_transcribe(job, *, now):
    """Transcribe the job's dictation, or its visit (see the module). Returns the job's result (ids and flags), or raises
    a stage end of dictation.jobs."""
    dictation = dm.Dictation.objects.filter(pk=job.dictation_id).first()
    if dictation is None:
        raise jobs.StageCancelled('The dictation was discarded before it was transcribed; nothing was sent.')
    if dm.TranscriptVersion.objects.filter(dictation_id=dictation.pk, kind=dm.TranscriptVersion.MACHINE).exists():
        return {'skipped': 'the dictation already has its machine transcript'}
    engine = client.engine()
    requester = job.requested_by if job.requested_by_id else dictation.author
    _may_send(dictation, engine, requester)
    if visit.is_visit(dictation):
        try:
            return _transcribe_visit(job, dictation, engine, requester, now=now)
        except (StorageProblem, audio.AudioRefused) as problem:
            _no_recording(dictation, problem)
    try:
        wav, info = _the_wav(dictation, now=now)
    except jobs.DictationGone:
        raise jobs.StageCancelled('The dictation was discarded before it was transcribed; nothing was sent.') from None
    except StorageProblem as problem:
        _no_recording(dictation, problem)
    if info.frames < audio.MIN_FRAMES:
        _fail(dictation, jobs.DOCUMENT)
    if info.frames > int(settings.DICTATION_MAX_SECONDS) * audio.RATE:
        _fail(dictation, jobs.TOO_LONG)
    recording = elevenlabs.audio_of(wav)
    try:
        request = elevenlabs.build(recording)
    except elevenlabs.EngineRefused:
        _fail(dictation, jobs.UNAVAILABLE)
    run, reused = _reused(dictation, request), True
    if run is None:
        run, reused = _send(job, dictation, engine, request, recording, requester, now=now), False
    return _transcribed(dictation, run, recording, reused=reused)


def _send(job, dictation, engine, request, recording, requester, *, now):
    """The one send of ``request`` under the discipline (see the module); the settled run."""
    rate = None
    if engine.bills:
        try:
            rate = pricing.rate_for(elevenlabs.MODEL, now=now)
        except pricing.RateUnavailable:
            _fail(dictation, jobs.UNAVAILABLE)
        worst, basis = pricing.worst_case_units(recording.whole_seconds, rate), pricing.basis_line(
            rate, recording.whole_seconds)
    else:
        worst, basis = 0, 'nothing billed: the transport calls no vendor (fake or replay)'
    slot = _take_slot()
    try:
        try:
            run = jobs.reserve_run(
                dictation, Run.TRANSCRIBE, worst, job=job, requested_by=requester, request_sha256=request.sha256,
                request_body=request.stored, audio_sha256=recording.sha256, requested_model=request.model,
                adapter_version=elevenlabs.ADAPTER_VERSION,
                authorization_ref=settings.SPEECH_AUTHORIZATION_REF if engine.calls_vendor else '',
                worst_case_basis=basis)
        except jobs.DictationGone:
            raise jobs.StageCancelled('The dictation was discarded before it was sent; nothing was sent.') from None
        except jobs.SendRefused as exc:
            _fail(dictation, exc.kind)
        try:
            # sent: a vendor is called (live), or a test's billing fake stands for one; the fake and a replay bill nothing
            run = jobs.mark_sending(run, sent=bool(engine.calls_vendor or engine.bills), event='dictation.speech_sending',
                                    audio_sha256=recording.sha256, request_sha256=request.sha256,
                                    duration_ms=recording.duration_ms, engine=elevenlabs.MODEL)
        except jobs.DictationGone:
            raise jobs.StageCancelled('The dictation was discarded before it was sent; nothing was sent.') from None
        try:
            answer = engine.send(request)
        except Exception as exc:  # noqa: BLE001 - an engine that raised may have sent: its outcome is unknown
            log.warning('the speech engine raised while sending dictation run %s (%s); its outcome is unknown',
                        run.pk, type(exc).__name__)
            answer = contract.Answer(sent=True, failure=contract.RAISED,
                                     error=f'{type(exc).__name__}: the request may have reached the vendor; its '
                                           'outcome is not known.')
    finally:
        _release_slot(slot)
    _fresh_connection()
    outcome = elevenlabs.read(answer)
    seconds = outcome.usage.get('audio_duration_secs') if outcome.usage else None
    if rate is not None and seconds is not None:
        outcome = dataclasses.replace(outcome, cost_units=pricing.cost_units(seconds, rate))
    run = jobs.settle(run, outcome)
    try:
        workspace = house.Workspace.objects.get(pk=dictation.workspace_id)
        billed = pricing.billed_seconds(seconds) if seconds is not None else None
        audit.record(workspace, 'dictation.speech_finished', run=str(run.pk), dictation=str(dictation.pk),
                     state=run.state, http_status=run.http_status, latency_ms=run.latency_ms,
                     billed_ms=billed * 1000 if billed is not None else None,
                     vendor_duration_ms=elevenlabs._ms(seconds) if seconds is not None else None)
    except Exception:  # noqa: BLE001 - logged; the run's row holds the outcome
        log.exception('the speech_finished record of dictation run %s could not be written', run.pk)
    if run.dictation_id != dictation.pk:
        raise jobs.StageCancelled('The dictation was discarded while it was sent; its answer was not kept.')
    return run


def _why(run) -> str:
    """The failure kind of ``run``, which brought no answer."""
    # a run still sending (its outcome and the fallback both failed to record; the stale sweep settles it later)
    # may have reached the vendor: to the doctor it is unknown, never "did not finish"
    return run.outcome if run.outcome in jobs.FAILURE_KINDS else {
        Run.UNKNOWN: jobs.UNKNOWN_KIND, Run.SENDING: jobs.UNKNOWN_KIND, Run.RESERVED: jobs.UNKNOWN_KIND,
        Run.NOT_SENT: jobs.UNAVAILABLE}.get(run.state, jobs.FAILED_KIND)


def _mark_length(run, parsed, recording, *, shorter=False):
    """``run`` marked where its answer says that it covers over a second more than was sent; ``shorter``: or less."""
    said, sent = parsed.vendor_duration_ms, recording.duration_ms
    if said is not None and (said > sent + 1000 or (shorter and said < sent - 1000)):
        Run.objects.filter(pk=run.pk).update(duration_mismatch=True)


def _transcribed(dictation, run, recording, *, reused):
    """The stage's end from its settled run: a failure kind, or the machine transcript stored and the dictation
    transcribed."""
    if run.state != Run.SUCCEEDED:
        _fail(dictation, _why(run))
    try:
        parsed = elevenlabs.transcript(bytes(run.response_bytes or b''), duration_ms=recording.duration_ms,
                                       boundaries_ms=take_starts_ms(dictation))
    except elevenlabs.Unreadable:
        log.info('dictation run %s: the answer was not readable', run.pk)
        _fail(dictation, jobs.UNREADABLE)
    _mark_length(run, parsed, recording)
    stored = parsed.stored()
    with transaction.atomic():
        locked = dm.Dictation.objects.select_for_update().filter(pk=dictation.pk).first()
        if locked is None:
            raise jobs.StageCancelled('The dictation was discarded while it was transcribed.')
        if dm.TranscriptVersion.objects.filter(dictation_id=locked.pk, kind=dm.TranscriptVersion.MACHINE).exists():
            return {'skipped': 'the dictation already has its machine transcript', 'run': str(run.pk)}
        version = dm.TranscriptVersion.objects.create(
            dictation=locked, kind=dm.TranscriptVersion.MACHINE, run=run, text=parsed.text, words=stored['words'],
            segments=stored['segments'], sha256=parsed.sha256(), counts=parsed.counts())
        dm.Dictation.objects.filter(pk=locked.pk).update(state=dm.Dictation.TRANSCRIBED, failure_kind='')
    return {'run': str(run.pk), 'transcript': version.pk, 'reused': reused}


# --- a visit, part after part (see the module) ----------------------------------------------------------------------------

def _sound_of(dictation, segments):
    """How a visit's sound is read: read(first, last) gives what lies between two frames of the whole recording, piece by
    piece, from the stored pieces, or from the one WAV that an earlier release made of them."""
    if dictation.wav_name:
        wav, _ = _stored_wav(dictation, sum(segment.size for segment in segments))
        sound = memoryview(wav)[audio.HEADER_BYTES:]
        return lambda first, last: [sound[first * audio.BLOCK:last * audio.BLOCK]]

    def read(first, last):
        begin = 0
        for segment in segments:
            end = begin + audio.frames_of(segment.size)
            if begin < last and first < end:
                piece = memoryview(_stored_piece(dictation, segment))
                yield piece[max(first - begin, 0) * audio.BLOCK:(last - begin) * audio.BLOCK]
            begin = end
    return read


def _parts(dictation) -> tuple:
    """(read, the parts it is sent in: [(first frame, last frame, the gap before it or ''), ...]) of a visit. A take begins
    at a piece with a press at its start, or with a gap before it: how long nothing was recorded is never left untold. A
    part without a sound stands after the last one where the recording broke off."""
    segments = list(dm.AudioSegment.objects.filter(dictation_id=dictation.pk).order_by('index'))
    if [segment.index for segment in segments] != list(range(1, dictation.segment_count + 1)):
        raise StorageProblem('the pieces of the visit are not those it was finished with')
    read, takes, end = _sound_of(dictation, segments), [], 0
    for segment in segments:
        if segment.presses == '0' or segment.gap or not takes:
            takes.append((end, segment.gap))
        end += audio.frames_of(segment.size)
    parts = [(first, last, '' if number else gap)
             for (begin, gap), stop in zip(takes, [begin for begin, _ in takes[1:]] + [end])
             for number, (first, last) in enumerate(audio.parts_of(begin, stop, read))]
    if visit.broke_off(dictation, segments):
        parts.append((end, end, f'{visit.LOST}:0'))
    return read, parts


def _heard(run, recording) -> tuple:
    """(what ``run`` heard on a part of a visit, ''), or (None, why there is nothing to read)."""
    if run.state != Run.SUCCEEDED:
        return None, _why(run)
    try:
        parsed = elevenlabs.transcript(bytes(run.response_bytes or b''), duration_ms=recording.duration_ms, visit=True)
    except elevenlabs.Unreadable:
        log.info('dictation run %s: the answer was not readable', run.pk)
        return None, jobs.UNREADABLE
    _mark_length(run, parsed, recording, shorter=True)
    if parsed.unplaced:
        log.info('dictation run %s: %d words stand only in its text or only in its list', run.pk, parsed.unplaced)
    return parsed, ''


def _part_heard(job, dictation, engine, requester, sound, *, now):
    """What was heard on the part of a visit whose ``sound`` this is: its stored answer, or that of its send now; None for
    a part passed over. The part's sound is let go when this returns, before the next is read."""
    recording = elevenlabs.audio_of(audio.wav_of(sound))
    try:
        request = elevenlabs.build(recording, contract.Options(voices=True))
    except elevenlabs.EngineRefused:
        _fail(dictation, jobs.UNAVAILABLE)
    against, ended = 0, ''
    for run in Run.objects.filter(dictation_id=dictation.pk, purpose=Run.TRANSCRIBE,
                                  request_sha256=request.sha256).order_by('-created_at'):
        heard, why = _heard(run, recording)
        if heard is not None:
            return heard
        against += why in UNHEARD
        if run.job_id == job.pk and run.state in (Run.SUCCEEDED, Run.FAILED) and why != jobs.BUSY:
            ended = why
    if against >= PART_TRIES:
        return None
    if ended:  # this very job was answered so; the worker died before it could say it
        _fail(dictation, ended)
    for wait in (*BUSY_WAITS, None):
        _may_send(dictation, engine, requester)
        heard, why = _heard(_send(job, dictation, engine, request, recording, requester, now=now), recording)
        if heard is not None:
            return heard
        if why != jobs.BUSY or wait is None:
            break
        time.sleep(wait)
    if against + (why in UNHEARD) < PART_TRIES:
        _fail(dictation, why)
    return None


def _transcribe_visit(job, dictation, engine, requester, *, now):
    """The stage of a visit: every part heard, one after another, and the one transcript of them stored with the job of
    the agents' next step."""
    read, parts = _parts(dictation)
    text, lines, breaks, voices, sent, unplaced = '', [], [], 0, 0, 0
    for first, last, gap in parts:
        at = audio.duration_ms(first)
        here = {'after': len(lines), 'at_ms': at}
        if gap:
            why, _, seconds = gap.partition(':')
            breaks.append({**here, 'why': why, 'seconds': int(seconds)})
        if last - first < audio.MIN_FRAMES:
            continue
        sent += 1
        heard = _part_heard(job, dictation, engine, requester, read(first, last), now=now)
        if heard is None:
            breaks.append({**here, 'why': visit.UNREAD, 'seconds': audio.whole_seconds(last - first)})
            continue
        said, begin, numbers = contract.lines_of(heard.text, heard.words), len(text) + 1 if text else 0, {}
        for line, voice in said:
            if voice is not None:
                numbers.setdefault(voice, voices + len(numbers) + 1)
            lines.append({'label': f'S{len(lines) + 1}', 'char_start': begin + line.char_start,
                          'char_end': begin + line.char_end, 'voice': numbers.get(voice),
                          'start_ms': None if line.start_ms is None else at + line.start_ms,
                          'end_ms': None if line.end_ms is None else at + line.end_ms})
        voices += len(numbers)
        unplaced += heard.unplaced
        if said:
            text = f'{text}\n{heard.text}' if text else heard.text
        if heard.vendor_duration_ms is not None:  # where the answer ends, or its last word if that is later
            ends = max(heard.vendor_duration_ms, 0, *(word.end_ms or 0 for word in heard.words))
            if ends < audio.duration_ms(last - first) - 1000:
                breaks.append({'after': len(lines), 'at_ms': at + ends, 'why': visit.UNREAD,
                               'seconds': audio.whole_seconds(last - first - ends * audio.RATE // 1000)})
    if not lines:
        _fail(dictation, jobs.DOCUMENT if any(one['why'] == visit.UNREAD for one in breaks) else jobs.NOTHING)
    with transaction.atomic():
        locked = dm.Dictation.objects.select_for_update().filter(pk=dictation.pk).first()
        if locked is None:
            raise jobs.StageCancelled('The visit was discarded while it was written down.')
        if dm.TranscriptVersion.objects.filter(dictation_id=locked.pk, kind=dm.TranscriptVersion.MACHINE).exists():
            return {'skipped': 'the dictation already has its machine transcript'}
        version = dm.TranscriptVersion.objects.create(
            dictation=locked, **visit.transcript_row(text, lines, breaks, parts=sent, unplaced=unplaced))
        Job.objects.create(dictation=locked, kind=Job.WRITE_NOTE if locked.template_id else Job.PICK_TYPE,
                           requested_by_id=locked.author_id)
        dm.Dictation.objects.filter(pk=locked.pk).update(state=dm.Dictation.WRITING, failure_kind='',
                                                         last_change_at=timezone.now())
    return {'transcript': version.pk, 'parts': sent}


# --- the stale sweep (V1-D-22's sites 3 and 4) ------------------------------------------------------------------------

def _settle_in_flight(runs, *, now) -> int:
    """Site 3 (the coder's `_settle_in_flight`): of ``runs`` (a queryset), one still sending becomes `unknown` with,
    for a speech run, its no_id row; one reserved becomes `not_sent` (nothing of it was sent: the mark is written before
    any network traffic). Returns how many were sending. In the caller's transaction."""
    sending = list(runs.filter(state=Run.SENDING))
    for run in sending:
        changed = Run.objects.filter(pk=run.pk, state=Run.SENDING).update(
            state=Run.UNKNOWN, outcome=jobs.UNKNOWN_KIND, error=IN_FLIGHT_SENDING, finished_at=now)
        if changed and jobs.leaves_unnamed_copy(run.purpose, Run.UNKNOWN, None):
            jobs.write_no_id(run)
    runs.filter(state=Run.RESERVED).update(state=Run.NOT_SENT, outcome=Run.NOT_SENT, error=IN_FLIGHT_RESERVED,
                                           finished_at=now)
    return len(sending)


def _paid_answer_waits(job) -> bool:
    """A transcribe job whose dictation is still transcribing with no machine transcript, while a succeeded speech run
    of it holds the vendor's answer (FAIL-6). Not one that has died so STAGE_RUNS times, nor one with a send whose
    outcome is unknown: run again, it would send that part of a visit again."""
    return (job.kind == Job.TRANSCRIBE and job.attempts < STAGE_RUNS
            and not Run.objects.filter(job_id=job.pk, state=Run.UNKNOWN).exists()
            and dm.Dictation.objects.filter(pk=job.dictation_id, state=dm.Dictation.TRANSCRIBING).exists()
            and not dm.TranscriptVersion.objects.filter(dictation_id=job.dictation_id,
                                                        kind=dm.TranscriptVersion.MACHINE).exists()
            and Run.objects.filter(dictation_id=job.dictation_id, purpose=Run.TRANSCRIBE,
                                   state=Run.SUCCEEDED).exists())


def mark_stale(*, now=None, startup=False) -> dict:
    """Settle the jobs and runs a dead thread or process left (see the module); counts only."""
    now = now or timezone.now()
    live = _live_ids()
    swept = orphans = 0
    for job in Job.objects.filter(state=Job.RUNNING).order_by('started_at', 'id'):
        if job.pk in live:
            continue
        if not startup and (job.started_at is None
                            or job.started_at >= now - timedelta(seconds=STALE_JOB_SECONDS)):
            continue
        with transaction.atomic():
            # the dictation first, as a Discard locks it: neither ever waits for what the other holds
            if dm.Dictation.objects.select_for_update().filter(pk=job.dictation_id).first() is None:
                continue  # discarded since the jobs were read: its job went too, or is read on the stand-in next time
            since = job.started_at or now
            runs = Run.objects.filter(Q(job_id=job.pk) | Q(job__isnull=True, dictation_id=job.dictation_id,
                                                         state__in=(Run.RESERVED, Run.SENDING), created_at__gte=since))
            sending = _settle_in_flight(runs, now=now)
            if not sending and _paid_answer_waits(job):
                # FAIL-6 (the review repair): the stage died after its send succeeded and was settled, before the
                # transcript was stored - the paid answer is reused by the job run again (stage_transcribe's _reused),
                # never resent and never failed (the coder's MONEY-2 rule: a stage whose sends succeeded is resumed)
                if Job.objects.filter(pk=job.pk, state=Job.RUNNING).update(state=Job.QUEUED, started_at=None,
                                                                         beat_at=None):
                    swept += 1
                continue
            changed = Job.objects.filter(pk=job.pk, state=Job.RUNNING).update(
                state=Job.UNKNOWN if sending else Job.FAILED, finished_at=now,
                error=('The worker stopped while this stage was sending.' if sending else
                       'The worker stopped while this stage was running; try again.'))
            if changed:
                _abandon(job, jobs.UNKNOWN_KIND if sending else jobs.FAILED_KIND)
                swept += 1
    cutoff = now - timedelta(seconds=int(settings.STALE_RUNNING_SECONDS))
    for found, settled, message in ((Run.SENDING, Run.UNKNOWN, ORPHANED_SENDING),
                                    (Run.RESERVED, Run.NOT_SENT, ORPHANED_RESERVATION)):
        for run in Run.objects.filter(state=found, created_at__lt=cutoff).order_by('created_at'):
            if run.job_id is not None and run.job_id in live:
                continue
            if Job.objects.filter(dictation_id=run.dictation_id, state=Job.RUNNING,
                                  started_at__lte=run.created_at).exists():
                continue
            with transaction.atomic():
                changed = Run.objects.filter(pk=run.pk, state=found).update(
                    state=settled, error=message, finished_at=now,
                    outcome=jobs.UNKNOWN_KIND if settled == Run.UNKNOWN else Run.NOT_SENT)
                if changed and found == Run.SENDING and jobs.leaves_unnamed_copy(run.purpose, Run.UNKNOWN, None):
                    jobs.write_no_id(run)  # site 4: mark_stale's orphans
            orphans += 1 if changed else 0
    return {'jobs': swept, 'orphans': orphans}


# --- the vendor-copy drain (V1-D-22) ----------------------------------------------------------------------------------------

def drain_vendor_copies(engine, *, now=None, limit=DRAIN_BATCH, between=None) -> dict:
    """One tick's drain (see the module): counts only."""
    if settings.DICTATION_VENDOR_DELETE != 'delete':
        return {'mode': 'hold', 'sent': 0, 'done': 0}
    if engine is None or not getattr(engine, 'can_delete', False):
        return {'mode': 'delete', 'sent': 0, 'done': 0}
    rows = list(dm.VendorCopyDeletion.objects.filter(account=Run.ELEVENLABS, no_id=False, done__isnull=True)
                .exclude(transcription_id='').exclude(workspace_id__in=legal_hold.practices()).order_by('id')[:limit])
    sent = done = 0
    for row in rows:
        if legal_hold.is_held(row.workspace_id):  # set since the rows were read: each request may take its whole timeout
            continue
        try:
            request = elevenlabs.delete_request(row.transcription_id)
        except elevenlabs.EngineRefused:
            log.warning('vendor copy queue row %s names no readable id; it is skipped', row.pk)
            continue
        answer = engine.delete(request)
        if answer.failure != contract.NOT_SENT and answer.sent:
            sent += 1
        status = answer.status if not answer.failure else None
        if status in DONE_STATUSES:
            try:
                with transaction.atomic():
                    dm.VendorCopyDeletionDone.objects.create(queue=row, http_status=status)
                    security_events.record('dictation.vendor_copy_deleted', workspace_id=row.workspace_id,
                                           queue=row.pk, run=row.run_id, http_status=status)
                done += 1
            except IntegrityError:
                pass  # its done row was written by another pass
        else:
            log.info('the vendor copy delete of queue row %s answered %s; it is tried again at a later tick', row.pk,
                     status if status is not None else answer.failure or 'nothing')
            if status in STOP_STATUSES:
                break
        if between is not None:
            between()
    return {'mode': 'delete', 'sent': sent, 'done': done}


# --- the tick, the loop and liveness (D-DB-19) ---------------------------------------------------------------------------

def tick(now, *, claims=True, startup=False, should_stop=None, engine=None, between=None) -> dict:
    """One pass at ``now`` (see the module); each step's failure is logged in fixed words and the next step runs."""
    counts = {}
    steps = (('sweeps', lambda: sweeps.run(now)),
             ('stale', lambda: mark_stale(now=now, startup=startup)),
             # FAIL-1: the signed notes whose coding waited for the practice's uploads (dictation.handoff)
             ('handoffs', lambda: handoff.hand_off_waiting(now)),
             ('drain', lambda: drain_vendor_copies(engine if engine is not None else client.engine(), now=now,
                                                   between=between)))
    for name, step in steps:
        try:
            counts[name] = step()
        except Exception:  # noqa: BLE001 - logged; the next tick runs it again
            log.exception('the dictation %s step failed; the next tick runs it again', name)
            _close_connection()
    if claims:
        ran = 0
        while not (should_stop is not None and should_stop()):
            try:
                job = claim_next(now)
            except Exception:  # noqa: BLE001 - logged; the next tick claims again
                log.exception('the dictation claims step failed; the next tick runs it again')
                _close_connection()
                break
            if job is None:
                break
            with _live(job.pk):
                ended = run_job(job, now=now)
            ran += 1
            if ended == Job.QUEUED:
                break  # no send slot was free: the job waits for a later pass
        counts['jobs'] = ran
    return counts


class Started(list):
    """The threads run_worker joins, and the dictation loop's own stop (``stop``), which a dying dictation thread or loop
    sets (D-DB-19)."""
    stop: threading.Event


def _is_set(flag) -> bool:
    if flag is None:
        return False
    if hasattr(flag, 'is_set'):
        return flag.is_set()
    return bool(flag())


def _wait(seconds: float, should_stop) -> bool:
    """Sleep ``seconds`` in tenths, watching ``should_stop``; True when told to stop."""
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if should_stop():
            return True
        time.sleep(min(0.1, max(deadline - time.monotonic(), 0)))
    return should_stop()


def _stopped(dictation_stop, where: str):
    """A dictation thread or the loop died (D-DB-19): the dictation loop's own stop set - never the worker's -, a kept
    log line, and a SecurityEvent of fixed words and the process id."""
    dictation_stop.set()
    try:
        log.critical('the dictation loop stopped: its %s died; restart the worker by hand', where)
    except Exception:  # noqa: BLE001 - the security event below is the record
        pass
    try:
        security_events.record('dictation.loop_stopped', where=where, pid=os.getpid())
    except Exception:  # noqa: BLE001 - logged; the stale beat still says processing is paused
        log.exception('the dictation loop stop could not be recorded')


def _loop(should_stop, dictation_stop, tick_seconds, start_delay, ready):
    try:
        if _wait(start_delay, should_stop):
            return
        first = True
        while not should_stop():
            close_old_connections()
            house_jobs.beat(name=LOOP_BEAT)
            try:
                tick(timezone.now(), claims=False, startup=first, between=lambda: house_jobs.beat(name=LOOP_BEAT))
            except Exception:  # noqa: BLE001 - logged; the next tick runs
                log.exception('the dictation tick failed; the next tick runs')
                _close_connection()
            first = False
            ready.set()  # the startup sweep has run (or failed and been logged): the dictation threads may claim
            house_jobs.beat(name=LOOP_BEAT)
            if _wait(tick_seconds, should_stop):
                break
    except BaseException:  # noqa: BLE001 - the loop itself died: only the dictation loop stops (D-DB-19)
        _stopped(dictation_stop, 'loop')
    finally:
        connection.close()


def _job_thread(should_stop, dictation_stop, poll_seconds, start_delay, ready):
    try:
        if _wait(start_delay, should_stop):
            return
        # no claim before the loop's first tick has run the startup sweep: that sweep settles every running job no thread
        # of this process runs, and a job claimed but not yet marked live would be taken for a dead one
        while not ready.is_set():
            if _wait(0.05, should_stop):
                return
        while not should_stop():
            try:
                close_old_connections()
                job = claim_next()
                if job is None:
                    _wait(poll_seconds, should_stop)
                    continue
                with _live(job.pk):
                    run_job(job)
            except Exception:  # noqa: BLE001 - logged; the thread goes on with a new connection
                log.exception('a dictation thread met an unexpected error')
                _close_connection()
                _wait(poll_seconds, should_stop)
    except BaseException:  # noqa: BLE001 - the thread itself died: only the dictation loop stops (D-DB-19)
        _stopped(dictation_stop, 'thread')
    finally:
        connection.close()


def start(stopping, *, done=None, threads=None, tick_seconds=None, poll_seconds=None, start_delay=None) -> Started:
    """Start the dictation loop (see the module); ``stopping`` is the worker's stop event (or a callable), ``done`` an
    event run_worker sets when its own loop has returned. Returns the threads to join, with ``.stop``."""
    dictation_stop = threading.Event()
    ready = threading.Event()  # set by the loop once its first tick (the startup sweep) has run

    def should_stop():
        return _is_set(stopping) or _is_set(done) or dictation_stop.is_set()
    count = max(1, int(threads or settings.CONCURRENT_DICTATIONS))
    delay = START_DELAY_SECONDS if start_delay is None else start_delay
    started = Started([threading.Thread(target=_loop, name='cpt-studio-dictation-loop',
                                        args=(should_stop, dictation_stop,
                                              TICK_SECONDS if tick_seconds is None else tick_seconds, delay, ready))])
    started.extend(threading.Thread(target=_job_thread, name=f'cpt-studio-dictation-{index}',
                                    args=(should_stop, dictation_stop,
                                          POLL_SECONDS if poll_seconds is None else poll_seconds, delay, ready))
                   for index in range(count))
    started.stop = dictation_stop
    for thread in started:
        thread.start()
    log.info('the dictation loop started (%d dictation threads)', count)
    return started


def drain(should_stop, *, now=None) -> dict:
    """run_worker --once: one tick with its claims, in this thread, until no dictation job is claimable (nothing when
    the worker was already told to stop)."""
    stop = should_stop if callable(should_stop) else (lambda: _is_set(should_stop))
    if stop():
        return {}
    house_jobs.beat(name=LOOP_BEAT)
    return tick(now or timezone.now(), claims=True, should_stop=stop)
