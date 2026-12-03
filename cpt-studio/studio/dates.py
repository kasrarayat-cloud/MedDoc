"""The date of service of an uploaded PDF, read before it is coded (the bulk upload, studio.bulk; the owner's direction
of 2026-12-02: "date of service i want to make ppl check in minimum way so put a agent or anything ... because this 100
fiels could be a happend in diffrent time date"; the lead's design, STATE.md 2026-12-02T06:55Z). The date picks the
code-set release a document is coded with, so it is known before round 1 is made.

The rule is structural (the lead's ruling D555, after the independent refutation REFUTE-1): no list of evidence words
settles anything. Two independent reads of every file, and a person for whatever they do not agree on:

1. **The strict labelled reader** (service_date): the acc2 runner's reader, reused (/home/claude/cpt-acc2-20261201/
   tools/screen_pdfs.py sha256 3d3e211e..., DECISIONS D516, refuted K-1-0 to K-1-4 and proven on the owner's 120
   PDFs) with its strictness kept, over the PDF's own text AS LAID OUT (pypdf's layout mode, so a table's header row is
   one line: K-1-0): a service label - date of service, service date, DOS, date of (the) procedure, procedure date,
   date of (the) surgery or operation, surgery or operation date, date of (the) encounter or visit, encounter or visit
   date - at the start of its field, then on its line, or on the next when the label stands alone on its line, a date
   (ISO; M/D/YYYY, M-D-YYYY or M/D/YY in US order; "Month D, YYYY"; "D Month YYYY") and every date a range, a list or a
   column under the label joins to it (K-1-2). A label one or two spaces behind a word or a comma is prose or another
   event's name ("after the date of surgery", "next visit date"): never read, and a date after it that the document's
   own labels do not read holds the document (K-1-3). Every label must read its date (K-1-4). It names a date only when
   the WHOLE document gives exactly ONE distinct date under its service labels, and that date is inside the plausible
   window (PLAUSIBLE_YEARS before the upload to tomorrow, UTC: plausible_window says why); never when a note written
   day first holds an ambiguous numeric date (R1, the day-first/month-first refusal); never when a date inside that
   window sits under another event's label anywhere (OTHER_LABEL: a birth, an injury, an onset, a print, a signature,
   a dictation, a report, an order, another visit...); never when any other date inside that window stands anywhere in
   the document, labelled or not ("Date: 10/14/2026" or "Seen on 10/14/2026" beside "Date of surgery: 09/16/2026":
   the note names two recent dates, and which one is this encounter's is a person's to say). Otherwise a reason, and
   never a guess. The words of another event's label only ever hold the document: no word here makes a date read.
2. **The AI read of every file** (studio.bulk sends it: claude-fable-5-2 through the platform's own provider path, a
   ProviderRun of purpose DATE_READER, spend-checked, audited, never sent twice), asked for the date of service of
   THIS encounter and the words of the note that state it. Its answer is checked, never believed alone (verify): its
   JSON is strict and names a real date a person could confirm (2000 to tomorrow); its quote is the note's own words -
   found in a passage the API itself cited from the document in that answer, or in the PDF's own text - and holds
   exactly that one date as a WHOLE date token of the note there (no date cut out of a longer one: "09/14/20" out of
   "09/14/2026" is no date of the note), every numeric date read in the note's own order (note_order: day first in a
   note that writes a date only day first reads), with words of the note beside it (a bare date shows a person
   nothing of what it is: R7 and R8's lesson, read here by shape, never by which words).
3. **decide**: the date settles with no person only when the two reads agree - the strict reader's one date and the
   AI's checked date are the same date. Everything else goes to a person as a one-click confirm (studio.bulk.confirm):
   the AI's checked pick prefilled with its quote (unless the strict reader read that very date as another event's -
   after a label in words, or under another event's label - when it is not offered at all), the strict reader's
   labelled dates beside it with their words (read in the note's order: never the reading R1 refuses), a typed date
   always, and leaving the file out; with a sentence that never contradicts what it offers.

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
# A date token. The refutation's F2: a two-digit year followed by white space and two more digits is a year split after
# its century (an OCR layer's word boxes, a form's year box after a printed "20": "09/14/20   26"), never a two-digit
# year - no date there (a time after it, "9/14/26 10:30", keeps its colon and reads)
DATE_AT = re.compile(
    r'(?P<iso>(?P<y1>\d{4})-(?P<m1>\d{2})-(?P<d1>\d{2}))(?![0-9/])'
    r'|(?P<us>(?P<m2>\d{1,2})(?P<s2>[/-])(?P<d2>\d{1,2})(?P=s2)'
    r'(?P<y2>\d{4}|\d{2}(?![ \t]+\d{2}(?![0-9:.]))))(?![0-9/-])'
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
EARLIEST = dt.date(2000, 1, 1)  # no date before it is one a person may give, or the AI's read offer
# The plausible window of the strict reader (the refutation's F1: acc2's window, the installed releases, was widened to
# 2000..tomorrow, and a history line's labelled 2019 surgery date then read as the visit's date): a date the reader may
# settle is at most PLAUSIBLE_YEARS before the document's upload. Why two years: a date of service is billed within a
# payer's timely-filing limit - Medicare's is one year after the date of service, most commercial payers' 90 days to
# a year - so a note coded now is a recent one, and two years leaves room for a late or corrected claim; a labelled
# date older than that is far likelier another event's (a past surgery, an earlier visit) than this encounter's. A
# person may still give an older date (EARLIEST): the window bounds only what is read without one.
PLAUSIBLE_YEARS = 2
QUOTE_CHARS = 200  # a reading's quote: the label through its dates, on one line, at most this long
# the reasons a document is not read here (service_date's 'reason'); 'unreadable' and 'too_many_pages' are the text's
REASONS = ('no_text', 'no_label', 'label_without_date', 'label_in_words', 'invalid_date', 'day_first', 'several_dates',
           'outside_window', 'other_event', 'other_dates', 'unreadable', 'too_many_pages')
# 'other_dates' (repair 1's own attack, A1: a lone service label naming another event's date - a post-op visit's
# surgery, a referral's earlier visit, a history line inside the window, a second note in the PDF - settled with the
# AI erring the same way, while the note's own date stood in prose beside it): every date token of the whole document
# inside the plausible window must be the service date; any other there, labelled or not, holds the document - and so
# does a date written in a form the reader never reads (LOOSE_NUMERIC, YEARLESS: A2, the note's own date dotted, year
# first or with no year beside a labelled surgery), when no way of reading it gives the service date
# Date-like mentions outside the strict grammar, never read as a date - only held on (A2): dotted (14.10.2026), year
# first with slashes or dots (2026/10/14), and a month's name with a day but no year (Oct 14, 14 October). A numeric one
# that some reading puts inside the plausible window, and none puts on the service date, holds; a yearless one holds
# unless its month and day are the service date's. A bare number pair (7/10, a pain score) is never one.
LOOSE_NUMERIC = re.compile(r'(?<![0-9.])(\d{1,2})\.(\d{1,2})\.(\d{4}|\d{2})(?![0-9]|\.[0-9])'
                           r'|(?<![0-9])(\d{4})([./])(\d{1,2})\5(\d{1,2})(?![0-9]|\.[0-9])')
YEARLESS = re.compile(r'(?i)(?<![a-z0-9])(?:([a-z]{3,9})\.?[ \t]+(\d{1,2})(?:st|nd|rd|th)?(?![0-9])(?![ \t]*,?[ \t]*\d{4})'
                      r'|(\d{1,2})(?:st|nd|rd|th)?[ \t]+(?:of[ \t]+)?([a-z]{3,9})(?![a-z])(?![ \t]*\.?,?[ \t]*\d{4}))')
# Another event's label (D555: no date settles when a date sits under another event's label anywhere in the document):
# a birth or a death, an injury or an onset, the note's own print, signature, dictation, transcription, sending or
# receipt, a report's date, another visit or appointment, an order, a referral, something due or scheduled. Read
# wherever it stands - in words too - with its date on its line, or on the next when it stands alone there. It only
# ever HOLDS a document (a word it lacks lets nothing through: the AI's read must still agree) and keeps its date from
# being offered as the AI's pick; it never makes a date read. An admission or a discharge is not here: either may be
# the encounter's own date of service (an admission's history and physical, a discharge's summary).
OTHER_LABEL = re.compile(
    r'(?i)(?<![a-z])(?:date[ \t]+of[ \t]+birth|birth[ \t]*date|birthday|d\.?o\.?b\.?|born'
    r'|date[ \t]+of[ \t]+death|death[ \t]+date|deceased|expired'
    r'|date[ \t]+of[ \t]+(?:injury|accident)|(?:injury|accident)[ \t]+date|d\.?o\.?i\.?'
    r'|date[ \t]+of[ \t]+onset|onset(?:[ \t]+date)?'
    r'|(?:date[ \t]+)?printed(?:[ \t]+on)?|print[ \t]+date'
    r'|(?:date[ \t]+)?(?:electronically[ \t]+|e-)?signed(?:[ \t]+on)?|signature(?:[ \t]+date)?'
    r'|(?:date[ \t]+)?dictated(?:[ \t]+on)?|dictation(?:[ \t]+date)?'
    r'|(?:date[ \t]+)?transcribed(?:[ \t]+on)?|transcription(?:[ \t]+date)?'
    r'|(?:date[ \t]+)?(?:faxed|received|sent)(?:[ \t]+on)?|fax[ \t]+date'
    r'|report(?:ed)?[ \t]+(?:date|on)|date[ \t]+of[ \t]+(?:the[ \t]+)?report'
    r'|(?:date[ \t]+)?(?:finali[sz]ed|verified)(?:[ \t]+on)?'
    r'|(?:next|last|prior|previous|return|follow[- ]?up)[ \t]+(?:office[ \t]+|clinic[ \t]+)?'
    r'(?:visit|appointment|appt\.?|exam)(?:[ \t]+date)?|last[ \t]+seen|follow[- ]?up(?:[ \t]+date)?|f/u'
    r'|recall(?:[ \t]+date)?|order(?:ed)?(?:[ \t]+date)?|date[ \t]+(?:of[ \t]+)?order(?:ed)?'
    r'|referral(?:[ \t]+date)?|referred(?:[ \t]+on)?|due(?:[ \t]+date)?|expir(?:es|ation)(?:[ \t]+date)?'
    r'|effective(?:[ \t]+date)?|scheduled(?:[ \t]+(?:for|on))?)(?![a-z])')
def today_utc(now=None) -> dt.date:
    """Today's date in UTC (``now``: an aware datetime, timezone.now() by default)."""
    from django.utils import timezone

    return (now or timezone.now()).astimezone(dt.timezone.utc).date()


def window(today: Optional[dt.date] = None) -> tuple:
    """(the earliest, the latest) date of service a person may give, or the AI's read may offer: EARLIEST, and tomorrow
    (UTC) - a practice a day ahead of UTC writes tomorrow's UTC date for today's visit."""
    today = today or today_utc()
    return EARLIEST, today + dt.timedelta(days=1)


def years_before(day: dt.date, years: int) -> dt.date:
    """``day`` ``years`` years earlier (29 February to 28 February)."""
    try:
        return day.replace(year=day.year - years)
    except ValueError:
        return day.replace(year=day.year - years, day=28)


def plausible_window(today: Optional[dt.date] = None, uploaded: Optional[dt.date] = None) -> tuple:
    """(the earliest, the latest) date the strict reader may settle: PLAUSIBLE_YEARS before the upload (``uploaded``,
    today when not given; why: the constant's note), and tomorrow (UTC)."""
    today = today or today_utc()
    return years_before(uploaded or today, PLAUSIBLE_YEARS), today + dt.timedelta(days=1)


def _day(value) -> Optional[dt.date]:
    try:
        return dt.date.fromisoformat(value) if isinstance(value, str) and len(value) == 10 else None
    except ValueError:
        return None


def in_window(value: str, today: Optional[dt.date] = None) -> bool:
    """Whether ``value`` (YYYY-MM-DD) is a real date inside window(today)."""
    day = _day(value)
    if day is None:
        return False
    first, last = window(today)
    return first <= day <= last


def _date_at(text: str, start: int, order: str = 'mdy'):
    """(YYYY-MM-DD, 'invalid' or 'ambiguous', its form, where it ends) for a date token exactly at ``start``, else None.
    ``order`` reads a numeric M/D/Y-shaped token: 'mdy' (US order, the strict reader's), 'dmy' (day first), or 'mixed'
    (a note that writes dates in both orders: a token both orders read differently is 'ambiguous', never a date)."""
    match = DATE_AT.match(text, start)
    if not match:
        return None
    if match.group('iso'):
        year, month, day, form = match.group('y1'), match.group('m1'), match.group('d1'), 'iso'
    elif match.group('us'):
        first, second, year = int(match.group('m2')), int(match.group('d2')), match.group('y2')
        form = 'us_2' if len(year) == 2 else 'us_4'
        year = str(2000 + int(year)) if len(year) == 2 else year
        if order == 'mixed' and first <= 12 and second <= 12 and first != second:
            return 'ambiguous', form, match.end()
        month, day = (second, first) if order == 'dmy' else (first, second)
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


def _dates_from(text: str, start: int, order: str = 'mdy') -> tuple:
    """([(YYYY-MM-DD, 'invalid' or 'ambiguous', its form)], where the last ends): the date exactly at ``start`` and
    every date a range or a list joins to it (K-1-2: "09/12/2026 - 09/13/2026", "09/12/2026, 09/14/2026"); ([], start)
    when none."""
    out, end, got = [], start, _date_at(text, start, order)
    while got is not None:
        out.append((got[0], got[1]))
        end = got[2]
        joined = DATE_RANGE.match(text, got[2])
        got = _date_at(text, joined.end(), order) if joined and joined.end() > got[2] else None
    return out, end


def _column(text: str, end: int, found: list, order: str = 'mdy') -> tuple:
    """A label over a column of dates (a superbill's "Date of Service:" over one row per service, the refutation's F1):
    every following line of the same block that starts with a date adds its dates (a line that starts with a date for
    another reason - a signature's time stamp - holds the document too: toward a person, never a guess)."""
    while True:
        line_end = text.find('\n', end)
        if line_end < 0 or text.startswith('\n', line_end + 1):  # the text's end, or a blank line or a page's break
            return found, end
        start = line_end + 1
        while start < len(text) and text[start] in ' \t':
            start += 1
        more, more_end = _dates_from(text, start, order)
        if not more:
            return found, end
        found, end = found + more, more_end


def in_words(text: str, start: int) -> bool:
    """Whether the label at ``start`` stands in words: a letter or a comma, then one or two spaces, right before it."""
    return any(IN_WORDS.fullmatch(text, start - width, start) for width in (2, 3) if start >= width)


def _alone(text: str, start: int) -> bool:
    """Whether nothing but white space stands before ``start`` on its line."""
    return not text[text.rfind('\n', 0, start) + 1:start].strip(' \t')


# The refutation's R1: a note that writes a numeric date only a day-first order reads (its first number 13 to 31, its
# second 1 to 12: 25/12/1960) writes its other numeric dates day first too, so one whose two numbers are both 12 or less
# and differ (03/04/2026) cannot be read in US order there: it holds the document ('day_first'), and the AI's reading
# of such a date is checked in the note's own order (note_order). A month's name, ISO, or a day equal to its month are
# read as before.
NUMERIC_DATE = re.compile(r'(?<![0-9])([0-9]{1,2})([/-])([0-9]{1,2})\2([0-9]{4}|[0-9]{2})(?![0-9])')


def day_first(text: str) -> bool:
    """Whether ``text`` holds a numeric date only a day-first order reads."""
    return any(13 <= int(found.group(1)) <= 31 and 1 <= int(found.group(3)) <= 12
               for found in NUMERIC_DATE.finditer(text))


def month_first(text: str) -> bool:
    """Whether ``text`` holds a numeric date only a month-first (US) order reads (12/25/1960)."""
    return any(1 <= int(found.group(1)) <= 12 and 13 <= int(found.group(3)) <= 31
               for found in NUMERIC_DATE.finditer(text))


def note_order(text: str) -> str:
    """The order the note writes its numeric dates in: 'dmy' when it holds a date only day first reads and none only US
    order reads; 'mixed' when it holds both (an ambiguous one is then no date at all); 'mdy' otherwise (US order: with
    no date only one order reads, a note of ambiguous dates alone is read US order - a recorded limit)."""
    first, second = day_first(text), month_first(text)
    return 'mixed' if first and second else 'dmy' if first else 'mdy'


def ambiguous(text: str) -> bool:
    """Whether ``text`` holds a numeric date whose two numbers are both 12 or less and differ (03/04/2026)."""
    return any(int(found.group(1)) <= 12 and int(found.group(3)) <= 12 and found.group(1).lstrip('0') !=
               found.group(3).lstrip('0') for found in NUMERIC_DATE.finditer(text))


def one_line(text: str, limit: int = QUOTE_CHARS) -> str:
    """``text`` on one line - every run of white space one space - and at most ``limit`` characters."""
    return re.sub(r'\s+', ' ', text).strip()[:limit]


def _labelled_at(text: str, match, order: str):
    """(the dates, where they end) after the label ``match`` - on its line, or on the next when the label stands alone
    on its line (K-1-0) - ([], its end) when none."""
    start = DOS_AFTER.match(text, match.end()).end()
    if _alone(text, match.start()) or '\n' not in text[match.end():start]:
        return _dates_from(text, start, order)
    return [], start


def _other_events(text: str, order: str) -> list:
    """Every date under another event's label (OTHER_LABEL), anywhere: [{'words', 'quote', 'dates'}]."""
    out = []
    for match in OTHER_LABEL.finditer(text):
        found, end = _labelled_at(text, match, order)
        if found:
            out.append({'words': one_line(match.group(0)), 'quote': one_line(text[match.start():end]),
                        'dates': [value for value, _ in found]})
    return out


def _real(year, month, day) -> Optional[str]:
    try:
        return dt.date(int(year), int(month), int(day)).isoformat()
    except ValueError:
        return None


def loose_mentions(text: str) -> list:
    """Every date-like mention outside the strict grammar (LOOSE_NUMERIC, YEARLESS): [(its words, the dates it could be -
    YYYY-MM-DD, or '--MM-DD' for a yearless one)], each reading real."""
    out = []
    for match in LOOSE_NUMERIC.finditer(text):
        if match.group(1):
            year = match.group(3) if len(match.group(3)) == 4 else str(2000 + int(match.group(3)))
            first, second = match.group(1), match.group(2)
            readings = {_real(year, first, second), _real(year, second, first)}
        else:
            readings = {_real(match.group(4), match.group(6), match.group(7))}
        readings.discard(None)
        if readings:
            out.append((match.group(0), sorted(readings)))
    for match in YEARLESS.finditer(text):
        name, day = (match.group(1), match.group(2)) if match.group(1) else (match.group(4), match.group(3))
        month = MONTHS.get(name.casefold())
        if month and _real(2000, month, day):  # 2000: a leap year, so 29 February is a day
            out.append((match.group(0), [f'--{month:02d}-{int(day):02d}']))
    return out


def service_date(texts, *, today: Optional[dt.date] = None, uploaded: Optional[dt.date] = None) -> dict:
    """The date of service of a document from its pages' text as laid out: {date, reason, label, form, labels,
    readings, candidates, doubted, quotes, doubts, others, elsewhere}. ``date``: YYYY-MM-DD when read, else None with
    ``reason`` (REASONS). ``candidates``: the distinct real dates its service labels read, in order; ``doubted``: the
    dates after labels in words; ``quotes``: [{date, label, quote}] for each reading - the label through its dates, on
    one line; ``doubts``: the labels in words with their dates [{words, quote, dates}]; ``others``: every date under
    another event's label (OTHER_LABEL); ``elsewhere``: the other distinct dates of the document inside the plausible
    window (beside the one service date; 'ambiguous' for a mixed note's). ``uploaded``: the document's upload day,
    which the plausible window counts back from (today when not given)."""
    text = '\n\n'.join(str(item) for item in texts or [])  # K-1-0: a page break is never "the next line"
    out = {'date': None, 'reason': None, 'label': None, 'form': None, 'labels': 0, 'readings': 0, 'candidates': [],
           'doubted': [], 'quotes': [], 'doubts': [], 'others': [], 'elsewhere': []}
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
            found, end = _dates_from(text, start)
            doubted.extend(value for value, _ in found if value not in doubted)
            if found:
                out['doubts'].append({'words': one_line(match.group(0)), 'quote': one_line(text[match.start():end]),
                                      'dates': [value for value, _ in found]})
            continue
        out['labels'] += 1
        kind = next(name for name in LABEL_KINDS if match.group(name))
        alone = _alone(text, match.start())
        # a date on the next line is the label's own only when the label stands alone on its line (K-1-0) - and when
        # the lines below its date start with dates too, the label heads a column of them, each one counted
        if alone or '\n' not in text[match.end():start]:
            found, end = _dates_from(text, start)
            if found:
                found, end = _column(text, end, found)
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
    order = note_order(text)
    out['others'] = _other_events(text, order)
    first, last = plausible_window(today, uploaded)

    def plausible(value) -> bool:
        day = _day(value)
        return day is not None and first <= day <= last

    out['elsewhere'] = [value for value in dates_in(text, order) if value not in distinct
                        and (value == 'ambiguous' or plausible(value))]
    single = distinct[0] if len(distinct) == 1 else None
    for words, could_be in loose_mentions(text):  # A2: a date in a form the reader never reads
        yearless = could_be[0].startswith('--')
        if (single and (could_be[0] != f'--{single[5:]}' if yearless
                        else single not in could_be and any(plausible(value) for value in could_be))):
            out['elsewhere'].append(one_line(words))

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
    elif not plausible(distinct[0]):
        out['reason'] = 'outside_window'
    elif any(value == 'ambiguous' or plausible(value) for item in out['others'] for value in item['dates']):
        out['reason'] = 'other_event'  # D555: a date sits under another event's label
    elif out['elsewhere']:
        out['reason'] = 'other_dates'  # another recent date anywhere in the document (A1)
    else:
        out.update(date=distinct[0], label=readings[0][0], form=readings[0][2])
    return out


def not_read(reason: str) -> dict:
    """service_date's answer for a document whose text could not be read (``reason``: 'unreadable', 'too_many_pages')."""
    return {'date': None, 'reason': reason, 'label': None, 'form': None, 'labels': 0, 'readings': 0, 'candidates': [],
            'doubted': [], 'quotes': [], 'doubts': [], 'others': [], 'elsewhere': []}


def date_tokens(text: str, order: str = 'mdy') -> list:
    """Every date token anywhere in ``text`` (the strict grammar's forms, never inside a longer number or word), in
    order: [(where it starts, where it ends, YYYY-MM-DD or 'invalid' or 'ambiguous')]."""
    found = []
    position = 0
    while position < len(text):
        if position and (text[position - 1].isdigit() or text[position - 1].isalpha() and text[position].isdigit()):
            position += 1
            continue
        got = _date_at(text, position, order)
        if got is None:
            position += 1
            continue
        found.append((position, got[2], got[0]))
        position = got[2]
    return found


def dates_in(text: str, order: str = 'mdy') -> list:
    """Every distinct date token anywhere in ``text`` (date_tokens'), in order: YYYY-MM-DD, or 'invalid' for a date's
    shape that is no date, or 'ambiguous' (order 'mixed')."""
    found = []
    for _, _, value in date_tokens(text, order):
        if value not in found:
            found.append(value)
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


def strict_read(texts: dict, *, today: Optional[dt.date] = None, uploaded: Optional[dt.date] = None) -> dict:
    """service_date over pdf_texts' answer: not_read('too_many_pages' / 'unreadable') when the text was not read, or
    a page was not laid out (K-1-0: fail closed)."""
    if not texts.get('ok'):
        return not_read('too_many_pages' if texts.get('error') == 'too_many_pages' else 'unreadable')
    layout = texts.get('layout')
    if not isinstance(layout, list) or not all(isinstance(page, str) for page in layout):
        return not_read('unreadable')
    return service_date(layout, today=today, uploaded=uploaded)


# --- step 2: the AI read ----------------------------------------------------------------------------------------------

DATE_READER = 'date_reader'  # ProviderRun.purpose of the read (11 of the column's 16 characters)
ADAPTER_VERSION = 'cptstudio-date-reader@2'  # a label on its run, never part of its request (@2: D555's request)
READ_MAX_TOKENS = 4096
READ_EFFORT = 'low'
SYSTEM = ('You read one clinical note and report its date of service: the date on which the encounter, visit or '
          'procedure the note documents took place. You report only what the note itself says, in its own words, and '
          'you never guess.')
INSTRUCTION = (
    'What is the date of service of this note? It is the date the encounter, visit or procedure this note documents '
    'took place. A date of birth; a date the note was dictated, signed, transcribed, printed, faxed or sent; and the '
    'date of any earlier or later event - an injury or the onset of symptoms, an earlier surgery or visit, the next '
    'visit, an order or a referral - are not the date of service. An admission or a discharge is the date of service '
    'only when this note documents that admission or that discharge itself.\n\n'
    'First write one sentence that quotes, word for word, the passage of the note that states the date of service, '
    'citing it. Then end your reply with the answer as one JSON block and nothing after it:\n'
    '```json\n{"date": "YYYY-MM-DD", "quote": "the exact words of the note that state that date", "page": 1}\n```\n'
    'The quote is copied exactly as the note writes it: the whole date as written - never part of a date - with the '
    'words beside it that show what the date is (a label such as "Date of service", or the words saying the visit, '
    'examination or procedure took place). If the note does not state its date of service, or states more than one '
    'date that could be it and does not make clear which, answer {"date": null, "quote": null, "page": null}.')
QUOTE_MIN_CHARS = 6  # a quote shorter than this proves nothing about where its date stands
# why an AI read is not checked (verify's 'reason'), each a fixed word
VERIFY_REASONS = ('no_answer', 'no_date', 'not_a_date', 'outside_window', 'no_quote', 'quote_not_found',
                  'quote_cuts_a_date', 'quote_without_the_date', 'quote_with_other_dates', 'quote_without_words')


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


def note_text(message, texts: dict) -> str:
    """All the note's text this read can see - the PDF's own pages and the passages the API cited - for note_order."""
    pages = [page for kind in ('plain', 'layout') for page in (texts.get(kind) or []) if isinstance(page, str)]
    return '\n'.join(pages + [cited for cited, _ in cited_passages(message)])


def words_beside_dates(folded: str, order: str = 'mdy') -> str:
    """``folded`` with its date tokens taken out: what a quote says beside its date."""
    for start, stop, _ in reversed(date_tokens(folded, order)):
        folded = folded[:start] + folded[stop:]
    return folded


def _whole(folded: str, at: int, end: int, order: str) -> bool:
    """Whether the quote at [at, end) of the note's folded text cuts no date token of the note: the date tokens the
    quote holds are exactly the note's date tokens it touches, there (the refutation's F7: "09/14/20" quoted out of
    "09/14/2026" is no date of the note), and it starts and ends on a word's edge."""
    if at > 0 and folded[at - 1].isalnum() and folded[at].isalnum():
        return False
    if end < len(folded) and folded[end - 1].isalnum() and folded[end].isalnum():
        return False
    inside = {(at + start, at + stop) for start, stop, _ in date_tokens(folded[at:end], order)}
    touched = {(start, stop) for start, stop, _ in date_tokens(folded, order) if start < end and stop > at}
    return inside == touched


def quote_place(quote: str, message, texts: dict, order: str = 'mdy') -> tuple:
    """(where the note holds ``quote`` word for word, as whole date tokens - {'where': 'text' and its page, or
    'citation' and its page} - or None, whether it was found only cutting a date). The PDF's own text first (plain,
    then as laid out): the whole note around the quote, so a date the quote cuts is seen cut; a passage the API cited
    in this answer only when that text never holds the quote (a scan: the API's own reading of it - a passage the API
    itself cut short at a date cannot be told from a whole one, a recorded limit). norm on both sides."""
    wanted = norm(quote)
    if len(wanted) < QUOTE_MIN_CHARS:
        return None, False
    pages = [('text', index + 1, page) for kind in ('plain', 'layout')
             for index, page in enumerate((texts.get(kind) or []) if texts.get('ok') else []) if isinstance(page, str)]
    cut = False
    for places in (pages, [('citation', page, cited) for cited, page in cited_passages(message)]):
        found = False
        for where, page, text in places:
            folded = norm(text)
            at = folded.find(wanted)
            while at >= 0:
                if _whole(folded, at, at + len(wanted), order):
                    return {'where': where, 'page': page}, False
                found = cut = True
                at = folded.find(wanted, at + 1)
        if found:
            return None, True  # the note's own text holds it only cutting a date: no citation makes it whole
    return None, cut


def verify(answer: dict, message, texts: dict, *, today: Optional[dt.date] = None, order: Optional[str] = None) -> dict:
    """Whether an AI read is checked (module docstring, step 2) - never whether it is believed: {'checked': bool,
    'reason': None or one of VERIFY_REASONS, 'date', 'quote', 'page', 'where'} - the date only when checked, the quote
    and page when its quote was found. ``order``: the note's (note_order of note_text when not given)."""
    out = {'checked': False, 'reason': None, 'date': None, 'quote': None, 'page': None, 'where': None}
    if not answer:
        out['reason'] = 'no_answer'
        return out
    date = answer.get('date')
    if date is None:
        out['reason'] = 'no_date'
        return out
    real = date if _day(date) is not None and _day(date).isoformat() == date else None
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
    order = order or note_order(note_text(message, texts))
    place, cut = quote_place(quote, message, texts, order)
    if place is None:
        out['reason'] = 'quote_cuts_a_date' if cut else 'quote_not_found'
        return out
    out.update(quote=one_line(quote), page=place['page'] or answer.get('page'), where=place['where'])
    written = dates_in(norm(quote), order)
    if real not in written:
        out['reason'] = 'quote_without_the_date'
        return out
    if len(written) > 1:
        out['reason'] = 'quote_with_other_dates'
        return out
    if not re.search(r'[^\W\d_]{2}', words_beside_dates(norm(quote), order)):
        out['reason'] = 'quote_without_words'  # a bare date ("09/20/2026", "09/20/2026 10:41"): what it is never shown
        return out
    out.update(checked=True, date=real)
    return out


# --- step 3: decide ---------------------------------------------------------------------------------------------------

# why a document waits for a person (decide's 'reason'), besides the AI read's own send reasons (studio.bulk's): each a
# fixed word the page words in a sentence consistent with what it offers
WAIT_REASONS = ('disagrees', 'unconfirmed', 'day_first', 'other_event', 'unchecked', 'no_date')


def offers(strict: dict, order: str, today: Optional[dt.date] = None) -> list:
    """The strict reader's labelled dates a person is offered beside the AI's pick, one per date, each with the note's
    words that label it: [{'date', 'quote'}] - every date its service labels read, read again in the note's own order
    (a day-first note's ambiguous date is offered day first, never in the US reading R1 refuses; a mixed note's not at
    all), inside the window a person may give."""
    out = []
    for item in strict.get('quotes') or []:
        quote = item.get('quote')
        if not isinstance(quote, str):
            continue
        for value in dates_in(quote, order):
            if in_window(value, today) and all(value != offered['date'] for offered in out):
                out.append({'date': value, 'quote': quote})
    return out[:10]


def another_event(verdict: dict, strict: dict, order: str) -> bool:
    """Whether the AI's checked pick is a date the strict reader read as another event's - under another event's label,
    or after a label in words - quoted with that label: its quote holds the label's words and its date is that label's
    date."""
    quote = norm(verdict.get('quote') or '')
    for item in (strict.get('others') or []) + (strict.get('doubts') or []):
        label = norm(item.get('words') or '')
        if label and verdict.get('date') in dates_in(norm(item.get('quote') or ''), order) and re.search(
                rf'(?<![a-z0-9]){re.escape(label)}(?![a-z0-9])', quote):
            return True
    return False


def decide(strict: dict, verdict: Optional[dict], order: str, *, today: Optional[dt.date] = None,
           not_read_reason: Optional[str] = None) -> dict:
    """What becomes of a document (module docstring, step 3): {'date': the date settled with no person, or None;
    'reason': why it waits (WAIT_REASONS, or ``not_read_reason`` - the AI read was not made); 'suggested': the AI's
    pick a person confirms with one click, or None; 'found': the strict reader's labelled dates offered beside it}."""
    found = offers(strict, order, today)
    out = {'date': None, 'reason': not_read_reason, 'suggested': None, 'found': found}
    if not_read_reason:
        return out
    checked = bool(verdict) and verdict.get('checked')
    if checked and strict.get('date') and verdict['date'] == strict['date']:
        out.update(reason=None, date=strict['date'])  # the two reads agree: settled, no person
        return out
    if not checked:
        out['reason'] = 'no_date' if verdict and verdict.get('reason') == 'no_date' else 'unchecked'
    elif another_event(verdict, strict, order):
        out['reason'] = 'other_event'  # not offered: the strict reader read it as another event's
    else:
        out['suggested'] = {'date': verdict['date'], 'quote': verdict.get('quote'), 'page': verdict.get('page')}
        out['reason'] = 'disagrees' if strict.get('date') else 'unconfirmed'
        out['found'] = [item for item in found if item['date'] != verdict['date']]
    if strict.get('reason') == 'day_first' and out['reason'] in ('no_date', 'unchecked', 'unconfirmed'):
        out['reason'] = 'day_first'  # the page says the note writes its dates day first, and offers them so
    return out


def stored_texts_digest(texts: dict) -> str:
    """A short digest of what the text read gave (pages and their lengths), for the operator - never a word of it."""
    shape = {'ok': bool(texts.get('ok')), 'error': texts.get('error'), 'pages': texts.get('pages'),
             'layout': [len(page) if isinstance(page, str) else None for page in texts.get('layout') or []]}
    return hashlib.sha256(json.dumps(shape, sort_keys=True).encode('utf-8')).hexdigest()[:16]
