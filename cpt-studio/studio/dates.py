"""The date of service of an uploaded PDF, read before it is coded (the bulk upload, studio.bulk; the owner's direction
of 2026-12-02: "date of service i want to make ppl check in minimum way so put a agent or anything ... because this 100
fiels could be a happend in diffrent time date"; the lead's design, STATE.md 2026-12-02T06:55Z). The date picks the
code-set release a document is coded with, so it is known before round 1 is made.

Three steps, each stricter than the next would be alone:

1. **The strict labelled reader** (service_date): the acc2 runner's reader, reused (/home/claude/cpt-acc2-20261201/
   tools/screen_pdfs.py sha256 3d3e211e..., DECISIONS D516, refuted K-1-0 to K-1-4 and proven on the owner's 120
   PDFs: every one read). One deterministic pattern over the PDF's own text AS LAID OUT (pypdf's layout mode, so a
   table's header row is one line: K-1-0): a label - date of service, service date, DOS, date of (the) procedure,
   procedure date, date of (the) surgery or operation, surgery or operation date, and here also date of (the)
   encounter or visit, encounter or visit date - at the start of its field, then on its line, or on the next when the
   label stands alone on its line, a date (ISO; M/D/YYYY, M-D-YYYY or M/D/YY in US order; "Month D, YYYY"; "D Month
   YYYY") and every date a range or a list joins to it (K-1-2). A label one space behind a word or a comma is prose or
   another event's name ("after the date of surgery", "next visit date"): never read, and a date after it that the
   document's own labels do not read holds the document (K-1-3). Every label must read its date (K-1-4's gap). The
   document reads when its labels read exactly ONE distinct date inside the window (window: 2000-01-01 to tomorrow,
   UTC - a date of service is never in the future, and none before 2000 is a date this service codes); otherwise a
   reason, and never a guess. Two changes from acc2, both toward holding: the window replaces acc2's installed-release
   window (2025-10-01..2027-09-30), and a PDF of more pages than PDF_PAGES is never read here. Unlabelled dates (birth,
   admission, a signature, a report's own date) are never read.
2. **The AI read**, only where the strict reader reads no date: claude-fable-5-2 through the platform's own provider
   path and records (studio.bulk sends it under studio.jobs' send discipline: a ProviderRun of purpose
   DATE_READER, spend-checked, audited), asked for the date of service and the words of the note that state it.
   Its answer is believed only when (verify): its JSON is strict and names a real date inside the window; its quote
   is the note's own words - found in a passage the API itself cited from the document in that answer, or in the
   PDF's own text - and holds that date and no other; neither it nor the lines it stands on (or the passage the API
   cited) names a date of birth or another event (R4, R7); its own words say what took place on that date, unless
   the date is one the strict reader read under a service label (R8: EVIDENCE); and, when the strict reader read
   labelled dates, its date is one of them (else they disagree), and when the strict reader doubted a date (a label
   in words), it is not that date.
3. **A person** confirms every other document, in one list (studio.bulk.confirm), before it is coded.

No local PDF reading anywhere else (the coding step sends the original to the API: studio.fable.document). The text
is read here only, by pypdf in a bounded child of the worker (studio.bounded: PDF_TEXT_SECONDS of wall clock,
PDF_TEXT_MEMORY_BYTES of address-space growth, one at a time per process), and kept nowhere but the reading's quotes.
This module is Django-free but for the date and the settings' worker figures; the web imports it (studio.bulk) and
never runs pypdf or the SDK: both are imported inside the functions only a worker's date stage calls.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import io
import json
import logging
import re
import threading
import unicodedata
from typing import Optional

log = logging.getLogger(__name__)

# --- step 1: the strict labelled reader (acc2's, K-1-0 to K-1-4) ---------------------------------------------------------

DOS_LABEL = re.compile(
    r'(?i)(?<![a-z])(?:(?P<service>date\s+of\s+service|service\s+date)|(?P<dos>d\.?o\.?s\.?)'
    r'|(?P<procedure>date\s+of\s+(?:the\s+)?procedure|procedure\s+date)'
    r'|(?P<surgery>date\s+of\s+(?:the\s+)?(?:surgery|operation)|(?:surgery|operation)\s+date)'
    r'|(?P<encounter>date\s+of\s+(?:the\s+)?(?:encounter|visit)|(?:encounter|visit)\s+date))(?![a-z])')
LABEL_KINDS = ('service', 'dos', 'procedure', 'surgery', 'encounter')
# after the label: a bracketed note of up to 30 characters ("(DOS)"), a colon or dash, and at most one line break
DOS_AFTER = re.compile(r'[ \t]*(?:\([^()\n]{0,30}\)[ \t]*)?(?:[:#\-–—][ \t]*)?(?:\n[ \t]*)?')
DATE_AT = re.compile(
    r'(?P<iso>(?P<y1>\d{4})-(?P<m1>\d{2})-(?P<d1>\d{2}))(?![0-9/])'
    r'|(?P<us>(?P<m2>\d{1,2})(?P<s2>[/-])(?P<d2>\d{1,2})(?P=s2)(?P<y2>\d{4}|\d{2}))(?![0-9/-])'
    r'|(?P<month>(?P<n3>[A-Za-z]{3,9})\.?\s+(?P<d3>\d{1,2})(?:st|nd|rd|th)?,?\s+(?P<y3>\d{4}))(?![0-9])'
    r'|(?P<day>(?P<d4>\d{1,2})\s+(?P<n4>[A-Za-z]{3,9})\.?,?\s+(?P<y4>\d{4}))(?![0-9])')
# a range or a list after a date (K-1-2): each date it joins counts - two of them hold the document
DATE_RANGE = re.compile(r'(?i)[ \t]*(?:(?:-|–|—|to|through|thru|and|or|&|\+|/|,|;)[ \t]*)+')
# K-1-3: the characters before a label that make it words - a letter or a comma, then one space (acc2's rule) or two:
# justified prose, as pypdf lays it out, stretches the gap between words (the refutation's R2: 'hernia repair,  date of
# surgery 2019-05-01' read as the date of service); three spaces or more stay a field's gap (a table row)
IN_WORDS = re.compile(r'(?i)[a-z,] {1,2}')
MONTHS = {'january': 1, 'jan': 1, 'february': 2, 'feb': 2, 'march': 3, 'mar': 3, 'april': 4, 'apr': 4, 'may': 5,
          'june': 6, 'jun': 6, 'july': 7, 'jul': 7, 'august': 8, 'aug': 8, 'september': 9, 'sep': 9, 'sept': 9,
          'october': 10, 'oct': 10, 'november': 11, 'nov': 11, 'december': 12, 'dec': 12}
EARLIEST = dt.date(2000, 1, 1)  # no date of service before it is read as one, by any step
QUOTE_CHARS = 200  # a reading's quote: the label through its dates, on one line, at most this long
# the reasons a document is not read here (service_date's 'reason'); 'unreadable' and 'too_many_pages' are the text's
REASONS = ('no_text', 'no_label', 'label_without_date', 'label_in_words', 'invalid_date', 'day_first', 'several_dates',
           'outside_window', 'unreadable', 'too_many_pages')


def today_utc(now=None) -> dt.date:
    """Today's date in UTC (``now``: an aware datetime, timezone.now() by default)."""
    from django.utils import timezone

    return (now or timezone.now()).astimezone(dt.timezone.utc).date()


def window(today: Optional[dt.date] = None) -> tuple:
    """(the earliest, the latest) date of service any step reads: EARLIEST, and tomorrow (UTC) - a practice a day ahead
    of UTC writes tomorrow's UTC date for today's visit."""
    today = today or today_utc()
    return EARLIEST, today + dt.timedelta(days=1)


def in_window(value: str, today: Optional[dt.date] = None) -> bool:
    """Whether ``value`` (YYYY-MM-DD) is a real date inside window(today)."""
    try:
        day = dt.date.fromisoformat(value) if isinstance(value, str) and len(value) == 10 else None
    except ValueError:
        day = None
    if day is None:
        return False
    first, last = window(today)
    return first <= day <= last


def _date_at(text: str, start: int):
    """(YYYY-MM-DD or 'invalid', its form, where it ends) for a date token exactly at ``start``, else None."""
    match = DATE_AT.match(text, start)
    if not match:
        return None
    if match.group('iso'):
        year, month, day, form = match.group('y1'), match.group('m1'), match.group('d1'), 'iso'
    elif match.group('us'):
        year, month, day = match.group('y2'), match.group('m2'), match.group('d2')
        form = 'us_2' if len(year) == 2 else 'us_4'
        year = str(2000 + int(year)) if len(year) == 2 else year
    else:
        name = (match.group('n3') or match.group('n4')).casefold()
        if name not in MONTHS:
            return None
        year, month, day = match.group('y3') or match.group('y4'), MONTHS[name], match.group('d3') or match.group('d4')
        form = 'month_name' if match.group('month') else 'day_month'
    try:
        value = dt.date(int(year), int(month), int(day)).isoformat()
    except ValueError:
        value = 'invalid'  # a date's shape that is no date (13/45/2026): never read, and it holds the document
    return value, form, match.end()


def _dates_from(text: str, start: int) -> tuple:
    """([(YYYY-MM-DD or 'invalid', its form)], where the last ends): the date exactly at ``start`` and every date a
    range or a list joins to it (K-1-2: "09/12/2026 - 09/13/2026", "09/12/2026, 09/14/2026"); ([], start) when none."""
    out, end, got = [], start, _date_at(text, start)
    while got is not None:
        out.append((got[0], got[1]))
        end = got[2]
        joined = DATE_RANGE.match(text, got[2])
        got = _date_at(text, joined.end()) if joined and joined.end() > got[2] else None
    return out, end


def in_words(text: str, start: int) -> bool:
    """Whether the label at ``start`` stands in words: a letter or a comma, then one or two spaces, right before it."""
    return any(IN_WORDS.fullmatch(text, start - width, start) for width in (2, 3) if start >= width)


# The refutation's R1: a note that writes a numeric date only a day-first order reads (its first number 13 to 31, its
# second 1 to 12: 25/12/1960) writes its other numeric dates day first too, so one whose two numbers are both 12 or less
# and differ (03/04/2026) cannot be read in US order there: it holds the document ('day_first'), and the AI's reading
# of such a date is not believed (verify). A month's name, ISO, or a day equal to its month are read as before.
NUMERIC_DATE = re.compile(r'(?<![0-9])([0-9]{1,2})([/-])([0-9]{1,2})\2([0-9]{4}|[0-9]{2})(?![0-9])')


def day_first(text: str) -> bool:
    """Whether ``text`` holds a numeric date only a day-first order reads."""
    return any(13 <= int(found.group(1)) <= 31 and 1 <= int(found.group(3)) <= 12
               for found in NUMERIC_DATE.finditer(text))


def ambiguous(text: str) -> bool:
    """Whether ``text`` holds a numeric date whose two numbers are both 12 or less and differ (03/04/2026)."""
    return any(int(found.group(1)) <= 12 and int(found.group(3)) <= 12 and found.group(1).lstrip('0') !=
               found.group(3).lstrip('0') for found in NUMERIC_DATE.finditer(text))


def one_line(text: str, limit: int = QUOTE_CHARS) -> str:
    """``text`` on one line - every run of white space one space - and at most ``limit`` characters."""
    return re.sub(r'\s+', ' ', text).strip()[:limit]


def service_date(texts, *, today: Optional[dt.date] = None) -> dict:
    """The date of service of a document from its pages' text as laid out: {date, reason, label, form, labels,
    readings, candidates, doubted, quotes}. ``date``: YYYY-MM-DD when read, else None with ``reason`` (REASONS).
    ``candidates``: the distinct real dates its labels read, in order; ``doubted``: the dates after labels in words;
    ``quotes``: [{date, label, quote}] for each reading - the label through its dates, on one line."""
    text = '\n\n'.join(str(item) for item in texts or [])  # K-1-0: a page break is never "the next line"
    out = {'date': None, 'reason': None, 'label': None, 'form': None, 'labels': 0, 'readings': 0, 'candidates': [],
           'doubted': [], 'quotes': []}
    if not re.search(r'\S', text):
        out['reason'] = 'no_text'
        return out
    readings, doubted, unread, reach = [], [], 0, 0
    for match in DOS_LABEL.finditer(text):
        if match.start() < reach:  # inside the note after the label before it ("Date of service (DOS): ..."): its own
            continue
        start = reach = DOS_AFTER.match(text, match.end()).end()
        # a label one space behind a word or a comma is words, never read (K-1-3) - the dates after it (on its line or
        # the next) only doubt the document's own
        if in_words(text, match.start()):
            found, _end = _dates_from(text, start)
            doubted.extend(value for value, _ in found if value not in doubted)
            continue
        out['labels'] += 1
        kind = next(name for name in LABEL_KINDS if match.group(name))
        alone = not text[text.rfind('\n', 0, match.start()) + 1:match.start()].strip(' \t')
        # a date on the next line is the label's own only when the label stands alone on its line (K-1-0)
        if alone or '\n' not in text[match.end():start]:
            found, end = _dates_from(text, start)
        else:
            found, end = [], start
        if not found:
            unread += 1
            continue
        quote = one_line(text[match.start():end])
        for value, form in found:
            readings.append((kind, value, form))
            out['quotes'].append({'date': value, 'label': kind, 'quote': quote})
    out['readings'] = len(readings)
    distinct = []
    for _, value, _ in readings:
        if value not in distinct:
            distinct.append(value)
    out['candidates'] = [value for value in distinct if value != 'invalid']
    out['doubted'] = [value for value in doubted if value != 'invalid']
    if set(doubted) - set(distinct):  # K-1-3: a date after a label in words that the document's own labels do not read
        out['reason'] = 'label_in_words'
    elif not readings:
        out['reason'] = 'label_without_date' if out['labels'] else 'no_label'
    elif 'invalid' in distinct:
        out['reason'] = 'invalid_date'
    elif unread:  # K-1-4's two-label gap: a label whose date is not read is never passed over for another's
        out['reason'] = 'label_without_date'
    elif day_first(text) and any(ambiguous(item['quote']) for item in out['quotes']):  # the refutation's R1
        out['reason'] = 'day_first'
    elif len(distinct) > 1:
        out['reason'] = 'several_dates'
    elif not in_window(distinct[0], today):
        out['reason'] = 'outside_window'
    else:
        out.update(date=distinct[0], label=readings[0][0], form=readings[0][2])
    return out


def not_read(reason: str) -> dict:
    """service_date's answer for a document whose text could not be read (``reason``: 'unreadable', 'too_many_pages')."""
    return {'date': None, 'reason': reason, 'label': None, 'form': None, 'labels': 0, 'readings': 0, 'candidates': [],
            'doubted': [], 'quotes': []}


def dates_in(text: str) -> list:
    """Every distinct date token anywhere in ``text`` (the strict grammar's forms, never inside a longer number), in
    order: YYYY-MM-DD, or 'invalid' for a date's shape that is no date."""
    found = []
    position = 0
    while position < len(text):
        if position and (text[position - 1].isdigit() or text[position - 1].isalpha() and text[position].isdigit()):
            position += 1
            continue
        got = _date_at(text, position)
        if got is None:
            position += 1
            continue
        if got[0] not in found:
            found.append(got[0])
        position = got[2]
    return found


# --- the text, read by pypdf in a bounded child ---------------------------------------------------------------------

PDF_PAGES = 200  # a PDF of more pages is never read here (the read holds 'too_many_pages'; the AI read or a person)
PDF_TEXT_SECONDS = 45
PDF_TEXT_MEMORY_BYTES = 768 * 1024 ** 2  # address-space growth allowed to the child, behind its container's own cap
# one read at a time in a worker process: a second thread waits its turn, so the worker's memory holds one child's
_TEXT_TURN = threading.BoundedSemaphore(1)


def _read_pdf(data: bytes) -> dict:
    """In the bounded child: each page's text as laid out (None for a page pypdf cannot lay out) and as plain text. A
    file pypdf cannot read answers {'ok': False, 'error': 'unreadable'} and its error's class alone: never a traceback,
    whose message can quote the file's own bytes into the worker's log (studio.bounded logs a child's traceback), and
    pypdf's own log and warnings are silenced in the child for the same reason. Memory is left to studio.bounded."""
    import warnings

    warnings.simplefilter('ignore')
    logging.getLogger('pypdf').disabled = True
    try:
        return _read_pdf_pages(data)
    except MemoryError:
        raise
    except Exception as exc:  # noqa: BLE001 - its class only: the file is not read here, never guessed
        return {'ok': False, 'error': 'unreadable', 'kind': type(exc).__name__}


def _read_pdf_pages(data: bytes) -> dict:
    from pypdf import PdfReader  # here: the web never imports it, and the worker only for this child

    reader = PdfReader(io.BytesIO(data), strict=False)
    if reader.is_encrypted:
        try:
            opened = reader.decrypt('')
        except Exception:  # noqa: BLE001 - an encrypted file that does not open with no password is not read
            opened = 0
        if not opened:
            return {'ok': False, 'error': 'encrypted'}
    pages = len(reader.pages)
    if pages > PDF_PAGES:
        return {'ok': False, 'error': 'too_many_pages', 'pages': pages}
    layout, plain = [], []
    for page in reader.pages:
        try:
            layout.append(page.extract_text(extraction_mode='layout', layout_mode_space_vertically=False) or '')
        except Exception:  # noqa: BLE001 - one page not laid out holds the reading (fail closed: K-1-0)
            layout.append(None)
        try:
            plain.append(page.extract_text() or '')
        except Exception:  # noqa: BLE001 - a quote is then sought in the other pages and in the API's citations
            plain.append('')
    return {'ok': True, 'pages': pages, 'layout': layout, 'plain': plain}


def pdf_texts(data: bytes, *, seconds: int = PDF_TEXT_SECONDS, memory_bytes: int = PDF_TEXT_MEMORY_BYTES) -> dict:
    """{'ok': True, 'pages', 'layout', 'plain'} of a PDF's bytes, or {'ok': False, 'error': why} - not a PDF, encrypted,
    too many pages, past its time or memory, or failed. Never raises."""
    from . import bounded
    import pypdf  # noqa: F401 - loaded here, in the worker, so each bounded child inherits it (never in the web)

    if not isinstance(data, bytes) or not data.lstrip()[:5] == b'%PDF-':
        return {'ok': False, 'error': 'not_a_pdf'}
    with _TEXT_TURN:
        try:
            read = bounded.run_bounded(_read_pdf, data, seconds=seconds, memory_bytes=memory_bytes)
        except bounded.Overrun as exc:
            return {'ok': False, 'error': exc.reason}
        except Exception as exc:  # noqa: BLE001 - logged by run_bounded; the document is held, never guessed
            log.warning('a PDF could not be read for its date of service (%s)', type(exc).__name__)
            return {'ok': False, 'error': 'failed'}
    return read if isinstance(read, dict) else {'ok': False, 'error': 'failed'}


def strict_read(texts: dict, *, today: Optional[dt.date] = None) -> dict:
    """service_date over pdf_texts' answer: not_read('too_many_pages' / 'unreadable') when the text was not read, or
    a page was not laid out (K-1-0: fail closed)."""
    if not texts.get('ok'):
        return not_read('too_many_pages' if texts.get('error') == 'too_many_pages' else 'unreadable')
    layout = texts.get('layout')
    if not isinstance(layout, list) or not all(isinstance(page, str) for page in layout):
        return not_read('unreadable')
    return service_date(layout, today=today)


# --- step 2: the AI read ----------------------------------------------------------------------------------------------

DATE_READER = 'date_reader'  # ProviderRun.purpose of the read (11 of the column's 16 characters)
ADAPTER_VERSION = 'cptstudio-date-reader@1'  # a label on its run, never part of its request
READ_MAX_TOKENS = 4096
READ_EFFORT = 'low'
SYSTEM = ('You read one clinical note and report its date of service: the date on which the encounter, visit or '
          'procedure the note documents took place. You report only what the note itself says, in its own words, and '
          'you never guess.')
INSTRUCTION = (
    'What is the date of service of this note? It is the date the documented encounter, visit or procedure took '
    'place. A date of birth, a date the note was dictated, signed, transcribed or printed, a date of admission or '
    'discharge, and the date of any earlier or later event are not the date of service.\n\n'
    'First write one sentence that quotes, word for word, the passage of the note that states the date of service, '
    'citing it. Then end your reply with the answer as one JSON block and nothing after it:\n'
    '```json\n{"date": "YYYY-MM-DD", "quote": "the exact words of the note that state that date", "page": 1}\n```\n'
    'The quote is copied exactly as the note writes it. It holds the date as the note writes it and the words that say '
    'what took place on that date - a label such as "Date of service", or the words saying the visit, examination or '
    'procedure took place - never the date alone. If the note does '
    'not state its date of service, or states more than one date that could be it and does not make clear which, '
    'answer {"date": null, "quote": null, "page": null}.')
QUOTE_MIN_CHARS = 6  # a quote shorter than this proves nothing about where its date stands
BIRTH = re.compile(r'(?i)(?<![a-z])(?:birth|born|d\.?o\.?b\.?)(?![a-z])')
# The refutation's R4: words that name another event than the service - the date a note was printed, signed, dictated,
# sent or received, an admission or discharge, an injury or onset, another visit - in the AI's quote: not believed. A
# word list cannot be whole (a recorded limit): it refuses, never admits, and the prompt asks the same of the model.
OTHER_EVENT = re.compile(
    r'(?i)(?<![a-z])(?:print(?:ed)?|signed|signature|dictated|transcribed|typed|faxed|sent|received|reviewed|'
    r'admit(?:ted)?|admission|discharged?|injury|injured|onset|accident|next|prior|previous|last|scheduled|'
    r'follow[- ]?up|due|expir\w*|effective|reported|report\s+date|date\s+of\s+report|'
    # the refutation's R8: a word of intent beside an event word names the order, request or plan, not the service
    r'ordered|requested|planned|recommended|referred|referral|booked|cancell?ed|rescheduled|pending|proposed)(?![a-z])')
# The refutation's R3: the label families - two dates under labels of one family (two 'date of service', or a date of
# surgery beside a procedure date) are two services, or one PDF holding two notes: the AI's choice of one is never enough
FAMILIES = {'service': 'service', 'dos': 'service', 'procedure': 'procedure', 'surgery': 'procedure',
            'encounter': 'encounter'}
# The refutation's R8: an AI read is believed only when its quote itself says what took place on its date - a service
# label, or the words of a visit, an examination or a procedure taking place - or when its date is one the strict
# reader read under a service label (a candidate). A bare date, or one beside words that say nothing of the encounter
# (a weekday, a page number, a time zone), proves nothing about which event it is: the words that would say so may
# stand on the line above it or in a table's header, where R7's lines do not reach. An inclusion list, so it fails
# closed: a quote in words it lacks waits for a person, who is not offered its date (what it is was never shown).
EVIDENCE = re.compile(
    r'(?i)(?<![a-z])(?:service|d\.?o\.?s\.?|visit(?:ed|s)?|seen|encounter|procedures?|performed|surger(?:y|ies)|'
    r'surgical|operations?|operative|operated|operating|underwent|exam(?:ination|ined)?|evaluat(?:ed|ion))(?![a-z])')
# why an AI read is not believed (verify's 'reason'), each a fixed word
VERIFY_REASONS = ('no_answer', 'no_date', 'not_a_date', 'outside_window', 'no_quote', 'quote_not_found',
                  'quote_without_the_date', 'quote_with_other_dates', 'birth_date', 'other_event', 'day_first',
                  'disagrees', 'doubted', 'several_services', 'no_evidence')


def build_read_request(document):
    """The request of one AI read of ``document`` (studio.fable.document.Document): the coder's request body
    (studio.fable.client.build_request's) with the read's own system, instruction, output limit and effort. Imports
    the sender's module: a worker's call only."""
    from .fable import client as fable_client  # here: the web never loads the SDK (R2-4)

    def body(block):
        return {'model': fable_client.MODEL, 'max_tokens': READ_MAX_TOKENS, 'system': SYSTEM,
                'messages': [{'role': 'user', 'content': [block, {'type': 'text', 'text': INSTRUCTION}]}],
                'output_config': {'effort': READ_EFFORT}, 'betas': list(fable_client.BETAS),
                'fallbacks': fable_client.FALLBACKS}
    stored = body(document.stored_block)
    return fable_client.Request(params=body(document.block), stored=stored,
                                sha256=hashlib.sha256(fable_client.canonical(stored)).hexdigest(),
                                attempts=1 + fable_client.fallback_attempts(fable_client.FALLBACKS))


def cited_passages(message) -> list:
    """[(the passage the API cited from the document, its first page or None)] of an answer's text blocks - the
    API's own reading of the document, never the model's words."""
    found = []
    content = message.get('content') if isinstance(message, dict) else None
    for block in content if isinstance(content, list) else []:
        if not isinstance(block, dict) or block.get('type') != 'text' or not isinstance(block.get('citations'), list):
            continue
        for cited in block['citations']:
            if isinstance(cited, dict) and isinstance(cited.get('cited_text'), str):
                page = cited.get('start_page_number') if cited.get('type') == 'page_location' else None
                found.append((cited['cited_text'], page if type(page) is int else None))
    return found


def read_answer(message) -> dict:
    """{date, quote, page} as the answer's final JSON gives them (strings or None; page an int or None), or {} when it
    holds no readable final JSON (studio.fable.result's reading of a final answer: its last fenced block, strict)."""
    from .fable import result as fable_result  # read-only use of the coder's final-answer reader

    value = fable_result.last_json(fable_result.message_text(message))
    if not isinstance(value, dict):
        return {}
    date, quote, page = value.get('date'), value.get('quote'), value.get('page')
    return {'date': date if isinstance(date, str) else None, 'quote': quote if isinstance(quote, str) else None,
            'page': page if type(page) is int and page > 0 else None}


def norm(text: str) -> str:
    """``text`` as a quote is matched: compatibility forms folded (NFKC), format characters (soft hyphens, zero-width
    marks) removed, case folded, every run of white space one space."""
    folded = unicodedata.normalize('NFKC', text)
    folded = ''.join(char for char in folded if unicodedata.category(char) != 'Cf')
    return re.sub(r'\s+', ' ', folded.casefold()).strip()


def quote_found(quote: str, message, texts: dict) -> Optional[dict]:
    """Where the note holds ``quote`` word for word (norm on both sides): {'where': 'citation' and its page, or
    'text' and its page, 'context'} - a passage the API cited in this answer first, then the PDF's own text (plain,
    then as laid out) - or None. ``context`` is what the quote stands in, folded as norm folds it: the whole passage
    the API cited, or every line of the page the quote touches (the refutation's R7: a bare date quoted alone, as
    "09/20/2026" from "Printed 09/20/2026", must not escape the words around it)."""
    wanted = norm(quote)
    if len(wanted) < QUOTE_MIN_CHARS:
        return None
    for cited, page in cited_passages(message):
        folded = norm(cited)
        if wanted in folded:
            return {'where': 'citation', 'page': page, 'context': folded}
    if texts.get('ok'):
        for kind in ('plain', 'layout'):
            for index, page_text in enumerate(texts.get(kind) or []):
                context = _lines_around(page_text, wanted) if isinstance(page_text, str) else None
                if context is not None:
                    return {'where': 'text', 'page': index + 1, 'context': context}
    return None


def _lines_around(page_text: str, wanted: str) -> Optional[str]:
    """Every line of ``page_text`` that the folded quote ``wanted`` touches, folded and joined, or None when the page
    does not hold it. The page's lines, each folded, joined by one space, are exactly norm of the page."""
    spans, parts, offset = [], [], 0
    for line in page_text.split('\n'):
        folded = norm(line)
        if not folded:
            continue
        if parts:
            offset += 1
        spans.append((offset, offset + len(folded)))
        parts.append(folded)
        offset += len(folded)
    joined = ' '.join(parts)
    at = joined.find(wanted)
    if at < 0:
        return None
    end = at + len(wanted)
    touched = [index for index, (first, last) in enumerate(spans) if first < end and last > at]
    return ' '.join(parts[index] for index in touched) if touched else wanted


def verify(answer: dict, message, texts: dict, strict: dict, *, today: Optional[dt.date] = None) -> dict:
    """Whether an AI read is believed (module docstring, step 2): {'accepted': bool, 'reason': None or one of
    VERIFY_REASONS, 'date', 'quote', 'page', 'where'} - the date, quote and page only when its quote was found."""
    out = {'accepted': False, 'reason': None, 'date': None, 'quote': None, 'page': None, 'where': None}
    if not answer:
        out['reason'] = 'no_answer'
        return out
    date = answer.get('date')
    if date is None:
        out['reason'] = 'no_date'
        return out
    try:
        real = date if len(date) == 10 and dt.date.fromisoformat(date).isoformat() == date else None
    except ValueError:
        real = None
    if real is None:
        out['reason'] = 'not_a_date'
        return out
    if not in_window(real, today):
        out['reason'] = 'outside_window'
        return out
    quote = answer.get('quote')
    if not quote or not quote.strip():
        out['reason'] = 'no_quote'
        return out
    found = quote_found(quote, message, texts)
    if found is None:
        out['reason'] = 'quote_not_found'
        return out
    out.update(quote=one_line(quote), page=found['page'] or answer.get('page'), where=found['where'])
    around = f"{quote} {found.get('context') or ''}"  # the quote and what it stands in (R7)
    written = dates_in(quote)
    if real not in written:
        out['reason'] = 'quote_without_the_date'
        return out
    if len(written) > 1:
        out['reason'] = 'quote_with_other_dates'
        return out
    if BIRTH.search(around):
        out['reason'] = 'birth_date'
        return out
    if OTHER_EVENT.search(around):
        out['reason'] = 'other_event'
        return out
    if ambiguous(quote) and day_first(evidence_text(message, texts)):
        out['reason'] = 'day_first'
        return out
    candidates, doubted = strict.get('candidates') or [], strict.get('doubted') or []
    if real not in candidates and not EVIDENCE.search(norm(quote)):  # the refutation's R8
        out['reason'] = 'no_evidence'  # what the date is was never shown: not offered to the person either
        return out
    out['date'] = real
    if candidates and real not in candidates:
        out['reason'] = 'disagrees'
        return out
    if not candidates and real in doubted:
        out['reason'] = 'doubted'
        return out
    if several_services(strict):
        out['reason'] = 'several_services'
        return out
    out['accepted'] = True
    return out


def evidence_text(message, texts: dict) -> str:
    """All the note's text this read can see - the PDF's own pages and the passages the API cited - for day_first."""
    pages = [page for kind in ('plain', 'layout') for page in (texts.get(kind) or []) if isinstance(page, str)]
    return '\n'.join(pages + [cited for cited, _ in cited_passages(message)])


def several_services(strict: dict) -> bool:
    """Whether the strict reader read two distinct dates under labels of one family (FAMILIES)."""
    seen = {}
    for item in strict.get('quotes') or []:
        family = FAMILIES.get(item.get('label'))
        if family and item.get('date') not in (None, 'invalid'):
            seen.setdefault(family, set()).add(item['date'])
    return any(len(found) > 1 for found in seen.values())


def stored_texts_digest(texts: dict) -> str:
    """A short digest of what the text read gave (pages and their lengths), for the operator - never a word of it."""
    shape = {'ok': bool(texts.get('ok')), 'error': texts.get('error'), 'pages': texts.get('pages'),
             'layout': [len(page) if isinstance(page, str) else None for page in texts.get('layout') or []]}
    return hashlib.sha256(json.dumps(shape, sort_keys=True).encode('utf-8')).hexdigest()[:16]
