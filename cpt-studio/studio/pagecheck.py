"""Release 4.5's page warnings (the owner's D956 row 2 and D967): which pages of the PDF a round sends cannot have their
quotes checked against the file, computed by code from the PDF itself - never by a model, and never changing what the
coder is sent.

D967's paid probes settled why: the coder reads a picture-only page right through the API's page picture, but a quote
from it carries no citation (a scan with no text layer cannot be cited), so nothing on it is verified. A member must
then compare such quotes with the page. The warnings say which pages, and why:

    picture         a covering picture, under PICTURE_CHARS characters of text and under HIDDEN_CHARS hidden ones
    drawn_text      under DRAWN_CHARS characters, no covering picture, at least DRAWN_PAINTS path paints (words drawn
                    as outlines): the same "no machine-readable text" fact
    hidden_text     at least HIDDEN_CHARS hidden characters - text in render mode 3 or 7, or painted before an opaque
                    covering picture that hides it (a scanner's text layer) - with or without a picture
    low_resolution  a picture or hidden_text page whose largest covering picture is under LOW_DPI at its placed size
    sideways        the page as shown does not read upright: its text runs at 90, 180 or 270 degrees once /Rotate is
                    applied, or a picture page shows wider than it is tall. /Rotate is stored but never warns on its own
                    (a scanner sets it to turn a sideways scan upright, and the viewer honours it)
    form_fields     the page has form fields (widgets): a filled-in value can be drawn by the field's appearance with
                    no /V entry, so presence is the safe test
    xfa             the document is an XFA form (document-level)

A blank page gets nothing. A covering picture is images that each span at least COVER_SPAN of the page's width or
height and together cover at least COVER_AREA of its area: a photo grid and a logo never count.

Where it runs (studio.jobs._page_check): in the worker, inside the coding stage, after the document is prepared and
before the specialty check and the coder, on the exact PDF the round sends (fable.document.Document.data) - in a bounded
child (studio.bounded, dates' limits) that takes turns with the date stage's own PDF reads (dates._TEXT_TURN). The web
never imports pypdf (tests/test_web_process.py). What is stored (CodingRound.page_facts, migration 0032) holds numbers,
booleans and fixed words only - never a word of the document, a name or a field value - with the warnings derived here
and VERSION. Every surface reads it through page_check and line_note, whose wording is built here once: the page, the
PDF report, the API and the console print it as given.

Three states, never two: None (no check for the round: a paste, a text file, a round not yet at its check, a round
coded by release 4.4); NOT_CHECKED, with why (the file could not be read, in time or at all); CHECKED or PARTLY_CHECKED
(some pages unread, or past MAX_PAGES), whose warnings may be empty.
"""
from __future__ import annotations

import math
import re
from typing import Optional

VERSION = 'cptstudio-page-check@1'
VERSION_PREFIX = 'cptstudio-page-check@'

# --- the thresholds: calibrated on the synthetic corpus (tests/test_pagecheck_facts.py) and frozen
# (tests/test_pagecheck_rules.py pins them) --------------------------------------------------------------------------
COVER_SPAN = 0.9  # an image counts toward a covering picture when it spans this much of the page's width or height
COVER_AREA = 0.7  # and the counted images together cover this much of the page's area
PICTURE_CHARS = 200  # a picture page has fewer characters of text than this (a fax header, a stamp)...
HIDDEN_CHARS = 50  # ...and fewer hidden ones; a page with this many hidden characters is hidden_text
DRAWN_CHARS = 20  # a drawn_text page has fewer characters than this...
DRAWN_PAINTS = 1000  # ...and at least this many path paints, with no covering picture
LOW_DPI = 150  # the covering picture's lower dpi figure, at its placed size
TURN_CHARS = 20  # text counted at a right angle to upright reads sideways when there is this much of it, and more
TURN_TOLERANCE = 30  # degrees either side of a right angle in which text counts as running at that angle

# --- the kinds, in the order every surface lists them ------------------------------------------------------------------
PICTURE, DRAWN_TEXT, HIDDEN_TEXT = 'picture', 'drawn_text', 'hidden_text'
LOW_RESOLUTION, SIDEWAYS, FORM_FIELDS, XFA = 'low_resolution', 'sideways', 'form_fields', 'xfa'
KINDS = (PICTURE, DRAWN_TEXT, HIDDEN_TEXT, LOW_RESOLUTION, SIDEWAYS, FORM_FIELDS, XFA)
PAGE_KINDS = KINDS[:-1]  # xfa is the document's
NOTE_KINDS = (PICTURE, DRAWN_TEXT, HIDDEN_TEXT, FORM_FIELDS)  # low_resolution and sideways never make a line note alone
NO_TEXT_KINDS = (PICTURE, DRAWN_TEXT)  # a page with no machine-readable text

# --- the states and why a file was not checked (fixed words) ---------------------------------------------------------
CHECKED, PARTLY_CHECKED, NOT_CHECKED = 'checked', 'partly_checked', 'not_checked'
STATES = (CHECKED, PARTLY_CHECKED, NOT_CHECKED)
NOT_A_PDF, ENCRYPTED, UNREADABLE, TIME, MEMORY, BUSY, FAILED = (
    'not_a_pdf', 'encrypted', 'unreadable', 'time', 'memory', 'busy', 'failed')
ERRORS = (NOT_A_PDF, ENCRYPTED, UNREADABLE, TIME, MEMORY, BUSY, FAILED)
# a record with one of these errors says something about the file itself, so it is reused (studio.jobs._page_check);
# any other is the moment's (a busy turn, the clock, the memory cap, a failure) and the next pass checks again
LASTING_ERRORS = (NOT_A_PDF, ENCRYPTED, UNREADABLE)

# --- the bounds of what is stored ------------------------------------------------------------------------------------
MAX_COUNT = 10 ** 9  # a count stored is at most this
MAX_DPI = 100_000.0
ROTATIONS = (0, 90, 180, 270)  # a page's /Rotate as stored: a quarter turn clockwise, normalized by the child
SHA256 = re.compile(r'[0-9a-f]{64}')

# --- the words (built here once; every surface prints them as given) -------------------------------------------------
# a warning's sentence: (one page, several pages); {pages} is "Page 2" or "Pages 2, 5 and 7–9"
WARNING_WORDS = {
    PICTURE: ('{pages} is a picture of a page. Quotes from it cannot be checked against the file, so compare them '
              'with the page before approving.',
              '{pages} are pictures of pages. Quotes from them cannot be checked against the file, so compare them '
              'with the pages before approving.'),
    DRAWN_TEXT: ('{pages} shows its words as drawn shapes, not text. Quotes from it cannot be checked against the '
                 'file, so compare them with the page before approving.',
                 '{pages} show their words as drawn shapes, not text. Quotes from them cannot be checked against the '
                 'file, so compare them with the pages before approving.'),
    LOW_RESOLUTION: ('{pages} is a low-resolution picture. Small print on it may be misread, so check numbers and '
                     'codes from it against the page.',
                     '{pages} are low-resolution pictures. Small print on them may be misread, so check numbers and '
                     'codes from them against the pages.'),
    SIDEWAYS: ('{pages} does not read upright. Check codes from it against the page.',
               '{pages} do not read upright. Check codes from them against the pages.'),
    FORM_FIELDS: ('{pages} has form fields. Words typed into them may not be checked against the file, so compare '
                  'quotes from it with the page before approving.',
                  '{pages} have form fields. Words typed into them may not be checked against the file, so compare '
                  'quotes from them with the pages before approving.'),
}
# hidden_text has two sentences: for pages under a covering picture (a scanner's text layer), and for the others
HIDDEN_PICTURE_WORDS = (
    '{pages} is a picture of a page with hidden text behind it, often added by a scanner. Quotes from it are checked '
    'against that hidden text, not against what the page shows, so compare them with the page before approving.',
    '{pages} are pictures of pages with hidden text behind them, often added by a scanner. Quotes from them are '
    'checked against that hidden text, not against what the pages show, so compare them with the pages before '
    'approving.')
HIDDEN_ONLY_WORDS = (
    '{pages} has text that is not shown on the page. Quotes from it are checked against that hidden text, not against '
    'what the page shows, so compare them with the page before approving.',
    '{pages} have text that is not shown on the pages. Quotes from them are checked against that hidden text, not '
    'against what the pages show, so compare them with the pages before approving.')
XFA_WORDS = ('This file is an XFA form, whose typed words may not be shown or checked here. Compare the quotes with '
             'the document before approving.')
NOT_CHECKED_WORDS = ('The pages could not be checked for pictures or hidden text ({why}). Compare the quotes with the '
                     'document before approving.')
NOT_CHECKED_WHY = {TIME: 'the file could not be read in time', BUSY: 'the check was busy',
                   MEMORY: 'the file was too large to read', ENCRYPTED: 'the file is password-protected'}
NOT_CHECKED_WHY_ELSE = 'the file could not be read'
UNCHECKED_WORDS = ('{pages} was not checked.', '{pages} were not checked.')
# a line's note: each of its pages named once, by the first of its kinds in this order (one page, several pages)
NOTE_SEGMENTS = {
    PICTURE: ('{pages}, a picture of a page,', '{pages}, pictures of pages,'),
    DRAWN_TEXT: ('{pages}, which shows its words as drawn shapes,', '{pages}, which show their words as drawn shapes,'),
    'hidden_picture': ('{pages}, a picture of a page with hidden text behind it,',
                       '{pages}, pictures of pages with hidden text behind them,'),
    HIDDEN_TEXT: ('{pages}, which has text that is not shown on the page,',
                  '{pages}, which have text that is not shown on the pages,'),
    FORM_FIELDS: ('{pages}, which has form fields,', '{pages}, which have form fields,'),
}
NOTE_UNCHECKED = ('The quotes for this {noun} come from {segments} and were not checked against the file. Compare them '
                  'with the {page} before approving.')
NOTE_HIDDEN = ('The quotes for this {noun} were checked against hidden text on {pages}, not against what the {page} '
               '{shows}. Compare them with the {page} before approving.')
NOTE_POSSIBLE = ('Not every quote for this {noun} names a page of this file, and {segments} cannot be checked against '
                 'the file. Compare the quotes with {that} before approving.')
NOUNS = ('code', 'diagnosis')
# the short words a report appends to a noted quote's locator (studio.physician_report), by the note's first kind
NOTE_SHORT = {PICTURE: 'not checked: picture of a page', DRAWN_TEXT: 'not checked: drawn text',
              HIDDEN_TEXT: 'checked against hidden text', FORM_FIELDS: 'not checked: form fields'}
NOTE_SHORT_POSSIBLE = 'not checked: page not named'


# --- numbers as stored: finite, clamped, rounded (Postgres's JSON refuses NaN) -------------------------------------

def count(value, top: int = MAX_COUNT) -> int:
    """``value`` as a stored count: an int (or a finite float, rounded) clamped to 0..top; anything else 0."""
    if type(value) is int:
        return min(max(value, 0), top)
    if type(value) is float and math.isfinite(value):
        return min(max(int(round(value)), 0), top)
    return 0


def number(value, top: float, digits: int) -> Optional[float]:
    """``value`` as a stored number: a finite int or float clamped to 0..top and rounded to ``digits``; else None."""
    if type(value) not in (int, float) or not math.isfinite(value):
        return None
    return round(min(max(float(value), 0.0), top), digits)


def _turn(value) -> list:
    """Characters counted at 0, 90, 180 and 270 degrees as shown: four counts."""
    items = list(value)[:4] if isinstance(value, (list, tuple)) else []
    return [count(item) for item in items] + [0] * (4 - len(items))


def _page_number(value) -> Optional[int]:
    return value if type(value) is int and 0 < value <= MAX_COUNT else None


def entry(raw) -> Optional[dict]:
    """One page's facts as stored, from what the check's child returned (or a stored entry read back): None when it
    names no page. Only numbers and booleans; ``read`` False for a page the check could not read."""
    if not isinstance(raw, dict) or _page_number(raw.get('n')) is None:
        return None
    rotate = raw.get('rotate') if type(raw.get('rotate')) is int and raw.get('rotate') in ROTATIONS else 0
    return {'n': raw['n'], 'read': raw.get('read') is True,
            'chars': count(raw.get('chars')), 'hidden': count(raw.get('hidden')),
            'cover': number(raw.get('cover'), 1.0, 3) or 0.0, 'dpi': number(raw.get('dpi'), MAX_DPI, 1),
            'paints': count(raw.get('paints')), 'turn': _turn(raw.get('turn')),
            'rotate': rotate, 'wide': raw.get('wide') is True,
            'widgets': count(raw.get('widgets'))}


# --- the rules ---------------------------------------------------------------------------------------------------------

def covered(facts: dict) -> bool:
    """Whether a page's covering picture covers it (COVER_AREA of its area, from images spanning COVER_SPAN)."""
    return facts['cover'] >= COVER_AREA


def reads_sideways(facts: dict, picture: bool) -> bool:
    """Rule A5: the page as shown does not read upright - most of its text counted at a right angle runs at 90, 180 or
    270 degrees once /Rotate is applied (at least TURN_CHARS of it), or it is a picture page shown wider than tall."""
    upright, turned = facts['turn'][0], sum(facts['turn'][1:])
    if turned >= TURN_CHARS and turned > upright:
        return True
    return picture and facts['wide']


def page_kinds(facts: dict) -> list:
    """The kinds of one read page's facts (an ``entry``), in KINDS order."""
    if not facts.get('read'):
        return []
    cover = covered(facts)
    picture = cover and facts['chars'] < PICTURE_CHARS and facts['hidden'] < HIDDEN_CHARS
    drawn = not cover and facts['chars'] < DRAWN_CHARS and facts['paints'] >= DRAWN_PAINTS
    hidden = facts['hidden'] >= HIDDEN_CHARS
    low = (picture or hidden) and cover and facts['dpi'] is not None and facts['dpi'] < LOW_DPI
    return [kind for kind, on in ((PICTURE, picture), (DRAWN_TEXT, drawn), (HIDDEN_TEXT, hidden),
                                  (LOW_RESOLUTION, low), (SIDEWAYS, reads_sideways(facts, picture)),
                                  (FORM_FIELDS, facts['widgets'] > 0)) if on]


def record(raw, pdf_sha256) -> dict:
    """CodingRound.page_facts of a check's answer (``raw``: facts()'s), for the PDF of sha256 ``pdf_sha256``: the
    version, the PDF's sha256, whether the pages could be checked and why not (a fixed word), how many pages the file has
    and how many were read, the document's form (its AcroForm fields counted, and whether it is XFA), the warnings
    ([{kind, pages}] in KINDS order) and the facts of each flagged or unread page. Numbers, booleans and fixed words
    only."""
    sha = pdf_sha256 if isinstance(pdf_sha256, str) and SHA256.fullmatch(pdf_sha256) else None
    base = {'version': VERSION, 'pdf_sha256': sha}
    if not isinstance(raw, dict) or raw.get('ok') is not True:
        error = raw.get('error') if isinstance(raw, dict) and raw.get('error') in ERRORS else FAILED
        pages = count(raw.get('pages')) if isinstance(raw, dict) and raw.get('pages') is not None else None
        return {**base, 'ok': False, 'error': error, 'pages': pages, 'checked': 0,
                'form': {'fields': 0, 'xfa': False}, 'warnings': [], 'page': []}
    pages = count(raw.get('pages'))
    seen, kept, flagged = set(), [], {}
    for item in raw.get('page') if isinstance(raw.get('page'), list) else ():
        facts = entry(item)
        if facts is None or facts['n'] in seen or facts['n'] > pages:
            continue
        seen.add(facts['n'])
        kinds = page_kinds(facts)
        for kind in kinds:
            flagged.setdefault(kind, []).append(facts['n'])
        if kinds or not facts['read']:
            kept.append({**facts, 'kinds': kinds})
    kept.sort(key=lambda item: item['n'])
    checked = len(seen) - sum(1 for item in kept if not item['read'])
    form = {'fields': count(raw.get('fields')), 'xfa': raw.get('xfa') is True}
    warnings = [{'kind': kind, 'pages': sorted(flagged[kind])} for kind in PAGE_KINDS if kind in flagged]
    if form['xfa']:
        warnings.append({'kind': XFA, 'pages': []})
    return {**base, 'ok': True, 'error': None, 'pages': pages, 'checked': checked, 'form': form,
            'warnings': warnings, 'page': kept}


def current(stored, pdf_sha256) -> bool:
    """Whether ``stored`` (a round's page_facts) was made by this VERSION for the PDF of ``pdf_sha256`` and can stand -
    a check that ran, or one whose error is the file's own (LASTING_ERRORS): the coding stage checks no page again."""
    return (isinstance(stored, dict) and stored.get('version') == VERSION and stored.get('pdf_sha256') == pdf_sha256
            and isinstance(pdf_sha256, str) and (stored.get('ok') is True or stored.get('error') in LASTING_ERRORS))


# --- reading a stored record (every surface reads through these) -----------------------------------------------------

def readable(stored) -> Optional[dict]:
    """``stored`` (a round's page_facts) as the readers use it, or None when there is no check to read (None, or not a
    record this module made): {ok, error, pages, checked, form, warnings: {kind: [pages]}, page: {n: entry with its
    kinds}, unread: [pages], beyond: (first, last) or None}. A kind it does not know is left out."""
    if not isinstance(stored, dict) or not isinstance(stored.get('version'), str):
        return None
    if not stored['version'].startswith(VERSION_PREFIX) or not isinstance(stored.get('ok'), bool):
        return None
    pages = count(stored.get('pages')) if stored.get('pages') is not None else None
    if not stored['ok']:
        error = stored.get('error') if stored.get('error') in ERRORS else FAILED
        return {'ok': False, 'error': error, 'pages': pages, 'checked': 0, 'form': {'fields': 0, 'xfa': False},
                'warnings': {}, 'page': {}, 'unread': [], 'beyond': None}
    pages = pages or 0
    page: dict = {}
    for item in stored.get('page') if isinstance(stored.get('page'), list) else ():
        facts = entry(item)
        if facts is None or facts['n'] > pages or facts['n'] in page:
            continue
        kinds = item.get('kinds') if isinstance(item.get('kinds'), list) else []
        page[facts['n']] = {**facts, 'kinds': [kind for kind in PAGE_KINDS if kind in kinds] if facts['read'] else []}
    warnings: dict = {}
    for item in stored.get('warnings') if isinstance(stored.get('warnings'), list) else ():
        if not isinstance(item, dict) or item.get('kind') not in KINDS or item['kind'] in warnings:
            continue
        numbers = item.get('pages') if isinstance(item.get('pages'), list) else []
        warnings[item['kind']] = sorted({n for n in numbers if _page_number(n) is not None and n <= pages})
    unread = sorted(n for n, facts in page.items() if not facts['read'])
    checked = min(count(stored.get('checked')), pages)
    reached = checked + len(unread)  # every page up to here was read or is listed unread
    beyond = (reached + 1, pages) if reached < pages else None
    form = stored.get('form') if isinstance(stored.get('form'), dict) else {}
    return {'ok': True, 'error': None, 'pages': pages, 'checked': checked,
            'form': {'fields': count(form.get('fields')), 'xfa': form.get('xfa') is True},
            'warnings': {kind: warnings[kind] for kind in KINDS if kind in warnings and (warnings[kind] or kind == XFA)},
            'page': page, 'unread': unread, 'beyond': beyond}


def page_check(stored) -> Optional[dict]:
    """The API's document.page_check of a round's page_facts: None when there is no check (a paste, a text file, a
    round not yet at its check, a round coded by release 4.4); else {state, pages (how many the file has, None when not
    known), text (why not checked, or which pages were not; None when every page was), warnings: [{kind, pages,
    text}]}."""
    found = readable(stored)
    if found is None:
        return None
    if not found['ok']:
        why = NOT_CHECKED_WHY.get(found['error'], NOT_CHECKED_WHY_ELSE)
        return {'state': NOT_CHECKED, 'pages': found['pages'], 'text': NOT_CHECKED_WORDS.format(why=why),
                'warnings': []}
    runs = _runs(found['unread'])
    if found['beyond'] is not None:
        runs = _merged(runs + [found['beyond']])
    text = None
    if runs:
        many = sum(last - first + 1 for first, last in runs) > 1
        text = UNCHECKED_WORDS[many].format(pages=_pages_named(runs, many))
    warnings = [{'kind': kind, 'pages': pages, 'text': warning_text(kind, pages, found['page'])}
                for kind, pages in found['warnings'].items()]
    return {'state': PARTLY_CHECKED if runs else CHECKED, 'pages': found['pages'], 'text': text,
            'warnings': warnings}


def warning_text(kind: str, pages: list, facts: dict) -> str:
    """The sentence of one warning: ``kind`` on ``pages`` (``facts``: readable's page entries, which tell a hidden_text
    page under a covering picture from one without)."""
    if kind == XFA:
        return XFA_WORDS
    if kind == HIDDEN_TEXT:
        under = [n for n in pages if n in facts and covered(facts[n])]
        alone = [n for n in pages if n not in under]
        return ' '.join(_sentence(words, numbers) for words, numbers in ((HIDDEN_PICTURE_WORDS, under),
                                                                         (HIDDEN_ONLY_WORDS, alone)) if numbers)
    return _sentence(WARNING_WORDS[kind], pages)


def line_note(stored, quotes, cited: bool, noun: str = 'code') -> Optional[dict]:
    """The note on one code or diagnosis line (rule C4), or None: {kinds, pages, text}. ``quotes``: the line's quotes as
    the page shows them (customer.quotes: [{text, page}]); ``cited``: whether they are the API's citations
    (customer.cited); ``noun``: 'code' or 'diagnosis'.

    - A cited line: when every citation page has hidden text (its quotes were checked against text the page does not
      show). Citation pages are the API's own, so they are reliable.
    - An uncited line (its quotes are the coding review's own, and their pages too): when every quote page is a page of
      the file flagged picture, drawn_text, hidden_text or form_fields.
    - An uncited line with a quote that names no page, or no page of the file, while the file has pages with no
      machine-readable text: those pages, named as where its quotes may come from.

    low_resolution and sideways never make a note on their own. A line with no quote has none."""
    found = readable(stored)
    if found is None or not found['ok'] or not isinstance(quotes, (list, tuple)) or not quotes:
        return None
    noun = noun if noun in NOUNS else NOUNS[0]
    kinds_of = {n: set(facts['kinds']) for n, facts in found['page'].items()}
    numbers = [item.get('page') if isinstance(item, dict) else None for item in quotes]
    pages = sorted({n for n in numbers if _page_number(n) is not None})
    if cited:
        if not numbers or any(_page_number(n) is None or HIDDEN_TEXT not in kinds_of.get(n, ()) for n in numbers):
            return None
        many = len(pages) > 1
        return {'kinds': [HIDDEN_TEXT], 'pages': pages,
                'text': NOTE_HIDDEN.format(noun=noun, pages=_pages_named(_runs(pages), many, capital=False),
                                           page='pages' if many else 'page', shows='show' if many else 'shows')}
    if all(_page_number(n) is not None and n <= found['pages'] for n in numbers):
        if not all(kinds_of.get(n, set()) & set(NOTE_KINDS) for n in pages):
            return None
        kinds = [kind for kind in NOTE_KINDS if any(kind in kinds_of[n] for n in pages)]
        return {'kinds': kinds, 'pages': pages,
                'text': NOTE_UNCHECKED.format(noun=noun, segments=_segments(pages, kinds_of, found['page']),
                                              page='pages' if len(pages) > 1 else 'page')}
    blank = sorted(n for n, kinds in kinds_of.items() if kinds & set(NO_TEXT_KINDS))
    if not blank:
        return None
    return {'kinds': [kind for kind in NO_TEXT_KINDS if any(kind in kinds_of[n] for n in blank)], 'pages': blank,
            'text': NOTE_POSSIBLE.format(noun=noun, segments=_segments(blank, kinds_of, found['page']),
                                         that='those pages' if len(blank) > 1 else 'that page')}


def note_short(note) -> Optional[str]:
    """The short words a report appends to the locator of a quote of a noted line (studio.physician_report), from the
    note itself, so the report and the page never disagree; None for no note."""
    if not isinstance(note, dict) or not isinstance(note.get('kinds'), list) or not note['kinds']:
        return None
    if isinstance(note.get('text'), str) and note['text'].startswith(NOTE_POSSIBLE.split('{', 1)[0]):
        return NOTE_SHORT_POSSIBLE
    return NOTE_SHORT.get(note['kinds'][0])


# --- the words' parts ------------------------------------------------------------------------------------------------

def _runs(pages) -> list:
    """Sorted pages as runs of consecutive pages: [(first, last)]."""
    runs: list = []
    for n in sorted(set(pages)):
        if runs and n == runs[-1][1] + 1:
            runs[-1] = (runs[-1][0], n)
        else:
            runs.append((n, n))
    return runs


def _merged(runs) -> list:
    """Runs sorted and joined where they touch or overlap."""
    out: list = []
    for first, last in sorted(runs):
        if out and first <= out[-1][1] + 1:
            out[-1] = (out[-1][0], max(out[-1][1], last))
        else:
            out.append((first, last))
    return out


def pages_phrase(pages) -> str:
    """'2', '2 and 5', '2, 5 and 7–9': each page once, in order; a run of three or more as a range."""
    return _phrase(_runs(n for n in pages if _page_number(n) is not None))


def _phrase(runs) -> str:
    parts: list = []
    for first, last in runs:
        if last - first >= 2:
            parts.append(f'{first}\u2013{last}')
        else:
            parts.extend(str(n) for n in range(first, last + 1))
    if len(parts) < 2:
        return ''.join(parts)
    return ', '.join(parts[:-1]) + ' and ' + parts[-1]


def _pages_named(runs, many: bool, capital: bool = True) -> str:
    word = 'Pages' if many else 'Page'
    return f'{word if capital else word.lower()} {_phrase(runs)}'


def _sentence(words: tuple, pages: list) -> str:
    many = len(pages) > 1
    return words[many].format(pages=_pages_named(_runs(pages), many))


def _segments(pages: list, kinds_of: dict, facts: dict) -> str:
    """The pages of a line's note, each named once by the first of its note kinds (NOTE_SEGMENTS), joined by 'and'."""
    groups: dict = {}
    for n in pages:
        kinds = kinds_of.get(n, set())
        first = next((kind for kind in NOTE_KINDS if kind in kinds), None)
        if first == HIDDEN_TEXT and n in facts and covered(facts[n]):
            first = 'hidden_picture'
        if first is not None:
            groups.setdefault(first, []).append(n)
    order = (PICTURE, DRAWN_TEXT, 'hidden_picture', HIDDEN_TEXT, FORM_FIELDS)
    parts = [NOTE_SEGMENTS[key][len(groups[key]) > 1].format(
        pages=_pages_named(_runs(groups[key]), len(groups[key]) > 1, capital=False)) for key in order if key in groups]
    return ' and '.join(parts)
