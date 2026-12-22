"""Release 4.7's quote check, the Django side (the owner's D1071 and his standing D568; rulings R47-1 to R47-7, R47-9):
one second reading, per coding round, of the quotes that come from pages with no text layer (studio.fable.quotecheck:
the texts, the request, the reply's reading).

Where it runs: in the code job, inside studio.jobs._code, after the combination and the official list's holds and before
the answer step's rules and both places that write a round done - so nothing later undoes its hold, and billing and
decisions never meet a half-applied hold. The answer step is told each line's status as it stood before the check
(release 4.7's repair; the refutation's R47-ID-1 and R47-ID-2): the finder's and the answer checker's requests are byte
for byte the same with the switch off or on, and a Resume reuses their paid reads as before. It is no job kind of its
own.

Which lines (R47-3): a code line, or with ICD-10 on a diagnosis, whose status a person can decide now (ready or
needs_review: studio.decisions.DECIDABLE) and whose quotes studio.pagecheck.reads_again reads again - uncited, the page
check ran, every quote names a page of the file and every such page is a picture or drawn text. One predicate: the step
reads it here (in_check) and every surface reads it through studio.customer.page_note, over the same quotes and the same
citations - since release 5.1 (R51-1) without those on such a page (studio.customer.citations_index), so a scan whose one
fax line the API cited is read again as a scan with no text is. A needs_answer line is checked in the round that makes it
decidable; a not_supported one never is. Release 5.1 (R51-6, R51-7): two kinds of ready, uncited line wait for a person
with nothing sent for them (waits): one whose quotes may come from a page the page check never looked at, and one with
no quote to show that the API cited on scanned pages alone.

The send: one request a pass (studio.fable.quotecheck.request), sent by studio.jobs._send - the member's Stop, the holds,
the free count audited first, the document's ceiling at its own send (R47-5: its purpose, 'quote_check', is in no
studio.jobs.PURPOSES, so it never counts against a later coder send), a provider slot, the run reserved before any
network I/O - with this module's refusal, which ends the step and never the round (D390 (c); the answer step's rule,
D-X-60). The worker's stopping is read before the send (D-X-57), so a parked worker never starts it. A kept run of this
very request (the revision's, by its sha256, whichever model it names) is reused when it succeeded; one that may have
been billed with no usable answer - unknown and not reconciled, still sending, or failed with usage - is never sent
again; one refused before it answered may be sent again by a later pass.

Fail closed, only toward a person (R47-4): each line in the check gets page_reading = {'v': 1, 'quotes': one answer word
or None per item of its evidence (None for a blank quote), 'why': '' when the reading answered, else one fixed word,
'held': bool} in the stored rows (CodingRound.codes and .diagnoses, written by the done write that writes them: no
migration, R47-9), and a ready line unless every one of its quotes was read on its page ("in other words" counts) moves
to needs_review - a refused, failed, unknown, unread or capped reading holds it too. Nothing else of any row changes:
not its code, units, modifiers, evidence, reason, question, second check, listing or reference, and no studio_reason is
written. The round is never failed, cancelled or queued again because of the check: a refusal (QuoteCheckSkipped), a
Stop (StageCancelled), no free slot (Requeue) and any other exception (logged by its class alone) only end the step.

The place (release 5.1: R51-2, R51-3): the same reading says where it found each quote, and page_reading then also has
'places' - one box or None per item of its evidence (studio.fable.quotecheck.place) - only when at least one is a place;
'v' stays 1 and every reader takes a record without the key. It decides nothing: not an answer, a hold, a status or a
word of any note, report or audit row. The viewer marks it (studio.customer.page_note's 'places').

The audit (R47-5): _send's provider events with purpose 'quote_check', and one step event, quotes.checked - ids, counts
and fixed words only ("Events carry ids and counts, never note text"). The switch is settings.QUOTE_CHECK, off by
default so every pin holds on every head (R47-7; the installer writes on); its effort settings.QUOTE_CHECK_EFFORT."""
from __future__ import annotations

import logging

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

from . import audit, customer, jobs, models, pagecheck
from .fable import BUSY, FAILED, UNAVAILABLE, UNKNOWN, UNREADABLE
from .fable import quotecheck as fable_quotecheck
from .fable import result as fable_result

log = logging.getLogger(__name__)

Run = models.ProviderRun
OFF, ON = 'off', 'on'  # settings.QUOTE_CHECK_MODES, read by mode() alone
MODES = (OFF, ON)
VERSION = 1
KEY = 'page_reading'  # the stored row's key of a line's reading (studio.customer reads it by this name)
READY, NEEDS_REVIEW = fable_result.READY, fable_result.NEEDS_REVIEW
DECIDABLE = (READY, NEEDS_REVIEW)  # studio.decisions.DECIDABLE (held equal by tests/test_quote_check.py)
PURPOSE = fable_quotecheck.PURPOSE
EVENT = 'quotes.checked'
# why a reading was not made (page_reading's 'why'), beside studio.fable's failure kinds a run or a refusal gives (hold,
# ceiling, busy, unknown, failed, declined, too_long, unavailable, document, unreadable) and the reply's own (reply)
STOPPED = 'stopped'  # a member's Stop, seen before the send
STOPPING = 'stopping'  # the worker was asked to stop (D-X-57)
UNSENT = 'unsent'  # no quote of the check could be sent (each over QUOTE_CHARS, past QUOTES_MAX, or not carried)
ERROR = 'error'  # an exception inside the step (logged by its class)
UNLOOKED = pagecheck.UNLOOKED  # release 5.1 (R51-6): the page check never looked at a page the quotes may come from
NO_QUOTE = pagecheck.NO_QUOTE  # release 5.1 (R51-7): the line has no quote, and was cited on scanned pages alone
REPLY = fable_quotecheck.REPLY


class QuoteCheckSkipped(Exception):
    """The check ends early for ``kind`` (a fixed word): a refusal inside its send (_send's and _worst_case's
    ``refused``: a hold, the ceiling, a failed count, an outcome that could not be recorded). The round goes on to its
    done write, every line in the check not read and held."""

    def __init__(self, kind: str):
        super().__init__(kind)
        self.kind = kind


def mode() -> str:
    """The check's switch (settings.QUOTE_CHECK, read here alone): 'off' sends nothing and every request and done write
    is release 4.6's; 'on' reads again. A value outside MODES - which only an override in a test could give,
    settings.py refusing it at import - is refused."""
    value = getattr(settings, 'QUOTE_CHECK', OFF)
    if value not in MODES:
        raise ImproperlyConfigured(f'QUOTE_CHECK must be one of {", ".join(MODES)}, not {value!r}.')
    return value


def _refused(round_, kind, **_unused):
    """The check's ``refused`` for studio.jobs._send: in place of _fail - never around it - a refusal inside the send
    ends the check, never the round (D390 (c); the answer step's rule, D-X-60)."""
    raise QuoteCheckSkipped(kind)


def in_check(row, index, page_facts) -> bool:
    """Whether ``row`` (a stored code or diagnosis row) is read again: its status one a person can decide now (ready or
    needs_review) and its quotes, as the page shows them, read again from the page images (studio.pagecheck.reads_again,
    the one predicate every surface reads too) - ``index``: the round's citations as studio.customer indexes them."""
    if not isinstance(row, dict) or row.get('status') not in DECIDABLE or not isinstance(row.get('line'), str):
        return False
    return pagecheck.reads_again(page_facts, customer.quotes(row, index), customer.cited(row, index))


def waits(row, index, page_facts, stored) -> str:
    """Release 5.1: why ``row``, a ready line with no citation, waits for a person though nothing is read again, or ''.
    UNLOOKED (R51-6): its quotes may come from a page the page check never looked at (studio.pagecheck.looked_at);
    nothing says whether that page is a scan, so nothing has read them again. NO_QUOTE (R51-7): it has no quote to show,
    for all the API cited for it lies on scanned pages (left out of ``index``; ``stored``: the index of every
    citation)."""
    if not isinstance(row, dict) or row.get('status') != READY or not isinstance(row.get('line'), str) \
            or customer.cited(row, index):
        return ''
    shown = customer.quotes(row, index)
    if not shown:
        return NO_QUOTE if customer.cited(row, stored) else ''
    return '' if pagecheck.looked_at(page_facts, shown) else UNLOOKED


def _quotes(row) -> list:
    """The non-blank evidence quotes of ``row`` as stored: [(position, text, page)]."""
    evidence = row.get('evidence') if isinstance(row.get('evidence'), list) else []
    return [(position, item['quote'], item.get('page')) for position, item in enumerate(evidence)
            if isinstance(item, dict) and isinstance(item.get('quote'), str) and item['quote'].strip()]


def _run_why(run) -> str:
    """Why a run that did not succeed gives no reading: its own failure kind, else its state's (the answer step's
    reading of a run, never studio.jobs._settled, which fails the round)."""
    if run.state in (Run.UNKNOWN, Run.SENDING):
        return UNKNOWN
    return (run.scope or {}).get('failure_kind') or {Run.NOT_SENT: UNAVAILABLE, Run.CANCELLED: STOPPED}.get(
        run.state, FAILED)


def _reading(job, round_, document, coder, sent) -> tuple:
    """({id: answer word}, why, {id: place}) of the one request about ``sent``: a kept run of it reused, a kept run that
    may have been billed never sent again, else - unless the worker is stopping - one send through studio.jobs._send."""
    request = fable_quotecheck.request(document, sent=sent, effort=settings.QUOTE_CHECK_EFFORT,
                                       model=jobs.round_model(round_, 'MODEL_QUOTE_CHECK'))
    kept = jobs.kept_check(round_, PURPOSE, request)
    if kept is not None and kept.state == Run.SUCCEEDED:
        run = kept
    elif kept is not None and jobs.never_again(kept):
        return {}, _run_why(kept), {}
    else:
        if jobs.worker_stopping():  # D-X-57: a parked worker never starts the check's send
            return {}, STOPPING, {}
        try:
            run = jobs._send(job, round_, PURPOSE, request, coder, refused=_refused)
        except QuoteCheckSkipped as exc:
            return {}, exc.kind, {}
        except jobs.StageCancelled:
            return {}, STOPPED, {}
        except jobs.Requeue:  # no free slot: the round's coding is finished, never queued again for the check (D-F-49)
            return {}, BUSY, {}
    if run.state != Run.SUCCEEDED:
        return {}, _run_why(run), {}
    try:
        message = jobs.stored_message(run)
    except ValueError:
        return {}, UNREADABLE, {}
    answers, why = fable_quotecheck.read_reply(message, [item['id'] for item in sent])
    return answers, why, fable_quotecheck.read_places(message, answers)


def _attached(row, answers: dict, why: str, places: dict) -> dict:
    """``row`` with its reading: one answer word per evidence item (None for a blank quote; not_read for every quote when
    the reading was not made), and - a ready line whose quotes were not every one read on its page - needs_review, held.
    Release 5.1: with 'places', one box or None per evidence item, when a quote of the line has one in ``places`` -
    read after the hold, which never sees them (R51-3). Nothing else of the row changes."""
    evidence = row.get('evidence') if isinstance(row.get('evidence'), list) else []
    per_item = [None] * len(evidence)
    for position, text, page in _quotes(row):
        per_item[position] = fable_quotecheck.NOT_READ if why else answers.get(
            fable_quotecheck.key(text, page), fable_quotecheck.NOT_READ)
    given = [answer for answer in per_item if answer is not None]
    held = row.get('status') == READY and not (given and all(
        answer in fable_quotecheck.ON_THE_PAGE for answer in given))
    out = {**row, KEY: {'v': VERSION, 'quotes': per_item, 'why': why, 'held': held}}
    if held:
        out['status'] = NEEDS_REVIEW
    found = {position: places.get(fable_quotecheck.key(text, page)) for position, text, page in _quotes(row)}
    if any(found.values()):
        out[KEY]['places'] = [found.get(position) for position in range(len(evidence))]
    return out


def step(job, round_, document, coder, combined: dict, found: dict, citations) -> tuple:
    """The check of ``round_`` (module docstring): (combined, found) as the done write writes them - the very objects
    given when nothing is read again (the switch off, no page check that ran, no line in the check), so every request and
    done write is release 4.6's; else with each line in the check read and, when not every quote was read on its page,
    held. Never raises an Exception: what ends it only ends the check, logged by its class alone, and the round goes
    on (studio.tests' fake coder's UnknownSystem, a BaseException, still propagates)."""
    if mode() != ON:
        return combined, found
    try:
        page_facts = getattr(round_, 'page_facts', None)
        if document.kind not in jobs.PAGE_CHECKED_KINDS:
            return combined, found  # a text file or a paste: it has no pages, and release 4.6's notes stand
        index = customer.citations_index(citations, page_facts)  # R51-1: none on a page with no text of its own
        codes = list(combined.get('codes') or [])
        diagnoses = list(found.get('diagnoses') or []) if isinstance(found, dict) else []
        chosen = [(name, position) for name, rows in (('codes', codes), ('diagnoses', diagnoses))
                  for position, row in enumerate(rows) if in_check(row, index, page_facts)]
        stored, waiting = customer.citations_index(citations), {}  # {why: [(rows' key, position)]}
        for name, rows in (('codes', codes), ('diagnoses', diagnoses)):
            for position, row in enumerate(rows):
                reason = waits(row, index, page_facts, stored)
                if reason:
                    waiting.setdefault(reason, []).append((name, position))
    except Exception as exc:  # noqa: BLE001 - logged; the lines keep release 4.6's notes, the round goes on
        log.error('the quote check could not choose its lines for round %s (%s)', round_.pk, type(exc).__name__)
        return combined, found
    if not chosen and not waiting:
        return combined, found
    rows = {'codes': codes, 'diagnoses': diagnoses}
    for reason, held in waiting.items():  # nothing is sent for them: each waits for a person
        for name, position in held:
            rows[name][position] = _attached(rows[name][position], {}, reason, {})
        _audit(job, round_, held, rows, {}, {}, reason)
    if chosen:
        _read_again(job, round_, document, coder, rows, chosen)
    return ({**combined, 'codes': rows['codes']},
            {**found, 'diagnoses': rows['diagnoses']} if isinstance(found, dict) and 'diagnoses' in found else found)


def _read_again(job, round_, document, coder, rows, chosen):
    """The one reading of the quotes of ``chosen`` ([(rows' key, position)]), attached to their rows in ``rows``, and its
    audit."""
    quotes = [(text, page) for name, position in chosen for _at, text, page in _quotes(rows[name][position])]
    sent, ids = fable_quotecheck.items(quotes)
    answers, why, places = {}, UNSENT, {}
    if sent:
        try:
            given, why, boxes = _reading(job, round_, document, coder, sent)
        except Exception as exc:  # noqa: BLE001 - logged; every line in the check not read, the ready ones held
            log.error('the quote check failed unexpectedly for round %s (%s)', round_.pk, type(exc).__name__)
            given, why, boxes = {}, ERROR, {}
        if not why:  # {quote's key: its answer}; a key not sent reads not_read, and has no place
            answers = {quote: given.get(ident, fable_quotecheck.NOT_READ) if ident else fable_quotecheck.NOT_READ
                       for quote, ident in ids.items()}
            places = {quote: boxes[ident] for quote, ident in ids.items() if ident in boxes}
    for name, position in chosen:
        rows[name][position] = _attached(rows[name][position], answers, why, places)
    _audit(job, round_, chosen, rows, ids, answers, why)


def _audit(job, round_, chosen, rows, ids, answers, why):
    """quotes.checked: the round, how many lines were read and held, how many distinct quotes took each answer, and why
    the reading was not made ('' when it was) - ids, counts and fixed words only. A record that cannot be written is
    logged by its class alone; the round goes on."""
    taken = [answers.get(name, fable_quotecheck.NOT_READ) for name in ids]
    counts = {answer: taken.count(answer) for answer in fable_quotecheck.READINGS}
    held = sum(1 for name, position in chosen if rows[name][position][KEY]['held'])
    try:
        audit.record(job.encounter.workspace, EVENT, encounter=job.encounter, round=str(round_.pk), lines=len(chosen),
                     quotes=len(ids), held=held, reason=why, **counts)
    except Exception as exc:  # noqa: BLE001 - logged; the reading is in the rows the done write writes
        log.error('the quote check of round %s could not be audited (%s)', round_.pk, type(exc).__name__)


# --- what a surface reads back -----------------------------------------------------------------------------------------

def reading_of(row):
    """The stored reading of ``row`` ({v, quotes, why, held}, and places when it has one), or None for a row that
    carries none."""
    reading = row.get(KEY) if isinstance(row, dict) else None
    return reading if isinstance(reading, dict) else None


# --- the console ---------------------------------------------------------------------------------------------------------

def runs_of(encounter) -> list:
    """The check's runs of ``encounter``, oldest first: one statement (its foreign-key index), as the specialty check's."""
    return list(Run.objects.filter(encounter_id=encounter.pk, purpose__in=fable_quotecheck.PURPOSES)
                .select_related('reconciled_by').order_by('created_at', 'pk'))


def card(round_, *, content: bool):
    """The round card's "Quote check" (ops_encounter.html), from the round's own stored rows - no statement: with the
    content closed, fixed words and counts only (how many lines were read and held, how many of their quotes took each
    answer and, release 5.1, have a place, why the reading was not made; apart from them, how many lines wait though
    nothing was read again: 'waiting', by their reason); with it open (``content``), each line's reading - its line,
    status, each quote's answer word and how many have a place - never a quote's words nor a box. None when no line of
    the round carries a reading."""
    lines = []
    for name in ('codes', 'diagnoses'):
        stored = getattr(round_, name, None)
        for row in stored if isinstance(stored, list) else ():
            reading = reading_of(row)
            if reading is not None:
                quotes = reading.get('quotes') if isinstance(reading.get('quotes'), list) else []
                boxes = reading.get('places') if isinstance(reading.get('places'), list) else []
                lines.append({'line': row.get('line') if isinstance(row.get('line'), str) else '',
                              'status': row.get('status') if isinstance(row.get('status'), str) else '',
                              'held': reading.get('held') is True,
                              'why': reading.get('why') if isinstance(reading.get('why'), str) else '',
                              'answers': [answer if answer in fable_quotecheck.READINGS else fable_quotecheck.NOT_READ
                                          for answer in quotes if answer is not None],
                              'places': sum(1 for box in boxes if fable_quotecheck.place(box) is not None)})
    if not lines:
        return None
    read = [line for line in lines if line['why'] not in pagecheck.WAITING]
    every = [answer for line in read for answer in line['answers']]
    whys = sorted({line['why'] for line in read if line['why']})
    waiting = [line['why'] for line in lines if line['why'] in pagecheck.WAITING]
    return {'lines': len(read), 'held': sum(1 for line in read if line['held']),
            'counts': [(answer, every.count(answer)) for answer in fable_quotecheck.READINGS],
            'places': sum(line['places'] for line in read), 'why': ', '.join(whys),
            'waiting': [(why, waiting.count(why)) for why in sorted(set(waiting))],
            'readings': lines if content else []}
