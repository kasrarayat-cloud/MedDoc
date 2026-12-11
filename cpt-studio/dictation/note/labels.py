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
from studio.fable import BUSY, CEILING, FAILED, HOLD, UNAVAILABLE, UNKNOWN, UNREADABLE
from studio.fable import pricing

from dictation import access
from dictation import jobs as dictation_jobs
from dictation.models import Dictation, DictationRun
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


def make(dictation, job, writer, transcript, template, *, purpose, still) -> dict:
    """One labelling read sent by the check's discipline (see the module) for ``dictation``'s confirmed ``transcript``
    under ``template``, a run of ``job`` with ``purpose`` (write_note or check_lines); ``still(locked)`` says whether the
    dictation, read again under its lock, is still where the read belongs. Answers its labels record. Never raises for
    its own end."""
    from dictation.note import stage as note_stage

    def not_read(kind, run=None):
        return record(NOT_READ, kind=kind, run=run, request_sha256=request.sha256 if request else '',
                      document=request.text_sha256 if request else '')
    request = None
    try:
        request = build(template, transcript.segments)
    except note_request.RequestRefused:
        return not_read(UNAVAILABLE)
    gate = gates_closed(dictation, job, writer)
    if gate:
        return not_read(gate)
    workspace = dictation.workspace
    counted, worst = None, Decimal(0)
    if writer.endpoint:
        audit.record(workspace, 'dictation.lines_counting', dictation=str(dictation.pk), job=str(job.pk),
                     request_sha256=request.sha256, read=LABELS)
        counted = writer.count_input_tokens(request)
        if type(counted) is not int or counted < 1:
            audit.record(workspace, 'dictation.lines_count_failed', dictation=str(dictation.pk), job=str(job.pk),
                         read=LABELS)
            return not_read(BUSY)
        worst = pricing.worst_case_usd(counted, LABELS_MAX_TOKENS, attempts=1)
    units = note_request.usd_units(worst)
    ceiling = Decimal(settings.DICTATION_CEILING_USD)
    with transaction.atomic():
        locked = Dictation.objects.select_for_update().filter(pk=dictation.pk).first()
        if locked is None or not still(locked):
            return not_read(UNAVAILABLE)
        if note_stage.unknown_run_stands(locked):
            return not_read(UNKNOWN)
        if note_stage.send_in_flight(locked):
            return not_read(BUSY)
        if dictation_jobs.spent_usd(locked) + worst > ceiling:
            return not_read(CEILING)
        try:
            with transaction.atomic():
                run = dictation_jobs.reserve_run(locked, purpose, units)
                given = DictationRun.objects.filter(pk=run.pk, state=DictationRun.RESERVED, sent=False).update(
                    job=job, account=DictationRun.ANTHROPIC, adapter_version=LABELS_VERSION,
                    request_sha256=request.sha256, request_body=request.params, text_sha256=request.text_sha256,
                    requested_model=note_request.NOTE_MODEL,
                    authorization_ref=settings.NOTE_AUTHORIZATION_REF if writer.mode == note_request.LIVE else '',
                    requested_by_id=job.requested_by_id, worst_case_units=units,
                    worst_case_basis=('counted input' if counted else 'replay: nothing billed')
                    + f'; max_tokens {LABELS_MAX_TOKENS}; one attempt; studio.fable.pricing rates')
                if given != 1:
                    raise RuntimeError('the reserved read run is not reserved')
        except dictation_jobs.SendRefused as refused:
            return not_read(CEILING if isinstance(refused, dictation_jobs.CeilingReached) else
                            HOLD if isinstance(refused, dictation_jobs.HoldStands) else
                            UNKNOWN if isinstance(refused, dictation_jobs.ReconcileFirst) else BUSY)
        except Exception as exc:  # noqa: BLE001 - nothing was sent; the type alone is logged
            log.error('dictation %s: the labelling read run could not be reserved (%s); nothing was sent', locked.pk,
                      type(exc).__name__)
            return not_read(FAILED)
    try:
        dictation_jobs.mark_sending(run)
    except Exception as exc:  # noqa: BLE001 - nothing was sent
        log.error('dictation run %s could not be marked sending (%s); nothing was sent', run.pk, type(exc).__name__)
        note_stage._settle_reservation(run)
        return not_read(FAILED, run)
    audit.record(workspace, 'dictation.lines_sending', dictation=str(dictation.pk), run=str(run.pk), mode=writer.mode,
                 request_sha256=request.sha256, read=LABELS)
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
        return not_read(UNKNOWN, run)
    if getattr(settled, 'state', None) != outcome.state:
        log.error('the outcome of read run %s was not recorded as it came back', run.pk)
        return not_read(UNKNOWN, run)
    audit.record(workspace, 'dictation.lines_finished', dictation=str(dictation.pk), run=str(run.pk),
                 state=outcome.state, http_status=outcome.http_status, failure_kind=outcome.failure_kind,
                 usage=dict(outcome.usage or {}), latency_ms=outcome.latency_ms, read=LABELS)
    if outcome.state != 'succeeded':
        from dictation.note import linecheck
        return not_read(UNKNOWN if outcome.state == 'unknown' else UNAVAILABLE if outcome.state == 'not_sent'
                        else outcome.failure_kind if outcome.failure_kind in linecheck.OUTCOME_KINDS else FAILED, run)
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
