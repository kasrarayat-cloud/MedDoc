"""The encounter's derived state (BUILD-SPEC section 5), written to Encounter.state after every job, decision and answer.

Read from the latest coding round only:
- processing: it is queued or running;
- stopped: it was cancelled (a member's Stop, an expired queue, a worker that stopped mid-stage) - Resume continues it;
- failed: it failed - but other_specialty when the specialty check stopped it (failure kind SPECIALTY_STOP: the
  practice chooses Code it or Don't code it), and not_coded once the practice chose Don't code it (SPECIALTY_NOT_CODED);
- once it is done, from its final statuses and the current decisions (latest CodeDecision per line, revoke clearing
  it; FIX-SPEC 1 - two lines with one code are two lines): awaiting_answer when a line needs an answer; else
  needs_review when a needs_review line has no current approve or reject; else ready when a ready line has none; else
  reviewed when the reviewer decided every ready and needs_review line; else no_codes.
An encounter with no coding round (one recorded before this path) keeps the state it has.

Release 3 (R3-9; D430, D-F-51): a round coded with ICD-10 on also has diagnosis lines (CodingRound.diagnoses: D1..Dn,
E1..Ek), and they count as code lines do - one statement of derive reads them (diagnosis_lines) - except a diagnosis
whose code no CodeDecision can hold (decidable_code), which counts as not_supported, so it never keeps a document in
the queue. A round without diagnoses derives exactly as release 2's (tests/test_state.py keeps release 1's oracle).
The decision limits live here, where studio.decisions (which imports this module) and derive both read them.
"""
from __future__ import annotations

from typing import Optional

from django.db import transaction
from django.utils import timezone

from . import billing, models

CODE_CHARS = 8  # CodeDecision.code holds at most this many characters
LINE_CHARS = 4  # and CodeDecision.line this many (L1..L999, M1..M999, and from release 3 D1..D999, E1..E999)
PROCESSING, STOPPED, FAILED = 'processing', 'stopped', 'failed'
AWAITING_ANSWER, NEEDS_REVIEW, READY, REVIEWED, NO_CODES = (
    'awaiting_answer', 'needs_review', 'ready', 'reviewed', 'no_codes')
# The specialty check (the owner's D572; studio.specialty): a round's two failure kinds (CodingRound.failure_kind holds
# 24 characters) - stopped by the check, waiting for the practice's choice; and not coded, by the practice's choice,
# final - and the two states they read. Neither joins the review queue (its partial index is pinned to three states).
SPECIALTY_STOP, SPECIALTY_NOT_CODED = 'specialty', 'specialty_no'
OTHER_SPECIALTY, NOT_CODED = 'other_specialty', 'not_coded'
LABELS = {PROCESSING: 'Processing', STOPPED: 'Stopped', FAILED: 'Could not finish', AWAITING_ANSWER: 'Questions for you',
          NEEDS_REVIEW: 'Needs your review', READY: 'Ready for approval', REVIEWED: 'Reviewed',
          NO_CODES: 'No codes found', OTHER_SPECIALTY: 'Other specialty?', NOT_CODED: 'Not coded'}
Round, Decision = models.CodingRound, models.CodeDecision
DECIDED = (Decision.APPROVE, Decision.REJECT)


def label(state: str) -> str:
    return LABELS.get(state, state)


def latest_round(encounter) -> Optional[models.CodingRound]:
    return Round.objects.filter(encounter_id=encounter.pk).order_by('-number').first()


def decisions_of(round_) -> list[models.CodeDecision]:
    """Every decision on ``round_``, with its reviewer, in sequence order: the one query current_decisions runs (release
    2, R2-25: a document's read runs it once and derives both its state and its codes' decisions from it)."""
    return list(Decision.objects.filter(round_id=round_.pk).select_related('reviewer').order_by('sequence'))


def current_of(decisions) -> dict[str, models.CodeDecision]:
    """{line: its current decision} of ``decisions`` (decisions_of's, in sequence order): the latest row per line; a
    revoke leaves none."""
    current: dict[str, models.CodeDecision] = {}
    for decision in decisions:
        if decision.action == Decision.REVOKE:
            current.pop(decision.line, None)
        else:
            current[decision.line] = decision
    return current


def current_decisions(round_) -> dict[str, models.CodeDecision]:
    """{line: its current decision} for ``round_``: the latest row per line by sequence; a revoke leaves none."""
    return current_of(decisions_of(round_))


def decidable_code(row) -> str:
    """The code a decision on ``row`` (a round's code or diagnosis row) is recorded under, or '' when none can be: its
    code and its line must both fit a CodeDecision (studio.decisions reads it here: one rule for the decisions, the
    state and the page)."""
    code = row.get('code') if isinstance(row, dict) else None
    line = row.get('line') if isinstance(row, dict) else None
    if not (isinstance(line, str) and line.strip() and len(line) <= LINE_CHARS):
        return ''
    return code if isinstance(code, str) and code.strip() and len(code) <= CODE_CHARS else ''


def diagnosis_lines(round_) -> list:
    """The diagnosis rows of ``round_`` (release 3, R3-9) as the state counts them: as code lines, except one whose code
    no CodeDecision can hold (decidable_code), which counts as not_supported (D-F-51) - a copy, the stored row is never
    changed. An empty list for a round without diagnoses (coded with ICD-10 off, or before release 3)."""
    rows = round_.diagnoses if isinstance(round_.diagnoses, list) else []
    return [row if decidable_code(row) else {**row, 'status': 'not_supported'} for row in rows if isinstance(row, dict)]


def compute(encounter) -> Optional[str]:
    """The state ``encounter`` reads now, or None when it has no coding round."""
    return derive(latest_round(encounter))


def derive(round_, current=None) -> Optional[str]:
    """The state of an encounter whose latest coding round is ``round_`` (None when it has none): compute's rules, in
    this one place. ``current`` is that round's current decisions (current_of) when the caller has read them already;
    otherwise they are read here (release 2, R2-25)."""
    if round_ is None:
        return None
    if round_.state in (Round.QUEUED, Round.RUNNING):
        return PROCESSING
    if round_.state == Round.CANCELLED:
        return STOPPED
    if round_.state == Round.FAILED and round_.failure_kind == SPECIALTY_STOP:
        return OTHER_SPECIALTY
    if round_.state == Round.FAILED and round_.failure_kind == SPECIALTY_NOT_CODED:
        return NOT_CODED
    if round_.state != Round.DONE:
        return FAILED
    codes = [code for code in round_.codes or () if isinstance(code, dict)] + diagnosis_lines(round_)
    if any(code.get('status') == 'needs_answer' for code in codes):
        return AWAITING_ANSWER
    decided = {line for line, decision in (current if current is not None else current_decisions(round_)).items()
               if decision.action in DECIDED}
    for status, state in (('needs_review', NEEDS_REVIEW), ('ready', READY)):
        if any(code.get('status') == status and code.get('line') not in decided for code in codes):
            return state
    if any(code.get('status') in ('needs_review', 'ready') for code in codes):
        return REVIEWED
    return NO_CODES


def refresh(encounter) -> str:
    """Recompute and store Encounter.state (written only when it changed); returns the state. Release 4 (lane S0's hook;
    studio.billing is lane BC's): while billing is on, billing.settle_soon(the encounter's id) runs after the outermost
    commit - outside this lock, so the lock order stays the billing account first, then the encounter - and never when
    the refresh rolls back; it is registered robust, so a raise from it is logged and never reaches the code that
    committed (an upload's "commit failed" branch, the worker's coding path) nor stops that commit's other callbacks;
    while billing is off nothing is registered and nothing more is read."""
    with transaction.atomic():
        locked = models.Encounter.objects.select_for_update().get(pk=encounter.pk)
        state = compute(locked)
        if state is None:
            state = locked.state
        elif locked.state != state:
            models.Encounter.objects.filter(pk=locked.pk).update(state=state, updated_at=timezone.now())
        if billing.enabled():  # robust (S0's repair of its review's finding 8): a raise is logged, never the commit's
            transaction.on_commit(lambda encounter_id=locked.pk: billing.settle_soon(encounter_id), robust=True)
    encounter.state = state
    return state
