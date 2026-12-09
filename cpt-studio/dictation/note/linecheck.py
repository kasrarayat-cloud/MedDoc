"""The line check (D609, the lead's decision after round 3; agents first, D568): before Sign, one Fable read checks every
fixed line the doctor chose - a question's one-click answer, V1-D-26's line, a gap's "Not documented." - against his
dictated words and the note, and each line it finds contradicted becomes a must-act item quoting both, answered Keep
the line or Remove it (lane N, dictation.note.checks). The agent decides contradiction; nothing here reads a word for
its meaning. Round 3 found the fixed-line class for the fourth time ("Fusion: not done." under a dictated fusion), so
the mechanism changed rather than the templates: the button shows the exact line, and this read checks it.

Through the house's note-writer provider path, with its request discipline (lane T's write_note, dictation.note.stage,
copied step for step): the writer of NOTE_MODE (dictation.note.request.writer: the live SDK client the coder's own
LiveCoder makes, or the replay reader keyed by the request's sha256 - tests and the free instance; disabled sends
nothing); the holds, an unknown send of the dictation and a send in flight refuse; the live gate; the free token count
(audit row first); the run reserved under the dictation's lock inside DICTATION_CEILING_USD at its worst case before
any network traffic; marked sending, sent once, settled once; never sent again automatically.

The request (params exactly model, max_tokens, system, messages, output_config, as the writer's; nothing of
FORBIDDEN_KEYS): the system text below; one text listing the lines to check, each `L1 | <the line as it prints>`; the
confirmed transcript as the writer reads it (one text document titled "Dictation", `S12 | words`); the note's body as it
reads (one text document titled "Note": each section's heading, each item's sentences, each fixed line on its own line
after its id, `[L1] ...`); and the instruction. Never sent: audio, the typed fields (patient, dates, place, insurance,
the referring clinician), the identity and header lines, the name to print, the practice, the template's questions -
the line is judged as it prints, which is what a reader of the signed note reads.

The answer (structured output): {"lines": [{"id": "L1", "contradicted": bool, "quote": "..."}]}, one entry per line.
Read plumbing only: exactly the ids asked, each once; a contradicted line's quote must be found, character for
character, in a segment of the confirmed transcript (source `dictation`) or in one line of the note as it prints (`note`), else
that line is recorded not checked - the doctor then confirms it himself, as he does every line of a check that could
not be made. A check that cannot be made, or whose answer cannot be read, never blocks signing: each line becomes the
same must-act item, "could not be checked", answered Keep the line or Remove it (billing never blocks a signature,
D549; only unresolved must-act items do).

The result is appended to the draft's act log as one NoteEdit {op: line_check, state, kind, context, run, job, lines},
created by nobody (the dictation loop), under the dictation's lock, while the draft is live and the dictation in review;
lane N reads it as the check of the note whose text without its fixed lines hashes to `context`. A job sends once; a
crash between claim and settle leaves its run for the stale sweep.

**The check over each row** (BP-10: the lead's D777; BUILD-PLAN 3.6). The same read also reads every table row as it
prints - its one line, `Title: words; Title: words` (note_document.printed_row, BP-11) - under its column titles and in
its place in its table: it runs when the note holds a fixed line or a table row. Only when rows are listed does the
request change: a second text after the lines, each row cell by cell as its table holds it, `R1 | <column title> | <the
words in its cell>` (CELL-4 of B1's refutation); each row in the Note document after its id, `[R1] ...`; one paragraph
more of the system text (ROWS_PARAGRAPH) and ROWS_INSTRUCTION; and `rows`, one {id, wrong, quote} per row, beside
`lines` in the answer, read by the same discipline (exactly the ids asked; a wrong row's quote found as it stands in a
transcript segment - his dictation alone, CELL-5 - else `unchecked`). A check of a note without
a table row is release 4.2's byte for byte (tests/test_dictation_line_check_principles.py CHECK_REQUEST_PINS). The
result records the rows' verdicts beside the lines' ({id, text, verdict: agrees, doubted or unchecked, quote, source});
lane N makes each doubted or unchecked row a must-act item, the row current for Sign by its id and exact text.

check_lines(job, *, now) returns lane T's NoteOutcome, which lane W's loop settles the job with. Every record this
writes beyond the result itself - DictationJob.error, audit rows, log lines - holds ids, kinds, states, counts and
hashes only.
"""
from __future__ import annotations

import copy
import hashlib
import json
import logging
import re
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from studio import audit
from studio.fable import BUSY, CEILING, DECLINED, FAILED, HOLD, TOO_LONG, UNAVAILABLE, UNKNOWN, UNREADABLE
from studio.fable import pricing

from dictation import access
from dictation import jobs as dictation_jobs
from dictation.models import Dictation, DictationJob, DictationRun, NoteEdit
from dictation.note import checks
from dictation.note import compose
from dictation.note import request as note_request
from dictation.note import stage as note_stage

log = logging.getLogger(__name__)

CHECK_MAX_TOKENS = 16_000  # thinking and the answer share it; the answer is about 30 tokens a line
CHECK_EFFORT = 'high'  # a safety read: as the writer's
REQUEST_VERSION = 'dictation-line-check@1'  # DictationRun.adapter_version of a check run
LINES_TITLE = 'The fixed lines to check, each with its id:'
NOTE_TITLE = 'Note'
LINE_ID = 'L{}'
INSTRUCTION = 'Check each listed fixed line against the dictation and the note.'
# BP-10 (the lead's D777; BUILD-PLAN 3.6): what a check that lists table rows adds - its rows' list, their ids, the
# instruction naming them and one paragraph after SYSTEM. Every word reaches Fable (the clinical path: refuted before
# merge, AGENTS.md); none of it is sent for a note without a table row. The lead's D803 (2) added one sentence to the
# paragraph (Fable's second opinion: the words at a row's edges, a row breaking its table's pattern, a finding left out)
ROWS_TITLE = "The table rows to check, cell by cell - each line a row's id, a column's title and the words in its cell:"
ROW_ID = 'R{}'
ROWS_INSTRUCTION = 'Check each listed fixed line and table row against the dictation and the note.'
SYSTEM = (
    "You check a draft medical note before its doctor signs it. The note was written from the doctor's dictation. Besides "
    "sentences made of his own dictated words, the note holds fixed lines he added himself with one click, each a short "
    "statement such as a label followed by \"not done.\" or \"not applicable.\". A fixed line prints exactly as listed, and "
    "a reader of the signed note - a colleague, a coder - takes it as a statement about this patient and this visit.\n\n"
    "For each listed line decide one thing: does the line, read as such a reader reads it, say something that the "
    "doctor's own dictated words, or the note's other sentences, say is not so - wholly or in part? A line is "
    "contradicted when, for example, it says something was not done and the dictation says that it, or any part of what "
    "the line names, was done; or it says something does not apply and the dictation shows that it, or a part of it, "
    "does. Judge the line as it prints: its label may name more than the question the doctor answered, and every part "
    "it names counts. A line is not contradicted only because the dictation does not mention its subject.\n\n"
    "For a contradicted line, quote the words it contradicts, copied exactly - the same characters in the same order - "
    "from one line of the Dictation document (without its S label), or from one sentence of the Note document that is "
    "not a fixed line. Keep the quote as short as shows the contradiction. For a line that is not contradicted give an "
    "empty quote.\n\n"
    "Answer only in the given format: one entry for every listed line, by its id.")
ROWS_PARAGRAPH = (
    "The note may also hold tables. Each listed row is given cell by cell, as its table holds it: one line for each of "
    "its table's columns - the row's id, the column's title, then the words in that cell, or nothing when the cell is "
    "empty. In the Note document each row prints as one line after its id. For each listed row decide one thing: does "
    "the row, each cell read under its own column's title and the row in its place in its table, say something that the "
    "doctor's dictated words do not say, or say otherwise - for example a value in a cell whose column does not name it, "
    "a value of another row or of the other side, or a value whose meaning depends on a word the row leaves out, such as "
    "a \"no\" or a unit? If it does, the row is wrong: quote the dictated words that show it, copied exactly - the same "
    "characters in the same order - from one line of the Dictation document (without its S label). For a row that is "
    "not wrong give an empty quote. Give one entry for every listed row, by its id. Look especially at a word at the "
    "start or end of a row that belongs to the neighbouring row (a 'no', a side, a unit), at a row whose parts break "
    "the pattern the other rows follow, and at words said inside a row but left out of it that hold a finding (a "
    "measurement, a yes or no, another segment's name).")

# DictationJob.error: fixed words only, one sentence per way a check ends.
ERRORS = {
    UNAVAILABLE: 'The lines were not checked: checking is unavailable for this dictation; nothing was sent.',
    HOLD: 'The lines were not checked: a hold on note sends stands; nothing was sent.',
    CEILING: 'The lines were not checked: this dictation has reached its limit; nothing was sent.',
    BUSY: 'The lines were not checked: the request could not be counted; nothing was sent.',
    UNREADABLE: 'The check\'s answer could not be read; the doctor confirms each line.',
    DECLINED: 'The check was declined; the doctor confirms each line.',
    TOO_LONG: 'The check could not be finished: the answer reached its length limit.',
    UNKNOWN: 'The outcome of a send of this dictation is not known; it waits for an operator.',
    FAILED: 'The check failed; the doctor confirms each line.',
}
# D784 (the lead's, in B1's repair): a check that reads table rows says so in its job's words too
ROW_ERRORS = {
    UNAVAILABLE: 'The lines and table rows were not checked: checking is unavailable for this dictation; nothing was '
                 'sent.',
    HOLD: 'The lines and table rows were not checked: a hold on note sends stands; nothing was sent.',
    CEILING: 'The lines and table rows were not checked: this dictation has reached its limit; nothing was sent.',
    BUSY: 'The lines and table rows were not checked: the request could not be counted; nothing was sent.',
    UNREADABLE: 'The check\'s answer could not be read; the doctor confirms each line and row.',
    DECLINED: 'The check was declined; the doctor confirms each line and row.',
    TOO_LONG: 'The check could not be finished: the answer reached its length limit.',
    UNKNOWN: 'The outcome of a send of this dictation is not known; it waits for an operator.',
    FAILED: 'The check failed; the doctor confirms each line and row.',
}
NOT_IN_REVIEW = 'The note is not in review, or its draft was replaced; nothing was checked or sent.'
ITEM_NUMBER = re.compile(r'^\d+\.\s+')  # an item's number as the Note document prints it before its sentences
# D5FAIL-2 of round 5 (D627): the same end AFTER the send - never "nothing was sent"
ANSWERED_LATE = 'The note left review, or its draft was replaced, before the check answered; its answer was not used.'
NOTHING_TO_CHECK = 'The note holds no fixed line; nothing was checked or sent.'
NOTHING_TO_CHECK_ROWS = 'The note holds no fixed line or table row; nothing was checked or sent.'  # D784
IN_FLIGHT = 'Another send of this dictation is in flight; nothing was sent.'
ALREADY_RAN = 'This job already made a send; it is never sent again.'
NOT_RESERVED = 'The check run could not be reserved; nothing was sent.'
NOT_STARTED = 'The check run could not be marked sending; nothing was sent.'
# D619 (5), D622: a check left unclaimed this long ends as "could not be checked" (end_unclaimed) - the outage fallback.
# Since D622 the loop claims a queued check ahead of every other queued dictation job (worker.claim_next), so in
# ordinary load a check waits only for one of the CONCURRENT_DICTATIONS threads to finish the job it runs; the bound is
# set above the longest a running job holds its thread once its sends STOP ANSWERING, each phase at its own timeout:
# a note run or another check counts its tokens (pool 20 + connect 20 + write 120 + read COUNT_READ_SECONDS 60 =
# 220 s, studio.fable.client) and streams its answer (pool 20 + connect 20 + write 120 + read
# CODING_READ_TIMEOUT_SECONDS 900 = 1,060 s): 1,280 s; a transcription sends once (dictation.speech.transport: pool 20 +
# connect 20 + write 120 + read SPEECH_READ_TIMEOUT_SECONDS 300 = 460 s). 1,320 s (22 minutes) is above both; the page
# says it ("within 22 minutes", dictation.js), and a test pins the figure to those timeouts. D5FAIL-4 of round 5
# (D627): a read timeout bounds each WAIT for a byte, not a stream (httpx restarts it at every chunk; settings'
# CODING_READ_TIMEOUT_SECONDS says so) - a send that keeps streaming holds its thread for as long as it streams, so a
# check queued behind two such sends can still end at this bound as "could not be checked" while the loop responds.
# That end is the safe one (each line his to Keep or Remove; the page's "within 22 minutes" stays true), and no
# bound on a stream's total time is set here: the send is studio.fable's, byte-identical to main.
CHECK_WAIT_SECONDS = 1320
# D624: while the dictation loop does not respond (its beat silent, or never written: studio.jobs.worker_responding not
# True, the detail's processing.responding) nothing will claim a queued check, so it ends once it has waited this long -
# the page says so ("within 2 minutes", dictation.js)
CHECK_WAIT_SILENT_SECONDS = 120
WAITED = 'The lines were not checked: the check waited too long for the dictation service; nothing was sent.'
WAITED_KIND = 'waited'
LOST = 'The lines were not checked: the dictation service stopped while it checked them; the doctor confirms each line.'
# D784: the same two for a table note's check
WAITED_ROWS = ('The lines and table rows were not checked: the check waited too long for the dictation service; nothing '
               'was sent.')
LOST_ROWS = ('The lines and table rows were not checked: the dictation service stopped while it checked them; the doctor '
             'confirms each line and row.')
OUTCOME_KINDS = frozenset({DECLINED, TOO_LONG, BUSY, HOLD, FAILED, UNKNOWN, UNAVAILABLE})


def lines_text(lines) -> str:
    """The lines to check as the reader sees them: `L1 | <the line as it prints>`, in the note's order."""
    return LINES_TITLE + '\n' + '\n'.join(f'{LINE_ID.format(at)} | {line["text"]}' for at, line in enumerate(lines, 1))


def rows_text(rows) -> str:
    """The table rows to check as the reader sees them, in the note's order: each row cell by cell, as its table holds
    it - one line a column, `R1 | <the column's title> | <the words in its cell>`, nothing after the title for an empty
    cell (CELL-4 of B1's refutation: the row line cannot show where a cell's own '; ' or ': ' ends, so words he said
    with them never make a row whose values sit in one cell read as a row parted right)."""
    return ROWS_TITLE + '\n' + '\n'.join(f'{ROW_ID.format(at)} | {title} |' + (f' {words}' if words else '')
                                          for at, row in enumerate(rows, 1) for title, words in row['cells'])


def note_text(evaluation, lines, rows=()) -> str:
    """The note's body as it reads (no identity or header line): each section's heading; each item's sentences on one
    line (`1. ` before a numbered item's; a table's row as its one line, after its id, `[R1] ...`); each fixed line on
    its own line after its id, `[L1] ...`."""
    label = {line['id']: LINE_ID.format(at) for at, line in enumerate(lines, 1)}
    row_label = {row['id']: ROW_ID.format(at) for at, row in enumerate(rows, 1)}
    out = []
    for section in evaluation.composition['sections']:
        out.append(section['heading'])
        for block in section['blocks']:
            printed = checks.printed_block(block)
            if printed:
                out.append(f'[{row_label[block["item"]]}] {printed}' if block.get('row') else printed)
            for part in block['parts']:
                line_id = evaluation.fixed_line_of.get(part['id']) if part['kind'] in ('fixed', 'not_documented') else None
                if line_id in label:
                    out.append(f'[{label[line_id]}] {part["text"]}')
    return '\n'.join(out)


def _entries(label, count, verdict) -> dict:
    """The answer's list: one {id, ``verdict`` (a boolean), quote} per item asked, the ids ``label`` 1..``count``."""
    return {'type': 'array', 'items': {
        'type': 'object', 'additionalProperties': False, 'required': ['id', verdict, 'quote'],
        'properties': {'id': {'type': 'string', 'enum': [label.format(at) for at in range(1, count + 1)]},
                       verdict: {'type': 'boolean'}, 'quote': {'type': 'string'}}}}


def answer_schema(count: int, rows: int = 0) -> dict:
    """The structured answer: `lines`, one {id, contradicted, quote} per line, the ids L1..Ln, when lines are asked;
    `rows`, one {id, wrong, quote} per table row, the ids R1..Rn, when rows are (a check of a note without a table row
    asks for `lines` alone, as it always did)."""
    asked = ([('lines', _entries(LINE_ID, count, 'contradicted'))] if count else []) \
        + ([('rows', _entries(ROW_ID, rows, 'wrong'))] if rows else [])
    return {'type': 'object', 'additionalProperties': False, 'required': [key for key, _ in asked],
            'properties': dict(asked)}


def build(template_ref, template_sha256, segments, note, lines, rows=()) -> note_request.NoteRequest:
    """The check's request (see the module), pure: the confirmed transcript's ``segments``, the note's body ``note``
    (note_text), its fixed ``lines`` ({id, text}) and its table ``rows`` ({id, text}: listed after the lines, the system
    text then one paragraph longer); RequestRefused as the writer's build refuses a transcript."""
    if not lines and not rows:
        raise note_request.RequestRefused('there is no fixed line or table row to check')
    texts = note_request.segment_texts(segments)
    document = note_request.transcript_document(texts)
    listed = ([{'type': 'text', 'text': lines_text(lines)}] if lines else []) \
        + ([{'type': 'text', 'text': rows_text(rows)}] if rows else [])
    params = {
        'model': note_request.NOTE_MODEL,
        'max_tokens': CHECK_MAX_TOKENS,
        'system': SYSTEM + '\n\n' + ROWS_PARAGRAPH if rows else SYSTEM,
        'messages': [{'role': 'user', 'content': listed + [
            {'type': 'document', 'title': note_request.DOCUMENT_TITLE,
             'source': {'type': 'text', 'media_type': note_request.TEXT_MEDIA_TYPE, 'data': document}},
            {'type': 'document', 'title': NOTE_TITLE,
             'source': {'type': 'text', 'media_type': note_request.TEXT_MEDIA_TYPE, 'data': note}},
            {'type': 'text', 'text': ROWS_INSTRUCTION if rows else INSTRUCTION},
        ]}],
        'output_config': {'effort': CHECK_EFFORT, 'format': {
            'type': 'json_schema', 'schema': copy.deepcopy(answer_schema(len(lines), len(rows)))}},
    }
    body = note_request.canonical(params)
    return note_request.NoteRequest(params=json.loads(body), sha256=hashlib.sha256(body).hexdigest(),
                                    text_sha256=hashlib.sha256(document.encode('utf-8')).hexdigest(),
                                    template_ref=template_ref, template_sha256=template_sha256,
                                    other_template_ids=(), segment_count=len(texts))


def asked(evaluation) -> tuple:
    """(lines, rows): what a check of the note ``evaluation`` holds now reads - each fixed line he chose ({id, text,
    anchor}) and each table row as it prints ({id: its item's, text: its one line}), in the note's order."""
    return ([{'id': line['id'], 'text': line['text'], 'anchor': line['anchor']} for line in evaluation.fixed_lines],
            [{'id': row['id'], 'text': row['text'], 'cells': row['cells']} for row in evaluation.table_rows])


def for_check(loaded, transcript):
    """(request, lines, rows, context) for the loaded draft as it stands now (compose.load's), or RequestRefused."""
    evaluation = loaded.evaluation
    if not evaluation.readable:
        raise note_request.RequestRefused('the note cannot be read')
    lines, rows = asked(evaluation)
    request = build(f'{loaded.draft.template_id}@{loaded.draft.template_version}', loaded.draft.template_sha256,
                    transcript.segments, note_text(evaluation, lines, rows), lines, rows)
    return request, lines, rows, evaluation.line_context


def _answered(entries, asked_items, label, verdict) -> dict:
    """{id: entry}: exactly one entry for each item asked (its id ``label`` 1..n), each exactly {id, ``verdict`` (a
    boolean), quote (a string)}; ValueError otherwise."""
    wanted = {label.format(at) for at in range(1, len(asked_items) + 1)}
    found = {}
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) != {'id', verdict, 'quote'} \
                or entry['id'] not in wanted or entry['id'] in found or type(entry[verdict]) is not bool \
                or not isinstance(entry['quote'], str):
            raise ValueError('an entry is not of the answer shape')
        found[entry['id']] = entry
    if set(found) != wanted:
        raise ValueError('an item asked was not answered')
    return found


def _quoted(quote, spoken, written):
    """(quote, source) when ``quote`` is found as it stands in a transcript segment (`dictation`) or in one line of the
    note as it prints (`note`), else None. R5R-REG-1 (D635): the Note document prints an item's number before its
    sentences; a quote copied with it is taken without it, so what is recorded is words of the note, whatever renumbers
    the item later."""
    quote = ITEM_NUMBER.sub('', quote.strip(), count=1)
    if quote and any(quote in text for text in spoken):
        return quote, 'dictation'
    if quote and any(quote in text for text in written):
        return quote, 'note'
    return None


def read_answer(raw, lines, rows, segments, evaluation) -> tuple:
    """(line verdicts, row verdicts) of the answer, each list in the note's order - a line's {id, text, anchor, verdict,
    quote, source}, a row's {id, text, verdict, quote, source}; ValueError when the answer is not exactly the lists asked
    (`lines` when lines are, `rows` when rows are), each exactly one entry per id asked. A contradicted line whose quote
    is not found as it stands in a transcript segment or in one line of the note as it prints (checks.printed_lines -
    the reader its item's label reads too: R5-LC-2 of round 5, D627), or a wrong row whose quote is not found as it
    stands in a transcript segment (his dictation alone: CELL-5), is recorded `unchecked`; found, the line is
    `contradicted` and the row `doubted`."""
    data = json.loads(raw)
    keys = {key for key, items in (('lines', lines), ('rows', rows)) if items}
    if not isinstance(data, dict) or set(data) != keys or any(not isinstance(data[key], list) for key in keys):
        raise ValueError('not the answer shape')
    line_entries = _answered(data.get('lines', []), lines, LINE_ID, 'contradicted')
    row_entries = _answered(data.get('rows', []), rows, ROW_ID, 'wrong')
    spoken = [text for text in note_request.segment_texts(segments)]
    written = checks.printed_lines(evaluation.composition)

    def verdict(item, keys, entry, said, found_as, note_lines):
        made = {key: item[key] for key in keys} | {'verdict': checks.AGREES, 'quote': '', 'source': ''}
        if entry[said]:
            found = _quoted(entry['quote'], spoken, note_lines)
            if found is None:
                made['verdict'] = checks.UNCHECKED
            else:
                made.update(verdict=found_as, quote=found[0], source=found[1])
        return made
    # a row's quote is his dictation's alone (CELL-5 of B1's refutation; checks.ROW_SOURCES): one found only in the note
    # - the row's own line, or any other - shows him nothing he said, so the row is not checked
    return ([verdict(line, ('id', 'text', 'anchor'), line_entries[LINE_ID.format(at)], 'contradicted',
                     checks.CONTRADICTED, written) for at, line in enumerate(lines, 1)],
            [verdict(row, ('id', 'text'), row_entries[ROW_ID.format(at)], 'wrong', checks.DOUBTED, ())
             for at, row in enumerate(rows, 1)])


def read_verdicts(raw, lines, segments, evaluation) -> list:
    """The line verdicts of an answer to a check that asked about ``lines`` alone (read_answer's)."""
    return read_answer(raw, lines, (), segments, evaluation)[0]


def _not_checked(lines) -> list:
    return [{'id': line['id'], 'text': line['text'], 'anchor': line['anchor'], 'verdict': checks.UNCHECKED, 'quote': '',
             'source': ''} for line in lines]


def _rows_not_checked(rows) -> list:
    return [{'id': row['id'], 'text': row['text'], 'verdict': checks.UNCHECKED, 'quote': '', 'source': ''}
            for row in rows]


def result_op(*, context, lines, rows=(), state, kind='', run='', job=None) -> dict:
    """The check's result as the draft's act log holds it (NoteEdit.op): {op: line_check, state, kind, context, run,
    job, lines}, and `rows` when the check read table rows - a check of a note without one records what it always did."""
    op = {'op': checks.LINE_CHECK, 'state': state, 'kind': kind, 'context': context, 'run': run, 'job': job,
          'lines': lines}
    if rows:
        op['rows'] = list(rows)
    return op


def _record(dictation, draft, job, *, context, lines, rows=(), state, kind='', run=None) -> bool:
    """The result appended to the draft's act log, under the dictation's lock, while the dictation is in review and
    ``draft`` its live draft; False (nothing written) otherwise."""
    with transaction.atomic():
        locked = Dictation.objects.select_for_update().filter(pk=dictation.pk).first()
        live = compose.live_draft(locked) if locked is not None else None
        if locked is None or locked.state != Dictation.REVIEW or live is None or live.pk != draft.pk:
            return False
        NoteEdit.objects.create(draft=draft, created_by=None, op=result_op(
            context=context, lines=lines, rows=rows, state=state, kind=kind,
            run=str(run.pk) if run is not None else '', job=job.pk))
    return True


def _ended(dictation, draft, job, kind, *, context, lines, rows=(), run=None, job_state=DictationJob.FAILED, error=''):
    """A check that could not be made or read: every line and every row recorded not checked (the doctor confirms
    each)."""
    _record(dictation, draft, job, context=context, lines=_not_checked(lines), rows=_rows_not_checked(rows),
            state='not_checked', kind=kind, run=run)
    said = ROW_ERRORS if rows else ERRORS  # D784: a check of table rows says so
    return note_stage.NoteOutcome(state=job_state, failure_kind=kind, run_id=str(run.pk) if run is not None else None,
                                  error=error or said.get(kind, said[FAILED]))


def end_unclaimed(dictation, *, now=None) -> int:
    """D619 (5), the lead's decision after round 4 (D4BFAIL-1, R4B-PG-4): a check never blocks without end. A check_lines
    job of ``dictation`` still queued - no dictation thread has taken it up, as when the dictation loop is down (D-DB-19)
    or busy - ends here once it has waited CHECK_WAIT_SECONDS while the loop responds, or CHECK_WAIT_SILENT_SECONDS while
    it does not (D624): the job failed with WAITED, nothing sent; and when it
    is of the live draft of a dictation in review, every fixed line the note holds now is recorded not checked, so each
    becomes the must-act item "could not be checked" he answers Keep the line or Remove it, and Sign is no longer
    refused `checking` (only unresolved must-act items block a signature; billing never does, D549). Called by every
    route that reads or acts on the review (the page's poll of the detail among them). Under the dictation's lock; the
    loop's claim takes the job's row lock first, so a job a thread has taken is running and stays its thread's. Answers
    how many jobs it ended."""
    from studio import jobs as house_jobs  # here, not above: dictation.worker imports this module
    from dictation import worker
    now = now or timezone.now()
    pk = getattr(dictation, 'pk', dictation)
    checks_of = DictationJob.objects.filter(dictation_id=pk, kind=DictationJob.CHECK_LINES)
    if not checks_of.filter(state__in=(DictationJob.QUEUED, DictationJob.RUNNING)).exists():
        return 0  # the usual answer, read without a lock

    def due(silent):
        # D624: a check no thread took up waits CHECK_WAIT_SECONDS while the dictation loop responds (claimed first, it
        # waits for one running job), CHECK_WAIT_SILENT_SECONDS while it does not (nothing will claim it). C-1 (repair
        # 4's attack): a check a dictation thread took up and then lost with its whole loop (D-DB-19: only that loop
        # stops, its beat goes silent, and nothing sweeps the job until the worker is restarted by hand) ends the same way
        # once it has run the stale sweep's own bound (worker.STALE_JOB_SECONDS) with the loop silent; its runs are left
        # for the stale sweep, which settles a send in flight as unknown
        waited = CHECK_WAIT_SILENT_SECONDS if silent else CHECK_WAIT_SECONDS
        waiting = Q(state=DictationJob.QUEUED, created_at__lt=now - timedelta(seconds=waited))
        lost = Q(state=DictationJob.RUNNING, started_at__lt=now - timedelta(seconds=worker.STALE_JOB_SECONDS))
        return waiting | lost if silent else waiting
    if not checks_of.filter(due(house_jobs.worker_responding(name=worker.LOOP_BEAT) is not True)).exists():
        return 0
    ended = 0
    with transaction.atomic():
        locked = Dictation.objects.select_for_update().select_related('workspace').filter(pk=pk).first()
        if locked is None:
            return 0
        silent = house_jobs.worker_responding(name=worker.LOOP_BEAT) is not True  # read again under the lock
        for job in checks_of.filter(due(silent)).order_by('id'):
            rows = compose.table_note(locked)  # D784: a table note's check says so in its words
            if not DictationJob.objects.filter(pk=job.pk, state=job.state).update(
                    state=DictationJob.FAILED, error=(WAITED_ROWS if rows else WAITED) if job.state == DictationJob.QUEUED
                    else (LOST_ROWS if rows else LOST), finished_at=now):
                continue  # a dictation thread took it up, or finished it, meanwhile: it is its thread's
            ended += 1
            params = job.params if isinstance(job.params, dict) else {}
            loaded = compose.load(locked) if locked.state == Dictation.REVIEW else None
            recorded = loaded is not None and loaded.draft.pk == params.get('draft') and loaded.evaluation.readable \
                and bool(loaded.evaluation.fixed_lines or loaded.evaluation.table_rows)
            if recorded:
                lines, rows = asked(loaded.evaluation)
                recorded = _record(locked, loaded.draft, job, context=loaded.evaluation.line_context,
                                   lines=_not_checked(lines), rows=_rows_not_checked(rows), state='not_checked',
                                   kind=WAITED_KIND)
            audit.record(locked.workspace, 'dictation.lines_check_waited', dictation=str(locked.pk), job=job.pk,
                         waited_s=int((now - job.created_at).total_seconds()), recorded=bool(recorded), state_was=job.state)
    return ended


def end_unclaimed_all(*, now=None) -> int:
    """end_unclaimed for every dictation with a check queued past the shorter bound (the dictation loop's tick, D622;
    end_unclaimed decides by the loop's beat which bound applies, D624); answers how many jobs it ended."""
    now = now or timezone.now()
    pks = set(DictationJob.objects.filter(kind=DictationJob.CHECK_LINES, state=DictationJob.QUEUED,
                                          created_at__lt=now - timedelta(seconds=CHECK_WAIT_SILENT_SECONDS))
              .values_list('dictation_id', flat=True))
    return sum(end_unclaimed(pk, now=now) for pk in sorted(pks, key=str))


def check_lines(job, *, now):
    """Run one check_lines job at ``now``; the NoteOutcome lane W's loop settles it with (see the module)."""
    params = job.params if isinstance(job.params, dict) else {}
    dictation = Dictation.objects.select_related('workspace').filter(pk=job.dictation_id).first()
    if dictation is None or dictation.state != Dictation.REVIEW:
        return note_stage.NoteOutcome(state=DictationJob.CANCELLED, error=NOT_IN_REVIEW)
    loaded = compose.load(dictation)
    if loaded is None or loaded.draft.pk != params.get('draft'):
        return note_stage.NoteOutcome(state=DictationJob.CANCELLED, error=NOT_IN_REVIEW)
    draft, evaluation = loaded.draft, loaded.evaluation
    if not evaluation.readable or not (evaluation.fixed_lines or evaluation.table_rows):
        return note_stage.NoteOutcome(state=DictationJob.CANCELLED,
                                      error=NOTHING_TO_CHECK_ROWS if compose.table_note(dictation) else NOTHING_TO_CHECK)
    lines, rows = asked(evaluation)
    context = evaluation.line_context
    workspace = dictation.workspace
    # 1. the doctor's own job, and Dictation on for him now
    membership = note_stage._author_membership(dictation)
    if job.requested_by_id is None or job.requested_by_id != dictation.author_id or membership is None \
            or not access.on_for(membership):
        return _ended(dictation, draft, job, UNAVAILABLE, context=context, lines=lines, rows=rows)
    # 2. a job sends once
    earlier = list(DictationRun.objects.filter(job_id=job.pk).values_list('state', flat=True))
    if earlier:
        log.warning('check_lines job %s already made a send; it is not sent again', job.pk)
        if any(state in (DictationRun.RESERVED, DictationRun.SENDING) for state in earlier):
            return note_stage.NoteOutcome(state=DictationJob.CANCELLED, error=ALREADY_RAN)
        kind = UNKNOWN if DictationRun.UNKNOWN in earlier else FAILED
        return _ended(dictation, draft, job, kind, context=context, lines=lines, rows=rows, error=ALREADY_RAN)
    # 3. the confirmed transcript the draft was written from, and the writer
    transcript = note_stage.confirmed_transcript(dictation)
    writer = note_request.writer()
    if transcript is None or transcript.pk != draft.transcript_id or writer is None:
        return _ended(dictation, draft, job, UNAVAILABLE, context=context, lines=lines, rows=rows)
    # 4. holds; 5. an unknown send of this dictation; a send in flight
    if note_stage.note_hold_stands():
        return _ended(dictation, draft, job, HOLD, context=context, lines=lines, rows=rows)
    if note_stage.unknown_run_stands(dictation):
        return _ended(dictation, draft, job, UNKNOWN, context=context, lines=lines, rows=rows)
    if note_stage.send_in_flight(dictation):
        return note_stage.NoteOutcome(state=DictationJob.CANCELLED, error=IN_FLIGHT)
    # 6. the live gate
    if writer.mode == note_request.LIVE and note_request.live_gate_problem(dictation, job.requested_by):
        log.warning('dictation %s: the lines were not checked (the live gate refused)', dictation.pk)
        return _ended(dictation, draft, job, UNAVAILABLE, context=context, lines=lines, rows=rows)
    # 7. the request and its count
    try:
        request, lines, rows, context = for_check(loaded, transcript)
    except note_request.RequestRefused as exc:
        log.warning('dictation %s: no line check request could be built (%s)', dictation.pk, exc.reason)
        return _ended(dictation, draft, job, UNAVAILABLE, context=context, lines=lines, rows=rows)
    counted, worst = None, Decimal(0)
    if writer.endpoint:
        audit.record(workspace, 'dictation.lines_counting', dictation=str(dictation.pk), job=str(job.pk),
                     request_sha256=request.sha256)
        counted = writer.count_input_tokens(request)
        if type(counted) is not int or counted < 1:
            audit.record(workspace, 'dictation.lines_count_failed', dictation=str(dictation.pk), job=str(job.pk))
            return _ended(dictation, draft, job, BUSY, context=context, lines=lines, rows=rows)
        worst = pricing.worst_case_usd(counted, CHECK_MAX_TOKENS, attempts=1)
    units = note_request.usd_units(worst)
    ceiling = Decimal(settings.DICTATION_CEILING_USD)
    # 8. reserved under the dictation's lock, before any network traffic
    reserve_failed = False
    with transaction.atomic():
        locked = Dictation.objects.select_for_update().filter(pk=dictation.pk).first()
        live = compose.live_draft(locked) if locked is not None else None
        if locked is None or locked.state != Dictation.REVIEW or live is None or live.pk != draft.pk:
            return note_stage.NoteOutcome(state=DictationJob.CANCELLED, error=NOT_IN_REVIEW)
        if note_stage.unknown_run_stands(locked):
            return _ended(locked, draft, job, UNKNOWN, context=context, lines=lines, rows=rows)
        if note_stage.send_in_flight(locked):
            return note_stage.NoteOutcome(state=DictationJob.CANCELLED, error=IN_FLIGHT)
        spent = dictation_jobs.spent_usd(locked)
        if spent + worst > ceiling:
            log.info('dictation %s: the line check was refused at the ceiling (spent %s, worst case %s)', locked.pk,
                     spent, worst)
            return _ended(locked, draft, job, CEILING, context=context, lines=lines, rows=rows)
        try:
            with transaction.atomic():
                run = dictation_jobs.reserve_run(locked, DictationRun.CHECK_LINES, units)
                given = DictationRun.objects.filter(pk=run.pk, state=DictationRun.RESERVED, sent=False).update(
                    job=job, account=DictationRun.ANTHROPIC, adapter_version=REQUEST_VERSION,
                    request_sha256=request.sha256, request_body=request.params, text_sha256=request.text_sha256,
                    requested_model=note_request.NOTE_MODEL,
                    authorization_ref=settings.NOTE_AUTHORIZATION_REF if writer.mode == note_request.LIVE else '',
                    requested_by_id=job.requested_by_id, worst_case_units=units,
                    worst_case_basis=('counted input' if counted else 'replay: nothing billed')
                    + f'; max_tokens {CHECK_MAX_TOKENS}; one attempt; studio.fable.pricing rates')
                if given != 1:
                    raise RuntimeError('the reserved check run is not reserved')
        except dictation_jobs.SendRefused as refused:
            # the run's own refusals, read again under the lock: the ceiling, a hold, an unknown run, one in flight
            kind = CEILING if isinstance(refused, dictation_jobs.CeilingReached) else \
                HOLD if isinstance(refused, dictation_jobs.HoldStands) else \
                UNKNOWN if isinstance(refused, dictation_jobs.ReconcileFirst) else None
            if kind is None:
                return note_stage.NoteOutcome(state=DictationJob.CANCELLED, error=IN_FLIGHT)
            return _ended(locked, draft, job, kind, context=context, lines=lines, rows=rows)
        except Exception as exc:  # noqa: BLE001 - nothing was sent; the type alone is logged
            log.error('dictation %s: the check run could not be reserved (%s); nothing was sent', locked.pk,
                      type(exc).__name__)
            reserve_failed = True
    if reserve_failed:
        return _ended(dictation, draft, job, FAILED, context=context, lines=lines, rows=rows, error=NOT_RESERVED)
    # 9. marked sending under the lock, sent once, settled once
    try:
        dictation_jobs.mark_sending(run)
    except Exception as exc:  # noqa: BLE001 - nothing was sent
        log.error('dictation run %s could not be marked sending (%s); nothing was sent', run.pk, type(exc).__name__)
        note_stage._settle_reservation(run)
        return _ended(dictation, draft, job, FAILED, context=context, lines=lines, rows=rows, run=run, error=NOT_STARTED)
    audit.record(workspace, 'dictation.lines_sending', dictation=str(dictation.pk), run=str(run.pk), mode=writer.mode,
                 request_sha256=request.sha256, lines=len(lines), **({'rows': len(rows)} if rows else {}))
    try:
        outcome = writer.send(request)
    except Exception as exc:  # noqa: BLE001 - a writer that raised may have sent: its outcome is unknown
        from studio.fable import client as fable_client
        log.error('the writer raised while sending check run %s (%s)', run.pk, type(exc).__name__)
        outcome = fable_client.unknown_outcome(exc, sent=bool(writer.endpoint))
    try:
        with transaction.atomic():
            settled = dictation_jobs.settle(run, note_stage._settled_as(outcome))
    except Exception as exc:  # noqa: BLE001 - the run must not stay `sending`
        log.error('the outcome of check run %s could not be recorded (%s)', run.pk, type(exc).__name__)
        note_stage._settle_unrecorded(run, outcome)
        return _ended(dictation, draft, job, UNKNOWN, context=context, lines=lines, rows=rows, run=run,
                      job_state=DictationJob.UNKNOWN if outcome.sent else DictationJob.FAILED)
    if getattr(settled, 'state', None) != outcome.state:
        log.error('the outcome of check run %s was not recorded as it came back', run.pk)
        return _ended(dictation, draft, job, UNKNOWN, context=context, lines=lines, rows=rows, run=run,
                      job_state=DictationJob.UNKNOWN if outcome.sent else DictationJob.FAILED)
    audit.record(workspace, 'dictation.lines_finished', dictation=str(dictation.pk), run=str(run.pk),
                 state=outcome.state, http_status=outcome.http_status, failure_kind=outcome.failure_kind,
                 usage=dict(outcome.usage or {}), latency_ms=outcome.latency_ms)
    # 10. the answer
    if outcome.state == 'succeeded':
        raw = note_request.answer_text(outcome.message)
        try:
            read = read_answer(raw, lines, rows, transcript.segments, evaluation) if raw is not None else None
        except (ValueError, TypeError) as exc:
            log.info('dictation %s: the line check answer was not readable (%s)', dictation.pk, type(exc).__name__)
            read = None
        if read is None:
            return _ended(dictation, draft, job, UNREADABLE, context=context, lines=lines, rows=rows, run=run)
        verdicts, row_verdicts = read
        written = _record(dictation, draft, job, context=context, lines=verdicts, rows=row_verdicts, state='checked',
                          run=run)
        if not written:
            return note_stage.NoteOutcome(state=DictationJob.CANCELLED, run_id=str(run.pk), error=ANSWERED_LATE)
        audit.record(workspace, 'dictation.lines_checked', dictation=str(dictation.pk), run=str(run.pk),
                     lines=len(verdicts),
                     contradicted=sum(1 for verdict in verdicts if verdict['verdict'] == checks.CONTRADICTED),
                     unchecked=sum(1 for verdict in verdicts if verdict['verdict'] == checks.UNCHECKED),
                     **({'rows': len(row_verdicts),
                         'doubted': sum(1 for verdict in row_verdicts if verdict['verdict'] == checks.DOUBTED),
                         'rows_unchecked': sum(1 for verdict in row_verdicts if verdict['verdict'] == checks.UNCHECKED)}
                        if row_verdicts else {}))
        return note_stage.NoteOutcome(state=DictationJob.SUCCEEDED, run_id=str(run.pk))
    if outcome.state == 'unknown':
        return _ended(dictation, draft, job, UNKNOWN, context=context, lines=lines, rows=rows, run=run,
                      job_state=DictationJob.UNKNOWN)
    if outcome.state == 'not_sent':
        return _ended(dictation, draft, job, UNAVAILABLE, context=context, lines=lines, rows=rows, run=run)
    kind = outcome.failure_kind if outcome.failure_kind in OUTCOME_KINDS else FAILED
    return _ended(dictation, draft, job, kind, context=context, lines=lines, rows=rows, run=run)
