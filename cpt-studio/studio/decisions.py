"""A member's acts on the encounter's latest coding round (BUILD-SPEC 6): review decisions and answers.

Decisions (approve, reject, revoke). An owner or reviewer decides one code line of the latest round, once that round is
done (line identity, FIX-SPEC section 1). The request names the round the page showed, the line and its code: a round
that is not the latest, or a latest round not done, is refused as changed (the page reloads); a line that round does not
hold, or one holding another code, is refused too - so a decision is never recorded on a line its reviewer did not see.
- a ready or needs_review line may be approved or rejected; a needs_answer line is answered first (that starts a new
  round) and a not_supported line is never decided;
- a line with a current decision may only have it revoked, and is then decided again; an undo (revoke) names the
  decision it undoes - the id the page shows for the current decision - and is refused as changed when that is not the
  line's current decision (FIX-SPEC-2 section 5), so a page left open never undoes a decision its member did not see;
- an approval carries the review attestation for the reviewer's kind, exactly (ACKNOWLEDGEMENTS, unchanged from the
  earlier review module).
Every decision is a new CodeDecision row - append-only, ordered by studio_decision_sequence; the latest row per line is
current and a revoke clears it (state.current_decisions) - audited as decision.recorded, and the encounter state is
refreshed.

Answers. An owner or reviewer answers questions the latest round asked, once it is done: each answer names a question by
the id the customer page was given (question_id: the round's own, so a page left open on an earlier round is refused)
and has 1 to 2,000 characters. The answers are stored as CodingAnswer rows and a new round starts (trigger answers),
whose context carries every answer so far (jobs.start_round reads them all).

Retry. A failed latest round (not one stopped at the spending ceiling, which the same document would meet again) is
coded again as a new round of the current revision (jobs.retry); so is an encounter with no round at all - a record of
the earlier system - once its queued jobs of the earlier system's kinds, which today's worker never runs, are retired.

Nothing here reads the document or changes a code: the codes are Fable's (BUILD-SPEC section 0).

Diagnoses (release 3, R3-9; D430). A round coded with ICD-10 on has diagnosis lines (CodingRound.diagnoses: D1..Dn,
E1..Ek), decided one by one exactly as code lines are - the same CodeDecision table, sequence, undo rule and allowed
actions (ready and needs_review decidable; needs_answer answered first; not_supported never; a code no CodeDecision can
hold never: D-F-51) - with their own attestation (DIAGNOSIS_ACKNOWLEDGEMENTS, served by the session as
diagnosis_acknowledgement): an approval of a diagnosis line carries the diagnosis attestation, of a code line the code
attestation, never the other. On real documents (settings.SYNTHETIC_ONLY off) a person approves: an automated agent's
approval of a diagnosis, or of any line of a round whose context carried found answers (lane A's 'found'), is refused,
403, "On real documents a person approves this." (D-F-37; tested under override_settings, D-X-70). No approval is
refused for what the official list says of a code (D-F-4): the doctor decides.
"""
from __future__ import annotations

import re
import uuid
from typing import NamedTuple

from django.conf import settings
from django.db import transaction
from django.http import Http404
from django.utils import timezone

from . import audit, jobs, models, state
from .fable import answers as fable_answers
from .fable import result as fable_result

Round, Decision, Answer = models.CodingRound, models.CodeDecision, models.CodingAnswer
APPROVE, REJECT, REVOKE = Decision.APPROVE, Decision.REJECT, Decision.REVOKE
ACTIONS = (APPROVE, REJECT, REVOKE)
DECIDABLE = ('ready', 'needs_review')
MAX_NOTE_CHARS = 2000
MAX_ANSWERS = 50
# what a CodeDecision can hold (release 3: kept in studio.state, which derive reads too and which cannot import this
# module, validate-coding risk 1; the names stay here for every reader of them)
CODE_CHARS, LINE_CHARS = state.CODE_CHARS, state.LINE_CHARS
decidable_code = state.decidable_code
# PostgreSQL text cannot hold NUL, and a lone surrogate cannot be encoded at all.
UNSTORABLE = re.compile('[\x00\ud800-\udfff]')

# The review attestation an approval carries, for the reviewer's kind - the exact text. It keeps the earlier
# attestation's meaning (studio/review.py ACKNOWLEDGEMENTS until 2026-11-20); its middle sentence named documentation
# checks that no longer exist and now says what is true of the coding review (DECISIONS D355). The session serves it;
# an approval must send it back.
ACKNOWLEDGEMENTS = {
    'human': ('I read the whole source document, not only the quoted passages, and it supports this code as a '
              'service performed at this encounter. The coding review can be wrong. This synthetic review is not '
              'clinical approval or billing advice.'),
    'agent': ('I am an automated agent. I read the whole source document, not only the quoted passages, and it '
              'supports this code as a service performed at this encounter. The coding review can be wrong. This '
              'agent-executed synthetic review is not clinical approval or billing advice.'),
}
# Release 3 (R3-9): the attestation an approval of a diagnosis line carries, for the approver's kind - the exact text
# (the session serves it as diagnosis_acknowledgement; lane U).
DIAGNOSIS_ACKNOWLEDGEMENTS = {
    'human': ("I read the whole source document, not only the quoted passages, and the treating provider's "
              'documentation supports this diagnosis for this encounter. The coding review can be wrong. This synthetic '
              'review is not clinical approval or billing advice.'),
    'agent': ("I am an automated agent. I read the whole source document, not only the quoted passages, and the "
              "treating provider's documentation supports this diagnosis for this encounter. The coding review can be "
              'wrong. This agent-executed synthetic review is not clinical approval or billing advice.'),
}
# Release 3 (D-F-37): the sentence of the refusal of an automated agent's approval on real documents
PERSON_APPROVES = 'On real documents a person approves this.'

ROUND_CHANGED = 'This coding review has changed. Reload to see the latest.'
NOT_IN_ROUND = 'That code is not part of this coding review. Reload to see the latest.'
ROUND_REQUIRED = 'Name the coding review the decision was made on.'
LINE_REQUIRED = 'Name the code line to decide on.'
DECISION_REQUIRED = 'Name the decision to undo.'
DECIDED_ALREADY = 'This code already has a decision. Undo it first.'
NOT_DECIDABLE = {'needs_answer': 'Answer the question about this code first; the coding review then reads it again.',
                 'not_supported': 'A code the coding review found not supported cannot be approved or rejected.'}
ATTESTATION_REFUSED = 'The acknowledgement is not the current review attestation. Reload the page and approve again.'
NO_QUESTIONS = 'There are no questions to answer now.'
STALE_QUESTIONS = 'These questions are no longer asked. Reload the page to see the current questions.'


class Refused(Exception):
    """A decision or an answer refused: ``status`` (400 invalid input, 404 not found, 409 not now) and the member's
    sentence."""

    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status, self.message = status, message


def acknowledgement_for(user) -> str:
    """The exact attestation an approval by ``user`` carries ('' for an unknown kind, which can then approve nothing)."""
    return ACKNOWLEDGEMENTS.get(getattr(user, 'actor_kind', ''), '')


def diagnosis_acknowledgement_for(user) -> str:
    """The exact attestation an approval of a diagnosis line by ``user`` carries (release 3, R3-9; '' for an unknown
    kind, which can then approve nothing)."""
    return DIAGNOSIS_ACKNOWLEDGEMENTS.get(getattr(user, 'actor_kind', ''), '')


def allowed_actions(row, decision, can_review: bool, *, user=None, round_=None, withdrawn=None) -> list:
    """The decisions a member may record on ``row`` now (BUILD-SPEC 6): none without the reviewer role; revoke while a
    decision stands; approve and reject for a ready or needs_review line; nothing else. Release 3 (the lead's
    decisions-5, L-12): never approve to an automated agent (``user``) on a round (``round_``, the row's) carrying a
    found answer an operator withdrew (jobs.automatic_carries_withdrawn; ``withdrawn``: the withdrawn ids the caller has
    already read, as the page has, else read there) - the approval record refuses, 403 WITHDRAWN_AGENT_REFUSED, so the
    list and the refusal agree; reject stays his. Nothing is read for a person, or for a round whose context names no
    found answer. Without ``user`` and ``round_``, release 2's list."""
    if not can_review or not decidable_code(row):
        return []
    if decision is not None:
        return [REVOKE]
    if row.get('status') in DECIDABLE:
        if (getattr(user, 'actor_kind', None) == models.User.AGENT and round_ is not None
                and jobs.automatic_carries_withdrawn(round_, withdrawn)):
            return [REJECT]
        return [APPROVE, REJECT]
    return []


def _text(value, label, *, limit=MAX_NOTE_CHARS) -> str:
    """Member-supplied text: a string, or absent/null as ''; never altered - refused when it cannot be stored."""
    if value is None:
        return ''
    if not isinstance(value, str):
        raise Refused(400, f'{label} must be text.')
    if UNSTORABLE.search(value):
        raise Refused(400, f'{label} contains a NUL character or an invalid Unicode code point; remove it and try again.')
    if len(value) > limit:
        raise Refused(400, f'{label} can be at most {limit:,} characters.')
    return value


def _locked(encounter):
    return models.Encounter.objects.select_for_update().select_related('workspace').get(pk=encounter.pk)


def record(encounter, user, membership, *, round_number, line, code, action, acknowledgement='', note='',
           decision=None) -> models.CodeDecision:
    """Record ``action`` on line ``line`` (holding ``code``) of round ``round_number`` - the round the page showed,
    which must be the encounter's latest and done - by ``user`` (BUILD-SPEC 6; FIX-SPEC 1); an undo names the decision
    it undoes (``decision``: the id the page shows, which must be the line's current decision; FIX-SPEC-2 section 5).
    The line is one of the round's code lines or, from release 3, its diagnosis lines (R3-9), and an approval carries
    the attestation of its kind; on real documents an agent's approval of a diagnosis, or of any line of a round whose
    context carried found answers, is refused (D-F-37).
    Release 3: an agent never approves a line of a round carrying a found answer an operator withdrew, whoever started
    the round (403 WITHDRAWN_AGENT_REFUSED: the approval allowed_actions withholds from him, given who he is and the
    round; studio.jobs.automatic_carries_withdrawn). Refused otherwise."""
    if not isinstance(action, str) or action not in ACTIONS:
        raise Refused(400, 'Choose approve, reject or undo.')
    if not isinstance(code, str) or not code:
        raise Refused(400, 'Name the code to decide on.')
    if not isinstance(line, str) or not line:
        raise Refused(400, LINE_REQUIRED)
    if type(round_number) is not int or round_number < 1:
        raise Refused(400, ROUND_REQUIRED)
    if action == REVOKE and (not isinstance(decision, str) or not decision):
        raise Refused(400, DECISION_REQUIRED)
    note = _text(note, 'The note')
    acknowledgement = _text(acknowledgement, 'The acknowledgement')
    with transaction.atomic():
        locked = _locked(encounter)
        round_ = state.latest_round(locked)
        if round_ is None or round_.state != Round.DONE or round_.number != round_number:
            raise Refused(409, ROUND_CHANGED)
        rows = [item for item in round_.codes or () if isinstance(item, dict) and item.get('line') == line]
        # release 3 (R3-9): or one of its diagnosis lines - the same table, sequence and undo rule
        diagnoses = [item for item in (round_.diagnoses if isinstance(round_.diagnoses, list) else ())
                     if isinstance(item, dict) and item.get('line') == line]
        if len(rows) + len(diagnoses) != 1 or (rows + diagnoses)[0].get('code') != code:
            raise Refused(409, NOT_IN_ROUND)
        row = (rows + diagnoses)[0]
        current = state.current_decisions(round_).get(line)
        if action == REVOKE and (current is None or str(current.pk) != decision):
            raise Refused(409, ROUND_CHANGED)  # the page showed a decision that is no longer this line's current one
        allowed = allowed_actions(row, current, bool(membership.can_review))
        if action not in allowed:
            if current is not None:
                raise Refused(409, DECIDED_ALREADY)
            raise Refused(409, NOT_DECIDABLE.get(row.get('status'), 'This code cannot be decided here.'))
        if (action == APPROVE and not settings.SYNTHETIC_ONLY and user.actor_kind == models.User.AGENT
                and (diagnoses or (isinstance(round_.context, dict) and round_.context.get('found')))):
            raise Refused(403, PERSON_APPROVES)  # release 3 (D-F-37): on real documents a person approves
        if action == APPROVE and APPROVE not in allowed_actions(row, current, bool(membership.can_review), user=user,
                                                                round_=round_):
            # release 3 (the lead's decisions A-Q4, A-Q1 and decisions-5): a person approves; the list said so too
            raise Refused(403, WITHDRAWN_AGENT_REFUSED)
        attestation = diagnosis_acknowledgement_for(user) if diagnoses else acknowledgement_for(user)
        if action == APPROVE and (not acknowledgement or acknowledgement != attestation):
            raise Refused(400, ATTESTATION_REFUSED)
        decision = Decision.objects.create(
            encounter=locked, round=round_, line=line, code=code, action=action, reviewer=user,
            reviewer_kind=user.actor_kind, acknowledgement=acknowledgement if action == APPROVE else '', note=note)
        audit.record(locked.workspace, 'decision.recorded', encounter=locked, actor=user, decision=str(decision.pk),
                     round=str(round_.pk), number=round_.number, action=action, line=line, code=code)
        state.refresh(locked)
    decision.refresh_from_db(fields=['sequence', 'created_at'])
    return decision


# --- answers -------------------------------------------------------------------------------------------------------------

def question_id(round_, question) -> str:
    """The id a question of ``round_`` is given on the customer page: the round's own (uuid5 of the round and the
    question's place in it), so an answer from a page left open on an earlier round names no question of a later one."""
    return str(uuid.uuid5(round_.pk, str(question.get('id') if isinstance(question, dict) else '')))


def round_questions(round_) -> list:
    """[(question id, question)] of ``round_`` (its combined questions with a text that is not blank: the one test of
    it, fable.result.blank_question, under which every text the customer page drops is blank), in the order asked."""
    out = []
    for item in round_.questions or ():
        text = item.get('text') if isinstance(item, dict) else None
        if isinstance(text, str) and not fable_result.blank_question(text):
            out.append((question_id(round_, item), item))
    return out


def answer_items(value) -> list:
    """[(question id, answer text)] of a request's ``answers`` ([{question_id, text}]), validated, or Refused 400."""
    if not isinstance(value, list) or not value:
        raise Refused(400, 'Write an answer to at least one question, then send.')
    if len(value) > MAX_ANSWERS:
        raise Refused(400, f'Send at most {MAX_ANSWERS} answers at once.')
    items, seen = [], set()
    for item in value:
        if not isinstance(item, dict) or not isinstance(item.get('question_id'), str):
            raise Refused(400, 'Each answer names the question it answers.')
        text = _text(item.get('text'), 'An answer', limit=10 * Answer.MAX_CHARS).strip()
        if not text:
            raise Refused(400, 'An answer cannot be empty. Write it, or leave that question out.')
        if len(text) > Answer.MAX_CHARS:
            raise Refused(400, f'An answer can be at most {Answer.MAX_CHARS:,} characters. Shorten it, then send.')
        if item['question_id'] in seen:
            raise Refused(400, 'Answer each question once.')
        seen.add(item['question_id'])
        items.append((item['question_id'], text))
    return items


def _blocking_jobs(encounter) -> bool:
    """Whether a job keeps an encounter with no round from being coded now: one running, or one queued of a kind this
    worker runs. A job of the earlier system's kinds left queued is never run by today's worker (retry retires it)."""
    return encounter.jobs.filter(state=models.Job.RUNNING).exists() or encounter.jobs.filter(
        state=models.Job.QUEUED, kind__in=list(jobs.STAGES)).exists()


def retry_offered(encounter, round_) -> bool:
    """Whether a member may ask for the document to be coded again now: its latest round failed (not at the spending
    ceiling, which a new round of the same document would meet again) - or, release 3, was cancelled carrying a found
    answer an operator withdrew, which is retried and never resumed (jobs.retryable; the lead's decision A-Q3) -, nothing
    runs and no send of the round awaits an operator's reconcile (jobs.awaiting_reconcile: jobs.retry refuses it until
    then, FIX-SPEC 4); or it has no round at all (an earlier review) and a revision to code."""
    if round_ is None:
        return encounter.current_revision_id is not None and not _blocking_jobs(encounter)
    return (jobs.retryable(round_) and round_.failure_kind != jobs.CEILING
            and not jobs.busy(encounter) and not jobs.awaiting_reconcile(round_))


SUPERSEDED_JOB = 'Not run: the document is coded again with the current version of CPT Studio.'


def retry(encounter, user) -> models.CodingRound:
    """A member's retry (POST retry): a new round of the current revision, trigger retry - for a failed latest round, or
    (release 3) a cancelled one carrying a withdrawn found answer (jobs.retry, jobs.retryable), or for an encounter with
    no round, whose queued jobs of the earlier system's kinds are retired first (today's worker never runs them).
    Refused or jobs.Refused (the member's sentence) otherwise."""
    with transaction.atomic():
        locked = _locked(encounter)
        round_ = state.latest_round(locked)
        if round_ is None:
            if locked.current_revision_id is None:
                raise Refused(409, 'This document has nothing to code.')
            models.Job.objects.filter(encounter=locked, state=models.Job.QUEUED).exclude(
                kind__in=list(jobs.STAGES)).update(state=models.Job.CANCELLED, error=SUPERSEDED_JOB,
                                                   finished_at=timezone.now())
            return jobs.start_round(locked, locked.current_revision, Round.RETRY, user)
        if round_.state == Round.FAILED and round_.failure_kind == jobs.CEILING:
            raise Refused(409, jobs.FAILURE_TEXT[jobs.CEILING])
        return jobs.retry(locked, user)


def record_answers(encounter, user, items) -> models.CodingRound:
    """Store ``items`` (answer_items) as answers to the latest round's questions and start the next round (trigger
    answers) with every answer so far in its context, all in one transaction; Refused when the latest round is not done
    or a question is not one it asked; jobs.Refused while a job of the encounter runs. Release 3 (lane A2's refutation
    round 1, guess-0; repair round 2, D-X-95): an answer to the question of a found answer in force, to a question of a
    later round naming its lines or codes, or to any question of a round whose context carried it, replaces it
    (typed_replaces) - refused 403 for an agent on real documents, before any write (D-X-94, agent_replaces)."""
    replacing = bool(typed_replaces(encounter.pk))  # read before any lock (typed_replaces); none on release 2's data
    with transaction.atomic():
        if replacing:
            jobs.answer_hold_lock()  # shared, before the encounter's row: the order every act on found answers takes
        locked = _locked(encounter)
        round_ = state.latest_round(locked)
        if round_ is None or round_.state != Round.DONE:
            raise Refused(409, NO_QUESTIONS)
        asked = dict(round_questions(round_))
        if not asked:
            raise Refused(409, NO_QUESTIONS)
        if any(question not in asked for question, _ in items):
            raise Refused(409, STALE_QUESTIONS)
        if jobs.busy(locked):
            raise jobs.Refused(jobs.BUSY_MESSAGE)
        replaced = typed_replaces(locked.pk, round_, [asked[question] for question, _ in items]) if replacing else []
        if agent_replaces(user, replaced):
            raise Refused(403, PERSON_APPROVES)  # D-X-94: on real documents a person replaces it, before any write
        for question, text in items:
            Answer.objects.create(encounter=locked, round=round_, question=asked[question]['text'], answer=text,
                                  answered_by=user, replaces_found=_replaced_by(replaced, round_, asked[question]))
        _record_replaced(locked, user, replaced)
        audit.record(locked.workspace, 'answers.recorded', encounter=locked, actor=user, round=str(round_.pk),
                     number=round_.number, count=len(items))
        return jobs.start_round(locked, round_.revision, Round.ANSWERS, user)


# --- release 3: found answers, changes, chosen passages and the corrected date (FEATURES-SPEC R3-14; D-F-31, D-F-33,
# D-F-35 to D-F-37; rulings D-X-63, D-X-64, D-X-66 and D-X-70) ---------------------------------------------------------------
# Beside release 2's answers, the answers endpoint takes: found [{found_answer, use}] - a member's "Use" (use true) or
# "Not right" (use false); changes [{found_answer, text}] - his own answer in place of a found one; an answer's
# chosen_from - the found answer whose passage he chose in a conflict; and service_date - the date of service, corrected
# (ICD-10 on only). A send carrying none of them is release 2's and record_answers answers it exactly as release 2 does
# (release_3_send: the API routes it). Any other is record_changes', which needs no open question (D-X-64): a change, a
# "Not right" and a corrected date are each allowed alone, whenever no job of the encounter runs.
#
# Every found answer named is bound to this encounter (D-X-63): one of another encounter, of this practice or another,
# and an id that names none, is answered exactly as a document of another practice is (Http404). A found answer is IN
# FORCE while it is accepted and its latest act is a use (used, used_auto), and WITHDRAWN while its latest act is the
# operator's withdrawal (studio.operator.withdraw_found_answers).
#  - use true: an accepted found answer of the latest round, done, that nobody has acted on - never while an answer hold
#    stands (409 ANSWERS_PAUSED: the hold is read again in this transaction, after the hold's lock; D-F-36);
#  - use false ("Not right"): such a found answer, or any found answer in force, of any round;
#  - a change: a found answer in force or withdrawn, of any round - a CodingAnswer on the found answer's own round (its
#    question as asked, his text, him, replaces_found) and a CHANGED act; and every other found answer in force that his
#    answer answers there, by typed_replaces' three conditions, or that is of its round or a later round and names a
#    line or a code its question names (D-X-100, fail closed), leaves force as his typed answer takes it (D-X-99:
#    changes_replace - a CHANGED act and answers.found_changed, never replaces_found);
#  - chosen_from: a found answer of the latest round and of the answer's own question, whose passages are offered as
#    options (studio.fable.answers.options: a conflict, at least two located passages, every one's fixed rendering
#    fitting an answer; D-F-33, D-X-66), the answer's text exactly one of them (409 ROUND_CHANGED otherwise: the page
#    reloads);
#  - service_date: with ICD-10 on for the workspace (studio.features.for_workspace; 409 ROUND_CHANGED otherwise),
#    stored as user_values.service_date_corrected beside the date entered at upload, which is never overwritten (D-F-31);
#    the correction in force sent again alone is a page left open, 409 ROUND_CHANGED, and beside another field it is
#    dropped (refutation round 1, A-r1-idempotent-3). The next round's context carries it (studio.jobs.context_snapshot,
#    D-X-65), so the coder is told it and the official lists are read for it.
# None of them is recorded while a send of the latest round awaits an operator's reconcile (jobs.awaiting_reconcile;
# jobs.Refused RECONCILE_FIRST, FIX-SPEC 4): its read is not sent again before someone has looked.
# Nothing is used for a member by default: a found answer the send does not name is neither used nor rejected (D-F-35).
# With SYNTHETIC_ONLY off an agent's found and changes are refused, 403 (D-F-37; tested under override_settings, D-X-70),
# and so are his typed answers that would replace a found answer in force (D-X-94; typed_replaces, agent_replaces).
# The refusals are decisions.Refused, so their sentences reach the page (D-X-70). Then one new round of the latest
# round's revision, trigger answers, started by him (jobs.start_round). Audit rows carry ids and counts, never a date or a
# text: answers.recorded {round, number, count}, answers.found_used and answers.found_rejected {round, number, count},
# answers.found_changed {found_answer} for each change, encounter.service_date_corrected. And at a round's start after
# a switch forward (replace_unjudged; the lead's D-X-108 (3)): answers.found_unjudged {answer, found_answers, count} for
# an agent's release-2 answer on real documents that replaces none of the found answers it answers.

ANSWERS_PAUSED = 'Answers found in the document are paused; answer the question yourself.'  # spec 2.8 (D-F-36)
# An agent's found answers or changes on real documents are refused with PERSON_APPROVES, spec 2.8's one sentence for
# it (D-F-37), the constant record's diagnosis refusal uses: one constant for the two same-word refusals (A-12 of the
# lead's decisions-5).
# record's refusal of an agent's approval of a line of a round carrying a found answer an operator withdrew, whoever
# started it - automatic, or a member's own "Use" (studio.jobs.automatic_carries_withdrawn; the lead's decisions A-Q4 of
# 2026-11-28 and A-Q1 of decisions-4): on synthetic documents too, so not PERSON_APPROVES' words, which speak of real
# documents only
WITHDRAWN_AGENT_REFUSED = 'A person approves this: it was coded with a found answer CPT Studio withdrew.'
# A malformed send is refused 400 in plain words. A page that no longer matches what the server holds - a chosen passage
# that is not one of the latest round's options for that question, or a corrected date where ICD-10 is off - gets
# release 2's own refusal of a stale page, 409 ROUND_CHANGED, so the page reloads (the lead's decision A-Q2 of 2026-11-28).
FOUND_ITEM = 'Each found answer is named by its id, with use true or false.'
CHANGE_ITEM = 'Each change names the found answer it replaces and gives your answer.'
CHOSEN_ITEM = 'Each chosen passage names the found answer it was chosen from.'
FOUND_TWICE = 'Name each found answer once.'
ANSWER_ONCE = 'Answer each question once.'  # release 2's sentence (answer_items), for a question used and answered too
ICD10_ON = ('on', 'checker')  # studio.features.for_workspace's ICD-10 values that turn it on (FEATURES-SPEC R3-1)


class AnswerSend(NamedTuple):
    """A release-3 answers send as change_send validated it: items [(question id, text, chosen_from: a found answer's id
    or None)], found [(found answer id, use)], changes [(found answer id, text)] - every id in its canonical form - and
    service_date, the corrected date ('' for none)."""
    items: list
    found: list
    changes: list
    service_date: str


def release_3_send(data) -> bool:
    """Whether an answers send (the request's JSON object) carries a field of release 3: a service_date (any value but
    null - an empty one is refused, D-X-64), a found or changes that is not empty, or an answer with a chosen_from.
    Release 2's sends carry none, and record_answers answers them exactly as release 2 does."""
    if data.get('service_date') is not None:
        return True
    if any(data.get(name) is not None and data.get(name) != [] for name in ('found', 'changes')):
        return True
    items = data.get('answers')
    return isinstance(items, list) and any(
        isinstance(item, dict) and item.get('chosen_from') is not None for item in items)


def _canonical(ident) -> str:
    """A found answer's id as a send names it, in its canonical form when it is a UUID (so one found answer is never named
    twice under two spellings); as written otherwise - it then names no found answer, which _found_of answers 404."""
    try:
        return str(uuid.UUID(ident))
    except (TypeError, ValueError, AttributeError):
        return ident


def _named(value, message) -> str:
    """The found answer an item names: a non-empty string (canonical: _canonical), else Refused 400 ``message``."""
    if not isinstance(value, str) or not value:
        raise Refused(400, message)
    return _canonical(value)


def _items_of(value, message) -> list:
    """A send's found or changes: [] when absent or null, else a list of at most MAX_ANSWERS items; Refused 400
    otherwise."""
    if value is None:
        return []
    if not isinstance(value, list):
        raise Refused(400, message)
    if len(value) > MAX_ANSWERS:
        raise Refused(400, f'Send at most {MAX_ANSWERS} answers at once.')
    return value


def change_send(data, service_date='') -> AnswerSend:
    """A release-3 answers send (release_3_send) validated, or Refused 400: its answers read as release 2 reads them
    (answer_items) when there are any, each with its chosen_from (a found answer's id) or none; found as [{found_answer,
    use: true or false}] and changes as [{found_answer, text}] (the text read as an answer's: 1 to 2,000 characters once
    trimmed); every found answer named once across the three; and at least one thing to record. ``service_date``: the
    corrected date the API read ('' for none)."""
    raw = data.get('answers')
    typed = answer_items(raw) if raw is not None and raw != [] else []
    items = [(question, text, _named(item['chosen_from'], CHOSEN_ITEM) if item.get('chosen_from') is not None
              else None) for (question, text), item in zip(typed, raw)] if typed else []
    found = []
    for item in _items_of(data.get('found'), FOUND_ITEM):
        if not isinstance(item, dict) or type(item.get('use')) is not bool:
            raise Refused(400, FOUND_ITEM)
        found.append((_named(item.get('found_answer'), FOUND_ITEM), item['use']))
    changes = []
    for item in _items_of(data.get('changes'), CHANGE_ITEM):
        if not isinstance(item, dict):
            raise Refused(400, CHANGE_ITEM)
        ident = _named(item.get('found_answer'), CHANGE_ITEM)
        text = _text(item.get('text'), 'An answer', limit=10 * Answer.MAX_CHARS).strip()
        if not text:
            raise Refused(400, 'An answer cannot be empty. Write it, or leave that question out.')
        if len(text) > Answer.MAX_CHARS:
            raise Refused(400, f'An answer can be at most {Answer.MAX_CHARS:,} characters. Shorten it, then send.')
        changes.append((ident, text))
    named = [ident for ident, _ in found] + [ident for ident, _ in changes] + [chosen for *_, chosen in items if chosen]
    if len(set(named)) != len(named):
        raise Refused(400, FOUND_TWICE)
    if not (items or found or changes or service_date):
        raise Refused(400, 'Write an answer to at least one question, then send.')
    return AnswerSend(items, found, changes, service_date)


def _found_of(encounter, idents) -> dict:
    """{id: FoundAnswer} of the found answers ``idents`` name (canonical ids), each of a round of ``encounter``
    (D-X-63): any other - another encounter's, of this practice or another, or an id that names none - is the same 404 a
    document of another practice answers (access.scoped_encounter). One statement."""
    keys = {}
    for ident in idents:
        try:
            keys[uuid.UUID(ident)] = ident
        except (TypeError, ValueError, AttributeError):
            raise Http404() from None
    if not keys:
        return {}
    rows = models.FoundAnswer.objects.filter(pk__in=list(keys), round__encounter_id=encounter.pk)
    found = {keys[row.pk]: row for row in rows}
    if len(found) != len(keys):
        raise Http404()
    return found


def _last_acts(found) -> dict:
    """{found answer pk: the action of its latest act, or None when nobody has acted on it}. One statement."""
    acts = {row.pk: None for row in found.values()}
    if acts:
        for key, action in (models.FoundAnswerAction.objects.filter(found_answer_id__in=list(acts))
                            .order_by('found_answer_id', '-pk').distinct('found_answer_id')
                            .values_list('found_answer_id', 'action')):
            acts[key] = action
    return acts


def found_in_force(row, last_act) -> bool:
    """Whether the found answer ``row``, whose latest act's action is ``last_act`` (None: none), is in force: accepted,
    and its latest act a use (FEATURES-SPEC R3-12: not changed, rejected or withdrawn)."""
    return bool(row.accepted) and last_act in models.FoundAnswerAction.USES


def typed_replaces(encounter_id, round_=None, questions=None, *, skip=()) -> list:
    """Release 3 (lane A2's refutation round 1, guess-0; repair round 2, the lead's D-X-95): the found answers in force
    on the encounter (found_in_force) that his typed answers to ``questions`` - question objects of ``round_``: the
    latest round's a send's typed answers answer (round_questions), or (repair round 3, D-X-99: changes_replace) the
    question of a found answer he changes, in its own round - take out of force, but those ``skip`` names (the ids,
    str, of the found answers the send acts on itself). The practice's words win over a found answer
    (FEATURES-SPEC 2.3, 2.4 D4; D-X-95, fail closed): a found answer leaves force when he types an answer to (1) its
    question - case and white space folded, rule 5's identity (studio.fable.result._folded) -, (2) a question of a later
    round than its own naming a line or a code its question named in its round (_answers_found: structure, never
    words), or (3) any question of a round whose coder context carried it (_carried). Each is replaced as his change
    replaces it (R3-14: a CHANGED act, _record_replaced; replaces_found, _replaced_by), so no later round's context, page
    or report holds it beside his answer; more questions go back to the doctor, the safe direction. An agent's answer
    that would replace one is refused on real documents (D-X-94, agent_replaces). ``round_`` None: every one in force -
    the send's read before its locks, which takes the answer hold's lock only when one is (none on release 2's data);
    anything that puts one in force meanwhile also queues a round, which the send then refuses. Two statements at most
    (each found answer read with its round); one when the encounter has no accepted found answer."""
    rows = {str(row.pk): row for row in models.FoundAnswer.objects.filter(round__encounter_id=encounter_id,
                                                                          accepted=True).select_related('round')}
    acts = _last_acts(rows)
    in_force = [row for key, row in rows.items() if key not in skip and found_in_force(row, acts[row.pk])]
    if round_ is None:
        return in_force
    asked = [question for question in questions or () if isinstance(question, dict)]
    carried = _carried(round_)
    return [row for row in in_force if asked and (carried is None or str(row.pk) in carried
                                                  or any(_answers_found(row, round_, question) for question in asked))]


def _carried(round_):
    """D-X-95 (3): the found answers ``round_``'s coder context carried (studio.jobs.found_named, the one reader of a
    context's found entries) - or None, every one, fail closed, when they cannot be read: a context that is not an
    object, found entries that are not a list, or an entry that names no found answer, or one named twice."""
    context = round_.context
    if not isinstance(context, dict):
        return None
    entries = context.get(jobs.FOUND_KEY)
    if entries is None:
        return set()  # a round made with none in force, as every release-2 round was
    named = jobs.found_named(round_)
    return named if isinstance(entries, list) and len(named) == len(entries) else None


def _named_by(question):
    """What a round's question names, as stored (fable.result: its lines and their codes): {('line', label), ('code',
    code)} - labels and codes trimmed and upper-cased, as codes are compared -, or None when they cannot be read."""
    if not isinstance(question, dict):
        return None
    lines, codes = question.get('lines'), question.get('codes')
    if not (isinstance(lines, list) and isinstance(codes, list)
            and all(isinstance(item, str) for item in [*lines, *codes])):
        return None
    return {('line', label.strip().upper()) for label in lines} | {('code', code.strip().upper()) for code in codes}


def _answers_found(row, round_, question) -> bool:
    """D-X-95 (1) and (2): whether his answer to ``question`` (of ``round_``) answers the question of the found answer
    ``row``: the same text, folded; or ``round_`` later than ``row``'s round and the two questions naming a line or a
    code in common (_names_in_common: structure, never words; fail closed)."""
    text = question.get('text')
    if isinstance(text, str) and fable_result._folded(text) == fable_result._folded(row.question):
        return True
    return row.round.number < round_.number and _names_in_common(row, question)


def _names_in_common(row, question) -> bool:
    """D-X-95 (2)'s structure, never words: whether ``question`` and the question of the found answer ``row`` - the
    lines and codes its question (its question_key) names in its own round's questions - name a line or a code in
    common, or, fail closed, either naming none or its lines and codes unreadable. Read for his typed answer to a later
    round's question (_answers_found) and for his change, in every direction (changes_replace, D-X-100)."""
    named, theirs = _named_by(_own_question(row)), _named_by(question)
    return not named or not theirs or bool(named & theirs)


def _own_question(row):
    """The question of the found answer ``row`` as its own round stored it (the one its question_key names among the
    round's questions), or None when that cannot be read: none named so, or more than one."""
    own = row.round.questions if isinstance(row.round.questions, list) else []
    mine = [item for item in own if isinstance(item, dict) and item.get('id') == row.question_key]
    return mine[0] if len(mine) == 1 else None


def agent_replaces(user, replaced) -> bool:
    """The lead's D-X-94: whether ``user`` is an automated agent whose typed answers, on real documents
    (settings.SYNTHETIC_ONLY off), would replace a found answer in force (``replaced``: typed_replaces) - refused 403
    PERSON_APPROVES before any write, as his own act on a found answer and his change are (D-F-37); on a synthetic-only
    site it stands, as an agent's other acts do."""
    return bool(replaced) and not settings.SYNTHETIC_ONLY and getattr(user, 'actor_kind', None) == models.User.AGENT


def _replaced_by(replaced, round_, question):
    """Of ``replaced`` (typed_replaces), the found answer his answer to ``question`` (of ``round_``) replaces - the
    CodingAnswer's replaces_found: the newest whose question is that one's (folded), else the newest whose question that
    one answers by the lines and codes it names (_answers_found); None when it answers none of them - a found answer
    that leaves force only because the round's context carried it (D-X-95 (3)) is recorded by its CHANGED act alone."""
    key = fable_result._folded(question.get('text') or '')
    for rows in ([row for row in replaced if fable_result._folded(row.question) == key],
                 [row for row in replaced if _answers_found(row, round_, question)]):
        if rows:
            return max(rows, key=lambda row: (row.created_at, str(row.pk)))
    return None


def changes_replace(encounter_id, changed, *, skip=()) -> list:
    """The lead's D-X-99 (lane A2's repair round 3): the found answers in force that his changes of the found answers
    ``changed`` take out of force, each once. A change is his answer to the changed one's question in its own round, so
    typed_replaces reads it there, by D-X-95's three conditions (the same question, folded; a later round's question
    naming a line or a code; a round whose context carried it): the question as that round stored it (_own_question)
    with the text he answered (FoundAnswer.question, his CodingAnswer's) - or, fail closed, that text naming no line or
    code when the stored question cannot be read, so every found answer of an earlier round leaves force
    (_answers_found). And (the lead's D-X-100, lane A2's repair round 4: his change wins in every direction) every
    found answer in force of the changed one's own round or a later round whose question names a line or a code that
    question names - fail closed as (2): either naming none, or unreadable, matches (_names_in_common) -, so no found
    answer about the same line or code stays in force beside his answer, whichever round it came from. ``skip``:
    typed_replaces'. Two statements, then two for each change, and its round's."""
    out = []
    in_force = typed_replaces(encounter_id, skip=skip) if changed else []
    for row in changed:
        question = {**(_own_question(row) or {}), 'text': row.question}
        answered = typed_replaces(encounter_id, row.round, [question], skip=skip)
        out += [other for other in in_force if other not in out and (other in answered or (
            row.round.number <= other.round.number and _names_in_common(other, question)))]
    return out


def _record_replaced(encounter, user, replaced):
    """A CHANGED act, by ``user``, on each found answer ``replaced`` holds, and answers.found_changed for each - as
    his change of it records them."""
    for row in replaced:
        models.FoundAnswerAction.objects.create(found_answer=row, action=models.FoundAnswerAction.CHANGED, actor=user)
        audit.record(encounter.workspace, 'answers.found_changed', encounter=encounter, actor=user,
                     found_answer=str(row.pk))


FOUND_UNJUDGED = 'answers.found_unjudged'  # an agent's release-2 answer that replaced nothing (D-X-108 (3))


def _record_unjudged(encounter, unjudged):
    """The lead's D-X-108 (3), D-X-94's "listed" made real: each agent's release-2 answer on real documents that
    replace_unjudged lists, recorded where a person sees it - an answers.found_unjudged audit row on the encounter,
    which the operator's encounter page and activity list show (studio.operator, studio.console) - ids and counts
    only: the answer, the found answers it answers that stay in force, their count; written by CPT Studio (no actor),
    never by the agent. Once per answer: a later round's start lists the same answer again and records nothing more.
    Nothing is read when there is nothing to record."""
    if not unjudged:
        return
    rows = models.AuditEvent.objects.filter(encounter_id=encounter.pk, event=FOUND_UNJUDGED)
    seen = {data.get('answer') for data in rows.values_list('data', flat=True) if isinstance(data, dict)}
    for answer, named in unjudged:
        if str(answer.pk) in seen:
            continue
        seen.add(str(answer.pk))
        audit.record(encounter.workspace, FOUND_UNJUDGED, encounter=encounter, answer=str(answer.pk),
                     found_answers=sorted(str(row.pk) for row in named), count=len(named))


def replace_unjudged(encounter) -> tuple:
    """The lead's D-X-103 (lane INT's refutation round 1, records-1): D-X-95 for the answers no release-3 send judged.
    Release 2's web, after a switch-back, records a typed answer as a bare CodingAnswer - no replaces_found, no
    chosen_from, no act - so a found answer it answers stayed in force by its acts, which every reader of "in force"
    reads (found_in_force: the context's found block, the page, the holds, the reports). Each bare answer recorded after
    the latest act of a found answer in force takes out of force the found answers it answers by typed_replaces' three
    conditions - read on its own round, its question as that round stored it with that exact text, or, fail closed, its
    text alone, naming no line or code, when the round holds no one such question - whose latest act precedes it,
    recorded as his typed answer records them (_record_replaced: a CHANGED act by the answer's member and
    answers.found_changed). Release 3's own answers were judged when sent, so for them it finds nothing (a found answer
    one replaced is out of force; one it did not answer it does not answer now). An agent's answer on real documents
    replaces none (D-X-94: a person replaces a found answer there): it is listed instead, and recorded where a person
    sees it, once (_record_unjudged: answers.found_unjudged, the lead's D-X-108 (3)). Called inside jobs.start_round
    and the automatic round's transaction, ``encounter``'s row locked, before the round's context is snapshotted - so
    no coder request on release 3 after a switch forward carries a found answer the practice answered on release 2's
    web. It reads "in force" with the one rule's reader (jobs.found_answers_in_force: one statement when the encounter
    has no accepted found answer, as every encounter release 2 coded alone), and typed_replaces only for a bare answer
    recorded after a found answer in force was last acted on. (replaced, listed)."""
    in_force = jobs.found_answers_in_force(encounter.pk)
    if not in_force:
        return [], []
    latest = dict(models.FoundAnswerAction.objects.filter(found_answer_id__in=[row.pk for row in in_force])
                  .order_by('found_answer_id', '-pk').distinct('found_answer_id')
                  .values_list('found_answer_id', 'created_at'))
    if not latest:
        return [], []
    bare = (Answer.objects.filter(encounter_id=encounter.pk, replaces_found__isnull=True, chosen_from__isnull=True,
                                  answered_at__gt=min(latest.values()))
            .select_related('round', 'answered_by').order_by('answered_at', 'pk'))
    replaced, listed, unjudged = [], [], []
    for answer in bare:
        asked = [item for _, item in round_questions(answer.round) if item.get('text') == answer.question]
        question = asked[0] if len(asked) == 1 else {'text': answer.question}  # fail closed: it names no line or code
        named = [row for row in typed_replaces(encounter.pk, answer.round, [question])
                 if latest.get(row.pk) is not None and latest[row.pk] < answer.answered_at]
        if not named:
            continue
        if agent_replaces(answer.answered_by, named):
            listed += [row for row in named if row not in listed]
            unjudged.append((answer, named))
            continue
        _record_replaced(encounter, answer.answered_by, named)
        replaced += named
    _record_unjudged(encounter, unjudged)
    return replaced, listed


def _icd10_on(workspace) -> bool:
    """Whether ICD-10 is on for ``workspace``, as studio.features.for_workspace reads it (FEATURES-SPEC R3-1, D-F-55) -
    never the setting itself. Imported here, on the corrected date's path only."""
    from . import features

    icd10, _auto_answer = features.for_workspace(workspace)
    return icd10 in ICD10_ON


def chosen_answer(text: str) -> str:
    """A passage he chose in a conflict as its CodingAnswer stores it (lane INT's refutation round 1, records-3; the
    lead's D-X-104): on one line, every run of white space one space (prompts._one_line's rule), so no document text
    starts a line of release 2's "The practice answered earlier questions" block after a switch-back - release 2 copies
    a stored answer into its coder's text as it is, and only release 3's context writes it on one line. The page sends
    the option exactly (_chosen_matches), and the readers that find the chosen passage again compare on one line
    (studio.customer.is_chosen_passage), a row stored before this as the page sent it too."""
    return ' '.join(text.split())


def _chosen_matches(row, latest, question, text) -> bool:
    """Whether ``text``, an answer to the question the page names ``question`` (question_id), is exactly one of the
    options the found answer ``row`` offers (studio.fable.answers.options; D-F-33, D-X-66), ``row`` being of the latest
    round ``latest`` and of that question."""
    return (row.round_id == latest.pk and question_id(latest, {'id': row.question_key}) == question
            and text in fable_answers.options({'outcome': row.outcome, 'quotes': row.quotes}))


def record_changes(encounter, user, send) -> models.CodingRound:
    """Record a release-3 send (change_send; see above) and start the next round, in one transaction - the found answers
    in force his typed answers (typed_replaces) and his changes (changes_replace, D-X-99) answer read under the hold's
    lock, before any write, and each taken out of force once (_record_replaced). Refused: 404 for a found answer that
    is not this encounter's; 403 for an agent's found answers or changes on real documents, and for
    his typed answers that would replace a found answer in force (D-X-94: agent_replaces, before any write); 400 for a
    question both used and answered; 409 for typed answers to questions no longer asked, a use while an answer hold
    stands, (ROUND_CHANGED, as release 2 refuses a stale page) a corrected date where ICD-10 is off, the correction in
    force sent again alone when the latest round was coded with it (the round it would start reads exactly what that
    round read), a chosen passage that does not match, or a use, rejection or change the found answer's acts no longer
    allow, and (jobs.Refused) a job running, or (RECONCILE_FIRST, FIX-SPEC 4) a send of the latest round
    whose outcome is not known and no operator has reconciled - its read is not sent again before someone has looked,
    as Retry and Resume refuse it."""
    Action = models.FoundAnswerAction
    acting = bool(send.found or send.changes)
    if acting and not settings.SYNTHETIC_ONLY and getattr(user, 'actor_kind', None) == models.User.AGENT:
        raise Refused(403, PERSON_APPROVES)
    if send.service_date and not _icd10_on(encounter.workspace):
        raise Refused(409, ROUND_CHANGED)  # the page offered a correction this practice no longer allows (A-Q2)
    replacing = bool(send.items or send.changes) and bool(typed_replaces(encounter.pk))  # guess-0, D-X-99: before any lock
    with transaction.atomic():
        if acting or replacing:
            jobs.answer_hold_lock()  # shared, before the encounter's row: the order studio.jobs' answer hold gives
        locked = _locked(encounter)
        latest = state.latest_round(locked)
        found = _found_of(locked, [ident for ident, _ in send.found] + [ident for ident, _ in send.changes]
                          + [chosen for *_, chosen in send.items if chosen])
        acts = _last_acts(found)
        asked = {}
        if send.items:  # typed answers: release 2's checks, in its order (record_answers)
            if latest is None or latest.state != Round.DONE:
                raise Refused(409, NO_QUESTIONS)
            asked = dict(round_questions(latest))
            if not asked:
                raise Refused(409, NO_QUESTIONS)
            if any(question not in asked for question, *_ in send.items):
                raise Refused(409, STALE_QUESTIONS)
        if jobs.busy(locked):
            raise jobs.Refused(jobs.BUSY_MESSAGE)
        if latest is None:
            raise Refused(409, ROUND_CHANGED)
        if jobs.awaiting_reconcile(latest):
            # FIX-SPEC 4 (refutation round 1, A-r1-idempotent-0): a send of the latest round may have reached the vendor
            # with no outcome known and no operator's reconcile yet, so its read is sent again by nobody before someone
            # has looked - a change, a "Not right" or a corrected date no more than Retry and Resume, which refuse alike
            raise jobs.Refused(jobs.RECONCILE_FIRST)
        values = dict(locked.user_values) if isinstance(locked.user_values, dict) else {}
        correcting = bool(send.service_date) and values.get('service_date_corrected') != send.service_date
        if (send.service_date and not correcting and not (send.items or send.found or send.changes)
                and jobs.same_context(jobs.context_snapshot(locked), latest.context)):
            # refutation round 1 (A-r1-idempotent-3): the correction in force sent again alone - a page left open, a
            # second tab, a lost response - when the latest round was coded with it changes nothing and would pay for
            # the same reads again: release 2's refusal of a stale page, so the page reloads (R3-14: a page left open is
            # refused 409); beside another field the same date is dropped and the rest recorded. Only then (refutation
            # round 2, A-r2-clinical-3): a latest round made while ICD-10 was off, or by release 2's web after a
            # switch-back, was coded without the correction, so the round it would start reads otherwise - the same
            # correction sent alone starts it, writing neither the value nor its audit row again
            raise Refused(409, ROUND_CHANGED)
        for question, text, chosen in send.items:
            if chosen is not None and not _chosen_matches(found[chosen], latest, question, text):
                raise Refused(409, ROUND_CHANGED)  # not one of the options the latest round offers it (A-Q2)
        if any(use for _, use in send.found) and jobs.answer_hold_stands():
            raise Refused(409, ANSWERS_PAUSED)
        for ident, use in send.found:
            row = found[ident]
            fresh = (bool(row.accepted) and row.round_id == latest.pk and latest.state == Round.DONE
                     and acts[row.pk] is None)
            allowed = fresh if use else (fresh or found_in_force(row, acts[row.pk]))
            if not allowed:
                raise Refused(409, ROUND_CHANGED)
        for ident, _ in send.changes:
            row = found[ident]
            if not (found_in_force(row, acts[row.pk]) or acts[row.pk] == Action.WITHDRAWN):
                raise Refused(409, ROUND_CHANGED)
        typed_keys = {asked[question].get('id') for question, *_ in send.items}
        if any(use and found[ident].question_key in typed_keys for ident, use in send.found):
            raise Refused(400, ANSWER_ONCE)
        own = {str(row.pk) for row in found.values()}
        replaced = (typed_replaces(locked.pk, latest, [asked[question] for question, *_ in send.items], skip=own)
                    if replacing and send.items else [])
        changed = changes_replace(locked.pk, [found[ident] for ident, _ in send.changes], skip=own) if replacing else []
        leaving = replaced + [row for row in changed if row not in replaced]  # D-X-99: each found answer once
        if agent_replaces(user, leaving):
            raise Refused(403, PERSON_APPROVES)  # D-X-94: on real documents a person replaces it, before any write
        for question, text, chosen in send.items:
            Answer.objects.create(encounter=locked, round=latest, question=asked[question]['text'],
                                  answer=text if chosen is None else chosen_answer(text),
                                  answered_by=user, chosen_from=found[chosen] if chosen is not None else None,
                                  replaces_found=_replaced_by(replaced, latest, asked[question]))
        _record_replaced(locked, user, leaving)
        for ident, use in send.found:
            Action.objects.create(found_answer=found[ident], action=Action.USED if use else Action.REJECTED, actor=user)
        for ident, text in send.changes:
            row = found[ident]
            Answer.objects.create(encounter=locked, round_id=row.round_id, question=row.question, answer=text,
                                  answered_by=user, replaces_found=row)
            Action.objects.create(found_answer=row, action=Action.CHANGED, actor=user)
        if correcting:
            values['service_date_corrected'] = send.service_date  # beside service_date, never in its place
            models.Encounter.objects.filter(pk=locked.pk).update(user_values=values)
        used = sum(1 for _, use in send.found if use)
        rejected = len(send.found) - used
        if send.items:
            audit.record(locked.workspace, 'answers.recorded', encounter=locked, actor=user, round=str(latest.pk),
                         number=latest.number, count=len(send.items))
        if used:
            audit.record(locked.workspace, 'answers.found_used', encounter=locked, actor=user, round=str(latest.pk),
                         number=latest.number, count=used)
        if rejected:
            audit.record(locked.workspace, 'answers.found_rejected', encounter=locked, actor=user,
                         round=str(latest.pk), number=latest.number, count=rejected)
        for ident, _ in send.changes:
            audit.record(locked.workspace, 'answers.found_changed', encounter=locked, actor=user, found_answer=ident)
        if correcting:
            audit.record(locked.workspace, 'encounter.service_date_corrected', encounter=locked, actor=user)
        return jobs.start_round(locked, latest.revision, Round.ANSWERS, user)
