"""The bulk upload (owner's request of 2026-12-02; the lead's design, STATE.md 2026-12-02T06:55Z): a practice's member
uploads many PDFs at once, and each file's date of service is read BEFORE it is coded - the date picks the code-set
release - by agents, so that a batch of a hundred needs no person for its dates (the owner's decision D566 of
2026-12-03: "if a person uplaod like 100 files how could he or she apply all the dates i want all being autoamted with
agents").

Every file is an ordinary upload: POST /api/encounters with the batch's id (studio.api.encounters), through every rule
of the one-file upload - an owner's or reviewer's, the synthetic attestation, a PDF at most MAX_UPLOAD_BYTES whose name
and first bytes agree, the practice open, the attempt's key, and billing's admission and billable row
(studio.intake.create_encounter: under enforce a refused upload stores nothing, and the page stops the batch there and
names every file not uploaded). What differs is its first step: it is made without a coding round, in state READING,
with a date job (DATE_JOB) in place of round 1's code job, and its insurance as the batch gave it ("the same for all",
or per file; 'unknown' for not sure).

The worker's date stage (stage_date, studio.jobs.STAGES; the rule is studio.dates', the owner's D566, D567 and D568):
three reads by Fable, the coder's own model, through the coder's own provider path and request shape - A, the text read
(its quote checked against the PDF's own text); B, the page read (the same PDF as a person sees it printed: what the
text leaves out); C, the referee, only when A and B do not settle it - each under studio.jobs' send discipline (a
member's Stop, a standing hold, the document's spending ceiling from the API's token count with the count's own audit
row first, a provider slot, the run reserved before any network I/O), each a ProviderRun of its own purpose
(dates.PURPOSES), counted on the console's Spending page, audited and never sent twice. The date settles with no person
when A and B agree on a plausible date B names this encounter's (source AGREED), or when C is sure of a plausible date A
or B gave (source REFEREE); else the document waits in NEEDS_DATE for a person's one click (confirm): C's pick
prefilled, A's and B's beside it, a typed date always, Leave out.
Settling writes Encounter.user_values' service_date (the upload's own key: every round's context reads it) and
DATE_READ_KEY (where it came from: the source, the reads that agreed, the words that state the date, never shown to
anyone but the practice), then starts round 1 (trigger upload) inside billing.restart_guard - the account first, then
the document - so a document billing would refuse to start waits with its date found, for the person. A settled date
is corrected later on its document (release 3's date correction, a free later round under billing: R4-2).

The batch (the lead's ruling D555, X1 and X3; the owner's default of 2026-12-03 for its limit; REFUTE-2's K1 and
P-PERSON): a batch is bound to the practice it was started in and to the person who started it - each file names the
practice, and is stored there under the member's active membership of it, as an owner or a reviewer, or refused
(studio.api._batch_membership; intake reads that membership again under its row lock), never in another practice, and
never into another person's batch; a file a batch already holds (the same bytes) is answered as already uploaded, with
no second document, hold, coding or charge (intake); and batch files have their own limit - at most
settings.BULK_FILES_PER_BATCH files a batch, one batch at a time a person (batch_wait, whatever the files carry; read
again under the membership's lock) - while a single upload keeps D8's 30 per 10 minutes. The batch's own work - its date
reads, and its documents' first rounds - waits in the queue up to BULK_QUEUE_DEADLINE, behind a practice's other work
(studio.jobs.claim_next: REFUTE-2's Q1).

A person's acts (confirm): a date for a document in NEEDS_DATE (settled, source 'person', round 1 started under the
guard), or leaving it out (LEFT_OUT: never coded; its LEFT_OUT_EVENT audit row ends its billing hold - billing holds a
billable document with no round from its upload while no such row names it). A person, never an automated account
(REFUTE-2's A1: studio.bulk_api refuses one). A document in READING with no date job left to run it (a Stop, an expired
queue, a closed practice, a dead worker) is moved to NEEDS_DATE by the sweep (studio.maintenance's tick) and by the next
read of the list.

Every act and reading writes an audit row of ids and fixed words - never a date or a word of the note. Nothing here
reads a code, changes a round or touches the coding path's own rules (studio.jobs' coding and studio.fable are
unchanged: the reads use their primitives as they are).
"""
from __future__ import annotations

import logging
import math
import uuid
from datetime import date as dt_date, timedelta, timezone as dt_timezone
from decimal import Decimal

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from . import audit, billing, dates, jobs, models
from .fable import BUSY, DECLINED, DOCUMENT, FAILED, HOLD, STORAGE, TOO_LONG, UNAVAILABLE, UNKNOWN
from .storage import OriginalCorrupted, read_own_original

log = logging.getLogger(__name__)

Encounter, Job, Run, Round = models.Encounter, models.Job, models.ProviderRun, models.CodingRound

# The states of a bulk document before its round 1 (Encounter.state of a document with no coding round; studio.state
# keeps a no-round document's stored state). Labels as the customer reads them.
READING, NEEDS_DATE, LEFT_OUT = 'reading_date', 'needs_date', 'left_out'
STATES = (READING, NEEDS_DATE, LEFT_OUT)
WAITING = (READING, NEEDS_DATE)  # what the practice's list of bulk documents shows (pending)
LABELS = {READING: 'Reading the date of service', NEEDS_DATE: 'Date of service needed', LEFT_OUT: 'Left out: not coded'}
MESSAGES = {
    READING: 'The date of service is being read from the note. Coding starts as soon as it is known.',
    NEEDS_DATE: ('The date of service could not be read from this note for certain. Confirm it under Upload many, in '
                 'Dates to confirm; coding starts once it is confirmed.'),
    LEFT_OUT: 'This file was left out when its date of service was asked for, so it is not coded.',
}
BLOCKERS = {READING: 'The coding review has not started: the date of service is being read.',
            NEEDS_DATE: 'The coding review has not started: the date of service must be confirmed first.',
            LEFT_OUT: 'This file was left out, so it is not coded.'}
DATE_JOB = jobs.DATE  # Job.kind of the date stage (studio.jobs.STAGES)
# a retry (Review again) of a bulk upload with no round is refused: it is coded once its date is known
RETRY_REFUSED = {READING: 'The date of service of this document is still being read. Coding starts once it is known.',
                 NEEDS_DATE: 'Confirm the date of service of this document first, under Upload many.',
                 LEFT_OUT: 'This file was left out, so it is not coded. Upload it again to code it.'}
DATE_READER, DATE_VIEWER, DATE_REFEREE = dates.DATE_READER, dates.DATE_VIEWER, dates.DATE_REFEREE  # the three reads
DATE_PURPOSES = dates.PURPOSES
READS = {'a': DATE_READER, 'b': DATE_VIEWER, 'c': DATE_REFEREE}
BATCH_KEY, DATE_READ_KEY = jobs.BATCH_KEY, 'date_read'  # Encounter.user_values keys of a bulk document
# where a settled date came from: reads A and B agreeing, the referee siding with one of them, or a person
AGREED, REFEREE, PERSON = 'agreed', 'referee', 'person'
SOURCES = (AGREED, REFEREE, PERSON)
LEFT_OUT_EVENT = billing.LEFT_OUT_EVENT  # read by studio.billing's hold (_held_documents): it ends the hold
READ_EVENT, NEEDED_EVENT, QUEUED_EVENT = 'encounter.service_date_read', 'encounter.service_date_needed', 'bulk.date_queued'
LIST_LIMIT = 200  # the documents one read of the list names (the compact list, a batch's progress)
CONFIRM_LIMIT = 200  # the items one confirm takes
# How long the batch's own work - a date job, and a document's first round started from its date - may wait in the
# queue before it expires (studio.jobs.QUEUE_DEADLINE, 120 minutes, is a single upload's): a batch of 200 is 200 date
# stages of up to three reads and 200 rounds of coding, about 200 x (1 + 1.9) thread-minutes - some 145 minutes on four
# threads for one practice alone, twice that with a second practice's batch beside it (REFUTE-2's Q1: 145 rounds of two
# batches expired, each to be resumed by hand) - so a batch's work keeps its place for a day.
BULK_QUEUE_DEADLINE = timedelta(hours=24)
# why a document waits for a person (date_read.reason): studio.dates' (dates.WAIT_REASONS: the referee unsure, or no
# read found a date), or why a read was not made or the date settled did not start - each a fixed word the page words
SEND_REASONS = ('stopped', 'hold', 'busy', 'ceiling', 'unavailable', 'unknown', 'failed', 'declined', 'too_long',
                'document', 'storage', 'not_run', 'billing', 'not_started', 'sent_before')
WAIT_REASONS = dates.WAIT_REASONS + SEND_REASONS
# a read refused for one of these sends nothing more: the next would be refused the same way
STOPPING = ('stopped', 'hold', 'unavailable', 'ceiling', 'document', 'storage')
ERRORS = {
    'not_waiting': 'This document is not waiting for its date of service any more. Reload the list.',
    'date': 'Enter the date of service as a date (YYYY-MM-DD).',
    'future': 'A date of service cannot be later than today.',
    'early': 'A date of service before 2000 is not one this service codes. Check the date.',
    'shape': 'Send each item as {"id", "service_date"} or {"id", "leave_out": true}.',
    'closed': jobs.CLOSED_MESSAGE,
}
# REFUTE-2's A1: the dates the reads could not settle are a person's to give - an automated account's confirm is refused
PERSON_CONFIRMS_TEXT = ('A person confirms these dates: they are the ones the readings could not settle. Sign in as '
                        'yourself to confirm them.')
REFUSED_TEXT = 'Upload many takes PDF files only. Upload a Word or text file on its own, with its date of service.'
# the batch's own sentences (studio.api answers them): its practice, its person, its size, one at a time
BATCH_PRACTICE_TEXT = 'Upload many could not tell which practice this batch is for. Reload the page and upload again.'
BATCH_ACCESS_TEXT = ('You no longer have access to the practice this batch was started in, so no more of its files are '
                     'uploaded. The files not uploaded are listed.')
BATCH_OTHER_PRACTICE_TEXT = 'This batch was started in another practice. Choose the files again to start a new batch.'
BATCH_PERSON_TEXT = ('This batch was started by another person, so no file of it is uploaded under your name. Reload '
                     'the page and choose the files again to start your own batch.')
BATCH_FULL_TEXT = 'A batch takes at most {limit} files. Upload the rest as another batch.'
BATCH_FULL = 'batch_full'  # details.bulk of a file refused because its batch holds the most files a batch takes
BATCH_PERSON = 'batch_person'  # details.bulk of a file of another person's batch (REFUTE-2's P-PERSON)
BATCH_CLOSED = 'closed'  # details.bulk of a file refused because its practice is closed (REFUTE-2's L1: the page stops)


class NotRead(Exception):
    """A read was not made: ``reason`` (a fixed word) says why; nothing more is sent for it."""

    def __init__(self, reason: str, run=None):
        super().__init__(reason)
        self.reason, self.run = reason, run


def is_bulk(encounter) -> bool:
    """Whether ``encounter`` was uploaded in a batch (its user_values name one)."""
    values = encounter.user_values if isinstance(encounter.user_values, dict) else {}
    return isinstance(values.get(BATCH_KEY), str)


def pending_state(encounter):
    """The bulk state ``encounter`` shows while it has no coding round (one of STATES), else None - read from its
    stored state alone (no statement), and only for a document of a batch."""
    return encounter.state if encounter.state in STATES and is_bulk(encounter) else None


def upload_values(insurance: str, batch) -> dict:
    """Encounter.user_values of a bulk upload: its insurance and its batch (a UUID's text); no date until one is read."""
    return {'insurance': insurance, BATCH_KEY: str(batch)}


def _keep_in_queue(encounter_id):
    """The batch's own queued work of a document waits up to BULK_QUEUE_DEADLINE (in the caller's transaction)."""
    Job.objects.filter(encounter_id=encounter_id, state=Job.QUEUED).update(
        deadline_at=timezone.now() + BULK_QUEUE_DEADLINE)


def queue_read(encounter, revision, user):
    """studio.intake's step for a bulk upload, in the upload's transaction: the date job in place of round 1's code
    job (one per document: 'date:<encounter>'), kept in the queue up to BULK_QUEUE_DEADLINE, and its audit row."""
    jobs.enqueue(DATE_JOB, encounter=encounter, revision=revision, key=f'{DATE_JOB}:{encounter.pk}', requested_by=user)
    _keep_in_queue(encounter.pk)
    audit.record(encounter.workspace, QUEUED_EVENT, encounter=encounter, actor=user)


# --- the worker's date stage -----------------------------------------------------------------------------------------

class _Reads:
    """The reads of one date stage: each sent once (or its earlier run read again), checked by its guard, its run
    kept; ``stopped`` names the first refusal that sends nothing more (STOPPING)."""

    def __init__(self, job, encounter, revision):
        self.job, self.encounter, self.revision = job, encounter, revision
        self.runs, self.stopped, self.document = {}, None, None

    def check(self, name, build, guard) -> dict:
        """Read ``name`` ('a', 'b' or 'c'): ``build`` makes its request of the document, ``guard`` checks its answer's
        message. Its guard's verdict, or {'not_made': why} when it was not made (and ``stopped`` set for STOPPING)."""
        try:
            run, message = _ai_read(self, READS[name], build)
        except NotRead as refused:
            if refused.run is not None:
                self.runs[name] = str(refused.run.pk)
            if refused.reason in STOPPING:
                self.stopped = refused.reason
            return {'checked': False, 'reason': None, 'answered': None, 'not_made': refused.reason}
        self.runs[name] = str(run.pk)
        return guard(message)


def stage_date(job):
    """Read the date of service of one bulk document (module docstring, the stage; studio.dates, the rule). Returns the
    job's result: what became of the document, as fixed words. Raises studio.jobs.Requeue (from the provider slot) to
    be queued again: the reads already made are then read again, never sent again."""
    encounter = Encounter.objects.select_related('workspace').get(pk=job.encounter_id)
    if encounter.state != READING or encounter.destroyed_at is not None:
        return {'date': 'not_reading'}
    revision = models.SourceRevision.objects.select_related('source_file').get(pk=job.revision_id)
    if _stop_asked(job, encounter):
        return _needs(encounter, 'stopped')
    try:
        data = read_own_original(encounter.workspace_id, revision.source_file)
    except (OriginalCorrupted, OSError, AttributeError):
        return _needs(encounter, 'storage')
    today, uploaded = dates.today_utc(), dates.today_utc(encounter.created_at)
    texts = dates.pdf_texts(data)  # read A's guard: its quote is the document's own text
    reads = _Reads(job, encounter, revision)
    a = reads.check('a', dates.build_read_request,
                    lambda message: dates.verify(dates.read_answer(message), message, texts, today=today))
    if reads.stopped:
        return _needs(encounter, reads.stopped, runs=reads.runs)
    b = reads.check('b', dates.build_view_request,
                    lambda message: dates.check_view(dates.read_view(message), texts, today=today))
    if reads.stopped:
        return _needs(encounter, reads.stopped, offered=dates.offer(a, b), runs=reads.runs)
    value = dates.agreed(a, b, today=today, uploaded=uploaded)
    if value:  # A and B agree (D566): settled, no person
        return _settle_or_wait(job, encounter, value, {'source': AGREED, 'reads': ['a', 'b'], 'quote': a['quote'],
                                                       'page': a['page'], 'runs': reads.runs}, dates.offer(a, b))
    if not dates.any_date(a, b):  # no read found a date: a person, with no referee
        missing = [read['not_made'] for read in (a, b) if read.get('not_made')]
        return _needs(encounter, missing[0] if missing else 'no_date', offered=dates.offer(a, b), runs=reads.runs)
    c = reads.check('c', lambda document: dates.build_referee_request(document, a, b),
                    lambda message: dates.check_referee(dates.read_referee(message), texts, today=today))
    if c.get('not_made'):
        return _needs(encounter, c['not_made'], offered=dates.offer(a, b), runs=reads.runs)
    value = dates.refereed(c, a, b, today=today, uploaded=uploaded)
    if value:  # the referee sides with A or B (D566): settled, no person
        named = ['c'] + [name for name, read in (('a', a), ('b', b)) if read.get('answered') == value]
        return _settle_or_wait(job, encounter, value, {'source': REFEREE, 'reads': named, 'quote': c['words'],
                                                       'page': c['page'], 'why': c['why'], 'runs': reads.runs},
                               dates.offer(a, b, c))
    offered = dates.offer(a, b, c)
    return _needs(encounter, offered['reason'], offered=offered, runs=reads.runs)


def _stop_asked(job, encounter) -> bool:
    """A member's Stop, recorded for ``job`` or its document, read again from the database (studio.jobs' own rule)."""
    job.refresh_from_db(fields=['stop_requested_at'])
    return bool(job.stop_requested_at) or jobs.is_stopped(encounter.pk)


def _settle_or_wait(job, encounter, value: str, source: dict, offered: dict) -> dict:
    """Settle the document with ``value`` (the date the reads settled) and start its round 1; when billing or the
    coding path refuses the start, or a member's Stop came first, it waits for the person instead, that date prefilled
    with its words (never started)."""
    waiting = {**offered, 'suggested': {'date': value, 'quote': source.get('quote'), 'page': source.get('page'),
                                        'read': 'ab' if source['source'] == AGREED else 'c'},
               'found': [item for item in offered.get('found') or [] if item['date'] != value]}
    runs = source.get('runs')
    try:
        settle(encounter, value, source, by=job.requested_by, job=job)
    except StopKept:  # the refutation's R5: a member's Stop asked for while the date was read is kept
        return _needs(encounter, 'stopped', offered=waiting, runs=runs)
    except billing.Refused:
        return _needs(encounter, 'billing', offered=waiting, runs=runs)
    except jobs.Refused:
        return _needs(encounter, 'not_started', offered=waiting, runs=runs)
    except NotWaiting:
        return {'date': 'not_reading'}
    return {'date': 'settled', 'source': source['source']}


class NotWaiting(Exception):
    """The document is not in the state the act needs (another act settled it first)."""


class StopKept(Exception):
    """A member's Stop was asked for while the worker read the date: the read's start of round 1 would lift it
    (studio.jobs.start_round clears a Stop), so the worker starts nothing; a person's own date still may."""


def settle(encounter, value: str, source: dict, *, by, job=None, expect=READING):
    """Write the document's date of service and where it came from, and start its round 1 (trigger upload), in one
    transaction inside billing.restart_guard: the account first (while billing is on), then the document. ``job``: the
    date job doing it, marked succeeded first - its work ends where the round begins, so studio.jobs.start_round finds
    no job of the document running (one chain per document). ``expect``: the state the document must still be in
    (READING for the worker, NEEDS_DATE for a person), else NotWaiting and nothing is written. The round's code job
    keeps its place in the queue up to BULK_QUEUE_DEADLINE (a batch's work). Raises billing.Refused or
    studio.jobs.Refused (nothing written) when the start is refused."""
    with billing.restart_guard(encounter):
        with transaction.atomic():
            locked = Encounter.objects.select_for_update().get(pk=encounter.pk)
            if locked.state != expect or locked.destroyed_at is not None or Round.objects.filter(
                    encounter_id=locked.pk).exists():
                raise NotWaiting()
            if job is not None and (locked.stopped_at is not None or _stop_asked(job, locked)):
                raise StopKept()  # read under the document's lock: a Stop committed before it is never lifted
            values = dict(locked.user_values) if isinstance(locked.user_values, dict) else {}
            values['service_date'] = value
            values[DATE_READ_KEY] = {**{key: item for key, item in source.items() if item not in (None, '', [], {})},
                                     'at': timezone.now().isoformat(timespec='seconds')}
            Encounter.objects.filter(pk=locked.pk).update(user_values=values, updated_at=timezone.now())
            if job is not None:
                Job.objects.filter(pk=job.pk).update(state=Job.SUCCEEDED, finished_at=timezone.now())
            audit.record(locked.workspace, READ_EVENT, encounter=locked, actor=by, source=source['source'],
                         reads=source.get('reads') or [], runs=sorted((source.get('runs') or {}).values()))
            jobs.start_round(locked, locked.current_revision, Round.UPLOAD, by)
            _keep_in_queue(locked.pk)


def _needs(encounter, reason: str, *, offered=None, runs=None) -> dict:
    """Move the document to NEEDS_DATE (from READING), keeping what studio.dates.offer gives the person: the referee's
    pick (``suggested``: prefilled for one click) and the reads' own dates with their words (``found``)."""
    info = {'source': None, 'reason': reason, 'at': timezone.now().isoformat(timespec='seconds')}
    if offered:
        info['found'] = [{'date': item['date'], 'quote': item.get('quote') or '', 'read': item.get('read')}
                         for item in offered.get('found') or []][:10]
        if offered.get('suggested'):
            info['suggested'] = {key: item for key, item in offered['suggested'].items() if item not in (None, '')}
    if runs:
        info['runs'] = dict(runs)
    with transaction.atomic():
        locked = Encounter.objects.select_for_update().get(pk=encounter.pk)
        if locked.state != READING:
            return {'date': 'not_reading'}
        values = dict(locked.user_values) if isinstance(locked.user_values, dict) else {}
        values[DATE_READ_KEY] = info
        Encounter.objects.filter(pk=locked.pk).update(state=NEEDS_DATE, user_values=values, updated_at=timezone.now())
        audit.record(locked.workspace, NEEDED_EVENT, encounter=locked, reason=reason)
    return {'date': 'needs_person', 'reason': reason}


# --- the reads, under studio.jobs' send discipline ------------------------------------------------------------------

def _ai_read(reads, purpose, build):
    """(the run, its answer's message) of one read (``purpose``) of the document, or NotRead. ``build``: the document
    (studio.fable.document.Document) -> its Request. A read the document already has - any run of ``purpose`` on its
    revision that may have reached the vendor - is never sent again: a succeeded one is read as it stands, any other is
    NotRead('sent_before') (truth rule 2)."""
    from .fable import client as fable_client  # here: the web never loads the SDK (R2-4)
    from .fable import document as fable_document

    job, encounter, revision = reads.job, reads.encounter, reads.revision
    earlier = (Run.objects.filter(revision_id=revision.pk, purpose=purpose)
               .exclude(state__in=(Run.NOT_SENT, Run.CANCELLED)).order_by('-created_at').first())
    if earlier is not None:
        if earlier.state != Run.SUCCEEDED:
            raise NotRead('sent_before', earlier)
        try:
            message = jobs.stored_message(earlier)
        except ValueError:
            raise NotRead('sent_before', earlier)
        return earlier, message if isinstance(message, dict) else {}
    coder = fable_client.coder()
    if coder is None:
        raise NotRead('unavailable')
    _live_gate(job, coder, encounter, revision)
    if reads.document is None:
        try:
            reads.document = fable_document.prepare(revision)
        except fable_document.DocumentError as exc:
            raise NotRead('storage' if exc.failure_kind == STORAGE else 'document')
    request = build(reads.document)
    run, outcome = _send(job, encounter, revision, request, coder, purpose)
    if outcome.state != fable_client.SUCCEEDED_STATE:
        kind = outcome.failure_kind or FAILED
        raise NotRead({UNKNOWN: 'unknown', HOLD: 'hold', BUSY: 'busy', DECLINED: 'declined', TOO_LONG: 'too_long',
                       DOCUMENT: 'document', UNAVAILABLE: 'unavailable'}.get(kind, 'failed'), run)
    return run, outcome.message if isinstance(outcome.message, dict) else {}


def _live_gate(job, coder, encounter, revision):
    """A live send needs a synthetic-attested document, the recorded authority and an owner's or reviewer's request
    (studio.jobs._live_gate's rules, for a read that has no round)."""
    from .fable import client as fable_client

    if coder.mode != fable_client.LIVE:
        return
    if not settings.SYNTHETIC_ONLY or revision.synthetic_attested_at is None or not settings.AUTHORIZATION_REF:
        raise NotRead('unavailable')
    membership = models.Membership.objects.filter(user=job.requested_by, workspace_id=encounter.workspace_id,
                                                  active=True).first()
    if membership is None or not membership.can_review:
        raise NotRead('unavailable')


def spent_on(revision):
    """What the revision's runs count against its ceiling before a read: its coding runs (studio.jobs.spent_usd) and
    its date reads of every purpose, each as studio.jobs counts a run (an unknown or unpriced one at its reserved worst
    case)."""
    reads = Run.objects.filter(revision_id=revision.pk, purpose__in=DATE_PURPOSES)
    return jobs.spent_usd(revision) + sum((jobs._held_cost(run) for run in reads), Decimal(0))


def _send(job, encounter, revision, request, coder, purpose):
    """One send of a read (``purpose``) under studio.jobs._send's discipline, with its primitives (the coding path's
    own code, unchanged): the Stop, a provider slot taken without waiting (Requeue when none is free), a standing hold,
    the count's audit row before the count and the ceiling over the count's worst case, the run reserved before any
    network I/O and marked sending, one send, its outcome and any hold it sets recorded, the slot's loss noted.
    (the run, the outcome), or NotRead before anything is sent."""
    from .fable import client as fable_client
    from .fable import pricing

    if _stop_asked(job, encounter):
        raise NotRead('stopped')
    slot = jobs._take_slot()
    try:
        if jobs.standing_holds().exists():
            raise NotRead('hold')
        counted, worst = None, Decimal(0)
        if coder.endpoint:
            audit.record(encounter.workspace, 'provider.counting', encounter=encounter, purpose=purpose,
                         request_sha256=request.sha256)
            counted = jobs._counted_input(coder, request)
            if counted is None:
                audit.record(encounter.workspace, 'provider.count_failed', encounter=encounter, purpose=purpose)
                raise NotRead('busy')
            worst = pricing.worst_case_usd(counted, request.params['max_tokens'], attempts=request.attempts)
        if spent_on(revision) + worst > jobs.ceiling_usd():
            raise NotRead('ceiling')
        run = Run.objects.create(
            encounter=encounter, revision=revision, provider=jobs.PROVIDER,
            adapter_version=dates.ADAPTER_VERSIONS[purpose], request_sha256=request.sha256,
            request_body=request.stored, contexts=[], state=Run.RESERVED, authorization_ref=settings.AUTHORIZATION_REF,
            requested_by=job.requested_by, purpose=purpose, endpoint=coder.endpoint,
            requested_model=request.params['model'],
            scope={'date_read': str(encounter.pk), 'mode': coder.mode,
                   'effort': request.params['output_config']['effort'], 'worst_usd': pricing.usd(worst),
                   'worst_basis': 'count' if counted else 'replay', 'input_tokens_counted': counted,
                   'attempts': request.attempts, 'slot': slot})
        try:
            if _stop_asked(job, encounter):
                run.state, run.error, run.finished_at = (Run.CANCELLED, 'Stopped before sending; nothing was sent.',
                                                         timezone.now())
                run.save(update_fields=['state', 'error', 'finished_at'])
                raise NotRead('stopped', run)
            run.state, run.started_at = Run.SENDING, timezone.now()
            run.save(update_fields=['state', 'started_at'])
        except NotRead:
            raise
        except Exception:
            jobs._settle_reservation(run)
            raise
        audit.record(encounter.workspace, 'provider.sending', encounter=encounter, run=str(run.pk), purpose=purpose,
                     mode=coder.mode, request_sha256=request.sha256, run_identity=str(run.run_identity))
        try:
            outcome = coder.send(request)
        except Exception as exc:  # noqa: BLE001 - a coder that raised may have sent: its outcome is unknown
            log.exception('the coder raised while sending date read %s', run.pk)
            outcome = fable_client.unknown_outcome(exc, sent=bool(coder.endpoint))
    finally:
        held = jobs._release_slot(slot)
    jobs._fresh_connection()
    try:
        with transaction.atomic():
            jobs._finish_run(run, outcome, slot_held=held)
            jobs._record_hold(run, outcome)
    except Exception:  # noqa: BLE001 - logged; the run is settled unknown (or not sent), never sent again
        log.exception('the outcome of date read %s could not be recorded', run.pk)
        jobs._settle_unrecorded(run, outcome)
        raise NotRead('unknown', run)
    audit.record(encounter.workspace, 'provider.finished', encounter=encounter, run=str(run.pk), state=run.state,
                 http_status=run.http_status, usage=run.usage, latency_ms=run.latency_ms, purpose=purpose,
                 fallback=outcome.fallback)
    return run, outcome


# --- the person's acts ---------------------------------------------------------------------------------------------

def _person_date(value):
    """(the date of service a person entered, as YYYY-MM-DD, None) or (None, the ERRORS key)."""
    if not isinstance(value, str) or len(value) != 10 or not value[:4].isdigit():
        return None, 'date'
    try:
        day = dt_date.fromisoformat(value)
    except ValueError:
        return None, 'date'
    if day.isoformat() != value:
        return None, 'date'
    first, last = dates.window()
    if day > last:
        return None, 'future'
    if day < first:
        return None, 'early'
    return value, None


def confirm(membership, user, items) -> list:
    """A person's answers for the practice's documents in NEEDS_DATE, in order, each on its own: {'id', 'service_date'}
    settles the document (source 'person') and starts its round 1 inside billing.restart_guard; {'id', 'leave_out':
    true} leaves it out (LEFT_OUT, never coded; its billing hold ends). Answers [{'id', 'outcome': 'started' |
    'left_out' | 'refused', 'error'?, 'billing'?}]: a document of another practice, or one no longer waiting, is
    refused by itself and the others go on; a billing refusal names its code."""
    out = []
    for item in items:
        ident, outcome = item['id'], {'id': str(item['id'])}
        encounter = (Encounter.objects.select_related('workspace')
                     .filter(pk=ident, workspace_id=membership.workspace_id, destroyed_at__isnull=True).first())
        if encounter is None or pending_state(encounter) != NEEDS_DATE:
            out.append({**outcome, 'outcome': 'refused', 'error': ERRORS['not_waiting']})
            continue
        if item.get('leave_out'):
            out.append({**outcome, **leave_out(encounter, user)})
            continue
        value, error = _person_date(item.get('service_date'))
        if error:
            out.append({**outcome, 'outcome': 'refused', 'error': ERRORS[error]})
            continue
        if jobs.practice_closed(encounter.workspace_id):
            out.append({**outcome, 'outcome': 'refused', 'error': ERRORS['closed']})
            continue
        try:
            settle(encounter, value, {'source': PERSON, 'by': str(user.pk)}, by=user, expect=NEEDS_DATE)
        except NotWaiting:
            out.append({**outcome, 'outcome': 'refused', 'error': ERRORS['not_waiting']})
        except billing.Refused as exc:
            out.append({**outcome, 'outcome': 'refused', 'error': exc.message, 'billing': exc.code})
        except jobs.Refused as exc:
            out.append({**outcome, 'outcome': 'refused', 'error': str(exc) if str(exc) in (
                jobs.CLOSED_MESSAGE, jobs.BUSY_MESSAGE, jobs.DESTROYED_MESSAGE) else ERRORS['not_waiting']})
        else:
            out.append({**outcome, 'outcome': 'started'})
    return out


def leave_out(encounter, user) -> dict:
    """Leave a document in NEEDS_DATE out: LEFT_OUT, never coded, and LEFT_OUT_EVENT - the row that ends its billing
    hold - in the same transaction."""
    with transaction.atomic():
        locked = Encounter.objects.select_for_update().get(pk=encounter.pk)
        if locked.state != NEEDS_DATE or Round.objects.filter(encounter_id=locked.pk).exists():
            return {'outcome': 'refused', 'error': ERRORS['not_waiting']}
        values = dict(locked.user_values) if isinstance(locked.user_values, dict) else {}
        read = dict(values.get(DATE_READ_KEY)) if isinstance(values.get(DATE_READ_KEY), dict) else {}
        values[DATE_READ_KEY] = {**read, 'left_out_by': str(user.pk), 'left_out_at': timezone.now().isoformat(
            timespec='seconds')}
        Encounter.objects.filter(pk=locked.pk).update(state=LEFT_OUT, user_values=values, updated_at=timezone.now())
        audit.record(locked.workspace, LEFT_OUT_EVENT, encounter=locked, actor=user)
    return {'outcome': 'left_out'}


# --- the sweep -------------------------------------------------------------------------------------------------------

def sweep(workspace_id=None) -> int:
    """Every bulk document left in READING with no date job queued or running - its job cancelled by a Stop, an expired
    queue or a closed practice, or ended by a dead worker - moved to NEEDS_DATE ('not_run'), for the person: studio.
    maintenance's tick (every 60 s) and every read of the list (``workspace_id``: that practice's only). How many."""
    found = Encounter.objects.filter(state=READING, destroyed_at__isnull=True)
    if workspace_id is not None:
        found = found.filter(workspace_id=workspace_id)
    active = Job.objects.filter(kind=DATE_JOB, state__in=(Job.QUEUED, Job.RUNNING))
    moved = 0
    for encounter in found.exclude(pk__in=active.values('encounter_id'))[:500]:
        if not is_bulk(encounter):
            continue
        if _needs(encounter, 'not_run').get('date') == 'needs_person':
            moved += 1
    return moved


# --- the batch: its practice, its person, its files, one at a time (D555 X1 and X3; REFUTE-2's K1 and P-PERSON) -------

def practice_id(value):
    """The practice a batch file names (the page sends the practice its batch was started in: a UUID's text), or
    None."""
    return batch_id(value)


def batch_documents(batch):
    """Every document of the batch ``batch`` (a UUID), in any practice, destroyed ones included."""
    return Encounter.objects.filter(**{f'user_values__{BATCH_KEY}': str(batch)})


def batch_elsewhere(batch, workspace_id) -> bool:
    """Whether the batch already holds a document of another practice than ``workspace_id`` (one batch, one practice:
    X1)."""
    return batch_documents(batch).exclude(workspace_id=workspace_id).exists()


def batch_other_person(batch, user) -> bool:
    """Whether the batch already holds a document another person uploaded (one batch, one person: REFUTE-2's P-PERSON
    - a second sign-in on the same browser must never put its person's name on the first person's batch)."""
    return batch_documents(batch).exclude(created_by=user).exists()


def batch_wait(user, batch, now=None) -> int:
    """The seconds ``user`` must wait before a file of ``batch`` is taken - 0 when it may be: one batch at a time a
    person (the owner's default of 2026-12-03). Another batch of theirs had a file stored less than
    settings.BULK_BATCH_IDLE_SECONDS ago - whatever its files carry, an attempt key or none (REFUTE-2's K1: keyless
    files were never counted, so two keyless batches ran side by side) - so the next batch waits at most that long
    after the last file of the one before (the page sends a batch's files one after another, at most one a second)."""
    now = now or timezone.now()
    idle = timedelta(seconds=settings.BULK_BATCH_IDLE_SECONDS)
    latest = (Encounter.objects.filter(created_by=user, created_at__gt=now - idle, user_values__has_key=BATCH_KEY)
              .exclude(**{f'user_values__{BATCH_KEY}': str(batch)}).order_by('-created_at')
              .values_list('created_at', flat=True).first())
    if latest is None:
        return 0
    return max(1, math.ceil((latest + idle - now).total_seconds()))


def batch_duplicate(workspace_id, batch, digest):
    """The document of the batch, in its practice and not destroyed, whose first file has the sha256 ``digest`` - the
    same bytes already uploaded in this batch (X3: a file sent again after a sign-in, or chosen twice) - or None."""
    return (batch_documents(batch).filter(workspace_id=workspace_id, destroyed_at__isnull=True,
                                          revisions__number=1, revisions__source_file__sha256=digest)
            .order_by('created_at').first())


def batch_full(workspace_id, batch) -> bool:
    """Whether the batch already holds the most files a batch takes (settings.BULK_FILES_PER_BATCH, the owner's default
    of 2026-12-03), destroyed ones included."""
    return batch_documents(batch).filter(workspace_id=workspace_id).count() >= settings.BULK_FILES_PER_BATCH


# --- what the customer reads -----------------------------------------------------------------------------------------

def _iso(value) -> str:
    """A timestamp as the contract carries it (studio.customer.iso's form): UTC, to the second, with Z."""
    return value.astimezone(dt_timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')


def progress_block(encounter, now) -> dict:
    """The encounter's progress block while it waits for its date (studio.customer.progress_json's shape): READING is
    'queued' and busy, so the page polls it and finds round 1 when it starts; NEEDS_DATE and LEFT_OUT are 'earlier' -
    no coding round, no steps - with their own sentence. Nothing is offered: no Stop, Resume or Retry."""
    waiting = encounter.state
    return {'phase': 'queued' if waiting == READING else 'earlier', 'busy': waiting == READING, 'started_at': None,
            'finished_at': None, 'server_time': _iso(now), 'message': MESSAGES[waiting], 'can_stop': False, 'can_resume': False,
            'can_retry': False, 'error': None}


def readiness_block(waiting) -> dict:
    return {'draft': False, 'approved': False, 'blockers': [BLOCKERS[waiting]]}


def _item(value, keys) -> dict:
    """``value`` (a stored offer) with ``keys`` alone, each a string or an int page, else None."""
    out = {}
    for key in keys:
        item = value.get(key) if isinstance(value, dict) else None
        out[key] = (item if key == 'page' and type(item) is int else
                    item if key != 'page' and isinstance(item, str) else None)
    return out


def date_read_json(encounter) -> dict:
    """What the practice is told of a bulk document's date: once settled, where it came from (the reads that agreed,
    a referee siding with one of them, or a person) with the words that state it; while it waits, why, and what is
    offered - the referee's pick, or the date both reads gave, to confirm with one click (``suggested``), and the reads'
    own dates with their words (``found``: 'a' the note's text, 'b' the pages as printed)."""
    values = encounter.user_values if isinstance(encounter.user_values, dict) else {}
    read = values.get(DATE_READ_KEY) if isinstance(values.get(DATE_READ_KEY), dict) else {}
    source = read.get('source') if read.get('source') in SOURCES else None
    found = [_item(item, ('date', 'quote', 'read')) for item in read.get('found') or []
             if isinstance(item, dict) and isinstance(item.get('date'), str) and isinstance(item.get('quote'), str)]
    suggested = read.get('suggested') if isinstance(read.get('suggested'), dict) else None
    reads = [name for name in read.get('reads') or [] if name in READS] if source in (AGREED, REFEREE) else []
    return {'source': source,
            'quote': read.get('quote') if isinstance(read.get('quote'), str) and source != PERSON else None,
            'page': read.get('page') if type(read.get('page')) is int and source != PERSON else None,
            'reads': reads,
            'reason': read.get('reason') if isinstance(read.get('reason'), str) and source is None else None,
            'found': found if source is None else [],
            'suggested': (_item(suggested, ('date', 'quote', 'page', 'read', 'why'))
                          if suggested and isinstance(suggested.get('date'), str) and source is None else None)}


def row_json(encounter, shown_state: str, label: str) -> dict:
    values = encounter.user_values if isinstance(encounter.user_values, dict) else {}
    service_date = values.get('service_date')
    insurance = values.get('insurance')
    return {'id': str(encounter.pk), 'title': encounter.title, 'state': shown_state, 'state_label': label,
            'service_date': service_date if isinstance(service_date, str) and service_date else None,
            'insurance': insurance if insurance in jobs.INSURANCE else 'unknown',
            'created_at': _iso(encounter.created_at),
            'date': date_read_json(encounter)}


def list_rows(membership, batch=None) -> list:
    """The practice's bulk documents the page shows: with ``batch`` (a UUID), that batch's - every state, oldest first;
    else those waiting (READING, NEEDS_DATE), oldest first. At most LIST_LIMIT. A document with a round shows its
    stored state, as the documents list does."""
    from . import customer  # here: studio.customer imports this module

    found = (Encounter.objects.filter(workspace_id=membership.workspace_id, destroyed_at__isnull=True)
             .only('pk', 'title', 'state', 'user_values', 'created_at', 'workspace_id'))
    if batch is not None:
        found = found.filter(**{f'user_values__{BATCH_KEY}': str(batch)})
    else:
        found = found.filter(state__in=WAITING)
    rows = [encounter for encounter in found.order_by('created_at', 'pk')[:LIST_LIMIT] if is_bulk(encounter)]
    coded = set(Round.objects.filter(encounter_id__in=[row.pk for row in rows]).order_by()
                .values_list('encounter_id', flat=True))
    out = []
    for encounter in rows:
        shown = customer.stored_state(encounter, encounter.pk in coded)
        out.append(row_json(encounter, shown, customer.ROW_STATE_LABELS.get(shown, shown)))
    return out


def batch_id(value):
    """The batch's id as the page sends it (a UUID's canonical text), or None."""
    if not isinstance(value, str) or len(value) != 36:
        return None
    try:
        parsed = uuid.UUID(value)
    except ValueError:
        return None
    return parsed if str(parsed) == value.lower() else None

