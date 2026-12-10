"""Auto mode's pick read (lane B's B2: the lead's D777, accepting BUILD-PLAN BP-13 to BP-15 and its sections 4.1 to 4.6;
agents first, D568 and D679). An Auto dictation starts with no note type: once the doctor has confirmed his words, Fable
reads which of the practice's offered note types covers exactly what he dictated - two reads that must agree - and the
doctor chooses whenever they do not, name two types or none, or cannot be made. The agent decides which type; nothing
here reads a word for its meaning: code is plumbing, storage, access and small guards on Fable's answer (exact keys,
offered ids, a quote found character for character as whole words).

Through the house's note-writer provider path, with the line check's request discipline (dictation.note.linecheck,
copied step for step): the writer of NOTE_MODE (dictation.note.request.writer: the live SDK client the coder's own
LiveCoder makes, or the replay reader keyed by the request's sha256 - tests and the free instance; disabled sends
nothing); its own job kind and run purpose (`pick_type`); the holds, an unknown send of the dictation and a send in
flight refuse; the live gate; the free token count (its audit row first); the run reserved under the dictation's lock
inside DICTATION_CEILING_USD at its worst case before any network traffic; marked sending, sent once, settled once;
never sent again automatically. Model and effort as the writer's and the check's; max_tokens as the check's.

The request (BP-15; params exactly model, max_tokens, system, messages, output_config, as the writer's; nothing of
FORBIDDEN_KEYS): PICK_SYSTEM; one text listing the candidates, one per line - `id | kind | title | printed as | its
sections in print order`, the templates' own data; the confirmed transcript as the writer reads it (one text document
titled "Dictation", `S12 | words`); and the instruction. The candidates are today's offered types of the practice
(D777's Q3: dictation.library.enabled_templates over its specialties, each held specialty's own and then the general
set). D777's Q2 - one of the practice's own specialty types wins over a general type that also covers the dictation -
is ONE sentence of PICK_SYSTEM that Fable reads, never code. Never sent: audio, the machine transcript, the typed fields
(patient, dates, place, insurance, the referring clinician), the name to print, the practice, a template's questions.
Read 2 lists the candidates REVERSED, the middle candidate of an odd list - which reversal would leave in its place -
two places on (ordered: the lead's D800 (3), after lane B's combined refutation, AUTO-ORDER-1), its schema's enums too:
no candidate stands at the same place in both reads, and no two candidates adjacent in read 1 stand adjacent in the
same order in read 2 - so a reader biased to a place, or to whichever of two neighbouring (similar) types is listed
first, does not agree with itself. A list of three cannot have both (no order of three can): there every candidate
moves and the first two stay in order, [C, A, B]. (Rotated by half the list - D795's repair of HOLLOW-2, where read 2
reversed kept an odd list's middle candidate in its place - kept the two halves' order, neighbours included.)

The TEXT FORM (BP-14; D734's: dictation.note.request.text_form): no output_config.format, the answer schema written
into the system text after D734's lead - under the json_schema format a send can end right after thinking and close as
the shortest valid answer. The schema: {first, second, quote}, `first` and `second` each an enum of "" and then the ids
in the order listed - "" FIRST, so any such collapse reads "none" and the doctor chooses - and `quote` a string. The
answer is its one text block with at most one surrounding code fence stripped (text_form_answer), read strictly
(read_answer): exactly those three keys, each a string, no key twice; `first` and `second` "" or an id this read
offered (as given: no case is folded); a named `second` never without a `first` and never the `first` again. A named
`first` needs its `quote` found character for character, as WHOLE WORDS, inside one segment of the confirmed
transcript (quoted; B2's repair, HOLLOW-1) - else the read picks nothing (UNQUOTED), and the type it named is never
offered first. The guard proves where the quote's words stand in the dictation, never that they show the type: a
whole common word passes it, so the defence against a wrong type is read 2, the writer's own fit judgment, and the
type named to the doctor before he signs (the review's "Written as" and the Sign box).

Two reads that must agree (BUILD-PLAN 4.3; the lead's D777):

| read 1                               | read 2                             | the end                               |
|--------------------------------------|------------------------------------|---------------------------------------|
| one type, its quote found            | the same type, its quote found     | PICKED: stored, write_note queued     |
| one type, its quote found            | another, two, none, unreadable, or | CHOOSING, the types either read named |
|                                      | not sent (ceiling, hold)           | offered first                         |
| two types                            | not sent                           | CHOOSING, both offered first          |
| none                                 | not sent                           | CHOOSING, the full list               |
| unreadable, unquoted, declined, too  | not sent                           | CHOOSING, the full list: a pick never |
| long, not sent (hold, ceiling, gate) |                                    | blocks his dictation                  |
| an unknown outcome                   | -                                  | waits for an operator (DS-D-12)       |

**Read 2 is a planned second read, never a resend (the lead's D777).** It is its own pick_type job and its own request,
queued by read 1's job under the dictation's lock only after read 1 succeeded, was settled and gave a clean pick (one
type, its quote found); never after an unknown, failed or unread read 1, and never a third. Each read meets every guard
of a send, sends once and counts in the dictation's spend (ARCHITECTURE.md's Truth rule 2; the DS-D-12 amendment's
dated line of 2026-12-08). An unknown outcome of either read waits for an operator: the dictation `failed` with the kind
`unknown`, as a note's unknown send leaves it, and every send of it - the write his choice queues later included - is
refused until the run is settled (dictation.jobs.reserve_run's ReconcileFirst).

Each end is applied in one transaction under the dictation's lock while it still waits for its type (an Auto dictation,
`writing`, no type stored): PICKED stores the type's id, offered version and sha256 on the dictation (the writer's stage
then holds it to them: dictation.note.stage._template_for) and queues ONE write_note job with them, the params Confirm
gives a type the doctor chose; READ_AGAIN queues read 2; CHOOSING puts the dictation in Dictation.CHOOSING ("Choose the
note type"), the named ids in the job's record; WAITS fails it `unknown`. The record (DictationJob.result, written
in that transaction and again by the loop) holds ids, kinds and booleans only: the read, its run, the types it named,
whether its quote was found, the outcome, the reason the doctor chooses and the ids offered him first. Audit rows:
`dictation.type_counting`, `type_count_failed`, `type_sending`, `type_finished`, then one of `type_read_again`,
`type_picked`, `type_asked` (with its reason) or `type_waits`. Every record this writes - the job's error and result,
audit rows, log lines - holds ids, kinds, states, counts, hashes and booleans only, never a dictated word.

pick_type(job, *, now) returns a PickOutcome, which lane W's loop settles the job with (its record the job's result).
"""
from __future__ import annotations

import hashlib
import json
import logging
import unicodedata
import uuid
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Optional

from django.conf import settings
from django.db import transaction

from studio import audit
from studio.fable import BUSY, CEILING, DECLINED, FAILED, HOLD, TOO_LONG, UNAVAILABLE, UNKNOWN, UNREADABLE
from studio.fable import pricing

from dictation import access, library
from dictation import jobs as dictation_jobs
from dictation.models import Dictation, DictationJob, DictationRun
from dictation.note import request as note_request
from dictation.note import stage as note_stage

log = logging.getLogger(__name__)

PICK_MAX_TOKENS = 16_000  # as the line check's (linecheck.CHECK_MAX_TOKENS): thinking and a short answer share it
PICK_EFFORT = 'high'  # as the writer's and the check's
REQUEST_VERSION = 'dictation-pick@1'  # DictationRun.adapter_version of a pick run
TYPES_TITLE = 'The note types to choose from. Each line: id | kind | title | printed as | its sections in print order.'
FIELD_SEPARATOR = ' | '  # a template's text never holds `|` (dictation.library's validator)
SECTION_SEPARATOR = '; '  # a section title is names only: never a `;` (dictation.library)
INSTRUCTION = 'Choose the note type for this dictation.'
# What Fable is told (BP-13 to BP-15; D777's Q2 is its one sentence on the practice's own type). Every word reaches
# Fable on the clinical path: a changed word is a new request, refuted before merge (AGENTS.md)
PICK_SYSTEM = (
    "You choose the note type for a physician's dictation. The physician has already checked the dictation and "
    "confirmed every word of it. The note types are listed one per line. A draft note is then written from the "
    "dictation in the type you choose, and the physician reads it, corrects it and signs it.\n\n"
    "Choose in `first` the type that covers exactly what was dictated: not a type broader than what was dictated, and "
    "not a type that leaves out a procedure the dictation reports in full. A type whose id begins with `general.` is "
    "offered to every practice and every other type is one of the practice's own: when one of the practice's own "
    "types and a general type both cover what was dictated, choose the practice's own type. If two types each cover "
    "it and the dictation's words do not show which, give the other in `second`. If no listed type covers it, leave "
    "`first` and `second` empty. Never guess: the physician chooses the type himself whenever you give two types or "
    "none.\n\n"
    "In `quote`, copy the words of the dictation that show what kind of note this is, exactly - the same characters "
    "in the same order - from one line of the Dictation document, without its S label. Leave `quote` empty when "
    "`first` is empty.")

# The answer's keys; "" is the answer's "none", first in each enum
FIRST = 'first'
SECOND = 'second'
QUOTE = 'quote'
ANSWER_KEYS = frozenset((FIRST, SECOND, QUOTE))
NONE_NAMED = ''
# A pick_type job's params: its read (1 or 2) and, for read 2, the type read 1 named and read 1's job
READ = 'read'
NAMED = 'named'
AFTER = 'after'
# The job's record (DictationJob.result): ids, kinds and booleans only; READ, FIRST and SECOND as above
RUN = 'run'
QUOTE_FOUND = 'quote_found'
OUTCOME = 'outcome'
KIND = 'kind'
OFFERED = 'offered'
# Its outcomes
READ_AGAIN = 'read_again'  # read 1 gave a clean pick: read 2 is queued
PICKED = 'picked'  # two reads agreed: the type is stored and its write queued
CHOOSING = Dictation.CHOOSING  # the doctor chooses the type
WAITS = 'waits'  # an unknown outcome waits for an operator
# Why the doctor chooses, beside a send's end (studio.fable's kinds)
TWO = 'two'  # a read named two types
NONE = 'none'  # a read named none
DISAGREE = 'disagree'  # read 2 named another type than read 1
UNQUOTED = 'unquoted'  # a read named a type whose quote is not found in the dictation
ANSWERED = frozenset((TWO, NONE, DISAGREE))  # the read was made and read: its job succeeded
# The params Confirm gives a write_note job of a type the doctor chose (dictation.views.transcript)
TEMPLATE_ID = 'template_id'
TEMPLATE_VERSION = 'template_version'

# DictationJob.error: fixed words only, one sentence per way a read ends without a pick
ERRORS = {
    UNAVAILABLE: 'The note type was not read: reading it is unavailable for this dictation; nothing was sent. The '
                 'doctor chooses the type.',
    HOLD: 'The note type was not read: a hold on note sends stands; nothing was sent. The doctor chooses the type.',
    CEILING: 'The note type was not read: this dictation has reached its limit; nothing was sent. The doctor chooses '
             'the type.',
    BUSY: 'The note type was not read: its request could not be counted; nothing was sent. The doctor chooses the '
          'type.',
    UNREADABLE: 'The note type read\'s answer could not be read; the doctor chooses the type.',
    UNQUOTED: 'The note type read named a type with a quote that is not whole words of one segment of the dictation; '
              'the doctor chooses the type.',
    DECLINED: 'The note type read was declined; the doctor chooses the type.',
    TOO_LONG: 'The note type read could not be finished: the answer reached its length limit; the doctor chooses the '
              'type.',
    UNKNOWN: 'The outcome of a send of this dictation is not known; it waits for an operator.',
    FAILED: 'The note type read failed; the doctor chooses the type.',
}
NOT_WAITING = 'The dictation is not waiting for its note type to be read; nothing was read or sent.'
ANSWERED_LATE = 'The dictation stopped waiting for its note type before the read answered; its answer was not used.'
IN_FLIGHT = 'Another send of this dictation is in flight; nothing was sent.'
ALREADY_RAN = 'This job already made a send; it is never sent again.'
NOT_RESERVED = 'The pick run could not be reserved; nothing was sent.'
NOT_STARTED = 'The pick run could not be marked sending; nothing was sent.'
# B2's repair, MONEY-2 (the lead's D795): a read that WAS counted, reserved and sent, and then refused - busy (HTTP 429,
# 529, an overload) or in a way that sets a hold (HTTP 401 to 404, a quota) - says it was sent; ERRORS' busy and hold
# words are those of the two ways those kinds end with nothing sent (a count that failed; a hold that stood before)
SENT_ERRORS = {
    BUSY: 'The note type read was sent and refused: the service was busy. The doctor chooses the type.',
    HOLD: 'The note type read was sent and refused, and the refusal set a hold on note sends. The doctor chooses the '
          'type.',
}
# A failed send's kinds the record keeps as they are; any other is FAILED (an unknown outcome has its own end)
FAILURE_KINDS = frozenset((DECLINED, TOO_LONG, BUSY, HOLD, FAILED, UNAVAILABLE))


@dataclass(frozen=True)
class PickOutcome:
    """What one pick_type call did, for lane W's loop (as lane T's NoteOutcome): ``state`` is DictationJob's terminal
    state; ``failure_kind`` '' or the kind the read ended with; ``error`` fixed words for DictationJob.error; ``record``
    the job's record (DictationJob.result: ids, kinds and booleans), which the loop stores."""
    state: str
    failure_kind: str = ''
    run_id: Optional[str] = None
    error: str = ''
    record: dict = field(default_factory=dict)


# --- the request (pure) -----------------------------------------------------------------------------------------------

def type_line(template) -> str:
    """One candidate as Fable reads it (BP-15): id | kind | title | printed as | its sections in print order - the
    template's own data, nothing typed."""
    return FIELD_SEPARATOR.join((template.id, template.kind, template.title, template.print_title,
                                 SECTION_SEPARATOR.join(section.title for section in template.sections)))


def types_text(types) -> str:
    """The candidates as Fable reads them: TYPES_TITLE, then one line each, in the order this read lists them."""
    return '\n'.join([TYPES_TITLE, *(type_line(template) for template in types)])


def answer_schema(ids) -> dict:
    """{first, second, quote}: `first` and `second` each an enum of "" and then ``ids`` in the order listed (so a
    collapse to the shortest valid answer reads "none" and the doctor chooses), `quote` a string; every key required,
    no other."""
    return {'type': 'object', 'additionalProperties': False, 'required': [FIRST, SECOND, QUOTE],
            'properties': {FIRST: {'type': 'string', 'enum': [NONE_NAMED, *ids]},
                           SECOND: {'type': 'string', 'enum': [NONE_NAMED, *ids]},
                           QUOTE: {'type': 'string'}}}


def schema_form(types, segments) -> note_request.NoteRequest:
    """The pick's request in the writer's json_schema form, pure - never sent: build sends its text form. ``types`` the
    candidates in the order this read lists them, and the confirmed transcript's ``segments``; RequestRefused for no
    type, a type listed twice, or a transcript the writer's own request refuses."""
    types = tuple(types)
    ids = tuple(template.id for template in types)
    if not ids:
        raise note_request.RequestRefused('there is no note type to choose from')
    if len(set(ids)) != len(ids):
        raise note_request.RequestRefused('a note type is listed twice')
    texts = note_request.segment_texts(segments)
    document = note_request.transcript_document(texts)
    params = {
        'model': note_request.NOTE_MODEL,
        'max_tokens': PICK_MAX_TOKENS,
        'system': PICK_SYSTEM,
        'messages': [{'role': 'user', 'content': [
            {'type': 'text', 'text': types_text(types)},
            {'type': 'document', 'title': note_request.DOCUMENT_TITLE,
             'source': {'type': 'text', 'media_type': note_request.TEXT_MEDIA_TYPE, 'data': document}},
            {'type': 'text', 'text': INSTRUCTION},
        ]}],
        'output_config': {'effort': PICK_EFFORT, 'format': {'type': 'json_schema', 'schema': answer_schema(ids)}},
    }
    body = note_request.canonical(params)
    return note_request.NoteRequest(params=json.loads(body), sha256=hashlib.sha256(body).hexdigest(),
                                    text_sha256=hashlib.sha256(document.encode('utf-8')).hexdigest(),
                                    template_ref='', template_sha256='', other_template_ids=ids,
                                    segment_count=len(texts))


def build(types, segments) -> note_request.NoteRequest:
    """The pick's request (see the module), pure: schema_form's request in its TEXT FORM (D734's,
    dictation.note.request.text_form: no output_config.format, the schema in the system text after its lead)."""
    return note_request.text_form(schema_form(types, segments))


def candidates(dictation) -> tuple:
    """The note types ``dictation``'s practice is offered now, in picker order - each held specialty's own, then the
    general set (dictation.library.enabled_templates over dictation.access.specialties): D777's Q3, today's offered
    types only. library.TemplateUnavailable when one of them cannot be used."""
    return library.enabled_templates(access.specialties(dictation.workspace))


def ordered(types, read) -> tuple:
    """``types`` as read ``read`` lists them: read 2 REVERSED, the middle candidate of an odd list - which reversal
    would leave in its place - moved two places on (the lead's D800 (3), AUTO-ORDER-1; after D795's rotation, B2's repair
    of HOLLOW-2): every candidate stands at another place than in read 1, in the lines and the enums alike, and no two
    candidates adjacent in read 1 stand adjacent in the same order - for every list but one of three, which no order can
    give both (every candidate moves there: [C, A, B]); one candidate alone has no other place. An even list keeps no
    pair's relative order and an odd one of five or more two pairs' (one pair kept would be two neighbours swapped back
    into their order: the least any order meeting both keeps)."""
    order = list(types)
    if read != 2:
        return tuple(order)
    order.reverse()
    if len(order) % 2 and len(order) >= 3:
        middle = order.pop(len(order) // 2)
        order.insert(min(len(order) // 2 + 2, len(order)), middle)
    return tuple(order)


def for_pick(dictation, transcript, read):
    """(request, types): read ``read`` (1 or 2) of ``dictation``'s note type from its confirmed ``transcript``, and the
    types it lists, in its order; RequestRefused, or library.TemplateUnavailable."""
    types = ordered(candidates(dictation), read)
    return build(types, transcript.segments), types


# --- the answer (plumbing only) ---------------------------------------------------------------------------------------

class _Repeated(ValueError):
    """A key given twice in one object."""


def _no_repeats(pairs):
    seen = {}
    for key, value in pairs:
        if key in seen:
            raise _Repeated('a key is given twice')
        seen[key] = value
    return seen


def _no_constant(name):
    raise ValueError('NaN and Infinity are not JSON')


def read_answer(raw, ids) -> tuple:
    """(first, second, quote) of a pick's answer text, read strictly; ValueError (or TypeError) otherwise: not one JSON
    object of exactly `first`, `second` and `quote`, each a string, no key twice; `first` or `second` neither "" nor one
    of ``ids`` (the ids this read offered, compared as given); a named `second` with no `first`, or the `first` again;
    an answer nested past what Python reads (json raises RecursionError there: the note's own reader reads it so too).
    The quote is not read here (quoted)."""
    try:
        data = json.loads(raw, object_pairs_hook=_no_repeats, parse_constant=_no_constant)
    except RecursionError:
        raise ValueError('the answer is nested past what is read') from None
    if not isinstance(data, dict) or set(data) != ANSWER_KEYS:
        raise ValueError('not the answer shape')
    first, second, quote = data[FIRST], data[SECOND], data[QUOTE]
    if not all(isinstance(value, str) for value in (first, second, quote)):
        raise ValueError('not the answer shape')
    offered = set(ids)
    if any(value != NONE_NAMED and value not in offered for value in (first, second)):
        raise ValueError('a type this read did not offer')
    if second != NONE_NAMED and (first == NONE_NAMED or second == first):
        raise ValueError('a second type with no first, or the first again')
    return first, second, quote


def quoted(quote, segments) -> bool:
    """Whether ``quote``, its surrounding white space aside, is found character for character inside one segment of the
    confirmed transcript as WHOLE WORDS (B2's repair, HOLLOW-1; the lead's D795): it begins where a word of the segment
    begins and ends where one ends - a word being a run of characters between spaces, its leading and trailing
    punctuation no part of it, as dictation.note.checks.word_key reads a word - and it holds a letter or a digit. An
    empty quote, a piece of a word or punctuation alone is found nowhere. Characters only: nothing here reads what a
    word means, so a whole common word is found wherever it was said (see the module)."""
    quote = quote.strip()
    if not any(_wordlike(character) for character in quote):
        return False
    for text in note_request.segment_texts(segments):
        at = text.find(quote)
        while at >= 0:
            if _whole(text, at, at + len(quote)):
                return True
            at = text.find(quote, at + 1)
    return False


def _wordlike(character) -> bool:
    """A letter or a digit (Unicode categories L and N)."""
    return unicodedata.category(character)[0] in 'LN'


def _whole(text, start, end) -> bool:
    """Whether text[start:end] begins and ends on a word's edge: what its first word holds before ``start``, and its
    last word after ``end``, is punctuation only (a word: a run of characters between spaces)."""
    head, tail = start, end
    while head > 0 and not text[head - 1].isspace():
        head -= 1
    while tail < len(text) and not text[tail].isspace():
        tail += 1
    return all(unicodedata.category(character).startswith('P') for character in text[head:start] + text[end:tail])


# --- the ends (under the dictation's lock) ----------------------------------------------------------------------------

def _waiting(dictation) -> bool:
    """Whether ``dictation`` waits for its note type to be read: an Auto dictation, `writing`, no type stored yet."""
    return (dictation.state == Dictation.WRITING and dictation.choose_mode == Dictation.AUTO
            and dictation.template_id == '')


def _read_of(job) -> tuple:
    """(read, named): which read a pick_type job is - 1, or 2 with the type read 1 named - from its params."""
    params = job.params if isinstance(job.params, dict) else {}
    if params.get(READ) == 2:
        named = params.get(NAMED)
        return 2, named if isinstance(named, str) else NONE_NAMED
    return 1, NONE_NAMED


def _unique(ids) -> tuple:
    """``ids`` without "" and without a repeat, in order."""
    return tuple(dict.fromkeys(item for item in ids if item))


def _record(read, outcome, *, kind='', run=None, first='', second='', found=False, offered=()) -> dict:
    return {READ: read, RUN: str(run.pk) if run is not None else '', FIRST: first, SECOND: second,
            QUOTE_FOUND: bool(found), OUTCOME: outcome, KIND: kind, OFFERED: list(offered)}


def _error_of(kind, sent) -> str:
    """The job's words for a read that ended ``kind`` without a pick: a read that was ``sent`` and refused busy or by a
    hold says it was sent (SENT_ERRORS, MONEY-2); every other end says its own words (ERRORS)."""
    return SENT_ERRORS[kind] if sent and kind in SENT_ERRORS else ERRORS.get(kind, ERRORS[FAILED])


def applied_end(job):
    """B2's repair, MONEY-1 (the lead's D795): the (state, error) a pick_type job whose end was APPLIED is ended in - its
    record (DictationJob.result), written in the end's own transaction under the dictation's lock (_apply), names the
    outcome: READ_AGAIN and PICKED succeeded; CHOOSING succeeded when the read was made and read (ANSWERED), else
    failed in its kind's words; WAITS unknown when its run was sent, else failed. None when the record names no end:
    the job died before one was applied. Lane W's stale sweep (worker.mark_stale) ends a dead worker's pick job so,
    and never fails the dictation its read already moved on - read 2 queued, the type stored and its write queued."""
    record = job.result if isinstance(job.result, dict) else {}
    outcome, kind, run = record.get(OUTCOME), record.get(KIND), record.get(RUN)
    try:
        sent = bool(run) and DictationRun.objects.filter(pk=uuid.UUID(str(run)), sent=True).exists()
    except ValueError:  # a run that is no id: no run of it was sent
        sent = False
    if outcome in (READ_AGAIN, PICKED) or (outcome == CHOOSING and kind in ANSWERED):
        return DictationJob.SUCCEEDED, ''
    if outcome == CHOOSING:
        return DictationJob.FAILED, _error_of(kind, sent)
    if outcome == WAITS:
        return (DictationJob.UNKNOWN if sent else DictationJob.FAILED), ERRORS[UNKNOWN]
    return None


def _late(run) -> PickOutcome:
    """The dictation no longer waits for its type (Discarded, or moved on by another end): nothing is applied."""
    if run is None:
        return PickOutcome(state=DictationJob.CANCELLED, error=NOT_WAITING)
    return PickOutcome(state=DictationJob.CANCELLED, run_id=str(run.pk), error=ANSWERED_LATE)


def _apply(dictation, job, record, act) -> bool:
    """``act(locked)`` and the job's ``record``, in one transaction under the dictation's lock (the lock Discard and the
    send's mark take), while it still waits for its type; False - nothing written - when it no longer does."""
    with transaction.atomic():
        locked = Dictation.objects.select_for_update().filter(pk=dictation.pk).first()
        if locked is None or not _waiting(locked):
            return False
        act(locked)
        DictationJob.objects.filter(pk=job.pk).update(result=record)
    return True


def _asked(dictation, job, read, kind, *, offered=(), run=None, first='', second='', found=False, error='',
           job_state=DictationJob.FAILED) -> PickOutcome:
    """The doctor chooses (BUILD-PLAN 4.3): ``dictation`` to CHOOSING, ``offered`` - the types the reads named, ids
    only - his to see first, audited `dictation.type_asked` with the reason ``kind``. A read that was made and read and
    named two types, none, or not read 1's (ANSWERED) succeeded; one that could not be made or read failed with its
    sentence."""
    offered = _unique(offered)
    record = _record(read, CHOOSING, kind=kind, run=run, first=first, second=second, found=found, offered=offered)

    def ask(locked):
        Dictation.objects.filter(pk=locked.pk).update(state=Dictation.CHOOSING, failure_kind='')
        audit.record(locked.workspace, 'dictation.type_asked', dictation=str(locked.pk), job=job.pk, run=record[RUN],
                     read=read, reason=kind, offered=list(offered))
    if not _apply(dictation, job, record, ask):
        return _late(run)
    if kind in ANSWERED:
        return PickOutcome(state=DictationJob.SUCCEEDED, run_id=record[RUN] or None, record=record)
    return PickOutcome(state=job_state, failure_kind=kind, run_id=record[RUN] or None,
                       error=error or ERRORS.get(kind, ERRORS[FAILED]), record=record)


def _waits(dictation, job, read, *, offered=(), run=None, job_state=DictationJob.FAILED, error='') -> PickOutcome:
    """An unknown outcome waits for an operator (DS-D-12): ``dictation`` `failed` with the kind `unknown`, as a note's
    unknown send leaves it - every send of it, the write his later choice queues included, refused until an operator
    settles the run - audited `dictation.type_waits`; ``offered``, the type read 1 named, kept in the record."""
    offered = _unique(offered)
    record = _record(read, WAITS, kind=UNKNOWN, run=run, offered=offered)

    def wait(locked):
        Dictation.objects.filter(pk=locked.pk).update(state=Dictation.FAILED, failure_kind=UNKNOWN)
        audit.record(locked.workspace, 'dictation.type_waits', dictation=str(locked.pk), job=job.pk, run=record[RUN],
                     read=read)
    if not _apply(dictation, job, record, wait):
        return _late(run)
    return PickOutcome(state=job_state, failure_kind=UNKNOWN, run_id=record[RUN] or None,
                       error=error or ERRORS[UNKNOWN], record=record)


def _read_again(dictation, job, run, first) -> PickOutcome:
    """Read 1 gave a clean pick (one type, its quote found): read 2 queued - its own pick_type job, his, naming the type
    read 1 named and read 1's job (D777: a planned second read, never a resend) - audited `dictation.type_read_again`;
    the dictation stays `writing`, no type stored."""
    record = _record(1, READ_AGAIN, run=run, first=first, found=True)

    def queue(locked):
        again = DictationJob.objects.create(dictation=locked, kind=DictationJob.PICK_TYPE,
                                            requested_by_id=job.requested_by_id,
                                            params={READ: 2, NAMED: first, AFTER: job.pk})
        audit.record(locked.workspace, 'dictation.type_read_again', dictation=str(locked.pk), job=job.pk,
                     run=str(run.pk), read_job=again.pk, template=first)
    if not _apply(dictation, job, record, queue):
        return _late(run)
    return PickOutcome(state=DictationJob.SUCCEEDED, run_id=str(run.pk), record=record)


def _picked(dictation, job, run, template) -> PickOutcome:
    """Two reads agreed: in one transaction the type's id, offered version and sha256 stored on ``dictation`` (the
    writer's stage holds the dictation to them) and ONE write_note job queued with them - his, the params Confirm gives
    a type the doctor chose - audited `dictation.type_picked`."""
    record = _record(2, PICKED, run=run, first=template.id, found=True)

    def store(locked):
        Dictation.objects.filter(pk=locked.pk).update(template_id=template.id, template_version=template.version,
                                                      template_sha256=template.sha256)
        write = DictationJob.objects.create(dictation=locked, kind=DictationJob.WRITE_NOTE,
                                            requested_by_id=job.requested_by_id,
                                            params={TEMPLATE_ID: template.id, TEMPLATE_VERSION: template.version})
        audit.record(locked.workspace, 'dictation.type_picked', dictation=str(locked.pk), job=job.pk, run=str(run.pk),
                     template=template.id, version=template.version, write_job=write.pk)
    if not _apply(dictation, job, record, store):
        return _late(run)
    return PickOutcome(state=DictationJob.SUCCEEDED, run_id=str(run.pk), record=record)


def _answered(dictation, job, read, named, run, answer, types) -> PickOutcome:
    """The end of a read Fable answered and the guards passed (BUILD-PLAN 4.3): ``answer`` (first, second), its quote
    found when it names a type."""
    first, second = answer
    found = first != NONE_NAMED
    if read == 1:
        if first and not second:
            return _read_again(dictation, job, run, first)
        if first:
            return _asked(dictation, job, read, TWO, offered=(first, second), run=run, first=first, second=second,
                          found=found)
        return _asked(dictation, job, read, NONE, run=run)
    if first == named and not second:
        return _picked(dictation, job, run, next(template for template in types if template.id == first))
    if not first:
        return _asked(dictation, job, read, NONE, offered=(named,), run=run)
    return _asked(dictation, job, read, TWO if second else DISAGREE, offered=(named, first, second), run=run,
                  first=first, second=second, found=found)


# --- the read ---------------------------------------------------------------------------------------------------------

def pick_type(job, *, now):
    """Run one pick_type job at ``now``; the PickOutcome lane W's loop settles it with (see the module)."""
    read, named = _read_of(job)
    dictation = Dictation.objects.select_related('workspace').filter(pk=job.dictation_id).first()
    if dictation is None or not _waiting(dictation):
        return PickOutcome(state=DictationJob.CANCELLED, error=NOT_WAITING)
    workspace = dictation.workspace
    try:
        types = ordered(candidates(dictation), read)
    except library.TemplateUnavailable as exc:
        log.warning('dictation %s: its note types cannot be read (%s)', dictation.pk, exc.reason)
        types = ()
    ids = tuple(template.id for template in types)
    kept = (named,) if read == 2 and named in ids else ()  # read 1's clean pick, offered first if read 2 does not agree
    # 1. the doctor's own job, and Dictation on for him now
    membership = note_stage._author_membership(dictation)
    if job.requested_by_id is None or job.requested_by_id != dictation.author_id or membership is None \
            or not access.on_for(membership):
        return _asked(dictation, job, read, UNAVAILABLE, offered=kept)
    # 2. a job sends once
    earlier = list(DictationRun.objects.filter(job_id=job.pk).values_list('state', flat=True))
    if earlier:
        log.warning('pick_type job %s already made a send; it is not sent again', job.pk)
        if any(state in (DictationRun.RESERVED, DictationRun.SENDING) for state in earlier):
            return PickOutcome(state=DictationJob.CANCELLED, error=ALREADY_RAN)
        if DictationRun.UNKNOWN in earlier:
            return _waits(dictation, job, read, offered=kept, error=ALREADY_RAN)
        return _asked(dictation, job, read, FAILED, offered=kept, error=ALREADY_RAN)
    # 3. the confirmed transcript, the practice's types (read 2's named type among them), the writer
    transcript = note_stage.confirmed_transcript(dictation)
    writer = note_request.writer()
    if transcript is None or not types or writer is None or (read == 2 and not kept):
        return _asked(dictation, job, read, UNAVAILABLE, offered=kept)
    # 4. holds; 5. an unknown send of this dictation; a send in flight
    if note_stage.note_hold_stands():
        return _asked(dictation, job, read, HOLD, offered=kept)
    if note_stage.unknown_run_stands(dictation):
        return _waits(dictation, job, read, offered=kept)
    if note_stage.send_in_flight(dictation):
        return PickOutcome(state=DictationJob.CANCELLED, error=IN_FLIGHT)
    # 6. the live gate
    if writer.mode == note_request.LIVE and note_request.live_gate_problem(dictation, job.requested_by):
        log.warning('dictation %s: its note type was not read (the live gate refused)', dictation.pk)
        return _asked(dictation, job, read, UNAVAILABLE, offered=kept)
    # 7. the request and its count
    try:
        request = build(types, transcript.segments)
    except note_request.RequestRefused as exc:
        log.warning('dictation %s: no pick request could be built (%s)', dictation.pk, exc.reason)
        return _asked(dictation, job, read, UNAVAILABLE, offered=kept)
    counted, worst = None, Decimal(0)
    if writer.endpoint:
        audit.record(workspace, 'dictation.type_counting', dictation=str(dictation.pk), job=job.pk,
                     request_sha256=request.sha256)
        counted = writer.count_input_tokens(request)
        if type(counted) is not int or counted < 1:
            audit.record(workspace, 'dictation.type_count_failed', dictation=str(dictation.pk), job=job.pk)
            return _asked(dictation, job, read, BUSY, offered=kept)
        worst = pricing.worst_case_usd(counted, PICK_MAX_TOKENS, attempts=1)
    units = note_request.usd_units(worst)
    ceiling = Decimal(settings.DICTATION_CEILING_USD)
    # 8. reserved under the dictation's lock, before any network traffic
    reserve_failed = False
    with transaction.atomic():
        locked = Dictation.objects.select_for_update().filter(pk=dictation.pk).first()
        if locked is None or not _waiting(locked):
            return PickOutcome(state=DictationJob.CANCELLED, error=NOT_WAITING)
        if note_stage.unknown_run_stands(locked):
            return _waits(locked, job, read, offered=kept)
        if note_stage.send_in_flight(locked):
            return PickOutcome(state=DictationJob.CANCELLED, error=IN_FLIGHT)
        spent = dictation_jobs.spent_usd(locked)
        if spent + worst > ceiling:
            log.info('dictation %s: the pick read was refused at the ceiling (spent %s, worst case %s)', locked.pk,
                     spent, worst)
            return _asked(locked, job, read, CEILING, offered=kept)
        try:
            with transaction.atomic():
                run = dictation_jobs.reserve_run(locked, DictationRun.PICK_TYPE, units)
                given = DictationRun.objects.filter(pk=run.pk, state=DictationRun.RESERVED, sent=False).update(
                    job=job, account=DictationRun.ANTHROPIC, adapter_version=REQUEST_VERSION,
                    request_sha256=request.sha256, request_body=request.params, text_sha256=request.text_sha256,
                    requested_model=note_request.NOTE_MODEL,
                    authorization_ref=settings.NOTE_AUTHORIZATION_REF if writer.mode == note_request.LIVE else '',
                    requested_by_id=job.requested_by_id, worst_case_units=units,
                    worst_case_basis=('counted input' if counted else 'replay: nothing billed')
                    + f'; max_tokens {PICK_MAX_TOKENS}; one attempt; studio.fable.pricing rates')
                if given != 1:
                    raise RuntimeError('the reserved pick run is not reserved')
        except dictation_jobs.SendRefused as refused:
            # the run's own refusals, read again under the lock: an unknown run, the ceiling, a hold, one in flight
            if isinstance(refused, dictation_jobs.ReconcileFirst):
                return _waits(locked, job, read, offered=kept)
            kind = CEILING if isinstance(refused, dictation_jobs.CeilingReached) else \
                HOLD if isinstance(refused, dictation_jobs.HoldStands) else None
            if kind is None:
                return PickOutcome(state=DictationJob.CANCELLED, error=IN_FLIGHT)
            return _asked(locked, job, read, kind, offered=kept)
        except Exception as exc:  # noqa: BLE001 - nothing was sent; the type alone is logged
            log.error('dictation %s: the pick run could not be reserved (%s); nothing was sent', locked.pk,
                      type(exc).__name__)
            reserve_failed = True
    if reserve_failed:
        return _asked(dictation, job, read, FAILED, offered=kept, error=NOT_RESERVED)
    # 9. marked sending under the lock, sent once, settled once
    try:
        dictation_jobs.mark_sending(run)
    except Exception as exc:  # noqa: BLE001 - nothing was sent
        log.error('dictation run %s could not be marked sending (%s); nothing was sent', run.pk, type(exc).__name__)
        note_stage._settle_reservation(run)
        return _asked(dictation, job, read, FAILED, offered=kept, run=run, error=NOT_STARTED)
    audit.record(workspace, 'dictation.type_sending', dictation=str(dictation.pk), run=str(run.pk), mode=writer.mode,
                 request_sha256=request.sha256, read=read, types=len(types))
    try:
        outcome = writer.send(request)
    except Exception as exc:  # noqa: BLE001 - a writer that raised may have sent: its outcome is unknown
        from studio.fable import client as fable_client
        log.error('the writer raised while sending pick run %s (%s)', run.pk, type(exc).__name__)
        outcome = fable_client.unknown_outcome(exc, sent=bool(writer.endpoint))
    try:
        with transaction.atomic():
            settled = dictation_jobs.settle(run, note_stage._settled_as(outcome))
    except Exception as exc:  # noqa: BLE001 - the run must not stay `sending`
        log.error('the outcome of pick run %s could not be recorded (%s)', run.pk, type(exc).__name__)
        note_stage._settle_unrecorded(run, outcome)
        return _waits(dictation, job, read, offered=kept, run=run,
                      job_state=DictationJob.UNKNOWN if outcome.sent else DictationJob.FAILED)
    if getattr(settled, 'state', None) != outcome.state:
        log.error('the outcome of pick run %s was not recorded as it came back', run.pk)
        return _waits(dictation, job, read, offered=kept, run=run,
                      job_state=DictationJob.UNKNOWN if outcome.sent else DictationJob.FAILED)
    audit.record(workspace, 'dictation.type_finished', dictation=str(dictation.pk), run=str(run.pk),
                 state=outcome.state, http_status=outcome.http_status, failure_kind=outcome.failure_kind,
                 usage=dict(outcome.usage or {}), latency_ms=outcome.latency_ms)
    # 10. the answer: read strictly, then each named first's quote found in the dictation, else no pick
    if outcome.state == 'succeeded':
        raw = note_request.text_form_answer(note_request.answer_text(outcome.message))
        try:
            if raw is None:
                raise ValueError('the answer holds no one text block')
            first, second, quote = read_answer(raw, ids)
        except (ValueError, TypeError) as exc:
            log.info('dictation %s: the pick answer was not readable (%s)', dictation.pk, type(exc).__name__)
            return _asked(dictation, job, read, UNREADABLE, offered=kept, run=run)
        if first and not quoted(quote, transcript.segments):
            return _asked(dictation, job, read, UNQUOTED, offered=kept, run=run, first=first, second=second)
        return _answered(dictation, job, read, named, run, (first, second), types)
    if outcome.state == 'unknown':
        return _waits(dictation, job, read, offered=kept, run=run, job_state=DictationJob.UNKNOWN)
    if outcome.state == 'not_sent':
        return _asked(dictation, job, read, UNAVAILABLE, offered=kept, run=run)
    kind = outcome.failure_kind if outcome.failure_kind in FAILURE_KINDS else FAILED
    return _asked(dictation, job, read, kind, offered=kept, run=run, error=_error_of(kind, outcome.sent))
