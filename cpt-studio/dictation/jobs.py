"""The money and send discipline of Dictation's runs, shared by speech and notes (lane W owns this module; BUILD-PLAN
2.2; SPEC 3.4's send discipline copied from studio/jobs.py `_send`, never edited there; DS-19, DS-20; V1-D-22).

The agents' steps (dictation.agents.steps) call these too, so one ceiling covers a dictation's speech and note sends.
- spent_usd(dictation): what the dictation's runs have cost (Decimal US dollars), a run of unknown cost at its reserve;
- sent_record(run): one send as the operator's Spending page counts it, kept by the audit row of an act that deletes it;
- reserve_run(dictation, purpose, worst, ...): under the dictation's lock, refused while another run of it is reserved
  or sending (SendInFlight), while an `unknown` run of it waits for an operator (ReconcileFirst; not of a visit, whose
  doctor has no other way on: nothing sends such a run again but their own Try again), while a hold of the purpose's
  vendor account stands (HoldStands), or when the spend so far plus ``worst`` passes the ceiling (ceiling_units;
  CeilingReached); else the DictationRun written `reserved` with its worst case, before any network traffic;
- mark_sending(run): under the dictation's lock (select_for_update, as studio/jobs.py `_locked`), the dictation and the
  run read again, then `sending` (V1-D-22: a Discard takes the same lock, so nothing more of a discarded dictation is
  sent), with the stage's audit row in the same transaction; a reservation that cannot be marked is settled
  `not_sent`;
- settle(run, outcome): the outcome (an Outcome, below) recorded in one transaction, with any hold it sets and the
  `no_id` VendorCopyDeletion row V1-D-22 asks for; when that write fails, the run is settled `unknown` (or `not_sent`)
  with small fields and, for a speech run, its `no_id` row, in a transaction of its own. Of a dictation deleted while
  the send was out (dictation.sweeps.keep_runs) the answer is not kept.

THE no_id ROW (V1-D-22): this module and dictation.worker are its only writers, at the four places the coder settles a
send (studio/jobs.py `_finish_run`, `_settle_unrecorded`, `_settle_in_flight`, mark_stale's orphans; copied, never edited
there): settle (the first two) and the worker's stale sweep (the other two). A speech run gets one when it settles
`unknown`, `failed` on a 5xx other than 503, or `succeeded` with no readable transcription_id; never for an answered
refusal, hold or busy (the 400-499 range and 503), never for a note run. A run with a no_id row never holds a
transcription_id, so the sweeps' named row (one per run that holds one) can never meet it on the one-row-per-run
constraint. Nothing here sends: no HTTP library, no thread at import; the web may import this module.
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from datetime import timezone as dt_timezone
from decimal import ROUND_FLOOR, Decimal
from typing import Optional

from django.conf import settings
from django.db import transaction
from django.db.models import Case, F, UUIDField, When
from django.utils import timezone

from studio import audit
from studio import models as house

from . import models as dm
from . import visit

log = logging.getLogger(__name__)

Run = dm.DictationRun

# An outcome's state: DictationRun's settled states (a send is never settled `cancelled`: that is a reservation's).
SUCCEEDED, FAILED, UNKNOWN, NOT_SENT = Run.SUCCEEDED, Run.FAILED, Run.UNKNOWN, Run.NOT_SENT
OUTCOME_STATES = (SUCCEEDED, FAILED, UNKNOWN, NOT_SENT)

# Why a stage or a send failed (Dictation.failure_kind, DictationRun.outcome). One copy for speech and notes.
UNREADABLE = 'unreadable'  # the answer could not be read; nothing is resent
CEILING = 'ceiling'  # the spend so far plus the next send's worst case would pass the ceiling (ceiling_units)
HOLD = 'hold'  # a vendor account's refusal set a hold, or one stands
BUSY = 'busy'  # a positively identified rate limit or overload; the doctor may try again (a new run)
DOCUMENT = 'document'  # the vendor refused the audio (or the request)
TOO_LONG = 'too_long'  # over DICTATION_MAX_SECONDS: refused by us, nothing sent
UNKNOWN_KIND = 'unknown'  # the send may have reached the vendor and its outcome is not known
RECONCILE = 'reconcile'  # an earlier send's outcome is not known: nothing more is sent until an operator settles it
FAILED_KIND = 'failed'  # any other definite failure
UNAVAILABLE = 'unavailable'  # nothing sent: disabled, credentials unusable, no rate, the live gate, no audio key now
STORAGE = 'storage'  # the stored audio could not be read back unchanged, or does not match its uploads
DECLINED = 'declined'  # the note writer declined (lane T)
NOTHING = 'nothing'  # a visit alone: nothing was heard on its recording, or nothing in it belongs in a note
FAILURE_KINDS = (UNREADABLE, CEILING, HOLD, BUSY, DOCUMENT, TOO_LONG, UNKNOWN_KIND, RECONCILE, FAILED_KIND, UNAVAILABLE,
                 STORAGE, DECLINED, NOTHING)
# DictationHold.reason of an account refusal (dm.DictationHold's constants)
AUTH, QUOTA, PERMISSION, REFUSED = dm.DictationHold.AUTH, dm.DictationHold.QUOTA, dm.DictationHold.PERMISSION, \
    dm.DictationHold.REFUSED
HOLD_REASONS = (AUTH, QUOTA, PERMISSION, REFUSED)
# What of a run may hold what was dictated or written (a note request holds the confirmed words; an answer the
# transcript or the note) or free words, an operator's too, and whose it was: empty once its dictation is deleted.
SCRUBBED = {'request_body': {}, 'response_bytes': b'', 'error': '', 'usage': {}, 'usage_basis': '', 'job': None,
            'requested_by': None, 'reconciled_by': '', 'reconciliation_note': ''}
# The dictation a run was made for: of one on a stand-in, the one that was deleted (dictation.sweeps.keep_runs).
MADE_FOR = Case(When(dictation__state=dm.Dictation.STAND_IN, then=F('dictation__client_key')),
                default=F('dictation_id'), output_field=UUIDField())

ACCOUNT_OF = {Run.TRANSCRIBE: Run.ELEVENLABS, Run.PICK_TYPE: Run.ANTHROPIC, Run.WRITE_NOTE: Run.ANTHROPIC,
              Run.CHECK_NOTE: Run.ANTHROPIC, Run.FIX_NOTE: Run.ANTHROPIC}
UNITS_PER_USD = 10 ** 8  # money is whole units of $0.00000001 (DS-D-43)
RECONCILE_NOTE_CHARS = 12  # as studio/jobs.py RECONCILE_NOTE_CHARS
# A transcription id as the vendor's answer gives it and as the delete's path carries it (URL-quoted besides): ASCII
# letters, digits, '_' and '-', at most the column's 64 characters. Anything else is no readable id (a copy we cannot
# name, V1-D-22), never stored and never put in a path.
READABLE_ID = re.compile(r'[A-Za-z0-9_-]{1,64}')

# What the doctor reads when a transcription fails (no vendor or model name, no number: SPEC 1; D2 4.8). Lane P shows
# them; lane T keeps its own for the note.
TRANSCRIPTION_TEXT = {
    CEILING: 'This dictation reached its spending limit.',
    HOLD: 'Transcription is paused on this installation. Try again later.',
    BUSY: 'Transcription is busy. Try again in a few minutes.',
    DOCUMENT: 'This recording could not be transcribed. Record it again.',
    UNREADABLE: 'The transcript could not be read. Record the dictation again.',
    UNKNOWN_KIND: 'Transcription was interrupted, and whether it finished is not known. It can be tried again once it '
                  'has been checked.',
    RECONCILE: 'Transcription was interrupted, and whether it finished is not known. It can be tried again once it '
               'has been checked.',
    FAILED_KIND: 'Transcription did not finish. Try again.',
    UNAVAILABLE: 'Transcription is not available right now. Try again later.',
    STORAGE: 'The recording could not be read back. Try again. If it fails again, record it again.',
}
# The same for a visit recorded whole, which nobody can record again and whose words are not the doctor's alone.
_INTERRUPTED = 'Writing down what was said was interrupted, and whether it finished is not known. Try again.'
VISIT_TRANSCRIPTION_TEXT = {
    CEILING: 'This visit has reached its limit, so nothing more can be done with it. Dictate the note in a new dictation.',
    HOLD: 'Transcription is paused on this installation. Try again later.',
    BUSY: 'Transcription is busy. Try again in a few minutes.',
    DOCUMENT: 'The recording could not be written down. Try again. If it fails again, dictate the note in a new dictation.',
    UNREADABLE: 'What was written down could not be read. Try again. If it fails again, dictate the note in a new '
                'dictation.',
    UNKNOWN_KIND: _INTERRUPTED,
    RECONCILE: _INTERRUPTED,
    FAILED_KIND: 'Writing down what was said did not finish. Try again.',
    UNAVAILABLE: 'Transcription is not available right now. Try again later.',
    STORAGE: 'The recording could not be read back. Try again. If it fails again, dictate the note in a new dictation.',
    TOO_LONG: 'The recording could not be written down in one piece. Try again.',
    NOTHING: 'Nothing was heard on this recording. Dictate the note in a new dictation.',
}


def transcription_text(kind: str, visit: bool = False) -> str:
    """The doctor's sentence for a transcription that failed with ``kind``: a dictation's, or a visit's."""
    if visit:
        return VISIT_TRANSCRIPTION_TEXT.get(kind, VISIT_TRANSCRIPTION_TEXT[FAILED_KIND])
    if kind == TOO_LONG:
        minutes = int(settings.DICTATION_MAX_SECONDS) // 60
        return f'This dictation is longer than {minutes} minutes. Record the rest as a new dictation.'
    return TRANSCRIPTION_TEXT.get(kind, TRANSCRIPTION_TEXT[FAILED_KIND])


@dataclass(frozen=True)
class Outcome:
    """Lane W's outcome record: what one send came to, as settle records it. Speech outcomes are made by
    dictation.speech.elevenlabs.read; lane T's stage makes its own for a note send.

    ``error`` is for the operator: fixed words and the vendor's error code at most - never a credential, never a word
    of a transcript or a note. ``transcription_id`` is ElevenLabs' (a speech send's 200 only); ``response_id`` and
    ``returned_model`` a note send's. ``cost_units`` is the priced cost in whole units of $0.00000001, or None when not
    known (the run then counts at its reserve)."""
    state: str
    sent: bool
    failure_kind: str = ''
    http_status: Optional[int] = None
    vendor_code: str = ''
    hold: str = ''
    response_bytes: bytes = field(default=b'', repr=False)
    request_id: str = ''
    transcription_id: str = ''
    response_id: str = ''
    returned_model: str = ''
    usage: dict = field(default_factory=dict)
    usage_basis: str = ''
    cost_units: Optional[int] = None
    latency_ms: Optional[float] = None
    error: str = ''


# --- refusals and stage ends (lane T's stage raises the same) -----------------------------------------------------------

class SendRefused(Exception):
    """reserve_run refused the send; nothing was written. ``kind`` is the failure kind the stage ends with."""
    kind = FAILED_KIND


class CeilingReached(SendRefused):
    kind = CEILING


class HoldStands(SendRefused):
    kind = HOLD


class ReconcileFirst(SendRefused):
    kind = RECONCILE


class SendInFlight(SendRefused):
    """Another run of the dictation is reserved or sending: one send at a time per dictation."""
    kind = BUSY


class DictationGone(Exception):
    """The dictation was deleted (a Discard, a sweep, a disposal) before the send: nothing was reserved or sent."""


class StageFailure(Exception):
    """A stage ended for a reason the doctor reads: ``kind`` (FAILURE_KINDS) and the sentence."""

    def __init__(self, kind: str, text: str = ''):
        self.kind = kind
        self.text = text or transcription_text(kind)
        super().__init__(self.text)


class StageCancelled(Exception):
    """The stage ended without sending anything more (the dictation went away, or the practice closed)."""


class Requeue(Exception):
    """No send slot is free now: the job is queued again."""


class Refused(Exception):
    """An operator's act was refused; the message says why."""


# --- spend (DS-19) -----------------------------------------------------------------------------------------------------

def ceiling_units(dictation=None) -> int:
    """What the sends of ``dictation`` may cost in all, in whole units, rounded down (a finer amount never raises the
    bound): a visit's own ceiling, else DICTATION_CEILING_USD."""
    ceiling = settings.DICTATION_CEILING_USD if dictation is None else visit.ceiling_usd(dictation)
    return int((Decimal(str(ceiling)) * UNITS_PER_USD).to_integral_value(rounding=ROUND_FLOOR))


def known_units(run) -> Optional[int]:
    """What ``run`` cost, in units, or None while that is not known: nothing for a run that sent nothing (not sent,
    cancelled, or settled without a send: the fake, a replay); its priced cost when it has one; nothing for an answered
    failure with no usage - any status of 400 or more, a 5xx overload included, which the vendors do not bill (the
    coder's own reading, studio/jobs.py `_held_cost`, which SPEC 3.10 names; FAIL-3 of the review repair). An error
    event inside a note's stream (an overload arrives so, its status the stream's 200) is priced from the usage the
    stream reported before it - nothing when it produced nothing - by the agents' own sender
    (dictation.agents.steps.Sender), so its cost is known. Not known: an unknown outcome, a run still reserved or
    sending, a success that could not be priced."""
    if run.state in (Run.NOT_SENT, Run.CANCELLED):
        return 0
    if run.state in (Run.SUCCEEDED, Run.FAILED) and not run.sent:
        return 0
    if run.state in (Run.SUCCEEDED, Run.FAILED) and run.cost_units is not None:
        return int(run.cost_units)
    if run.state == Run.FAILED and run.http_status is not None and run.http_status >= 400 and not run.usage:
        return 0  # the coder's reading (studio/jobs.py `_held_cost`, SPEC 3.10): an answered failure with no usage, 5xx too
    return None


def held_units(run) -> int:
    """What ``run`` counts against its dictation's ceiling, in units: its known cost, else the worst case it was reserved
    at, or the whole ceiling when none is known."""
    known = known_units(run)
    if known is not None:
        return known
    return int(run.worst_case_units) if run.worst_case_units is not None else ceiling_units()


SENT_FIELDS = ('state', 'sent', 'account', 'cost_units', 'worst_case_units', 'http_status', 'usage', 'created_at',
               'started_at')  # what sent_record reads of a run: never what was sent or answered


def sent_record(run) -> list:
    """The send ``run`` as the operator's Spending page counts it (studio.console.dictation_spending): 'speech' or
    'agents', the UTC day it was sent (as a coding run's, studio.spend.run_day), its units, and whether they are its cost
    or, while that is not known, its worst case. The audit row of the act that deletes a dictation holds its sends in this
    form (dictation.sweeps.sent_records), so what was spent stays on that page."""
    day = (run.started_at or run.created_at).astimezone(dt_timezone.utc).date()
    return ['speech' if run.account == Run.ELEVENLABS else 'agents', day.isoformat(), held_units(run),
            known_units(run) is not None]


def spent_units(dictation) -> int:
    return sum(held_units(run) for run in Run.objects.filter(dictation_id=dictation.pk))


def spent_usd(dictation) -> Decimal:
    """The dictation's spend so far, speech and notes, in US dollars (Decimal)."""
    return Decimal(spent_units(dictation)) / UNITS_PER_USD


# --- holds and reconcile (DS-D-11, DS-D-12) ----------------------------------------------------------------------------

def standing_holds(account: str):
    """Every hold of ``account`` no release names, oldest first: while one stands, that account's sends are refused."""
    return dm.DictationHold.objects.filter(account=account, release__isnull=True).order_by('created_at', 'pk')


def release_holds(account: str, *, by: str, note: str) -> list:
    """End every standing hold of ``account`` with a release naming ``by`` and ``note`` (at least RECONCILE_NOTE_CHARS
    characters). Returns the releases recorded; a hold released at the same moment by another act is skipped."""
    from django.db import IntegrityError

    note = (note or '').strip()
    if len(note) < RECONCILE_NOTE_CHARS:
        raise Refused(f'Write a note of at least {RECONCILE_NOTE_CHARS} characters saying why the hold may end.')
    if account not in ACCOUNT_OF.values():
        raise Refused('The account is elevenlabs or anthropic.')
    released = []
    for hold in list(standing_holds(account)):
        try:
            with transaction.atomic():
                released.append(dm.DictationHoldRelease.objects.create(hold=hold, released_by=by, note=note))
        except IntegrityError:
            continue
    return released


def reconcile(run_id, *, by: str, note: str):
    """An operator's settling of an `unknown` run: who looked, when and what they found (at least
    RECONCILE_NOTE_CHARS characters). It sends and queues nothing, writes no VendorCopyDeletionDone row and leaves the
    no_id rows as they are. The run, or None when it is not an unreconciled unknown run."""
    note = (note or '').strip()
    if len(note) < RECONCILE_NOTE_CHARS:
        raise Refused(f'Write a note of at least {RECONCILE_NOTE_CHARS} characters saying what was found.')
    with transaction.atomic():
        run = Run.objects.select_for_update().filter(pk=run_id).first()
        if run is None or run.state != Run.UNKNOWN or run.reconciled_at is not None:
            return None
        run.reconciled_by, run.reconciled_at, run.reconciliation_note = by[:120], timezone.now(), note
        run.save(update_fields=['reconciled_by', 'reconciled_at', 'reconciliation_note'])
        workspace = house.Workspace.objects.get(pk=run.dictation.workspace_id)
        audit.record(workspace, 'dictation.reconciled', run=str(run.pk), dictation=str(run.dictation_id),
                     purpose=run.purpose)
    return run


# --- the lock, the reservation and the mark (V1-D-22) ------------------------------------------------------------------

def _locked(dictation_id):
    """The dictation's row, locked for this transaction (studio/jobs.py `_locked`'s pattern); DictationGone when it no
    longer exists."""
    found = dm.Dictation.objects.select_for_update().filter(pk=dictation_id).first()
    if found is None:
        raise DictationGone('The dictation no longer exists; nothing was reserved or sent.')
    return found


def reserve_run(dictation, purpose, worst, *, job=None, requested_by=None, request_sha256='', request_body=None,
                audio_sha256='', text_sha256='', requested_model='', adapter_version='', authorization_ref='',
                worst_case_basis=''):
    """A new DictationRun of ``purpose`` (one of ACCOUNT_OF's)
    reserved at ``worst`` (whole units of $0.00000001; 0 for a transport that bills nothing), before any network
    traffic, with the stored request; refused (see the module) with nothing written."""
    if purpose not in ACCOUNT_OF:
        raise ValueError(f'{purpose!r} is not a run purpose.')
    if type(worst) is not int or worst < 0:
        raise ValueError('The worst case is a whole number of units, at least 0.')
    account = ACCOUNT_OF[purpose]
    with transaction.atomic():
        locked = _locked(dictation.pk)
        runs = list(Run.objects.filter(dictation_id=locked.pk))
        if any(run.state in (Run.RESERVED, Run.SENDING) for run in runs):
            raise SendInFlight('Another send of this dictation is in flight.')
        if not visit.is_visit(locked) and any(run.state == Run.UNKNOWN and run.reconciled_at is None for run in runs):
            raise ReconcileFirst('An earlier send of this dictation has an outcome that is not known.')
        if standing_holds(account).exists():
            raise HoldStands('A hold of this vendor account stands.')
        spent = sum(held_units(run) for run in runs)
        if spent + worst > ceiling_units(locked):
            log.info('dictation %s: a %s send refused at the ceiling (spent %d units, worst case %d units)', locked.pk,
                     purpose, spent, worst)
            raise CeilingReached('The spend so far plus this send\'s worst case passes the dictation\'s ceiling.')
        return Run.objects.create(
            dictation=locked, job=job, purpose=purpose, account=account, state=Run.RESERVED, sent=False,
            adapter_version=adapter_version[:40], request_sha256=request_sha256, request_body=request_body or {},
            audio_sha256=audio_sha256, text_sha256=text_sha256, requested_model=requested_model[:100],
            authorization_ref=authorization_ref[:200], requested_by=requested_by, worst_case_units=worst,
            worst_case_basis=worst_case_basis[:200])


CLOSED_ERROR = 'The practice was closed before the send; nothing was sent.'
NOT_RESERVED_ERROR = 'The reservation was settled before it could be marked sending; nothing was sent.'
UNSENT_RESERVATION_ERROR = ('Nothing was sent: the stage stopped with an unexpected error (logged) after reserving this '
                            'request and before sending it.')


def _settle_reservation(run, error=UNSENT_RESERVATION_ERROR):
    """A reservation never marked sending, once its stage failed: recorded not sent (studio/jobs.py
    `_settle_reservation`). The stale sweep settles it if this write fails too."""
    try:
        Run.objects.filter(pk=run.pk, state=Run.RESERVED).update(state=Run.NOT_SENT, sent=False, error=error,
                                                                  finished_at=timezone.now())
    except Exception as exc:  # noqa: BLE001 - logged; the stale sweep settles a reservation whose stage no longer runs
        # the error's type only (ACC-2): called while the stage's own failure is handled, as settle's fallback is (SV-2)
        log.error('dictation run %s could not be settled as not sent after its stage failed (%s)', run.pk,
                  type(exc).__name__)


def mark_sending(run, *, sent=True, event='', **event_data):
    """``run`` marked sending under its dictation's lock, after reading the dictation and the run again (V1-D-22). The
    run must still be `reserved` and its practice open; else nothing is sent (StageCancelled), the run settled
    `not_sent` where it was still reserved. ``sent``: whether the transport calls a vendor (False for the fake and a
    replay, which call nothing and bill nothing). ``event``: the stage's audit row (`dictation.speech_sending`,
    `dictation.note_sending`), written in the same transaction with ``event_data`` (ids, sha256 values, counts and
    fixed words only), so no run is sending without its row and no row names a send that never began."""
    now = timezone.now()
    ended = ''
    try:
        with transaction.atomic():
            locked = _locked(run.dictation_id)
            current = Run.objects.select_for_update().filter(pk=run.pk).first()
            if current is None or current.state != Run.RESERVED:
                ended = NOT_RESERVED_ERROR
            elif house.Workspace.objects.filter(pk=locked.workspace_id, closed_at__isnull=False).exists():
                Run.objects.filter(pk=current.pk).update(state=Run.NOT_SENT, sent=False, error=CLOSED_ERROR,
                                                         finished_at=now)
                ended = CLOSED_ERROR
            else:
                Run.objects.filter(pk=current.pk).update(state=Run.SENDING, started_at=now, sent=bool(sent))
                if event:
                    workspace = house.Workspace.objects.get(pk=locked.workspace_id)
                    audit.record(workspace, event, run=str(current.pk), dictation=str(locked.pk), **event_data)
    except DictationGone:
        raise
    except Exception:
        _settle_reservation(run)
        raise
    if ended:
        raise StageCancelled(ended)
    return Run.objects.get(pk=run.pk)


# --- the outcome and the no_id row (V1-D-22's four sites, the first two here) -------------------------------------------

def readable_id(value) -> bool:
    return isinstance(value, str) and READABLE_ID.fullmatch(value) is not None


def leaves_unnamed_copy(purpose: str, state: str, http_status, transcription_id: str = '') -> bool:
    """Whether a speech send settled so may have left a copy at the vendor that no id names (V1-D-22): `unknown`;
    `failed` on a 5xx other than 503 (an answered 503 is busy and made none); `succeeded` with no readable
    transcription_id. An answered refusal, hold or busy (400-499, 503) made no copy; a note run is never one."""
    if purpose != Run.TRANSCRIBE:
        return False
    if state == Run.UNKNOWN:
        return True
    if state == Run.FAILED:
        return isinstance(http_status, int) and 500 <= http_status <= 599 and http_status != 503
    if state == Run.SUCCEEDED:
        return not readable_id(transcription_id)
    return False


def write_no_id(run):
    """The `no_id` VendorCopyDeletion row of a speech ``run`` (V1-D-22), in the caller's transaction: account, the
    practice's and the dictation's ids as plain UUIDs, the run's id; no transcription id. One per run (the table's
    constraint): an existing row of the run is answered, never doubled."""
    found = dm.VendorCopyDeletion.objects.filter(run_id=run.pk).first()
    if found is not None:
        return found
    made_for, workspace_id = Run.objects.values_list(MADE_FOR, 'dictation__workspace_id').get(pk=run.pk)
    return dm.VendorCopyDeletion.objects.create(
        account=Run.ELEVENLABS, transcription_id='', no_id=True, workspace_id=workspace_id,
        dictation_id=made_for, run_id=run.pk, origin=dm.VendorCopyDeletion.WORKER)


def _record_hold(run, outcome):
    """The hold an account refusal sets (one per run), recorded with the run's outcome."""
    if outcome.hold not in HOLD_REASONS:
        return None
    existing = dm.DictationHold.objects.filter(run=run).first()
    return existing or dm.DictationHold.objects.create(account=run.account, reason=outcome.hold,
                                                       http_status=outcome.http_status, run=run)


UNRECORDED_ERROR = ('The answer arrived but its outcome could not be recorded (logged). The request may have reached the '
                    'vendor and been billed: it is recorded with an unknown outcome.')
UNSENT_UNRECORDED_ERROR = 'Nothing was sent; its record could not be written (logged).'


def settle(run, outcome):
    """``run`` (sending) settled with ``outcome`` in one transaction (site 1, the coder's `_finish_run`): the outcome,
    the raw answer and its sha256, latency, usage and its priced cost, the vendor's ids, any hold it sets, and the no_id
    row where leaves_unnamed_copy says so. When that write fails, _settle_unrecorded (site 2). A run no longer
    `sending` (settled meanwhile) is left as it is. One whose dictation was deleted meanwhile is recorded without what
    SCRUBBED names; the run returned then names another dictation, and its stage ends. Returns the run as now stored."""
    if not isinstance(outcome, Outcome) or outcome.state not in OUTCOME_STATES:
        raise ValueError('settle takes an Outcome whose state is succeeded, failed, unknown or not_sent.')
    try:
        with transaction.atomic():
            current = Run.objects.select_for_update().get(pk=run.pk)
            if current.state != Run.SENDING:
                log.warning('dictation run %s was settled before its outcome was recorded', run.pk)
                return current
            succeeded = outcome.state == Run.SUCCEEDED
            transcription_id = outcome.transcription_id if succeeded and readable_id(outcome.transcription_id) else ''
            body = bytes(outcome.response_bytes or b'')
            current.state = outcome.state
            current.sent = bool(current.sent and outcome.sent)
            current.http_status = outcome.http_status
            current.response_bytes = body
            current.response_sha256 = _sha256(body) if body else ''
            current.latency_ms = outcome.latency_ms
            current.usage = dict(outcome.usage or {})
            current.usage_basis = (outcome.usage_basis or '')[:200] if outcome.usage else ''
            current.cost_units = outcome.cost_units if current.sent else None
            current.transcription_id = transcription_id
            current.provider_request_id = (outcome.request_id or '')[:120]
            current.response_id = (outcome.response_id or '')[:140]
            current.returned_model = (outcome.returned_model or '')[:100]
            current.outcome = (outcome.failure_kind or outcome.state)[:20]
            current.hold_reason = (outcome.hold if outcome.hold in HOLD_REASONS else '')[:20]
            current.error = outcome.error or ''
            current.finished_at = timezone.now()
            if dm.Dictation.objects.filter(pk=current.dictation_id, state=dm.Dictation.STAND_IN).exists():
                for name, empty in SCRUBBED.items():
                    setattr(current, name, empty)
            current.save()
            _record_hold(current, outcome)
            if leaves_unnamed_copy(current.purpose, current.state, current.http_status, transcription_id):
                write_no_id(current)
        return current
    except Exception as exc:  # noqa: BLE001 - logged; the run is settled unknown with small fields instead
        # the error's type only: the answer's bytes are in the statement, and a database error can echo them (ACC-2)
        log.error('the outcome of dictation run %s could not be recorded (%s)', run.pk, type(exc).__name__)
        return _settle_unrecorded(run, outcome)


def _settle_unrecorded(run, outcome):
    """A run still `sending` whose outcome could not be written (site 2, the coder's `_settle_unrecorded`): `unknown`
    with only small fields and, for a speech run, its no_id row - the answer that arrived may have left a copy we could
    not record the id of - or `not_sent` when nothing was sent; left `sending` for the stale sweep when even that fails
    (the sweep then writes the row)."""
    unsent = outcome.state == Run.NOT_SENT and not outcome.sent
    try:
        with transaction.atomic():
            changed = Run.objects.filter(pk=run.pk, state=Run.SENDING).update(
                state=Run.NOT_SENT if unsent else Run.UNKNOWN, sent=False if unsent else True,
                http_status=outcome.http_status if isinstance(outcome.http_status, int) else None,
                outcome=Run.NOT_SENT if unsent else UNKNOWN_KIND, finished_at=timezone.now(),
                error=UNSENT_UNRECORDED_ERROR if unsent else UNRECORDED_ERROR)
            purpose = Run.objects.filter(pk=run.pk).values_list('purpose', flat=True).first()
            if changed and not unsent and leaves_unnamed_copy(purpose, Run.UNKNOWN, None):
                write_no_id(run)
    except Exception as exc:  # noqa: BLE001 - logged; the stale sweep settles a run left sending
        # the error's type only (ACC-2; SV-2 of the review repair's own attack): raised while settle's own failure is
        # handled, a traceback prints that failure too - the database's echo of the answer's bytes
        log.error('dictation run %s could not be settled after its outcome failed to record (%s)', run.pk,
                  type(exc).__name__)
    return Run.objects.filter(pk=run.pk).first() or run


def _sha256(data: bytes) -> str:
    import hashlib
    return hashlib.sha256(data).hexdigest()
