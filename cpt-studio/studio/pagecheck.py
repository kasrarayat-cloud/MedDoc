"""Release 4.5's page warnings (the owner's D956 row 2 and D967): which pages of the PDF a round sends cannot have their
quotes matched to the file word for word, computed by code from the PDF itself - never by a model, and never changing
what the coder is sent. Release 4.6 (R46-6; the owner's D1070) words them plainly - "a scan or photo of a page", "its
words are an image" - and says "matched to the file" only of what the API cited, or could not cite: the words block
below.

D967's paid probes settled why: the coder reads a picture-only page right through the API's page picture, but a quote
from it carries no citation (a scan with no text layer cannot be cited), so nothing on it is verified. A member must
then compare such quotes with the page. The warnings say which pages, and why:

    picture         a covering picture, not hidden_text, and under PICTURE_CHARS characters of text outside its edge
                    bands (its hidden text and what its body shows: a header or footer band at its top or bottom edge -
                    a fax header, a records-release line - never counts). Its words say it IS a picture of a page where
                    its body shows under STAMP_CHARS characters (a stamp-sized scrap at most); with more body text they
                    say it MAY be one (the second refutation, D983: an e-signature or index line typed on a scan has the
                    facts of a typed page's last lines on a letterhead picture, and the safe side of that tie is a soft
                    warning on both, never an all-clear on the scan) - as they do where only see-through images cover
                    the page and its body shows DRAWN_CHARS characters or more (a letter's soft-masked template). They
                    say its words cannot be searched, nor its quotes matched, only where its text layer holds no
                    character at all; with some text, hidden or shown, its words may be searchable (release 4.6's
                    repair round 2, R46C-4: PICTURE_TEXT_WORDS)
    drawn_text      under DRAWN_CHARS characters of text outside its edge bands, no covering picture, at least
                    DRAWN_PAINTS path paints (words drawn as outlines): the same "no machine-readable text" fact
    hidden_text     at least HIDDEN_CHARS hidden characters, and at least as many as its body shows - half of the page's
                    text outside its edge bands, so a header, a footer or a stamp never dilutes it - text in render mode
                    3 or 7 or shown at alpha 0, or painted before an opaque covering picture that hides it (a scanner's
                    text layer) - with or without a picture; a covered page whose hidden layer fails that half is judged
                    by the picture rule. Its words say what a match on the page means - a quote matched on it IS
                    matched to that hidden text only where it is nearly all of the page's text (under DRAWN_CHARS
                    shown, bands included); beside text that is shown, it MAY be (a citation can be the shown words)
                    - and never that a quote was matched: only the API's citation says that, on its line's note
                    (release 4.6, the clinical lens's R46-LENS-1)
    low_resolution  a picture or hidden_text page whose covering picture is under LOW_DPI at its placed size - the
                    highest figure of the images that make it up (a mixed-raster scan's text layer, not its background),
                    of its opaque images and stencil masks while it has one (never a see-through overlay's)
    sideways        the page as shown does not read upright: its text runs at 90, 180 or 270 degrees once /Rotate is
                    applied, or a picture page shows wider than it is tall. /Rotate is stored but never warns on its own
                    (a scanner sets it to turn a sideways scan upright, and the viewer honours it). Turned text in the
                    page's edge bands (EDGE_BAND: a header, a footer, a stamp up the margin) never counts - upright text
                    there does, for it reads upright -, and on a covered page turned text counts only past a stamp
                    (STAMP_CHARS). Its words are sure where its text runs turned (turned_text); a picture page that is
                    sideways only for being wider than tall - an upright landscape photo is too - says so as a
                    possibility (release 4.6, R46-LENS-6)
    form_fields     the page has form fields (widgets): a filled-in value can be drawn by the field's appearance with
                    no /V entry, so presence is the safe test
    xfa             the document is an XFA form (document-level)

A blank page gets nothing. A covering picture is images that each span at least COVER_SPAN of the page's width or
height and together cover at least COVER_AREA of its area: a picture of a page placed inside margins (an inset scan, a
scan pasted into a Word file inside its margins) counts, as do scan strips, while a photo grid and a logo never count.
On a page with no machine-readable text outside its edge bands (under DRAWN_CHARS characters, hidden or in its body: a
scrap such as a received stamp at most), images of any size covering BARE_AREA of it are one: a legal-size, A4 or
half-letter scan or a screenshot inside a page's margins, a scan written as tiles (the second refutation, D983) - no
typed page can be mistaken for such a page.

These page rules are heuristics with known gaps (the lead's D988), each of which reads "checked, no warnings": a scan
covering between BARE_AREA and COVER_AREA of a page (0.25 to 0.55) beside DRAWN_CHARS or more typed characters in its
body; a scan split into bands; a full-page scan beside a typed index block of PICTURE_CHARS or more characters; a scan
inside an annotation's appearance or a tiling pattern, which the visitor never walks. One precise, page-independent
rule covers them for a line with no citation at all: a code or diagnosis line whose quotes include none the API
located - the coding review's own quotes only - is noted on the page and in the API (line_note's NOTE_UNCITED),
whatever the check says and with no check at all. A scan with no text layer carries no citation (D967), so a line
quoted only from such a page a rule missed is noted all the same; a line with one citation is not, whatever its pages.
The PDF report already labels each uncited quote as quoted by the coding review, not matched to the file word for word
(REVIEW_QUOTE), so it prints nothing of the rule's note (the lead's D991: below).

UNCOVERED, a known limit no rule of this release notes (the lead's D995, from the final refutation): the API cites a
page's hidden text layer - a scanner's text behind its picture - as it cites the words a page shows, and a cited line
is noted only where every citation page is hidden_text. A layer hides_text misses - under HIDDEN_CHARS hidden
characters, or fewer than the page's body shows (under half of its text outside the edge bands) - leaves a line whose
quote was cited from it, words the page may not show, with no note; where the picture rules miss that page too (a
full-page scan beside a typed index block of PICTURE_CHARS or more characters, an inset scan on a typed page), it
takes no warning either, and a document of such pages reads "checked, no warnings". record() keeps no facts of a read
page it did not flag, so no reader can tell such a page afterwards: covering it needs a new VERSION (hidden counts kept
for every page, or a soft kind for any hidden layer), a later release's.

Where it runs (studio.jobs._page_check): in the worker, inside the coding stage, after the document is prepared and
before the specialty check and the coder, on the exact PDF the round sends (fable.document.Document.data) - in a bounded
child (studio.bounded, dates' limits) that takes turns with the date stage's own PDF reads (dates._TEXT_TURN). The web
never imports pypdf (tests/test_web_process.py). What is stored (CodingRound.page_facts, migration 0032) holds numbers,
booleans and fixed words only - never a word of the document, a name or a field value - with the warnings derived here
and VERSION. Every surface reads it through page_check and line_note, whose wording is built here once: the page, the
PDF report, the API and the console print it as given.

Three states, never two: None (no check for the round: a paste, a text file, a round not yet at its check, a round
coded by release 4.4); NOT_CHECKED, with why (the file could not be read, in time or at all - or the record was made by
another release, whose rules differ, so its kinds are never shown as this one's: the second refutation, D983); CHECKED
or PARTLY_CHECKED
(some pages unread, or past MAX_PAGES), whose warnings may be empty. The API keeps None as it is (document.page_check
null), so a round release 4.4 coded reads byte for byte as it did but for its uncited lines' notes (D988, below); the
document page tells it apart all the same (the page-warnings refutation, D976): a coded PDF or Word document whose round
shown has no check gets CODED_BEFORE_WORDS in its Pages to check panel and its review dialog, never the look of a check
that found nothing. The PDF report prints nothing of the check - a report of such a round is the report release 4.4
made, so no stored report goes stale, nor is charged again, at the install - and a round whose check could not be
stored at all (a database failure, logged) reads the same way.

The per-line rule (D988) needs no check, so it reads every round alike - a paste, a text file and a round release 4.4
coded included: each uncited line's page_note is NOTE_UNCITED (merged with the page's words where a check ran and they
apply), on the page and in the API. The PDF report prints no line note's sentence (D983), the rule's included (the
lead's D991): it labels every uncited quote REVIEW_QUOTE already ("Quoted by the coding review, not matched to the
file word for word": studio.physician_report), so the sentence would only say it again. What a report prints of a line's
note is its quotes' short words (quote_words), from the kinds and pages a page rule named - a merged note's as before
the rule, never the rule's clause - and the per-line rule's note alone (kinds [], no page) prints nothing at all
(reported), so the report's mark (report_mark) never names it. So the one change a round release 4.4 coded shows at the
install is that note, on the page and in the API: its cited lines' page_note stays null, its page_check null, and its
PDF report - the stored one and one made now alike - prints nothing of either, so none is made again for them. (Release
4.6 rewords REVIEW_QUOTE itself, so a stored PDF with an uncited quote is made again once for those words - the
report's state marks them apart, studio.customer.quote_mark - never for a note: R46-LENS-7.)

Release 4.7 (the owner's D1071; R47-3, R47-6): "never by a model" stays true of everything above - the facts, the kinds,
the warnings. The quote check (studio.quotecheck) is a separate, named result: a second reading of the page image, by
Fable, of the quotes of a line reads_again names, kept in the line's stored row and never in page_facts. Its words are
built here too (READ_WORDS and the notes below reads_again), and none calls it a match with the file.

Release 5.1 (the lead's R51-1): "a scan carries no citation" (D967) holds only for a scan with no text at all. A fax
line at a scan's edge, or a scrap stamped on it, is text the file holds, so the API can cite it - and nothing else there:
on a 3-page scan with one such line, every citation of every code was that line. So a citation on a page with no
machine-readable text outside its edge bands (bare_pages) is not the document's words for a line:
studio.customer.citations_index leaves it out of its line, and a line with no other citation is an uncited one everywhere
above. A picture page with DRAWN_CHARS characters or more in its body keeps its citations: the facts cannot tell a typed
note printed over a letterhead picture, or a photo page's typed captions, whose words the API rightly cites, from a scan
with a line typed on it (an e-signature) - so on such a scan a line cited from that line stays a cited one, a known limit;
the page's own warning stands.
"""
from __future__ import annotations

import hashlib
import io
import json
import logging
import math
import re
import time
from typing import NamedTuple, Optional

from . import dates  # Django-free at import: its limits and its PDF turn (the date stage's own reads)

log = logging.getLogger(__name__)

VERSION = 'cptstudio-page-check@3'  # @2: the repair of D976's refutation; @3: of its second refutation (D983) - what
# the facts measure changed both times. A new VERSION reads every record of this one as not checked (readable), so a scan
# coded since release 5.1 would show its fax line as its quote again, with no note (R51-1): bare_pages must go on reading
# this version's records
VERSION_PREFIX = 'cptstudio-page-check@'

# --- the thresholds: calibrated on the synthetic corpus (tests/test_pagecheck_facts.py) and frozen
# (tests/test_pagecheck_rules.py pins them) --------------------------------------------------------------------------
COVER_SPAN = 0.7  # an image counts toward a covering picture when it spans this much of the page's width or height
COVER_AREA = 0.55  # and the counted images together cover this much of the page's area (a Letter scan inside Word's
# 1-inch margins covers 0.626, inside 0.75 in 0.711; a photo grid's photos span 0.42 x 0.38 each and never count)
BARE_AREA = 0.25  # on a page with no machine-readable text outside its edge bands (under DRAWN_CHARS characters,
# hidden or in its body), images of any size that cover this much of it are a covering picture (the second refutation,
# D983: a legal-size or A4 scan, a phone screenshot, a half-letter scan placed inside a Letter page's margins cover
# 0.49-0.53; a Letter scan pasted inside Word's 2-inch margins 0.30; a scan written as tiles, no tile spanning it, 1.0)
PICTURE_CHARS = 200  # a picture page has fewer characters of text than this outside its edge bands
HIDDEN_CHARS = 50  # a hidden_text page has at least this many hidden characters, and as many as its body shows
DRAWN_CHARS = 20  # a drawn_text page has fewer characters than this outside its edge bands...
DRAWN_PAINTS = 1000  # ...and at least this many path paints, with no covering picture
LOW_DPI = 150  # the covering picture's lower dpi figure, at its placed size
TURN_CHARS = 20  # text counted at a right angle to upright reads sideways when there is this much of it, and more
STAMP_CHARS = 50  # a covered page's body shows fewer characters than this to be surely a picture (more: it may be one),
# and turned text on it this many or more to read sideways: a stamp or a scrap of words is not body text, nor the page's
# reading direction
EDGE_BAND = 0.08  # text within this share of the page's height of its top or bottom edge (of its width of its left or
# right edge, for text running up or down the page) is a header, a footer or a margin stamp, not body text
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
# not a check's error but a reader's: a record another release made (another VERSION) - its facts and kinds were
# measured and judged by other rules, so no surface shows it as this release's check (the second refutation, D983)
OTHER_RELEASE = 'other_release'

# --- the bounds of what is stored ------------------------------------------------------------------------------------
MAX_COUNT = 10 ** 9  # a count stored is at most this
MAX_DPI = 100_000.0
ROTATIONS = (0, 90, 180, 270)  # a page's /Rotate as stored: a quarter turn clockwise, normalized by the child
SHA256 = re.compile(r'[0-9a-f]{64}')

# --- the words (built here once; every surface prints them as given) -------------------------------------------------
# Release 4.6 (R46-6; the owner's D1070 and D1071, the lead's D1078): every sentence short and plain - "a scan or
# photo of a page" for a picture page, "its words are an image" for drawn text; "matched to the file" said only of what
# the API cited (a citation: here, of a hidden text layer) or could not cite (every other quote), never of a reading of
# a page; every action ("compare ... before approving") and every placeholder kept, so the code that assembles them is
# release 4.5's. The repair round (the clinical lens's R46-LENS-1): a page's sentence never says a quote WAS matched -
# a hidden-text page's says what a match on it would mean - and a line's note says its quotes were matched only where
# the API cited them, and never that they could not be (an uncited line's: they were not matched to the file word for
# word). R46-LENS-6: nothing measures blur, so no sentence says so; a picture page sideways only for being wider than
# tall is said to be so as a possibility. The PDF report prints the panel's sentences and the short words below
# (studio.physician_report), so a report whose page check printed something is made again on its next request
# (report_mark); a line note's sentence is never printed, nor marked.
# a warning's sentence: (one page, several pages); {pages} is "Page 2" or "Pages 2, 5 and 7–9"
WARNING_WORDS = {
    PICTURE: ('{pages} is a scan or photo of a page, so its words cannot be searched. Quotes from it cannot be matched '
              'to the file word for word: compare them with the page before approving.',
              '{pages} are scans or photos of pages, so their words cannot be searched. Quotes from them cannot be '
              'matched to the file word for word: compare them with the pages before approving.'),
    DRAWN_TEXT: ('{pages} looks like typed text, but its words are an image that cannot be searched. Quotes from it '
                 'cannot be matched to the file word for word: compare them with the page before approving.',
                 '{pages} look like typed text, but their words are an image that cannot be searched. Quotes from them '
                 'cannot be matched to the file word for word: compare them with the pages before approving.'),
    LOW_RESOLUTION: ('{pages} is a low-resolution image. Small print on it may be misread: check numbers and codes '
                     'from it against the page.',
                     '{pages} are low-resolution images. Small print on them may be misread: check numbers and codes '
                     'from them against the pages.'),
    SIDEWAYS: ('{pages} is turned sideways or upside down. Check codes from it against the page.',
               '{pages} are turned sideways or upside down. Check codes from them against the pages.'),
    FORM_FIELDS: ('{pages} has fill-in boxes. Words typed into them may not be matched to the file: compare quotes '
                  'from it with the page before approving.',
                  '{pages} have fill-in boxes. Words typed into them may not be matched to the file: compare quotes '
                  'from them with the pages before approving.'),
}
# sideways has a second, hedged sentence (R46-LENS-6): for a picture page flagged only for being wider than it is tall,
# with no turned text on it (turned_text) - the sure one is for text that runs turned
SIDEWAYS_WIDE_WORDS = (
    '{pages} is wider than it is tall: if it is turned sideways, check codes from it against the page.',
    '{pages} are wider than they are tall: if they are turned sideways, check codes from them against the pages.')
# picture has a second, soft sentence: for a page that may be a picture of a page - its body shows STAMP_CHARS
# characters or more (the second refutation, D983)
PICTURE_MAYBE_WORDS = (
    '{pages} may be a scan or photo of a page. Quotes from it may not be matched to the file word for word: compare '
    'them with the page before approving.',
    '{pages} may be scans or photos of pages. Quotes from them may not be matched to the file word for word: compare '
    'them with the pages before approving.')
# ...and the sure one says its words "cannot be searched" and its quotes "cannot be matched" only where the page's text
# layer holds no character at all (its facts' chars: release 4.6's repair round 2, the re-attack's R46C-4 - a scan's
# small hidden layer that hides_text does not count, a fax header's line, a typed stamp can be searched, and a quote from
# them cited); a picture page with some text, hidden or shown, says so as a possibility - as does one whose facts are
# not kept, for it is not known to hold none
PICTURE_TEXT_WORDS = (
    '{pages} is a scan or photo of a page. Some of its words may be searchable, but quotes from it may not be matched '
    'to the file word for word: compare them with the page before approving.',
    '{pages} are scans or photos of pages. Some of their words may be searchable, but quotes from them may not be '
    'matched to the file word for word: compare them with the pages before approving.')
# hidden_text has two sentences: for pages under a covering picture (a scanner's text layer), and for the others
HIDDEN_PICTURE_WORDS = (
    '{pages} is a scan or photo of a page with hidden text behind it, usually added by the scanner. A quote matched '
    'on it was matched to that hidden text, not to what the page shows: compare quotes from it with the page before '
    'approving.',
    '{pages} are scans or photos of pages with hidden text behind them, usually added by the scanner. A quote matched '
    'on them was matched to that hidden text, not to what the pages show: compare quotes from them with the pages '
    'before approving.')
HIDDEN_ONLY_WORDS = (
    '{pages} has text that the page does not show. A quote matched on it was matched to that hidden text, not to what '
    'the page shows: compare quotes from it with the page before approving.',
    '{pages} have text that the pages do not show. A quote matched on them was matched to that hidden text, not to '
    'what the pages show: compare quotes from them with the pages before approving.')
# ...and, where the page also shows text (at least DRAWN_CHARS characters), a hedged pair of each: a citation from it may
# be the shown words (refutation D976)
HIDDEN_PICTURE_SHOWN_WORDS = (
    '{pages} is a scan or photo of a page with hidden text behind it, usually added by the scanner, beside some text '
    'it shows. A quote matched on it may have been matched to that hidden text rather than to what the page shows: '
    'compare quotes from it with the page before approving.',
    '{pages} are scans or photos of pages with hidden text behind them, usually added by the scanner, beside some text '
    'they show. A quote matched on them may have been matched to that hidden text rather than to what the pages '
    'show: compare quotes from them with the pages before approving.')
HIDDEN_SHOWN_WORDS = (
    '{pages} has text that the page does not show, beside text that it does. A quote matched on it may have been '
    'matched to that hidden text rather than to what the page shows: compare quotes from it with the page before '
    'approving.',
    '{pages} have text that the pages do not show, beside text that they do. A quote matched on them may have been '
    'matched to that hidden text rather than to what the pages show: compare quotes from them with the pages before '
    'approving.')
XFA_WORDS = ('This file is a fill-in PDF form of a kind this page cannot fully show (an XFA form): words typed into it '
             'may not appear here or be matched to the file. Compare the quotes with the document before approving.')
NOT_CHECKED_WORDS = ('CPT Studio could not look at these pages for scans or hidden text ({why}). Compare the quotes '
                     'with the document before approving.')
NOT_CHECKED_WHY = {TIME: 'the file took too long to read', BUSY: 'the page check was busy',
                   MEMORY: 'the file is too large', ENCRYPTED: 'the file is password-protected'}
# a record another release made: "another version", never "an earlier" one - a later release's record, read after a
# switch-back, is another version's too (readable: any other VERSION reads as not checked)
NOT_CHECKED_WHY[OTHER_RELEASE] = 'another version looked at them, by other rules'
NOT_CHECKED_WHY_ELSE = 'the file could not be read'
UNCHECKED_WORDS = ('{pages} could not be looked at for scans or hidden text.',) * 2  # one form for both numbers
# what the document page says of a coded PDF or Word document whose round shown has no check (its own copy, CODED_BEFORE
# in static/studio/app.js, is pinned to this one: tests/test_pagecheck_customer.py)
CODED_BEFORE_WORDS = ('This document was coded before CPT Studio looked at pages for scans and hidden text. Compare '
                      'the quotes with the document before approving.')
# a line's note: each of its pages named once, by the first of its kinds in this order (one page, several pages)
NOTE_SEGMENTS = {
    PICTURE: ('{pages}, a scan or photo of a page,', '{pages}, scans or photos of pages,'),
    'picture_maybe': ('{pages}, which may be a scan or photo of a page,',
                      '{pages}, which may be scans or photos of pages,'),
    DRAWN_TEXT: ('{pages}, whose words are an image,', '{pages}, whose words are an image,'),
    'hidden_picture': ('{pages}, a scan or photo of a page with hidden text behind it,',
                       '{pages}, scans or photos of pages with hidden text behind them,'),
    HIDDEN_TEXT: ('{pages}, which has text the page does not show,', '{pages}, which have text the pages do not show,'),
    FORM_FIELDS: ('{pages}, which has fill-in boxes,', '{pages}, which have fill-in boxes,'),
}
# the per-line rule (the lead's D988): a line whose quotes include none the API located - no citation at all, the coding
# review's own quotes only - was matched to nothing, whatever its pages say, so it is noted with or without a page check
# (a paste, a text file, a round release 4.4 coded, a check that did not run). It is page-independent, so it covers what
# the page rules cannot see for a line with no citation at all (their known gaps: the module docstring) - never a line
# with one: a quote the API cited from a hidden text layer hides_text misses is noted on no line (UNCOVERED: the module
# docstring). Its words say what is known and no more (the lead's D995): the coding service attached no citation to
# the line, so its quotes were not matched to the file word for word - nothing here searches the file for a quote, so
# no note says one was "not found" in it - and the quotes' pages are the coding review's own, so the rule's note alone
# sends the member to the document, never to a page. Where an uncited line's pages are flagged too, the one note says
# both (NOTE_UNCHECKED, NOTE_POSSIBLE), "matched to the file word for word" once; {page} is 'pages' when the quotes name
# more than one. NOTE_POSSIBLE keeps its fixed opening, which possible() reads and no other sentence begins with
# (tests/test_pagecheck_rules.py). These sentences are the page's and the API's: no report prints a line note's sentence
# (D983), and the rule's note alone prints nothing at all (reported; the lead's D991: REVIEW_QUOTE says it already)
NOTE_UNCITED = ('The quotes for this {noun} were not matched to the file word for word. Compare them with the document '
                'before approving.')
NOTE_UNCHECKED = ('The quotes for this {noun} come from {segments} and were not matched to the file word for word. '
                  'Compare them with the {page} before approving.')
NOTE_HIDDEN = ('The quotes for this {noun} were matched to hidden text on {pages}, not to what the {page} {shows}. '
               'Compare them with the {page} before approving.')
NOTE_HIDDEN_MAYBE = ('The quotes for this {noun} may have been matched to hidden text on {pages} rather than to what '
                     'the {page} {shows}. Compare them with the {page} before approving.')  # a page shows text too
NOTE_POSSIBLE = ('Not every quote for this {noun} names a page of this file, and the quotes were not matched to the '
                 'file word for word; {segments} may be where they come from. Compare them with {that} before '
                 'approving.')
NOUNS = ('code', 'diagnosis')
# the short words a report appends to a noted quote's locator (studio.physician_report), from the quote's OWN page as
# its line's note describes that page (refutation D976: one set of words for the whole line called a typed form page a
# picture, and an uncited quote "checked"): an uncited line's quote by its page's first NOTE_KINDS kind - never "matched
# to" anything, for the API cited none of them; QUOTE_SHORT_MAYBE for a page that may be a picture -, a cited line's by
# whether its page shows text too, and a quote naming no page of the file by NOTE_SHORT_POSSIBLE
QUOTE_SHORT = {PICTURE: 'not matched: scan or photo of a page', DRAWN_TEXT: 'not matched: words are an image',
               HIDDEN_TEXT: 'not matched: page with hidden text', FORM_FIELDS: 'not matched: fill-in boxes'}
QUOTE_SHORT_MAYBE = 'not matched: may be a scan or photo'
CITED_SHORT, CITED_SHORT_MAYBE = 'matched to hidden text', 'may be matched to hidden text'
NOTE_SHORT_POSSIBLE = 'not matched: page not named'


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
            'widgets': count(raw.get('widgets')), 'body': count(raw.get('body')),
            'images': number(raw.get('images'), 1.0, 3),  # None where not measured (a page with text: bare())
            'solid': _solid(raw)}


def _solid(raw: dict) -> float:
    """A page's cover by its pictures that are not see-through, as stored: never over its cover, and its cover where an
    entry has none (a record made before it was measured holds no see-through picture apart)."""
    cover = number(raw.get('cover'), 1.0, 3) or 0.0
    solid = number(raw.get('solid'), 1.0, 3)
    return cover if solid is None else min(solid, cover)


# --- the rules ---------------------------------------------------------------------------------------------------------

def covered(facts: dict) -> bool:
    """Whether a page's covering picture covers it: COVER_AREA of its area from images spanning COVER_SPAN - or, on a
    page with no machine-readable text outside its edge bands (bare), BARE_AREA from images of any size (its images
    share, which is never under its cover)."""
    if facts['cover'] >= COVER_AREA:
        return True
    images = facts['images'] if facts.get('images') is not None else facts['cover']
    return bare(facts) and images >= BARE_AREA


def bare(facts: dict) -> bool:
    """Whether a page has no machine-readable text outside its edge bands: under DRAWN_CHARS characters hidden or shown
    in its body - a header or a footer band, a received stamp or a scrap at most, the drawn_text rule's "no
    machine-readable text" - where the area a picture needs to cover is BARE_AREA, for no typed page can be mistaken for
    it (the second refutation, D983: the lead's "no characters" widened to a stamp, the safe side, since a legal-size
    scan pasted into a Word file with "RECEIVED 12/01/2026" typed on it was still "checked, no warnings")."""
    return inner(facts) < DRAWN_CHARS


def inner(facts: dict) -> int:
    """A page's text outside its edge bands: its hidden text and what its body shows - never a header, a footer or a
    margin stamp, which neither PICTURE_CHARS nor DRAWN_CHARS counts (the second refutation, D983)."""
    return facts['hidden'] + facts['body']


def hides_text(facts: dict) -> bool:
    """hidden_text's rule: at least HIDDEN_CHARS hidden characters, and at least as many as the page's body shows -
    half of its text outside the edge bands, so a header, a footer or a stamp never dilutes it (D983: a scan's sparse
    text layer beside a records-release header and footer was half of nothing and no warning) - while a typed page with
    a small hidden layer (a recognised insurance card's three lines over its picture) is not one, and its cited lines
    are not said to be checked against hidden text (refutation D976). A layer it misses leaves a line cited from it
    with no note: UNCOVERED (the module docstring; the lead's D995)."""
    return facts['hidden'] >= HIDDEN_CHARS and facts['hidden'] >= facts['body']


def picture_sure(facts: dict) -> bool:
    """Whether a picture page IS a picture of a page - its body shows under STAMP_CHARS characters (a stamp, a scrap),
    under a covering picture of images that are not see-through, or no body text at all (under DRAWN_CHARS) beside a
    see-through one - rather than one it MAY be (its words hedge: D983). A see-through picture alone - a letter's
    template background saved with a soft mask - makes a page beside body text a page that may be a picture, never one
    that is (the second refutation's LOW), and never nothing: a picture of a page saved with an alpha channel is
    see-through too, and a typed stamp on it is not body text (D983's principle)."""
    see_through = facts['solid'] < COVER_AREA <= facts['cover'] and facts['body'] >= DRAWN_CHARS
    return facts['body'] < STAMP_CHARS and not see_through


def all_hidden(facts: dict) -> bool:
    """Whether a page's hidden text is nearly all of its text (it shows under DRAWN_CHARS characters): a quote matched on
    it IS matched to the hidden text; beside text it shows, it only MAY be."""
    return facts['chars'] - facts['hidden'] < DRAWN_CHARS


def reads_sideways(facts: dict, picture: bool) -> bool:
    """Rule A5: the page as shown does not read upright - most of its text counted at a right angle runs at 90, 180 or
    270 degrees once /Rotate is applied (at least TURN_CHARS of it - STAMP_CHARS on a covered page, where a turned stamp
    is not the page's direction - on a page whose text pypdf reads, at least TURN_CHARS characters: codes shown in a
    font no reader can map count nothing; turned text in the edge bands is never counted), or it is surely a picture
    page (``picture``) shown wider than tall."""
    return turned_text(facts) or (picture and facts['wide'])


def turned_text(facts: dict) -> bool:
    """reads_sideways' first half: the page's own text says it does not read upright (its words are sure, SIDEWAYS's;
    a page sideways only for being a picture wider than tall takes SIDEWAYS_WIDE_WORDS - R46-LENS-6)."""
    upright, turned = facts['turn'][0], sum(facts['turn'][1:])
    least = STAMP_CHARS if covered(facts) else TURN_CHARS  # on a covered page, a turned stamp is not its direction
    return turned >= least and turned > upright and facts['chars'] >= TURN_CHARS


def page_kinds(facts: dict) -> list:
    """The kinds of one read page's facts (an ``entry``), in KINDS order."""
    if not facts.get('read'):
        return []
    cover = covered(facts)
    hidden = hides_text(facts)
    # a covered page whose hidden layer fails hides_text's half is judged here too: its text outside the bands counts
    picture = cover and not hidden and inner(facts) < PICTURE_CHARS
    drawn = not cover and inner(facts) < DRAWN_CHARS and facts['paints'] >= DRAWN_PAINTS
    low = (picture or hidden) and cover and facts['dpi'] is not None and facts['dpi'] < LOW_DPI
    sideways = reads_sideways(facts, picture and picture_sure(facts))
    return [kind for kind, on in ((PICTURE, picture), (DRAWN_TEXT, drawn), (HIDDEN_TEXT, hidden), (LOW_RESOLUTION, low),
                                  (SIDEWAYS, sideways), (FORM_FIELDS, facts['widgets'] > 0)) if on]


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
        if facts is None or facts['n'] in seen or facts['n'] > min(pages, MAX_PAGES):
            continue
        seen.add(facts['n'])
        kinds = page_kinds(facts)
        for kind in kinds:
            flagged.setdefault(kind, []).append(facts['n'])
        if kinds or not facts['read']:
            kept.append({**facts, 'kinds': kinds})
    # the parse looks at pages 1, 2, ... in order: a page an answer skips before the last it names was not read, so the
    # readers' arithmetic (the pages read and unread are the first ones; the rest were never looked at) always holds
    for missing in sorted(set(range(1, max(seen, default=0) + 1)) - seen):
        seen.add(missing)
        kept.append({**entry({'n': missing, 'read': False}), 'kinds': []})
    kept.sort(key=lambda item: item['n'])
    checked = len(seen) - sum(1 for item in kept if not item['read'])
    if not checked:  # not one page could be read, or none was found: the file was not checked, in time or at all
        return {**base, 'ok': False, 'error': TIME if raw.get('late') is True else UNREADABLE, 'pages': pages,
                'checked': 0, 'form': {'fields': 0, 'xfa': False}, 'warnings': [], 'page': []}
    form = {'fields': count(raw.get('fields')), 'xfa': raw.get('xfa') is True}
    warnings = [{'kind': kind, 'pages': sorted(flagged[kind])} for kind in PAGE_KINDS if kind in flagged]
    if form['xfa']:
        warnings.append({'kind': XFA, 'pages': []})
    return {**base, 'ok': True, 'error': None, 'pages': pages, 'checked': checked, 'form': form,
            'warnings': warnings, 'page': kept}


def current(stored, pdf_sha256) -> bool:
    """Whether ``stored`` (a round's page_facts) was made by this VERSION for the PDF of ``pdf_sha256`` and can stand -
    a check that ran, or one whose error is the file's own (LASTING_ERRORS): the coding stage checks no page again.
    Release 5.1 (R51-6): a check that left out a page it could have read - unread, or not reached in time - stands no
    longer, for a line may wait because of it: the next pass looks again (bounded, and the look sends nothing; pages it
    adds are read again with the others, though a pass that stopped had already asked about those)."""
    if not (isinstance(stored, dict) and stored.get('version') == VERSION and isinstance(pdf_sha256, str)
            and stored.get('pdf_sha256') == pdf_sha256):
        return False
    if stored.get('ok') is not True:
        return stored.get('error') in LASTING_ERRORS
    return ran(stored, pdf_sha256) is not None and count(stored['checked']) >= min(count(stored['pages']), MAX_PAGES)


def _looked(stored) -> bool:
    """Whether a record's counts are those of a check that ran: a page read at least, and no more than the file has.
    Release 5.0 wrote a check of no page for a file in which it found none, and called it one that ran."""
    return 0 < count(stored.get('checked')) <= count(stored.get('pages'))


def ran(stored, pdf_sha256) -> Optional[dict]:
    """``stored`` when it is this VERSION's record of a check that ran on the PDF of ``pdf_sha256`` and read a page of it
    at least, every page or not; else None."""
    same = isinstance(stored, dict) and stored.get('version') == VERSION and stored.get('pdf_sha256') == pdf_sha256
    if not same or stored.get('ok') is not True:
        return None
    return stored if _looked(stored) else None


def fuller(found, kept) -> Optional[dict]:
    """Of two records of one PDF by this VERSION, ``kept`` (ran's, or None) where it read more pages than ``found``, else
    ``found`` (``kept`` where that is None): a second look that a busy moment cut short never undoes the first."""
    if found is None or kept is None:
        return kept if found is None else found
    return kept if count(kept.get('checked')) > count(found.get('checked')) else found


# --- reading a stored record (every surface reads through these) -----------------------------------------------------

def readable(stored) -> Optional[dict]:
    """``stored`` (a round's page_facts) as the readers use it, or None when there is no check to read (None, or not a
    record this module made): {ok, error, pages, checked, form, warnings: {kind: [pages]}, page: {n: entry with its
    kinds}, unread: [pages], beyond: (first, last) or None}. A kind it does not know is left out. A record of another
    VERSION reads as not checked (OTHER_RELEASE): the coding stage never reuses one (current), and no surface shows its
    kinds - an earlier release's rules called an inset scan "checked, no warnings" (D983). So does a check of no page
    (_looked), as one that failed."""
    if not isinstance(stored, dict) or not isinstance(stored.get('version'), str):
        return None
    if not stored['version'].startswith(VERSION_PREFIX) or not isinstance(stored.get('ok'), bool):
        return None
    pages = count(stored.get('pages')) if stored.get('pages') is not None else None
    if not stored['ok'] or stored['version'] != VERSION or not _looked(stored):
        error = OTHER_RELEASE if stored['version'] != VERSION else (
            stored.get('error') if stored.get('error') in ERRORS else FAILED)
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
    page under a covering picture from one without, a page that is a picture of a page from one that may be - and one
    whose text layer holds no character from one with some (R46C-4) - and a sideways page whose text runs turned from
    one only wider than tall)."""
    if kind == XFA:
        return XFA_WORDS
    if kind == PICTURE:  # R46C-4: the sure words only where the page holds no text at all - its facts say so
        maybe = [n for n in pages if facts.get(n) is not None and not picture_sure(facts[n])]
        textless = [n for n in pages if n not in maybe and facts.get(n) is not None and facts[n]['chars'] == 0]
        some = [n for n in pages if n not in maybe and n not in textless]
        return ' '.join(_sentence(words, group) for words, group in ((WARNING_WORDS[PICTURE], textless),
                                                                     (PICTURE_TEXT_WORDS, some),
                                                                     (PICTURE_MAYBE_WORDS, maybe)) if group)
    if kind == HIDDEN_TEXT:
        groups: dict = {}
        for n in pages:  # under a covering picture or not; nearly all of the page's text hidden or not
            known = facts.get(n)
            under, total = known is not None and covered(known), known is None or all_hidden(known)
            groups.setdefault((under, total), []).append(n)
        order = (((True, True), HIDDEN_PICTURE_WORDS), ((True, False), HIDDEN_PICTURE_SHOWN_WORDS),
                 ((False, True), HIDDEN_ONLY_WORDS), ((False, False), HIDDEN_SHOWN_WORDS))
        return ' '.join(_sentence(words, groups[key]) for key, words in order if key in groups)
    if kind == SIDEWAYS:  # R46-LENS-6: sure where its text runs turned, a possibility where it is only wide
        sure = [n for n in pages if facts.get(n) is None or turned_text(facts[n])]
        wide = [n for n in pages if facts.get(n) is not None and not turned_text(facts[n])]
        return ' '.join(_sentence(words, group) for words, group in ((WARNING_WORDS[SIDEWAYS], sure),
                                                                     (SIDEWAYS_WIDE_WORDS, wide)) if group)
    return _sentence(WARNING_WORDS[kind], pages)


def line_note(stored, quotes, cited: bool, noun: str = 'code') -> Optional[dict]:
    """The note on one code or diagnosis line (rule C4, and the lead's D988), or None: {kinds, pages, text}. ``stored``:
    the round's page_facts - None when it has none (a paste, a text file, a round release 4.4 coded); ``quotes``: the
    line's quotes as the page shows them (customer.quotes: [{text, page}]); ``cited``: whether they are the API's
    citations (customer.cited: at least one citation); ``noun``: 'code' or 'diagnosis'.

    - A cited line: when every citation page has hidden text (its quotes were matched to text the page does not
      show). Citation pages are the API's own, so they are reliable. Never otherwise, and never without a check - so a
      quote cited from a hidden layer hides_text misses is noted on no line (UNCOVERED: the module docstring, D995).
    - An uncited line (its quotes are the coding review's own, none the API located, and their pages too) is always
      noted, whatever the check and with none (D988): NOTE_UNCITED - {kinds: [], pages: []}: the note names no page.
      Where a check ran and its pages say more, the one note says both, "matched to the file word for word" once:
      - every quote page is a page of the file flagged picture, drawn_text, hidden_text or form_fields: NOTE_UNCHECKED,
        its kinds and those pages;
      - a quote names no page, or no page of the file, while the file has pages with no machine-readable text:
        NOTE_POSSIBLE, those pages named as where its quotes may come from.

    low_resolution and sideways never make a note on their own. A line with no quote has none."""
    if not isinstance(quotes, (list, tuple)) or not quotes:
        return None
    noun = noun if noun in NOUNS else NOUNS[0]
    found = readable(stored)
    checked = found is not None and found['ok']
    kinds_of = {n: set(facts['kinds']) for n, facts in found['page'].items()} if checked else {}
    numbers = [item.get('page') if isinstance(item, dict) else None for item in quotes]
    pages = sorted({n for n in numbers if _page_number(n) is not None})
    if cited:
        if not checked or any(_page_number(n) is None or HIDDEN_TEXT not in kinds_of.get(n, ()) for n in numbers):
            return None
        many = len(pages) > 1
        words = NOTE_HIDDEN if all(all_hidden(found['page'][n]) for n in pages) else NOTE_HIDDEN_MAYBE
        return {'kinds': [HIDDEN_TEXT], 'pages': pages,
                'text': words.format(noun=noun, pages=_pages_named(_runs(pages), many, capital=False),
                                     page='pages' if many else 'page', shows='show' if many else 'shows')}
    if checked and all(_page_number(n) is not None and n <= found['pages'] for n in numbers):
        if all(kinds_of.get(n, set()) & set(NOTE_KINDS) for n in pages):
            kinds = [kind for kind in NOTE_KINDS if any(kind in kinds_of[n] for n in pages)]
            return {'kinds': kinds, 'pages': pages,
                    'text': NOTE_UNCHECKED.format(noun=noun, segments=_segments(pages, kinds_of, found['page']),
                                                  page='pages' if len(pages) > 1 else 'page')}
    elif checked:
        blank = sorted(n for n, kinds in kinds_of.items() if kinds & set(NO_TEXT_KINDS))
        if blank:
            return {'kinds': [kind for kind in NO_TEXT_KINDS if any(kind in kinds_of[n] for n in blank)],
                    'pages': blank,
                    'text': NOTE_POSSIBLE.format(noun=noun, segments=_segments(blank, kinds_of, found['page']),
                                                 that='those pages' if len(blank) > 1 else 'that page')}
    return {'kinds': [], 'pages': [], 'text': NOTE_UNCITED.format(noun=noun)}


def possible(note) -> bool:
    """Whether ``note`` (line_note's) names the pages with no text as where a line's quotes may come from - its quotes
    name no page of the file - rather than the pages they name."""
    return (isinstance(note, dict) and isinstance(note.get('text'), str)
            and note['text'].startswith(NOTE_POSSIBLE.split('{', 1)[0]))


def reported(note) -> bool:
    """Whether a report prints anything of ``note`` (line_note's): a note a page rule made - it names its kinds and the
    pages they are on, and its quotes take those pages' short words (quote_words) - never the per-line rule's note alone
    on an uncited line (D988: kinds [], pages []), which names no page and whose sentence would only say again what the
    report says on each of its quotes (studio.physician_report.REVIEW_QUOTE: "Quoted by the coding review, not matched
    to the file word for word"): the page and the API show it, a report never (the lead's D991). No report prints
    any line note's sentence (D983); a merged note prints its quotes' short words, never the rule's clause."""
    return isinstance(note, dict) and isinstance(note.get('kinds'), list) and bool(note['kinds'])


def quote_words(stored, note, cited: bool) -> dict:
    """The short words a report appends to the locator of each quote of a line with ``note`` (line_note's of the line,
    made from ``stored`` with ``cited``), as {page: words}: for each page the note names, the words of that page as the
    note describes it - an uncited line's by the page's first NOTE_KINDS kind (QUOTE_SHORT: never "checked";
    QUOTE_SHORT_MAYBE for a page that may be a picture), a cited line's CITED_SHORT, or CITED_SHORT_MAYBE where the page
    also shows text (all_hidden) - and {None:
    NOTE_SHORT_POSSIBLE} for a note naming where quotes that name no page of the file may come from (possible). {} for
    no note, and for an uncited line's NOTE_UNCITED alone, which names no page - a report prints nothing of it
    (reported; the lead's D991). A report and the page never disagree: both are made here, from the same record and the
    same note."""
    found = readable(stored)
    if found is None or not found['ok'] or not isinstance(note, dict) or not isinstance(note.get('pages'), list):
        return {}
    if possible(note):
        return {None: NOTE_SHORT_POSSIBLE}
    words = {}
    for n in note['pages']:
        facts = found['page'].get(n)
        if facts is None:
            continue
        if cited:
            words[n] = CITED_SHORT if all_hidden(facts) else CITED_SHORT_MAYBE
        else:
            first = next((kind for kind in NOTE_KINDS if kind in facts['kinds']), None)
            if first is not None:
                words[n] = QUOTE_SHORT_MAYBE if first == PICTURE and not picture_sure(facts) else QUOTE_SHORT[first]
    return words


def quote_noted(note, page, pages) -> bool:
    """Whether a quote on ``page`` (an int, or None) of a line with ``note`` carries short words in a report: a quote
    on one of the pages the note names - or, for a note naming where quotes may come from (possible), a quote that names
    no page of the file of ``pages`` pages (None when not known)."""
    if not isinstance(note, dict) or not isinstance(note.get('pages'), list):
        return False
    if possible(note):
        return _page_number(page) is None or (isinstance(pages, int) and page > pages)
    return page in note['pages']


def quote_short(note, words, page, pages) -> Optional[str]:
    """The short words a report appends to the locator of a quote on ``page`` of a line with ``note`` and ``words``
    (quote_words'), or None when the quote is not one the note covers (quote_noted)."""
    if not quote_noted(note, page, pages) or not isinstance(words, dict):
        return None
    return words.get(None) if possible(note) else words.get(page)


def prints(check) -> bool:
    """Whether a report prints something of a page check (page_check's): a check that did not run, or did not read
    every page, or found something - never no check, nor a check of every page that found nothing."""
    return isinstance(check, dict) and (check.get('state') != CHECKED or bool(check.get('warnings')))


def report_mark(stored, lines=None) -> Optional[str]:
    """What a report's state records of the round's page check (studio.customer.report_state, D-X-84's rule): None when
    a report prints nothing of it (prints), so every other report's state is unchanged; else a digest of everything a
    report prints of it - the check's words and pages, and ``lines``: each noted line's quotes' short words and which
    quotes take them (studio.customer.page_lines; refutation D976: words that change, here or in a later release, make
    the report again) - so a report made without them (release 4.4's, after a switch-back) or with other words is made
    again. A line note's sentence is the page's alone, never printed by the PDF, and never in the digest (D983); nor is
    the per-line rule's note on an uncited line (D988), of which a report prints nothing (reported) - so a round with no
    check, or a check of every page that found nothing, is marked None whatever its lines, and a PDF release 4.4 stored
    of a round it coded is never made again, nor charged, for a note it never printed (the lead's D991). The words a
    report prints on an uncited quote itself are marked apart (studio.customer.quote_mark, release 4.6's R46-LENS-7)."""
    check = page_check(stored)
    if not prints(check):
        return None
    canonical = json.dumps({'check': check, 'lines': lines or {}}, sort_keys=True, ensure_ascii=False,
                           separators=(',', ':'))
    return 'pages-' + hashlib.sha256(canonical.encode('utf-8')).hexdigest()[:32]



# --- release 4.7: the lines read again from the page images (the owner's D1071; R47-3) ---------------------------------

def no_text_pages(stored) -> frozenset:
    """The pages a check that ran calls a page with no machine-readable text (NO_TEXT_KINDS: a picture, sure or maybe,
    or drawn text); none with no check, or one that did not run. The one reading of that fact: reads_again reads it,
    and bare_pages."""
    found = readable(stored)
    if found is None or not found['ok']:
        return frozenset()
    return frozenset(n for n, facts in found['page'].items() if set(facts['kinds']) & set(NO_TEXT_KINDS))


def bare_pages(stored) -> frozenset:
    """Release 5.1 (R51-1): the pages of no_text_pages with no typed words outside their edge bands either (bare) - a
    scan, with at most a fax line at its edge or a scrap stamped on it - where nothing the API cites is taken for the
    document's words for a line (studio.customer.citations_index). Never a typed page over a letterhead picture, nor a
    photo page whose captions come to DRAWN_CHARS characters outside the edges, whose words the API rightly cites. Fewer
    - two photos named in a word each, a chart with its title at the foot - cannot be told from a stamp or a fax line,
    and are left out as one is (a known limit)."""
    blank = no_text_pages(stored)
    pages = readable(stored)['page'] if blank else {}
    return frozenset(n for n in blank if bare(pages[n]))


def looked_at(stored, quotes) -> bool:
    """Release 5.1 (R51-6): whether the page check looked at every page these quotes come from: False with no check, or
    one that did not run; and where it left pages out (unread, or past the last it reached), False for a quote on one of
    them and for a quote that names no page of the file, which may come from one."""
    found = readable(stored)
    if found is None or not found['ok']:
        return False
    if not found['unread'] and found['beyond'] is None:
        return True
    first, last = found['beyond'] or (1, 0)
    pages = [_page_number(item.get('page') if isinstance(item, dict) else None) for item in quotes]
    return all(n is not None and n <= found['pages'] and n not in found['unread'] and not first <= n <= last
               for n in pages)


def reads_again(stored, quotes, cited: bool) -> bool:
    """Release 4.7 (R47-3): whether a line's quotes are read again from the page images (studio.quotecheck) - the one
    predicate the quote check's step (studio.quotecheck.in_check) and every surface (studio.customer.page_note) read.
    ``stored``: the round's page_facts; ``quotes``: the line's quotes as the page shows them (studio.customer.quotes);
    ``cited``: whether they are the API's citations (studio.customer.cited). True when the line is uncited, the page check
    ran, it has a quote, every quote names a page of the file and every such page is a picture (sure or maybe) or drawn
    text (NO_TEXT_KINDS: a page with no machine-readable text) - line_note's NOTE_UNCHECKED branch with every page in
    NO_TEXT_KINDS. Never a hidden-text or fill-in-box page alone, which has text; nor an unread, unflagged or typed one;
    nor a line one of whose quotes names no page of the file (NOTE_POSSIBLE's)."""
    if cited or not isinstance(quotes, (list, tuple)) or not quotes:
        return False
    blank = no_text_pages(stored)  # pages of the file, each
    return all(_page_number(item.get('page') if isinstance(item, dict) else None) in blank for item in quotes)

# --- release 4.7: the second reading of the page image (the owner's D1071; R47-3, R47-6) -------------------------------
# A line whose quotes come from pages with no machine-readable text only (reads_again) is read again, by Fable, from
# the page images (studio.quotecheck, studio.fable.quotecheck), and its reading is kept in the line's stored row
# (page_reading). These sentences say what that reading found and nothing more: "a second reading of the page image"
# names it, it is never called a match with the file (R46-6 holds: "matched to the file" is said only of what the API
# cited, or could not cite), and "not on the page" is said only of it, never of the file - nothing here searches the
# file for a quote. Its notes are the page's and the API's (page_note, with each quote's reading in 'reads'); the PDF
# report prints each quote's reading after its locator (READ_SHORT and READ_WORDS: studio.physician_report), and the
# report's mark carries them (studio.customer.page_lines), so a report made before a reading, or with another, is made
# again. The page's copy (READ_PREFIX and READ_WORDS in static/studio/app.js) is pinned to this one
# (tests/test_quote_check_surfaces.py), as CODED_BEFORE is.
READ_PREFIX = 'Second reading of the page image: '  # the page's and the viewer's, before a quote's words
READ_SHORT = 'second reading of the page image: '  # the PDF report's, after a quote's locator
READ_WORDS = {'as_written': 'on the page', 'other_words': 'on the page in other words',
              'not_on_page': 'not on the page', 'unreadable': 'unreadable here', 'not_read': 'not made'}
READ_ON = ('Checked by a second reading of the page image: the quote for this {noun} is on {pages}{reworded}. This is '
           'a reading of the image, not a match to the file.',
           'Checked by a second reading of the page image: the quotes for this {noun} are on {pages}{reworded}. This '
           'is a reading of the image, not a match to the file.')
READ_REWORDED = (', in other words', ', one of them in other words', ', {n} of them in other words')
READ_ONE = {'not_on_page': 'A second reading of the page image did not find the quote for this {noun} on {page}.',
            'unreadable': 'A second reading of the page image could not read the quote for this {noun} on {page}.',
            'not_read': 'A second reading of the page image could not be made for the quote for this {noun}.'}
READ_SOME = ('A second reading of the page image confirmed {k} of the {n} quotes for this {noun}; the words beside each '
             'quote say which.')
READ_NONE = ('CPT Studio could not make its second reading of the page image this time, so the quote for this {noun} '
             'is not checked.',
             'CPT Studio could not make its second reading of the page image this time, so the quotes for this {noun} '
             'are not checked.')
READ_HELD = ' This {noun} waits for your review: compare {what} with {pages} before approving.'
READ_COMPARE = ' Compare {what} with {pages} before approving.'
# release 5.1 (R51-6, R51-7): why a line waits though nothing was read again (its stored reading's why: studio.quotecheck),
# each with the sentence that says so - after line_note's, which keeps naming the pages it names, or, for a line with no
# quote to show, alone
UNLOOKED = 'unlooked'  # the page check never looked at a page its quotes may come from (looked_at)
NO_QUOTE = 'no_quote'  # it was cited on scanned pages alone (bare_pages) and has no quote of its own: none is shown
WAITING = {UNLOOKED: 'CPT Studio could not look at every page of this file, so this {noun} waits for your review.',
           NO_QUOTE: ('CPT Studio shows no quote for this {noun}, so it waits for your review: find it in the document '
                      'before approving.')}
READ_ON_PAGE = ('as_written', 'other_words')  # studio.fable.quotecheck.ON_THE_PAGE: "in other words" counts as on it


def note(stored, quotes, cited: bool, noun: str = 'code', reads=None, why: str = '', held: bool = False):
    """A line's note as every surface shows it (studio.customer.page_note): line_note's - release 4.5's, unchanged - with
    'reads': None; or, for a line with a reading (``reads``: one answer word per shown quote, studio.customer.quote_reads)
    whose quotes reads_again reads again, the second reading's note (reading_note) with 'reads'. None for a line with no
    note. ``why``: why the reading was not made ('' when it was); ``held``: whether the reading moved the line to
    needs_review. Release 5.1 (R51-6, R51-7): an uncited line held for a WAITING reason says why it waits, after
    line_note's words, whose kinds and pages stand - or alone, where it has no quote to note."""
    if reads is not None and reads_again(stored, quotes, cited) and len(reads) == len(quotes):
        return reading_note(stored, quotes, noun, reads, why=why, held=held)
    found = line_note(stored, quotes, cited, noun)
    if held and why in WAITING and not cited:
        waits = WAITING[why].format(noun=noun if noun in NOUNS else NOUNS[0])
        found = {**found, 'text': f"{found['text']} {waits}"} if found is not None else {'kinds': [], 'pages': [],
                                                                                         'text': waits}
    return None if found is None else {**found, 'reads': None}


def reading_note(stored, quotes, noun: str, reads, *, why: str = '', held: bool = False) -> dict:
    """The second reading's note on a line reads_again reads again: {kinds: the pages' NO_TEXT_KINDS, pages: the quotes'
    pages, text, reads: one answer word per quote}. Every quote on its page: READ_ON (and how many in other words); not
    every one: READ_ONE for a line of one quote, READ_SOME for several; no reading made (``why``): READ_NONE - then,
    when the reading held the line, READ_HELD, else READ_COMPARE."""
    noun = noun if noun in NOUNS else NOUNS[0]
    found = readable(stored)
    numbers = [item['page'] for item in quotes]
    pages = sorted(set(numbers))
    kinds = [kind for kind in NO_TEXT_KINDS if any(kind in found['page'][n]['kinds'] for n in pages)]
    shown = [word if word in READ_WORDS else 'not_read' for word in reads]
    many = len(shown) > 1
    named = _pages_named(_runs(pages), len(pages) > 1, capital=False)
    if why:
        text = READ_NONE[many].format(noun=noun)
        what = 'them' if many else 'it'
    elif all(word in READ_ON_PAGE for word in shown):
        other = shown.count('other_words')
        reworded = '' if not other else (READ_REWORDED[0] if not many else READ_REWORDED[1] if other == 1
                                         else READ_REWORDED[2].format(n=other))
        return {'kinds': kinds, 'pages': pages, 'reads': shown,
                'text': READ_ON[many].format(noun=noun, pages=named, reworded=reworded)}
    elif not many:
        text = READ_ONE[shown[0]].format(noun=noun, page=named)
        what = 'the quote'
    else:
        text = READ_SOME.format(k=sum(1 for word in shown if word in READ_ON_PAGE), n=len(shown), noun=noun)
        what = 'the quotes'
    text += (READ_HELD if held else READ_COMPARE).format(noun=noun, what=what, pages=named)
    return {'kinds': kinds, 'pages': pages, 'reads': shown, 'text': text}


def read_short(note_, position: int) -> Optional[str]:
    """The words a report appends to the locator of the quote at ``position`` of a line with ``note_`` (note's): its
    second reading's (READ_SHORT and READ_WORDS) when the note carries one for it, else None."""
    reads = note_.get('reads') if isinstance(note_, dict) else None
    if not isinstance(reads, list) or not 0 <= position < len(reads) or reads[position] not in READ_WORDS:
        return None
    return READ_SHORT + READ_WORDS[reads[position]]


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
        elif first == PICTURE and n in facts and not picture_sure(facts[n]):
            first = 'picture_maybe'
        if first is not None:
            groups.setdefault(first, []).append(n)
    order = (PICTURE, 'picture_maybe', DRAWN_TEXT, 'hidden_picture', HIDDEN_TEXT, FORM_FIELDS)
    parts = [NOTE_SEGMENTS[key][len(groups[key]) > 1].format(
        pages=_pages_named(_runs(groups[key]), len(groups[key]) > 1, capital=False)) for key in order if key in groups]
    return ' and '.join(parts)


# --- the bounded parse: in the worker only (studio.jobs._page_check) ---------------------------------------------------
# The PDF is read by pypdf in a forked child (studio.bounded) under the date stage's limits, and takes turns with the date
# stage's own reads (dates._TEXT_TURN, one child at a time per worker process: two children of PDF_TEXT_MEMORY_BYTES each
# could pass the worker container's memory). pypdf is imported in the parent before the fork (never in the web); the
# child silences its log and warnings, catches every error but MemoryError and returns plain numbers, booleans and fixed
# words only - an error's class name, never a message or a traceback, which could quote the file's bytes into the log.
# Text is read by plain-mode extract_text (layout mode ignores visitors) with an operator visitor before and after each
# operation, which keeps its own graphics state - the matrix (pypdf starts each form's afresh), the text render mode
# (pypdf has no Tr handler), the alpha and the resources of the form being read - and counts what it needs; images are
# never decoded (page.images would decode each): their pixel sizes come from their dictionaries, their placement from
# the matrix. The visitor never raises but for the soft deadline at a page's top level, where pypdf's call is unguarded
# and an exception ends that page's extraction - the page is then unread, as is a page past one of the caps below.

MAX_PAGES = dates.PDF_PAGES  # the first 200 pages are checked; a longer file is partly checked
SECONDS = dates.PDF_TEXT_SECONDS  # the child's wall clock (45 s), which bounded.run_bounded keeps
MEMORY_BYTES = dates.PDF_TEXT_MEMORY_BYTES  # the child's address-space growth (768 MiB)
# one child's longest turn - its wall clock (SECONDS, 45 s) and 5 s to end it and hand the turn on: the longest wait for
# the date stage's turn is one such turn for each other document the worker codes at once (turn_wait_seconds)
TURN_SECONDS = 50
SOFT_SECONDS = 38  # inside the child: past this, what was read is returned and the remaining pages are unread
STACK_DEPTH = 256  # graphics states saved (q) and not restored, per page
FORM_DEPTH = 32  # forms open inside one another (cycles and fan-out are pypdf's own limit to keep)
TEXT_RUNS = 50_000  # text-showing operations whose place is kept, per page, for text a later picture hides
PICTURES = 1_000  # images spanning the page counted toward a covering picture, per page
IMAGES = 1_000  # images of any size kept for a page with no text (BARE_AREA), per page; past them it is covered
COMPARISONS = 5_000_000  # text places compared with pictures, per page
ANNOTS = 10_000  # annotations looked at, per page
WALKED_FORMS = 5_000  # forms the visitor walks itself, per page (pypdf's own limit on the forms it reads): past it no
# further form is walked and the page is still read, as pypdf reads on past its own limit
CLOCK_EVERY = 256  # operations between two looks at the soft deadline
IDENTITY = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
SHOW_TEXT = (b'Tj', b"'", b'"', b'TJ')
PAINTS = (b'S', b's', b'f', b'F', b'f*', b'B', b'B*', b'b', b'b*')
PATH_ENDS = PAINTS + (b'n',)  # what ends a path - and sets the clip a W or W* asked for
PATH_NUMBERS = {b'm': 2, b'l': 2, b'c': 6, b'v': 4, b'y': 4, b're': 4}  # numbers each path construction operator takes
OPERANDS = {**PATH_NUMBERS, b'cm': 6, b'gs': 1, b'Do': 1, b'Tr': 1, b'Tf': 2, b'Td': 2, b'TD': 2, b'Tm': 6, b'Tj': 1,
            b'TJ': 1, b"'": 1, b'"': 3}  # what the followed operators take, and those that place and show text: one
# given more is read by viewers from its last operands and by pypdf from its first, so the page is unread (R53-1)
# an inline image's end, and the two marks of the next one after it: all three inside one's data and pypdf passed over
# its end - where nothing, or no white space, stands before it - and took what the page paints after it for its data
SWALLOWED = tuple(re.compile(mark + rb'[\x00\t\n\x0c\r ' + more + rb']') for mark, more in
                  ((rb'EI', rb'/\[(<%'), (rb'BI', rb'/'), (rb'ID', rb'')))
# What pypdf says in its log and nowhere else (_Heard), as its pinned version words it - a test reads the words in its
# source: that it passed over a part of the file's cross-references it could not read, or found another object where they
# say one lies, and took the first of its states in the file, the oldest; that it left out the rest of a dictionary; that
# it took a number it could not read for 0; and that it went through the whole file for its objects by itself
PASSED_OVER = ('in Xref table invalid', 'in the trailer is not an integer', 'Previous trailer cannot be read',
               'some object may be missing', 'ref repaired')
CUT_SHORT = '%(exception)s'
MISREAD = ('invalid; use 0 instead', 'invalid; use 0.0 instead')
REBUILT = 'parsing for Object Streams'
HIDDEN_MODES = (3, 7)  # text render modes that paint nothing
COORDINATE_LIMIT = 1e7  # a page box coordinate beyond this is not a page
# A clip is followed as its bounding box in default user space - the box of its points through the matrix (a rectangle's
# corners, a curve's control points), the box itself for an upright rectangle and more than the shape for any other (a
# turned rectangle, a curve, several rectangles): a picture under it covers and hides within that box and its own
# extent, so where a clip's shape is not followed, a picture is counted where it may not show - the safe side of the
# warnings (the second refutation, D983: a clip that was not a known rectangle dropped the picture, and a scan turned
# half a degree by pypdf's own merge read as a page with no picture). A path whose numbers cannot be read, and text
# shown in a clip mode (its glyphs' outlines are not followed), leave the clip as it was.


class _Deadline(Exception):
    """The child's soft deadline passed: the page being read is unread and no further page is read."""


def turn_wait_seconds() -> int:
    """The longest wait for the date stage's turn - past it the check is not made (BUSY): one child's longest turn
    (TURN_SECONDS) for each other document the worker codes at once (settings.CONCURRENT_DOCUMENTS, this one apart; at
    least one turn), as the worker's wait for the converter grows with the figure (studio.fable.document.
    converter_wait_seconds). Release 4.5's 150 s at the settings default of 4; 350 s at the installer's 8 (repair round
    2, the re-attack's R46C-3: 8 heavy documents at once, 4 of their 8 checks were busy at a fixed 150 s, none of 4 at
    once). Read as a check is made: Django's settings are imported here, so this module stays Django-free at import."""
    from django.conf import settings

    return TURN_SECONDS * max(1, int(settings.CONCURRENT_DOCUMENTS) - 1)


def facts(data, *, seconds=SECONDS, memory_bytes=MEMORY_BYTES, wait_seconds=None,
          soft_seconds=SOFT_SECONDS) -> dict:
    """The check's answer for a PDF's bytes, for ``record``: {'ok': True, 'pages', 'fields', 'xfa', 'page': [one entry
    per page looked at, the first MAX_PAGES], 'late': whether the soft deadline ended the reading} or {'ok': False,
    'error': a fixed word} - not a PDF, encrypted (only an empty password is tried), unreadable, past its time or
    memory, busy (the date stage's turn was not free within ``wait_seconds``: turn_wait_seconds() unless given), or
    failed. Never raises; logs an error's class name only. The worker's call only: pypdf is loaded here, before the
    fork, so each bounded child inherits it."""
    from . import bounded
    import pypdf  # noqa: F401 - loaded here, in the worker, so the bounded child inherits it (never in the web)

    if not isinstance(data, bytes) or data.lstrip()[:5] != b'%PDF-':
        return {'ok': False, 'error': NOT_A_PDF}
    if wait_seconds is None:
        wait_seconds = turn_wait_seconds()
    if not dates._TEXT_TURN.acquire(timeout=wait_seconds):
        return {'ok': False, 'error': BUSY}
    try:
        answer = bounded.run_bounded(_check, data, soft_seconds, seconds=seconds, memory_bytes=memory_bytes)
    except bounded.Overrun as exc:
        return {'ok': False, 'error': exc.reason if exc.reason in (TIME, MEMORY) else FAILED}
    except Exception as exc:  # noqa: BLE001 - run_bounded logged the child's failure; the round goes on
        log.warning('the pages of a PDF could not be checked (%s)', type(exc).__name__)
        return {'ok': False, 'error': FAILED}
    finally:
        dates._TEXT_TURN.release()
    if not isinstance(answer, dict):
        return {'ok': False, 'error': FAILED}
    if answer.get('ok') is False and isinstance(answer.get('kind'), str):
        log.info('the pages of a PDF could not be read (%s)', answer['kind'][:80])  # a class name, never a message
    return answer


def _check(data: bytes, soft_seconds: float) -> dict:
    """In the bounded child: the check's answer (facts), pypdf's log and warnings silenced - its child loggers too
    (dates._read_pdf's REFUTE-2), three of its modules heard first (_Heard) - and every error but MemoryError answered
    by its class name alone."""
    import warnings

    warnings.simplefilter('ignore')
    logging.getLogger('pypdf').setLevel(logging.CRITICAL + 1)
    logging.getLogger('pypdf').disabled = True
    for name in list(logging.root.manager.loggerDict):
        if name.startswith('pypdf.'):
            logging.getLogger(name).disabled = True
    from pypdf import _reader
    from pypdf.generic import _base, _data_structures as _parts

    heard, held = _Heard(), _reader.logger_warning
    _reader.logger_warning = _base.logger_warning = _parts.logger_warning = heard  # one file, in one thread
    try:
        return _read(data, time.monotonic() + soft_seconds, heard)
    except MemoryError:
        raise
    except Exception as exc:  # noqa: BLE001 - its class only: the file is not read here, never guessed
        return {'ok': False, 'error': UNREADABLE, 'kind': type(exc).__name__}
    finally:
        _reader.logger_warning = _base.logger_warning = _parts.logger_warning = held


class _Heard:
    """What pypdf tells its log alone, kept as four facts: ``passed_over``, a part of the cross-references it could not
    read and left out, or an object that lies elsewhere; ``cut_short``, a dictionary it gave up part of the way;
    ``misread``, a number it took for 0; and ``rebuilt``, cross-references it worked out by itself (PASSED_OVER, CUT_SHORT,
    MISREAD, REBUILT; release 5.3, R53-1). It stands in for pypdf's logger_warning, so nothing is written. Only the fixed
    words of a message are looked at, never what they are filled with, which can quote the file - but for whether a
    misread number holds a digit at all: a lone '.' or '-' is 0 to other readers too."""

    def __init__(self):
        self.passed_over = self.cut_short = self.misread = self.rebuilt = False

    def __call__(self, message, **filled):
        self.passed_over = self.passed_over or any(words in message for words in PASSED_OVER)
        self.cut_short = self.cut_short or message == CUT_SHORT
        self.rebuilt = self.rebuilt or message == REBUILT
        if any(words in message for words in MISREAD):
            self.misread = self.misread or any(map(str.isdigit, str(filled.get('value'))))


def _read(data: bytes, deadline: float, heard: Optional[_Heard] = None) -> dict:
    from pypdf import PdfReader

    heard = heard or _Heard()
    reader = PdfReader(io.BytesIO(data), strict=False)
    lost = _lost(reader)
    if reader.is_encrypted:
        try:
            opened = reader.decrypt('')
        except Exception:  # noqa: BLE001 - a file that does not open with no password is not read
            opened = 0
        if not opened:
            return {'ok': False, 'error': ENCRYPTED}
    total = len(reader.pages)
    tree = _resolve(reader.root_object.get('/Pages'))
    counted = _real(_resolve(tree.get('/Count'))) if isinstance(tree, dict) else None
    if lost or (counted or 0) > total:  # the page tree needed one of them, or counts pages that were not found (R53-1):
        return {'ok': False, 'error': UNREADABLE, 'kind': 'LostObject'}  # a page of the file may be missing from it
    fields, xfa = _form(reader)
    if heard.cut_short:  # a page, or what one of them shows, may be in what was left out (R53-1)
        return {'ok': False, 'error': UNREADABLE, 'kind': 'CutShort'}
    found, late = [], False
    for index in range(min(total, MAX_PAGES)):
        number_ = index + 1
        if late or time.monotonic() > deadline:
            late = True
            found.append({'n': number_, 'read': False})
            continue
        lost.clear()
        try:
            facts_ = _page(reader.pages[index], number_, deadline, heard)
            found.append(facts_ if not lost else {'n': number_, 'read': False})
        except _Deadline:
            late = True
            found.append({'n': number_, 'read': False})
        except MemoryError:
            raise
        except Exception:  # noqa: BLE001 - this page is unread; the others are still read
            found.append({'n': number_, 'read': False})
    if _older(reader, data, heard):  # asked last: an object is searched for as a page asks for it
        return {'ok': False, 'error': UNREADABLE, 'kind': 'PassedOver'}
    return {'ok': True, 'pages': int(total), 'fields': fields, 'xfa': xfa, 'page': found, 'late': late}


def _older(reader, data: bytes, heard: _Heard) -> bool:
    """Whether what was read may be an older state of the file than other readers show (release 5.3, R53-1): an update, a
    scan over a typed page, may lie in the cross-references pypdf passed over - in a file with one section of them there
    is no other state -; and where pypdf had to work the cross-references out by itself, an object in an object stream
    comes before a newer one of its number that stands alone."""
    if heard.passed_over and (data.count(b'startxref') > 1 or b'/XRefStm' in data):
        return True
    return heard.rebuilt and not reader.xref.get(0, {}).keys().isdisjoint(reader.xref_objStm)


def _lost(reader) -> set:
    """The numbers of the objects asked of ``reader`` from here on that lie, by its cross-references, in an object stream
    that is missing, is none (one damaged byte is enough) or lies in another. From its version 7.2.0 pypdf answers such
    an object with a null and a line in its log: a page that names one reads as an empty page, and one the page tree
    names leaves the file a page short. 6.21.4 raised, so the page or the file was unread. Other readers mend the file
    and show the page: it is never "checked" (release 5.2, R52-5)."""
    from pypdf.generic import IndirectObject, NullObject, StreamObject

    lost, read = set(), reader.get_object

    def get_object(reference):
        value = read(reference)
        inside = reader.xref_objStm.get(getattr(reference, 'idnum', reference)) if isinstance(value, NullObject) else None
        if inside is not None:
            holder = None if inside[0] in reader.xref_objStm else read(IndirectObject(inside[0], 0, reader))
            if not isinstance(holder, StreamObject) or holder.get('/Type') != '/ObjStm':  # pypdf's own test
                lost.add(getattr(reference, 'idnum', reference))
        return value

    reader.get_object = get_object
    return lost


def _resolve(value):
    """``value`` with its indirect references followed (a few, never in a loop); None for a PDF null."""
    from pypdf.generic import NullObject

    for _ in range(8):
        if isinstance(value, NullObject):
            return None
        follow = getattr(value, 'get_object', None)
        if follow is None:
            return value
        target = follow()
        if target is value:
            return value
        value = target
    return None


def _real(value) -> Optional[float]:
    """A finite number as a plain float, or None (a bool, a name, NaN, an infinity, an integer past a float's)."""
    if type(value) is bool or not isinstance(value, (int, float)):
        return None
    try:
        number_ = float(value)
    except OverflowError:
        return None
    return number_ if math.isfinite(number_) else None


def _matrix(value) -> Optional[tuple]:
    """Six finite numbers as a plain tuple, or None."""
    items = list(value)[:6] if isinstance(value, (list, tuple)) else []
    numbers = [_real(item) for item in items]
    return tuple(numbers) if len(numbers) == 6 and None not in numbers else None


def _mult(first: tuple, second: tuple) -> Optional[tuple]:
    """The matrix ``first`` then ``second`` (PDF's row-vector order: cm makes the CTM ``m`` times the CTM); None when
    a product is not finite (finite numbers can multiply past a float)."""
    a, b, c, d, e, f = first
    p, q, r, s, t, u = second
    product = (a * p + b * r, a * q + b * s, c * p + d * r, c * q + d * s, e * p + f * r + t, e * q + f * s + u)
    return product if all(math.isfinite(item) for item in product) else None


def _form(reader) -> tuple:
    """(the AcroForm's top-level fields counted, whether it carries XFA): never a field's name or value
    (get_fields would return them)."""
    try:
        root = _resolve(reader.trailer.get('/Root'))
        acro = _resolve(root.get('/AcroForm')) if isinstance(root, dict) else None
        if not isinstance(acro, dict):
            return 0, False
        fields = _resolve(acro.get('/Fields'))
        return (min(len(fields), MAX_COUNT) if isinstance(fields, list) else 0), _resolve(acro.get('/XFA')) is not None
    except MemoryError:
        raise
    except Exception:  # noqa: BLE001 - a form that cannot be read is counted as none
        return 0, False


def _rect(value) -> Optional[tuple]:
    numbers = [_real(_resolve(item)) for item in _resolve(value)] if isinstance(_resolve(value), list) else []
    if len(numbers) != 4 or None in numbers or any(abs(item) > COORDINATE_LIMIT for item in numbers):
        return None
    x0, y0, x1, y1 = numbers
    box = (min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
    return box if box[2] > box[0] and box[3] > box[1] else None


def _box(page) -> Optional[tuple]:
    """The page's visible box in default user space: its crop box within its media box (a crop box alone, or the
    media box alone, when the other is missing); None when neither is a box with an area."""
    media, crop = _rect(page.get('/MediaBox')), _rect(page.get('/CropBox'))
    if media is None or crop is None:
        return media or crop
    box = (max(media[0], crop[0]), max(media[1], crop[1]), min(media[2], crop[2]), min(media[3], crop[3]))
    return box if box[2] > box[0] and box[3] > box[1] else media


def _rotation(page) -> int:
    """The page's /Rotate as a quarter turn clockwise (0, 90, 180 or 270); anything that is not a multiple of 90 is
    0, as a viewer ignores it."""
    value = _real(_resolve(page.get('/Rotate')))
    if value is None or value != int(value) or int(value) % 90:
        return 0
    return int(value) % 360


def _user_unit(page) -> float:
    value = _real(_resolve(page.get('/UserUnit')))
    return value if value is not None and 0.01 <= value <= 1000 else 1.0


def _widgets(page) -> int:
    """The page's form-field widgets that can be seen: not hidden (annotation flags 2 and 32) and with an area."""
    annots = _resolve(page.get('/Annots'))
    found = 0
    for item in annots[:ANNOTS] if isinstance(annots, list) else ():
        try:
            annot = _resolve(item)
            if not isinstance(annot, dict) or _resolve(annot.get('/Subtype')) != '/Widget':
                continue
            flags = _real(_resolve(annot.get('/F'))) or 0
            if int(flags) & (2 | 32) or _rect(annot.get('/Rect')) is None:
                continue
            found += 1
        except MemoryError:
            raise
        except Exception:  # noqa: BLE001 - an annotation that cannot be read is not counted
            continue
    return found


def _page(page, number_: int, deadline: float, heard: _Heard) -> dict:
    """One page's facts: its text counted by plain extract_text (non-space characters), and what the visitor saw. A page
    whose /Contents, or a part of it, is there but is no stream (one damaged in its dictionary) is unread: from its
    version 7.2.0 pypdf reads it as an empty page, where other readers still show it (R52-5). So is one whose resources
    are named and are not found: pypdf reads no text of it. And so is one for which pypdf gave a dictionary up part of the
    way, and every page after it: pypdf reads an object once. An annotation's own does not count: it holds no page
    (R53-1)."""
    from pypdf.generic import StreamObject

    contents = _resolve(page.get('/Contents'))
    parts = [_resolve(part) for part in contents] if isinstance(contents, list) else [contents]
    if any(part is not None and not isinstance(part, StreamObject) for part in parts):
        return {'n': number_, 'read': False}
    named = page.get('/Resources')
    if named is not None and not isinstance(_resolve(named), dict):
        return {'n': number_, 'read': False}
    resources = page.get_inherited('/Resources', None) if hasattr(page, 'get_inherited') else named
    visitor = _Visitor(_box(page), _rotation(page), _user_unit(page), deadline, _resolve(resources), heard)
    page.extract_xform_text = visitor.watched(page.extract_xform_text)  # pypdf reads each form through it
    text = page.extract_text(visitor_operand_before=visitor.before, visitor_operand_after=visitor.after)
    if not visitor.calls:
        visitor.walk(page)  # pypdf reads nothing of a page with no resources: its images and paths are still seen
    if heard.cut_short:
        return {'n': number_, 'read': False}
    chars = sum(1 for character in text if not character.isspace()) if isinstance(text, str) else 0
    widgets = _widgets(page)
    heard.cut_short = False
    return visitor.facts(number_, chars, widgets)


class _State(NamedTuple):
    """The part of the graphics state the visitor follows, saved by q and by each form."""
    matrix: tuple = IDENTITY  # the current transformation matrix
    mode: int = 0  # the text render mode
    fill: float = 1.0  # the non-stroking alpha (/ca): text filled and images painted with it
    stroke: float = 1.0  # the stroking alpha (/CA): text stroked with it
    masked: bool = False  # a soft mask (/SMask in the graphics state) is in force
    width: int = 1  # bytes per character code of the current font
    clip: object = None  # the clip: None (none set) or its bounding (left, bottom, right, top) box in default user
    # space - with no area, nothing shows


class _Visitor:
    """What one page's operations show, followed through visitor_operand_before and visitor_operand_after: the
    graphics state (_State: the matrix, the text render mode, the fill and stroke alpha, a soft mask, the current font's
    code width) saved by q and by each form, the resources of the form being read, the text shown at each right angle,
    the text hidden (render mode 3 or 7, shown at alpha 0, or under an opaque picture painted after it), the path
    paints, every image that shows (for a page with no text) and every image spanning the page - a see-through one (a
    soft mask, an alpha under 1) counts toward a covering picture but hides nothing, and one painted at alpha 0 shows
    nothing. It never raises but _Deadline at the
    page's top level; anything else it cannot follow makes the page unread (``broken``)."""

    def __init__(self, box, rotate, unit, deadline, resources, heard=None):
        from pypdf.generic import NameObject, StreamObject, TextStringObject

        self.names, self.texts, self.streams = NameObject, TextStringObject, StreamObject
        self.box, self.rotate, self.unit, self.deadline = box, rotate, unit, deadline
        self.resources = resources if isinstance(resources, dict) else {}
        self.state = _State()
        self.saved, self.frames, self.dos = [], [], []
        self.runs, self.hidden, self.turn, self.paints, self.pictures = [], 0, [0, 0, 0, 0], 0, []
        # every image that shows, whatever its size (IMAGES of them; ``crowded`` past them), for a page with no text
        self.images, self.crowded = [], False
        self.compared, self.calls, self.broken, self.late = 0, 0, False, False
        # the current path, for a clip (not part of the graphics state): its bounding box in default user space (None
        # before its first point), whether a number of it could not be read (its extent is then not known), and
        # whether W or W* asked for it to clip
        self.path, self.lost, self.clipping = None, False, False
        # forms pypdf never reads (no resources, or empty ones), walked by the visitor itself: the one to walk next,
        # the ids of those being walked (innermost last: a cycle is not walked again) and how many were walked
        self.pending, self.walking, self.walked = None, [], 0
        # a form whose content could not be read (watched, _walk_form, _do): whether the one open now is one, and the
        # area such forms may have painted, together (_unread)
        self.missed, self.blind = False, 0.0
        self.heard = heard or _Heard()  # whether pypdf took a number for 0: a place may hang on it (_unread, _image)

    # -- the two callbacks ---------------------------------------------------------------------------------------------

    def before(self, operator, operands, cm=None, tm=None):
        self.calls += 1
        if self._late():
            self.broken = True
            if not self.dos:
                raise _Deadline()
        if operator == b'Do':
            pushed = False
            if not self.broken:
                pushed = self._guarded(self._do, operands)
            self.dos.append(pushed is True)
            form, self.pending = self.pending, None
            if pushed is True and form is not None and not self.broken:
                self._guarded(self._walk_form, form)
            return
        if not self.broken:
            self._guarded(self._operation, operator, operands, tm)

    def after(self, operator, operands, cm=None, tm=None):
        if operator == b'Do' and self.dos:
            missed, self.missed = self.missed, False
            framed = self.dos.pop()
            if framed and not self.broken:
                self._guarded(self._close_form, missed)
            elif missed and not self.broken:  # pypdf took it for a form and could not read it: it may paint anywhere
                self._guarded(self._unread, None)
        if not self.dos and self._late():
            self.broken = True
            raise _Deadline()

    def watched(self, read):
        """``read`` (the page's extract_xform_text, through which pypdf reads every form, one inside another too), noting
        a form it could not read. pypdf leaves such a form out with a line in its log alone and reads the page on, so
        nothing else says that what the form paints was never seen (release 5.2, R52-5)."""
        def reading(*args, **kwargs):
            try:
                return read(*args, **kwargs)
            except MemoryError:
                raise
            except Exception:  # noqa: BLE001 - pypdf's to swallow: after() closes the form as one not read
                self.missed = True
                raise
        return reading

    def walk(self, page):
        """The page's own operations, for a page pypdf's extraction never reads (no resources)."""
        contents = page.get_contents()
        for operands, operator in contents.operations if contents is not None else ():
            self.before(operator, operands, None, list(IDENTITY))
            self.after(operator, operands, None, list(IDENTITY))

    def _walk_form(self, form):
        """A form's own operations, for a form pypdf's extraction never reads (no resources, or empty ones: pypdf
        reads no text there, so it calls no visitor) - and every form inside one, which pypdf never sees. Called with its
        frame open (_do), so after() closes it as for any other form."""
        from pypdf.generic import ContentStream

        self.walking.append(id(form))
        try:
            try:
                pdf = getattr(getattr(form, 'indirect_reference', None), 'pdf', None)
                operations = ContentStream(form, pdf).operations
            except MemoryError:
                raise
            except Exception:  # noqa: BLE001 - a form whose own content cannot be read is left out, as pypdf leaves
                operations, self.missed = (), True  # one out (_unread); a failure of the walk's own is the page's
            for operands, operator in operations:
                self.before(operator, operands, None, list(IDENTITY))
                self.after(operator, operands, None, list(IDENTITY))
                if self.broken:
                    break
        finally:
            self.walking.pop()

    def _late(self) -> bool:
        if not self.late and self.calls % CLOCK_EVERY == 0:
            self.late = time.monotonic() > self.deadline
        return self.late

    def _guarded(self, work, *args):
        try:
            return work(*args)
        except MemoryError:
            raise
        except Exception:  # noqa: BLE001 - never raised into pypdf: the page is unread
            self.broken = True
            return None

    # -- the operations ----------------------------------------------------------------------------------------------

    def _operation(self, operator, operands, tm):
        if operator in OPERANDS and isinstance(operands, list) and len(operands) > OPERANDS[operator]:
            self.broken = True
        elif b'\x00' in operator:  # white space to other readers, a part of the operator to pypdf (R53-1)
            self.broken = True
        elif operator == b'q':
            if len(self.saved) >= STACK_DEPTH:
                self.broken = True
            else:
                self.saved.append(self.state)
        elif operator == b'Q':
            floor = self.frames[-1][2] if self.frames else 0
            if len(self.saved) > floor:
                self.state = self.saved.pop()
        elif operator == b'cm':
            given = _matrix(operands)
            product = _mult(given, self.state.matrix) if given is not None else None
            if product is not None:  # one that cannot be followed is left out (pypdf's own extractor resets instead)
                self.state = self.state._replace(matrix=product)
        elif operator == b'Tr':
            given = _real(operands[0]) if isinstance(operands, list) and operands else None
            if given is not None and 0 <= given <= 7 and (isinstance(operands[0], int) or int(given) in HIDDEN_MODES):
                self.state = self.state._replace(mode=int(given))  # one with a point hides alone: readers differ on it
        elif operator == b'Tf':
            self.state = self.state._replace(width=self._code_width(operands))
        elif operator == b'gs':
            self._graphics_state(operands)
        elif operator in SHOW_TEXT:
            self._show(operator, operands, tm)
        elif operator in PATH_ENDS:
            if operator != b'n':
                self.paints += 1
            if self.clipping and self.path is not None and not self.lost:  # else the clip stays as it was
                self.state = self.state._replace(clip=_clipped(self.state.clip, self.path))
            self.path, self.lost, self.clipping = None, False, False
        elif operator in PATH_NUMBERS:
            self._build(operator, operands)
        elif operator in (b'W', b'W*'):
            self.clipping = True
        elif operator == b'INLINE IMAGE':
            settings = operands.get('settings') if isinstance(operands, dict) else None
            data = operands.get('data') if isinstance(operands, dict) else None
            if isinstance(data, bytes) and _swallowed(data):  # a scan or text may be in it, unseen (R53-1)
                self.broken = True
            elif isinstance(settings, dict):
                self._image(_count_value(settings.get('/W', settings.get('/Width'))),
                            _count_value(settings.get('/H', settings.get('/Height'))),
                            stencil=_resolve(settings.get('/IM', settings.get('/ImageMask'))) is True,
                            soft=False, keyed=False)

    def _named(self, category, operands):
        """The resource ``operands[0]`` names in the current resources' ``category``, followed; None when there is
        none."""
        name = operands[0] if isinstance(operands, list) and operands else None
        group = _resolve(self.resources.get(category))
        return _resolve(group.get(name)) if isinstance(group, dict) and isinstance(name, str) else None

    def _code_width(self, operands) -> int:
        """Bytes per character code of the font Tf selects: 2 for a composite (Type0) font, else 1."""
        font = self._named('/Font', operands)
        return 2 if isinstance(font, dict) and _resolve(font.get('/Subtype')) == '/Type0' else 1

    def _graphics_state(self, operands):
        found = self._named('/ExtGState', operands)
        if not isinstance(found, dict):
            return
        changed = {}
        for key, field in (('/ca', 'fill'), ('/CA', 'stroke')):
            if key in found:
                alpha = _real(_resolve(found.get(key)))
                if alpha is not None:  # an alpha that is not a number is left as it was, as a viewer ignores it
                    changed[field] = min(max(alpha, 0.0), 1.0)
        if '/SMask' in found:
            mask = _resolve(found.get('/SMask'))
            changed['masked'] = mask is not None and mask != '/None'
        self.state = self.state._replace(**changed)

    def _codes(self, value) -> int:
        """Character codes in one shown string, spaces left out where the font's codes are single bytes."""
        if isinstance(value, self.names):
            return 0
        if isinstance(value, self.texts):
            raw = value.original_bytes
        elif isinstance(value, (bytes, bytearray)):
            raw = bytes(value)
        else:
            return 0
        return len(raw) // 2 if self.state.width == 2 else len(raw) - raw.count(b' ')

    def _show(self, operator, operands, tm):
        items = operands if isinstance(operands, list) else []
        if operator == b'"':
            items = items[2:3]
        elif operator == b'TJ':
            items = list(items[0]) if items and isinstance(items[0], list) else []
        else:
            items = items[:1]
        shown = sum(self._codes(item) for item in items)
        if shown <= 0:
            return
        shown_at = _mult(_matrix(tm) or IDENTITY, self.state.matrix)
        if shown_at is None:
            return
        a, b, _c, _d, x, y = shown_at
        edge = self._edge(x, y, a, b)
        if a or b:
            angle = (math.degrees(math.atan2(b, a)) - self.rotate) % 360  # as shown: /Rotate turns it clockwise
            quarter = int(((angle + 45) % 360) // 90)
            # a header, a footer or a margin stamp never turns a page - and an upright one still reads upright (the
            # second refutation, D983: left out of both counts, the bands of an upright page made its turned column
            # heads its direction)
            if abs((angle - quarter * 90 + 180) % 360 - 180) <= TURN_TOLERANCE and (quarter == 0 or not edge):
                self.turn[quarter] += shown
        if self._unseen():
            self.hidden += shown
        elif self.box is not None and self.box[0] <= x <= self.box[2] and self.box[1] <= y <= self.box[3]:
            if len(self.runs) >= TEXT_RUNS:
                self.broken = True
            else:
                self.runs.append((x, y, shown, edge))

    def _edge(self, x, y, a, b) -> bool:
        """Whether text shown from (x, y) in the direction (a, b) - default user space - lies in the page's edge band
        (EDGE_BAND): text running across the page near its top or bottom edge (a header, a footer, a fax line), text
        running up or down it near its left or right edge (a stamp up the margin)."""
        if self.box is None or not (a or b):
            return False
        left, bottom, right, top = self.box
        if not (left <= x <= right and bottom <= y <= top):
            return False
        if abs(a) >= abs(b):
            band = EDGE_BAND * (top - bottom)
            return y - bottom <= band or top - y <= band
        band = EDGE_BAND * (right - left)
        return x - left <= band or right - x <= band

    def _build(self, operator, operands):
        """A path construction operator: its points through the current matrix widen the current path's bounding box
        in default user space - a rectangle's four corners, a curve's control points (the curve lies inside their
        hull) - so the box holds the path whatever its shape; one whose numbers cannot be read leaves the path's extent
        not known (``lost``)."""
        wanted = PATH_NUMBERS[operator]
        numbers = [_real(item) for item in operands[:wanted]] if isinstance(operands, list) else []
        if len(numbers) < wanted or None in numbers:
            self.lost = True
            return
        if operator == b're':
            x, y, w, h = numbers
            points = ((x, y), (x + w, y), (x, y + h), (x + w, y + h))
        else:
            points = tuple(zip(numbers[0::2], numbers[1::2]))
        shape = _bounds(points, self.state.matrix)
        if shape is None:
            self.lost = True
        elif self.path is None:
            self.path = shape
        else:
            self.path = (min(self.path[0], shape[0]), min(self.path[1], shape[1]), max(self.path[2], shape[2]),
                         max(self.path[3], shape[3]))

    def _unseen(self) -> bool:
        """Whether text shown now paints nothing: render mode 3 or 7, or every way its mode paints it - filling (modes
        0, 2, 4, 6) at the fill alpha, stroking (1, 2, 5, 6) at the stroke alpha - at alpha 0 (a text layer made
        invisible by a transparent graphics state instead of render mode 3)."""
        mode = self.state.mode
        if mode in HIDDEN_MODES:
            return True
        fills, strokes = mode in (0, 2, 4, 6), mode in (1, 2, 5, 6)
        return (not fills or self.state.fill <= 0) and (not strokes or self.state.stroke <= 0)

    def _do(self, operands) -> bool:
        """An XObject painted: an image is measured; a form opens a frame of its own (its resources, its matrix times
        the current one, its /BBox as a clip, the graphics state saved) - True, so the matching after() closes it. A form
        pypdf will not read (no resources, or empty ones) or one inside a form the visitor walks is left ``pending``, for
        before() to walk once the frame is open - a cycle is not walked again, and past WALKED_FORMS no further one is
        walked (pypdf's own limit, past which it skips a form and reads the page on; the second refutation, D983: a
        chart of 6,000 marker forms made its page unread)."""
        if isinstance(operands, list) and len(operands) > OPERANDS[b'Do']:
            self.broken = True
            return False
        target = self._named('/XObject', operands)
        if not isinstance(target, dict):
            return False
        subtype = _resolve(target.get('/Subtype'))
        if subtype == '/Image':
            soft = _resolve(target.get('/SMask')) is not None or bool(_real(_resolve(target.get('/SMaskInData'))))
            self._image(_count_value(target.get('/Width')), _count_value(target.get('/Height')),
                        stencil=_resolve(target.get('/ImageMask')) is True, soft=soft,
                        keyed=_resolve(target.get('/Mask')) is not None)
            return False
        if subtype != '/Form':
            return False
        if len(self.frames) >= FORM_DEPTH:
            self.broken = True
            return False
        given = _resolve(target.get('/Matrix'))
        own = _matrix([_resolve(item) for item in given] if isinstance(given, list) else given)
        resources = _resolve(target.get('/Resources'))
        if self.walking or not (isinstance(resources, dict) and resources):  # pypdf reads none of it: walked here
            if self.walked >= WALKED_FORMS:
                return False  # skipped, not walked: the page is still read
            if id(target) not in self.walking:
                self.walked += 1
                self.pending = target
        matrix = _mult(own or IDENTITY, self.state.matrix) or self.state.matrix
        clip = self.state.clip
        bbox = _rect(target.get('/BBox'))  # a form's content is clipped to its box, through its matrix
        shape = _bounds(((bbox[0], bbox[1]), (bbox[2], bbox[1]), (bbox[0], bbox[3]), (bbox[2], bbox[3])),
                        matrix) if bbox is not None else None
        if shape is not None:  # the box's bounding box once turned (the safe side), as for any clip
            clip = _clipped(clip, shape)
        # its place, for a form that is not read: none where its matrix is given and is no matrix
        self.frames.append((self.resources, self.state, len(self.saved), clip if given is None or own else None))
        self.missed = not isinstance(target, self.streams)  # a form that is no stream: pypdf reads it as an empty one
        self.resources = resources if isinstance(resources, dict) else self.resources
        self.state = self.state._replace(matrix=matrix, clip=clip)
        return True

    def _close_form(self, missed: bool = False):
        self.resources, self.state, depth, place = self.frames.pop()
        del self.saved[depth:]
        if missed:
            self._unread(place)

    def _unread(self, place):
        """A form whose content could not be read, or not to its end: what it paints - a scan, a scan with hidden text -
        was not seen, so ``place``, the box it may paint in (None: no box bounds it, as where pypdf took a number of the
        file for 0, which other readers read, and the place may hang on it: R53-1), was not looked at. Where such
        places come to BARE_AREA of the page together, each counted whole, the page is unread: never "checked" over a
        scan nobody saw (D983's principle; release 5.2, R52-5). Under it - a logo, a stamp, a chart's marker - the form
        is left out as pypdf leaves it out, and the page is read (D983)."""
        if self.box is None:
            self.broken = True
            return
        left, bottom, right, top = self.box if place is None or self.heard.misread else _clipped(self.box, place)
        self.blind += max(right - left, 0.0) * max(top - bottom, 0.0)
        if self.blind >= BARE_AREA * (self.box[2] - self.box[0]) * (self.box[3] - self.box[1]):
            self.broken = True

    def _image(self, width, height, *, stencil, soft, keyed):
        """An image painted through the current matrix (the unit square): every one that shows is kept, with its lower
        dpi figure, for a page with no text (BARE_AREA); one that spans COVER_SPAN of the page's width or height (a
        picture of a page inside margins, a scan strip) counts toward a covering picture - a see-through one too (a
        soft mask, a fill alpha under 1: a picture of a page saved with an alpha channel is written with a soft mask,
        and a watermark over a typed page is never a picture, whose text the picture rule's PICTURE_CHARS already
        counts); one painted at fill alpha 0 shows nothing and counts for nothing.
        Only an opaque one (no soft mask, alpha 1, neither a stencil nor colour-keyed) hides the text painted before it
        where it lies. Where it lies is where it shows: its extent within the clip's bounding box (a cropped picture is
        written at its full size and clipped to its crop) - more than it shows under a clip that is not an upright
        rectangle, which is the safe side: it may cover and hide where it does not show, never the other way."""
        clip = self.state.clip
        if self.box is None:  # a picture on a page of no known size: it may fill it (R53-1)
            self.broken = True
            return
        a, b, c, d, e, f = self.state.matrix
        xs, ys = (e, e + a, e + c, e + a + c), (f, f + b, f + d, f + b + d)
        left, bottom = max(min(xs), self.box[0]), max(min(ys), self.box[1])
        right, top = min(max(xs), self.box[2]), min(max(ys), self.box[3])
        if clip is not None:
            left, bottom, right, top = max(left, clip[0]), max(bottom, clip[1]), min(right, clip[2]), min(top, clip[3])
        page_width, page_height = self.box[2] - self.box[0], self.box[3] - self.box[1]
        if self.state.fill <= 0 or right <= left or top <= bottom:  # nowhere - as far as every number of it was read
            self.broken = self.broken or self.heard.misread
            return
        across, down = math.hypot(a, b) * self.unit / 72, math.hypot(c, d) * self.unit / 72
        figures = [pixels / inches for pixels, inches in ((width, across), (height, down)) if pixels and inches > 0]
        figures = [figure for figure in figures if math.isfinite(figure)]
        clear = soft or self.state.masked or self.state.fill < 1  # see-through: what is under it shows
        # (left, bottom, right, top, its lower dpi figure, whether that figure may stand for the covering picture's -
        # an opaque image's or a stencil mask's, never a see-through overlay's or a colour-keyed one's -, whether it is
        # see-through)
        seen = (left, bottom, right, top, min(figures) if figures else None, not (clear or keyed), clear)
        if len(self.images) < IMAGES:  # every image that shows, for a page with no text (BARE_AREA)
            self.images.append(seen)
        else:
            self.crowded = True
        if (right - left) < COVER_SPAN * page_width and (top - bottom) < COVER_SPAN * page_height:
            return  # a logo, a photo of a grid: never part of a covering picture on a page with text
        if len(self.pictures) >= PICTURES:
            self.broken = True
            return
        self.pictures.append(seen)
        if stencil or keyed or clear or not self.runs:
            return  # a stencil, a keyed or a see-through image lets what is under it show
        kept = []
        for run in self.runs:
            if left <= run[0] <= right and bottom <= run[1] <= top:
                self.hidden += run[2]
            else:
                kept.append(run)
        self.compared += len(self.runs)
        self.runs = kept
        if self.compared > COMPARISONS:
            self.broken = True

    # -- the page's facts ----------------------------------------------------------------------------------------------

    def facts(self, number_: int, chars: int, widgets: int) -> dict:
        if self.broken:
            return {'n': number_, 'read': False}
        cover, solid, images, dpi, wide = 0.0, 0.0, None, None, False
        hidden = int(min(self.hidden, chars))
        body = int(min(sum(run[2] for run in self.runs if not run[3]), chars - hidden))  # shown outside the edge bands
        if self.box is not None:
            width, height = self.box[2] - self.box[0], self.box[3] - self.box[1]
            cover = min(_union(self.pictures) / (width * height), 1.0)
            solid = min(_union([item for item in self.pictures if not item[6]]) / (width * height), 1.0)
            if hidden + body < DRAWN_CHARS:  # no machine-readable text outside the edge bands: images of any size count
                images = 1.0 if self.crowded else min(_union(self.images) / (width * height), 1.0)
            # the covering picture's resolution is its sharpest image's, whatever the order they were painted in: a
            # mixed-raster scan paints a low-resolution background and its text as a sharp mask - on a page with no
            # text and no image spanning it (a scan written as tiles), its images'. Only an opaque image's or a stencil
            # mask's figure counts while there is one: a sharp see-through overlay (a records-release "COPY") is not the
            # page's picture, and would hide a faxed scan's low resolution (the second refutation, D983)
            source = self.pictures or (self.images if images is not None else [])
            sharp = [item[4] for item in source if item[4] is not None and item[5]]
            figures = sharp or [item[4] for item in source if item[4] is not None]
            dpi = max(figures) if figures else None
            if self.rotate in (90, 270):
                width, height = height, width
            wide = width > height
        return {'n': number_, 'read': True, 'chars': int(chars), 'hidden': hidden,
                'cover': float(cover), 'dpi': float(dpi) if dpi is not None else None, 'paints': int(self.paints),
                'turn': [int(item) for item in self.turn], 'rotate': int(self.rotate), 'wide': bool(wide),
                'widgets': int(widgets), 'body': body, 'images': float(images) if images is not None else None,
                'solid': float(solid)}


def _clipped(clip, shape):
    """The clip ``clip`` (None or a box) once intersected with the box ``shape``: a box with no area where they do not
    meet."""
    if clip is None:
        return shape
    return (max(clip[0], shape[0]), max(clip[1], shape[1]), min(clip[2], shape[2]), min(clip[3], shape[3]))


def _bounds(points, matrix):
    """The bounding box (left, bottom, right, top) of ``points`` through ``matrix`` - of a rectangle's corners, the
    rectangle itself when the matrix keeps it upright and the box round it when it turns it -, or None when a number is
    not finite."""
    a, b, c, d, e, f = matrix
    xs, ys = [x * a + y * c + e for x, y in points], [x * b + y * d + f for x, y in points]
    if not all(math.isfinite(value) for value in xs + ys):
        return None
    return (min(xs), min(ys), max(xs), max(ys))


def _swallowed(data: bytes) -> bool:
    """Whether an inline image's data holds its own end and the start of another (SWALLOWED, in that order)."""
    at = 0
    for mark in SWALLOWED:
        found = mark.search(data, at)
        if found is None:
            return False
        at = found.end() - 1
    return True


def _count_value(value) -> Optional[int]:
    """An image's pixel count along one side: a positive whole number, or None."""
    number_ = _real(_resolve(value))
    return int(number_) if number_ is not None and number_ >= 1 and number_ == int(number_) else None


def _union(rectangles) -> float:
    """The area the rectangles (left, bottom, right, top, ...) cover together, each place counted once."""
    edges = sorted({item[0] for item in rectangles} | {item[2] for item in rectangles})
    total = 0.0
    for left, right in zip(edges, edges[1:]):
        spans = sorted((item[1], item[3]) for item in rectangles if item[0] <= left and item[2] >= right)
        covered, reach = 0.0, None
        for bottom, top in spans:
            if reach is None or bottom > reach:
                covered += top - bottom
                reach = top
            elif top > reach:
                covered += top - reach
                reach = top
        total += (right - left) * covered
    return total
