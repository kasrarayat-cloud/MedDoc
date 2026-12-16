"""The labelling read of a table note's dictation (lane B's B6b: the lead's D828 (1), after brief 9 and its check -
Fable 5.2's answer, checked by five checkers and five breakers against our code, fable9-check/RESULT.json). Every word
of the doctor's confirmed dictation is labelled by ONE Fable read, never by a position rule: which segment - which row's
thing - each stretch of it is about (`segment-<k>`, numbered in the order he starts them, a return within one leg keeping its number and
the other leg's same name a NEW segment: no cross-leg return), words that name what the next rows share (`opener`), words
about no row (`neither`), or `unsure`. The read is NOTE-BLIND: it is sent the whole transcript, each word numbered, and each table section's one-line
definition of a row - never the note, its rows, anything typed - so it depends on his words alone and one read serves
every draft of the dictation. Lane N groups the left-out words from these labels and the trace (dictation.note.checks);
the read only labels: it never answers or removes a question, and the code keeps every left-out word asked.

THE REQUEST (build): params exactly model, max_tokens, system, messages and output_config, as the note writer's; nothing
of FORBIDDEN_KEYS. The system text LABELS_SYSTEM; one text listing each table - its title, its first column's title and
what one of its rows is (the section's `table_row`, dictation-template@4; a table without one is described by its first
column's title, ROW_FALLBACK); the confirmed transcript as one text document titled "Dictation", one segment a line,
every word after its number in brackets, `S3 | [12] great [13] saphenous` (the numbers are lane N's positions,
dictation.note.checks.Transcript); the instruction. Its identity is the sha256 of its canonical JSON, and its replay key
(NOTE_MODE=replay reads the recorded answer by it); its text_sha256 is the numbered document's: his words' sha256.

THE ANSWER (structured output): {"ranges": [{"first", "last", "label", "first_word", "last_word"}]}. Read strictly
(read): a range is good when first and last are whole numbers of the transcript, first <= last, its label is
segment-<k> (k from 1), opener, neither or unsure, and its first_word and last_word echo the words at first and last (by
lane N's word keys). A good range labels its words; a word no good range covers is UNLABELED, one two cover is TWICE.
The READ is valid only when every range is good, every word is covered, and not every word is unsure (R5-READS-1's
class: an empty or partial answer is never a full read) - else it is NOT READ, `unreadable`, and labels nothing (D828
(5): every left-out word then asked one run at a time, every table row said not checked for merged or missing
segments). A word two good ranges cover stays TWICE: its own question, the rows touching it not checked.

WHEN (make, for_draft): PARKED with the check over each row - as it ships (rows checked by eye,
checks.AUTOMATIC_ROW_CHECK off) no labelling read is made, stored or made again at Sign, and a labels record reads as
none. With the parked check on: made when a draft of a template with a table section is stored - in lane T's write_note job,
after the writer's answer is read and before the draft is shown (dictation.note.stage) - and stored with the
dictation: the run of the read (DictationRun, adapter LABELS_VERSION, its request and answer as every run keeps them) is
the stored read, and each draft's act log records which run labels it (a `labels` record: {op: labels, state, kind,
run, request, document}, appended by nobody). A later draft of the same dictation (Write it again) reuses a valid read of
the same request - his words never change once a draft exists - and sends nothing. A read that was not made, or not
valid, is made ONCE MORE at once (the retry passes every gate again: an unknown run, a hold, the ceiling - so a refused
read is not sent twice, and an unknown outcome is never sent again), and once more by Sign's check (dictation.note.
linecheck, D818 (D)'s pattern). Every send by the check's discipline, step for step: the gates read again before it
(the practice's Dictation switch and the doctor, the holds, the live gate: R5-READS-3), counted (audit row first),
reserved under the dictation's lock inside DICTATION_CEILING_USD at its worst case before any network traffic, marked
sending, sent once, settled once - a run of the job that made it (write_note or check_lines), its cost counted in the
dictation's spend. Every record this writes - audit rows, log lines, the labels record - holds ids, kinds, states,
counts and hashes only.

**THE TABLE CHECKER - this module is now the checker's (lane B's B6k: the owner's D889, "then add it", by his standing
D568: independent reads that must AGREE, a Fable REFEREE for disagreements, a person only where the referee is unsure;
code is plumbing).** It REVERSES the lead's D837 (6), which planned to delete this module once the owner kept (B): its
request, reader and send discipline are the checker's plumbing (_send_one is make()'s own steps, shared). The parked
labelling read above stays parked behind checks.AUTOMATIC_ROW_CHECK, which stays False - the checker is called OUTSIDE
that gate and turns none of (A) back on.

THE CHECKER'S READ (build_check), for a TABLE note only: one Fable read (claude-fable-5-2 through the note writer's
provider path - the same account and SDK; adapter CHECK_VERSION) that NEVER sees the writer's note. It is sent the table
template's own definitions - each table's key, title, what the doctor is asked to say for it (its `speak`) and its
columns (check_definitions: true by construction, the template's words; never ROW_FALLBACK) - and the same LETTER-labelled
transcript the writer read (dictation.note.request.labelled_document, byte for byte), and it answers, for each table, the
rows it hears, each row's cells: its column, the labels of the words that say that value (the first column: the words that
name the row) and those words. No note text, no cell text, no patient, no typed word, nothing of the template's
questions. It is sent in the TEXT FORM (the lead's D734: no output_config.format, the schema written into the system text
after TEXT_FORM_LEAD, its answer one text block with one surrounding code fence stripped at most) - because under the
json_schema format the same model sometimes ends its turn right after thinking and the format closes the minimal valid
JSON, which for this read would be a table heard as having no rows (D727-D734: 20-40% of writer sends; 16 of 16 in the
text form). Its answer is read STRICTLY (read_check): every malformed answer - a key missing or extra, a table or column
the template lacks, a column twice in a row, a label this dictation does not have, labels out of order, words that do not
echo the labelled words, a word given to two cells - is NO read, never a partial one.

THE COMPARISON (disputes), code, mechanical, flags only, CELLS only: each cell the writer's draft prints is compared with
the checker's cells. ROWS ARE MATCHED BY THEIR EXACT NAME LABELS, NEVER BY VOTES (lane B's B6l: the lead's D893 P3, after
round 13's R13-WORDS-3 - B6k's vote matching let a row's two displaced values outvote its own name, so an off-by-one
pairing or two rows swapping values disputed only the names and the referee was asked a circular question): a writer row
is compared with the ONE checker row whose name cell (its first column) holds a word of the copy the writer row's name
prints - the same spoken copy of the name; when no checker row's name does, or two do (or the writer row's name prints
nothing), no row is guessed and EVERY cell of that writer row is disputed, with no copy of the checker's. A cell AGREES
when every printed word the checker gave to some cell is in its matched checker row's cell of the same column, and at
least one is: words the checker gave to no cell (an opener, a joining word, a naming word) are no evidence either way, so
a boundary is never a disagreement. Any other cell - the checker heard it in another row or column, or heard none of it
- is a DISPUTE: the writer's printed copy and the matched checker row's copy of the same column (none when it heard
none), so every value displaced onto another row's copy is a dispute of its own cell, and the referee is asked which
spoken copy holds THAT row's value (the row named by its name copy, which both readings share). Release 4.5 (the lead's
D958): the record also keeps, for each VALUE cell that agrees, the checker's own words for that value as one run of
positions (value_runs, `runs`) - the second reading a writer's bold mark is compared with, with no new send and no change
to the checker's request: a cell prints its run bold only where the two are the same run (dictation.note.checks).

THE REFEREE (build_referee), only when there are disputes, ONE Fable read per note (adapter REFEREE_VERSION): the same
labelled transcript and definitions, and for each disputed cell its table, its row (by the labelled words that name it),
its column and the two readings - A the copy the note prints, B the checker's (or none) - never which reading is whose.
It answers per cell A, B or unsure, with the labels of the reading it chose (read_referee: exactly the cells asked, each
once, the labels echoing the chosen reading exactly - else no read). The code applies it exactly (dictation.note.checks):
A - nothing changes; B with the SAME words - the cell pins to that copy (only the marks move), recorded on the draft; B
with DIFFERENT words (the printed value would change) or unsure - a must-act item for the doctor showing both (Fable,
D884: ask the doctor only when the choice changes what prints).

FAILURES are never a silent pass: a checker read that is not made or not read (refused, truncated, unreadable, over the
ceiling, a hold, an unknown outcome, ...) leaves the tables NOT double-checked - a must-act item for each row, asking him
to check it against his dictation; a referee read not made or read leaves each value-changing dispute a must-act item.

ONE AUTOMATIC RE-CHECK (lane B's B6l: the OWNER's D894 - "do your recommend" to the lead's "run the checker again once
automatically, about $0.06-0.12 per note" - a NAMED exception to the send-once rule, stage.py's and ARCHITECTURE's): (i)
a checker read that was made and FAILED - refused (declined), truncated (too_long), unreadable (not a full read) or failed
- is sent ONCE more at once, in the same job, and so is a failed referee read (the same class: the lead's reading of the
owner's choice, recorded in D894); (ii) a table draft whose check was LOST - its job ended with no record (a switch-back
to release 4.3 and back, a crash of the dictation loop) - gets its check queued ONCE more (requeue_lost_check), never
more than once per draft, and only while no act of his stands on it (an act before the record reads fail-closed, so a
check after it could not be applied) and no send of the dictation has an unknown outcome. Every re-send passes every gate
the first send passed, read again (_send_one: the switch and the doctor, a hold, the live gate; its free count with the
audit row first; under the lock no unknown run, no send in flight, the spend so far plus ITS worst case within
DICTATION_CEILING_USD - when it would not fit, no re-send); an unknown outcome, a hold, the ceiling or a closed gate is
never re-sent (the same gate would meet the same end, and an unknown outcome is reconciled first, as the house rule says).
Never a second re-send. Only when the one re-check also fails, or cannot be sent, does the fail-closed path hand every
printed row (or each value-changing dispute) to the doctor, as before. The record says what was re-sent (`resent`).
Lane B's B6m (the lead's D896 Q3, round 14's R14-GATE-1..5): the one re-check is counted per DRAFT - a read is sent once
more only while the draft has made just the one that failed, so a check lost with its re-send and queued once more never
re-sends again (_reads_made); a lost check is queued once more only through every gate a first check passes, read under
the lock (_recheck_gate: the job his and Dictation on for him, the transcript the draft was written from, the writer, no
hold, no unknown run and none in flight, the live gate, room under the ceiling) - while one stands it waits, and the next
read or tick queues it, so the re-check is never spent on a gate; a route's read queues it only while the dictation loop's
beat is fresh (its own tick always); a check the bound ends while the loop is SILENT is LOST, not refused - no record -
so it is queued once more when the loop is back (end_unclaimed_checks); a job the bound ended sends nothing more (check_table's
`still` reads the job); and no count is asked, nor its row written, for a dictation already gone (_send_one).
Lane B's B6n (the lead's D899, round 15's twelve LOWs): a record says only what happened - a re-send's row
(`dictation.table_check_resent`) and the record's `resent` are written once the re-send WAS SENT, and a re-send refused
(the job the bound ended, the ceiling, a hold, a closed gate, a failed count, a Discard) is recorded as refused in its own
words (`dictation.table_check_resend_refused`, the record's `resend_refused`: its first end and what refused it), never
as sent (_said_once_more); a read is made only when it was SENT (READ_SENT_STATES: a reservation settled not_sent is
none, so a check lost before any read was sent still gets its one re-send); the referee's read, like the checker's, is
reused when a succeeded read of exactly the same request holds a full answer (_reusable_referee) - never sent twice; and
the lost check's re-queue reads, at its ceiling gate, the worst case its send will reserve (_check_worst: the counted
request's, recorded on the job queued with the draft), never the least a read can reserve.
Lane B's B6o (the lead's D908, round 16's R16-GATE-1..3, R16-IDEN-1, R16-IDEN-2): a read is an attempt that was SENT -
what its send returned says so (Sent.made: marked sending and not settled as never sent, READ_SENT_STATES), never a
later re-read of its run, which a Discard may already have deleted; an attempt that sent nothing (its reservation or its
mark raised) is neither a failed read nor the one re-send - it is tried once more in the job, unsaid, and the first read
actually sent that fails still gets its one re-send; the lost check's re-queue gate asks room only for what the queued
job will send (_requeue_worst: a valid read it will reuse - the checker's, the referee's - reserves nothing); and the
bound's row says which way the check ended (`state_was`: queued, never taken up, or running and lost).
"""
from __future__ import annotations

import copy
import hashlib
import json
import logging
import re
from dataclasses import dataclass, field
from decimal import Decimal

from django.conf import settings
from django.db import transaction

from studio import audit
from studio.fable import BUSY, CEILING, DECLINED, FAILED, HOLD, TOO_LONG, UNAVAILABLE, UNKNOWN, UNREADABLE
from studio.fable import pricing

from dictation import access
from dictation import jobs as dictation_jobs
from dictation.models import Dictation, DictationJob, DictationRun, NoteDraft, NoteEdit
from dictation.note import checks
from dictation.note import request as note_request

log = logging.getLogger(__name__)

LABELS_VERSION = 'dictation-segment-labels@1'  # DictationRun.adapter_version of a labelling read
LABELS_MAX_TOKENS = 8_000  # thinking and the ranges share it (brief 9's check priced its worst case at 8,000)
LABELS_EFFORT = 'high'  # a safety read: as the writer's and the check's
TABLE = 'table'
LABELS = 'labels'  # the op of a draft's labels record (checks.LABELS)
READ, NOT_READ = 'read', 'not_read'
SEGMENT, OPENER, NEITHER, UNSURE = 'segment', 'opener', 'neither', 'unsure'
UNLABELED, TWICE = 'unlabeled', 'twice'
CLASSES = (SEGMENT, OPENER, NEITHER, UNSURE)
_SEGMENT_LABEL = re.compile(r'segment-([1-9][0-9]{0,3})\Z')
RANGE_KEYS = ('first', 'last', 'label', 'first_word', 'last_word')
DEFINITIONS_TITLE = ("The report's tables, one a line - the table's title, its first column's title, and what one of "
                     "its rows is:")
ROW_FALLBACK = 'One row is one {column}, then the values the doctor gives for it.'
LABELS_INSTRUCTION = 'Label every numbered word of the dictation.'
# Every word reaches Fable (the clinical generation path: refuted before merge, AGENTS.md); tests pin each by its sha256
LABELS_SYSTEM = (
    "You read a doctor's dictation of a report that holds one or more tables. In a table each row is about one segment "
    "- one place or thing he gives values for, such as one vein of one leg - which the table's first column names; the "
    "definition listed for each table says what one of its rows is. He usually names a segment, then gives its values, "
    "one segment after another, and he may say other things in between: a sentence of another part of the report, a "
    "remark, another finding.\n\n"
    "Every word of the Dictation document follows its number in brackets. Label EVERY numbered word with one label:\n"
    "- segment-1, segment-2, segment-3 and so on: the words about one segment - its name, its values, and the words he "
    "says among them, such as a filler or a correction. Number the segments in the order he starts them, 1 first. "
    "When he comes back to a segment of the same leg or side that he already gave, give its words that segment's "
    "number again. The same name said for another leg or side is always a new segment with the next number, never a "
    "return.\n"
    "- opener: words said on their own that name what the next rows share, such as a leg or a side.\n"
    "- neither: words about no row of a table - a sentence of another part of the report, a remark, another finding.\n"
    "- unsure: words you cannot label with confidence.\n\n"
    "Answer with ranges of consecutive numbers, in order, that cover every number exactly once: for each range its "
    "first and last number, its label, and its first and last word copied exactly as they follow those numbers. Do not "
    "judge whether anything he said is right or wrong. Answer only in the given format.")
LABELS_SCHEMA = {'type': 'object', 'additionalProperties': False, 'required': ['ranges'], 'properties': {
    'ranges': {'type': 'array', 'items': {
        'type': 'object', 'additionalProperties': False, 'required': list(RANGE_KEYS),
        'properties': {'first': {'type': 'integer'}, 'last': {'type': 'integer'}, 'label': {'type': 'string'},
                       'first_word': {'type': 'string'}, 'last_word': {'type': 'string'}}}}}}
# a labels record that is not made: why, by studio.fable's kinds, and the one reading's own ('the answer is not a full
# read' is UNREADABLE)
RETRIED = 'retried'


def parse_label(label):
    """(class, k) of a range's label - ('segment', k) for segment-<k>, (opener|neither|unsure, None) - or None."""
    if label in (OPENER, NEITHER, UNSURE):
        return (label, None)
    match = _SEGMENT_LABEL.match(label) if isinstance(label, str) else None
    return (SEGMENT, int(match.group(1))) if match else None


def tables_of(template) -> list:
    """The table sections of ``template`` (a dictation.library Template record), in print order."""
    return [section for section in template.sections if section.shape == TABLE]


def definitions_text(template) -> str:
    """The tables as the read is told of them: DEFINITIONS_TITLE, then a line a table - `<its title> | <its first
    column's title> | <what one of its rows is>` (its `table_row`; ROW_FALLBACK for a table without one)."""
    lines = []
    for section in tables_of(template):
        first = section.table_columns[0].title
        definition = getattr(section, 'table_row', '') or ROW_FALLBACK.format(column=first)
        lines.append(f'{section.title} | {first} | {definition}')
    return DEFINITIONS_TITLE + '\n' + '\n'.join(lines)


def transcript_of(segments):
    """Lane N's transcript of the confirmed ``segments`` (positions, word keys); RequestRefused when it cannot be read."""
    note_request.segment_texts(segments)  # the writer's own rules for a transcript a request is built from
    try:
        return checks.Transcript.read(segments)
    except checks.Unreadable:
        raise note_request.RequestRefused('the confirmed transcript cannot be read') from None


def numbered_document(transcript) -> str:
    """The Dictation document of the read: each segment a line, every word after its position in brackets."""
    return '\n'.join(f'{label} | ' + ' '.join(f'[{word.position}] {word.text}' for word in words)
                     for label, words in zip(transcript.labels, transcript.segment_words))


def document_sha256(segments) -> str:
    """His words' sha256 - of the numbered document his confirmed ``segments`` give."""
    return hashlib.sha256(numbered_document(transcript_of(segments)).encode('utf-8')).hexdigest()


def build(template, segments) -> note_request.NoteRequest:
    """The read's request for the confirmed ``segments`` under ``template`` (a library record with a table section),
    pure (see the module); RequestRefused without a table section or a readable transcript."""
    if not tables_of(template):
        raise note_request.RequestRefused('the template has no table section')
    transcript = transcript_of(segments)
    document = numbered_document(transcript)
    params = {
        'model': note_request.NOTE_MODEL,
        'max_tokens': LABELS_MAX_TOKENS,
        'system': LABELS_SYSTEM,
        'messages': [{'role': 'user', 'content': [
            {'type': 'text', 'text': definitions_text(template)},
            {'type': 'document', 'title': note_request.DOCUMENT_TITLE,
             'source': {'type': 'text', 'media_type': note_request.TEXT_MEDIA_TYPE, 'data': document}},
            {'type': 'text', 'text': LABELS_INSTRUCTION},
        ]}],
        'output_config': {'effort': LABELS_EFFORT, 'format': {'type': 'json_schema',
                                                              'schema': copy.deepcopy(LABELS_SCHEMA)}},
    }
    body = note_request.canonical(params)
    return note_request.NoteRequest(params=json.loads(body), sha256=hashlib.sha256(body).hexdigest(),
                                    text_sha256=hashlib.sha256(document.encode('utf-8')).hexdigest(),
                                    template_ref=f'{template.id}@{template.version}', template_sha256=template.sha256,
                                    other_template_ids=(), segment_count=len(transcript.labels))


@dataclass(frozen=True)
class Read:
    """A labelling answer read against the transcript: ``valid`` (a full read, see the module) or ``problem`` (why
    not: shape, range, echo, gap, unsure); ``ranges`` its good ranges, normalised {first, last, label}; ``of``
    {position: (class, k)} for EVERY position of the transcript - a segment's (SEGMENT, k), (OPENER|NEITHER|UNSURE,
    None), (UNLABELED, None) when no good range covers it, (TWICE, None) when two do."""
    valid: bool
    problem: str
    ranges: tuple = ()
    of: dict = field(default_factory=dict)


def cover_of(ranges, size) -> dict:
    """{position: (class, k)} for positions 0..``size``-1 from good ``ranges`` ({first, last, label})."""
    hits = {}
    for each in ranges:
        label = parse_label(each.get('label')) if isinstance(each, dict) else None
        first, last = (each.get('first'), each.get('last')) if isinstance(each, dict) else (None, None)
        if label is None or type(first) is not int or type(last) is not int or not 0 <= first <= last:
            continue  # a range that is no good labels nothing (read() refuses the read that holds one)
        for position in range(first, min(last, size - 1) + 1):
            hits.setdefault(position, []).append(label)
    out = {}
    for position in range(size):
        found = hits.get(position, [])
        out[position] = (UNLABELED, None) if not found else (TWICE, None) if len(found) > 1 else found[0]
    return out


def _range_problem(raw, words) -> str:
    if not isinstance(raw, dict) or set(raw) != set(RANGE_KEYS):
        return 'shape'
    first, last = raw['first'], raw['last']
    if type(first) is not int or type(last) is not int or not 0 <= first <= last < len(words):
        return 'range'
    if parse_label(raw['label']) is None:
        return 'range'
    if not isinstance(raw['first_word'], str) or not isinstance(raw['last_word'], str) \
            or checks.word_key(raw['first_word']) != words[first].key or checks.word_key(raw['last_word']) != words[last].key:
        return 'echo'
    return ''


def read(raw, transcript) -> Read:
    """The answer text ``raw`` read against ``transcript`` (lane N's): see the module. Never raises for the answer's
    own shape: a Read whose ``valid`` is False instead."""
    try:
        data = json.loads(raw)
    except (TypeError, ValueError):
        return Read(False, 'shape')
    if not isinstance(data, dict) or set(data) != {'ranges'} or not isinstance(data['ranges'], list):
        return Read(False, 'shape')
    words = transcript.words
    good, problem = [], ''
    for each in data['ranges']:
        found = _range_problem(each, words)
        if found:
            problem = problem or found
            continue
        good.append({'first': each['first'], 'last': each['last'], 'label': each['label']})
    of = cover_of(good, len(words))
    if not problem and any(cls == UNLABELED for cls, _ in of.values()):
        problem = 'gap'
    if not problem and of and all(cls == UNSURE for cls, _ in of.values()):
        problem = 'unsure'
    if not words:
        problem = problem or 'gap'
    return Read(not problem, problem, tuple(good), of)


# --- the stored read ----------------------------------------------------------------------------------------------------

def record(state, *, kind='', run=None, request_sha256='', document='', reused=False) -> dict:
    """A draft's labels record (its act log's op): which run labels it, or why none does."""
    made = {'op': LABELS, 'state': state, 'kind': kind, 'run': str(run.pk) if run is not None else '',
            'request': request_sha256, 'document': document}
    if reused:
        made['reused'] = True
    return made


def answer_of(run):
    """The answer text a settled run of the read holds (its final message as received), or None."""
    try:
        message = json.loads(bytes(run.response_bytes or b''))
    except (TypeError, ValueError):
        return None
    return note_request.answer_text(message)


def stored(run, segments) -> Read:
    """The read a stored run holds, validated again (Q3-BRK T6): the run is the read's own (LABELS_VERSION, succeeded),
    the model it answered from is the one asked, its document is his words now (one tokenizer, one numbering), and its
    answer is a full read of them; anything else - a Read with ``valid`` False."""
    if run is None or run.adapter_version != LABELS_VERSION or run.state != DictationRun.SUCCEEDED:
        return Read(False, 'run')
    if run.returned_model and run.returned_model != run.requested_model:
        return Read(False, 'model')
    try:
        transcript = transcript_of(segments)
    except note_request.RequestRefused:
        return Read(False, 'transcript')
    if run.text_sha256 != hashlib.sha256(numbered_document(transcript).encode('utf-8')).hexdigest():
        return Read(False, 'document')
    raw = answer_of(run)
    return read(raw, transcript) if raw is not None else Read(False, 'shape')


def latest_record(acts):
    """The last labels record among a draft's ``acts`` (compose.acts_of's), or None (a draft written before B6b)."""
    found = None
    for act in acts:
        if act[0] == 'edit' and isinstance(act[2], dict) and act[2].get('op') == LABELS:
            found = act[2]
    return found


def for_evaluation(dictation, acts, segments):
    """What lane N's evaluation of a draft is given of its labels (checks.evaluate's ``labels``): None for a draft with
    no labels record (written before B6b: its grouping is as it was); else (READ, ranges) when its latest record names a
    run whose read is still valid, (NOT_READ, kind) otherwise."""
    found = latest_record(acts)
    if found is None:
        return None
    if found.get('state') == READ:
        run = DictationRun.objects.filter(pk=found.get('run') or None, dictation_id=dictation.pk).first() \
            if _uuid(found.get('run')) else None
        made = stored(run, segments)
        if made.valid:
            return (READ, made.ranges)
        return (NOT_READ, UNREADABLE)
    return (NOT_READ, str(found.get('kind') or UNREADABLE))


def _uuid(value) -> bool:
    import uuid
    try:
        uuid.UUID(str(value))
    except (TypeError, ValueError):
        return False
    return True


# --- making the read ----------------------------------------------------------------------------------------------------

def gates_closed(dictation, job, writer) -> str:
    """'' when a send of the read may go now, else the kind it ends with (R5-READS-3: read again before every send):
    Dictation on for its doctor, the job his; no hold; live only, the live gate."""
    from dictation.note import stage as note_stage

    membership = note_stage._author_membership(dictation)
    if job.requested_by_id is None or job.requested_by_id != dictation.author_id or membership is None \
            or not access.on_for(membership):
        return UNAVAILABLE
    if note_stage.note_hold_stands():
        return HOLD
    if writer.mode == note_request.LIVE and note_request.live_gate_problem(dictation, job.requested_by):
        return UNAVAILABLE
    return ''


def reusable(dictation, request):
    """A succeeded run of this dictation's read of exactly ``request`` whose answer is a full read, newest first; or
    None. His words never change once a draft exists, so a valid read is never made again for them."""
    from dictation.note import stage as note_stage

    for run in DictationRun.objects.filter(dictation_id=dictation.pk, adapter_version=LABELS_VERSION,
                                           request_sha256=request.sha256, state=DictationRun.SUCCEEDED) \
            .order_by('-created_at'):
        transcript = note_stage.confirmed_transcript(dictation)
        if transcript is not None and stored(run, transcript.segments).valid:
            return run
    return None


@dataclass(frozen=True)
class Sent:
    """What one narrow read's send came to (_send_one): ``kind`` '' when it SUCCEEDED and was settled as it came back,
    else the kind its end is said by (studio.fable's kinds); ``run`` its run when one was reserved; ``outcome`` the
    writer's outcome when it was sent; ``made`` (lane B's B6o, round 16's R16-GATE-2/-3, R16-IDEN-2) whether it MADE its
    read - its run marked sending and not settled as never sent (READ_SENT_STATES), as the send itself returned it: an
    attempt refused before its mark, or whose reservation or mark raised, made none."""
    kind: str
    run: object = None
    outcome: object = None
    made: bool = False


def _read_made(outcome, *, recorded) -> bool:
    """Lane B's B6o: whether a send that reached the writer MADE its read, from what it returned - its run settled as
    ``outcome`` came back (``recorded``) is a read made unless the outcome says nothing was sent; one whose outcome could
    not be recorded as it came back is settled unknown - a read made - unless nothing was sent (stage._settle_unrecorded's
    own rule)."""
    if outcome.state != 'not_sent':
        return True
    return bool(outcome.sent) and not recorded


def _send_one(dictation, job, writer, request, *, read, adapter, max_tokens, purpose, still) -> Sent:
    """ONE send of a narrow read's ``request`` by the check's discipline, step for step (see the module): the gates read
    again before it (gates_closed: the switch and the doctor, a hold, the live gate - R5-READS-3), its free count with the
    audit row FIRST (`dictation.lines_counting`, ``read`` naming which read), under the dictation's lock ``still`` (the
    dictation, read again, still where the read belongs), no unknown run, no send in flight, the spend plus its worst
    case at ``max_tokens`` within DICTATION_CEILING_USD, the run reserved (``purpose``, adapter ``adapter``) BEFORE any
    network traffic, marked sending, sent once, settled once - a run of ``job``. The labelling read's (make) and, since
    lane B's B6k, the table checker's and the referee's (the owner's D889). Never raises for its own end."""
    from dictation.note import stage as note_stage

    gate = gates_closed(dictation, job, writer)
    if gate:
        return Sent(gate)
    # lane B's B6m (the lead's D896 Q3, round 14's R14-GATE-5): the dictation read again first - no count row is written
    # and no count asked for a dictation already gone or a read that no longer belongs (a Discard, a draft replaced, a job
    # the server's bound ended); the lock below reads it again before anything is sent
    fresh = Dictation.objects.filter(pk=dictation.pk).first()
    if fresh is None or not still(fresh):
        return Sent(UNAVAILABLE)
    workspace = dictation.workspace
    counted, worst = None, Decimal(0)
    if writer.endpoint:
        audit.record(workspace, 'dictation.lines_counting', dictation=str(dictation.pk), job=str(job.pk),
                     request_sha256=request.sha256, read=read)
        counted = writer.count_input_tokens(request)
        if type(counted) is not int or counted < 1:
            audit.record(workspace, 'dictation.lines_count_failed', dictation=str(dictation.pk), job=str(job.pk),
                         read=read)
            return Sent(BUSY)
        worst = pricing.worst_case_usd(counted, max_tokens, attempts=1)
    units = note_request.usd_units(worst)
    ceiling = Decimal(settings.DICTATION_CEILING_USD)
    with transaction.atomic():
        locked = Dictation.objects.select_for_update().filter(pk=dictation.pk).first()
        if locked is None or not still(locked):
            return Sent(UNAVAILABLE)
        if note_stage.unknown_run_stands(locked):
            return Sent(UNKNOWN)
        if note_stage.send_in_flight(locked):
            return Sent(BUSY)
        if dictation_jobs.spent_usd(locked) + worst > ceiling:
            return Sent(CEILING)
        try:
            with transaction.atomic():
                run = dictation_jobs.reserve_run(locked, purpose, units)
                given = DictationRun.objects.filter(pk=run.pk, state=DictationRun.RESERVED, sent=False).update(
                    job=job, account=DictationRun.ANTHROPIC, adapter_version=adapter,
                    request_sha256=request.sha256, request_body=request.params, text_sha256=request.text_sha256,
                    requested_model=note_request.NOTE_MODEL,
                    authorization_ref=settings.NOTE_AUTHORIZATION_REF if writer.mode == note_request.LIVE else '',
                    requested_by_id=job.requested_by_id, worst_case_units=units,
                    worst_case_basis=('counted input' if counted else 'replay: nothing billed')
                    + f'; max_tokens {max_tokens}; one attempt; studio.fable.pricing rates')
                if given != 1:
                    raise RuntimeError('the reserved read run is not reserved')
        except dictation_jobs.SendRefused as refused:
            return Sent(CEILING if isinstance(refused, dictation_jobs.CeilingReached) else
                        HOLD if isinstance(refused, dictation_jobs.HoldStands) else
                        UNKNOWN if isinstance(refused, dictation_jobs.ReconcileFirst) else BUSY)
        except Exception as exc:  # noqa: BLE001 - nothing was sent; the type alone is logged
            log.error('dictation %s: a narrow read run could not be reserved (%s); nothing was sent', locked.pk,
                      type(exc).__name__)
            return Sent(FAILED)
    try:
        dictation_jobs.mark_sending(run)
    except Exception as exc:  # noqa: BLE001 - nothing was sent
        log.error('dictation run %s could not be marked sending (%s); nothing was sent', run.pk, type(exc).__name__)
        note_stage._settle_reservation(run)
        return Sent(FAILED, run)
    audit.record(workspace, 'dictation.lines_sending', dictation=str(dictation.pk), run=str(run.pk), mode=writer.mode,
                 request_sha256=request.sha256, read=read)
    try:
        outcome = writer.send(request)
    except Exception as exc:  # noqa: BLE001 - a writer that raised may have sent: its outcome is unknown
        from studio.fable import client as fable_client
        log.error('the writer raised while sending read run %s (%s)', run.pk, type(exc).__name__)
        outcome = fable_client.unknown_outcome(exc, sent=bool(writer.endpoint))
    try:
        with transaction.atomic():
            settled = dictation_jobs.settle(run, note_stage._settled_as(outcome))
    except Exception as exc:  # noqa: BLE001 - the run must not stay `sending`
        log.error('the outcome of read run %s could not be recorded (%s)', run.pk, type(exc).__name__)
        note_stage._settle_unrecorded(run, outcome)
        return Sent(UNKNOWN, run, made=_read_made(outcome, recorded=False))
    if getattr(settled, 'state', None) != outcome.state:
        log.error('the outcome of read run %s was not recorded as it came back', run.pk)
        return Sent(UNKNOWN, run, made=_read_made(outcome, recorded=False))
    audit.record(workspace, 'dictation.lines_finished', dictation=str(dictation.pk), run=str(run.pk),
                 state=outcome.state, http_status=outcome.http_status, failure_kind=outcome.failure_kind,
                 usage=dict(outcome.usage or {}), latency_ms=outcome.latency_ms, read=read)
    if outcome.state != 'succeeded':
        from dictation.note import linecheck
        return Sent(UNKNOWN if outcome.state == 'unknown' else UNAVAILABLE if outcome.state == 'not_sent'
                    else outcome.failure_kind if outcome.failure_kind in linecheck.OUTCOME_KINDS else FAILED, run,
                    outcome, made=_read_made(outcome, recorded=True))
    return Sent('', run, outcome, made=True)


def make(dictation, job, writer, transcript, template, *, purpose, still) -> dict:
    """One labelling read sent by the check's discipline (see the module; _send_one) for ``dictation``'s confirmed
    ``transcript`` under ``template``, a run of ``job`` with ``purpose`` (write_note or check_lines); ``still(locked)`` says
    whether the dictation, read again under its lock, is still where the read belongs. Answers its labels record. Never
    raises for its own end."""
    def not_read(kind, run=None):
        return record(NOT_READ, kind=kind, run=run, request_sha256=request.sha256 if request else '',
                      document=request.text_sha256 if request else '')
    request = None
    try:
        request = build(template, transcript.segments)
    except note_request.RequestRefused:
        return not_read(UNAVAILABLE)
    sent = _send_one(dictation, job, writer, request, read=LABELS, adapter=LABELS_VERSION, max_tokens=LABELS_MAX_TOKENS,
                     purpose=purpose, still=still)
    if sent.kind:
        return not_read(sent.kind, sent.run)
    run = sent.run
    run.refresh_from_db()
    made = stored(run, transcript.segments)
    if not made.valid:
        log.info('dictation %s: the labelling read was not a full read (%s)', dictation.pk, made.problem)
        return not_read(UNREADABLE, run)
    return record(READ, run=run, request_sha256=request.sha256, document=request.text_sha256)


def for_draft(dictation, job, writer, transcript, template, *, purpose, still, again=True) -> dict:
    """The labels record of a draft of ``template`` about to be stored, or of the live draft at Sign: a valid read of
    the same request reused (nothing sent); else one read made, and - ``again`` - made ONCE MORE at once when it was not
    a full read (see the module). Never raises."""
    try:
        request = build(template, transcript.segments)
    except note_request.RequestRefused:
        return record(NOT_READ, kind=UNAVAILABLE)
    found = reusable(dictation, request)
    if found is not None:
        return record(READ, run=found, request_sha256=request.sha256, document=request.text_sha256, reused=True)
    made = make(dictation, job, writer, transcript, template, purpose=purpose, still=still)
    if made['state'] != READ and again:
        made = make(dictation, job, writer, transcript, template, purpose=purpose, still=still)
    return made


# === THE TABLE CHECKER (lane B's B6k: the owner's D889; see the module) ==============================================

CHECK_VERSION = 'dictation-table-check@1'  # DictationRun.adapter_version of the checker's read
REFEREE_VERSION = 'dictation-table-referee@1'  # DictationRun.adapter_version of the referee's read
CHECK_MAX_TOKENS = 16_000  # thinking and the answer share it - the line check's figure (a safety read; a cut answer
REFEREE_MAX_TOKENS = 16_000  # is no read, and the doctor then checks each row himself)
CHECK_EFFORT = 'high'  # a safety read: as the writer's and the line check's
TABLE_CHECK = 'table_check'  # the op of the check's record (dictation.note.checks.TABLE_CHECK) and its reads' audit name
REFEREE_READ = 'table_referee'
CHECKED, NOT_CHECKED = 'checked', 'not_checked'
# a dispute's answer: the referee's A (the note's copy), B (the checker's), unsure - or none, when no referee answer stands
WRITER_COPY, CHECKER_COPY, UNSURE_COPY, NO_ANSWER = 'writer', 'checker', 'unsure', 'none'
ANSWERS = (WRITER_COPY, CHECKER_COPY, UNSURE_COPY, NO_ANSWER)
COPY_A, COPY_B = 'A', 'B'
NO_COPY = 'none'
NO_NAME = 'a row whose name is not printed'
# Every word reaches Fable (the clinical generation path: refuted before merge, AGENTS.md); tests pin each by its sha256
TABLES_TITLE = ("The report's tables, one a line - its key, its title, what the doctor is asked to say for it, and its "
                "columns (key = title); the first column names the row:")
CHECK_INSTRUCTION = "List each table's rows as the doctor dictated them, with the labels and the words of each value."
CHECK_SYSTEM = (
    "You read a doctor's dictation of a report that holds one or more tables, to say which of his words give each value "
    "of each table. You never see the note written from it.\n\n"
    "Each word of the Dictation document carries a label in square brackets just before it - letters only, numbering "
    "the whole dictation in order (for example [ai]Reflux [aj]of). A label is not part of a word.\n\n"
    "Each row of a table is one thing the doctor gave values for - such as one vein segment of one leg - named in the "
    "table's first column; each other column is one kind of value he gives for it. For each table, list its rows in the "
    "order he said them. For each row give one cell for each column he said something for in that row: `column` the "
    "column's key; `tags` the labels of the words that say that value, in order - for the first column, the words that "
    "name the row; and `words` those words, copied exactly as they follow their labels. A column he said nothing for in "
    "a row has no cell there, and a table he said nothing for has no rows, because a cell stands for words he said. A "
    "word belongs to at most one cell; words said once for several rows belong to the first row they open. When the same "
    "words were said more than once, the labels are how you say which time you mean: give each row the copy he said for "
    "that row. Do not judge whether anything he said is right or wrong.")
REFEREE_TITLE = ("The cells two readings of the dictation disagree on, one a line - an id, the table, the row (the "
                 "labelled words that name it), the column, then reading A and reading B: each the labelled words it "
                 "gives as that cell's value, or none:")
REFEREE_INSTRUCTION = 'For each listed cell, say which reading gives the words the doctor said for that row and column.'
REFEREE_SYSTEM = (
    "You settle disagreements between two readings of a doctor's dictation of a report that holds one or more tables.\n\n"
    "Each word of the Dictation document carries a label in square brackets just before it - letters only, numbering "
    "the whole dictation in order (for example [ai]Reflux [aj]of). A label is not part of a word.\n\n"
    "Each row of a table is one thing the doctor gave values for - such as one vein segment of one leg - named in the "
    "table's first column; each other column is one kind of value he gives for it. For each listed cell, two readings "
    "of the dictation name different words as its value, or one of them names none. Decide from the dictation alone "
    "which reading gives the words he said for that row and that column: `copy` A or B - B when it names none and he "
    "said no value for that row and column - or `unsure` when the dictation does not settle it, because a doctor then "
    "checks it himself. With A or B give in `tags` the labels of that reading's words exactly as listed (none for a "
    "reading that names none); with unsure give none. Do not judge whether anything he said is right or wrong.")


def check_definitions(template) -> str:
    """The tables as the checker and the referee are told of them: TABLES_TITLE, then a line a table - `<key> | <title> |
    <what the doctor is asked to say for it: its speak> | <key> = <title>; ...` - the template's own words (true by
    construction; never ROW_FALLBACK)."""
    lines = []
    for section in tables_of(template):
        columns = '; '.join(f'{column.key} = {column.title}' for column in section.table_columns)
        lines.append(f'{section.key} | {section.title} | {section.speak} | {columns}')
    return TABLES_TITLE + '\n' + '\n'.join(lines)


def check_schema(template) -> dict:
    """The checker's answer: {tables: {<each table's key>: {rows: [{cells: [{column, tags, words}]}]}}} - every object
    closed, every property required, a row of at least one cell, a cell's column an enum of ITS OWN table's columns (no
    union); `tags` before `words` in both orders a writer writes keys in (alphabetical, and `required`), as the writer's
    citation-first sources (lane B's B6j)."""
    properties = {}
    for section in tables_of(template):
        cell = {'type': 'object', 'additionalProperties': False, 'required': ['column', 'tags', 'words'],
                'properties': {'column': {'type': 'string', 'enum': [column.key for column in section.table_columns]},
                               'tags': {'type': 'array', 'items': {'type': 'string'}}, 'words': {'type': 'string'}}}
        row = {'type': 'object', 'additionalProperties': False, 'required': ['cells'],
               'properties': {'cells': {'type': 'array', 'minItems': 1, 'items': cell}}}
        properties[section.key] = {'type': 'object', 'additionalProperties': False, 'required': ['rows'],
                                   'properties': {'rows': {'type': 'array', 'items': row}}}
    return {'type': 'object', 'additionalProperties': False, 'required': ['tables'],
            'properties': {'tables': {'type': 'object', 'additionalProperties': False, 'required': list(properties),
                                      'properties': properties}}}


def _text_form_system(system, answer_schema) -> str:
    """A read's system text in the TEXT FORM (the lead's D734; dictation.note.request.text_form's layout): the system,
    a blank line, TEXT_FORM_LEAD, a line feed and the schema as compact JSON."""
    return (system + '\n\n' + note_request.TEXT_FORM_LEAD + '\n'
            + json.dumps(answer_schema, ensure_ascii=False, separators=(',', ':')))


def _narrow_request(template, texts, system, answer_schema, parts, max_tokens) -> note_request.NoteRequest:
    """A note-blind narrow read of the table note's labelled transcript: params exactly model, max_tokens, system,
    messages and output_config ({effort} only: the text form), nothing of FORBIDDEN_KEYS; its identity the sha256 of its
    canonical JSON; its text_sha256 the labelled document's (the writer's own document's)."""
    document = note_request.labelled_document(texts)
    params = {
        'model': note_request.NOTE_MODEL,
        'max_tokens': max_tokens,
        'system': _text_form_system(system, answer_schema),
        'messages': [{'role': 'user', 'content': [
            {'type': 'text', 'text': check_definitions(template)},
            {'type': 'document', 'title': note_request.DOCUMENT_TITLE,
             'source': {'type': 'text', 'media_type': note_request.TEXT_MEDIA_TYPE, 'data': document}},
            *({'type': 'text', 'text': part} for part in parts),
        ]}],
        'output_config': {'effort': CHECK_EFFORT},
    }
    if note_request.forbidden_keys_in(params):
        raise note_request.RequestRefused('a table key names a key no request carries')
    body = note_request.canonical(params)
    return note_request.NoteRequest(params=json.loads(body), sha256=hashlib.sha256(body).hexdigest(),
                                    text_sha256=hashlib.sha256(document.encode('utf-8')).hexdigest(),
                                    template_ref=f'{template.id}@{template.version}', template_sha256=template.sha256,
                                    other_template_ids=(), segment_count=len(texts))


def build_check(template, segments) -> note_request.NoteRequest:
    """The checker's request for the confirmed ``segments`` under ``template`` (a library record with a table section),
    pure (see the module): the definitions, the labelled Dictation document, CHECK_INSTRUCTION; RequestRefused without a
    table section or a readable transcript."""
    if not tables_of(template):
        raise note_request.RequestRefused('the template has no table section')
    return _narrow_request(template, note_request.segment_texts(segments), CHECK_SYSTEM, check_schema(template),
                           (CHECK_INSTRUCTION,), CHECK_MAX_TOKENS)


def label_positions(transcript) -> dict:
    """{label: position} of every word of ``transcript`` (lane N's), each label as the writer's and the checker's
    document print it (dictation.note.request.word_label)."""
    return {note_request.word_label(word.position): word.position for word in transcript.words}


def _strict(text):
    """``text`` read as JSON strictly (no repeated key, no NaN or Infinity), or None."""
    def pairs(items):
        seen = {}
        for key, value in items:
            if key in seen:
                raise ValueError('repeated key')
            seen[key] = value
        return seen

    def constant(name):
        raise ValueError(name)
    if not isinstance(text, str):
        return None
    try:
        return json.loads(text, object_pairs_hook=pairs, parse_constant=constant)
    except (ValueError, RecursionError):
        return None


@dataclass(frozen=True)
class TableRead:
    """The checker's answer read against the transcript: ``valid`` (a full read) or ``problem`` (why not: shape, column,
    label, echo, twice); ``cells`` each (table key, row index in its table, column, positions) in the answer's order."""
    valid: bool
    problem: str
    cells: tuple = ()


def read_check(raw, transcript, template) -> TableRead:
    """The checker's answer text ``raw`` (its one text block) read STRICTLY against ``transcript`` under ``template``:
    one surrounding code fence stripped at most (the text form), then exactly the schema's shape, every table of the
    template and no other, each cell's column its own table's and at most once in its row, its tags labels of this
    dictation in strictly increasing order, its words echoing the labelled words (checks.loose_surface: lane B's B6l, the
    lead's D893 P1 - a quoted '.5' never echoes a '5'), and no word in two cells.
    Anything else is NO read (``valid`` False), never a partial one. Never raises for the answer's own shape."""
    data = _strict(note_request.text_form_answer(raw))
    tables = {section.key: [column.key for column in section.table_columns] for section in tables_of(template)}
    if not isinstance(data, dict) or set(data) != {'tables'} or not isinstance(data['tables'], dict) \
            or set(data['tables']) != set(tables):
        return TableRead(False, 'shape')
    labels, words = label_positions(transcript), transcript.words
    cells, taken = [], set()
    for key, columns in tables.items():
        table = data['tables'][key]
        if not isinstance(table, dict) or set(table) != {'rows'} or not isinstance(table['rows'], list):
            return TableRead(False, 'shape')
        for number, row in enumerate(table['rows']):
            if not isinstance(row, dict) or set(row) != {'cells'} or not isinstance(row['cells'], list) \
                    or not row['cells']:
                return TableRead(False, 'shape')
            seen = set()
            for cell in row['cells']:
                if not isinstance(cell, dict) or set(cell) != {'column', 'tags', 'words'} \
                        or not isinstance(cell['tags'], list) or not cell['tags'] \
                        or not all(isinstance(tag, str) for tag in cell['tags']) or not isinstance(cell['words'], str):
                    return TableRead(False, 'shape')
                if cell['column'] not in columns or cell['column'] in seen:
                    return TableRead(False, 'column')
                seen.add(cell['column'])
                positions = [labels.get(tag) for tag in cell['tags']]
                if None in positions or any(later <= earlier for earlier, later in zip(positions, positions[1:])):
                    return TableRead(False, 'label')
                tokens = cell['words'].split()
                if len(tokens) != len(positions) or [checks.loose_surface(token) for token in tokens] \
                        != [checks.loose_surface(words[at].text) for at in positions]:
                    return TableRead(False, 'echo')
                if taken.intersection(positions):
                    return TableRead(False, 'twice')
                taken.update(positions)
                cells.append((key, number, cell['column'], tuple(positions)))
    return TableRead(True, '', tuple(cells))


def _compared(evaluation, read):
    """THE COMPARISON's one reading (see the module), cell by cell in the note's order: (table key, its first column,
    the row, the cell, whether it AGREES, the positions of its matched checker row's cell of the same column - () when
    that row gave no such cell, or no checker row's name shares the writer row's name copy: _named_row) for each
    dictated cell the writer's draft prints. disputes() and value_runs() read it; positions only."""
    assigned, heard_cells = {}, {}
    for key, number, column, positions in read.cells:
        heard_cells[(key, number, column)] = positions
        for position in positions:
            assigned[position] = (key, number, column)
    for key in evaluation.template.section_keys:
        section = evaluation.template.section[key]
        if section['shape'] != checks.TABLE:
            continue
        first = section['columns'][0][0]
        for item in evaluation.sections[key]:
            if not item.row:
                continue
            home = _named_row(key, first, item, assigned)
            for sentence in item.sentences:
                if sentence.kind != checks.DICTATED or not sentence.column or not sentence.positions:
                    continue
                hits = {assigned[position] for position in sentence.positions if position in assigned}
                # it agrees: what the checker heard of it is its matched row's cell of its column
                agrees = home is not None and hits == {(home[0], home[1], sentence.column)}
                heard = heard_cells.get((home[0], home[1], sentence.column), ()) if home is not None else ()
                yield key, first, item, sentence, agrees, heard


def disputes(evaluation, read) -> list:
    """THE COMPARISON (see the module): each cell the writer's draft prints (``evaluation``: the draft as stored, no act of
    his) that does not agree with the checker's ``read`` (a valid TableRead), in the note's order - {sentence, table,
    item, column, printed, heard}: the cell's id, its table and row, its column, the positions it prints and the positions
    of its matched checker row's cell of the same column ([] when that row gave no such cell, or no checker row's name
    shares the writer row's name copy: _named_row). Positions only; nothing here reads what a word means."""
    return [{'sentence': sentence.id, 'table': key, 'item': item.id, 'column': sentence.column,
             'printed': sorted(sentence.positions), 'heard': sorted(heard)}
            for key, _first, item, sentence, agrees, heard in _compared(evaluation, read) if not agrees]


def value_runs(evaluation, read) -> dict:
    """The lead's D958 (release 4.5; the build plan's route a - the checker's request does not change): for each VALUE
    cell (any column but its table's first) the writer's draft prints that AGREES with the checker's ``read``, the
    checker's own words for that value - its matched row's cell of that column, the words its answer says that value
    with - as {sentence id: [first, last]}, their first and last transcript positions; only where those words are one
    unbroken run. dictation.note.checks prints a cell's bold run only where the writer's mark is exactly this run (the
    two readings agree); a cell the checker heard in pieces, or disputed, has none. Positions only."""
    runs = {}
    for _key, first, _item, sentence, agrees, heard in _compared(evaluation, read):
        if agrees and sentence.column != first and heard and list(heard) == list(range(heard[0], heard[0] + len(heard))):
            runs[sentence.id] = [heard[0], heard[-1]]
    return runs


def _named_row(key, first, item, assigned):
    """(table key, row index) of the ONE checker row of table ``key`` whose NAME cell (its ``first`` column) holds a word
    the writer row ``item``'s name cell prints - the same spoken copy of the name (lane B's B6l: the lead's D893 P3, never
    a vote of its values) - or None: its name prints nothing, or no checker row's name holds such a word, or two do."""
    name = set().union(*(sentence.positions for sentence in item.sentences
                         if sentence.kind == checks.DICTATED and sentence.column == first))
    named = {assigned[position][:2] for position in name
             if position in assigned and assigned[position][0] == key and assigned[position][2] == first}
    return next(iter(named)) if len(named) == 1 else None


def _labelled_words(transcript, positions) -> str:
    """Words as the readings list them: each after its label ('[bf]mid [bg]thigh'), or NO_COPY for none."""
    return ' '.join(f'[{note_request.word_label(at)}]{transcript.words[at].text}' for at in positions) if positions \
        else NO_COPY


def disputes_text(evaluation, found) -> str:
    """The referee's list of the disputed cells (REFEREE_TITLE, then `C<n> | <table title> | <the labelled words that
    name the row, or NO_NAME> | <column title> | A: <the note's copy> | B: <the checker's, or none>`) - the copy the note
    prints is reading A and the checker's reading B, and neither is said to be whose."""
    lines = [REFEREE_TITLE]
    transcript = evaluation.transcript
    for number, dispute in enumerate(found, 1):
        section = evaluation.template.section[dispute['table']]
        first = section['columns'][0][0]
        located = evaluation.find_item(dispute['item'])
        name = next((sentence for sentence in (located[2].sentences if located else ())
                     if sentence.column == first and sentence.kind == checks.DICTATED and sentence.positions), None)
        row = _labelled_words(transcript, sorted(name.positions)) if name is not None else NO_NAME
        lines.append(f"C{number} | {section['title']} | {row} | {dict(section['columns'])[dispute['column']]} | "
                     f"A: {_labelled_words(transcript, dispute['printed'])} | "
                     f"B: {_labelled_words(transcript, dispute['heard'])}")
    return '\n'.join(lines)


def referee_schema(count) -> dict:
    """The referee's answer: {cells: [{id, copy, tags}]} - the ids exactly the cells asked (an enum), copy A, B or
    unsure; every object closed, every property required."""
    cell = {'type': 'object', 'additionalProperties': False, 'required': ['id', 'copy', 'tags'],
            'properties': {'id': {'type': 'string', 'enum': [f'C{number}' for number in range(1, count + 1)]},
                           'copy': {'type': 'string', 'enum': [COPY_A, COPY_B, UNSURE_COPY]},
                           'tags': {'type': 'array', 'items': {'type': 'string'}}}}
    return {'type': 'object', 'additionalProperties': False, 'required': ['cells'],
            'properties': {'cells': {'type': 'array', 'items': cell}}}


def build_referee(template, segments, evaluation, found) -> note_request.NoteRequest:
    """The referee's request for the disputed cells ``found`` (disputes()) of ``evaluation`` (the draft as stored), pure
    (see the module); RequestRefused without a dispute, a table section or a readable transcript."""
    if not found or not tables_of(template):
        raise note_request.RequestRefused('no dispute to settle')
    return _narrow_request(template, note_request.segment_texts(segments), REFEREE_SYSTEM, referee_schema(len(found)),
                           (disputes_text(evaluation, found), REFEREE_INSTRUCTION), REFEREE_MAX_TOKENS)


def read_referee(raw, found) -> tuple | None:
    """The referee's answer text ``raw`` read STRICTLY for the disputes ``found``: one fence stripped at most, then
    exactly {cells}, each cell exactly {id, copy, tags}, every id asked exactly once, copy A, B or unsure, and tags the
    chosen reading's labels exactly (A the note's copy's, B the checker's - [] for none -, unsure []). The answers in
    ``found``'s order - WRITER_COPY, CHECKER_COPY or UNSURE_COPY - or None: no read."""
    data = _strict(note_request.text_form_answer(raw))
    if not isinstance(data, dict) or set(data) != {'cells'} or not isinstance(data['cells'], list):
        return None
    wanted = {f'C{number}': dispute for number, dispute in enumerate(found, 1)}
    answers = {}
    for entry in data['cells']:
        if not isinstance(entry, dict) or set(entry) != {'id', 'copy', 'tags'} or entry['id'] not in wanted \
                or entry['id'] in answers or entry['copy'] not in (COPY_A, COPY_B, UNSURE_COPY) \
                or not isinstance(entry['tags'], list):
            return None
        dispute = wanted[entry['id']]
        chosen = () if entry['copy'] == UNSURE_COPY else dispute['printed'] if entry['copy'] == COPY_A \
            else dispute['heard']
        if entry['tags'] != [note_request.word_label(at) for at in chosen]:
            return None
        answers[entry['id']] = {COPY_A: WRITER_COPY, COPY_B: CHECKER_COPY}.get(entry['copy'], UNSURE_COPY)
    if set(answers) != set(wanted):
        return None
    return tuple(answers[f'C{number}'] for number in range(1, len(found) + 1))


def check_record(*, state, kind='', job=None, run=None, request=None, found=(), answers=None, referee=None,
                 reused=False, resent=None, refused=None, runs=None) -> dict:
    """The check's record, appended to the draft's act log by nobody (dictation.note.checks.TABLE_CHECK): its state
    (CHECKED, or NOT_CHECKED with the kind of its end), the job, the checker's run and request, each dispute with its
    answer (the referee's, or NO_ANSWER when none stands), and the referee's own {state, kind, run, request} (and
    `reused` when its read was reused). Lane B's B6l: `resent` - each read sent ONCE more and how its first send ended;
    lane B's B6n: `resend_refused` - each read whose one re-send was refused, and what refused it. Release 4.5 (the lead's
    D958): `runs` - each agreeing value cell's checker run (value_runs), only when there is one; release 4.4 reads no
    such key, and the checks drop a malformed one, never the record. Ids, kinds, states, hashes and transcript positions
    only."""
    given = list(answers) if answers is not None else [NO_ANSWER] * len(found)
    made = {'op': TABLE_CHECK, 'state': state, 'kind': kind, 'job': job, 'run': str(run.pk) if run is not None else '',
            'request': request.sha256 if request is not None else '',
            'document': request.text_sha256 if request is not None else '',
            'disputes': [dict(dispute, answer=answer) for dispute, answer in zip(found, given)],
            'referee': dict(referee) if referee else {'state': '', 'kind': '', 'run': '', 'request': ''}}
    if reused:
        made['reused'] = True
    if resent:  # lane B's B6l (the owner's D894): what was sent ONCE more, and how its first send ended
        made['resent'] = {read: dict(first) for read, first in resent.items()}
    if refused:  # lane B's B6n (R15-IDEN-1, R15-GATE-3): a failed read whose one re-send was refused - never sent
        made['resend_refused'] = {read: dict(first) for read, first in refused.items()}
    if runs:  # D958: the checker's runs of the value cells it agreed with - what a writer's bold mark is compared with
        made['runs'] = {sentence: list(run) for sentence, run in runs.items()}
    return made


# --- the check_table job (lane B's B6k: the owner's D889) ----------------------------------------------------------------

NOT_IN_REVIEW = 'The note is not in review, or its draft was replaced; nothing was checked or sent.'
ANSWERED_LATE = 'The note left review, or its draft was replaced, before the table check ended; it was not recorded.'
ALREADY_RAN = 'This job already made a send; it is never sent again.'
NOT_A_TABLE = 'The note holds no table; nothing was checked or sent.'
# DictationJob.error of a table check: fixed words, one sentence per way it ends (the doctor reads the review's items)
ENDS = {
    UNAVAILABLE: 'The table rows were not double-checked: checking is unavailable for this dictation.',
    HOLD: 'The table rows were not double-checked: a hold on note sends stands.',
    CEILING: 'The table rows were not double-checked: this dictation has reached its limit.',
    BUSY: 'The table rows were not double-checked: the request could not be counted or sent now.',
    UNREADABLE: "The table checker's answer could not be read; the doctor checks each row.",
    DECLINED: 'The table check was declined; the doctor checks each row.',
    TOO_LONG: 'The table check could not be finished: its answer reached its length limit.',
    UNKNOWN: 'The outcome of a send of this dictation is not known; it waits for an operator.',
    FAILED: 'The table check failed; the doctor checks each row.',
}
WAITED = 'The table rows were not double-checked: the check waited too long for the dictation service; nothing was sent.'
LOST = ('The table rows were not double-checked: the dictation service stopped while it checked them; the doctor checks '
        'each row.')
WAITED_KIND = 'waited'
# lane B's B6l (the owner's D894 (i)): the ends of a read that was made and failed, each sent ONCE more - never an unknown
# outcome, a hold, the ceiling or a closed gate (the same gate meets the same end; an unknown outcome is reconciled first)
RESEND_KINDS = (DECLINED, TOO_LONG, UNREADABLE, FAILED)
AGAIN = 'again'  # (D894 (ii)) the params key of a lost check's one re-queued job: the lost job's id
# lane B's B6n (the lead's D899, round 15's R15-GATE-5): the params key of a check job queued with its draft - its checker
# read's worst case (US dollars, a decimal string), counted at the writer's send and reserved with the writer's
# (stage._checker_worst): what that read's send reserves again, which the lost check's re-queue gate reads (_check_worst)
CHECKER_WORST = 'checker_worst'
# lane B's B6n (R15-GATE-1, R15-IDEN-1): the states of a read's run that SENT it - marked sending and not settled as never
# sent; a reservation settled not_sent (the process killed between its reservation and its mark, then swept) or a
# writer's not_sent outcome is no read made
READ_SENT_STATES = (DictationRun.SENDING, DictationRun.SUCCEEDED, DictationRun.FAILED, DictationRun.UNKNOWN)


def table_check_of(dictation, draft):
    """The newest check_table job of ``draft`` of ``dictation``, or None."""
    return (DictationJob.objects.filter(dictation_id=dictation.pk, kind=DictationJob.CHECK_TABLE,
                                        params__draft=draft.pk).order_by('-id').first())


def _reusable_check(dictation, request, transcript, template):
    """(run, read) of a succeeded checker run of this dictation of exactly ``request`` whose answer still reads as a full
    read of ``transcript`` - a Write it again in the same note type reuses it, sending nothing (his words never change
    once a draft exists); else (None, None)."""
    for run in DictationRun.objects.filter(dictation_id=dictation.pk, adapter_version=CHECK_VERSION,
                                           request_sha256=request.sha256, state=DictationRun.SUCCEEDED) \
            .order_by('-created_at'):
        if run.returned_model and run.returned_model != run.requested_model:
            continue
        raw = answer_of(run)
        read = read_check(raw, transcript, template) if raw is not None else None
        if read is not None and read.valid:
            return run, read
    return None, None


def _reusable_referee(dictation, asked, found):
    """Lane B's B6n (the lead's D899, round 15's R15-GATE-2): (run, answers) of a succeeded referee run of this dictation
    of exactly ``asked`` (the same disputes of the same words) whose answer still reads as a full answer of ``found`` -
    reused as the checker's read is (_reusable_check), never sent again: a valid answer lost with its job is never paid
    for twice, nor turned into the doctor's question because a later read of the same question failed; else (None,
    None)."""
    for run in DictationRun.objects.filter(dictation_id=dictation.pk, adapter_version=REFEREE_VERSION,
                                           request_sha256=asked.sha256, state=DictationRun.SUCCEEDED) \
            .order_by('-created_at'):
        if run.returned_model and run.returned_model != run.requested_model:
            continue
        raw = answer_of(run)
        given = read_referee(raw, found) if raw is not None else None
        if given is not None:
            return run, given
    return None, None


def _said_once_more(workspace, dictation, job, read, first, sent, resent, refused):
    """Lane B's B6n (the lead's D899, round 15's R15-IDEN-1, R15-GATE-3): a failed read's one re-send (D894 (i)) said
    once its end is known, never before - SENT (``sent.made``: lane B's B6o, round 16's R16-GATE-3 - as its send returned
    it, never a later re-read of its run, which a Discard may already have deleted): ``resent`` names it ({read: its
    first send's {kind, run}}) and the row `dictation.table_check_resent` says it; REFUSED before anything was sent (the
    job the server's bound ended - `still` -, the ceiling, a hold, a closed gate, a failed count, a Discard): ``refused``
    names it with the kind it was refused for ({read: {kind, run, refused}}) and the row
    `dictation.table_check_resend_refused` says so."""
    if sent.made:
        resent[read] = dict(first)
        audit.record(workspace, 'dictation.table_check_resent', dictation=str(dictation.pk), job=str(job.pk),
                     read=read, kind=first['kind'])
    else:
        refused[read] = dict(first, refused=sent.kind)
        audit.record(workspace, 'dictation.table_check_resend_refused', dictation=str(dictation.pk), job=str(job.pk),
                     read=read, kind=first['kind'], refused=sent.kind)


def _record_check(dictation, draft, job, made) -> bool:
    """The check's record (check_record) appended to ``draft``'s act log by nobody, under the dictation's lock, while the
    dictation is in review, ``draft`` its live draft, and ``job`` still running - its thread's (a job the server's bound
    already ended records nothing more: end_unclaimed_checks recorded its end); False (nothing written) otherwise."""
    from dictation.note import compose

    with transaction.atomic():
        locked = Dictation.objects.select_for_update().filter(pk=dictation.pk).first()
        live = compose.live_draft(locked) if locked is not None else None
        if locked is None or locked.state != Dictation.REVIEW or live is None or live.pk != draft.pk:
            return False
        if job is not None and not DictationJob.objects.filter(pk=job.pk, state=DictationJob.RUNNING).exists():
            return False
        NoteEdit.objects.create(draft=draft, created_by=None, op=made)
    return True


def check_table(job, *, now):
    """Run one check_table job at ``now`` (lane B's B6k: the owner's D889; see the module): the gates a note send passes,
    then the checker's read of the draft's table note (a valid read of the same request reused, else sent once), the
    comparison with the cells the draft prints as written, and - when they disagree - the referee's read (a valid read
    of the same request reused - lane B's B6n -, else sent once); its record appended once. A check that cannot be made or read records NOT_CHECKED with its kind (every row then the
    doctor's to check); a referee that cannot be made or read leaves its disputes unanswered (each that would change what
    prints a must-act item). Returns lane T's NoteOutcome, which lane W's loop settles the job with."""
    from dictation.note import compose
    from dictation.note import stage as note_stage
    from dictation.note.schema import table_answer

    params = job.params if isinstance(job.params, dict) else {}
    dictation = Dictation.objects.select_related('workspace').filter(pk=job.dictation_id).first()
    if dictation is None or dictation.state != Dictation.REVIEW:
        return note_stage.NoteOutcome(state=DictationJob.CANCELLED, error=NOT_IN_REVIEW)
    draft = compose.live_draft(dictation)
    if draft is None or draft.pk != params.get('draft'):
        return note_stage.NoteOutcome(state=DictationJob.CANCELLED, error=NOT_IN_REVIEW)
    workspace = dictation.workspace

    resent = {}  # lane B's B6l (the owner's D894 (i)): each read sent ONCE more - {read: its first send's {kind, run}}
    refused = {}  # lane B's B6n (R15-IDEN-1, R15-GATE-3): each read whose one re-send was refused - never sent

    def ended(kind, *, run=None, request=None, job_state=DictationJob.FAILED, error=''):
        made = check_record(state=NOT_CHECKED, kind=kind, job=job.pk, run=run, request=request, resent=resent,
                            refused=refused)
        if not _record_check(dictation, draft, job, made):
            return note_stage.NoteOutcome(state=DictationJob.CANCELLED, error=ANSWERED_LATE)
        audit.record(workspace, 'dictation.table_checked', dictation=str(dictation.pk), job=str(job.pk),
                     state=NOT_CHECKED, kind=kind, disputes=0)
        return note_stage.NoteOutcome(state=job_state, failure_kind=kind,
                                      run_id=str(run.pk) if run is not None else None,
                                      error=error or ENDS.get(kind, ENDS[FAILED]))
    template = compose.template_record(draft.template_id, draft.template_version)
    if template is None or not tables_of(template) or not table_answer(draft.answer):
        return ended(UNAVAILABLE, error=NOT_A_TABLE)
    # 1. the doctor's own job, and Dictation on for him now
    membership = note_stage._author_membership(dictation)
    if job.requested_by_id is None or job.requested_by_id != dictation.author_id or membership is None \
            or not access.on_for(membership):
        return ended(UNAVAILABLE)
    # 2. a job sends once: one that already made a send is never sent again (a crash between claim and settle)
    earlier = list(DictationRun.objects.filter(job_id=job.pk).values_list('state', flat=True))
    if earlier:
        if any(state in (DictationRun.RESERVED, DictationRun.SENDING) for state in earlier):
            return note_stage.NoteOutcome(state=DictationJob.CANCELLED, error=ALREADY_RAN)
        return ended(UNKNOWN if DictationRun.UNKNOWN in earlier else FAILED, error=ALREADY_RAN)
    # 3. the confirmed transcript the draft was written from, and the writer
    transcript = note_stage.confirmed_transcript(dictation)
    writer = note_request.writer()
    if transcript is None or transcript.pk != draft.transcript_id or writer is None:
        return ended(UNAVAILABLE)
    # 4. holds; 5. an unknown send of this dictation; a send in flight; 6. the live gate (each read again at every send)
    if note_stage.note_hold_stands():
        return ended(HOLD)
    if note_stage.unknown_run_stands(dictation):
        return ended(UNKNOWN)
    if note_stage.send_in_flight(dictation):
        return ended(BUSY)
    if writer.mode == note_request.LIVE and note_request.live_gate_problem(dictation, job.requested_by):
        return ended(UNAVAILABLE)
    # the draft as the writer wrote it: what its cells print before any act of his
    others = compose.other_templates(draft.template_id, access.specialties(workspace))
    written = checks.evaluate(template, copy.deepcopy(draft.answer), transcript.segments, other_templates=others)
    if not written.readable:
        return ended(UNREADABLE)
    try:
        lines = checks.Transcript.read(transcript.segments)
        request = build_check(template, transcript.segments)
    except (checks.Unreadable, note_request.RequestRefused):
        return ended(UNAVAILABLE)

    def still(locked):
        live = compose.live_draft(locked)
        # lane B's B6m (the lead's D896 Q3, R14-GATE-3): and the job still the loop's - one the server's bound ended
        # (end_unclaimed_checks) sends nothing more, neither a first read nor a re-send nor the referee's
        return locked.state == Dictation.REVIEW and live is not None and live.pk == draft.pk \
            and DictationJob.objects.filter(pk=job.pk, state=DictationJob.RUNNING).exists()
    # 7-10. the checker's read: a valid read of exactly this request reused, else sent once by the check's discipline
    run, read = _reusable_check(dictation, request, lines, template)
    reused = run is not None
    if run is None:
        first = None  # lane B's B6n (R15-IDEN-1, R15-GATE-3): the first read's failed end, while its re-send is out
        unsent = None  # lane B's B6o (R16-GATE-2, R16-IDEN-2): an attempt that sent nothing, tried once more
        while True:  # lane B's B6l (the owner's D894 (i)): a read made that failed is sent ONCE more
            sent = _send_one(dictation, job, writer, request, read=TABLE_CHECK, adapter=CHECK_VERSION,
                             max_tokens=CHECK_MAX_TOKENS, purpose=DictationRun.CHECK_TABLE, still=still)
            if not sent.made and sent.kind == FAILED and unsent is None:
                unsent = sent  # its reservation or its mark raised: nothing sent - no failed read, never the re-send
                continue
            if first is not None:  # the re-send's end: said as SENT or as refused, never before
                _said_once_more(workspace, dictation, job, TABLE_CHECK, first, sent, resent, refused)
            kind = sent.kind
            if not kind:
                raw = note_request.answer_text(sent.outcome.message)
                read = read_check(raw, lines, template) if raw is not None else TableRead(False, 'shape')
                if read.valid:
                    run = sent.run
                    break
                log.info('dictation %s: the table check answer was not a full read (%s)', dictation.pk, read.problem)
                kind = UNREADABLE
            if first is None and sent.made and kind in RESEND_KINDS and _reads_made(draft, CHECK_VERSION) < 2:
                first = {'kind': kind, 'run': str(sent.run.pk) if sent.run is not None else ''}
                continue
            return ended(kind, run=sent.run, request=request,
                         job_state=DictationJob.UNKNOWN if kind == UNKNOWN and sent.run is not None
                         else DictationJob.FAILED)
    found = disputes(written, read)
    answers, referee = None, None
    if found:
        # the referee: ONE read for every disputed cell together, sent by the same discipline - and, when that read was
        # made and failed, ONCE more (lane B's B6l: the owner's D894 (i), the same class)
        try:
            asked = build_referee(template, transcript.segments, written, found)
        except note_request.RequestRefused:
            asked = None
        # lane B's B6n (the lead's D899, round 15's R15-GATE-2): a succeeded referee read of exactly this request whose
        # answer is a full read is reused, as the checker's read is - never sent again
        prior, given = _reusable_referee(dictation, asked, found) if asked is not None else (None, None)
        if asked is None:
            referee = {'state': NOT_CHECKED, 'kind': UNAVAILABLE, 'run': '', 'request': ''}
        elif prior is not None:
            referee = {'state': CHECKED, 'kind': '', 'run': str(prior.pk), 'request': asked.sha256, 'reused': True}
            answers = given
        else:
            first = None  # lane B's B6n (R15-IDEN-1, R15-GATE-3): as the checker's
            unsent = None  # lane B's B6o (R16-GATE-2, R16-IDEN-2): as the checker's
            while True:
                settled = _send_one(dictation, job, writer, asked, read=REFEREE_READ, adapter=REFEREE_VERSION,
                                    max_tokens=REFEREE_MAX_TOKENS, purpose=DictationRun.CHECK_TABLE, still=still)
                if not settled.made and settled.kind == FAILED and unsent is None:
                    unsent = settled
                    continue
                if first is not None:
                    _said_once_more(workspace, dictation, job, REFEREE_READ, first, settled, resent, refused)
                given = None
                if not settled.kind:
                    raw = note_request.answer_text(settled.outcome.message)
                    given = read_referee(raw, found) if raw is not None else None
                kind = settled.kind or ('' if given is not None else UNREADABLE)
                if first is None and settled.made and kind in RESEND_KINDS and _reads_made(draft, REFEREE_VERSION) < 2:
                    first = {'kind': kind, 'run': str(settled.run.pk) if settled.run is not None else ''}
                    continue
                break
            referee = {'state': CHECKED if given is not None else NOT_CHECKED, 'kind': kind,
                       'run': str(settled.run.pk) if settled.run is not None else '', 'request': asked.sha256}
            answers = given
    made = check_record(state=CHECKED, job=job.pk, run=run, request=request, found=found, answers=answers,
                        referee=referee, reused=reused, resent=resent, refused=refused, runs=value_runs(written, read))
    if not _record_check(dictation, draft, job, made):
        return note_stage.NoteOutcome(state=DictationJob.CANCELLED, run_id=str(run.pk), error=ANSWERED_LATE)
    loaded = compose.load(dictation)
    audit.record(workspace, 'dictation.table_checked', dictation=str(dictation.pk), job=str(job.pk), state=CHECKED,
                 kind=(referee or {}).get('kind', ''), disputes=len(found),
                 settled=sum(1 for answer in (answers or ()) if answer != NO_ANSWER),
                 open=sum(1 for item in (loaded.evaluation.open if loaded is not None else ())
                          if item.get('table_check')), reused=reused)
    return note_stage.NoteOutcome(state=DictationJob.SUCCEEDED, run_id=str(run.pk))


def _reads_made(draft, adapter) -> int:
    """Lane B's B6m (the lead's D896 Q3, round 14's R14-GATE-4): how many reads of ``adapter`` (the checker's or the
    referee's) were made for ``draft`` - every run of every check_table job of it that SENT its read, a lost job's among
    them (lane B's B6n, round 15's R15-GATE-1: READ_SENT_STATES - a run reserved and settled not_sent, the process
    killed between its reservation and its mark, is no read made; an unknown outcome may have been sent and counts).
    The owner's ONE automatic re-check (D894) is counted per DRAFT, never per job: a read is sent once more only while
    the draft has made just the one that failed, so a check lost with its re-send and queued once more never re-sends
    again, and a check lost before any read was sent still gets its one re-send."""
    return DictationRun.objects.filter(adapter_version=adapter, job__kind=DictationJob.CHECK_TABLE,
                                       job__params__draft=draft.pk, state__in=READ_SENT_STATES).count()


def _recheck_gate(locked, draft, lost) -> str:
    """Lane B's B6m (the lead's D896 Q3, round 14's R14-GATE-2): '' when every gate a check's first send passes is open
    for the lost check of ``draft`` to be queued once more, else the kind that stands - read under the dictation's lock,
    so the owner's one re-check (D894 (ii)) is never spent on a gate that stands: it waits, and the next read or tick
    queues it once the gate opens. The job his (the lost job's requester the dictation's doctor) and Dictation on for
    him; the confirmed transcript the draft was written from, and the writer of NOTE_MODE; no hold; no send of the
    dictation with an unknown outcome an operator has not settled, and none in flight; live only, the live gate; and the
    dictation's spend leaving room under DICTATION_CEILING_USD for the worst case its checker send will reserve (lane
    B's B6n, round 15's R15-GATE-5: _check_worst - B6m read the least a checker read can reserve, so a re-queue inside
    the band between the two passed here and was refused at its send, the one re-check spent on the ceiling) - and since
    lane B's B6o (round 16's R16-GATE-1) for nothing its job will not send: a valid read it reuses reserves nothing
    (_requeue_worst)."""
    from dictation.note import stage as note_stage

    membership = note_stage._author_membership(locked)
    if lost.requested_by_id is None or lost.requested_by_id != locked.author_id or membership is None \
            or not access.on_for(membership):
        return UNAVAILABLE
    transcript = note_stage.confirmed_transcript(locked)
    writer = note_request.writer()
    if transcript is None or transcript.pk != draft.transcript_id or writer is None:
        return UNAVAILABLE
    if note_stage.note_hold_stands():
        return HOLD
    if note_stage.unknown_run_stands(locked):
        return UNKNOWN
    if note_stage.send_in_flight(locked):
        return BUSY
    if writer.mode == note_request.LIVE and note_request.live_gate_problem(locked, lost.requested_by):
        return UNAVAILABLE
    # lane B's B6o (the lead's D908, round 16's R16-GATE-1): room only for what the queued job will send
    if dictation_jobs.spent_usd(locked) + _requeue_worst(locked, draft, lost, writer, transcript) \
            > Decimal(settings.DICTATION_CEILING_USD):
        return CEILING
    return ''


def _requeue_worst(locked, draft, lost, writer, transcript) -> Decimal:
    """Lane B's B6o (the lead's D908, round 16's R16-GATE-1): the worst case the lost check's job queued once more will
    reserve, read as that job will read it (check_table): a valid checker read of exactly its request is REUSED and
    reserves nothing - then, when it disputes nothing, nothing is sent at all; when it does, a valid referee answer of
    exactly its request is reused too (nothing), else the referee's send reserves its counted worst case (the largest
    reserve a referee run of that request recorded) and never less than the least a referee read can reserve; with no
    reusable checker read, its checker send's (_check_worst). Nothing for a writer with no endpoint (replay)."""
    from dictation.note import compose

    if not writer.endpoint:
        return Decimal(0)
    template = compose.template_record(draft.template_id, draft.template_version)
    try:
        request = build_check(template, transcript.segments)
        lines = checks.Transcript.read(transcript.segments)
    except (checks.Unreadable, note_request.RequestRefused):
        return _check_worst(draft, lost, writer)
    run, read = _reusable_check(locked, request, lines, template)
    if run is None:
        return _check_worst(draft, lost, writer)
    others = compose.other_templates(draft.template_id, access.specialties(locked.workspace))
    written = checks.evaluate(template, copy.deepcopy(draft.answer), transcript.segments, other_templates=others)
    found = disputes(written, read) if written.readable else []
    if not found:
        return Decimal(0)
    try:
        asked = build_referee(template, transcript.segments, written, found)
    except note_request.RequestRefused:
        return Decimal(0)  # the job sends no referee read (it records the referee unavailable)
    if _reusable_referee(locked, asked, found)[0] is not None:
        return Decimal(0)
    worst = pricing.worst_case_usd(1, REFEREE_MAX_TOKENS, attempts=1)
    for units in DictationRun.objects.filter(dictation_id=locked.pk, adapter_version=REFEREE_VERSION,
                                             request_sha256=asked.sha256, worst_case_units__isnull=False) \
            .values_list('worst_case_units', flat=True):
        worst = max(worst, Decimal(int(units)) / note_request.UNITS_PER_USD)
    return worst


def _check_worst(draft, lost, writer) -> Decimal:
    """Lane B's B6n (the lead's D899, round 15's R15-GATE-5): the worst case the lost check's job queued once more will
    reserve at its checker send - its request counted, at CHECK_MAX_TOKENS: what the writer's send counted and reserved
    for it with its own (stage._checker_worst, recorded on the job queued with the draft: CHECKER_WORST) and what any
    checker read of the draft's check jobs reserved (the same request, counted at its own send), the largest of them -
    never less than the least a checker read can reserve (a job queued before B6n records none); nothing for a writer
    with no endpoint (replay: its send counts nothing and reserves nothing)."""
    if not writer.endpoint:
        return Decimal(0)
    worst = pricing.worst_case_usd(1, CHECK_MAX_TOKENS, attempts=1)
    params = lost.params if isinstance(lost.params, dict) else {}
    recorded = params.get(CHECKER_WORST)
    if isinstance(recorded, str):
        try:
            value = Decimal(recorded)
        except ArithmeticError:
            value = None
        if value is not None and value.is_finite():
            worst = max(worst, value)
    for units in DictationRun.objects.filter(adapter_version=CHECK_VERSION, job__kind=DictationJob.CHECK_TABLE,
                                             job__params__draft=draft.pk, worst_case_units__isnull=False) \
            .values_list('worst_case_units', flat=True):
        worst = max(worst, Decimal(int(units)) / note_request.UNITS_PER_USD)
    return worst


def _check_recorded(draft_id) -> bool:
    """Lane B's B6l: whether a check record stands in the draft's act log - its check ended WITH its record (checked, or
    not checked with the kind of its end): such a check is not lost."""
    return NoteEdit.objects.filter(draft_id=draft_id, op__op=TABLE_CHECK).exists()


def requeue_lost_check(dictation, *, now=None, loop=False) -> int:
    """Lane B's B6l (the owner's D894 (ii)): a table draft whose check was LOST - the newest check_table job of the live
    draft of a dictation in review ended (failed, unknown, cancelled) and the draft holds no check record: a switch-back to
    release 4.3 and back (its loop fails a check_table job it cannot run; its stale sweep ends a running one unknown) or a
    crash of the dictation loop - gets its check queued ONCE more, under the dictation's lock: never more than once per
    draft (its first job the only one), never while any job of the dictation is out, never while a send of the dictation
    has an unknown outcome an operator has not settled (never re-sent over an unknown run: the next read after the
    reconcile queues it), and never once an act of his stands on the draft (a record after his act reads fail-closed -
    every printed row his to check - so a check then could not be applied: the draft stays not double-checked, each row
    his to check, as before). Lane B's B6m (R14-GATE-1, -2): never while a gate a first check passes stands
    (_recheck_gate: it waits, never spent on the gate), and from a route only while the dictation loop's beat is fresh
    (``loop``: the loop's own tick). The job is his (the lost job's requester), its params the draft and the lost job (AGAIN); it
    passes every gate of a first check when it runs (check_table). Called with the bounds (linecheck.end_unclaimed: every
    route that reads or acts on the review, and the dictation loop's tick through requeue_lost_checks). Answers 1 when it
    queued one, else 0. Ids and states only."""
    from dictation.models import NoteDecision
    from dictation.note import compose
    from dictation.note import stage as note_stage

    pk = getattr(dictation, 'pk', dictation)
    if checks.AUTOMATIC_ROW_CHECK:
        return 0  # the parked check over each row on: no table check is queued (stage._store_draft)
    ended_jobs = DictationJob.objects.filter(dictation_id=pk, kind=DictationJob.CHECK_TABLE).exclude(
        state__in=(DictationJob.QUEUED, DictationJob.RUNNING))
    if not ended_jobs.exists():
        return 0  # the usual answer, read without a lock
    # the usual answer for a table note whose check ended WITH its record (every checked note in review): read without a
    # lock too - so the page's reads and the loop's tick take no dictation lock for it
    live = NoteDraft.objects.filter(dictation_id=pk, replaced_at__isnull=True).order_by('-id').values_list(
        'pk', flat=True).first()
    if live is None or _check_recorded(live):
        return 0
    if not loop:
        # lane B's B6m (the lead's D896 Q3, R14-GATE-1): a route's read queues it only while the dictation loop is there to
        # run it (its beat fresh) - never a job queued into a silent loop, which the bound would end and the draft's one
        # re-check spent; the loop's own tick (``loop``) queues it whenever it runs
        from studio import jobs as house_jobs  # here, not above: dictation.worker imports this module
        from dictation import worker
        if house_jobs.worker_responding(name=worker.LOOP_BEAT) is not True:
            return 0
    with transaction.atomic():
        locked = Dictation.objects.select_for_update().select_related('workspace').filter(pk=pk).first()
        if locked is None or locked.state != Dictation.REVIEW:
            return 0
        draft = compose.live_draft(locked)
        if draft is None:
            return 0
        mine = list(DictationJob.objects.filter(dictation_id=pk, kind=DictationJob.CHECK_TABLE, params__draft=draft.pk)
                    .order_by('id'))
        if len(mine) != 1 or mine[0].state in (DictationJob.QUEUED, DictationJob.RUNNING):
            return 0  # none, already queued once more, or still out
        if DictationJob.objects.filter(dictation_id=pk, state__in=(DictationJob.QUEUED, DictationJob.RUNNING)).exists():
            return 0
        template = compose.template_record(draft.template_id, draft.template_version)
        if template is None or not tables_of(template):
            return 0
        if _check_recorded(draft.pk):
            return 0  # its check recorded an end: not lost
        if NoteDecision.objects.filter(draft=draft).exists() \
                or NoteEdit.objects.filter(draft=draft, created_by__isnull=False).exists():
            return 0  # an act of his stands: a record after it reads fail-closed
        lost = mine[0]
        if _recheck_gate(locked, draft, lost):
            return 0  # lane B's B6m (R14-GATE-2): every gate a first check passes - an unknown outcome reconciled first
        made = DictationJob.objects.create(dictation=locked, kind=DictationJob.CHECK_TABLE,
                                           requested_by_id=lost.requested_by_id, params={'draft': draft.pk, AGAIN: lost.pk})
        audit.record(locked.workspace, 'dictation.table_check_requeued', dictation=str(locked.pk), job=str(made.pk),
                     lost=str(lost.pk), lost_state=lost.state)
    return 1


def requeue_lost_checks(*, now=None) -> int:
    """requeue_lost_check for every dictation in review with an ended check_table job (the dictation loop's tick: a lost
    check is queued once more even when no route reads the note); answers how many it queued."""
    pks = set(DictationJob.objects.filter(kind=DictationJob.CHECK_TABLE, dictation__state=Dictation.REVIEW).exclude(
        state__in=(DictationJob.QUEUED, DictationJob.RUNNING)).values_list('dictation_id', flat=True))
    return sum(requeue_lost_check(pk, now=now, loop=True) for pk in sorted(pks, key=str))


def end_unclaimed_checks(dictation, *, now=None) -> int:
    """The line check's bound (D619 (5), D624; dictation.note.linecheck.end_unclaimed) for a table check: a check_table
    job of ``dictation`` still queued after CHECK_WAIT_SECONDS while the dictation loop responds (CHECK_WAIT_SILENT_SECONDS
    while it does not), or one taken up and lost with a silent loop past the stale sweep's bound, ends FAILED (WAITED,
    LOST) - and, when it is of the live draft of a dictation in review, its record says NOT_CHECKED ('waited'): every row
    is then the doctor's to check, and Sign no longer waits on it. Under the dictation's lock; the loop's claim takes the
    job's row lock first, so a job a thread has taken is running and stays its thread's. Answers how many jobs it ended."""
    from datetime import timedelta

    from django.db.models import Q
    from django.utils import timezone

    from studio import jobs as house_jobs  # here, not above: dictation.worker imports this module
    from dictation import worker
    from dictation.note import compose, linecheck

    now = now or timezone.now()
    pk = getattr(dictation, 'pk', dictation)
    checks_of = DictationJob.objects.filter(dictation_id=pk, kind=DictationJob.CHECK_TABLE)
    if not checks_of.filter(state__in=(DictationJob.QUEUED, DictationJob.RUNNING)).exists():
        return 0

    def due(silent):
        waited = linecheck.CHECK_WAIT_SILENT_SECONDS if silent else linecheck.CHECK_WAIT_SECONDS
        waiting = Q(state=DictationJob.QUEUED, created_at__lt=now - timedelta(seconds=waited))
        lost = Q(state=DictationJob.RUNNING, started_at__lt=now - timedelta(seconds=worker.STALE_JOB_SECONDS))
        return waiting | lost if silent else waiting
    if not checks_of.filter(due(house_jobs.worker_responding(name=worker.LOOP_BEAT) is not True)).exists():
        return 0
    finished = 0
    with transaction.atomic():
        locked = Dictation.objects.select_for_update().select_related('workspace').filter(pk=pk).first()
        if locked is None:
            return 0
        silent = house_jobs.worker_responding(name=worker.LOOP_BEAT) is not True  # read again under the lock
        for job in checks_of.filter(due(silent)).order_by('id'):
            if not DictationJob.objects.filter(pk=job.pk, state=job.state).update(
                    state=DictationJob.FAILED, error=WAITED if job.state == DictationJob.QUEUED else LOST,
                    finished_at=now):
                continue  # a dictation thread took it up, or finished it, meanwhile: it is its thread's
            finished += 1
            params = job.params if isinstance(job.params, dict) else {}
            live = compose.live_draft(locked)
            recorded = locked.state == Dictation.REVIEW and live is not None and live.pk == params.get('draft')
            # lane B's B6m (the lead's D896 Q3, R14-GATE-1): ended while the dictation loop is SILENT (a stopped loop, a
            # switch-back's parked worker) the check is LOST, not refused - no record, so the owner's one re-check (D894
            # (ii)) queues it once more when the loop is back (requeue_lost_check); meanwhile it reads as a check that
            # ended with no record: every printed row his to check, Sign never waiting on it
            recorded = recorded and not silent
            if recorded:
                NoteEdit.objects.create(draft=live, created_by=None,
                                        op=check_record(state=NOT_CHECKED, kind=WAITED_KIND, job=job.pk))
            # lane B's B6o (the lead's D908, round 16's R16-IDEN-1): and which way - never taken up (queued), or taken
            # up by a thread and lost with its loop (running) - as the line check's own row says (state_was)
            audit.record(locked.workspace, 'dictation.table_checked', dictation=str(locked.pk), job=str(job.pk),
                         state=NOT_CHECKED, kind=WAITED_KIND, disputes=0, recorded=bool(recorded), state_was=job.state)
    return finished
